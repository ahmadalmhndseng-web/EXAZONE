"""Brush, crayon and paper for the drawn tale (style 27): shapes that look painted by hand and tremble a little, as a drawing does that is drawn anew for every picture.

Lengths are units of an upright picture 1080 wide and 1920 high. y points down. Gouache with pooled edges, dry pastel streaks and the trembling line follow the idea of the
illustration engine of video-explainer (Peter Yang, MIT licence); this is a new implementation for Skia.
"""
import functools
import math

import numpy as np
import skia

TILE = 512


def rgb(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
def hexa(c): return "#" + "".join(f"{int(max(0, min(1, v)) * 255 + .5):02x}" for v in c)
def mix(a, b, k): return hexa(x + (y - x) * k for x, y in zip(rgb(a), rgb(b)))
def dark(c, k=.3): return mix(c, "#1b1030", k)
def light(c, k=.3): return mix(c, "#fff4dc", k)
def lum(c): return sum(k * v for k, v in zip((.2126, .7152, .0722), (x ** 2.2 for x in rgb(c))))


def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ez(x): x = cl(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k


def pop(x):
    """0 to 1 with a small jump over the mark."""
    x = cl(x)
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2 if x < 1 else 1.


# --- paper and pigment: tiles that repeat without a seam -----------------------------------------------------------------

def _noise(seed, sx, sy):
    f = np.fft.rfft2(np.random.default_rng(seed).normal(size=(TILE, TILE)))
    y, x = np.fft.fftfreq(TILE)[:, None], np.fft.rfftfreq(TILE)[None]
    n = np.fft.irfft2(f * np.exp(-2 * math.pi ** 2 * ((sx * x) ** 2 + (sy * y) ** 2)), (TILE, TILE))
    return (n - n.mean()) / n.std()


@functools.lru_cache(maxsize=8)
def _alpha(kind):
    s = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    if kind == "cloud":  # pigment that settled unevenly
        v = s(_noise(1, 46, 38) + .5 * _noise(2, 15, 13), -1.3, 1.8)
    elif kind == "streak":  # dry pastel, drawn along x
        v = s(_noise(3, 60, 1.7) + .55 * _noise(4, 2.0, 1.1), .15, 1.6)
    elif kind == "tooth":  # paper that shows through
        v = s(_noise(5, 1.15, 1.15) + .35 * _noise(6, 8, 8), .95, 2.0)
    else:  # crayon: covers, with holes
        v = s(_noise(7, 1.5, 1.5) + .4 * _noise(8, 7, 5), -.95, -.05)
    a = (v * 255 + .5).astype(np.uint8)
    return skia.Image.fromarray(np.dstack([a, a, a, a]), colorType=skia.kRGBA_8888_ColorType)


def colour(c, a=1.): return skia.Color4f(*rgb(c), a)


# --- shapes --------------------------------------------------------------------------------------------------------------

def curve(pts, closed=False, tight=.5):
    """A smooth line through points."""
    p, n = skia.Path(), len(pts)
    at = (lambda i: pts[i % n]) if closed else (lambda i: pts[max(0, min(n - 1, i))])
    p.moveTo(*pts[0])
    for i in range(n if closed else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        u, v, w = (max(1e-3, math.dist(*q)) for q in ((a, b), (b, c), (c, d)))  # uneven steps must not bulge
        k, m = tight * .36 * v / (u + v), tight * .36 * v / (v + w)
        p.cubicTo(b[0] + (c[0] - a[0]) * k, b[1] + (c[1] - a[1]) * k, c[0] - (d[0] - b[0]) * m, c[1] - (d[1] - b[1]) * m, c[0], c[1])
    if closed:
        p.close()
    return p


def blob(*pts): return curve(pts, True, 1.)
def bow(*pts): return curve(pts, False, 1.)


def poly(*pts, close=True):
    p = skia.Path()
    p.addPoly([skia.Point(*map(float, q)) for q in pts], close)
    return p


def oval(x, y, rx, ry=None, turn=0.):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(-rx, -(ry or rx), rx, ry or rx))
    p.transform(skia.Matrix.RotateDeg(turn).postTranslate(x, y))
    return p


def rect(x, y, w, h, r=0.):
    p = skia.Path()
    p.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    return p


def arch(x, y, w, h):
    """A door or a window with a round top, standing on y + h."""
    r = w / 2
    p = skia.Path()
    p.moveTo(x, y + h); p.lineTo(x, y + r); p.arcTo(skia.Rect.MakeXYWH(x, y, w, w), 180, 180, False); p.lineTo(x + w, y + h); p.close()
    return p


def star(x, y, r, n=5, inner=.45, turn=-90):
    return poly(*[(x + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(turn + 180 / n * i)), y + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(turn + 180 / n * i))) for i in range(2 * n)])


