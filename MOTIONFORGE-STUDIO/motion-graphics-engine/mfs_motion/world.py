"""The one world style: every scene stands somewhere on one large ground, and a camera travels over it without a cut.

One timeline layer of type "world" and kind "world" is the whole film; one of kind "end" is the card it closes on. Units: 1080 to the
short side of the frame, y down. Places on the ground are in units from the first station; seconds are counted from the layer's start.

  stations  [{"kind", "t" when it begins, "out" when the camera leaves, "x", "y", "box": [left, top, right, bottom] around x, y, ..}]
            with any of: thing, button, cursor, frame, ring, steps, route, band (see the functions of those names in Station)
  words     [{"at": station, "text", "font", "size", "x", "y" from the station's middle, "t", "times" per word, "end", "move", "tone"}]
  links     [{"kind": "line"|"dash"|"band", "p": [[x, y] x 4], "a", "b" when it is drawn, "off" when it is wiped away}]
  camera    {"start": [x, y, zoom, turn], "moves": [{"a", "b", "to": [x, y, zoom, turn], "via": [[x, y], [x, y]]}]}: moves may overlap
"""
import math
import unicodedata
from functools import lru_cache

import cv2
import numpy as np
import skia

from mfs_core.paths import PROPS
from mfs_type.fonts import is_arabic_char
from mfs_type.layout import ENDS, cached, shape_word

from . import brand_scenes as B
from .brand_scenes import blurred, paint, put, rect, sized, soft
from .collage import _mix
from .ease import clamp, glide
from .ease import progress as P

KINDS = ("world", "end")
MOVES = ("rise", "emerge", "letters", "count", "rail", "curve", "still")
TONES = ("ink", "soft", "hot", "ground")
COLOURS = ("ground", "ink", "hot", "line")
LINKS = ("line", "dash", "band")
ACTS = ("rise", "swing", "open", "spin", "flip", "ink", "look")
ICONS = ("bulb", "eye", "clock", "chip", "pin", "tag", "phone", "chat", "bag", "star", "check", "box", "laptop", "heart")
LETTER = 0.07  # seconds from letter to letter of a name
LOOP = 23  # frames after which the lines in the ground repeat, as measured on the reference
# sheets of rendered objects: frames, columns, width and height of one frame
SHEETS = {"clock": (48, 8, 346, 452), "laptop": (64, 8, 620, 419), "book": (24, 6, 617, 522), "eye": (32, 8, 520, 520)}

stage, layout, to_frame = B.stage, B.layout, B.to_frame


def shades(pal):
    g, ink = pal["ground"], pal["ink"]
    return {**pal, "dark": _mix(g, "#000000", 0.38), "low": _mix(g, "#ffffff", 0.13), "soft": _mix(ink, g, 0.10), "raised": _mix(g, "#ffffff", 0.10), "edge": _mix(g, "#ffffff", 0.45)}


# --- type -----------------------------------------------------------------------------------------------------

def joint(word):
    """Where a word can be drawn out: the last place where two Arabic letters join. None if there is none."""
    for i in range(len(word) - 1, 0, -1):
        a, b = word[i - 1], word[i]
        if is_arabic_char(a) and is_arabic_char(b) and a.isalpha() and b.isalpha() and a not in ENDS and b != "ء" and not (a == "ل" and b in "اأإآ") and not unicodedata.combining(b):
            return i
    return None


@lru_cache(256)
def pieces(word, font, size):
    """(first part, last part, width of each, top and bottom of the stroke that joins them) of a word that is drawn out, or None."""
    i = joint(word)
    if i is None or " " in word:
        return None
    k = size / 1000

    def part(text):
        ps, adv = shape_word(text, font, "rtl")
        out = skia.Path()
        for p, x, _ in ps:
            out.addPath(p, skia.Matrix.Scale(k, k).preTranslate(x, 0))
        return out, adv * k
    (head, a), (tail, b), (bar, _) = part(word[:i] + "ـ"), part("ـ" + word[i:]), part("ـ")
    r = bar.computeTightBounds()
    return head, tail, a, b, r.top(), r.bottom(), r.width()


@lru_cache(256)
def drawn_out(word, font, size, width):
    """One word made as wide as asked by lengthening the stroke between two of its letters. Returns (path, width)."""
    q = pieces(word, font, size)
    if not q or q[2] + q[3] - q[6] >= width:
        return None
    head, tail, a, b, top, bottom, w = q
    path = skia.Path(tail)
    bar = skia.Path()
    bar.addRect(rect(b - 0.6 * w, top, width - a + 0.6 * w, bottom))
    far = skia.Path()
    far.addPath(head, width - a, 0)
    for p in (bar, far):
        path = skia.Op(path, p, skia.PathOp.kUnion_PathOp)
    return path, width


def units(q):
    """([(outline, x, y, number of the word)], ink box) of a line, before it is placed."""
    q = sized(q)
    if q.get("stretch"):
        if got := drawn_out(q["text"], q["font"], q["size"], q["stretch"]):
            b = got[0].computeTightBounds()
            return [(got[0], 0.0, 0.0, 0)], (b.left(), b.top(), b.right(), b.bottom())
    L = cached(q["text"], q["font"], q["size"], None, "center", letters=q["move"] == "letters", tracking=0.10 if q["move"] == "letters" else 0.0, word_space=0.24)
    return [(u.path, u.x, u.y, n if q["move"] == "letters" else u.word) for n, u in enumerate(L.units)], L.bounds


def word_box(q):
    _, (a, b, c, d) = units(q)
    return [q["x"] - (c - a) / 2, q["y"] - (d - b) / 2, q["x"] + (c - a) / 2, q["y"] + (d - b) / 2]


@lru_cache(64)
def _flat(path_key, step):
    """The outlines of a line of type as many short straight pieces, so that they can be bent."""
    text, font, size = path_key
    L = cached(text, font, size, None, "center", word_space=0.24)
    out = []
    for u in L.units:
        m, more = skia.PathMeasure(u.path, True), True
        while more:
            n = max(4, int(m.getLength() / step))
            at = [m.getPosTan(m.getLength() * i / n) for i in range(n)]
            if m.getLength() > 0:
                out.append(np.float32([[p.x() + u.x, p.y() + u.y] for p, _ in at]))
            more = m.nextContour()
    return out, L.bounds


