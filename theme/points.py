"""Make the sparks land on your own cut-out.

  python points.py runner.webp my-points.js            needs `pip install pillow numpy`

Load the file after on-your-marks.js. Use the same picture as `cut` in the sparks scene and in the `over` scene after it.
A whole body with a clear outline reads best.
"""
import sys

import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
im = im.resize((round(im.width * 700 / im.height), 700))
a = np.array(im).astype(float)
alpha, light = a[..., 3], a[..., :3].mean(2) / 255
if alpha.min() > 250:
    sys.exit("This picture has no transparent background. Cut the person out first.")
gy, gx = np.gradient(alpha / 255); edge = np.hypot(gx, gy)
gy, gx = np.gradient(light); detail = np.hypot(gx, gy)
w = (alpha > 100) * (.08 + 1.1 * light ** 1.5 + 2.2 * edge + 2.5 * detail)
pick = np.random.RandomState(7).choice(w.size, min(11000, int((w > 0).sum())), replace=False, p=(w / w.sum()).ravel())
y, x = np.unravel_index(pick, w.shape)
lit = np.clip(.12 + light[y, x] * 1.1 + edge[y, x] * 1.5, 0, 1)
rows = ",".join(f"[{u / im.width:.3f},{v / 700:.3f},{c:.1f}]" for u, v, c in zip(x, y, lit))
open(dst, "w", newline="\n").write(f"OYM.points = [{rows}];\n")
print(f"Saved {len(pick)} points to {dst}")
