"""Put the round thing in every photo on the same spot at the same size, so a fast match cut holds still.

  python align.py ruler sheet.jpg photo1.jpg photo2.jpg ...     a sheet with a ruler: read off centre and radius (in % of the longest side)
  python align.py build photos.json out/ [--size 1080x1920] [--centre 540,860] [--radius 400]

photos.json: {"sunflower": {"file": "raw/sunflower.jpg", "x": 42.4, "y": 40.9, "r": 27.5, "flags": ["black"]}, ...}
x, y and r are in % of the photo's longest side, straight from the ruler sheet.
flags  black   the photo sits on black or on night sky: the edges go to real black instead of a blurred fill
       cutout  hide everything outside the circle (coins, plates, domes)
       iris    an eye: only the iris stays, the rest falls into the dark
       matte   take some colour out (a photo that turns too red or too yellow when brightened)
paint  optional [x0, y0, x1, y1] in %, painted black (archive numbers, time stamps)
crop   optional [x0, y0, x1, y1] in %, cut to this part first

Every photo also gets the same light: about 40% grey inside the circle, dark outside. That is what stops a fast cut from flickering.
Needs numpy and opencv-python."""
import argparse, json, os, sys
import cv2, numpy as np
GREY = np.array([.114, .587, .299], np.float32)

def ruler(out, files, C=380, cols=5):
    R = []
    for f in files:
        im = cv2.imread(f); h, w = im.shape[:2]; k = C / max(h, w)
        t = cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA); o = np.zeros((C + 18, C + 6, 3), np.uint8); o[:t.shape[0], :t.shape[1]] = t
        for g in range(5, 100, 5):
            p = int(C * g / 100); col = (0, 255, 255) if g == 50 else (255, 255, 255) if g % 10 == 0 else (120, 120, 120)
            if p < t.shape[1]: cv2.line(o, (p, 0), (p, t.shape[0] - 1), col, 1)
            if p < t.shape[0]: cv2.line(o, (0, p), (t.shape[1] - 1, p), col, 1)
        cv2.putText(o, os.path.basename(f)[:34], (2, C + 13), 0, .42, (255, 255, 255), 1); R.append(o)
    while len(R) % cols: R.append(np.zeros_like(R[0]))
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + cols]) for i in range(0, len(R), cols)]))

def align(p, base, W, H, CX, CY, R0):
    im = cv2.imread(os.path.join(base, p["file"])); n = max(im.shape[:2]) / 100; fl = set(p.get("flags", [])); x, y, r = p["x"] * n, p["y"] * n, p["r"] * n
    if "paint" in p: a = [int(v * n) for v in p["paint"]]; im[a[1]:a[3], a[0]:a[2]] = 0
    if "crop" in p: a = [int(v * n) for v in p["crop"]]; im = im[a[1]:a[3], a[0]:a[2]]; x -= a[0]; y -= a[1]
    s = R0 / r
    if s < .5: q = 2 * s; im = cv2.resize(im, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); x, y, s = x * q, y * q, s / q
    im = im.astype(np.float32) / 255; M = np.array([[s, 0, CX - x * s], [0, s, CY - y * s]], np.float32)
    o = np.clip(cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT), 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); D = np.sqrt((xx - CX) ** 2 + (yy - CY) ** 2) / R0
    # where the photo ends: a soft blurred fill, or black
    ins = cv2.warpAffine(np.ones(im.shape[:2], np.float32), M, (W, H)); ins = cv2.GaussianBlur(cv2.erode(ins, np.ones((3, 3)), iterations=18), (0, 0), 16)[..., None]
    if "black" in fl: fill = np.zeros_like(o)
    else: t = cv2.resize(o, (W // 8, H // 8), interpolation=cv2.INTER_AREA); fill = cv2.resize(cv2.GaussianBlur(t, (0, 0), 7), (W, H)) * .75
    if "black" in fl: p0 = np.minimum(np.percentile(im.reshape(-1, 3)[::7], 10, 0), .16).astype(np.float32); o = np.maximum(o - p0, 0) / (1 - p0)
    o = o * ins + fill * (1 - ins)
    if s > 1.4: o = np.clip(o + .6 * (o - cv2.GaussianBlur(o, (0, 0), 2.2)), 0, None)
    if "matte" in fl: o = o * .62 + (o @ GREY)[..., None] * .38
    if "cutout" in fl: o = o * np.clip(1 - (D - 1.0) / .03, 0, 1)[..., None]
    if "iris" in fl: e = np.clip((D - .93) / .16, 0, 1); o = o * (1 - e * e * (3 - 2 * e))[..., None]
    # the same light everywhere
    L = o @ GREY; inn = D < 1; g = np.clip(min(.40 / max(float(L[inn].mean()), 1e-3), 1 / max(float(np.percentile(L[inn], 97)), .05)), .55, 2.4)
    o = o * g; o = np.where(o > .8, .8 + .2 * np.tanh((o - .8) / .2), o)
    ring = (D > 1.1) & (D < 2.3); d = min(1, .15 / max(float((o @ GREY)[ring].mean()), 1e-3)); w = np.clip((D - .98) / .42, 0, 1); w = w * w * (3 - 2 * w)
    return np.clip(o * (1 - (1 - d) * w)[..., None] * 255 + .5, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    if sys.argv[1:2] == ["ruler"]: ruler(sys.argv[2], sys.argv[3:]); sys.exit()
    a = argparse.ArgumentParser(); a.add_argument("cmd", choices=["build"]); a.add_argument("photos"); a.add_argument("out"); a.add_argument("--size", default="1080x1920"); a.add_argument("--centre", default="540,860"); a.add_argument("--radius", type=float, default=400); a.add_argument("--quality", type=int, default=80); a.add_argument("--only", nargs="*")
    a = a.parse_args(); W, H = map(int, a.size.split("x")); CX, CY = map(float, a.centre.split(",")); P = json.load(open(a.photos, encoding="utf-8")); os.makedirs(a.out, exist_ok=True)
    for k, p in P.items():
        if a.only and k not in a.only: continue
        cv2.imwrite(os.path.join(a.out, k + ".webp"), align(p, os.path.dirname(os.path.abspath(a.photos)), W, H, CX, CY, a.radius), [cv2.IMWRITE_WEBP_QUALITY, a.quality]); print(k, flush=True)
