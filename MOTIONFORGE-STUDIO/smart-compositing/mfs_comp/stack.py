"""Frame geometry and the layer stack."""
import cv2
import numpy as np
import skia

from mfs_motion import ease
from mfs_motion.graphics import draw_layer
from mfs_roto.refine import clean_background, cut_out


def crop_matrix(seg, frame, src_w, src_h, out_w, out_h):
    """2x3 source->output transform for one source frame of a segment (framing keys, zoom, punch)."""
    keys, (cw, ch) = seg["frame_keys"], seg["crop"]
    f = seg["in"] + frame
    if f <= keys[0][0]:
        cx, cy = keys[0][1:]
    elif f >= keys[-1][0]:
        cx, cy = keys[-1][1:]
    else:
        i = next(i for i in range(len(keys) - 1) if keys[i][0] <= f < keys[i + 1][0])
        a, b = keys[i], keys[i + 1]
        k = (f - a[0]) / (b[0] - a[0])
        cx, cy = a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k
    z0, z1 = seg.get("zoom", [1.0, 1.0])
    n = seg["out"] - seg["in"]
    z = z0 + (z1 - z0) * ease.in_out_cubic(frame / max(1, n - 1))
    if seg.get("punch"):
        z += seg["punch"] * (1 - ease.out_expo(min(1.0, frame / 9)))
    z = max(z, 1.0)
    w, h = cw / z, ch / z
    cx = min(max(cx, w / 2), src_w - w / 2)
    cy = min(max(cy - (ch - h) * 0.1, h / 2), src_h - h / 2)
    s = out_w / w
    return np.array([[s, 0, out_w / 2 - cx * s], [0, s, out_h / 2 - cy * s]], np.float32), s


def warp(img, m, scale, w, h):
    if scale < 0.75:  # average first, or fine detail shimmers when shrinking
        k = scale / 0.98
        small = cv2.resize(img, (max(1, round(img.shape[1] * k)), max(1, round(img.shape[0] * k))), interpolation=cv2.INTER_AREA)
        fx, fy = small.shape[1] / img.shape[1], small.shape[0] / img.shape[0]
        m = m.copy()
        m[0, 0] /= fx
        m[1, 1] /= fy
        img = small
    # The matrix maps picture coordinates; warpAffine works from pixel centres, half a pixel in.
    m = m.copy()
    m[0, 2] += 0.5 * m[0, 0] - 0.5
    m[1, 2] += 0.5 * m[1, 1] - 0.5
    interp = cv2.INTER_CUBIC if scale > 1.02 else cv2.INTER_LINEAR
    return cv2.warpAffine(img, m, (w, h), flags=interp, borderMode=cv2.BORDER_REPLICATE)


def sharpen(rgb8, scale):
    """Restore some bite when footage is enlarged a lot."""
    if scale < 1.3:
        return rgb8
    k = min(0.55, 0.3 * (scale - 1))
    return cv2.addWeighted(rgb8, 1 + k, cv2.GaussianBlur(rgb8, (0, 0), 0.8 * scale), -k, 0)


class Canvas:
    """Draw layers into premultiplied RGBA at any output size; coordinates stay in final-frame pixels."""

    def __init__(self, w, h, full_w):
        self.px = np.zeros((h, w, 4), np.uint8)
        info = skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
        self.surface = skia.Surface.MakeRasterDirect(info, self.px, w * 4)
        self.k = w / full_w

    def draw(self, layers, t, ctx):
        """Returns the RGBA array, or None when nothing is visible at time t. The array is reused."""
        live = [x for x in layers if x["start"] <= t < x["end"]]
        if not live:
            return None
        cv = self.surface.getCanvas()
        cv.clear(0)
        cv.save()
        cv.scale(self.k, self.k)
        for x in live:
            draw_layer(cv, x, t - x["start"], x["end"] - x["start"], ctx)
        cv.restore()
        self.surface.flushAndSubmit()
        return self.px


def _box(cov):
    ys, xs = np.flatnonzero(cov.any(1)), np.flatnonzero(cov.any(0))
    return np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] if len(ys) else None


def over(rgb, px):
    """Premultiplied RGBA uint8 over float RGB, in place, only where something was drawn."""
    b = _box(px[..., 3])
    if b is not None:
        p = px[b].astype(np.float32) * (1 / 255)
        rgb[b] = rgb[b] * (1 - p[..., 3:]) + p[..., :3]
    return rgb


def background_fx(bg, fx, scale):
    if not fx:
        return bg
    out = bg
    if fx.get("blur"):
        s = fx["blur"] * scale
        small = cv2.resize(out, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
        out = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(s / 4, 0.3)), (bg.shape[1], bg.shape[0]), interpolation=cv2.INTER_LINEAR)
    if "sat" in fx:
        g = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        out = g[..., None] + (out - g[..., None]) * fx["sat"]
    if fx.get("darken"):
        out = out * (1 - fx["darken"])
    return np.clip(out, 0, 1)


def _ring(alpha, outline, scale):
    """The outline drawn behind the person: its coverage and colour."""
    r = max(1, round(outline["width"] * scale))
    ring = cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
    c = outline["color"].lstrip("#")
    return cv2.GaussianBlur(ring, (0, 0), max(0.6, r * 0.12))[..., None], np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def compose(plate, alpha, back, front, video=None, subject=None, scale=1.0):
    """plate float RGB; alpha float or None; back/front premultiplied RGBA uint8 or None.

    out = plate + (1 - a) * (new background - old background). Where nothing changes behind the person, the
    difference is zero and the footage passes through untouched, whatever the matte looks like there.
    """
    video, subject = video or {}, subject or {}
    fx, outline = video.get("background_fx"), subject.get("outline")
    if alpha is not None and (back is not None or fx or outline):
        old = clean_background(plate, alpha, 14 * scale)
        new = background_fx(old, fx, scale).copy()
        if back is not None:
            shade = subject.get("shadow", 0.35)
            over(new, back)
            if shade:  # the person casts a soft shadow on the type behind, which separates the two
                cov = back[..., 3].astype(np.float32) / 255
                s = cv2.GaussianBlur(cv2.resize(alpha, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA), (0, 0), 5 * scale)
                s = cv2.resize(s, (alpha.shape[1], alpha.shape[0]), interpolation=cv2.INTER_LINEAR)
                new *= (1 - shade * s * cov)[..., None]
        if outline:
            ring, c = _ring(alpha, outline, scale)
            new = new * (1 - ring) + ring * c
        a = alpha[..., None]
        person = plate - (1 - a) * old
        # The person can add at most `a` of light. More is a leftover of the old background, seen as specks over the type.
        change = np.clip(np.abs(new - old).max(-1, keepdims=True) / 0.1, 0, 1)
        person += change * (np.clip(person, 0, a) - person)
        plate = np.clip(person + (1 - a) * new, 0, 1)
    elif back is not None:
        plate = over(plate, back)
    return over(plate, front) if front is not None else plate


def subject_rgba(plate, alpha, scale=1.0, outline=None):
    """The cut-out person, with their outline if any, as straight-alpha RGBA uint8 for layer export."""
    f = cut_out(plate, alpha, clean_background(plate, alpha, 14 * scale))
    a = alpha[..., None]
    if outline:
        ring, c = _ring(alpha, outline, scale)
        total = a + ring * (1 - a)
        f, a = (f * a + c * ring * (1 - a)) / np.maximum(total, 1e-4), total
    return np.rint(np.clip(np.dstack([f, a]), 0, 1) * 255).astype(np.uint8)
