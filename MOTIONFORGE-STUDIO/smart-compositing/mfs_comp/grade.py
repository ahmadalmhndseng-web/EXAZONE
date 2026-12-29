"""Colour looks: fast enough to run on every frame."""
import cv2
import numpy as np

LOOKS = {  # contrast, saturation, warmth, lift (matte blacks), shadows tint, highlights tint, vignette, grain
    "clean": dict(contrast=.08, sat=1.06),
    "cinematic": dict(contrast=.18, sat=.92, lift=.02, shadow=(-.02, .01, .035), high=(.03, .01, -.03), vignette=.28, grain=.018),
    "vivid": dict(contrast=.18, sat=1.28, warmth=.01, vignette=.08),
    "warm": dict(contrast=.10, sat=1.05, warmth=.05, lift=.015, vignette=.12),
    "luxury": dict(contrast=.22, sat=.72, warmth=.025, vignette=.32, grain=.01),
    "cool": dict(contrast=.12, sat=.96, warmth=-.035, vignette=.10),
    "film": dict(contrast=.06, sat=.86, warmth=.02, lift=.045, vignette=.18, grain=.03),
    "neon": dict(contrast=.24, sat=1.2, shadow=(.02, -.02, .06), high=(.02, -.01, .03), vignette=.30),
    "mono": dict(contrast=.25, sat=0.0, vignette=.22, grain=.03),
    "editorial": dict(contrast=.20, sat=.94, warmth=.012, shadow=(-.022, .012, -.004), high=(.012, .004, -.012), vignette=.24),
    "none": dict(),
}


def one_colour(rgb8, hue, below=36, above=7, sat=.5, least=.012):
    """0..1: where a picture has the strong colour `hue` (0-360) on one large thing, such as a red book: what stays in colour while the rest goes grey.
    `below` and `above` are how far its hue may go to either side (skin lies above red). Areas under half of `least` of the picture, such as lips, stay grey;
    a pale patch where light falls on the thing goes with it."""
    def near(px, low):
        q = cv2.cvtColor(px.astype(np.float32) / 255, cv2.COLOR_RGB2HSV)
        off = (q[..., 0] - hue + 180) % 360 - 180
        return np.clip((below + 6 - np.maximum(-off, 0)) / 6, 0, 1) * np.clip((above + 6 - np.maximum(off, 0)) / 6, 0, 1) * np.clip((q[..., 1] - low) / .1, 0, 1) * np.clip((q[..., 2] - .2) / .1, 0, 1)

    h, w = rgb8.shape[:2]
    k, box = 360 / max(h, w), lambda n: np.ones((n, n), np.uint8)
    small = cv2.GaussianBlur(cv2.resize(rgb8, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), .8)
    strong = cv2.morphologyEx((near(small, sat) > .5).astype(np.uint8), cv2.MORPH_OPEN, box(3))
    whole = cv2.morphologyEx((near(small, .1) > .5).astype(np.uint8), cv2.MORPH_OPEN, box(3)) | strong
    n, ids = cv2.connectedComponents(cv2.morphologyEx(whole, cv2.MORPH_CLOSE, box(7)))
    sizes = np.bincount(ids[strong > 0], minlength=n)
    sizes[0] = 0
    big = np.clip((sizes / strong.size / least - .45) / .55, 0, 1).astype(np.float32)[ids]  # it comes and goes softly as the thing enters the picture
    area = cv2.resize(cv2.GaussianBlur(cv2.dilate(big, box(5)), (0, 0), 1.2), (w, h), interpolation=cv2.INTER_LINEAR)
    return area * near(rgb8, .05)


class Grader:
    def __init__(self, look, w, h):
        g = dict(LOOKS[look]) if isinstance(look, str) else dict(look or {})
        x = np.linspace(0, 1, 256)
        c = g.get("contrast", 0)
        s = x + c * (x - 0.5) * 4 * x * (1 - x) * 1.6
        lift = g.get("lift", 0)
        warm = g.get("warmth", 0)
        sh, hi = g.get("shadow", (0, 0, 0)), g.get("high", (0, 0, 0))
        lut = np.zeros((256, 1, 3), np.float32)
        for k, w_ in enumerate((warm, 0, -warm)):
            y = lift + s * (1 - lift) + w_ * 4 * x * (1 - x) + sh[k] * (1 - x) ** 2 * np.minimum(1, x * 8) + hi[k] * x ** 2 * np.minimum(1, (1 - x) * 8)
            lut[:, 0, k] = np.clip(y, 0, 1)
        self.lut = lut
        sat = g.get("sat", 1.0)
        luma = np.array([0.2126, 0.7152, 0.0722], np.float32)
        self.mat = None if sat == 1.0 else (np.eye(3, dtype=np.float32) * sat + (1 - sat) * np.tile(luma, (3, 1))).astype(np.float32)
        self.keep = g.get("keep")
        self.vig = None
        if g.get("vignette"):
            yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
            self.vig = (1 - g["vignette"] * np.clip((xx ** 2 + yy ** 2) / 2, 0, 1) ** 1.4).astype(np.float32)[..., None]
        self.grain = g.get("grain", 0) * min(1.0, min(w, h) / 1080)  # a preview averages grain away, as a small screen would

    def tone(self, rgb8):
        """The colours of the look alone, for a piece of the footage shown on its own. uint8 to uint8."""
        x = cv2.LUT(rgb8, self.lut)
        return np.rint(np.clip(x if self.mat is None else cv2.transform(x, self.mat), 0, 1) * 255).astype(np.uint8)

    def __call__(self, rgb8, frame=0):
        """uint8 RGB -> float32 RGB 0..1"""
        x = cv2.LUT(rgb8, self.lut)
        if self.mat is not None:
            full, x = x, cv2.transform(x, self.mat)
            if self.keep:
                m = one_colour(rgb8, **self.keep)[..., None]
                x += (full - x) * m
        if self.vig is not None:
            x *= self.vig
        if self.grain:
            h, w = x.shape[:2]
            n = np.random.default_rng(frame).normal(0, self.grain, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
            x += cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
        return np.clip(x, 0, 1, out=x)
