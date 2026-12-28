"""Free composition of a cover or a slide: inflated type, oversized things that run out of the picture, stickers, a chat, a search field.

A picture is a list of layers from back to front, each in pixels of the finished picture. Nothing here decides how a picture looks: the
idea comes from whoever writes the plan, and these are its building blocks. Every text is looked at again when the picture is finished, because a
covered dot turns an Arabic word into another one.
"""
import functools
import math

import cv2
import numpy as np
import skia

from mfs_core.errors import StudioError
from mfs_motion import dot
from mfs_motion.brand_scenes import color, paint
from mfs_type.fonts import is_arabic_char
from mfs_type.layout import cached, fit_size

KINDS = ("puff", "type", "pic", "tube", "ball", "ring", "sticker", "chat", "search", "arrow", "scribble", "rays", "halftone")
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
mix = dot.mix


def rgb(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def rect(x0, y0, x1, y1): return skia.Rect.MakeLTRB(x0, y0, x1, y1)
def _blur(s): return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)
def _base(text): return "rtl" if any(map(is_arabic_char, text)) else "ltr"
def _rows(text): return "\n".join(r.strip() for r in str(text).replace("|", "\n").split("\n") if r.strip())


# --- inflated type ------------------------------------------------------------------------------------------

def _swell(mask):
    """Height of a skin blown up inside the mask (float, 0 outside): the shape of a balloon with this outline."""
    levels = [mask]
    while min(levels[-1].shape) > 24:
        levels.append(cv2.resize(levels[-1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    u = np.zeros_like(levels[-1])
    for i, m in reversed(list(enumerate(levels))):
        u, f = cv2.resize(u, m.shape[::-1], interpolation=cv2.INTER_LINEAR), np.float32(4.0 ** i)
        k = np.array([[0, 0.25, 0], [0.25, 0, 0.25], [0, 0.25, 0]], np.float32)
        for _ in range(60 if i else 30):
            u = (cv2.filter2D(u, -1, k, borderType=cv2.BORDER_CONSTANT) + f) * m
    return np.sqrt(np.maximum(u, 0))


def _dots(mask):
    """[(label, x, y, r)] of the dots of Arabic letters, from right to left, and the labelled picture. The small sign in a kaf is no dot."""
    solid = (mask > 0.5).astype(np.uint8)
    n, lab, st, mid = cv2.connectedComponentsWithStats(solid)
    big, out = max((s[4] for s in st[1:]), default=1), []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not (30 < area < 0.2 * big and 0.7 < w / h < 1.45):
            continue
        edge = max(cv2.findContours((lab[y:y + h, x:x + w] == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)
        if len(edge) > 4 and cv2.contourArea(edge) > 0.93 * cv2.contourArea(cv2.convexHull(edge)):
            out.append((i, float(mid[i][0]), float(mid[i][1]), math.sqrt(area / math.pi)))
    return sorted(out, key=lambda d: -d[1]), lab


def _shaded(mask, base, deep, around, gloss=1.0):
    """The balloon in one or several colours (HxWx3), lit from the upper left like a studio picture. RGBA uint8, premultiplied."""
    u = cv2.GaussianBlur(_swell(mask), (0, 0), 1.2)
    ys, xs = np.gradient(u * 1.35)
    z = 1 / np.sqrt(xs ** 2 + ys ** 2 + 1)
    nx, ny = -xs * z, -ys * z
    lit = np.clip((0.78 - 0.50 * nx - 0.62 * ny + 0.60 * z) / 1.78, 0, 1)[..., None]  # reaches round to the shaded side
    dark, high = base * 0.55 + deep * 0.17 + around * 0.13, base + (1 - base) * 0.45  # the shade takes something of what stands around
    mid = base * 0.95
    x = np.where(lit < 0.72, dark + (mid - dark) * (lit / 0.72) ** 1.25, mid + (high - mid) * (np.clip(lit - 0.72, 0, 1) / 0.28) ** 1.4)
    step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    soft = step(-0.55 * nx - 0.80 * ny, 0.60, 0.80) * step(z, 0.24, 0.46) * step(-nx, -0.30, 0.10)  # the window in the skin
    back = step(0.62 * nx + 0.72 * ny, 0.72, 0.98) * 0.32  # light thrown back from below
    x = x + (1 - x) * (0.72 * gloss * soft)[..., None]
    x = x + (np.clip(base * 1.25 + 0.08, 0, 1) - x) * back[..., None]
    a = np.clip(mask, 0, 1)[..., None]
    return np.rint(np.dstack([np.clip(x, 0, 1) * a, a]) * 255).astype(np.uint8)


def _smooth(points, step):
    """Points `step` pixels apart on a soft curve through the given ones."""
    p = np.asarray(points, np.float64)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.cumsum([0, *(max(1e-6, np.hypot(*(v - u))) ** 0.5 for u, v in ((a, b), (b, c), (c, d)))])
        x = np.linspace(t[1], t[2], max(2, int(np.hypot(*(c - b)) * 1.3 / step)), endpoint=False)[:, None]
        mid = lambda u, v, i, j: ((t[j] - x) * u + (x - t[i]) * v) / (t[j] - t[i])
        ab, bc, cd = mid(a, b, 0, 1), mid(b, c, 1, 2), mid(c, d, 2, 3)
        out.append(mid(mid(ab, bc, 0, 2), mid(bc, cd, 1, 3), 1, 2))
    return np.vstack([*out, p[-2:-1]])


@functools.lru_cache(maxsize=16)
def _hose(points, r, base, deep, size):
    """A round rubber hose along the points, lit like the balloons; where it crosses itself the later part lies on top. RGBA uint8, premultiplied."""
    W, H = size
    base, deep, way = rgb(base), rgb(deep), _smooth(points, 3)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
    col, a, own, shade = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32), np.full((H, W), -1e9, np.float32), np.ones((H, W), np.float32)
    reach, high = 1.9 * r, base + (1 - base) * 0.45
    dark = base * 0.52 + deep * 0.16
    for i in range(len(way) - 1):
        (px, py), (qx, qy) = way[i], way[i + 1]
        x0, x1 = max(0, int(min(px, qx) - reach)), min(W, int(max(px, qx) + reach) + 2)
        y0, y1 = max(0, int(min(py, qy) - reach)), min(H, int(max(py, qy) + reach) + 2)
        n = math.hypot(qx - px, qy - py)
        if x0 >= x1 or y0 >= y1 or n < 1e-6:
            continue
        tx, ty = (qx - px) / n, (qy - py) / n
        X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32) - px, np.arange(y0, y1, dtype=np.float32) - py)
        along, off = X * tx + Y * ty, X * -ty + Y * tx
        end = np.where((i == 0) & (along < 0), along, 0) + np.where((i == len(way) - 2) & (along > n), along - n, 0)  # both ends are round
        d = np.hypot(off, end)
        here = (end != 0) | (along > -1.5) & (along < n + 1.5)
        box = np.s_[y0:y1, x0:x1]
        old = here & (own[box] > -1e8) & (far[i] - own[box] > 5 * r) & (d > r - 1)
        shade[box] = np.where(old, np.minimum(shade[box], 0.60 + 0.40 * np.clip((d - r) / (0.9 * r), 0, 1)), shade[box])
        on = here & (d < r + 0.5)
        if not on.any():
            continue
        nx, ny = (off * -ty + end * tx) / r, (off * tx + end * ty) / r
        z = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
        lit = np.clip((0.78 - 0.50 * nx - 0.62 * ny + 0.60 * z) / 1.78, 0, 1)[..., None]
        c = np.where(lit < 0.72, dark + (base - dark) * (lit / 0.72) ** 1.25, base + (high - base) * (np.clip(lit - 0.72, 0, 1) / 0.28) ** 1.4)
        gleam = np.clip(1 - np.abs(-0.50 * nx - 0.62 * ny - 0.46) / 0.13, 0, 1) ** 1.5 * (z > 0.3)
        c = c + (1 - c) * (0.62 * gleam)[..., None]
        edge = np.clip(r + 0.5 - d, 0, 1)
        own_ = far[i] - own[box] < 5 * r
        k = np.where(own_, np.where(edge >= a[box], 1, 0), edge)  # beside itself the hose is not blended twice
        k = np.where(on, k, 0)[..., None]
        col[box] = c * k + col[box] * (1 - k)
        a[box] = np.where(on, np.maximum(a[box], edge), a[box])
        shade[box] = np.where(on & (edge > 0.5), 1, shade[box])
        own[box] = np.where(on & (edge > 0.5), far[i], own[box])
    col = np.clip(col * shade[..., None], 0, 1)
    return np.rint(np.dstack([col * a[..., None], a]) * 255).astype(np.uint8)


def _image(px): return skia.Image.fromarray(np.ascontiguousarray(px), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()


class Painter:
    def __init__(self, B):
        self.B, self.c, self.pal = B, B.c, B.pal
        self.texts = []  # (text, before, after): how each text looked when it was written

    def col(self, name, default="ink"):
        name = name or default
        return {"white": "#ffffff", "black": "#000000", **self.pal}.get(name, name)

    def font(self, q, default="display"): return self.B.F.get(q.get("font", default), q.get("font", default))

    def _turned(self, box, turn):
        x0, y0, x1, y1 = box
        self.c.translate((x0 + x1) / 2, (y0 + y1) / 2)
        self.c.rotate(turn or 0)
        self.c.translate(-(x0 + x1) / 2, -(y0 + y1) / 2)

    def _fit(self, q, text, box, lh):
        w, h = box[2] - box[0], box[3] - box[1]
        spec = self.font(q)
        size = min(q.get("size", 9999), fit_size(text, spec, w, h, lh, wrap=False))
        lay = cached(text, spec, size, None, q.get("align", "center"), lh, base=_base(text))
        a, b, c, d = lay.bounds
        x = {"center": (box[0] + box[2]) / 2 - (a + c) / 2, "right": box[2] - c, "left": box[0] - a}[q.get("align", "center")]
        return lay, x, (box[1] + box[3]) / 2 - (b + d) / 2, size

    def puff(self, q):
        """Words like balloons. Their dots may have a colour of their own, and one of them may be missing."""
        text, box = _rows(q["puff"]), q["box"]
        lay, x, y, size = self._fit(q, text, box, q.get("lh", 1.12))
        pad = 60
        a, b, c, d = (int(v) for v in (x + lay.bounds[0] - pad, y + lay.bounds[1] - pad, x + lay.bounds[2] + pad, y + lay.bounds[3] + pad))
        s = skia.Surface(c - a, d - b)
        p = skia.Path()
        for u in lay.units:
            p.addPath(u.path, x + u.x - a, y + u.y - b)
        def drawn(draw):
            s.getCanvas().clear(0)
            draw(s.getCanvas())
            return s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3].astype(np.float32) / 255
        fat = q.get("fat", 0)
        dots, lab = _dots(drawn(lambda k: k.drawPath(p, paint("#ffffff"))))
        # the letters swell by `fat`; the dots become balls of their own, which never run into each other
        whole = drawn(lambda k: (k.drawPath(p, paint("#ffffff")), fat and k.drawPath(p, paint("#ffffff", 1, Style=skia.Paint.kStroke_Style, StrokeWidth=fat, StrokeJoin=skia.Paint.kRound_Join))))
        body, balls, ring = whole, [], None
        if dots:
            only = np.isin(lab, [i for i, *_ in dots]).astype(np.uint8)
            others = drawn(lambda k: k.drawPath(p, paint("#ffffff"))) * (1 - cv2.dilate(only, np.ones((5, 5), np.uint8)))
            body = cv2.dilate(others, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (fat // 2 * 2 + 1,) * 2)) if fat else others
            body = cv2.GaussianBlur(body, (0, 0), 0.7) if fat else body
            for j, (i, dx, dy, r) in enumerate(dots):
                near = min((math.hypot(dx - ex, dy - ey) for k, ex, ey, _ in dots if k != i), default=1e9)
                grown = min(r + 0.42 * fat, 0.49 * near)
                up = 0.42 * fat * (-1 if not others[int(max(0, dy - 4 * r)):int(dy), max(0, int(dx - r)):int(dx + r)].any() else 1)  # away from its letter
                balls.append((dx, dy + up, grown))
                if q.get("missing") == j:
                    ring = balls.pop()
        dots = [(0, *v) for v in balls]
        seen = self.B.pixels()[max(0, b):max(1, d), max(0, a):max(1, c)]
        around = np.median(seen.reshape(-1, 3), 0).astype(np.float32) / 255 if seen.size else rgb(self.pal["deep"])
        deep, one = rgb(self.pal["deep"]), np.ones((*body.shape, 3), np.float32)
        px = _shaded(body, one * rgb(self.col(q.get("color"), "light")), deep, around, q.get("gloss", 1.0)).astype(np.float32)
        if balls:
            top = _shaded(drawn(lambda k: [k.drawCircle(*v, paint("#ffffff")) for v in balls]), one * rgb(self.col(q.get("dots") or q.get("color"), "light")), deep, around, q.get("gloss", 1.0)).astype(np.float32)
            px = top + px * (1 - top[..., 3:] / 255)
        im = _image(np.rint(px).astype(np.uint8))
        cx, cy = (a + c) / 2, (b + d) / 2
        self.c.save()
        self._turned((a, b, c, d), q.get("turn"))
        if (sh := q.get("shadow", 0.35)) > 0:
            k = 0.05 * min(size, 500)
            self.c.drawImage(im, a + 0.5 * k, b + 1.3 * k, SMOOTH, skia.Paint(ImageFilter=skia.ImageFilters.Blur(0.9 * k, 0.9 * k), ColorFilter=skia.ColorFilters.Blend(color(self.pal["deep"], sh), skia.BlendMode.kSrcIn)))
        self.c.drawImage(im, a, b, SMOOTH, skia.Paint(AntiAlias=True))
        if ring and q.get("ghost", True):
            self._ring(a + ring[0], b + ring[1], 1.12 * ring[2], self.col(q.get("dots"), "hot"), max(9, 0.26 * ring[2]))
        self.c.restore()
        turn = math.radians(q.get("turn") or 0)
        self.B.places[q["puff"]] = [tuple(round(v) for v in (cx + (a + dx - cx) * math.cos(turn) - (b + dy - cy) * math.sin(turn), cy + (a + dx - cx) * math.sin(turn) + (b + dy - cy) * math.cos(turn), r)) for _, dx, dy, r in dots]
        return text, size

    def type(self, q):
        """Flat type."""
        text, box = _rows(q["type"]), q["box"]
        lay, x, y, size = self._fit(q, text, box, q.get("lh", 1.25))
        self.c.save()
        self._turned(box, q.get("turn"))
        for u in lay.units:
            self.c.save()
            self.c.translate(x + u.x, y + u.y)
            self.c.drawPath(u.path, paint(self.col(q.get("color"))))
            self.c.restore()
        self.c.restore()
        return text, size

    def pic(self, q):
        """A picture as large as its box, or larger than the whole frame. A photo gets round corners."""
        got = self.B.shelf.get(q["pic"], self.pal)
        im, (x0, y0, x1, y1) = got["image"], q["box"]
        k = min((x1 - x0) / im.width(), (y1 - y0) / im.height())
        w, h = im.width() * k, im.height() * k
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 if q.get("place") != "bottom" else y1 - h / 2
        r = rect(-w / 2, -h / 2, w / 2, h / 2)
        self.c.save()
        self.c.translate(cx, cy)
        self.c.rotate(q.get("turn", 0))
        self.c.scale(-1 if q.get("flip") else 1, 1)
        if (sh := q.get("shadow", 0.30)) > 0:
            s = 0.03 * min(max(w, h), 1200)
            self.c.save()
            self.c.translate(0.4 * s, s)
            self.c.drawImageRect(im, r, SMOOTH, skia.Paint(ImageFilter=skia.ImageFilters.Blur(0.8 * s, 0.8 * s), ColorFilter=skia.ColorFilters.Blend(color(self.pal["deep"], sh), skia.BlendMode.kSrcIn)))
            self.c.restore()
        if not got["cut"]:
            self.c.clipRRect(skia.RRect.MakeRectXY(r, q.get("round", 46), q.get("round", 46)), True)
        self.c.drawImageRect(im, r, skia.SamplingOptions(skia.CubicResampler.Mitchell()) if k > 1 else SMOOTH, skia.Paint(AntiAlias=True))
        self.c.restore()

    def tube(self, q):
        """A rubber hose through the points. It can draw a thing in one line, and run on from slide to slide."""
        r = q.get("wide", 44) / 2
        im = _image(_hose(tuple(map(tuple, q["tube"])), r, self.col(q.get("color"), "hot"), self.pal["deep"], (self.B.W, self.B.H)))
        if (sh := q.get("shadow", 0.32)) > 0:
            self.c.drawImage(im, 0.25 * r, 0.6 * r, SMOOTH, skia.Paint(ImageFilter=skia.ImageFilters.Blur(0.45 * r, 0.45 * r), ColorFilter=skia.ColorFilters.Blend(color(self.pal["deep"], sh), skia.BlendMode.kSrcIn)))
        self.c.drawImage(im, 0, 0)

    def ball(self, q):
        x, y, r = q["ball"]
        self.B.ball(x, y, r, self.col(q.get("color"), "hot"))

    def _ring(self, x, y, r, c, wide=None):
        n = 14
        dash = 2 * math.pi * r / n
        self.c.drawCircle(x, y, r, paint(c, 1, Style=skia.Paint.kStroke_Style, StrokeWidth=wide or max(5, 0.13 * r), StrokeCap=skia.Paint.kRound_Cap, PathEffect=skia.DashPathEffect.Make([0.5 * dash, 0.5 * dash], 0)))

    def ring(self, q):
        self._ring(*q["ring"], self.col(q.get("color"), "hot"), q.get("wide"))

    def sticker(self, q):
        """A label stuck on, a little crooked: pill, or a burst with points."""
        size, (x, y) = q.get("size", 56), q["at"]
        text = _rows(q["sticker"])
        lay = cached(text, self.font(q), size, None, "center", 1.2, base=_base(text))
        a, b, c, d = lay.bounds
        w, h = c - a + 1.25 * size, max(d - b, 0.62 * size) + 0.95 * size
        fill, ink = self.col(q.get("fill"), "white"), self.col(q.get("color"), "ink")
        p = skia.Path()
        if q.get("shape") == "burst":
            r, n = math.hypot(w, h) / 2 * 0.92, 18
            for i in range(2 * n):
                v = r * (1.13 if i % 2 else 0.98)
                (p.lineTo if i else p.moveTo)(v * math.cos(math.pi * i / n), v * math.sin(math.pi * i / n))
            p.close()
        else:
            p.addRoundRect(rect(-w / 2, -h / 2, w / 2, h / 2), h / 2 if "\n" not in text else 0.55 * size, h / 2 if "\n" not in text else 0.55 * size)
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(q.get("turn", 0))
        join = dict(Style=skia.Paint.kStrokeAndFill_Style, StrokeJoin=skia.Paint.kRound_Join, StrokeWidth=0.12 * size)
        self.c.save()
        self.c.translate(0, 0.16 * size)
        self.c.drawPath(p, paint(self.pal["deep"], 0.34, MaskFilter=_blur(0.2 * size), **join))
        self.c.restore()
        self.c.drawPath(p, paint(fill, 1, **join))
        for u in lay.units:
            self.c.save()
            self.c.translate(u.x - (a + c) / 2, u.y - (b + d) / 2)
            self.c.drawPath(u.path, paint(ink))
            self.c.restore()
        self.c.restore()
        return text, size

    def chat(self, q):
        """Messages under each other: {"me": text} from the reader, {"them": text}, {"them": "..."} for someone who is writing."""
        x0, y0, x1, y1 = q["box"]
        size, y = q.get("size", 58), y0
        said = []
        for m in q["chat"]:
            me = "me" in m
            text = _rows(m["me" if me else "them"])
            fill, ink = (self.col(q.get("mine"), "main"), self.col(q.get("mine_ink"), "white")) if me else (self.col(q.get("theirs"), "white"), self.col(q.get("theirs_ink"), "ink"))
            wait = text == "..."
            if wait:
                w, h, lay = 4.2 * size, 1.9 * size, None
            else:
                lay = cached(text, self.font(q, "display"), size, x1 - x0 - 3.2 * size, "right", 1.35, base=_base(text))
                a, b, c, d = lay.bounds
                w, h = c - a + 1.5 * size, max(d - b, 0.8 * size) + 1.15 * size
            X = x1 - w if me else x0  # in an Arabic chat too, one's own words stand on their own side
            r = min(0.95 * size, h / 2)
            p = skia.Path()
            p.addRoundRect(rect(X, y, X + w, y + h), r, r)
            tx, s = (X + w - 0.9 * r, 1) if me else (X + 0.9 * r, -1)
            t = skia.Path()
            t.moveTo(tx - s * 0.8 * r, y + h - 0.6 * r)
            t.quadTo(tx + s * 0.4 * r, y + h - 0.1 * r, tx + s * 1.15 * r, y + h + 0.16 * r)
            t.quadTo(tx + s * 0.75 * r, y + h - 0.4 * r, tx + s * 0.9 * r, y + h - 1.1 * r)
            t.close()
            p = skia.Op(p, t, skia.kUnion_PathOp) or p
            self.c.save()
            self.c.translate(0, 0.18 * size)
            self.c.drawPath(p, paint(self.pal["deep"], 0.22, MaskFilter=_blur(0.32 * size)))
            self.c.restore()
            self.c.drawPath(p, paint(fill))
            if wait:
                for i in range(3):
                    self.B.ball(X + w / 2 + (i - 1) * 1.05 * size, y + h / 2 - (0.16 * size if i == 1 else 0), 0.36 * size, self.col(q.get("dots"), "hot"))
            else:
                for u in lay.units:
                    self.c.save()
                    self.c.translate(X + 0.75 * size - a + u.x, y + h / 2 - (b + d) / 2 + u.y)
                    self.c.drawPath(u.path, paint(ink))
                    self.c.restore()
                said.append(text)
            y += h + 0.62 * size
        if y - 0.62 * size > y1:
            raise StudioError(f"The chat needs {y - y0 - 0.62 * size:.0f} px and its box has {y1 - y0}: fewer words, or a smaller size")
        return " / ".join(said), size

    def search(self, q):
        """A search field with what the reader would type."""
        x0, y0, x1, y1 = q["box"]
        h, text = y1 - y0, _rows(q["search"])
        R = rect(x0, y0, x1, y1)
        self.c.save()
        self._turned(q["box"], q.get("turn"))
        self.c.save()
        self.c.translate(0, 0.12 * h)
        self.c.drawRoundRect(R, h / 2, h / 2, paint(self.pal["deep"], 0.35, MaskFilter=_blur(0.16 * h)))
        self.c.restore()
        self.c.drawRoundRect(R, h / 2, h / 2, paint(self.col(q.get("fill"), "white")))
        pen = paint(self.col(q.get("dots"), "hot"), 1, Style=skia.Paint.kStroke_Style, StrokeWidth=0.075 * h, StrokeCap=skia.Paint.kRound_Cap)
        right = _base(text) == "rtl"
        gx, gy, g = (x1 - 0.55 * h) if right else (x0 + 0.55 * h), (y0 + y1) / 2 - 0.04 * h, 0.17 * h
        self.c.drawCircle(gx, gy, g, pen)
        self.c.drawLine(gx - 0.75 * g, gy + 0.75 * g, gx - 1.7 * g, gy + 1.7 * g, pen)
        box = (x0 + 0.65 * h, y0 + 0.2 * h, x1 - 1.05 * h, y1 - 0.2 * h) if right else (x0 + 1.05 * h, y0 + 0.2 * h, x1 - 0.65 * h, y1 - 0.2 * h)
        lay, x, y, size = self._fit({**q, "align": "right" if right else "left", "size": 0.42 * h}, text, box, 1.2)
        for u in lay.units:
            self.c.save()
            self.c.translate(x + u.x, y + u.y)
            self.c.drawPath(u.path, paint(self.col(q.get("color"))))
            self.c.restore()
        cx = x + lay.bounds[0] - 0.14 * h if right else x + lay.bounds[2] + 0.14 * h  # the cursor
        self.c.drawLine(cx, y0 + 0.28 * h, cx, y1 - 0.28 * h, paint(self.col(q.get("dots"), "hot"), 1, Style=skia.Paint.kStroke_Style, StrokeWidth=0.035 * h, StrokeCap=skia.Paint.kRound_Cap))
        self.c.restore()
        return text, size

    def arrow(self, q):
        """An arrow drawn by hand."""
        x0, y0, x1, y1 = q["arrow"]
        b, w = q.get("bend", 0.28), q.get("wide", 12)
        mx, my = (x0 + x1) / 2 - b * (y1 - y0), (y0 + y1) / 2 + b * (x1 - x0)
        pen = paint(self.col(q.get("color"), "hot"), 1, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        p = skia.Path()
        p.moveTo(x0, y0)
        p.quadTo(mx, my, x1, y1)
        a = math.atan2(y1 - my, x1 - mx)
        for s in (2.55, -2.45):
            p.moveTo(x1 + 4.2 * w * math.cos(a + s), y1 + 4.2 * w * math.sin(a + s))
            p.lineTo(x1, y1)
        self.c.drawPath(p, pen)

    def scribble(self, q):
        """A marker line under something, or round it with "round": true."""
        x0, y0, x1, y1 = q["scribble"]
        w, p = q.get("wide", 12), skia.Path()
        if q.get("round"):
            for i in range(0, 421, 6):
                a, k = math.radians(i - 110), 1 + 0.045 * math.sin(math.radians(i) * 1.3) + 0.0003 * i
                (p.lineTo if i else p.moveTo)((x0 + x1) / 2 + k * (x1 - x0) / 2 * math.cos(a), (y0 + y1) / 2 + k * (y1 - y0) / 2 * math.sin(a))
        else:
            p.moveTo(x1, y0)
            p.quadTo((x0 + x1) / 2, y0 - 0.5 * (y1 - y0), x0, y0 + 0.3 * (y1 - y0))
            p.quadTo((x0 + x1) / 2, y0 + 0.35 * (y1 - y0), x1 - 0.18 * (x1 - x0), y1)
        self.c.drawPath(p, paint(self.col(q.get("color"), "hot"), 1, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))

    def rays(self, q):
        """Beams that run out from a point."""
        (x, y), n, R = q["rays"], q.get("n", 16), 2600
        p = skia.Path()
        for i in range(n):
            a = 2 * math.pi * i / n + math.radians(q.get("turn", 0))
            p.moveTo(x, y)
            p.lineTo(x + R * math.cos(a), y + R * math.sin(a))
            p.lineTo(x + R * math.cos(a + math.pi / n), y + R * math.sin(a + math.pi / n))
            p.close()
        self.c.drawPath(p, paint(self.col(q.get("color"), "white"), q.get("a", 0.10)))

    def halftone(self, q):
        """Printed dots that grow towards a corner or a side: from (x0, y0), where they are largest, to (x1, y1)."""
        x0, y0, x1, y1 = q["halftone"]
        g, L2, p = q.get("gap", 34), (x1 - x0) ** 2 + (y1 - y0) ** 2, skia.Path()
        for j in range(-1, int(self.B.H / g * 1.16) + 2):
            for i in range(-1, int(self.B.W / g) + 2):
                x, y = (i + 0.5 * (j % 2)) * g, j * g * 0.866
                k = 1 - ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2
                if k > 0.05:
                    p.addCircle(x, y, 0.56 * g * min(1.0, k))
        self.c.drawPath(p, paint(self.col(q.get("color"), "deep"), q.get("a", 0.18)))


def ground(B, q):
    """One strong colour, or a gradient from the upper left to the lower right, with the grain of print."""
    c = {"white": "#ffffff", **B.pal}
    names = q if isinstance(q, list) else [q]
    cols = [c.get(n, n) for n in names]
    if len(cols) == 1:
        cols = [mix(cols[0], "#ffffff", 0.07), mix(cols[0], B.pal["deep"], 0.10)]
    B.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0.1 * B.W, 0), skia.Point(0.9 * B.W, B.H)], [color(x, 1) for x in cols]), Dither=True))
    noise = np.random.default_rng(7).normal(0, 1, (B.H, B.W)).astype(np.float32)
    noise = np.clip(cv2.GaussianBlur(noise, (0, 0), 0.7) * 11, -24, 24)
    px = np.zeros((B.H, B.W, 4), np.uint8)
    a = np.abs(noise).astype(np.uint8)
    px[..., 3] = a
    px[noise > 0, :3] = a[noise > 0][:, None]
    B.c.drawImage(_image(px), 0, 0)


