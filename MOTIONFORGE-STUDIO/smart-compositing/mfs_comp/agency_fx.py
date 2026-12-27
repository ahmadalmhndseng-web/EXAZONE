"""Picture effects of the agency style ("directing": "agency"). Called through effects.apply.

defocus     the lens goes out of focus into the cut and comes back after it (fast out, slower in)
silhouette  the person becomes one flat colour, then burns white with a warm halo, then is real again (needs the cut-out)
print       the picture drains to a black and white print of dots; the accent colour stays
card        the whole picture becomes a rounded card that stands in a dark room lit in the accent colour
swing       the camera turns on its own axis and back while it travels; mirrored edges, smeared by its speed
"""
import functools

import cv2
import numpy as np

KINDS = ("defocus", "silhouette", "print", "card", "swing")
ALPHA = ("silhouette",)  # what cannot be drawn without the person's outline
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _rgb(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lens(pic, s):
    """Blur of a lens: bright spots stay bright and spread. Made small, since no detail is left in it."""
    if s < 0.6:
        return pic
    k = max(1, int(s / 2.2))
    q = (pic if k == 1 else cv2.resize(pic, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)) ** 2
    q = np.sqrt(np.maximum(cv2.GaussianBlur(q, (0, 0), s / k, borderType=cv2.BORDER_REFLECT), 0))
    return q if k == 1 else cv2.resize(q, (pic.shape[1], pic.shape[0]), interpolation=cv2.INTER_LINEAR)


def _ends(L, t, d_in, d_out):
    """0..1 while an effect comes, 1 while it stands, 1..0 while it goes."""
    return float(_smooth((t - L["start"]) / max(d_in, 1e-3)) * _smooth((L["end"] - t) / max(d_out, 1e-3)))


@functools.lru_cache(maxsize=4)
def _screen(w, h, cell):
    """The dots of a printing screen, turned 45 degrees. 0..1."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.pi / cell * np.sqrt(0.5)
    return (0.5 + 0.25 * (np.cos((x + y) * k * 2 ** 0.5) + np.cos((x - y) * k * 2 ** 0.5))).astype(np.float32)


def kept(pic, colour, width=0.055):
    """How much each pixel belongs to the accent colour: near in hue, and strong."""
    hsv = cv2.cvtColor(np.clip(pic, 0, 1).astype(np.float32), cv2.COLOR_RGB2HSV)
    want = cv2.cvtColor(_rgb(colour)[None, None], cv2.COLOR_RGB2HSV)[0, 0, 0]
    d = np.abs((hsv[..., 0] - want + 180) % 360 - 180) / 360
    return _smooth((width - d) / (0.5 * width)) * _smooth((hsv[..., 1] - 0.62) / 0.16) * _smooth((hsv[..., 2] - 0.18) / 0.12)


def _print(pic, L, e, w, h):
    g = np.clip(pic[..., :3] @ LUMA * L.get("gain", 1.0), 0, 1)  # gain: so that a face prints as a face on dark and on bright footage
    g = np.clip(1.10 * _smooth(g) + 0.02, 0, 1)
    dots = _smooth((g - 0.86 * _screen(w, h, max(2.0, 0.0065 * w)) + 0.16) / 0.30)
    out = np.repeat((0.62 * g + 0.38 * dots * np.clip(g * 1.5, 0, 1))[..., None], 3, 2)
    keep = kept(pic[..., :3], L.get("keep", "#d0120b"))[..., None]
    out = out * (1 - keep) + pic[..., :3] * keep
    return pic[..., :3] * (1 - e) + out * e


def _card(pic, L, e, w, h):
    c0, c1 = (_rgb(c) for c in L.get("colors", ("#d0120b", "#17090a")))
    k = 1 + (L.get("size", 0.74) - 1) * e
    cx, cy = w / 2, h / 2 + (L.get("y", 0.545) - 0.5) * h * e
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a, b = np.exp(-((x / w - 0.02) ** 2 * 5 + (y / h - 0.02) ** 2 * 9)), np.exp(-((x / w - 1.0) ** 2 * 9 + (y / h - 1.0) ** 2 * 14))
    room = np.clip(c1 * (1.0 - 0.35 * (y / h))[..., None] + c0 * (0.80 * a + 0.22 * b)[..., None], 0, 1)
    r = 0.055 * w * min(1.0, 3 * e)
    m = np.array([[k, 0, cx - k * w / 2], [0, k, cy - k * h / 2]], np.float32)
    small = cv2.warpAffine(pic[..., :3], m, (w, h), flags=cv2.INTER_AREA if k > 0.8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    qx, qy = np.abs(x + 0.5 - cx) - (k * w / 2 - r), np.abs(y + 0.5 - cy) - (k * h / 2 - r)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r
    shade = 0.55 * _smooth(1 - np.maximum(d, 0) / (0.09 * w))
    room = room * (1 - shade * e)[..., None]
    rim = np.exp(-(d / (0.0022 * w + 0.4)) ** 2) * 0.35 * e
    inside = np.clip(0.5 - d, 0, 1)[..., None]
    return np.clip(room * (1 - inside) + small * inside + rim[..., None], 0, 1)


def _silhouette(pic, L, t, fps, alpha, w, h):
    f, n = int((t - L["start"]) * fps + 0.01), max(3, round((L["end"] - L["start"]) * fps))
    flat = L.get("flat", max(1, round(0.4 * n)))
    a = alpha if alpha.shape == (h, w) else cv2.resize(alpha, (w, h))
    rgb = pic[..., :3]
    if f < flat:  # one flat colour
        c = _rgb(L.get("color", "#b40d08"))
        s = L.get("soft", 0.0) * w
        a = lens(a[..., None].repeat(3, 2), s)[..., :1] if s else a[..., None]
        return rgb * 0.82 * (1 - a) + c * a + (0.5 * c * cv2.GaussianBlur(a, (0, 0), 0.03 * w)[..., None] * (1 - a) if s else 0)
    p = (f - flat + 1) / (n - flat + 1)  # white, and the halo falls back
    e = 1 - p ** 2
    halo = cv2.GaussianBlur(cv2.resize(a, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA), (0, 0), 0.016 * w)
    halo = cv2.resize(halo, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    lifted = rgb * (1 + 0.9 * e) + 0.10 * e
    out = lifted + 1.15 * e * halo * np.array([1.0, 0.90, 0.55], np.float32)
    white = a[..., None] * _smooth(1.35 * e)
    return np.clip(out * (1 - white) + white, 0, 1)


def _swing(pic, L, t, fps, w, h):
    n = L["end"] - L["start"]
    p = (t - L["start"]) / n
    at = lambda q: L.get("angle", 8.0) * np.sin(np.pi * np.clip(q, 0, 1) ** 0.75) ** 2
    d = at(p)
    k = 1 + 0.35 * abs(np.sin(np.radians(d)))
    m = cv2.getRotationMatrix2D((w / 2, h / 2), float(d), float(k))
    out = cv2.warpAffine(pic, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    speed = L.get("travel", 0.35) * w * np.sin(np.pi * p) ** 2 / (n * fps) * 1.6
    s = int(speed) | 1
    return out if s < 3 else cv2.blur(cv2.blur(out, (s, 1), borderType=cv2.BORDER_REFLECT), (s, 1), borderType=cv2.BORDER_REFLECT)


def apply(pic, L, t, fps, alpha=None):
    """pic: float RGB, or premultiplied RGBA for a single layer exported on its own."""
    h, w = pic.shape[:2]
    kind, own = L["kind"], pic.shape[2] == 4
    if kind == "defocus":
        cut = L.get("at", (L["start"] + L["end"]) / 2)
        e = (t - L["start"]) / max(cut - L["start"], 1e-3) if t < cut else (L["end"] - t) / max(L["end"] - cut, 1e-3)
        return lens(pic, 0.030 * w * L.get("power", 1.0) * float(np.clip(e, 0, 1)) ** (1.0 if t < cut else 1.7))
    if kind == "swing":
        return _swing(pic, L, t, fps, w, h)
    if own:  # these three change what the layers look like together; a layer on its own stays as it is
        return pic
    if kind == "silhouette":
        return pic if alpha is None else _silhouette(pic, L, t, fps, alpha, w, h).astype(np.float32)
    if kind == "print":
        return _print(pic, L, _ends(L, t, L.get("in", 0.16), L.get("out", 0.12)), w, h).astype(np.float32)
    x = (t - L["start"]) / L.get("in", 0.5)
    e = float(1 - (1 - np.clip(x, 0, 1)) ** 4) * float(1 - _smooth((t - L["end"] + L.get("out", 0.0)) / max(L.get("out", 0.0), 1e-3)) if L.get("out") else 1.0)
    return _card(pic, L, e, w, h).astype(np.float32) if e > 1e-3 else pic
