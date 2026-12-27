"""The scenes of the app pop style: two grounds that take turns, one thing at a time, and every scene born from the last.

One timeline layer of type "pop" is one scene that fills the frame. Units and times are those of the brand motion style: positions from
the middle of the picture, 1080 units on its short side; seconds from the start of the scene. Things grow a little past their size and
settle, capsules rock, and a scene leaves by turning into what the next one stands on ("leave", with "onto", the ground that follows).
"""
import math
from functools import lru_cache

import cv2
import numpy as np
import skia

from mfs_type.layout import cached

from . import brand_scenes as B
from .brand_scenes import at, blurred, k, paint, put, rect, sized, soft, word_box
from .collage import _mix
from .ease import clamp
from .ease import progress as P

KINDS = ("ring", "capsule", "window", "halo", "phone", "pills", "offer", "ride", "map", "type", "end")
GROUNDS = ("light", "main", "deep", "tint")
LEAVE = {"cut": 0.0, "gather": 0.24, "drop": 0.22, "close": 0.30, "hole": 0.40, "shrink": 0.18}
MOVES = ("slide", "pop", "fall", "rise", "still")
COLOURS = ("main", "deep", "light", "ink")
PERSON = ("ring", "capsule", "halo")  # kinds that can show the speaker of the footage

stage, layout, to_frame = B.stage, B.layout, B.to_frame


def shades(pal):
    """The brand's colour and the paler steps of it that rings, outlines and second capsules are drawn in."""
    m = pal["main"]
    return {**pal, "tint": _mix(m, "#ffffff", 0.80), "pale": _mix(m, "#ffffff", 0.55), "glow": _mix(m, "#ffffff", 0.30)}


def tones(g, pal):
    """(colour of a ground, colour of large type on it, colour of what is drawn faintly on it)."""
    return {"light": (pal["light"], pal["main"], pal["pale"]), "tint": (pal["tint"], pal["main"], pal["pale"]),
            "main": (pal["main"], "#ffffff", pal["glow"]), "deep": (pal["deep"], "#ffffff", _mix(pal["deep"], "#ffffff", 0.22))}[g]


def spring(d, size=1.0, time=0.42):
    """0 to 1 with a jump past the end and a short settling. d: seconds since the start."""
    if d <= 0:
        return 0.0
    return 1 - math.exp(-7.5 * d / time) * math.cos(6.2 * d / time) * size - (1 - size) * math.exp(-7.5 * d / time)


def rock(d, angle, time=0.55):
    """An angle that swings out and comes to rest."""
    return angle * math.exp(-4.6 * d / time) * math.cos(9 * d / time) if d > 0 else angle


# --- shapes -------------------------------------------------------------------------------------------------

def stroke(c, a, w, **kw): return paint(c, a, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, **kw)


def pill(c, w, h, colour, a=1.0): c.drawRoundRect(rect(-w / 2, -h / 2, w / 2, h / 2), min(w, h) / 2, min(w, h) / 2, paint(colour, a))


def runner(c, path, at_, length, p):
    """Part of an outline: a line that runs along it. at_, length: parts of the whole."""
    m = skia.PathMeasure(path, False)
    n = m.getLength()
    a = (at_ % 1) * n
    for u, v in ((a, min(a + length * n, n)), (0, a + length * n - n)):
        if v > u:
            out = skia.Path()  # a new one each time: a measure empties the path it writes to
            m.getSegment(u, v, out, True)
            c.drawPath(out, p)


def rings(c, x, y, d, r, colour, time=0.62):
    """A thick and a thin ring that run outwards from a point, once."""
    if not 0 < d < time * 1.5:
        return
    for lag, wide, far in ((0.0, 0.17, 1.0), (0.10, 0.022, 0.82)):
        u = clamp((d - lag) / time)
        if 0 < u < 1:
            R = r * far * (1 - (1 - u) ** 2.4)
            c.drawCircle(x, y, R, stroke(colour, 0.9 * (1 - u ** 2.6), max(3, wide * R)))


def arcs(c, d, colour, r=470):
    """Three open rings that turn as they grow."""
    if not 0 <= d < 1.0:
        return
    for i, (f, w, turn) in enumerate(((1.0, 0.085, 210), (0.80, 0.05, -160), (0.62, 0.05, 260))):
        R = r * f * (0.12 + 1.35 * P(d, 0.02 * i, 0.75, "out_cubic"))
        c.drawArc(rect(-R, -R, R, R), turn * d * 1.5 + 100 * i, 205 - 30 * i, False, stroke(colour, 0.85 * (1 - P(d, 0.45, 0.5, "linear")), w * R))


def speed_lines(c, t, hw, hh, colour, a=1.0):
    r = np.random.default_rng(5)
    for y, s, long, w, v in zip(r.uniform(-hh, hh, 34), r.uniform(0, 1, 34), r.uniform(260, 900, 34), r.uniform(3, 11, 34), r.uniform(1.5, 3.2, 34)):
        if abs(y) < 0.10 * hh:
            continue
        x = hw + long - ((s + t * v) % 1) * (2 * hw + 2 * long)  # towards the left: the rider goes right
        sh = skia.GradientShader.MakeLinear([skia.Point(x - long, 0), skia.Point(x, 0)], [B.color(colour, 0.75 * a), B.color(colour, 0)])
        c.drawRoundRect(rect(x - long, y - w / 2, x, y + w / 2), w / 2, w / 2, skia.Paint(AntiAlias=True, Shader=sh))


@lru_cache(4)
def _sprinkles(n=46):
    r, out = np.random.default_rng(8), []
    while len(out) < n:
        a, q = r.uniform(0, 2 * math.pi), r.uniform(0.44, 0.84)
        x, y = q * math.cos(a), q * math.sin(a)
        if all(math.hypot(x - o[0], y - o[1]) > 0.115 for o in out):
            out.append((x, y, r.uniform(0, 180), ("#ffd23f", "#ffffff", "#4cc9f0", "#7bd389", "#ff8fa3")[len(out) % 5]))
    return tuple(out)


HOLE = 0.30  # of a doughnut, as a part of its radius


