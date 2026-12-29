"""Turn photos into clean cut-outs plus a depth picture (white = near, black = far).

  python cutout.py <reel folder> [name[:look[:height]] ...]

Reads photos/<name>.jpg|png|webp, writes img/<name>.png and img/<name>_d.png, and img/_check.jpg, a sheet with
every cut-out on bright green so bad edges are easy to see. With no names it does every photo.
Looks:  raw (default, natural colours) · marble (even warm white stone) · mono (black and white, strong contrast)
        solid (natural colours, and dark holes inside the object are filled again)
        keep (no cut-out: use the whole picture, still gets depth)
A picture that is already cut out (a PNG with transparency) keeps its own edge.
Runs with the studio's Python, which brings the two models the first time they are needed.
"""
import glob
import os
import sys

import cv2
import numpy as np
import onnxruntime as ort
from scipy import ndimage as nd

from mfs_core import models

MEAN, STD = np.float32([.485, .456, .406]), np.float32([.229, .224, .225])
_open = {}


def session(name):
    if name not in _open:
        _open[name] = ort.InferenceSession(str(models.get(name)), providers=["CPUExecutionProvider"])
    return _open[name]


def mask(im):
    """The one object of a photo, 0..1."""
    s = session("birefnet_lite")
    x = (cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 - MEAN) / STD
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    y = 1 / (1 + np.exp(-y))
    y = (y - y.min()) / max(float(y.max() - y.min()), 1e-6)
    return np.clip(cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC), 0, 1)


def foreground(im, a):
    """The object's own colours, also where the old background shows through its soft edge."""
    a = a[..., None]
    F = B = im
    for r in (90, 7):  # first from far, then from near
        k = lambda x: cv2.blur(x, (r, r)).reshape(x.shape)
        wa, wb = k(a), k(1 - a)
        f, b = k(F * a) / (wa + 1e-5), k(B * (1 - a)) / (wb + 1e-5)
        F = np.clip(f + a * (im - a * f - (1 - a) * b), 0, 1)
        B = b
    return np.where(a > .995, im, F)


def marble(fg, a):
    Y = fg @ np.float32([.3, .59, .11]); lo, hi = np.percentile(Y[a > .9], [.5, 99.6]); Y = np.clip((Y - lo) / (hi - lo), 0, 1)
    Y = Y ** np.clip(np.log(.60) / np.log(np.clip(np.median(Y[a > .9]), .02, .98)), .45, 1.3)
    c = cv2.createCLAHE(1.6, (6, 6)).apply((Y * 255).astype(np.uint8)).astype(np.float32) / 255; Y = (.55 * Y + .45 * c)[..., None]
    return (np.array([.27, .235, .215]) * (1 - Y) + np.array([1, .975, .94]) * Y) * (.35 + .65 * np.clip(Y * 2.2, 0, 1))


def mono(fg, a):
    Y = fg @ np.array([.3, .59, .11]); lo, hi = np.percentile(Y[a > .9], [1, 99.7]); Y = np.clip((Y - lo) / (hi - lo), 0, 1)
    Y = Y ** np.clip(np.log(.42) / np.log(np.clip(np.median(Y[a > .9]), .02, .98)), .5, 1.3)
    return (.05 + .95 * Y)[..., None] * np.array([1, .985, .965])