def compose(B, q):
    """Draw a composition onto the board. What is wrong with its texts goes to B.notes."""
    ground(B, q.get("ground", B.tone))
    P, look = Painter(B), []
    for i, x in enumerate(q["layers"]):
        kind = next(k for k in KINDS if k in x)
        before = B.pixels() if kind in ("puff", "type", "sticker", "chat", "search") else None
        got = getattr(P, kind)(x)
        if before is not None:
            look.append((got, before, B.pixels(), kind))
    return look


def seam(B, s):
    """Half a ball on both sides of a slide. Two halves meet at every swipe, whichever way the phone turns the pages."""
    for x in (0, B.W):
        B.ball(x, s["y"], s["r"], {**B.pal}.get(s.get("color", "hot"), s.get("color", "hot")))


def judge(B, look, safe):
    """[(level, message)] on the texts of a finished composition: covered, cropped, small, or too close to their ground."""
    from .social import SMALLEST, contrast
    end, out = B.pixels().astype(int), []
    for (text, size), before, after, kind in look:
        name = text.replace("\n", " ")
        # shadows are no part of a text
        ink = (np.abs(after.astype(int) - before.astype(int)).max(2) > (24 if kind == "type" else 60)).astype(np.uint8)
        gone = np.abs(end - after.astype(int)).max(2) > 40
        n, lab, st, _ = cv2.connectedComponentsWithStats(ink)
        total = np.bincount(lab.ravel(), minlength=n)
        lost = np.bincount(lab.ravel(), weights=gone.ravel(), minlength=n)
        big = [i for i in range(1, n) if total[i] > max(40, 0.01 * size * size)]
        if not big:
            out.append(("fail", f"'{name}' cannot be seen"))
            continue
        if any(lost[i] > 0.30 * total[i] for i in big):
            out.append(("warn", f"'{name}': a letter or a dot is covered"))
        if min(st[i][0] for i in big) < safe[0] or min(st[i][1] for i in big) < safe[1] or max(st[i][0] + st[i][2] for i in big) > safe[2] or max(st[i][1] + st[i][3] for i in big) > safe[3]:
            out.append(("warn" if kind == "puff" and len(name) < 3 else "fail", f"'{name}' reaches the part that is cropped"))
        if kind in ("puff", "type"):
            on = ink > 0
            v = contrast(np.median(after[on], 0) / 255, np.median(before[on], 0) / 255)
            if v < (1.8 if size > 150 * B.k else 2.6 if size > 70 * B.k else 3.8):
                out.append(("warn", f"'{name}' is hard to read on its ground (contrast {v:.1f}:1)"))
        if size < SMALLEST * B.k:
            out.append(("warn", f"'{name}' is small ({size:.0f} px)"))
    return out