def thick(path, w):
    out = skia.Path()
    skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join).getFillPath(path, out)
    return skia.Simplify(out) or out


def moved(path, x=0., y=0., k=1., turn=0.):
    p = skia.Path(path)
    p.transform(skia.Matrix.Scale(k, k).postRotate(turn).postTranslate(x, y))
    return p


class Pen:
    """Paints on a canvas. `boil` counts the drawings: the same shape is never drawn twice in quite the same way."""

    def __init__(self, canvas, boil=0, seed=1):
        self.c, self.boil, self.n = canvas, boil, seed * 101

    def _shake(self, step, far):
        self.n += 1
        return skia.DiscretePathEffect.Make(step, far, (self.n * 7919 + self.boil * 104729) & 0x7fffffff)

    def _grain(self, kind, c, a, turn=0., size=1.):
        self.n += 1
        m = skia.Matrix.RotateDeg(turn).preTranslate(self.n * 37 % TILE, self.n * 61 % TILE).preScale(size, size)
        sh = _alpha(kind).makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), m)
        p = skia.Paint(AntiAlias=True, Shader=sh, ColorFilter=skia.ColorFilters.Blend(skia.Color4f(*rgb(c), 1.).toColor(), skia.BlendMode.kSrcIn))
        p.setAlphaf(a)
        return p

    def fill(self, path, c, turn=18., rough=1., edge=1., streak=1., size=1., cloud=1.):
        """A painted shape: flat gouache, uneven pigment, dry streaks, a darker rim where the paint dried."""
        fx = self._shake(17 * size, 2.0 * rough * size)
        p = skia.Paint(AntiAlias=True, Color4f=colour(c), PathEffect=fx)
        self.c.drawPath(path, p)
        for kind, k, a in (("cloud", dark(c, .34), .50 * cloud), ("streak", light(c, .42), .52 * streak), ("tooth", light(c, .7), .34)):
            q = self._grain(kind, k, a, turn, size)
            q.setPathEffect(fx)
            self.c.drawPath(path, q)
        if edge:
            self.c.save()
            self.c.clipPath(path, True)
            q = self._grain("crayon", dark(c, .42), .42 * edge, turn, size)
            q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(13 * size); q.setPathEffect(fx)
            self.c.drawPath(path, q)
            self.c.restore()

    def flat(self, path, c, a=1., blur=0.):
        p = skia.Paint(AntiAlias=True, Color4f=colour(c, a))
        if blur:
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        self.c.drawPath(path, p)

    def line(self, path, c, w=7., a=1.):
        """A crayon line: dense in the middle, torn at the rim."""
        fx = self._shake(11, .9 + w * .05)
        p = skia.Paint(AntiAlias=True, Color4f=colour(c, .72 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=w * .72, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, PathEffect=fx)
        self.c.drawPath(path, p)
        q = self._grain("crayon", c, a)
        q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w * 1.25); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); q.setPathEffect(fx)
        self.c.drawPath(path, q)

    def rub(self, path, c, a=.6, blur=9., turn=30., inside=None):
        """Pastel rubbed on softly: cheeks, shadows, light. `inside` keeps it within another shape."""
        self.c.save()
        if inside is not None:
            self.c.clipPath(inside, True)
        p = self._grain("crayon", c, a, turn)
        if blur:
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        self.c.drawPath(path, p)
        self.c.restore()

    def hatch(self, path, c, a=.6, turn=20.):
        q = self._grain("streak", c, a, turn, 1.4)
        self.c.drawPath(path, q)

    def inside(self, path): return _Clip(self.c, path)
    def outside(self, path): return _Clip(self.c, path, skia.ClipOp.kDifference)
    def at(self, x=0., y=0., k=1., turn=0., flip=False): return _Move(self.c, x, y, k, turn, flip)


class _Clip:
    def __init__(self, c, path, op=skia.ClipOp.kIntersect): self.c, self.p, self.op = c, path, op
    def __enter__(self): self.c.save(); self.c.clipPath(self.p, self.op, True)
    def __exit__(self, *_): self.c.restore()


class _Move:
    def __init__(self, c, x, y, k, turn, flip): self.c, self.v = c, (x, y, k, turn, flip)

    def __enter__(self):
        x, y, k, turn, flip = self.v
        self.c.save(); self.c.translate(x, y); self.c.rotate(turn); self.c.scale(-k if flip else k, k)

    def __exit__(self, *_): self.c.restore()