def doughnut(c, r, angle=0.0):
    """A drawn doughnut around 0, 0: it stays sharp at any size, so the camera can go through it."""
    c.save()
    c.scale(r, r)
    open_ = lambda p: (p.addCircle(0, 0, HOLE, skia.PathDirection.kCCW), p.setFillType(skia.PathFillType.kEvenOdd))
    dough = skia.Path()
    dough.addCircle(0, 0, 1)
    open_(dough)
    c.save()
    c.translate(0.02, 0.055)
    c.drawPath(dough, blurred("#1a0508", 0.24, 0.05))
    c.restore()
    c.drawPath(dough, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(-0.2, -0.3), 1.4, [B.color(q) for q in ("#f6c684", "#e29f55", "#a9622b")], [0, 0.6, 1])))
    c.rotate(angle)
    ice, n = skia.Path(), 120
    for i in range(n + 1):
        u = 2 * math.pi * i / n
        q = 0.885 + 0.035 * math.sin(7 * u) + 0.02 * math.sin(11 * u + 1)
        (ice.lineTo if i else ice.moveTo)(q * math.cos(u), q * math.sin(u))
    ice.close()
    inner = skia.Path()
    for i in range(n + 1):
        u = 2 * math.pi * i / n
        q = HOLE + 0.075 + 0.012 * math.sin(6 * u)
        (inner.lineTo if i else inner.moveTo)(q * math.cos(u), q * math.sin(u))
    inner.close()
    ice.addPath(inner)
    ice.setFillType(skia.PathFillType.kEvenOdd)
    c.drawPath(ice, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), 0.95, [B.color(q) for q in ("#3f1a10", "#7a3a22", "#6a2f1b", "#431b10")], [0.36, 0.62, 0.82, 1])))
    for x, y, a, q in _sprinkles():
        c.save()
        c.translate(x, y)
        c.rotate(a)
        c.drawRoundRect(rect(-0.042, -0.006, 0.042, 0.026), 0.016, 0.016, paint("#2a0f08", 0.45))
        c.drawRoundRect(rect(-0.042, -0.016, 0.042, 0.016), 0.016, 0.016, paint(q))
        c.restore()
    c.rotate(-angle)  # the light does not turn with it
    for a0, long, q, w, al in ((200, 62, 0.72, 0.045, 0.34), (276, 16, 0.72, 0.04, 0.26), (30, 40, 0.70, 0.03, 0.10)):
        c.drawArc(rect(-q, -q, q, q), a0, long, False, stroke("#ffffff", al, w, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.012)))
    c.restore()


def scooter_top(c, colour, s=1.0):
    """A scooter with a box, seen from above, driving towards the top of the picture. About 200 units long."""
    c.save()
    c.scale(s, s)
    c.drawRoundRect(rect(-30, -90, 34, 104), 30, 30, blurred("#000000", 0.28, 9))
    c.drawRoundRect(rect(-7, -104, 7, -64), 7, 7, paint("#26282d"))
    c.drawRoundRect(rect(-7, 74, 7, 104), 7, 7, paint("#26282d"))
    body = skia.Path()
    body.moveTo(0, -86)
    body.cubicTo(24, -80, 24, -46, 16, -30)
    body.cubicTo(28, -6, 28, 30, 24, 70)
    body.lineTo(-24, 70)
    body.cubicTo(-28, 30, -28, -6, -16, -30)
    body.cubicTo(-24, -46, -24, -80, 0, -86)
    c.drawPath(body, paint(colour))
    c.drawLine(-42, -48, 42, -48, stroke("#26282d", 1, 8))
    c.drawCircle(0, -72, 7, paint("#fff3c4"))
    for x in (-1, 1):  # arms
        c.drawLine(x * 20, -8, x * 34, -44, stroke("#5a4034", 1, 15))
    c.drawOval(rect(-32, -24, 32, 16), paint("#5a4034"))
    c.drawCircle(0, -10, 21, paint(_mix(colour, "#000000", 0.18)))
    c.drawArc(rect(-14, -26, 14, 2), 200, 80, False, stroke("#ffffff", 0.6, 5))
    c.drawRoundRect(rect(-36, 20, 36, 88), 8, 8, paint(_mix(colour, "#000000", 0.06)))
    c.drawRoundRect(rect(-36, 20, 36, 32), 8, 8, paint(_mix(colour, "#ffffff", 0.25)))
    c.restore()


def pin(c, colour, s=1.0):
    """A place mark; its point stands at 0, 0."""
    p = skia.Path()
    p.moveTo(0, 0)
    p.cubicTo(-14, -42, -58, -66, -58, -112)
    p.arcTo(rect(-58, -170, 58, -54), 180, 180, False)
    p.cubicTo(58, -66, 14, -42, 0, 0)
    p.close()
    p.addCircle(0, -112, 23, skia.PathDirection.kCCW)
    p.setFillType(skia.PathFillType.kEvenOdd)
    c.save()
    c.scale(s, s)
    c.drawOval(rect(-30, -8, 30, 10), blurred("#000000", 0.30, 6))
    c.drawPath(p, paint(colour))
    c.restore()


# --- type -----------------------------------------------------------------------------------------------------

def _colour(q, big, pal):
    return {"white": "#ffffff", "main": pal["main"], "ink": pal["ink"], "ground": big}.get(q.get("tone", "ground"), big)


def say(c, q, t, colour, dur, zero=None):
    """One line of type. Every word comes on its own time: sliding in from the right, popping up, or falling from above."""
    q = sized(q)
    out = 1 - clamp((t - q["end"]) / 0.10) if "end" in q else 1.0
    if out <= 0:
        return
    L = cached(q["text"], q["font"], q["size"], None, "center")
    b = L.bounds
    x, y = q["x"] - (b[0] + b[2]) / 2, q["y"] - (b[1] + b[3]) / 2
    ts = q.get("times") or [q["t"]]
    ends = {u.word: u for u in L.units}
    for u in L.units:
        d, move = t - ts[min(u.word, len(ts) - 1)] + 1 / 30, q["move"]
        if d <= 0 and move != "still":
            continue
        e = u.path.getBounds()
        cx, cy = e.centerX(), e.centerY()
        dx = dy = r = 0.0
        s, a = 1.0, 1.0
        if move == "slide":
            v = spring(d, 0.55, 0.36)
            dx, a = 120 * (1 - v), clamp(d / 0.10)
        elif move == "pop":
            s, a = max(0.02, 0.30 + 0.70 * spring(d, 1.0, 0.40)), clamp(d / 0.06)
            r = rock(d, 5, 0.5) if q.get("main") else 0
        elif move == "fall":
            v = spring(d, 0.5, 0.34)
            dy, a = -560 * (1 - v), clamp(d / 0.09)
        elif move == "rise":
            v = spring(d, 0.6, 0.40)
            dy, a = 330 * (1 - v), clamp(d / 0.10)
            s = 0.72 + 0.28 * v
        c.save()
        c.translate(x + u.x + cx + dx, y + u.y + cy + dy)
        c.rotate(r)
        c.scale(s, s)
        c.translate(-cx, -cy)
        c.drawPath(u.path, paint(colour, a * out))
        if q.get("sweep") and 0.25 < d < 0.75:  # light that runs over the letters, from the right
            w = e.width() + 200
            at_ = e.right() + 100 - w * (d - 0.25) / 0.5
            sh = skia.GradientShader.MakeLinear([skia.Point(at_ - 70, 0), skia.Point(at_ + 70, 40)], [B.color(q["sweep"], 0), B.color(q["sweep"], 0.85), B.color(q["sweep"], 0)])
            c.drawPath(u.path, skia.Paint(AntiAlias=True, Shader=sh))
        c.restore()
        if q.get("under") and u is ends[max(ends)] and d > 0.2:  # a thin line that runs along below the last word
            v = P(d, 0.2, 0.45, "in_out_cubic")
            x1, x0 = q["x"] + (b[2] - b[0]) / 2, q["x"] - (b[2] - b[0]) / 2
            c.drawLine(x1 + (x0 - x1) * v, y + b[3] + 34, x1 + (x0 - x1) * max(0, v - 0.45), y + b[3] + 34, stroke(colour, out * (1 - P(d, 0.60, 0.2, "linear")), 9))