def bent(q, points):
    """A line of type along a curve. points: an even walk along the curve, (n, 2), one unit apart, right to left for Arabic."""
    pts, b = _flat((q["text"], q["font"], q["size"]), 5.0)
    d = np.gradient(points, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    way = np.stack([-d[:, 1], d[:, 0]], 1)
    path, mid = skia.Path(), (b[1] + b[3]) / 2
    for c in pts:
        s = np.clip(q.get("from_", 0) + c[:, 0] - b[0], 0, len(points) - 1)
        i = s.astype(int)
        f = (s - i)[:, None]
        j = np.minimum(i + 1, len(points) - 1)
        at, up = points[i] * (1 - f) + points[j] * f, way[i] * (1 - f) + way[j] * f
        path.addPoly([skia.Point(float(x), float(y)) for x, y in at + up * (c[:, 1:] - mid)], True)
    return path


def curve(p, n=400):
    """An even walk along a cubic curve, one unit from point to point."""
    u = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.float64(q) for q in p)
    x = (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])
    m = np.arange(0, s[-1], 1.0)
    return np.stack([np.interp(m, s, x[:, 0]), np.interp(m, s, x[:, 1])], 1)


# --- the camera ------------------------------------------------------------------------------------------------------

def _bez(p, u):
    a, b, c, d = p
    return [(1 - u) ** 3 * a[i] + 3 * (1 - u) ** 2 * u * b[i] + 3 * (1 - u) * u * u * c[i] + u ** 3 * d[i] for i in (0, 1)]


def view(L, t):
    """(x, y, zoom, turn) of the camera. Moves add up, so one may begin before the last has come to rest."""
    cam = L["camera"]
    v = [cam["start"][0], cam["start"][1], math.log(cam["start"][2]), cam["start"][3]]
    p = list(v)
    for m in cam["moves"]:
        to = [m["to"][0], m["to"][1], math.log(m["to"][2]), m["to"][3]]
        if t > m["a"]:
            e = glide(clamp((t - m["a"]) / max(m["b"] - m["a"], 1e-3)))
            if m.get("via"):
                x, y = _bez([p[:2], *m["via"], to[:2]], e)
                v[0] += x - p[0]
                v[1] += y - p[1]
            else:
                v[0] += e * (to[0] - p[0])
                v[1] += e * (to[1] - p[1])
            v[2] += e * (to[2] - p[2])
            v[3] += e * (to[3] - p[3])
        p = to
    # it is held by hand, not nailed down
    return v[0] + 5 * math.sin(0.8 * t + 1), v[1] + 7 * math.sin(0.63 * t), math.exp(v[2]) * (1 + 0.012 * math.sin(0.9 * t)), v[3]


def seen(L, box, t):
    """A box on the ground as the camera shows it, in units from the middle of the frame."""
    x, y, z, r = view(L, t)
    a = math.radians(r)
    q = [((px - x) * z, (py - y) * z) for px in (box[0], box[2]) for py in (box[1], box[3])]
    q = [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)) for u, v in q]
    return [min(u for u, _ in q), min(v for _, v in q), max(u for u, _ in q), max(v for _, v in q)]


def _on_ground(L, q):
    if L["kind"] == "end":
        return word_box(q)
    s, b = L["stations"][q["at"]], word_box(q)
    return [b[0] + s["x"], b[1] + s["y"], b[2] + s["x"], b[3] + s["y"]]


def word_at(L, q, t, size):
    return word_box(q) if L["kind"] == "end" else seen(L, _on_ground(L, q), t)


def at_rest(L, q):
    """The moment at which a line is there to be read: it has come up, and the camera has arrived."""
    b = q.get("end", L["end"] - L["start"])
    if L["kind"] == "end":
        return min(q["t"] + 0.4, b)
    s = L["stations"][q["at"]]
    came = max([m["b"] - 0.22 * (m["b"] - m["a"]) for m in L["camera"]["moves"] if m["a"] <= max(0.1, q["t"], *(q.get("times") or [0])) + 0.05 or m["to"][:2] == [s["x"], s["y"]]], default=0)
    return min(max(q["t"] + 0.3, came), b - 0.02)


def on_screen(L, q, size):
    """(box in the frame's pixels when it can be read, box on the ground)."""
    if L["kind"] == "end":
        return to_frame(word_box(q), size, 1.0), word_box(q)
    g = _on_ground(L, q)
    return to_frame(seen(L, g, at_rest(L, q)), size, 1.0), g


# --- the ground -------------------------------------------------------------------------------------------------------------

@lru_cache(LOOP)
def _contours(w, h, i):
    """Faint lines, like those of a map of heights, that flow and come back to where they were after LOOP frames."""
    a = 2 * math.pi * i / LOOP
    s = min(w, h)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / s
    f = np.sin(3.1 * x + 1.7 * y + 0.35 * math.sin(a)) + 0.8 * np.sin(-2.3 * x + 3.7 * y + 1.3 + 0.30 * math.cos(a)) + 0.45 * np.sin(6.1 * x - 2.2 * y + 0.5 * math.sin(a + 1)) + 0.3 * np.cos(4.4 * y + 3.0 * x + 0.45 * math.cos(a + 2))
    f *= 3.4
    gx, gy = cv2.Sobel(f, cv2.CV_32F, 1, 0, scale=0.125), cv2.Sobel(f, cv2.CV_32F, 0, 1, scale=0.125)
    d = np.abs(f - np.round(f)) / np.maximum(np.hypot(gx, gy), 1e-4)
    line = np.clip(1.25 - d * 540 / s, 0, 1)
    cy = (y - h / s / 2) / (h / s / 2)
    keep = np.clip(1.15 - 0.9 * np.abs(cy + 0.25 * np.sin(2 * x)), 0, 1)
    return skia.Image.fromarray(np.ascontiguousarray((255 * line * keep).astype(np.uint8)), skia.kAlpha_8_ColorType)


