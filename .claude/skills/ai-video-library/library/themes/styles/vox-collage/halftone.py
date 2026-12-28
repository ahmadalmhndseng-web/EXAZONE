"""Turn a cut-out or a photo into the Vox Collage print look.

  python halftone.py subject.png assets/subject.webp              halftone + assets/subject-cut.webp (outline shape)
  python halftone.py photo.jpg assets/photo.webp --photo          full rectangle, no outline
  options: --width 1100  --pitch 8 (dot spacing in px)  --edge 16 (outline thickness)  --gamma 1.0 (above 1 = lighter)

Needs Pillow and NumPy. A cut-out needs a transparent background. The outline file is a plain white shape with the
same size as the halftone, so the two line up; theme.js tints it to any accent colour.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

INK, WHITE = np.array([23, 21, 15.0]), np.array([248, 244, 236.0])


def screen(lum: np.ndarray, pitch: float) -> np.ndarray:
    """Square dot screen: black dots in the lights, white dots in the shadows. lum is 0..1."""
    h, w = lum.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    t = 0.5 + 0.25 * (np.cos(2 * np.pi * x / pitch) + np.cos(2 * np.pi * y / pitch))
    return (lum > t * 0.94 + 0.03).astype(float)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--width", type=int, default=1100)
    ap.add_argument("--pitch", type=float, default=8)
    ap.add_argument("--edge", type=int, default=16)
    ap.add_argument("--gamma", type=float, default=1.0)
    ap.add_argument("--photo", action="store_true")
    a = ap.parse_args()

    im = Image.open(a.src).convert("RGBA")
    if not a.photo:
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    im = im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS)
    if not a.photo:
        im = ImageOps.expand(im, a.edge + 10, (0, 0, 0, 0))
    alpha = im.getchannel("A")
    grey = ImageOps.grayscale(Image.alpha_composite(Image.new("RGBA", im.size, (128, 128, 128, 255)), im))
    grey = grey.filter(ImageFilter.UnsharpMask(radius=a.pitch * 1.5, percent=90, threshold=0))
    g = np.asarray(grey, float)
    lo, hi = np.percentile(g[np.asarray(alpha) > 128], [2, 97])
    lum = np.clip((g - lo) / max(1, hi - lo), 0, 1) ** (1 / a.gamma)

    k = 3  # supersample, so the dots have smooth edges
    big = np.asarray(Image.fromarray((lum * 255).astype("uint8")).resize((im.width * k, im.height * k), Image.BICUBIC), float) / 255
    dots = Image.fromarray((screen(big, a.pitch * k) * 255).astype("uint8")).resize(im.size, Image.LANCZOS)
    d = np.asarray(dots, float)[..., None] / 255
    d = d * 0.9 + lum[..., None] * 0.1
    rgb = Image.fromarray((INK * (1 - d) + WHITE * d).clip(0, 255).astype("uint8"))

    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.photo:
        rgb.save(a.out, quality=82, method=6)
        return print("wrote", a.out, rgb.size)
    hard = alpha.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: max(0, min(255, (v - 118) * 9)))
    rgb.putalpha(hard)
    rgb.save(a.out, quality=82, method=6, alpha_quality=90)
    # scissor cut: close small gaps, grow the shape, keep the line slightly angular
    q, close = 4, 9
    small = alpha.point(lambda v: 255 if v > 100 else 0).resize((im.width // q, im.height // q), Image.BILINEAR)
    small = ImageOps.expand(small, 20, 0).filter(ImageFilter.MaxFilter(2 * close + 1)).filter(ImageFilter.MinFilter(2 * close + 1))
    small = small.filter(ImageFilter.GaussianBlur(a.edge / q * 1.1)).point(lambda v: 255 if v > 26 else 0)
    small = small.crop((20, 20, small.width - 20, small.height - 20)).filter(ImageFilter.GaussianBlur(1.6))
    cut = small.resize(im.size, Image.BICUBIC).point(lambda v: max(0, min(255, (v - 118) * 10)))
    shape = Image.new("RGBA", im.size, (255, 255, 255, 0))
    shape.putalpha(cut)
    side = a.out.with_name(a.out.stem + "-cut.webp")
    shape.save(side, quality=60, method=6, alpha_quality=80)
    print("wrote", a.out, side.name, rgb.size)


if __name__ == "__main__":
    main()