# --- one scene ----------------------------------------------------------------------------------------------------

class Scene:
    def __init__(self, c, L, t, S, who, image, words):
        self.c, self.L, self.t, self.S, self.who, self.image, self.words = c, L, t, S, who, image, words
        self.pal, self.dur = shades(L["colors"]), L["end"] - L["start"]
        self.ground, self.big, self.faint = tones(L.get("ground", "light"), self.pal)
        self.hw, self.hh = S["hw"], S["hh"]
        self.k = min(1.0, self.hh / 960 * 1.12)  # smaller in frames that are less tall
        self.age = t + L.get("ahead", 0.0)  # an opening scene has begun before its first picture

    def type(self, *moves, only=None):
        if self.words:
            for q in self.L["words"]:
                if not q.get("part") and (not moves or q["move"] in moves):
                    say(self.c, q, self.t, _colour(q, self.big, self.pal), self.dur)

    def _picture(self, item):
        return self.who.get("cut") if item == "person" and self.who else self.image(item["asset"]) if isinstance(item, dict) and "asset" in item else None

    def stand(self, item, x, foot, h, d, act=None, from_=700):
        """A figure on its feet: it springs up from below and breathes; with "hop" it jumps."""
        im = self._picture(item)
        if im is None or d <= 0:
            return
        w = h * im.width() / im.height()
        up = 0.0
        s = (1.0, 1.0)
        if act == "hop":
            u = (d % 0.62) / 0.62
            up = 150 * 4 * u * (1 - u)
            q = clamp(1 - min(u, 1 - u) / 0.14)
            s = (1 + 0.05 * q, 1 - 0.07 * q)
        else:
            b = math.sin(2 * math.pi * d / 1.5)
            s = (1 - 0.006 * b, 1 + 0.010 * b)
        v = spring(d, 0.6, 0.46)
        c = self.c
        c.save()
        c.translate(x, foot + from_ * (1 - v) - up)
        c.rotate(1.6 * math.sin(2 * math.pi * d / 2.1) if item != "person" else 0)
        c.scale(*s)
        r = rect(-w / 2, -h, w / 2, 0)
        soft(c, im, r, "#1a0508", 0.22, 0.035)
        put(c, im, r)
        c.restore()

    def thing(self, item, x, y, w, d, tilt=0.0):
        """What is wanted: it pops up past its size and settles."""
        im = self._picture(item)
        if im is None or d <= 0:
            return
        c, h = self.c, w * im.height() / im.width()
        v = spring(d, 1.0, 0.46)
        with at(c, x, y + 9 * math.sin(2 * math.pi * d / 1.7), max(0.01, 0.2 + 0.8 * v) if d > 0.03 else 0.2, tilt + rock(d, 14)):
            r = rect(-w / 2, -h / 2, w / 2, h / 2)
            soft(c, im, r, "#1a0508", 0.28, 0.04, 0.0, 0.05)
            put(c, im, r)

    def _light(self, a=1.0):
        """Rings that run out from what is wanted, behind everything else."""
        if th := self.L.get("thing"):
            rings(self.c, th.get("x", 0), th.get("y", -190), self.t - th.get("t", 0.4), 1.15 * a * th.get("w", 430), self.faint, 0.6)

    def _tile(self, item, s):
        """A picture as large as s, on the ground if it is cut out, as an app draws it if it is a square."""
        im = self.image(item["asset"])
        h = s if im.height() > im.width() else s * im.height() / im.width()
        w = h * im.width() / im.height()
        r = rect(-w / 2, -h / 2, w / 2, h / 2)
        soft(self.c, im, r, "#1a0508", 0.20, 0.05, 0.0, 0.05)
        put(self.c, im, r)

    # ring: pictures burst from the middle and go round it
    def ring(self):
        c, L, d = self.c, self.L, self.age
        items = L.get("items") or []
        self._light()
        many = [items[i % len(items)] for i in range(8 if len(items) < 8 else len(items))] if items else []
        for far, lag, turn, blur in ((1.0, 0.0, 1, 0.0), (1.75, 0.12, -1, 9.0)):
            v = spring(d - lag - 0.24 * (d > self.t), 0.45, 0.60)  # it still opens when the film begins
            if v <= 0:
                continue
            if blur:
                c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur), Alphaf=0.65))
            for i, item in enumerate(many):
                a = 2 * math.pi * (i + 0.5 * (not blur)) / len(many) + turn * (-0.95 * (1 - v) + 0.10 * d)
                side = math.copysign(abs(math.cos(a)) ** (0.25 if not blur else 1), math.cos(a))  # they keep to the sides: type stands above the middle
                x, y = 490 * far * v * side * self.hw / 540, (740 if self.hh > 700 else 0.80 * self.hh) * far * v * math.sin(a)
                with at(c, x, y, max(0.02, 0.10 + 0.90 * v), 24 * math.sin(a * 2 + d)):
                    self._tile(item, (205 if i % 2 else 240) * self.k)
            if blur:
                c.restore()
        self._wanted(d)
        self.type()

    def _wanted(self, d, x=0.0):
        """The figure, and what it wants once it is said."""
        L = self.L
        foot = self.hh + (150 if L.get("figure") != "person" else 20)
        top = L.get("top", 40)
        if L.get("figure"):
            self.stand(L["figure"], x, foot, foot - top, d, L.get("act"))
        if th := L.get("thing"):
            self.thing(th, th.get("x", 0), th.get("y", -190), th.get("w", 430), self.t - th.get("t", 0.4), th.get("tilt", 0))

    # capsule: a pale capsule turns up out of the middle, the brand's colour grows inside it, and somebody stands in it
    def capsule(self):
        c, d = self.c, self.age
        w, h = min(860, 1.6 * self.hw), 1.72 * self.hh
        for i, (x, y, q, a0) in enumerate(((-self.hw, -0.80 * self.hh, 330, 35), (self.hw, 0.86 * self.hh, 380, -50))):  # two out of focus, in the corners
            with at(c, x, y, spring(d - 0.12, 0.5, 0.6) or 0.01, a0 + 70 * (1 - P(d, 0.1, 0.8)) + 7 * d):
                c.drawRoundRect(rect(-q * 0.9, -q * 0.36, q * 0.9, q * 0.36), 0.36 * q, 0.36 * q, blurred(self.pal["pale"], 0.55, 16))
        for lag, colour, grow, turn in ((0.0, self.pal["pale"], 1.09, 118), (0.10, self.pal["main"], 1.0, 100)):
            v = spring(d - lag, 0.75, 0.55)
            if v <= 0:
                continue
            with at(c, 0, 10, 1, turn * (1 - P(d, lag, 0.42)) + rock(d - lag - 0.30, 3.2, 0.7) * (d > lag + 0.30)):
                p = grow if lag else grow - 0.075 * P(d, 0.42, 0.35, "in_out_cubic")
                pill(c, w * p * max(0.03, 0.12 + 0.88 * v), h * (p if lag else grow - 0.045 * P(d, 0.42, 0.35, "in_out_cubic")) * max(0.03, v), colour)
        path = skia.Path()
        path.addRoundRect(rect(-w / 2 - 26, 10 - h / 2 - 26, w / 2 + 26, 10 + h / 2 + 26), w / 2 + 26, w / 2 + 26)
        if 0.30 < d < 1.2:
            runner(c, path, 0.1 + 0.9 * (d - 0.3), 0.16 * math.sin(math.pi * clamp((d - 0.3) / 0.9)), stroke(self.pal["main"], 1, 9))
        self._light(0.62)
        self._wanted(d - 0.18, self.L.get("figure_x", 0))
        self.type()

    # window: the footage itself, in a card with round corners
    def window(self):
        c, d = self.c, self.age
        w, h, y = min(900, 1.72 * self.hw), 1.22 * self.hh, 0.20 * self.hh
        for lag, colour, f in ((0.0, self.pal["pale"], 1.07), (0.07, self.pal["main"], 1.035), (0.12, None, 1.0)):
            v, turn = spring(d - lag, 0.7, 0.5), 24 * (1 - P(d, lag, 0.4)) - 2.2 * math.exp(-2 * max(0, d - lag))
            if v <= 0:
                continue
            with at(c, 0, y, max(0.02, v), turn):
                r = rect(-w * f / 2, -h * f / 2, w * f / 2, h * f / 2)
                if colour:
                    c.drawRoundRect(r, 90, 90, paint(colour))
                elif self.who and "full" in self.who:
                    im = self.who["full"]
                    c.save()
                    c.clipRRect(skia.RRect.MakeRectXY(r, 80, 80), True)
                    z = max(w / im.width(), h / im.height()) * (1.04 + 0.015 * d)
                    put(c, im, rect(-im.width() * z / 2, -im.height() * z / 2, im.width() * z / 2, im.height() * z / 2))
                    c.restore()
        self.type()

    # halo: somebody in front of one very large thing
    def halo(self):
        c, d, L = self.c, self.age, self.L
        x, y, r = 0, 0.17 * self.hh, 455 * self.k
        go = P(self.t, self.dur - LEAVE["hole"], LEAVE["hole"], "linear") if L.get("leave") == "hole" else 0.0
        v = spring(d - 0.05, 0.8, 0.55)
        big = L.get("big") or {}
        grow = 1 + 11 * go ** 3
        hx, hy = x, y * (1 - clamp(go * 1.4))
        if big.get("asset"):
            with at(c, x, y, max(0.01, v) * (1 + 0.6 * go), 10 * math.sin(d)):
                self._tile(big, 2 * r)
        elif big.get("prop") == "doughnut":
            rings(c, x, y, d - 0.05, 1.5 * r, self.faint, 0.7)
            c.save()
            c.translate(hx, hy)
            doughnut(c, max(1, r * v * grow), -90 * (1 - P(d, 0.05, 0.7)) + 16 * d)
            c.restore()
        else:
            for lag, colour, f in ((0, self.pal["pale"], 1.12), (0.08, self.pal["main"], 1.0)):
                c.drawCircle(x, y, max(0, r * f * spring(d - lag, 0.8, 0.5)), paint(colour))
        if go > 0:  # through the hole into the next scene
            into = tones(L.get("onto", "main"), self.pal)[0]
            c.drawCircle(hx, hy, HOLE * r * grow * 1.02 * P(go, 0, 0.45), paint(into))
        out = P(self.t, self.dur - LEAVE["hole"], 0.22, "in_cubic") if go else 0
        if L.get("figure") and out < 1:
            tall = 830 * self.k
            c.save()
            c.translate(0, -1500 * out)
            self.stand(L["figure"], x, y + 0.56 * tall + 30, tall, d - 0.12, L.get("act", "hop"), from_=900)
            c.restore()
        if out < 0.4:
            self.type()

    # phone: the app itself, turning in space, with its name rising from behind
    def phone(self):
        c, d, L = self.c, self.age, self.L
        arcs(c, d, self.faint, 560)
        self.type("rise")
        v = P(d, 0.10, 0.55, "out_cubic")
        yaw, pitch, roll = -78 + 58 * v + 9 * d, 13 - 4 * d, 9 - 5 * v + 1.5 * d
        x, y = -900 * (1 - spring(d - 0.10, 0.35, 0.5)) if d > 0.10 else -2000, 0.37 * self.hh + 60 * (1 - v)
        w, h = 590 * self.k, 1225 * self.k
        if d > 0.10:
            device(c, self.image(L["screen"]["asset"]) if L.get("screen") else None, x, y, w, h, yaw, pitch, roll, self.pal, d)
        if L.get("note") and self.words:
            e = d - L["note"].get("t", 0.55)
            if e > 0:
                n, s = L["note"], spring(e, 0.9, 0.42)
                with at(c, 40, y + 0.13 * h + 80 * (1 - s), max(0.02, 0.5 + 0.5 * s) * self.k, -5 + rock(e, 6)):
                    self._note(n)
        self.type("slide", "pop", "fall")

    def _note(self, n):
        c, w, h = self.c, 760, 178
        c.drawRoundRect(rect(-w / 2, -h / 2 + 14, w / 2, h / 2 + 20), 46, 46, blurred("#1a0508", 0.30, 20))
        c.drawRoundRect(rect(-w / 2, -h / 2, w / 2, h / 2), 46, 46, paint("#ffffff", 0.97))
        right = w / 2 - 28
        if n.get("asset"):
            c.save()
            q = skia.RRect.MakeRectXY(rect(right - 122, -61, right, 61), 30, 30)
            c.clipRRect(q, True)
            put(c, self.image(n["asset"]), q.rect())
            c.restore()
            right -= 150
        for text, font, size, y, colour in ((n["title"], self.L["font"], 50, -30, self.pal["ink"]), (n["text"], self.L["small"], 42, 34, _mix(self.pal["ink"], "#ffffff", 0.35))):
            size = min(size, B.fit_size(text, font, right + w / 2 - 34, 200, 1.0, wrap=False))
            b = word_box({"text": text, "font": font, "size": size, "x": 0, "y": 0})
            say(c, {"text": text, "font": font, "size": size, "x": right - (b[2] - b[0]) / 2, "y": y, "t": 0, "move": "still"}, 1, colour, 9)

    # pills: one capsule after another, each pushing the last one down
    def pills(self):
        c, L, t = self.c, self.L, self.t
        n, h = len(L["items"]), L.get("h", 196)
        w, gap = min(760, 1.6 * self.hw), 40
        y0 = L.get("y", 30)
        pull = P(t, self.dur - 0.50, 0.16) - P(t, self.dur - 0.32, 0.12)  # they draw together before they go
        for i, item in reversed(list(enumerate(L["items"]))):
            d = t - item["t"]
            if d <= 0:
                continue
            y = y0 + i * (h + gap - 34 * pull)
            v, turn = spring(d, 0.9, 0.44), 80 * (1 - P(d, 0, 0.26)) - rock(d - 0.16, 9, 0.6) * (d > 0.16)
            with at(c, 0, y, 1, turn):
                pill(c, (w + 60) * max(0.05, v), (h + 60) * max(0.1, v), self.pal["pale"], 1 - P(d, 0.20, 0.35, "linear"))
                u = spring(d - 0.07, 0.8, 0.40)
                if u <= 0:
                    continue
                pill(c, w * max(0.05, u), h * max(0.1, u), self.pal["main"])
                path = skia.Path()
                path.addRoundRect(rect(-w / 2 - 18, -h / 2 - 18, w / 2 + 18, h / 2 + 18), h / 2 + 18, h / 2 + 18)
                if 0.25 < d < 0.9:
                    runner(c, path, 0.2 + d, 0.14 * math.sin(math.pi * (d - 0.25) / 0.65), stroke(self.pal["main"], 1, 8))
                s = spring(d - 0.12, 1.0, 0.40)
                if item.get("asset") and s > 0:
                    with at(c, w / 2 - h / 2 - 4, 0, max(0.01, s), rock(d - 0.12, 25)):
                        c.drawCircle(0, 0, h * 0.43, paint("#ffffff"))
                        im = self.image(item["asset"])
                        c.save()
                        p = skia.Path()
                        p.addCircle(0, 0, h * 0.39)
                        c.clipPath(p, True)
                        q = h * 0.41
                        put(c, im, rect(-q, -q * im.height() / im.width(), q, q * im.height() / im.width()))
                        c.restore()
                for q in self.L["words"] if self.words else []:
                    if q.get("part") == i:
                        c.save()
                        c.clipRect(rect(-w / 2 + 30, -h / 2, w / 2 - h, h / 2))
                        say(c, {**q, "y": 0}, t, "#ffffff", self.dur)
                        c.restore()
        self.type()

    # offer: a number that fills the frame
    def offer(self):
        c, L, d = self.c, self.L, self.t
        for i in range(-3, 4):  # outlines of capsules, faint, like bricks
            for j in range(-2, 3):
                x, y = j * 470 + (235 if i % 2 else 0) + (18 if i % 2 else -18) * d, i * 300 + 10 * math.sin(d + i)
                c.drawRoundRect(rect(x - 205, y - 95, x + 205, y + 95), 95, 95, stroke(self.faint, 0.30 * clamp(d / 0.3), 4))
        amount = next((q for q in L["words"] if q.get("part") == "amount"), None)
        lead = next((q for q in L["words"] if q.get("part") == "lead"), None)
        if amount:
            e = d - amount["t"]
            y = amount["y"]
            rings(c, 0, y, e, 980, self.faint, 0.75)
            if 0 < e:
                q = sized(amount)
                s = (0.12 + 0.88 * spring(e, 0.9, 0.50)) * (1 + 0.045 * clamp(e / 1.6))
                with at(c, 0, y, s, rock(e, -9, 0.7)):
                    self._amount(q, e)
                for lag in (0.05, 0.42):  # strokes of light that shoot in from above
                    u = (e - lag) / 0.22
                    if 0 < u < 1:
                        for a in (-32, 0, 32):
                            with at(c, 0, y, 1, a):
                                f = 780 - 330 * u
                                c.drawLine(0, -f, 0, -f - 150 * math.sin(math.pi * u), stroke("#ffffff", 1, 18))
        if lead:
            b = word_box(lead)
            w, h = b[2] - b[0] + 150, max(b[3] - b[1] + 90, 170)
            s = spring(d, 0.7, 0.42)
            with at(c, 0, lead["y"], max(0.02, s), rock(d, -14, 0.7)):
                path = skia.Path()
                path.addRoundRect(rect(-w / 2, -h / 2, w / 2, h / 2), h / 2, h / 2)
                pill(c, w, h, self.ground, clamp(d / 0.2))  # what runs behind it stays behind it
                runner(c, path, 0.35 * d, 0.90 * P(d, 0.0, 0.45), stroke("#ffffff", 1, 10))
                if self.words:
                    say(c, {**lead, "y": 0}, d, "#ffffff", self.dur)
        self.type()

    def _amount(self, q, e):
        """The number; a nought in it can be a doughnut."""
        c, zero = self.c, self.L.get("zero") == "doughnut"
        L = cached(q["text"], q["font"], q["size"], None, "center", letters=True)
        b = L.bounds
        for i, u in enumerate(L.units):
            r = u.path.getBounds()
            x, y = u.x - (b[0] + b[2]) / 2, u.y - (b[1] + b[3]) / 2
            if zero and q["text"].replace("٪", "%")[i:i + 1] == "0":
                R = r.height() / 2 * 0.99
                c.save()
                c.translate(x + r.centerX(), y + r.centerY())
                doughnut(c, R, -260 * math.exp(-2.6 * e) + 40 * e)
                c.restore()
            elif self.words:
                c.save()
                c.translate(x, y)
                c.drawPath(u.path, paint("#ffffff"))
                c.restore()

    # ride: the delivery comes past, words fall into place behind it
    def ride(self):
        c, d, L = self.c, self.t, self.L
        c.drawCircle(0, 0.32 * self.hh, 620, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0.32 * self.hh), 620, [B.color(self.pal["glow"], 0.9), B.color(self.pal["glow"], 0)])))
        speed_lines(c, d + 1, self.hw, self.hh, _mix(self.ground, "#ffffff", 0.55), clamp(d / 0.15))
        self.type()
        im = self._picture(L.get("figure"))
        if im is not None:
            w = 780 * self.k
            h = w * im.height() / im.width()
            x = -1100 + 1150 * P(d, 0.0, 0.42, "out_cubic") - 60 * P(d, 0.40, 1.2, "in_out_cubic")
            y = 0.34 * self.hh + 5 * math.sin(38 * d)
            for i in range(5):  # puffs behind it
                u = (d * 1.9 + i / 5) % 1
                c.drawCircle(x - 0.47 * w - 230 * u, y + 0.40 * h - 40 * u, 14 + 40 * u, paint("#ffffff", 0.55 * (1 - u) * clamp(d / 0.3)))
            with at(c, x, y, 1, -7 * (1 - P(d, 0.05, 0.5)) + 0.8 * math.sin(19 * d)):
                r = rect(-w / 2, -h / 2, w / 2, h / 2)
                c.drawOval(rect(-0.44 * w, 0.45 * h, 0.46 * w, 0.52 * h), blurred("#1a0508", 0.45, 12))
                soft(c, im, r, "#ffffff", 0.55, 0.012, 0.0, 0.0)
                put(c, im, r)

    # map: streets from above, the scooter on its way, and the place
    def map(self):
        c, d, L = self.c, self.t, self.L
        fall = P(d, self.dur - 0.30, 0.30, "in_cubic")
        roll = 1500 * (1 - P(d, 0.0, 0.50, "out_cubic")) - 170 * d - 1700 * fall
        grey = _mix(self.pal["ink"], "#ffffff", 0.82)
        r = np.random.default_rng(3)
        for col, (x, w) in enumerate(((-640, 260), (-300, 330), (300, 330), (650, 270))):
            y = -1300 - 160 * (col % 2)
            while y < 1500:
                h = 260 if r.random() < 0.75 else 520
                c.drawRoundRect(rect(x - w / 2, y + roll, x + w / 2, y + h + roll), 34, 34, paint(grey, clamp(0.3 + 2 * d)))
                y += h + 78
        fly = clamp(d / 0.26)  # the ball that the last scene shrank to, on its way to become the scooter
        x, y = 210 * math.sin(math.pi * fly) * (fly < 1), 0.32 * self.hh * (1 - fly) - 330 * math.sin(math.pi * 0.62 * fly) * (fly < 1) - 300 * (fly >= 1) + 330 * P(d, 0.26, 0.6, "out_cubic") + 60 * d
        if fly < 1:
            c.drawCircle(x, y, 90 - 30 * fly, paint(tones(L.get("from", "main"), self.pal)[0]))
        else:
            s = 0.7 + 1.2 * spring(d - 0.26, 0.6, 0.35)
            with at(c, 0, y - 900 * fall, 1, 0):
                scooter_top(c, self.pal["main"], s)
        e = d - L.get("pin", 0.35)
        if e > 0:
            with at(c, 300, 40 + 120 * (1 - P(d, 0, 0.7)) - 900 * fall, max(0.02, spring(e, 1.0, 0.36)), rock(e, 10)):
                pin(c, self.pal["main"], 1.45)
        if fall < 0.5:
            for q in L["words"] if self.words else []:
                b, e = word_box(q), self.t - q["t"]
                if e <= -0.03:
                    continue
                with at(c, q["x"], q["y"], max(0.02, spring(e + 0.04, 0.9, 0.36)), rock(e, 6)):
                    w, h = b[2] - b[0] + 130, max(b[3] - b[1] + 84, 1.35 * q["size"])
                    pill(c, w + 40, h + 40, self.pal["pale"], 0.8)
                    pill(c, w, h, self.pal["main"])
                    say(c, {**q, "x": 0, "y": 0, "move": "still", "tone": "white"}, 1, "#ffffff", 9)

    # type: words alone, from large to their size, with a comet round them
    def type_(self):
        c, d = self.c, self.age
        z = 1 + 0.34 * (1 - P(d, 0, 0.40)) if self.t < 0.5 else 1.0
        c.save()
        c.scale(z, z)
        self.type()
        c.restore()
        u = clamp((d - 0.10) / 0.60)
        if 0 < u < 1:
            r = rect(-430, -300, 430, 300)
            p = skia.Path()
            p.addArc(r, 140, 230)
            runner(c, p, 0.86 * u, 0.14 * math.sin(math.pi * u), stroke(self.big, 1, 18))

    # end: the icon grows out of a point, moves aside, and its name comes out from behind it
    def end(self):
        c, d, L = self.c, self.t, self.L
        S, x0, y0 = 300, L.get("icon_x", 0), L.get("icon_y", -470)
        a = P(d, 0.42, 0.34, "in_out_cubic")
        x, s = x0 * a, spring(d, 0.8, 0.48)
        rings(c, 0, y0, d - 0.03, 640, self.pal["pale"], 0.62)
        if self.words:
            c.save()
            if x0 > 0:
                c.clipRect(rect(-self.hw, -self.hh, x - 0.40 * S, self.hh))
            for q in L["words"]:
                if q.get("part") == "name":
                    e = P(d, q["t"], 0.32, "out_cubic")
                    if e > 0:
                        say(c, {**q, "x": q["x"] + 330 * (1 - e), "move": "still"}, 9, _colour(q, self.big, self.pal), 99)
            c.restore()
        if L.get("logo"):
            im = self.image(L["logo"])
            with at(c, x, y0, max(0.01, s), rock(d, 10, 0.5)):
                r = rect(-S / 2, -S / 2, S / 2, S / 2)
                c.drawRoundRect(r.makeOffset(0, 12), 70, 70, blurred("#1a0508", 0.30, 16))
                c.save()
                c.clipRRect(skia.RRect.MakeRectXY(r, 70, 70), True)
                q = S / 2 * max(1, im.width() / im.height()), S / 2 * max(1, im.height() / im.width())
                c.drawRect(r, paint("#ffffff"))
                put(c, im, rect(-q[0], -q[1], q[0], q[1]))
                c.restore()
        for i, q in enumerate(L.get("cast") or []):  # everybody of the film, together
            n = len(L["cast"])
            im = self._picture(q)
            h = q.get("h", 720)
            self.stand(q, q.get("x", (i - (n - 1) / 2) * -300), self.hh + q.get("low", 60), h, d - 0.45 - 0.09 * i, q.get("act"))
        for q in L["words"]:
            if q.get("part") != "button":
                continue
            b, e = word_box(q), d - q["t"]
            if e <= 0:
                continue
            w, h = b[2] - b[0] + 170, max(b[3] - b[1] + 100, 1.9 * q["size"])
            beat = 1 + 0.035 * max(0, math.sin(2 * math.pi * (e - 0.35) / 0.667)) * (e > 0.35)
            with at(c, q["x"], q["y"], max(0.02, spring(e, 0.9, 0.42)) * beat, rock(e, -6)):
                pill(c, w + 46, h + 46, self.pal["pale"], 0.9 * (1 - 0.75 * P(e, 0.2, 0.4)))
                pill(c, w, h, self.pal["main"])
                path = skia.Path()
                path.addRoundRect(rect(-w / 2 - 20, -h / 2 - 20, w / 2 + 20, h / 2 + 20), h / 2 + 20, h / 2 + 20)
                runner(c, path, 0.55 * e, 0.18 * clamp(e / 0.4), stroke(self.pal["main"], 1, 8))
                if self.words:
                    say(c, {**q, "x": 0, "y": 0, "move": "slide", "tone": "white", "times": None, "t": 0.12}, e, "#ffffff", 9)
        self.type()