def depth(rgb, a, h=1000):
    """How near every part is: what the model sees, and rounded edges, so the object looks solid when the light moves."""
    H, W = a.shape; n = max(H, W); x = np.full((n, n, 3), 120, np.uint8); oy, ox = (n - H) // 2, (n - W) // 2
    x[oy:oy + H, ox:ox + W] = (rgb * 255 * a[..., None] + 120 * (1 - a[..., None])).astype(np.uint8)
    s = session("midas_small"); r = (cv2.resize(x, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 - MEAN) / STD
    d = s.run(None, {s.get_inputs()[0].name: r.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    w = max(1, int(W * h / H)); d = cv2.resize(cv2.resize(d, (n, n), interpolation=cv2.INTER_CUBIC)[oy:oy + H, ox:ox + W], (w, h))
    B = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) > .5; lo, hi = np.percentile(d[B], [2, 99.5]); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    dt = nd.distance_transform_edt(np.pad(B, 2))[2:-2, 2:-2]; rnd = np.sqrt(1 - (1 - np.clip(dt / (.14 * min(h, w)), 0, 1)) ** 2)
    z = .45 * d + .55 * rnd; core = nd.binary_erosion(B, iterations=5, border_value=1); core = core if core.any() else B
    i = nd.distance_transform_edt(~core, return_distances=False, return_indices=True)
    return cv2.GaussianBlur(z[tuple(i)].astype(np.float32), (0, 0), 5)


def cut(im, look="raw", height=1600, own=None):
    """(colours 0..1, alpha, depth, sides where the photo cuts the object off), or None if there is no object. `own` is an edge the picture already has."""
    if max(im.shape[:2]) > 3200:
        f = 3200 / max(im.shape[:2]); im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        own = None if own is None else cv2.resize(own, im.shape[1::-1], interpolation=cv2.INTER_AREA)
    a = np.ones(im.shape[:2], np.float32) if look == "keep" else own if own is not None else np.clip((mask(im) - .12) / .8, 0, 1)
    if look == "solid":
        a = np.maximum(a, cv2.GaussianBlur(nd.binary_fill_holes(a > .5).astype(np.float32), (0, 0), 1))
    if not (a > .5).any():
        return None
    l, k = nd.label(a > .3)
    if k > 1 and own is None:  # keep the main object
        a = a * nd.binary_dilation(l == 1 + int(np.argmax(nd.sum(a > .3, l, range(1, k + 1)))), iterations=6)
    ys, xs = np.where(a > .05); p = 12; H, W = a.shape
    y0, y1, x0, x1 = max(ys.min() - p, 0), min(ys.max() + p, H), max(xs.min() - p, 0), min(xs.max() + p, W)
    gone = [side for side, hit in dict(top=ys.min() < 3, bottom=ys.max() > H - 4, left=xs.min() < 3, right=xs.max() > W - 4).items() if hit and look != "keep"]
    im, a = im[y0:y1, x0:x1], a[y0:y1, x0:x1]
    f = min(1, height / im.shape[0]); size = max(1, int(im.shape[1] * f)), max(1, int(im.shape[0] * f))
    im = cv2.resize(im, size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; a = cv2.resize(a, size, interpolation=cv2.INTER_AREA).astype(np.float32)
    fg = im if look == "keep" or own is not None else foreground(im, a).astype(np.float32)
    rgb = np.clip({"marble": marble, "mono": mono}.get(look, lambda q, _: q)(fg, a), 0, 1)
    return rgb, a, np.clip(depth(rgb, a), 0, 1), gone


def read(f):
    """A picture as RGB, and its own edge if it is cut out already."""
    x = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if x is None:
        sys.exit(f"{f} is not a picture that can be read")
    if x.dtype == np.uint8 and x.ndim == 3 and x.shape[2] == 4 and (x[..., 3] < 128).mean() > .02:
        return x[..., 2::-1].copy(), x[..., 3].astype(np.float32) / 255
    return cv2.imread(f, cv2.IMREAD_COLOR)[..., ::-1].copy(), None  # turned as the camera was held


def main(root, asked):
    P = lambda *q: os.path.join(root, *q)
    os.makedirs(P("img"), exist_ok=True)
    found = {os.path.splitext(os.path.basename(f))[0]: f for f in sorted(glob.glob(P("photos", "*")))
             if not os.path.basename(f).startswith("_") and f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))}
    done = []
    for s in asked or list(found):
        n, look, h = (s.split(":") + ["raw", "1600"][len(s.split(":")) - 1:])[:3]
        if n not in found:
            sys.exit(f"There is no photo called {n} in photos/. Found: {', '.join(found)}")
        im, own = read(found[n])
        got = cut(im, look, int(h), own)
        if got is None:
            print(f"{n}: nothing was found to cut out, try another photo"); continue
        rgb, a, d, gone = got
        px = np.rint(np.dstack([rgb[..., ::-1], a]) * 255).astype(np.uint8)
        cv2.imwrite(P("img", n + ".png"), px); cv2.imwrite(P("img", n + "_d.png"), (d * 255).astype(np.uint8)); done.append(n)
        print(f"{n}: {px.shape[1]}x{px.shape[0]}" + (f"  NOTE: it touches the {' and '.join(gone)} of the photo, so keep that side off screen" if gone else ""), flush=True)
    if done:
        c = min(4, len(done)); sheet = np.full((-(-len(done) // c) * 460, c * 400, 3), (90, 220, 40), np.uint8)
        for i, n in enumerate(done):
            q = cv2.imread(P("img", n + ".png"), cv2.IMREAD_UNCHANGED).astype(np.float32); f = min(370 / q.shape[1], 430 / q.shape[0])
            q[..., :3] *= q[..., 3:] / 255
            q = cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); h, w = q.shape[:2]
            y, x = i // c * 460 + (460 - h) // 2, i % c * 400 + (400 - w) // 2
            sheet[y:y + h, x:x + w] = np.clip(sheet[y:y + h, x:x + w] * (1 - q[..., 3:] / 255) + q[..., :3], 0, 255)
        cv2.imwrite(P("img", "_check.jpg"), sheet); print("Look at img/_check.jpg")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
