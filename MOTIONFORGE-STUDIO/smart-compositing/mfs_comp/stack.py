"""Frame geometry and the layer stack."""
import cv2
import numpy as np
import skia

from mfs_motion import ease
from mfs_motion.graphics import draw_layer
from mfs_roto.refine import clean_background, cut_out


def _camera(keys, frame):
    """Zoom and point of view at a local frame. keys: [{"f", "z", "x", "y", "curve"}], centre in source pixels."""
    if frame <= keys[0]["f"]:
        a = keys[0]
        return a["z"], a["x"], a["y"]
    for a, b in zip(keys, keys[1:]):
        if frame < b["f"]:
            k = ease.CURVES[b.get("curve", "in_out_cubic")]((frame - a["f"]) / (b["f"] - a["f"]))
            z = a["z"] * (b["z"] / a["z"]) ** k
            if abs(a["z"] - b["z"]) > 1e-3:  # moving the centre with the window size keeps the zoom aimed at one point
                k = (1 / z - 1 / a["z"]) / (1 / b["z"] - 1 / a["z"])
            return z, a["x"] + (b["x"] - a["x"]) * k, a["y"] + (b["y"] - a["y"]) * k
    a = keys[-1]
    return a["z"], a["x"], a["y"]


def crop_matrix(seg, frame, src_w, src_h, out_w, out_h):
    """2x3 source->output transform for one source frame of a segment (framing keys, zoom, punch, or camera moves)."""
    keys, (cw, ch) = seg["frame_keys"], seg["crop"]
    if seg.get("camera"):
        z, cx, cy = _camera(seg["camera"], frame)
        w, h = cw / max(z, 1.0), ch / max(z, 1.0)
        cx, cy = min(max(cx, w / 2), src_w - w / 2), min(max(cy, h / 2), src_h - h / 2)
        s = out_w / w
        return np.array([[s, 0, out_w / 2 - cx * s], [0, s, out_h / 2 - cy * s]], np.float32), s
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

    def draw(self, layers, t, ctx, view=None):
        """Returns the RGBA array, or None when nothing is visible at time t. The array is reused.

        view: where the camera is and what is behind the type, for layers that need to know (see View).
        """
        live = [x for x in layers if x["start"] <= t < x["end"]]
        if not live:
            return None
        cv = self.surface.getCanvas()
        cv.clear(0)
        cv.save()
        cv.scale(self.k, self.k)
        for x in live:
            cv.save()
            if view and x.get("attach") is not None:
                cv.concat(view.matrix(x["attach"]))
            draw_layer(cv, x, t - x["start"], x["end"] - x["start"], ctx, view.ink(x["adaptive"], t) if view and x.get("adaptive") else None)
            cv.restore()
        cv.restore()
        self.surface.flushAndSubmit()
        return self.px