def device(c, screen, x, y, w, h, yaw, pitch, roll, pal, d):
    """A phone in space: a body with thickness, the screen on it, light on the glass and a line that runs round it."""
    a, b, g = (math.radians(v) for v in (yaw, pitch, roll))
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    R, eye = Rz @ Rx @ Ry, 2300.0
    r = rect(-w / 2, -h / 2, w / 2, h / 2)

    def plane(z):
        """The matrix that lays flat drawing onto the phone, z units behind its glass."""
        def f(px, py):
            v = R @ np.array([px, py, z])
            s = eye / (eye + v[2])
            return skia.Point(x + v[0] * s, y + v[1] * s)
        m = skia.Matrix()
        m.setPolyToPoly([skia.Point(-w / 2, -h / 2), skia.Point(w / 2, -h / 2), skia.Point(w / 2, h / 2), skia.Point(-w / 2, h / 2)], [f(-w / 2, -h / 2), f(w / 2, -h / 2), f(w / 2, h / 2), f(-w / 2, h / 2)])
        return m
    rad, deep = 0.145 * w, 0.085 * w
    c.save()
    c.concat(plane(deep))
    c.drawRoundRect(r.makeOffset(26, 60), rad, rad, blurred("#1a0508", 0.42, 34))
    c.restore()
    for i in range(14, 0, -1):  # the edge, from the back to the front
        c.save()
        c.concat(plane(deep * i / 14))
        c.drawRoundRect(r, rad, rad, paint(_mix("#1b1c20", "#b9bdc6", 0.75 * math.sin(math.pi * i / 14))))
        c.restore()
    c.save()
    c.concat(plane(0))
    c.drawRoundRect(r, rad, rad, paint("#0c0d10"))
    i = r.makeInset(0.026 * w, 0.026 * w)
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(i, rad * 0.86, rad * 0.86), True)
    c.drawRect(i, paint("#ffffff"))
    if screen is not None:
        put(c, screen, rect(i.left(), i.top(), i.right(), i.top() + i.width() * screen.height() / screen.width()))
    u = (d - 0.3) / 0.8
    if 0 < u < 1:  # light passes over the glass
        q = i.left() - 0.6 * w + 2.2 * w * u
        c.drawRect(i, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(q - 130, 0), skia.Point(q + 130, 90)], [B.color("#ffffff", 0), B.color("#ffffff", 0.35), B.color("#ffffff", 0)])))
    c.restore()
    c.drawRoundRect(rect(-0.13 * w, i.top() + 0.022 * w, 0.13 * w, i.top() + 0.088 * w), 0.033 * w, 0.033 * w, paint("#000000"))
    if d > 0.45:
        p = skia.Path()
        p.addRoundRect(r.makeOutset(34, 34), rad + 34, rad + 34)
        on = clamp((d - 0.45) / 0.2)
        runner(c, p, 0.15 + 0.75 * d, 0.13 * on, stroke("#ffffff", on, 10))
        runner(c, p, 0.60 + 0.75 * d, 0.004, stroke("#ffffff", on, 26))
    c.restore()