def ground(c, w, h, pal, f):
    """The ground belongs to the screen, not to the world: it does not move with the camera."""
    sh = skia.GradientShader.MakeLinear([skia.Point(0.92 * w, 0.02 * h), skia.Point(0.10 * w, 0.98 * h)], [B.color(q) for q in (pal["dark"], pal["ground"], pal["low"])], [0, 0.52, 1])
    c.drawPaint(skia.Paint(Shader=sh, Dither=True))
    im = _contours(max(2, w // 2), max(2, h // 2), f % LOOP)
    c.drawImageRect(im, rect(0, 0, w, h), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Color=B.color(pal["ink"], 0.075)))


# --- objects --------------------------------------------------------------------------------------------------------------------

@lru_cache(4)
def _sheet(name):
    return skia.Image.open(str(PROPS / f"world-{name}.webp")).toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


@lru_cache(72)
def prop(name, i, tint=None):
    """One frame of a rendered object. tint: the colour of what is grey in it, for a laptop in the colours a shop has."""
    n, cols, w, h = SHEETS[name]
    y, x = divmod(i % n, cols)
    px = _sheet(name)[y * h:(y + 1) * h, x * w:(x + 1) * w].astype(np.float32) / 255
    rgb, a = px[..., :3], px[..., 3:]
    if tint:
        hi, lo = rgb.max(2, keepdims=True), rgb.min(2, keepdims=True)
        grey = np.clip(1.5 - (hi - lo) / np.maximum(hi, 0.05) / 0.14, 0, 1)
        t = np.float32([int(tint[j:j + 2], 16) / 255 for j in (1, 3, 5)])
        rgb = rgb * (1 - grey) + np.clip(rgb * t * 1.12, 0, 1) * grey
    return B._image(np.dstack([rgb * a, a]))


@lru_cache(24)
def _inked(ident, step):
    """A picture that comes out of growing spots of ink: first all dark, then itself. step: 0 to 12."""
    px = B._pixels(B._live[ident])
    h, w = px.shape[:2]
    r = np.random.default_rng(4)
    f = sum(cv2.resize(r.random((n, n)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * g for n, g in ((5, 0.62), (11, 0.27), (23, 0.11)))
    lo, hi = np.percentile(f, (1, 99))
    f = np.clip((f - lo) / (hi - lo), 0, 1)
    m = np.clip(((step / 10) * 1.12 - f) * 22, 0, 1)[..., None]
    k = clamp((step - 5) / 7)
    return B._image(np.dstack([px[..., :3] * k + 0.035 * px[..., 3:] * (1 - k), px[..., 3]]) * m)


@lru_cache(8)
def _rim(ident, colour):
    """The outline of a sticker round a picture. Returns (image, its margin as a part of the width)."""
    a = B._pixels(B._live[ident])[..., 3]
    s = min(1.0, 700 / a.shape[1])
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    r = max(3, round(0.022 * a.shape[1]))
    a = cv2.copyMakeBorder(a, 2 * r, 2 * r, 2 * r, 2 * r, cv2.BORDER_CONSTANT)
    a = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (0, 0), 0.9)
    rgb = np.float32([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return B._image(np.dstack([a[..., None] * rgb, a])), 2 * r / (a.shape[1] - 4 * r)


def swing(c, w, h, yaw):
    """Turns what is drawn next about its upright axis, with the depth a lens gives."""
    a, eye = math.radians(yaw), 2.6 * max(w, h)

    def f(x, y):
        s = eye / (eye + x * math.sin(a))
        return skia.Point(x * math.cos(a) * s, y * s)
    m = skia.Matrix()
    q = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    if m.setPolyToPoly([skia.Point(*p) for p in q], [f(*p) for p in q]):
        c.concat(m)


def spring(d, time=0.42, over=1.0):
    return 0.0 if d <= 0 else 1 - math.exp(-7.5 * d / time) * (math.cos(6.2 * d / time) * over + 1 - over)


def stroke(col, a, w, **kw): return paint(col, a, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, **kw)


def icon(c, name, col, back):
    """A small drawing in a box of 100 units around 0, 0."""
    s, f = stroke(col, 1, 8), paint(col)
    line = lambda *p: c.drawLine(*p, s)
    if name == "bulb":
        p = skia.Path()
        p.addArc(rect(-27, -46, 27, 8), 130, 280)
        c.drawPath(p, s)
        for y in (18, 31):
            line(-12, y, 12, y)
        line(0, -4, 0, 8)
    elif name == "eye":
        p = skia.Path()
        p.moveTo(-46, 0)
        p.quadTo(0, -52, 46, 0)
        p.quadTo(0, 52, -46, 0)
        p.close()
        c.drawPath(p, f)
        c.drawCircle(0, 0, 18, paint(back))
        c.drawCircle(0, 0, 8, f)
    elif name == "clock":
        c.drawCircle(0, 4, 34, s)
        line(0, 4, 0, -14)
        line(0, 4, 13, 10)
        line(-40, -26, -24, -40)
        line(40, -26, 24, -40)
    elif name == "chip":
        c.drawRoundRect(rect(-26, -26, 26, 26), 7, 7, s)
        c.drawRoundRect(rect(-10, -10, 10, 10), 3, 3, f)
        for i in (-14, 0, 14):
            for q in ((i, -30, i, -43), (i, 30, i, 43), (-30, i, -43, i), (30, i, 43, i)):
                line(*q)
    elif name == "pin":
        p = skia.Path()
        p.moveTo(0, 46)
        p.cubicTo(-10, 22, -32, 8, -32, -14)
        p.arcTo(rect(-32, -46, 32, 18), 180, 180, False)
        p.cubicTo(32, 8, 10, 22, 0, 46)
        p.close()
        c.drawPath(p, f)
        c.drawCircle(0, -14, 12, paint(back))
    elif name == "tag":
        p = skia.Path()
        p.addPoly([skia.Point(*q) for q in ((-42, -6), (-4, -42), (38, -42), (38, 0), (2, 38))], True)
        c.drawPath(p, s)
        c.drawCircle(21, -25, 6, f)
    elif name == "phone":
        c.drawRoundRect(rect(-23, -44, 23, 44), 9, 9, s)
        line(-6, 30, 6, 30)
    elif name == "chat":
        c.drawRoundRect(rect(-42, -36, 42, 22), 18, 18, s)
        p = skia.Path()
        p.addPoly([skia.Point(*q) for q in ((-22, 22), (-22, 42), (0, 22))], True)
        c.drawPath(p, f)
        for x in (-18, 0, 18):
            c.drawCircle(x, -7, 5, f)
    elif name == "bag":
        c.drawRoundRect(rect(-34, -18, 34, 42), 8, 8, s)
        c.drawArc(rect(-17, -44, 17, -2), 180, 180, False, s)
    elif name == "star":
        p = skia.Path()
        p.addPoly([skia.Point(r * math.sin(i * math.pi / 5), -r * math.cos(i * math.pi / 5)) for i, r in ((i, 44 if i % 2 == 0 else 19) for i in range(10))], True)
        c.drawPath(p, paint(col, 1, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=7, StrokeJoin=skia.Paint.kRound_Join))
    elif name == "check":
        c.drawCircle(0, 0, 40, s)
        line(-16, 2, -4, 15)
        line(-4, 15, 19, -13)
    elif name == "box":
        c.drawRoundRect(rect(-38, -22, 38, 38), 5, 5, s)
        line(-38, -22, -26, -40)
        line(38, -22, 26, -40)
        line(-26, -40, 26, -40)
        line(0, -40, 0, 2)
    elif name == "laptop":
        c.drawRoundRect(rect(-32, -32, 32, 14), 5, 5, s)
        line(-46, 29, 46, 29)
    else:
        p = skia.Path()
        p.moveTo(0, 38)
        p.cubicTo(-66, -8, -34, -52, 0, -20)
        p.cubicTo(34, -52, 66, -8, 0, 38)
        c.drawPath(p, f)


def pointer(c, s=1.0):
    """The arrow of a mouse; its tip stands at 0, 0."""
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in ((0, 0), (0, 86), (20, 67), (34, 98), (50, 91), (36, 61), (63, 60))], True)
    c.save()
    c.scale(s, s)
    c.save()
    c.translate(5, 10)
    c.drawPath(p, blurred("#000000", 0.4, 8))
    c.restore()
    c.drawPath(p, paint("#ffffff"))
    c.drawPath(p, stroke("#14171c", 1, 6))
    c.restore()


# --- one place in the world -------------------------------------------------------------------------------------------------

class Station:
    def __init__(self, c, L, i, t, pal, image, words):
        self.c, self.L, self.i, self.s, self.t, self.pal, self.image, self.words = c, L, i, L["stations"][i], t, pal, image, words
        self.lines = [q for q in L["words"] if q["at"] == i]

    def draw(self):
        for part in ("route", "steps", "ring", "thing", "button", "frame"):
            if self.s.get(part):
                getattr(self, part)(self.s[part])
        if self.words:
            for q in self.lines:
                self.say(q)
        if self.s.get("cursor"):
            self.cursor(self.s["cursor"])

    # what stands here

    def thing(self, m):
        c, d, w, act = self.c, self.t - m["t"], m["w"], m.get("act", "rise")
        if d <= 0:
            return
        v, a = spring(d, 0.50, 0.7), clamp(d / 0.12)
        x, y, s, tilt = m.get("x", 0), m.get("y", 0) + 8 * math.sin(1.9 * d), 0.62 + 0.38 * v, m.get("tilt", 0) + 1.2 * math.sin(1.5 * d)
        if name := m.get("prop"):
            n, _, pw, ph = SHEETS[name]
            tint, f = None, int(30 * d)
            if name == "clock":
                f = round(23 * P(d, 0.02, 0.62, "out_cubic")) if d < 0.64 else 24 + int((d - 0.64) * 24) % 24
                x, s = x + (m.get("from", -620) * (1 - spring(d, 0.55, 0.45))), 1.0
            elif name == "laptop":
                f = round(27 * P(d, 0.10, 0.75, "in_out_cubic"))
                if turns := m.get("turns"):  # [[second it starts, colour it has afterwards], ..]: half a turn hides the change
                    tint = m.get("tint")
                    for at_, col in turns:
                        u = P(self.t, at_, m.get("spin", 0.62), "in_out_cubic")
                        if u > 0:
                            f = 28 + round(36 * u) % 36 if u < 1 else 27
                            tint = col if u > 0.5 else tint
                tint = tint or m.get("tint")
            elif name == "book":
                f = int(30 * d * m.get("speed", 1.0)) if d < m.get("rest", 99) else 0
            else:
                f = round(31 * P(d, m.get("wait", 0.10), 0.55, "in_out_cubic"))
                y, s = y + 460 * (1 - spring(d, 0.6, 0.35)), 1.0
            im, h = prop(name, f, tint), w * ph / pw
        else:
            im, tint = self.image(m["asset"]), None
            h = w * im.height() / im.width()
        c.save()
        c.translate(x, y)
        r = rect(-w / 2, -h / 2, w / 2, h / 2)
        if name in ("laptop", "clock", "book"):
            c.drawOval(rect(-0.40 * w, 0.36 * h, 0.40 * w, 0.50 * h), blurred("#000000", 0.34 * a, 0.045 * w))
        c.rotate(tilt if name != "eye" else 0)
        c.scale(s, s)
        if act == "ink" and not name:
            B._live[im.uniqueID()] = im
            if d > 0.42:  # the edge of a sticker closes round it when it is all there
                rim, k = _rim(im.uniqueID(), self.pal["ink"])
                e = 0.94 + 0.06 * spring(d - 0.42, 0.3)
                put(c, rim, rect(-w * (0.5 + k) * e, -h / 2 - k * w * e, w * (0.5 + k) * e, h / 2 + k * w * e), clamp((d - 0.42) / 0.07))
            put(c, _inked(im.uniqueID(), min(12, int(30 * d))) if d < 0.42 else im, r)
        elif act == "flip" and not name:
            yaw = 180 * P(self.t, m.get("turn", m["t"] + 0.35), 0.47, "in_out_cubic")
            swing(c, w, h, yaw + 14 * math.sin(1.3 * d) - 10)
            if yaw > 90:
                c.scale(-1, 1)
            soft(c, im, r, "#000000", 0.40 * a, 0.04)
            put(c, im, r, a)
            if 20 < yaw < 160:
                c.drawRect(r, paint("#000000", 0.45 * math.sin(math.radians(yaw))))
        else:
            if not name:
                soft(c, im, r, "#000000", 0.36 * a, 0.035)
            put(c, im, r, a)
        c.restore()

    def _press(self, t0, depth=0.12):
        """How large a button is while it is pressed at t0."""
        d = self.t - t0 if t0 is not None else -1
        return 1 - depth * (math.sin(math.pi * d / 0.20) if 0 < d < 0.20 else 0)

    def button(self, b):
        """A raised plate that grows out of a line. hot: in the colour that asks to be pressed. press: when that happens."""
        c, d = self.c, self.t - b["t"]
        if d <= 0:
            return
        k, h = 0.03 + 0.97 * spring(d, 0.46, 0.55), b["h"]
        w = b["w"] * k
        c.save()
        c.translate(b.get("x", 0), b["y"])
        c.scale(*[self._press(b.get("press"))] * 2)
        r, rad = rect(-w / 2, -h / 2, w / 2, h / 2), b.get("round", 26)
        c.drawRoundRect(r.makeOffset(0, 14), rad, rad, blurred("#000000", 0.38, 16))
        col = self.pal["hot"] if b.get("hot") else self.pal["ground"]
        sh = skia.GradientShader.MakeLinear([skia.Point(0, -h / 2), skia.Point(0, h / 2)], [B.color(_mix(col, "#ffffff", 0.10)), B.color(_mix(col, "#000000", 0.16))])
        c.drawRoundRect(r, rad, rad, skia.Paint(AntiAlias=True, Shader=sh))
        rim = skia.GradientShader.MakeLinear([skia.Point(0, -h / 2), skia.Point(0, h / 2)], [B.color(_mix(col, "#ffffff", 0.75)), B.color(_mix(col, "#ffffff", 0.05)), B.color(_mix(col, "#ffffff", 0.30))], [0, 0.5, 1])
        c.drawRoundRect(r.makeInset(2.5, 2.5), rad - 2, rad - 2, skia.Paint(AntiAlias=True, Shader=rim, Style=skia.Paint.kStroke_Style, StrokeWidth=5))
        c.restore()
        if b.get("press") is not None and 0 < (e := (self.t - b["press"]) / 0.45) < 1:  # the push runs outwards
            g = 90 * (1 - (1 - e) ** 3)
            c.drawRoundRect(rect(b.get("x", 0) - w / 2 - g, b["y"] - h / 2 - g, b.get("x", 0) + w / 2 + g, b["y"] + h / 2 + g), rad + g, rad + g, stroke(self.pal["hot"], 0.8 * (1 - e), 7))

    def cursor(self, m):
        """The mouse comes in and presses what stands at x, y."""
        d = self.t - m["t"]
        if d <= 0:
            return
        e = P(d, 0, max(0.2, m["press"] - m["t"] - 0.06), "out_cubic")
        x0, y0 = m.get("from", [360, 620])
        self.c.save()
        self.c.translate(m["x"] + (x0 - m["x"]) * (1 - e), m["y"] + (y0 - m["y"]) * (1 - e) + 60 * math.sin(math.pi * e))
        pointer(self.c, 1.25 * self._press(m["press"], 0.2) * clamp(d / 0.1))
        self.c.restore()

    def frame(self, m):
        """The dashed box a design program draws round what is chosen. It is drawn from one corner, all the way round."""
        d, (x0, y0, x1, y1) = self.t - m["t"], m["box"]
        if d <= 0:
            return
        c, p = self.c, skia.Path()
        p.addPoly([skia.Point(*q) for q in ((x1, y0), (x1, y1), (x0, y1), (x0, y0), (x1, y0))], False)
        e = P(d, 0, 0.75, "in_out_cubic")
        pm, out = skia.PathMeasure(p, False), skia.Path()
        pm.getSegment(0, pm.getLength() * e, out, True)
        c.drawPath(out, paint(self.pal["ink"], 0.9, Style=skia.Paint.kStroke_Style, StrokeWidth=5, PathEffect=skia.DashPathEffect.Make([18, 13], -40 * d)))
        for k, (x, y) in enumerate(((x1, y0), (x1, y1), (x0, y1), (x0, y0))):
            s = 13 * spring(d - 0.19 * k, 0.3)
            if s > 0:
                c.drawRect(rect(x - s, y - s, x + s, y + s), paint(self.pal["hot"]))

    def ring(self, m):
        """Sixty strokes that fill up with every number that is said."""
        c, d, n = self.c, self.t - m["t"], 60
        if d <= 0:
            return
        full = sum(P(self.t, q, 0.32, "out_cubic") for q in m["times"]) / len(m["times"]) * n
        for i in range(n):
            a, r = 2 * math.pi * i / n, m["r"]
            on = clamp(full - i)
            show = clamp((d - 0.006 * i) / 0.15)
            q = r * (1.0 + 0.05 * on)
            c.drawLine(q * math.sin(a) + m.get("x", 0), -q * math.cos(a) + m["y"], (r - 40) * math.sin(a) + m.get("x", 0), -(r - 40) * math.cos(a) + m["y"], stroke(self.pal["hot"] if on > 0.02 else self.pal["edge"], (0.35 + 0.65 * on) * show, 9 + 3 * on))

    def _stairs(self, m):
        """Points of the stairs, from the right to the left, and the way along them at which each tread is full."""
        w, h, pts, at_ = m["w"], m["h"], [(m["x"] + m["w"] * 1.9, m["y"])], []
        s = 0.0
        for k in range(len(m["items"])):
            x = m["x"] - k * w
            pts += [(x - w / 2, m["y"] + k * h)]
            s += (1.9 * w + w / 2) if k == 0 else h + w
            at_.append(s)
            if k < len(m["items"]) - 1:
                pts.append((x - w / 2, m["y"] + (k + 1) * h))
        x, y = pts[-1]
        return [*pts, (x, y + m.get("tail", 3 * h))], at_

    def steps(self, m):
        """A thick line that runs down a flight of stairs. On every tread stands a word cut out of it, and a sign above."""
        pts, full = self._stairs(m)
        keys = [(m["t"], 0.0)] + [(q["t"] + 0.14, f) for q, f in zip(m["items"], full)] + ([(m["leave"], full[-1] + m.get("tail", 3 * m["h"]))] if m.get("leave") else [])
        s = 0.0
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if self.t > a:
                d = max(0.18, min(b - a, 0.42))
                s = p + (q - p) * P(self.t, b - d, d, "in_out_cubic") if self.t > b - d else p
        if s <= 0:
            return
        c, p = self.c, skia.Path()
        p.addPoly([skia.Point(*q) for q in pts], False)
        pm, out = skia.PathMeasure(p, False), skia.Path()
        pm.getSegment(0, s, out, True)
        th = m["thick"]
        for g, a in ((1.9, 0.07), (1.45, 0.10)):
            c.drawPath(out, stroke(self.pal["hot"], a, th * g))
        c.drawPath(out, stroke(self.pal["hot"], 1, th))
        for k, q in enumerate(m["items"]):
            v = spring(self.t - q["t"] - 0.18, 0.40)
            if q.get("icon") and v > 0:
                c.save()
                c.translate(m["x"] - k * m["w"] + 0.03 * m["w"], m["y"] + k * m["h"] - th / 2 - 88)
                c.scale(*[1.25 * v] * 2)
                icon(c, q["icon"], self.pal["ink"], self.pal["ground"])
                c.restore()

    def route(self, m):
        """A way on a map: dashes run from stop to stop, a dot marks each, a pin falls on the last."""
        c, st = self.c, m["stops"]
        p = skia.Path()
        p.moveTo(*st[0])
        ends = [0.0]
        for (x0, y0), (x1, y1) in zip(st, st[1:]):
            p.cubicTo(x0, y0 + 0.62 * (y1 - y0), x1, y0 + 0.38 * (y1 - y0), x1, y1)
            ends.append(skia.PathMeasure(p, False).getLength())
        far = 0.0
        for a, b, t0, t1 in zip(ends, ends[1:], m["times"], m["times"][1:]):
            d = min(0.5, max(0.2, t1 - t0))
            far = a + (b - a) * P(self.t, t1 - d, d, "in_out_cubic") if self.t > t1 - d else far
        if far > 0:
            out = skia.Path()
            skia.PathMeasure(p, False).getSegment(0, far, out, True)
            for g, al in ((30, 0.10), (9, 1.0)):
                c.drawPath(out, stroke(self.pal["line"], al, g, PathEffect=skia.DashPathEffect.Make([26, 24], 0)))
        for (x, y), t0 in zip(st[:-1], m["times"]):
            r = 17 * spring(self.t - t0, 0.35)
            if r > 0:
                c.drawCircle(x, y, 1.9 * r, paint(self.pal["ink"], 0.22))
                c.drawCircle(x, y, r, paint(self.pal["ink"]))
        d = self.t - m["times"][-1] + 0.04
        if d > 0:
            x, y = st[-1]
            v = P(d, 0, 0.20, "in_cubic")
            if d > 0.18:
                for lag in (0.0, 0.16):
                    u = clamp((d - 0.18 - lag) / 0.7)
                    if 0 < u < 1:
                        c.drawOval(rect(x - 170 * u, y - 60 * u, x + 170 * u, y + 60 * u), stroke(self.pal["hot"], 1 - u, 7))
            c.save()
            c.translate(x, y - 420 * (1 - v))
            q = math.exp(-9 * max(0, d - 0.2)) * math.cos(26 * max(0, d - 0.2)) if d > 0.2 else 0
            c.scale(1.25 * (1 + 0.16 * q), 1.25 * (1 - 0.22 * q))
            from .pop_scenes import pin
            pin(c, self.pal["hot"])
            c.restore()

    # what is written here

    def _tone(self, q):
        col = {"ink": self.pal["ink"], "soft": self.pal["soft"], "hot": self.pal["hot"], "ground": self.pal["dark"]}[q.get("tone", "ink")]
        gone = P(self.t, self.s["out"] + (0.9 if q["move"] == "rail" else 0.1), 0.5, "linear") if q.get("tone") != "ground" else 0
        return _mix(col, self.pal["ground"], 0.42 * gone)  # what has been read steps back

    def say(self, q):
        c, t, move = self.c, self.t, q["move"]
        if t < q["t"] - 0.03 or q.get("swap") and t >= q["end"]:
            return
        if move in ("rail", "curve", "count"):
            return getattr(self, move)(sized(q))
        us, b = units(q)
        x, y = q["x"] - (b[0] + b[2]) / 2, q["y"] - (b[1] + b[3]) / 2
        ts, col, b_ = q.get("times") or [q["t"]], self._tone(q), self.s.get("button")
        c.save()
        if move == "emerge" and b_:
            k = self._press(b_.get("press"))
            c.translate(b_.get("x", 0), b_["y"])
            c.scale(k, k)
            c.translate(-b_.get("x", 0), -b_["y"])
            c.clipRect(rect(b_.get("x", 0) - b_["w"] / 2, b_["y"] - b_["h"] / 2, b_.get("x", 0) + b_["w"] / 2, b_["y"] + b_["h"] / 2), True)
        size = sized(q)["size"]
        for path, ux, uy, n in us:
            t0 = q["t"] + LETTER * n if move == "letters" else ts[min(n, len(ts) - 1)]
            d = t - t0 + 1 / 30
            if d <= 0 and move != "still":
                continue
            v = 1.0 if move == "still" else P(d, 0, 0.32, "out_cubic")
            up = {"rise": 0.42 * size, "emerge": 1.15 * size, "letters": 1.5 * size}.get(move, 0) * (1 - (spring(d, 0.5, 0.55) if move == "letters" else v))
            a = 1.0 if move in ("emerge", "still") else clamp(d / 0.26)
            if move == "letters":  # each word leaves hollow copies of itself behind, fainter and fainter
                for k in (3, 2, 1):
                    e = clamp((d - 0.07 * k) / 0.2)
                    if e > 0:
                        c.save()
                        c.translate(x + ux, y + uy + up + 0.52 * size * k * P(d, 0.05 * k, 0.4))
                        c.drawPath(path, stroke(col, e * (0.42, 0.24, 0.12)[k - 1], 3))
                        c.restore()
            c.save()
            c.translate(x + ux, y + uy + up)
            if 0 < d < 0.24 and move == "rise":
                c.drawPath(path, paint(col, 0.5 * a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(0.5, 0.06 * size * (1 - d / 0.24)))))
            p = paint(col, a)
            if q.get("sheen") and (e := (t - max(ts) - 0.12) / 0.75) < 1:  # a shadow walks over the line, from the right to the left
                wd = b[2] - b[0]
                m = b[2] - ux + 0.35 * wd - 1.7 * wd * max(0.0, e)
                dim = _mix(col, self.pal["ground"], 0.68)
                p = skia.Paint(AntiAlias=True, Alphaf=a, Shader=skia.GradientShader.MakeLinear([skia.Point(m - 0.32 * wd, 0), skia.Point(m + 0.32 * wd, 0)], [B.color(z) for z in (col, dim, dim, col)], [0, 0.4, 0.6, 1]))
            c.drawPath(path, p)
            c.restore()
        c.restore()

    def count(self, q):
        """A number that runs up to the one that is said."""
        d = self.t - q["t"]
        if d < 0:
            return
        num = "".join(ch for ch in q["text"] if ch.isdigit() or ch == ".")
        to, start = float(num or 0), q.get("from")
        text = q["text"]
        if start is not None and num and d < 0.30:
            text = text.replace(num, str(int(round(start + (to - start) * P(d, 0, 0.30, "out_cubic")))))
        us, b = units({**q, "text": text, "width": None})
        k = 0.86 + 0.14 * spring(d, 0.38) if start is not None else 0.35 + 0.65 * spring(d, 0.40)
        c = self.c
        c.save()
        c.translate(q["x"], q["y"])
        c.scale(k, k)
        for path, ux, uy, _ in us:
            c.save()
            c.translate(ux - (b[0] + b[2]) / 2, uy - (b[1] + b[3]) / 2)
            c.drawPath(path, paint(self._tone(q), clamp((d + 1 / 30) / 0.08)))
            c.restore()
        c.restore()

    def rail(self, q):
        """A word whose stroke is drawn out over the ground, further than the frame is wide; its last letters stand at the far end."""
        got = pieces(q["text"], q["font"], q["size"])
        if not got:
            return self.say({**q, "move": "rise"})
        head, tail, a, b, top, bottom, w = got
        c, col, d = self.c, self._tone(q), self.t - q["t"]
        # x is the right end of the word, y the middle of its stroke
        y = q["y"] - (top + bottom) / 2
        v = P(d + 1 / 30, 0, 0.3)
        c.save()
        c.translate(q["x"] - a, y + 60 * (1 - v))
        c.drawPath(head, paint(col, clamp((d + 1 / 30) / 0.2)))
        c.restore()
        go = P(self.t, q["pull"][0], q["pull"][1] - q["pull"][0], "glide")
        if go > 0:
            x1, x0 = q["x"] - a + 0.6 * w, q["x"] - a - (q["long"] - a - b) * go
            c.drawRect(rect(x0 - 0.5 * w * (go >= 0.98), y + top, x1, y + bottom), paint(col))
            e = clamp((go - 0.86) / 0.12)
            if e > 0:
                c.save()
                c.translate(q["x"] - q["long"] , y + 40 * (1 - e))
                c.drawPath(tail, paint(col, e))
                c.restore()

    def curve(self, q):
        """Type that lies on a band and is laid down with it."""
        pts = np.float32(curve(self.s["band"]["p"]))
        n = len(pts)
        pts = pts[::-1] if pts[0][0] > pts[-1][0] else pts  # letters stand upright: along the curve from left to right
        _, b = _flat((q["text"], q["font"], q["size"]), 5.0)
        long = b[2] - b[0]
        a = clamp(q["x"] * n - long / 2, 0, max(0, n - long - 1))
        path = bent({**q, "from_": a}, pts)
        d = P(self.t, q["t"], q.get("over", 0.7), "linear")
        c = self.c
        c.save()
        i = int(clamp(a + long * (1 - d), 0, n - 1))
        if d < 1:  # opened from the right
            c.clipRect(rect(float(pts[i][0]), -4000, 4000, 4000), True)
        c.drawPath(path, paint(self._tone(q)))
        c.restore()


def band(c, m, t, pal):
    """The thick band of a station, laid down over its time."""
    e = P(t, m["a"], m["b"] - m["a"], "in_out_cubic")
    if e <= 0:
        return
    p, out = skia.Path(), skia.Path()
    a, b, d, f = m["p"]
    p.moveTo(*a)
    p.cubicTo(*b, *d, *f)
    pm = skia.PathMeasure(p, False)
    pm.getSegment(0, pm.getLength() * e, out, True)
    for g, al in ((2.0, 0.05), (1.55, 0.08), (1.25, 0.10)):
        c.drawPath(out, stroke(pal["ink"], al, m["w"] * g))
    c.drawPath(out, stroke(pal["ink"], 1, m["w"]))


def link(c, m, t, pal):
    """A line that leads on to the next place: it is drawn ahead of the camera, and wiped away behind it."""
    e = P(t, m["a"], m["b"] - m["a"], "in_out_cubic")
    off = P(t, m["off"], 0.5, "in_out_cubic") if m.get("off") else 0.0
    if e <= 0 or off >= 1:
        return
    p, out = skia.Path(), skia.Path()
    a, b, d, f = m["p"]
    p.moveTo(*a)
    p.cubicTo(*b, *d, *f)
    pm = skia.PathMeasure(p, False)
    n = pm.getLength()
    pm.getSegment(n * off, n * e, out, True)
    col, w = pal[m.get("tone", "line")], m.get("w", 9)
    dash = {"PathEffect": skia.DashPathEffect.Make([30, 26], 0)} if m["kind"] == "dash" else {}
    for g, al in ((5.5, 0.05), (3.2, 0.09), (1.9, 0.14)) if m["kind"] != "band" else ((1.7, 0.08), (1.35, 0.12)):
        c.drawPath(out, stroke(col, al, w * g, **dash))
    c.drawPath(out, stroke(col, 1, w, **dash))


# --- one frame -----------------------------------------------------------------------------------------------------------------

def _draw(c, L, t, S, unit, pal, image, words):
    k = S["zoom"] * unit
    x, y, z, r = view(L, t)
    c.save()
    c.translate(S["hw"] * k, S["hh"] * k)
    c.scale(k * z, k * z)
    c.rotate(r)
    c.translate(-x, -y)
    for m in L.get("links", []):
        link(c, m, t, pal)
    far = math.hypot(S["hw"], S["hh"]) / z + 60
    for i, s in enumerate(L["stations"]):
        b = s["box"]
        if t < s["t"] - 0.8 or s["x"] + b[2] < x - far or s["x"] + b[0] > x + far or s["y"] + b[3] < y - far or s["y"] + b[1] > y + far:
            continue
        c.save()
        c.translate(s["x"], s["y"])
        if s.get("band"):
            band(c, s["band"], t, pal)
        Station(c, L, i, t, pal, image, words).draw()
        c.restore()
    c.restore()


def _travel(L, t, S):
    """How far the picture moves while the shutter is open, in units."""
    a, b = view(L, t), view(L, t + 0.5 / 30)
    z, far = a[2], math.hypot(S["hw"], S["hh"])
    return math.hypot(a[0] - b[0], a[1] - b[1]) * z + abs(a[2] - b[2]) / z * far + abs(math.radians(a[3] - b[3])) * far


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of the layer at t seconds from its start."""
    S, pal = stage(*size), shades(L["colors"])
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    if L["kind"] == "end":
        _end(c, L, t, S, unit, pal, image, words, before, w, h)
        return np.ascontiguousarray(surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3])
    f, total = round((L["start"] + t) * 30), None
    n = int(clamp(math.ceil(_travel(L, t, S) * S["zoom"] * unit / max(1.6, 3.4 * unit)), 1, 22))
    for i in range(n):
        ground(c, w, h, pal, f)
        _draw(c, L, t + (0.5 / 30 * i / (n - 1) if n > 1 else 0), S, unit, pal, image, words)
        px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        if n == 1:
            return np.ascontiguousarray(px)
        total = px.astype(np.uint16) if total is None else total + px
    return np.ascontiguousarray(((total + n // 2) // n).astype(np.uint8))


@lru_cache(4)
def _dimmed(key, w, h):
    """The last picture of the film, far away in the dark: what was written on it cannot compete with the card."""
    px = cv2.GaussianBlur(cv2.resize(_kept[key], (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), max(1.0, w / 110))
    return B._image(np.dstack([cv2.resize(px, (w, h), interpolation=cv2.INTER_CUBIC), np.ones((h, w), np.float32)]))


_kept = {}


def _end(c, L, t, S, unit, pal, image, words, before, w, h):
    """The picture goes dark in one blow; the name, what to do as a button that is pressed, and how to reach them."""
    ground(c, w, h, pal, round((L["start"] + t) * 30))
    if before is not None:
        key = (L["id"], w, h, id(before))
        _kept.clear()
        _kept[key] = before
        c.drawImage(_dimmed(key, w, h), 0, 0)
    dark = 0.95 - 0.05 * P(t, 0.0, 0.5)
    c.drawPaint(paint(pal["dark"], dark if t > 1 / 30 else 1.0))
    k = S["zoom"] * unit
    c.save()
    c.translate(S["hw"] * k, S["hh"] * k)
    z = 1 + 0.05 * (1 - P(t, 0, 0.6))
    c.scale(k * z, k * z)
    c.drawCircle(0, L.get("glow_y", 0), 520, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, L.get("glow_y", 0)), 520, [B.color(pal["ground"], 0.9), B.color(pal["ground"], 0)])))
    if L.get("logo"):
        im, m = image(L["logo"]["asset"]), L["logo"]
        v = spring(t - 0.04, 0.45)
        r = min(m["w"] / im.width(), m["h"] / im.height()) * max(0.01, 0.6 + 0.4 * v)
        put(c, im, rect(m.get("x", 0) - im.width() * r / 2, m["y"] - im.height() * r / 2, m.get("x", 0) + im.width() * r / 2, m["y"] + im.height() * r / 2), clamp(t / 0.1))
    b = L.get("button")
    st = Station(c, {"stations": [{**L, "out": 1e9, "button": b}], "words": []}, 0, t, pal, image, words)
    if b:
        st.button(b)
        if b.get("press") is not None and t > b["press"]:  # light keeps running round it afterwards
            p, d = skia.Path(), t - b["press"]
            g = 16
            p.addRoundRect(rect(-b["w"] / 2 - g, b["y"] - b["h"] / 2 - g, b["w"] / 2 + g, b["y"] + b["h"] / 2 + g), b.get("round", 26) + g, b.get("round", 26) + g)
            m = skia.PathMeasure(p, False)
            n = m.getLength()
            for off in (0.0, 0.5):
                s0 = ((0.45 * d + off) % 1) * n
                for u, v in ((s0, min(n, s0 + 0.2 * n)), (0, s0 + 0.2 * n - n)):
                    if v > u:
                        q = skia.Path()
                        m.getSegment(u, v, q, True)
                        c.drawPath(q, stroke(pal["ink"], clamp(d / 0.2), 6))
    if words:
        for q in L["words"]:
            st.say(q)
    if L.get("cursor"):
        st.cursor(L["cursor"])
    c.restore()


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words).astype(np.float32) / 255


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return L["kind"] == "end"
def needs_matte(L): return False
def moving(q): return q["move"] in ("rail", "curve")


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    st = L.get("stations", [])
    if L["kind"] == "world" and (not st or not L.get("camera")):
        return [*out, "needs stations and a camera"]
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t", "move") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
        elif q["move"] not in MOVES:
            out.append(f"words.{i} has an unknown move '{q['move']}' (use {', '.join(MOVES)})")
        elif q.get("tone", "ink") not in TONES:
            out.append(f"words.{i} has an unknown tone '{q['tone']}' (use {', '.join(TONES)})")
        elif L["kind"] == "world" and not 0 <= q.get("at", -1) < len(st):
            out.append(f"words.{i} stands at station {q.get('at')}, which does not exist")
        elif q["move"] == "curve" and not st[q["at"]].get("band"):
            out.append(f"words.{i} lies on a band, and station {q['at']} has none")
    for i, s in enumerate(st):
        if miss := [a for a in ("t", "out", "x", "y", "box") if a not in s]:
            out.append(f"stations.{i} has no {', '.join(miss)}")
        if m := s.get("thing"):
            if "asset" not in m and m.get("prop") not in SHEETS:
                out.append(f"stations.{i}: thing is {{\"asset\": name}} or {{\"prop\": one of {', '.join(SHEETS)}}}")
            if m.get("act", "rise") not in ACTS:
                out.append(f"stations.{i}: unknown act '{m['act']}' (use {', '.join(ACTS)})")
        out += [f"stations.{i}: unknown icon '{q['icon']}' (use {', '.join(ICONS)})" for q in (s.get("steps") or {}).get("items", []) if q.get("icon") and q["icon"] not in ICONS]
    out += [f"unknown link '{m.get('kind')}' (use {', '.join(LINKS)})" for m in L.get("links", []) if m.get("kind") not in LINKS]
    return out


def assets(L):
    return [s["thing"]["asset"] for s in L.get("stations", []) if "asset" in (s.get("thing") or {})] + ([L["logo"]["asset"]] if L.get("logo") else [])
