"""Take a printed name or a logo off an object that is cut out, so that no brand stands in the film.

  python wipe.py <reel folder> <name> x,y,w,h [up]

x, y, w, h: the place of the print as parts of img/<name>.png, 0 to 1. The surface around it is carried over the print, and its grain is taken from
the part that lies `up` (0.3) heights above it, or below it when `up` is negative; 0 for a smooth surface. Look at the result: a print over a seam or an edge needs another photo.
"""
import os
import sys

import cv2
import numpy as np


def wipe(px, box, up=.3):
    """px: BGR(A) picture. Returns a copy without what stands in the box."""
    h, w = px.shape[:2]
    x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int((box[0] + box[2]) * w), int((box[1] + box[3]) * h)
    s = max(2.0, min(x1 - x0, y1 - y0) * .05)
    M = np.zeros((h, w), np.float32); M[y0:y1, x0:x1] = 1
    M = cv2.GaussianBlur(M, (0, 0), s)[..., None]
    im = px[..., :3].astype(np.float32)
    g = int(s * 3); hole = np.zeros((h, w), np.uint8); hole[max(0, y0 - g):y1 + g, max(0, x0 - g):x1 + g] = 255
    k = max(1, min(h, w) // 200); size = (max(1, w // k), max(1, h // k))
    # what lies outside the cut-out is black: it must not bleed into the surface
    on = (px[..., 3] > 250).astype(np.float32) if px.shape[2] == 4 else np.ones((h, w), np.float32)
    on = cv2.erode(on, np.ones((3, 3)))
    hole[on < .5] = 255
    part = cv2.GaussianBlur(on, (0, 0), max(k, 1))[..., None]
    small = cv2.resize(cv2.GaussianBlur(im * on[..., None], (0, 0), max(k, 1)) / np.maximum(part, .02), size)
    base = cv2.inpaint(np.uint8(np.clip(small, 0, 255)), cv2.resize(hole, size, interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA)
    base = cv2.GaussianBlur(cv2.resize(base.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), 2 * s)
    if up:
        src = np.roll(im, int(up * h), 0)
        base += src - cv2.GaussianBlur(src, (0, 0), 2 * s)
    out = px.copy()
    out[..., :3] = np.clip(im * (1 - M) + base * M, 0, 255).astype(np.uint8)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    f = os.path.join(sys.argv[1], "img", sys.argv[2] + ".png")
    px = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if px is None:
        sys.exit(f"There is no cut-out {f}")
    cv2.imwrite(f, wipe(px, [float(q) for q in sys.argv[3].split(",")], float(sys.argv[4]) if len(sys.argv) > 4 else .3))
    print(f"Look at {f}")
