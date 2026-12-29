"""Transitions made from the picture itself: everything stacked below an "fx" layer moves, blurs or burns with it.

kind: burn (over-exposed into the cut), blur_zoom, whip (sideways), push (upwards), glitch (burns white while slices of it jump sideways). The cut sits at `at` (default: the middle).
Those of the agency style (defocus, silhouette, print, card, swing) are in agency_fx.py. A "duo" layer (duo.py) works on the picture below it as well.
"""
import cv2
import numpy as np

from . import agency_fx, duo

TYPES = ("fx", "duo")  # layers that change what is stacked below them
KINDS = ("burn", "blur_zoom", "whip", "push", "glitch", *agency_fx.KINDS)


def _blur(pic, s):
    """Wide soft blur, done small: nobody can see detail in it."""
    if s < 0.5:
        return pic
    k = max(1, int(s / 2.5))
    small = pic if k == 1 else cv2.resize(pic, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), s / k, borderType=cv2.BORDER_REPLICATE)
    return small if k == 1 else cv2.resize(small, (pic.shape[1], pic.shape[0]), interpolation=cv2.INTER_LINEAR)


def _smear(pic, n, axis):
    """Motion blur over n pixels."""
    n = int(n) | 1
    if n < 3:
        return pic
    size = (n, 1) if axis == 0 else (1, n)
    return cv2.blur(cv2.blur(pic, size, borderType=cv2.BORDER_REFLECT), size, borderType=cv2.BORDER_REFLECT)


def apply(pic, L, t, fps, alpha=None, ctx=None):
    """pic: float RGB, or premultiplied RGBA for a single layer. t: seconds on the timeline. alpha: the person, for effects that need them."""
    if not L["start"] <= t < L["end"]:
        return pic
    if L.get("type") == "duo":
        return duo.apply(pic, L, t, ctx)
    if L.get("kind") in agency_fx.KINDS:
        return agency_fx.apply(pic, L, t, fps, alpha)
    h, w = pic.shape[:2]
    cut = L.get("at", (L["start"] + L["end"]) / 2)
    before = t < cut
    half = max(cut - L["start"] if before else L["end"] - cut, 1e-3)
    # e: how far from normal, 0 far from the cut and 1 at the cut
    e = (t - L["start"]) / half if before else 1 - (t - cut) / half
    kind, power = L.get("kind", "burn"), L.get("power", 1.0)
    if kind == "burn":
        out = _blur(pic, 0.016 * w * e ** 2 * power)
        out = out * (1 + 4.5 * power * e ** 2.4) + 0.55 * e ** 3 * (out[..., 3:] if pic.shape[2] == 4 else 1)
        if pic.shape[2] == 4:
            a = _blur(pic, 0.016 * w * e ** 2 * power)[..., 3:]
            return np.dstack([np.minimum(out[..., :3], a), a])
        return np.clip(out, 0, 1)
    if kind == "blur_zoom":
        s = 1 + 0.34 * e ** 2 * power
        m = np.array([[s, 0, w / 2 * (1 - s)], [0, s, h * 0.42 * (1 - s)]], np.float32)
        return _blur(cv2.warpAffine(pic, m, (w, h), borderMode=cv2.BORDER_REFLECT), 0.02 * w * e ** 1.6 * power)
    if kind in ("whip", "push"):
        axis = 0 if kind == "whip" else 1
        size, sign = (w, h)[axis], (1 if before else -1) * L.get("dir", -1)
        d = 0.85 * size * e ** 3 * power * sign
        speed = 0.85 * size * 3 * e ** 2 * power / (half * fps)
        m = np.array([[1, 0, d if axis == 0 else 0], [0, 1, d if axis == 1 else 0]], np.float32)
        return _smear(cv2.warpAffine(pic, m, (w, h), borderMode=cv2.BORDER_REFLECT), speed * 0.6, axis)
    if kind == "glitch":
        f = int(round(t * fps))
        r, out, y = np.random.default_rng(f), pic.copy(), 0
        while y < h and e > 0.15:
            band = int(h * r.uniform(0.02, 0.13))
            if r.random() < 0.35 + 0.5 * e:
                d = int(r.normal() * 0.11 * w * e * power)
                out[y:y + band] = np.roll(out[y:y + band], d, 1)
                split = int(0.012 * w * e)  # the colours come apart a little
                out[y:y + band, :, 0] = np.roll(out[y:y + band, :, 0], split, 1)
                out[y:y + band, :, 2] = np.roll(out[y:y + band, :, 2], -split, 1)
            y += band
        out[..., :3] = out[..., :3] * (1 + 3.0 * power * e ** 2) + 0.8 * power * e ** 2.2 * (out[..., 3:] if pic.shape[2] == 4 else 1)
        if pic.shape[2] == 4:
            return np.dstack([np.minimum(out[..., :3], out[..., 3:]), out[..., 3:]])
        return np.clip(out, 0, 1)
    raise ValueError(f"Unknown fx '{kind}'. Available: {', '.join(KINDS)}")