NEEDS = {"puff": "box", "type": "box", "pic": "box", "sticker": "at", "chat": "box", "search": None}
SHAPES = {"box": 4, "at": 2, "ball": 3, "ring": 3, "arrow": 4, "scribble": 4, "rays": 2, "halftone": 4, "search": None}


def problems(q, where, pal, look):
    """What is wrong with a composition, in words. look(picture, where) checks a picture."""
    out = []
    names = {*pal, "white", "black"}
    good = lambda c: c in names or isinstance(c, str) and len(c) == 7 and c[0] == "#" and all(v in "0123456789abcdefABCDEF" for v in c[1:])
    g = q.get("ground", "main")
    out += [f"{where}: unknown colour '{c}'" for c in (g if isinstance(g, list) else [g]) if not good(c)]
    for i, x in enumerate(q["layers"], 1):
        w, kinds = f"{where}.layer {i}", [k for k in KINDS if k in x]
        if len(kinds) != 1:
            out.append(f"{w}: a layer is one of {', '.join(KINDS)}")
            continue
        k = kinds[0]
        if k == "tube":
            if not isinstance(x["tube"], list) or len(x["tube"]) < 2 or any(not isinstance(p, list) or len(p) != 2 or not all(isinstance(n, (int, float)) for n in p) for p in x["tube"]):
                out.append(f"{w}: tube is a list of 2 or more points [x, y]")
            out += [f"{w}: unknown colour '{x['color']}'"] if x.get("color") and not good(x["color"]) else []
            continue
        for key in ("box" if k == "search" else NEEDS.get(k, k),):
            v = x.get(key)
            if not isinstance(v, list) or len(v) != SHAPES[key] or not all(isinstance(n, (int, float)) for n in v):
                out.append(f"{w}: {key} needs {SHAPES[key]} numbers")
            elif key == "box" and (v[2] <= v[0] or v[3] <= v[1]):
                out.append(f"{w}: box is x0, y0, x1, y1")
        out += [f"{w}: unknown colour '{x[c]}'" for c in ("color", "fill", "dots", "mine", "theirs", "mine_ink", "theirs_ink") if x.get(c) and not good(x[c])]
        if k == "pic":
            look(x["pic"], w)
        elif k in ("puff", "type", "sticker", "search") and not str(x[k]).strip():
            out.append(f"{w}: needs a text")
        elif k == "puff" and "گ" in x[k]:
            out.append(f"{w}: the strokes of گ turn into a dot when they are inflated; write another word, or use type")
        elif k == "chat" and (not x["chat"] or any(len({"me", "them"} & set(m)) != 1 for m in x["chat"])):
            out.append(f"{w}: a message is {{\"me\": text}} or {{\"them\": text}}")
    return out