# --- one frame -------------------------------------------------------------------------------------------------------

def _draw(c, L, t, S, unit, who, image, words):
    pal, dur, hw, hh = shades(L["colors"]), L["end"] - L["start"], S["hw"], S["hh"]
    leave, left = L.get("leave", "cut"), dur - t
    go = clamp(1 - left / LEAVE[leave]) if LEAVE[leave] else 0.0
    ground, onto = tones(L.get("ground", "light"), pal)[0], tones(L.get("onto", L.get("ground", "light")), pal)[0]
    whole = rect(-hw - 40, -hh - 40, hw + 40, hh + 40)
    c.save()
    c.translate(hw * S["zoom"] * unit, hh * S["zoom"] * unit)
    c.scale(S["zoom"] * unit, S["zoom"] * unit)
    scene = Scene(c, L, t, S, who, image, words)
    draw = getattr(scene, "type_" if L["kind"] == "type" else L["kind"])
    came = L.get("came")  # the ground of the scene before: this one still takes its colour from it for a moment
    base = _mix(tones(came, pal)[0], ground, clamp(t / 0.10)) if came and came != L.get("ground") and L["kind"] != "map" else ground
    if leave in ("gather", "drop", "shrink") and go > 0:
        c.drawRect(whole, paint(_mix(base, onto, clamp(go * 1.25 - 0.1))))
        c.saveLayer(None, skia.Paint(Alphaf=1 - clamp((go - 0.55) / 0.45)))
        if leave == "gather":
            c.rotate(58 * go ** 2)
            c.scale(*[max(0.05, 1 - 0.92 * go ** 1.7)] * 2)
        elif leave == "shrink":
            c.scale(*[max(0.03, 1 - 0.97 * go ** 2)] * 2)
        else:
            c.translate(0, 1000 * go ** 2.2)
        draw()
        c.restore()
    elif leave == "close" and go > 0:  # a circle shuts on what matters, with a paler one just ahead of it
        x, y = 0, 0.34 * hh * go ** 0.7
        R = math.hypot(hw, hh) * (1 - go) ** 1.5 * 1.15 + 90
        c.drawRect(whole, paint(onto))
        c.drawCircle(x, y, R * 1.34, paint(pal["pale"]))
        c.save()
        p = skia.Path()
        p.addCircle(x, y, R)
        c.clipPath(p, True)
        c.drawRect(whole, paint(base))
        c.translate(x, y)
        c.scale(*[1 - 0.55 * go ** 2] * 2)
        c.translate(-x, -y)
        draw()
        c.restore()
    else:
        c.drawRect(whole, paint(base))
        draw()
    c.restore()


