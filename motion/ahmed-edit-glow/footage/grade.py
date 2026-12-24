"""Bake two grades of the clip: python grade.py <png dir>"""
import sys, glob, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
here = os.path.dirname(os.path.abspath(__file__))
for g in ("raw", "graded"): os.makedirs(f"{here}/{g}", exist_ok=True)
def one(p):
    n = os.path.basename(p)[:-4]; im = Image.open(p).convert("RGB"); a = np.asarray(im, np.float32) / 255
    rng = np.random.default_rng(int(n[1:]) + (1000 if n[0] == "b" else 0)); h, w = a.shape[:2]; lum = lambda v: v @ np.array([.2126, .7152, .0722], np.float32)
    b = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255; l = lum(b)[..., None] * .5 + b.mean(2, keepdims=True) * .5
    r = l + (b - l) * .2; r = .27 + r * .42; r = r * np.array([1.0, 1.0, .93], np.float32) + rng.normal(0, .022, (h, w, 1))
    Image.fromarray((r.clip(0, 1) * 255).astype(np.uint8)).save(f"{here}/raw/{n}.jpg", quality=92)
    c = a + .22 * (a - .5) * (1 - np.abs(2 * a - 1)); l = lum(c)[..., None]; c = l + (c - l) * 1.06
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; c = c * (1 - .16 * (x * x + y * y)[..., None]) + rng.normal(0, .006, (h, w, 1))
    Image.fromarray((c.clip(0, 1) * 255).astype(np.uint8)).save(f"{here}/graded/{n}.jpg", quality=94, subsampling=0)
with ThreadPoolExecutor(3) as ex: list(ex.map(one, sorted(glob.glob(sys.argv[1] + "/*.png"))))
