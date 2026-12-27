"""Collage look: cut-outs in print texture that stand at different depths in one dark, lit space.

Pictures are float RGBA arrays (0-1, straight alpha). A World places them by depth and photographs them; finish() adds the light.
"""
import math
import weakref
from collections import OrderedDict
from functools import lru_cache

import cv2
import numpy as np
import skia

from mfs_type.draw import color
from mfs_type.layout import cached

RES = 1000  # local pixels per unit on a plane of a drawn object


def rgb(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def draw(w, h, fn):
    """Run fn(canvas) on an empty w x h canvas and return the picture."""
    a = np.zeros((int(h), int(w), 4), np.uint8)
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(int(w), int(h), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a)
    fn(s.getCanvas())
    s.flushAndSubmit()
    f = a.astype(np.float32) / 255
    f[..., :3] /= np.maximum(f[..., 3:], 1e-4)
    return f


def lum(im):
    return im[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _levels(l, a, contrast, gamma, span=None):
    solid = l[a > 0.5]
    lo, hi = span or (np.percentile(solid, (2, 98)) if solid.size else (0, 1))
    return np.clip(((l - lo) / max(hi - lo, 0.05) - 0.5) * contrast + 0.5, 0, 1) ** gamma


def halftone(im, pitch=9, angle=45, ink="#070d1c", paper="#f2ecdc", contrast=1.15, gamma=1.0, tone=0.38, span=None):
    """Printed dots. pitch is the dot spacing in pixels of this picture; tone is how much of the smooth picture stays under them.

    span: darkest and lightest value of the subject; give it for moving pictures, or the exposure breathes.
    """
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g, k = math.radians(angle), 2 * math.pi / pitch
    screen = 0.5 + 0.25 * (np.cos((x * math.cos(g) + y * math.sin(g)) * k) + np.cos((-x * math.sin(g) + y * math.cos(g)) * k))
    l = _levels(cv2.GaussianBlur(lum(im), (0, 0), pitch * 0.22), im[..., 3], contrast, gamma, span)
    p = _smooth((l - (0.06 + 0.88 * screen)) * pitch * 0.5 + 0.5)[..., None]
    p = p * (1 - tone) + tone * _levels(lum(im), im[..., 3], 1.25, gamma, span)[..., None]
    return np.dstack([rgb(ink) * (1 - p) + rgb(paper) * p, im[..., 3]])


def engrave(im, pitch=5, angle=20, ink="#070d1c", paper="#f2ecdc", contrast=1.6, gamma=0.9):
    """High contrast ink drawing: solid blacks and whites with fine lines in between."""
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    raw = lum(im)
    l = _levels(raw + 0.9 * (raw - cv2.GaussianBlur(raw, (0, 0), pitch * 2.2)), im[..., 3], contrast, gamma)
    g = math.radians(angle)
    line = 0.5 + 0.5 * np.sin((x * math.sin(g) + y * math.cos(g)) * 2 * math.pi / pitch + raw * 9)
    p = _smooth((l - (0.18 + 0.6 * line)) * 2.6 + 0.5)[..., None]
    return np.dstack([rgb(ink) * (1 - p) + rgb(paper) * p, im[..., 3]])


def cut(im, border=7, c="#f2ecdc"):
    """A paper edge left around the cut-out."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * border + 1,) * 2)
    a = np.pad(im, ((border * 2,) * 2, (border * 2,) * 2, (0, 0)))
    big = cv2.GaussianBlur(cv2.dilate(a[..., 3], k), (0, 0), 1.0)
    return over(np.dstack([np.broadcast_to(rgb(c), a.shape[:2] + (3,)), big]), a)


def over(under, top):
    a = top[..., 3:] + under[..., 3:] * (1 - top[..., 3:])
    c = (top[..., :3] * top[..., 3:] + under[..., :3] * under[..., 3:] * (1 - top[..., 3:])) / np.maximum(a, 1e-4)
    return np.dstack([c, a]).astype(np.float32)


def text(s, font, size, fill=("#ffffff", "#c9ccd6"), width=None, line=1.0, align="center", pad=0.35, reveal=1.0):
    """Type as a picture, lit from above. reveal < 1 opens it softly from its first letter, which keeps Arabic letters joined."""
    lay = cached(s, font, size, width, align, line)
    x0, y0, x1, y1 = lay.bounds
    m = pad * size

    def go(cv):
        cv.translate(m - x0, m - y0)
        p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [color(c) for c in fill]))
        q = skia.Path()
        for u in lay.units:
            q.addPath(u.path, u.x, u.y)
        cv.drawPath(q, p)
    im = draw(x1 - x0 + 2 * m, y1 - y0 + 2 * m, go)
    if reveal < 1:
        x = np.linspace(0, 1, im.shape[1], dtype=np.float32)
        im[..., 3] *= _smooth((reveal * 1.25 - (1 - x if lay.rtl else x)) / 0.25)
    return im


def sketch(points, w, h, width=9, c="#f2ecdc", seed=0, rough=2.2, dash=None, closed=False):
    """A line drawn by hand with chalk. Change seed a few times a second and it trembles."""
    rng = np.random.default_rng(seed)

    def go(cv):
        for k in range(3):
            p = skia.Path()
            q = [(x + rng.normal(0, rough), y + rng.normal(0, rough)) for x, y in points]
            p.moveTo(*q[0])
            for (ax, ay), (bx, by) in zip(q[1:-1], q[2:]):
                p.quadTo(ax, ay, (ax + bx) / 2, (ay + by) / 2)
            p.lineTo(*q[-1]) if not closed else p.close()
            s = skia.Paint(AntiAlias=True, Color=color(c, 0.95 if k == 0 else 0.55), Style=skia.Paint.kStroke_Style, StrokeWidth=width * (1, 0.6, 0.4)[k],
                           StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
            if dash:
                s.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
            else:
                s.setPathEffect(skia.DiscretePathEffect.Make(width * 1.6, rough * 0.9, seed * 7 + k))
            cv.drawPath(p, s)
    im = draw(w, h, go)
    if not dash:
        grain = cv2.GaussianBlur(rng.random((int(h), int(w)), np.float32), (0, 0), 1.1)
        im[..., 3] *= _smooth((grain - 0.40) * 9 + 0.35)
    return im


def ellipse_points(cx, cy, rx, ry, n=26, turn=1.06, start=-2.2):
    return [(cx + rx * math.cos(start + turn * 2 * math.pi * i / n) * (1 + 0.03 * i / n), cy + ry * math.sin(start + turn * 2 * math.pi * i / n)) for i in range(n + 1)]


def rip(im, at, gap, slope=-0.16, wave=0.05, phase=0.0):
    """Tear a picture along a wave at height `at` (0-1) and move the halves `gap` pixels apart. Returns top, bottom."""
    h, w = im.shape[:2]
    x = np.linspace(-0.5, 0.5, w, dtype=np.float32)
    line = (at + slope * x + wave * np.sin(x * 5.5 + phase)) * h
    y = np.arange(h, dtype=np.float32)[:, None]
    m = np.clip(line[None] - y + 0.5, 0, 1)
    top, low = im.copy(), im.copy()
    top[..., 3] *= m
    low[..., 3] *= 1 - m
    return top, low, line


# ---------- drawn solids

class View:
    """Projects points of a solid (x right, y up, z towards us) seen turned by yaw and from above by pitch."""

    def __init__(self, w, h, size, yaw=0, pitch=20, far=4.2, cx=None, cy=None):
        self.w, self.h, self.s, self.d = w, h, size, far
        self.cx, self.cy = w / 2 if cx is None else cx, h / 2 if cy is None else cy
        self.yaw, self.pitch = math.radians(yaw), math.radians(pitch)

    def turn(self, p):
        x, y, z = p
        x, z = x * math.cos(self.yaw) + z * math.sin(self.yaw), -x * math.sin(self.yaw) + z * math.cos(self.yaw)
        return x, y * math.cos(self.pitch) - z * math.sin(self.pitch), y * math.sin(self.pitch) + z * math.cos(self.pitch)

    def __call__(self, p):
        x, y, z = self.turn(p)
        f = self.d / (self.d - z)
        return self.cx + self.s * x * f, self.cy - self.s * y * f

    def plane(self, cv, o, u, v, w, h):
        """Save the canvas and draw on the plane at o along u and v, w x h units, in RES pixels per unit."""
        o, u, v = map(np.asarray, (o, u, v))
        src = [skia.Point(0, 0), skia.Point(w * RES, 0), skia.Point(w * RES, h * RES), skia.Point(0, h * RES)]
        dst = [skia.Point(*self(q)) for q in (o, o + u * w, o + u * w + v * h, o + v * h)]
        m = skia.Matrix()
        m.setPolyToPoly(src, dst)
        cv.save()
        cv.concat(m)

    def slab(self, cv, o, u, v, n, w, h, t, r, side, top, step=0.004):
        """A plate with round corners: o is the corner of its lower face, n points to the face that `top` paints."""
        o, n = np.asarray(o, float), np.asarray(n, float)
        k = max(2, int(t / step))
        rect = skia.Rect.MakeWH(w * RES, h * RES)
        for i in range(k):
            self.plane(cv, o + n * t * i / k, u, v, w, h)
            cv.drawRoundRect(rect, r * RES, r * RES, skia.Paint(AntiAlias=True, Shader=_metal(w, h, _mix(side, "#000000", 0.42 - 0.16 * i / k), 0.25)))
            cv.restore()
        self.plane(cv, o + n * t, u, v, w, h)
        top(cv, rect)
        cv.restore()


def _mix(c, d, k):
    a = rgb(c) * (1 - k) + rgb(d) * k
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in a)


def _metal(w, h, c, light=0.4):
    cs = [_mix(c, "#ffffff", 0.55 * light), _mix(c, "#ffffff", 0.95 * light), _mix(c, "#000000", 0.16), _mix(c, "#ffffff", 0.35 * light), _mix(c, "#000000", 0.30)]
    return skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(w * RES, h * RES)], [color(q) for q in cs], [0, 0.22, 0.45, 0.68, 1])


def wallpaper(cv, r, cs):
    """Folded ribbons of colour, our own."""
    cv.save()
    cv.clipRRect(skia.RRect.MakeRectXY(r, 14, 14), True)
    cv.drawRect(r, skia.Paint(Color=color(cs[0])))
    w, h = r.width(), r.height()
    for i in range(7):
        p = skia.Path()
        x = r.left() + w * (-0.35 + 0.2 * i)
        p.moveTo(x, r.bottom() + 5)
        p.cubicTo(x + w * 0.1, r.top() + h * 0.55, x + w * 0.48, r.top() + h * 0.75, x + w * 0.42, r.top() - 5)
        p.lineTo(x + w * 0.66, r.top() - 5)
        p.cubicTo(x + w * 0.74, r.top() + h * 0.7, x + w * 0.32, r.top() + h * 0.6, x + w * 0.24, r.bottom() + 5)
        p.close()
        a, b = cs[1 + i % (len(cs) - 1)], cs[1 + (i + 1) % (len(cs) - 1)]
        cv.drawPath(p, skia.Paint(AntiAlias=True, Alphaf=0.92, Shader=skia.GradientShader.MakeLinear([skia.Point(x, 0), skia.Point(x + w * 0.5, 0)], [color(_mix(a, "#000000", 0.35)), color(b)])))
    cv.drawRect(r, skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(r.left(), r.top()), skia.Point(r.right(), r.bottom())], [color("#ffffff", 0.20), color("#ffffff", 0), color("#000000", 0.18)], [0, 0.45, 1])))
    cv.restore()


D, X, Y, Z = 0.70, np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])


def _keys(cv, rect, body):
    dark = skia.Paint(AntiAlias=True, Color=color("#0c0e14"))
    cv.drawRoundRect(skia.Rect.MakeXYWH(95, 60, 810, 330), 16, 16, dark)
    key = skia.Paint(AntiAlias=True, Color=color("#343945"))
    for row in range(6):
        n = 14 if row < 5 else 0
        y, kh = 70 + row * 52, 44
        for i in range(n):
            cv.drawRoundRect(skia.Rect.MakeXYWH(103 + i * 56.9, y, 50, kh), 8, 8, key)
        if not n:
            x = 103
            for w in (50, 50, 50, 62, 290, 62, 50, 50, 50):
                cv.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, kh), 8, 8, key)
                x += w + 7
    cv.drawRoundRect(skia.Rect.MakeXYWH(325, 420, 350, 215), 16, 16, skia.Paint(AntiAlias=True, Color=color(_mix(body, "#000000", 0.14))))
    cv.drawRoundRect(skia.Rect.MakeXYWH(325, 420, 350, 215), 16, 16, skia.Paint(AntiAlias=True, Color=color(_mix(body, "#000000", 0.4)), Style=skia.Paint.kStroke_Style, StrokeWidth=3))


def laptop(v, body="#c9ced8", screen=("#0b2a66", "#ffd21a", "#f4b400", "#1d62c9"), angle=108, old=False, parts=("base", "lid"), at=0.0):
    """A plain laptop, no maker's mark. Returns (print, glass): the body to be textured and the lit screen to lay over it."""
    th, lt = (0.10, 0.05) if old else (0.030, 0.014)
    a = math.radians(angle)
    up, inn = np.array([0, math.sin(a), math.cos(a)]), np.array([0, -math.cos(a), math.sin(a)])
    hinge = np.array([-0.5, at + th, -D / 2])

    def lid_face(cv, rect):
        cv.drawRoundRect(rect, 30, 30, skia.Paint(AntiAlias=True, Color=color("#6d6a62" if old else "#06080d")))
        if old:
            cv.drawRect(skia.Rect.MakeXYWH(95, 75, 810, 510), skia.Paint(Color=color("#1a1d22")))
            for i in range(5):
                cv.drawCircle(440 + i * 30, 640, 6, skia.Paint(AntiAlias=True, Color=color("#34322d")))

    def lid_back(cv, rect):
        cv.drawRoundRect(rect, 34, 34, skia.Paint(AntiAlias=True, Shader=_metal(1, D, body, 0.55)))

    def deck(cv, rect):
        cv.drawRoundRect(rect, 34, 34, skia.Paint(AntiAlias=True, Shader=_metal(1, D, body, 0.55)))
        _keys(cv, rect, body)

    def lid(cv, glass=False):
        o = hinge + up * D
        front = v.turn(inn)[2] > 0.02
        if glass:
            if front and not old:
                v.plane(cv, o + inn * lt, X, -up, 1, D)
                wallpaper(cv, skia.Rect.MakeXYWH(20, 20, 960, 640), screen)
                cv.drawRoundRect(skia.Rect.MakeXYWH(440, 14, 120, 26), 9, 9, skia.Paint(AntiAlias=True, Color=color("#06080d")))
                cv.restore()
        elif front:
            v.slab(cv, o, X, -up, inn, 1, D, lt, 0.034, body, lid_face)
        else:
            v.slab(cv, o + inn * lt, X, -up, -inn, 1, D, lt, 0.034, body, lid_back)

    def base(cv):
        v.slab(cv, (-0.5, at, -D / 2), X, Z, Y, 1, D, th, 0.034, body, deck)
        if not old:  # finger notch
            v.plane(cv, (-0.075, at + th * 1.02, D / 2 - 0.012), X, Z, 0.15, 0.014)
            cv.drawRoundRect(skia.Rect.MakeWH(150, 14), 7, 7, skia.Paint(AntiAlias=True, Color=color("#000000", 0.45)))
            cv.restore()

    def go(cv):
        behind = v.turn(up)[2] <= 0 or angle > 60
        for part in (("lid", "base") if behind and angle > 90 else ("base", "lid")):
            if part in parts:
                base(cv) if part == "base" else lid(cv)
    return draw(v.w, v.h, go), draw(v.w, v.h, lambda cv: lid(cv, True) if "lid" in parts else None)


def plate(v, y, paint, w=0.96, d=0.66, t=0.02, r=0.03, side="#8a909c"):
    """One flat part of a machine, lying at height y; paint(canvas, rect) draws its upper face."""
    return draw(v.w, v.h, lambda cv: v.slab(cv, (-w / 2, y, -d / 2), X, Z, Y, w, d, t, r, side, paint))


# ---------- the space

@lru_cache(8)
def _grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / w, y / h


@lru_cache(16)
def _backdrop(w, h, deep, lit, centre, reach):
    x, y = _grid(w, h)
    r = np.hypot((x - centre[0]) * 0.86, (y - centre[1]) * h / w * 0.62) / reach
    k = np.exp(-(r ** 2) * 1.5)[..., None]
    return (rgb(deep) * (1 - k) + rgb(lit) * k).astype(np.float32)


_COPIES = OrderedDict()  # (picture, level) -> its premultiplied copy, for pictures that are drawn frame after frame


def _smaller(im, level):
    """The picture with premultiplied alpha, halved `level` times."""
    key = (id(im), level)
    if key in _COPIES:
        _COPIES.move_to_end(key)
        return _COPIES[key][1]
    if level:
        a = _smaller(im, level - 1)
        out = cv2.resize(a, (max(1, a.shape[1] // 2), max(1, a.shape[0] // 2)), interpolation=cv2.INTER_AREA)
    else:
        out = np.empty(im.shape, np.float32)
        np.multiply(im[..., :3], im[..., 3:], out=out[..., :3], casting="unsafe")
        out[..., 3] = im[..., 3]
    _COPIES[key] = (weakref.ref(im, lambda _, k=key: _COPIES.pop(k, None)), out)  # a picture that is gone takes its copies with it
    while len(_COPIES) > 90:
        _COPIES.popitem(last=False)
    return out


class World:
    """cam: (x, y, zoom). An element at depth z (0 = the plane of the type, + further, - nearer) moves less or more than the camera.

    unit: pixels of this picture per unit of the scene. The same scene is drawn smaller for a preview by lowering it.
    """

    def __init__(self, w=1080, h=1920, cam=(0, 0, 1.0), deep="#040a18", lit="#12397e", centre=(0.5, 0.46), reach=0.62, unit=1.0, cover=False):
        self.w, self.h, self.unit = w, h, unit
        self.cam = (cam[0], cam[1], cam[2] * unit)
        self.cover = np.zeros((h, w), np.float32) if cover else None  # where anything has been placed
        self.px = _backdrop(w, h, deep, lit, tuple(centre), reach).copy()

    def add(self, im, x=0, y=0, z=0.0, scale=1.0, rot=0, alpha=1.0, blur=0.0, glow=0.0, tint=None, shadow=0.0, spread=26, smear=(0, 0)):
        """Place a picture with its middle at x, y (pixels from the middle of the frame). smear: motion blur in pixels, across and down."""
        cx, cy, zoom = self.cam
        blur, spread, smear = blur * self.unit, spread * self.unit, (smear[0] * self.unit, smear[1] * self.unit)
        f = zoom / (1 + z)
        k, g = scale * f, math.radians(rot)
        if k <= 1e-3 or alpha <= 0:
            return self
        h, w = im.shape[:2]
        c, s = math.cos(g) * k, math.sin(g) * k
        px, py = self.w / 2 + (x - cx) * f, self.h / 2 + (y - cy) * f
        # only the part of the frame that the picture, its shadow and its glow can reach
        hw, hh = (abs(c) * w + abs(s) * h) / 2, (abs(s) * w + abs(c) * h) / 2
        far = max(3 * blur + max(smear), 90 * f if shadow else 0, 10 * spread if glow else 0) + 4
        x0, x1 = max(0, int(px - hw - far)), min(self.w, int(px + hw + far) + 1)
        y0, y1 = max(0, int(py - hh - far)), min(self.h, int(py + hh + far) + 1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return self
        size, spot = (x1 - x0, y1 - y0), self.px[y0:y1, x0:x1]
        pre = _smaller(im, max(0, math.ceil(math.log2(0.7 / k))))  # keeps fine print from shimmering when small
        u, v = w / pre.shape[1], h / pre.shape[0]
        # pixel middles stay where they are, whatever the size of the copy
        m = np.array([[c * u, -s * v, px - x0 - c * w / 2 + s * h / 2 + c * (u - 1) / 2 - s * (v - 1) / 2],
                      [s * u, c * v, py - y0 - s * w / 2 - c * h / 2 + s * (u - 1) / 2 + c * (v - 1) / 2]], np.float32)
        q = cv2.warpAffine(pre, m, size, flags=cv2.INTER_LINEAR if k < 1 else cv2.INTER_CUBIC)
        if blur > 0.3:
            q = cv2.GaussianBlur(q, (0, 0), blur)
        if max(smear) > 2:
            q = cv2.blur(q, (int(max(1, smear[0])), int(max(1, smear[1]))), borderType=cv2.BORDER_CONSTANT)
        q = np.clip(q, 0, 1) * np.float32(alpha)
        if shadow:
            d = cv2.GaussianBlur(cv2.warpAffine(q[..., 3], np.float32([[1, 0, 10 * f], [0, 1, 26 * f]]), size), (0, 0), 22 * f)
            spot = spot * (1 - np.float32(shadow) * d[..., None])
        if glow:
            src = q[..., :3] if tint is None else q[..., 3:] * rgb(tint)
            shrink = lambda a: cv2.resize(a, (max(1, a.shape[1] // 4), max(1, a.shape[0] // 4)), interpolation=cv2.INTER_AREA)
            small = shrink(src)
            far_glow = cv2.resize(cv2.GaussianBlur(shrink(small), (0, 0), spread / 4), small.shape[1::-1], interpolation=cv2.INTER_CUBIC)
            wide = cv2.GaussianBlur(small, (0, 0), spread / 4) * 0.75 + far_glow * 0.6
            spot = spot + np.float32(glow) * cv2.resize(wide, size, interpolation=cv2.INTER_CUBIC) * (1 - 0.6 * q[..., 3:])
        self.px[y0:y1, x0:x1] = spot * (1 - q[..., 3:]) + q[..., :3]
        if self.cover is not None:
            self.cover[y0:y1, x0:x1] = np.maximum(self.cover[y0:y1, x0:x1], q[..., 3])
        return self

    def beam(self, pts, c="#ffd21a", power=0.8, soft=14):
        """A shaft of light: four corners from the middle of the frame, brightest at the first two."""
        cx, cy, f = self.cam
        q = [((x - cx) * f + self.w / 2, (y - cy) * f + self.h / 2) for x, y in pts]
        im = draw(self.w, self.h, lambda cv: cv.drawPath(skia.Path.Polygon([skia.Point(*p) for p in q], True), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(q[0][0], q[0][1]), skia.Point(q[0][0], q[2][1])], [color(c, 0.95), color(c, 0.35)]))))
        self.px = self.px + cv2.GaussianBlur(im[..., :3] * im[..., 3:], (0, 0), soft * self.unit) * np.float32(power)
        return self


@lru_cache(8)
def _grain(w, h, seed):
    return np.random.default_rng(seed).normal(0, 1, (h, w, 1)).astype(np.float32)


@lru_cache(4)
def _corners(w, h, vignette):
    x, y = _grid(w, h)
    return (1 - vignette * _smooth((np.hypot((x - 0.5) * 1.05, (y - 0.5) * 1.12) - 0.28) / 0.52))[..., None].astype(np.float32)


def rush(p, zoom=0.0, move=(0, 0)):
    """Blur of a fast camera: zoom is the change of size during the exposure, move the pixels travelled across and down."""
    h, w = p.shape[:2]
    if zoom > 0.01:
        s = cv2.resize(p, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        n = min(16, 4 + int(zoom * 40))
        acc = np.zeros_like(s)
        for i in range(n):
            k = 1 + zoom * (i / (n - 1) - 0.5)
            acc += cv2.warpAffine(s, np.float32([[k, 0, w / 4 * (1 - k)], [0, k, h / 4 * (1 - k)]]), (w // 2, h // 2), borderMode=cv2.BORDER_REPLICATE)
        mix = min(1, zoom * 12)
        p = p * (1 - mix) + cv2.resize(acc / n, (w, h)) * mix
    if max(move) > 2:
        p = cv2.blur(p, (int(max(1, move[0])), int(max(1, move[1]))), borderType=cv2.BORDER_REPLICATE)
    return p


def finish(world, light=1.0, vignette=0.80, grain=0.018, bloom=0.32, split=0.0, negative=False, seed=0, zoom=0.0, move=(0, 0)):
    """Camera blur, bloom, colour split towards the edges, dark corners, grain. Returns an 8 bit BGR frame."""
    u = world.unit
    p = np.clip(rush(world.px, zoom, (move[0] * u, move[1] * u)) * np.float32(light), 0, 2)
    h, w = p.shape[:2]
    small = cv2.resize(np.clip(p - 0.62, 0, 1), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    p = p + bloom * cv2.resize(cv2.GaussianBlur(small, (0, 0), 12 * u) + cv2.GaussianBlur(small, (0, 0), 3 * u) * 0.5, (w, h), interpolation=cv2.INTER_CUBIC)
    if split:
        for i, k in ((0, 1 + split), (2, 1 - split)):
            m = np.float32([[k, 0, w / 2 * (1 - k)], [0, k, h / 2 * (1 - k)]])
            p[..., i] = cv2.warpAffine(p[..., i], m, (w, h), borderMode=cv2.BORDER_REFLECT)
    p = p * _corners(w, h, vignette)
    p = p + np.float32(grain) * _grain(w, h, seed % 6)
    p = np.where(p > 0.8, 0.8 + 0.2 * np.tanh((p - 0.8) / 0.2), p)
    p = np.clip(p, 0, 1)
    if negative:
        p = 1 - p
    return (p[..., ::-1] * 255 + 0.5).astype(np.uint8)


def lift(full, clean):
    """The layer that turns `clean` into `full` with a normal blend: straight RGBA with the least alpha that still holds a legal colour."""
    a, b = (np.asarray(x, np.float32) / 255 for x in (full, clean))
    d = a - b
    # inside soft light the difference is grain: smooth it there, and keep the edges of letters as they are
    soft = cv2.GaussianBlur(d, (0, 0), 5)
    k = np.clip((cv2.GaussianBlur(np.abs(d - soft).max(2), (0, 0), 3) - 0.012) / 0.02, 0, 1)[..., None]
    d = soft + (d - soft) * k
    base = cv2.GaussianBlur(b, (0, 0), 5)
    base = base + (b - base) * k
    al = np.where(d > 0, d / np.maximum(1 - base, 1e-3), -d / np.maximum(base, 1e-3)).max(2)
    al = np.ceil(np.clip(np.where(al < 0.018, 0, al * 1.02), 0, 1) * 255) / 255
    c = np.clip(base + d / np.maximum(al, 1 / 255)[..., None], 0, 1) * (al > 0)[..., None]
    return np.rint(np.dstack([c, al]) * 255).astype(np.uint8)