def _busy(L, t):
    """Is something moving fast? Then the frame is drawn at several moments, as a shutter sees it."""
    left = L["end"] - L["start"] - t
    if left < LEAVE[L.get("leave", "cut")] + 0.02 or t + L.get("ahead", 0) < 0.50 or L["kind"] in ("ride", "map"):
        return True
    when = [w for q in L["words"] for w in q.get("times") or [q["t"]]] + [i["t"] for i in L.get("items", []) if "t" in i] + [L[a].get("t", 0.5) for a in ("thing", "note") if L.get(a)]
    return L.get("act") == "hop" or L["kind"] == "halo" or any(-0.03 < t - w < 0.28 for w in when)


@lru_cache(4)
def _edge(w, h):
    """How much each point of the picture is out of focus: only near the border of the frame."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.maximum(np.abs(x / (w - 1) * 2 - 1) ** 6, np.abs(y / (h - 1) * 2 - 1) ** 9)
    return np.clip((d - 0.42) / 0.58, 0, 1)[..., None]


def lens(px):
    h, w = px.shape[:2]
    m = _edge(w, h)
    q = cv2.resize(px, (max(2, w // 4), max(2, h // 4)), interpolation=cv2.INTER_AREA)
    q = cv2.resize(cv2.GaussianBlur(q, (0, 0), max(0.6, w / 380)), (w, h), interpolation=cv2.INTER_LINEAR)
    return (px * (1 - m) + q * m + 0.5).astype(np.uint8)


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of scene L at t seconds from its start."""
    S = layout(L, size)
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf = skia.Surface(w, h)
    c, total = surf.getCanvas(), None
    n = (7 if unit > 0.7 else 5) if _busy(L, t) else 1
    if n > 1 and (L["end"] - L["start"] - t < max(0.02, LEAVE[L.get("leave", "cut")]) or t < 0.25 or L["kind"] == "map" and L["end"] - L["start"] - t < 0.3):
        n = 2 * n  # the fastest moves: fewer moments would show as steps
    for i in range(n):
        c.clear(skia.ColorWHITE)
        _draw(c, L, t + (0.5 / 30 * i / (n - 1) if n > 1 else 0), S, unit, who, image, words)
        px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        total = px.astype(np.uint16) if total is None else total + px
    return np.ascontiguousarray(lens(((total + n // 2) // n).astype(np.uint8)))


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame({**L, "leave": "cut"}, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words).astype(np.float32) / 255


def person(L, px, unit, size):
    if L["kind"] == "window":
        q = B.person({**L, "kind": "card"}, (*px[:2], None), unit, size)
        return q
    return B.person({**L, "kind": "jump"}, px, unit, size) if L.get("figure") == "person" else None


def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return L.get("figure") == "person"
def moving(q): return False
def word_at(L, q, t, size): return word_box(q)


def problems(L):
    """What is wrong with a scene's settings, in words."""
    out = []
    if L["kind"] not in KINDS:
        out.append(f"unknown kind of scene '{L['kind']}' (use {', '.join(KINDS)})")
    out += [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t", "move") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
        elif q["move"] not in MOVES:
            out.append(f"words.{i} has an unknown move '{q['move']}' (use {', '.join(MOVES)})")
    if L.get("leave", "cut") not in LEAVE:
        out.append(f"unknown leave '{L['leave']}' (use {', '.join(LEAVE)})")
    out += [f"unknown {a} '{L[a]}' (use {', '.join(GROUNDS)})" for a in ("ground", "onto", "came", "from") if L.get(a, "light") not in GROUNDS]
    fig = L.get("figure")
    if fig is not None and fig != "person" and not (isinstance(fig, dict) and "asset" in fig):
        out.append('figure is "person" or {"asset": name}')
    if fig == "person" and L["kind"] not in PERSON:
        out.append(f"the speaker can stand in: {', '.join(PERSON)}")
    if (fig == "person" or L["kind"] == "window") and not L.get("box"):
        out.append("does not say which part of the footage to show (box)")
    if L["kind"] == "ring" and not L.get("items"):
        out.append("has no items")
    if L["kind"] == "pills" and (not L.get("items") or any("t" not in i for i in L["items"])):
        out.append("needs items, each with t")
    if L.get("big") and "asset" not in L["big"] and L["big"].get("prop") != "doughnut":
        out.append('big is {"asset": name} or {"prop": "doughnut"}')
    return out


def assets(L):
    many = [*L.get("items", []), *(L.get("cast") or []), *(L[a] for a in ("figure", "thing", "big", "screen", "note") if isinstance(L.get(a), dict))]
    return [i["asset"] for i in many if "asset" in i] + ([L["logo"]] if L.get("logo") else [])