def _rgb(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def ink_picture(luma, light, dark, t, glass=0.22, shift=0.0):
    """Colour for adaptive type: `light` over dark areas, `dark` over light ones, with slow glassy streaks inside."""
    k = np.clip((luma - 0.42) / 0.2, 0, 1)
    k = (k * k * (3 - 2 * k))[..., None]
    y, x = np.mgrid[0:luma.shape[0], 0:luma.shape[1]].astype(np.float32) / luma.shape[1]
    u = x * 0.86 + y * 0.5
    streak = np.sin(u * 23 - t * 1.7) * 0.5 + np.sin(u * 9.5 + y * 7 + t * 1.1) * 0.35 + np.sin(x * 31 - y * 17 + t * 0.7) * 0.15
    col = _rgb(light) * (1 - k) + _rgb(dark) * k
    streak = (glass * streak)[..., None]
    return np.clip(np.where(streak > 0, col + (1 - col) * streak, col * (1 + 0.7 * streak)), 0, 1)


class View:
    """The camera at one moment, and the picture under the type."""

    def __init__(self, here, at, plate, dim=0.0):
        self.here, self.at, self.plate, self.dim, self._luma = here, at, plate, dim, None

    def matrix(self, t):
        """Moves a layer with the scene. The layer's x, y and size are what is seen at time t."""
        (src, m), (src0, m0) = self.here, self.at(t)
        if src != src0:
            return skia.Matrix()
        s = m[0, 0] / m0[0, 0]
        return skia.Matrix.MakeAll(s, 0, m[0, 2] - s * m0[0, 2], 0, s, m[1, 2] - s * m0[1, 2], 0, 0, 1)

    def ink(self, colours, t):
        if self._luma is None:
            small = cv2.resize(self.plate, (135, round(135 * self.plate.shape[0] / self.plate.shape[1])), interpolation=cv2.INTER_AREA)
            self._luma = cv2.GaussianBlur(small @ np.array([0.2126, 0.7152, 0.0722], np.float32), (0, 0), 4) * (1 - self.dim)
        pic = ink_picture(self._luma, colours["light"], colours["dark"], t, colours.get("glass", 0.22))
        img = skia.Image.fromarray(np.dstack([np.rint(pic * 255).astype(np.uint8), np.full(pic.shape[:2], 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType)
        k = self.plate.shape[1] / 135
        return img.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Matrix.Scale(k, k))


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


def fx_at(fx, t):
    """Background treatment at time t. Any of its numbers can have keyframes: {"darken": 0, "keyframes": {"darken": [[1, 0], [1.3, 0.4]]}}"""
    if not fx or not fx.get("keyframes"):
        return fx
    out = {k: ease.value(fx, k, t) for k in {*fx, *fx["keyframes"]} - {"keyframes"}}
    return out if any(v for k, v in out.items() if k != "sat") or out.get("sat", 1) != 1 else None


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


def lit(plate, alpha, fx, scale=1.0):
    """The room gets darker and softer away from a pool of light on the speaker, like a lamp turned down behind them.

    Nothing is cut out: hair, hands and what they hold stay the filmed pixels, and no edge can show.
    fx: light_x, light_y, light_r in final pixels, with darken and blur.
    """
    h, w = plate.shape[:2]
    if not fx.get("darken") and not fx.get("blur"):
        return plate
    r = fx["light_r"] * scale
    x = (np.arange(w, dtype=np.float32) - fx["light_x"] * scale) / (0.94 * r)
    y = (np.arange(h, dtype=np.float32) - fx["light_y"] * scale) / (1.12 * r)
    y = np.where(y > 0, y * 0.42, y)  # the light falls down on them: hands and jacket stay lit
    d = np.sqrt(x[None] ** 2 + y[:, None] ** 2)
    ramp = lambda a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((d - a) / (b - a), 0, 1))
    out = plate
    if fx.get("blur"):
        k = 2 * ramp(0.80, 1.22)
        if alpha is not None:  # far from the hair, wherever the head goes
            near = cv2.dilate(cv2.resize(alpha, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA), np.ones((3, 3), np.uint8))
            near = cv2.resize(cv2.GaussianBlur(near, (0, 0), max(0.6, 3.0 * scale)), (w, h), interpolation=cv2.INTER_LINEAR)
            k = k * np.clip(1 - 2.5 * near, 0, 1)
        half, full = background_fx(plate, {"blur": 0.45 * fx["blur"]}, scale), background_fx(plate, {"blur": fx["blur"]}, scale)
        a, b = np.clip(k, 0, 1)[..., None], np.clip(k - 1, 0, 1)[..., None]
        out = (plate * (1 - a) + half * a) * (1 - b) + full * b
    return out * (1 - fx.get("darken", 0) * ramp(0.60, 1.12))[..., None]


def _ring(alpha, outline, scale):
    """The outline drawn behind the person: its coverage and colour."""
    r = max(1, round(outline["width"] * scale))
    ring = cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
    return cv2.GaussianBlur(ring, (0, 0), max(0.6, r * 0.12))[..., None], _rgb(outline["color"])


def compose(plate, alpha, back, front, video=None, subject=None, scale=1.0):
    """plate float RGB; alpha float or None; back/front premultiplied RGBA uint8 or None.

    out = plate + (1 - a) * (new background - old background). Where nothing changes behind the person, the
    difference is zero and the footage passes through untouched, whatever the matte looks like there.
    """
    video, subject = video or {}, subject or {}
    fx, outline = video.get("background_fx"), subject.get("outline")
    if fx and "light_x" in fx:
        plate, fx = lit(plate, alpha, fx, scale), None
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
