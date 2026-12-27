"""Take a title off footage that has one burned into it, where the camera stands still and nobody passes under it.

The place is described in pixels of the footage: {"source": "s1", "box": [left, top, right, bottom], "edge": [[x, y], ..]}.
`edge` is optional: the line below the title where the background changes, such as the front of a shelf.
"""
import cv2
import numpy as np


def restore(frames, box, edge=None, margin=24):
    """(picture uint8 RGB, cover float 0..1) of the box, from frames of the whole recording (RGB)."""
    h, w = frames[0].shape[:2]
    x0, y0, x1, y1 = (int(v) for v in box)
    top, low = max(0, y0 - margin), min(h, y1 + margin)
    pic = np.median(np.stack([f[top:low, x0:x1] for f in frames]), 0).astype(np.float32)
    lo, hi = pic.min(-1), pic.max(-1)
    grow = lambda m, n: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))) > 0
    inside = np.zeros(lo.shape, bool)
    inside[y0 - top:y1 - top] = True
    k = max(w, 576) / 576
    n = lambda v: 2 * round(v * k / 2) + 1
    white, black = (lo > 228) & inside, (hi < 60) & inside
    black &= grow(white, n(9))  # letters are white with a black outline: only the two together are the title
    mask = grow(cv2.morphologyEx(((white & grow(black, n(9))) | black).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), n(5))
    out, rows = pic.copy(), np.arange(len(pic))
    line = np.interp(np.arange(x0, x1), *zip(*edge)) - top if edge else None
    for x in np.flatnonzero(mask.any(0)):
        ok = np.flatnonzero(~mask[:, x])
        if line is None:
            for c in range(3):
                out[:, x, c] = np.interp(rows, ok, pic[ok, x, c])
            continue
        above, below = ok[ok < line[x] - 1], ok[ok > line[x] + 1]
        for y in np.flatnonzero(mask[:, x]):
            side = above if y < line[x] else below
            side = side if len(side) else ok
            near = side[np.argsort(np.abs(side - y))[:3]]
            out[y, x] = pic[near, x].mean(0)
    soft = cv2.GaussianBlur(out, (0, 0), 0.7 * k)
    out[mask] = soft[mask]
    cover = cv2.GaussianBlur(grow(mask, 3).astype(np.float32), (0, 0), 0.7 * k)
    return np.clip(out, 0, 255).astype(np.uint8)[y0 - top:y1 - top], cover[y0 - top:y1 - top]


def put(rgb, patch, box, alpha=None):
    """The restored piece on one frame, in the light of that frame. alpha: the person, who stays in front."""
    pic, cover = patch
    x0, y0, x1, y1 = (int(v) for v in box)
    zone = rgb[y0:y1, x0:x1].astype(np.float32)
    free = cover < 0.02
    gain = np.clip(np.median(zone[free], 0) / np.maximum(np.median(pic[free].astype(np.float32), 0), 1), 0.7, 1.4) if free.sum() > 50 else 1.0
    k = cover[..., None]
    if alpha is not None:
        a = alpha if alpha.shape == rgb.shape[:2] else cv2.resize(alpha, rgb.shape[1::-1], interpolation=cv2.INTER_LINEAR)
        k = k * (1 - np.clip(a[y0:y1, x0:x1], 0, 1))[..., None]
    out = rgb.copy()
    out[y0:y1, x0:x1] = np.clip(zone * (1 - k) + pic * gain * k, 0, 255)
    return out
