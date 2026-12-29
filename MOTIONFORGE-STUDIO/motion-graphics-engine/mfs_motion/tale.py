"""The drawn tale (style 27, layer type "tale"): a picture book that moves. A figure, or a thing with a face, stands in a painted place and speaks with the voice of the film; what is named is drawn beside it.

The layer (kind "film") has
  "scenes": [{"t", "place", "hero", "side", "shot", "acts": [{"t", "act"}], "things": [{"thing", "asset" or "who", "t", "n"}], "cut"}], the seconds counted from the beginning of the film
  "words":  [{"text", "t", "group", "key", "row", "size"}]: hand-lettered, the words of a "group" stand together until the next group begins; "under": small, below the others
  "say":    [[word, begins, ends], ..] what is said, for the mouth; "loud": how loud, twenty times a second
  "mark":   {"asset", "t", "ratio"}: the client's mark, above the words of the last group
"hero": the name of a figure or a thing, or {"figure", "hair", "wear", "beard", "skin", "glasses", "color", ..} (tale_people), or null. "side": where the things stand, 1 right or -1 left.
"shot": "full", "close" (the face) or "small". "n": a number painted on a thing, for steps.
"who": somebody who comes to the one who speaks, or, in a scene without a hero, up to three people in a row; {"act", "then"}: what they do. "cut": "brush" or "cut"; inside one place the picture only jumps. Words stand above the head and never on the figure.
"""
import functools
import json
import math

import cv2
import numpy as np
import skia
from mfs_type.layout import layout

from . import brand_scenes as B
from .tale_kit import Pen, blob, bow, cl, curve, dark, ez, lerp, light, lum, mix, oval, pop, rect, rgb
from .tale_people import ACTS, FIGURES, HAIRS, WEAR, BEARDS, Figure, pose
from .tale_places import FOOT, PLACES, TOP, WIDE, X0
from .tale_things import CREAM, INK, THINGS

KINDS = ("film",)
COLOURS = ("main", "accent", "ink", "paper")
SHOTS = ("full", "close", "small")
BOIL, HOLD = 8, 15  # drawings of a line in a second; poses in a second: a figure drawn by hand moves on every second picture
SWEEP = (.34, .20)  # seconds the brush needs before and after the second a scene begins
MOST = 3  # things that can stand together


# --- where everything stands: units to picture --------------------------------------------------------------------------

class View:
    """z: pixels per unit. The figure stands on (hx, 0) of the place; the words stand in the box `room` (left, top, right, bottom)."""

    def __init__(self, size):
        self.W, self.H = W, H = size
        self.wide = W > 1.15 * H
        tall = H > 1.5 * W
        self.z = H / 1200 if self.wide else W / 1080 if tall else H / 1590 if W >= H else W / 1080 * max(.68, min(1., (H / W - 1) * .64 + .68))
        self.ground = H * (.92 if self.wide else .84 if tall else .905)
        self.top = (self.ground / self.z) - 930 - 74  # units above the head
        self.away = (430 if self.wide else 205) if not tall else 190  # how far the figure steps aside for things
        y0, y1 = .075 * H if tall else .05 * H, self.ground - 958 * self.z
        self.room = (.06 * W, y0, .94 * W, y1)
        self.half = lambda side: (.5 * W, .10 * H, .955 * W, .46 * H) if side > 0 else (.045 * W, .10 * H, .5 * W, .46 * H)

    def words(self, side): return self.half(side) if self.wide else self.room

    def slots(self, n, side, alone=False, people=False):
        """(x, y, size) in units for n things or people beside the figure, or alone in the place."""
        n = max(1, min(MOST, n))
        if people:  # they stand on the ground
            if not alone:
                return [(side * ((318 if not self.wide else 330) + (i - (n - 1) / 2) * 250), 0, (.86, .74, .62)[n - 1]) for i in range(n)] if self.wide or n == 1 else [(side * (150 + 200 * i), 0, .62) for i in range(n)]
            mid = -side * self.away if self.wide else 0
            return [(mid + (i - (n - 1) / 2) * (0, 420, 325)[n - 1], 0, (1., .94, .84)[n - 1]) for i in range(n)]
        if alone:
            mid = -side * self.away if self.wide else 0
            return [(mid + (i - (n - 1) / 2) * (0, 470, 330)[n - 1], -470, (1.9, 1.2, .84)[n - 1]) for i in range(n)]
        if self.wide:
            return [(side * (430 + (i - (n - 1) / 2) * 310), -190, 1.05 if n < 3 else .76) for i in range(n)]
        x = side * (270 if self.H > 1.5 * self.W else 330)
        return {1: [(x, -520, 1.12)], 2: [(x, -640, .88), (x, -290, .88)], 3: [(x, -762, .70), (x, -470, .70), (x, -178, .70)]}[n]


@functools.lru_cache(maxsize=16)
def view(w, h): return View((w, h))


def scene_at(L, t):
    s = L["scenes"]
    return max((i for i, q in enumerate(s) if q["t"] <= t + 1e-6), default=0)


def swept(L, j):
    """Whether a brush turns the page to scene j; inside the same place the picture only jumps closer or further."""
    q = L["scenes"][j]
    return q.get("cut", "cut" if q["place"] == L["scenes"][j - 1]["place"] else "brush") == "brush"


def ends(L, i): return L["scenes"][i + 1]["t"] if i + 1 < len(L["scenes"]) else L["end"] - L["start"]


def side(q): return q.get("side") or 1


def steps_aside(L, V, q, t):
    """x of the figure: it stands in the middle until the first thing comes. In a wide picture it always leaves room for the words."""
    if V.wide:
        return -side(q) * V.away
    ts = [v["t"] for v in q.get("things") or ()]
    away = V.away + 32 * any(v.get("who") for v in q.get("things") or ())
    return 0. if not ts else -side(q) * away * (1. if min(ts) <= q["t"] + .05 else ez((t - min(ts) + .42) / .42))


def camera(L, V, i, t):
    """(size, x, y in pixels): where the point (0, 0) of the place is on the picture."""
    q, a, b = L["scenes"][i], L["scenes"][i]["t"], ends(L, i)
    x = cl((t - a) / max(.5, b - a))
    shot = q.get("shot", "full")
    z = V.z
    if shot == "close" and q.get("hero") and not V.wide:
        F = figure(L, q)
        hx = steps_aside(L, V, q, t)
        k = 1.42 + .05 * x
        return z * k, V.W / 2 - hx * z * k, V.room[3] + 26 * V.z + (F.top() + 14) * z * k
    k = {"small": .80}.get(shot, 1.) * (1 + .035 * ez(x))
    drift = 16 * (1 if i % 2 else -1) * (x - .5)
    return z * k, V.W / 2 + drift * V.z, V.ground


# --- places, painted once ------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=3)
def sheets(place, main, accent, k):
    """The sheets of a place as pictures, k pixels per unit."""
    out = []
    w, h = int(WIDE * k), int((FOOT - TOP) * k)
    for j, (near, paint) in enumerate(PLACES[place][0](main, accent)):
        s = skia.Surface(w, h)
        c = s.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        c.scale(k, k)
        c.translate(-X0, -TOP)
        paint(Pen(c, 0, 50 + j))
        out.append((near, s.makeImageSnapshot()))
    return out


def _place(c, L, V, q, cam, t):
    k0 = V.z, V.W / 2, V.ground
    res = min(2.2, round(c.unit * V.z * 1.12, 3))
    for near, im in sheets(q["place"], L["colors"]["main"], L["colors"]["accent"], res):
        z = math.exp(lerp(math.log(k0[0]), math.log(cam[0]), near))
        x, y = lerp(k0[1], cam[1], near), lerp(k0[2], cam[2], near)
        x += 26 * V.z * (1 - near) * math.sin(.35 * t)
        dst = skia.Rect.MakeXYWH(x + X0 * z, y + TOP * z, WIDE * z, (FOOT - TOP) * z)
        c.drawImageRect(im, dst, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone))


# --- the mouth -----------------------------------------------------------------------------------------------------------

_SHAPES = {**dict.fromkeys("اأإآىةهعحaàâh", (1., .35)), **dict.fromkeys("وؤouwq", (.48, 0.)), **dict.fromkeys("يئeiy", (.42, 1.)), **dict.fromkeys("بمpbm", (0., .3)), **dict.fromkeys("فڤfv", (.16, .6))}


def mouth(L, t):
    """(how far open, how wide) at second t."""
    for w, a, b in L.get("say") or ():
        if a <= t < b:
            s = [_SHAPES.get(ch, (.36, .55)) for ch in w.lower() if ch.isalpha()] or [(.5, .5)]
            x = (t - a) / max(.05, b - a) * len(s) - .5
            i = int(max(0, math.floor(x)))
            u, v = s[min(i, len(s) - 1)], s[min(i + 1, len(s) - 1)]
            f = cl(x - i)
            loud = L.get("loud")
            k = .42 + .68 * min(1., loud[min(len(loud) - 1, int(t * 20))]) if loud else 1.
            return min(1., lerp(u[0], v[0], f) * k + .03), lerp(u[1], v[1], f)
    return 0., .4


def blink(t, seed=0):
    n = int(t // 3.1)
    at = n * 3.1 + 1.0 + ((n * 7919 + seed * 31) % 17) / 10
    return 1. if at <= t < at + .13 else 0.


# --- figures and things --------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=32)
def _figure(key, main, accent):
    return Figure(json.loads(key), main, accent)


def figure(L, q):
    return person_of(L, q["hero"])


def person_of(L, who): return _figure(json.dumps(who, sort_keys=True), L["colors"]["main"], L["colors"]["accent"])


def _burst(p, k, r, c):
    """The little lines that fly off where something appears."""
    if not 0 < k < 1:
        return
    for i in range(9):
        t = math.radians(40 * i + 12)
        a, b = r * (.92 + .30 * k), r * (.92 + .30 * k + .26 * math.sin(k * math.pi))
        p.line(bow((a * math.cos(t), a * math.sin(t)), (b * math.cos(t), b * math.sin(t))), c, 10, 1 - k * .5)


def _photo(p, px, size, colour, seed):
    """A picture of the client's: a cut-out keeps its shape on a rim of paper, a photo is taped to the page."""
    w, h = px.width(), px.height()
    k = size / max(w, h)
    w, h = w * k, h * k
    dst, src, q = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), skia.Rect.MakeWH(px.width(), px.height()), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    a = px.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3] if px.imageInfo().alphaType() != skia.kOpaque_AlphaType else None
    if a is not None and a[[0, 0, -1, -1], [0, -1, 0, -1]].max() < 30:
        rim = skia.Paint(ImageFilter=skia.ImageFilters.ColorFilter(skia.ColorFilters.Blend(skia.Color4f(*rgb(CREAM), 1).toColor(), skia.BlendMode.kSrcIn), skia.ImageFilters.Dilate(9, 9)))
        p.c.drawImageRect(px, src, dst, q, rim)
        p.c.drawImageRect(px, src, dst, q)
        return
    p.fill(rect(-w / 2 - 18, -h / 2 - 18, w + 36, h + 36, 5), CREAM, 0, 1.2, .6, .3)
    p.c.save()
    p.c.clipPath(rect(-w / 2, -h / 2, w, h, 3), True)
    p.c.drawImageRect(px, src, dst, q)
    p.c.restore()
    p.line(rect(-w / 2 - 18, -h / 2 - 18, w + 36, h + 36, 5), INK, 5, .8)
    with p.at(0, -h / 2 - 18, 1, -4):
        p.fill(rect(-58, -18, 116, 36, 3), light(colour, .3), 0, 1.4, .4)


DIGITS = "٠١٢٣٤٥٦٧٨٩"


def _things(p, L, V, q, t, image):
    ts, col, sd = q.get("things") or [], L["colors"], side(q)
    alone, people = not q.get("hero"), any(v.get("who") for v in ts)
    for j, (v, (x, y, k)) in enumerate(zip(ts, V.slots(len(ts), sd, alone, people))):
        s = t - v["t"]
        if s < -.02:
            continue
        g = pop((s + .04) / .36)
        w = 1 + .08 * math.exp(-max(0., s) * 9) * math.sin(max(0., s) * 26)
        if v.get("who"):  # somebody comes: does not speak, looks at the one who does
            T = math.floor(t * HOLD + 1e-6) / HOLD
            P = pose([{"t": 0, "act": v.get("act", "wave")}, {"t": v["t"] + 1.5, "act": v.get("then", "idle")}] if not v.get("stay") else [{"t": 0, "act": v.get("act", "cheer")}], max(T, v["t"]), T + 1.3 * j, False)
            P["_t"] = T
            p.flat(oval(x, 6, 180 * k, 28 * k), INK, .24 * min(1., g), 12)
            with p.at(x, y, max(.01, k * g), 0, (sd < 0) if not alone else x > 1):
                p.c.scale(w, 2 - w)
                person_of(L, v["who"]).draw(p, P, 0., .6, blink(T, 3 + j))
            continue
        with p.at(x, y, max(.01, k * min(1., g))):  # a dab of paint behind it, so that it is seen in every place
            p.fill(blob((-196, -40), (-150, -160), (0, -200), (150, -164), (200, -20), (156, 146), (10, 196), (-150, 152)), col["paper"], 20 + 40 * j, 6, 0, .7, 1.4, .3)
        with p.at(x, y + 7 * math.sin(t * 2.1 + j * 1.7), max(.01, k * g), 2.4 * math.sin(t * 1.5 + j * 2)):
            p.c.scale(w, 2 - w)
            _burst(p, s / .42, 178, col["accent"])
            if v.get("asset"):
                px = image(v["asset"]) if image else None
                if px is not None:
                    _photo(p, px, 380 if len(ts) == 1 else 330, col["accent"], j)
            else:
                THINGS[v["thing"]][0](p, col["main"], col["accent"])
            if v.get("n"):
                with p.at(-118, -122, 1):
                    p.fill(oval(0, 0, 56), col["accent"], 20); p.line(oval(0, 0, 56), INK, 6)
                    s_ = str(v["n"])
                    path, _, b = letters("".join(DIGITS[int(d)] for d in s_) if L.get("rtl", True) else s_, L["font"])
                    m = skia.Path(path)
                    m.transform(skia.Matrix.Translate(-(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2).postScale(62 / max(.3, b[3] - b[1]), 62 / max(.3, b[3] - b[1])))
                    p.flat(m, "#ffffff" if lum(col["accent"]) < .5 else INK)


def _scene(c, L, V, i, t, image, seed=0):
    q = L["scenes"][i]
    cam = camera(L, V, i, t)
    _place(c, L, V, q, cam, t)
    c.save()
    c.translate(cam[1], cam[2])
    c.scale(cam[0], cam[0])
    boil, T = int(t * BOIL + 1e-6), math.floor(t * HOLD + 1e-6) / HOLD
    back = Pen(c, boil, 11 + i)
    if q.get("hero"):
        x = steps_aside(L, V, q, t)
        back.flat(oval(x, 6, 190, 30), INK, .26, 12)
    _things(Pen(c, boil, 400 + 40 * i), L, V, q, t, image)
    if q.get("hero"):
        F = figure(L, q)
        s = max(T, q["t"])
        P = pose(q.get("acts") or [], s, T, True)
        P["_t"] = T
        slide = (steps_aside(L, V, q, t + .05) - steps_aside(L, V, q, t - .05)) / .1
        P["lean"] = P["lean"] - max(-9., min(9., slide * .012)) * side(q)
        o, w = mouth(L, T)
        p = Pen(c, boil, 700)
        with p.at(x, 0, 1, 0, side(q) < 0):
            F.draw(p, P, o, w, blink(T))
    c.restore()


# --- the brush that turns the page ----------------------------------------------------------------------------------------

def _stroke(V, k, seed):
    """The part of the picture a broad brush has covered when it is k on its way."""
    W, H, n = V.W, V.H, 5
    pts = []
    for r in range(n + 1):
        y = H * (r + .35) / n
        a, b = (-.12 * W, y - H * .09), (1.12 * W, y + H * .05)
        pts += [a, b] if (r + seed) % 2 else [b, a]
    p, out = curve(pts, tight=.55), skia.Path()
    paint = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=H / n * 1.42, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, PathEffect=skia.TrimPathEffect.Make(0, max(.001, k)))
    paint.getFillPath(p, out)
    rough = skia.Path()
    skia.Paint(PathEffect=skia.DiscretePathEffect.Make(30 * V.z, 9 * V.z, seed + 5)).getFillPath(out, rough)
    return rough


# --- words ---------------------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=512)
def letters(text, font):
    """(path for letters of size 1 on the line y = 0, how wide they run, the box of the ink)."""
    p, g = skia.Path(), layout(text, font, 1000)
    for u in g.units:
        q = skia.Path(u.path)
        q.offset(u.x, u.y)
        p.addPath(q)
    p.transform(skia.Matrix.Scale(.001, .001))
    b = p.computeTightBounds()
    return p, b.right() - b.left(), (b.left(), b.top(), b.right(), b.bottom())


def rtl(s): return any("\u0590" <= c <= "\u08ff" for c in s)


def groups(L):
    out = {}
    for i, q in enumerate(L["words"]):
        out.setdefault(q["group"], []).append(i)
    return out


GAP = .27


@functools.lru_cache(maxsize=64)
def _setting(key, w, h):
    """{index: (x, y of the line, size)} in pixels, for all words of the film."""
    L, V, out = json.loads(key), view(w, h), {}
    for g, ids in groups(L).items():
        q0 = L["words"][ids[0]]
        i = scene_at(L, q0["t"] + .02)
        x0, y0, x1, y1 = V.words(side(L["scenes"][i]))
        if L.get("mark") and L["mark"]["t"] <= q0["t"] + 1.5 and g == max(groups(L)):  # the client's mark stands above them
            y0 = lerp(y0, y1, .46)
        rows, room = {}, x1 - x0
        for j in ids:
            rows.setdefault(L["words"][j].get("row", 0), []).append(j)
        base = 178 * V.z * (1. if not V.wide else .92)
        k = 1.
        for _ in range(30):  # as large as the room allows
            ok, lines, y = True, [], 0.
            for r in sorted(rows):
                s = [base * k * L["words"][j].get("size", 1.) for j in rows[r]]
                box = [letters(L["words"][j]["text"], font(L, j))[2] for j in rows[r]]
                ink = [(b[2] - b[0]) * v for b, v in zip(box, s)]
                full = sum(ink) + GAP * max(s) * (len(s) - 1)
                up, down = min(b[1] * v for b, v in zip(box, s)), max(b[3] * v for b, v in zip(box, s))
                if any(L["words"][j].get("key") for j in rows[r]):
                    down += 30 * V.z  # the crayon line below a key word
                ok &= full <= room
                lines.append((rows[r], s, ink, full, y - up))  # rows stand apart by what is drawn, not by the size of the letters
                y += down - up + 34 * V.z
            tall = y - 34 * V.z
            if ok and tall <= y1 - y0:
                break
            k *= .955
        top = y0 + (y1 - y0 - tall) * (.55 if not V.wide else .3)
        for r, s, ink, full, y in lines:
            cx = (x0 + x1) / 2
            right = rtl(" ".join(L["words"][j]["text"] for j in r))
            x = cx + full / 2 if right else cx - full / 2
            for j, v, wd in zip(r, s, ink):
                b = letters(L["words"][j]["text"], font(L, j))[2]
                out[j] = (x - wd - b[0] * v if right else x - b[0] * v, top + y, v)
                x += (-1 if right else 1) * (wd + GAP * max(s))
    return out


def font(L, j): return L["small"] if L["words"][j].get("under") else L["font"]


def setting(L, size):
    keep = {k: L[k] for k in ("words", "scenes", "font", "small", "start", "end")}
    return _setting(json.dumps({**keep, "mark": L.get("mark")}, sort_keys=True, ensure_ascii=False), *size)


def leaves(L, g):
    """The second a group of words goes: with the page, or when the next group comes. A jump inside one place leaves it standing."""
    ids = groups(L)
    later = [L["words"][v[0]]["t"] for k, v in ids.items() if k > g]
    a = L["words"][ids[g][0]]["t"]
    cuts = [q["t"] - (SWEEP[0] * .5 if swept(L, j) else .1) for j, q in enumerate(L["scenes"]) if j and q["t"] > a + .35 and (swept(L, j) or side(q) != side(L["scenes"][j - 1]) or q["place"] != L["scenes"][j - 1]["place"])]
    return min([v - .10 for v in later] + cuts + [1e9])


def _words(c, L, V, t, hidden):
    col, set_, boil = L["colors"], setting(L, (V.W, V.H)), int(t * BOIL + 1e-6)
    gone = {g: leaves(L, g) for g in groups(L)}
    for j, q in enumerate(L["words"]):
        s, away = t - q["t"], gone[q["group"]]
        if s < -.03 or t > away + .12:
            continue
        x, y, v = set_[j]
        path, _, b = letters(q["text"], font(L, j))
        g = pop((s + .05) / .30) * (1 - ez((t - away) / .12))
        if g < (.35 if t > away else .02):
            continue
        mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        p = Pen(c, boil, 900 + 9 * j)
        c.save()
        c.translate(x + mx * v, y + my * v)
        c.rotate((0 if q.get("under") else 1.3 * math.sin(j * 2.4)) + (1 - min(1., g)) * 9 * (-1 if j % 2 else 1))
        c.scale(g, g)
        m = skia.Path(path)
        m.transform(skia.Matrix.Translate(-mx, -my).postScale(v, v))
        fill, u = key_colour(col) if q.get("key") else col["ink"], v / 178
        rim = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*rgb(col["paper"]), 1), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=30 * max(.55, u), StrokeJoin=skia.Paint.kRound_Join)
        sh = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*rgb(INK), .30), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=30 * max(.55, u), StrokeJoin=skia.Paint.kRound_Join, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7 * max(.5, u)))
        c.save(); c.translate(0, 8 * u); c.drawPath(m, sh); c.restore()
        c.drawPath(m, rim)
        if j in hidden:  # the paper it is written on stays
            c.restore()
            continue
        p.fill(m, fill, 14, .35, .5, .55, max(.5, u))
        if q.get("key") and s > .16:  # a crayon draws a line below it
            w = (b[2] - b[0]) * v
            line = bow((-w * .50, 0), (-w * .16, 9 * u), (w * .18, -3 * u), (w * .50, 6 * u))
            if rtl(q["text"]):
                line.transform(skia.Matrix.Scale(-1, 1))
            c.save(); c.translate(0, (b[3] - my) * v + 26 * u)
            k = min(1., (s - .16) / .28)
            c.clipRect(skia.Rect.MakeLTRB(w * (.55 - 1.1 * k), -60, w * .55, 60) if rtl(q["text"]) else skia.Rect.MakeLTRB(-w * .55, -60, w * (-.55 + 1.1 * k), 60))
            p.line(line, col["paper"], 25 * max(.5, u)); p.line(line, fill, 13 * max(.5, u))
            c.restore()
        c.restore()


def key_colour(col):
    """The accent, dark enough to be read on paper; the main colour when that needs less darkening, as with a yellow accent."""
    def down(c, n=0):
        while (lum(col["paper"]) + .05) / (lum(c) + .05) < 4.4:
            c, n = mix(c, "#3a1020", .12), n + 1
        return n, c
    a, b = down(col["accent"]), down(col["main"])
    return b[1] if a[0] > 4 and b[0] < a[0] else a[1]


def _mark(c, L, V, t, image):
    m = L.get("mark")
    if not m or t < m["t"] or not image or (px := image(m["asset"])) is None:
        return
    x0, y0, x1, y1 = V.words(side(L["scenes"][-1]))
    h = (y1 - y0) * .40
    w = h * m.get("ratio", px.width() / px.height())
    if w > .8 * (x1 - x0):
        w, h = .8 * (x1 - x0), .8 * (x1 - x0) / m.get("ratio", 1.)
    c.save()
    c.translate((x0 + x1) / 2, y0 + (y1 - y0) * .21)
    g = pop((t - m["t"]) / .4)
    c.scale(max(.01, g), max(.01, g))
    a, b = w / 2 + 34 * V.z, h / 2 + 26 * V.z
    p = Pen(c, int(t * BOIL), 990)
    if m.get("plate", True):
        p.fill(blob((-a, -b * .8), (-a * .4, -b * 1.04), (a * .5, -b), (a, -b * .7), (a * 1.02, b * .5), (a * .7, b * 1.02), (-a * .5, b), (-a * 1.02, b * .7)), L["colors"]["paper"], 0, 1.4, .5, .3)
    c.drawImageRect(px, skia.Rect.MakeWH(px.width(), px.height()), skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    c.restore()


# --- the picture ---------------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=4)
def _paper(w, h):
    r = np.random.default_rng(3)
    n = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), max(.6, w / 1500)) * 1.6 + .5 * cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), max(.6, w / 300)) * (w / 200)
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32)
    return ((1 + .020 * np.clip(n, -2.5, 2.5)) * (1 - .13 * np.clip(x * x * .55 + y * y * .6 - .35, 0, 1)))[..., None].astype(np.float32)


class _Canvas:
    """A canvas that remembers how many pixels a point has."""
    def __init__(self, c, unit): self._c, self.unit = c, unit
    def __getattr__(self, n): return getattr(self._c, n)


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    V = view(*size)
    w, h = (int(round(v * unit)) for v in size)
    s = skia.Surface(w, h)
    c = _Canvas(s.getCanvas(), unit)
    c.clear(skia.ColorBLACK)
    c.scale(unit, unit)
    n, i = len(L["scenes"]), scene_at(L, t)
    nxt = next((j for j in range(1, n) if swept(L, j) and L["scenes"][j]["t"] - SWEEP[0] <= t < L["scenes"][j]["t"] + SWEEP[1]), None)
    if nxt is None:
        _scene(c, L, V, i, t, image)
    else:
        a = L["scenes"][nxt]["t"] - SWEEP[0]
        k = ez((t - a) / sum(SWEEP))
        k = lerp((t - a) / sum(SWEEP), k, .5)
        _scene(c, L, V, nxt - 1, t, image)
        front, back = _stroke(V, k, nxt), _stroke(V, max(0., k - .16), nxt)
        c.save(); c.clipPath(front, True)
        Pen(c, nxt, 77).fill(rect(-20, -20, V.W + 40, V.H + 40), L["colors"]["accent"], 8, 1, 0, 1.2, 1.6, .6)
        c.restore()
        if k > .16:
            c.save(); c.clipPath(back, True)
            _scene(c, L, V, nxt, max(t, L["scenes"][nxt]["t"]), image)
            c.restore()
    hidden = frozenset() if words is True else frozenset(range(len(L["words"]))) if words is False else frozenset(words)
    _mark(c, L, V, t, image)
    _words(c, L, V, t, hidden)
    px = s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].astype(np.float32) * _paper(w, h)
    return np.clip(px + .5, 0, 255).astype(np.uint8)


# --- what the renderer and the checks ask of a scene ----------------------------------------------------------------------

def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, max(0., L["end"] - L["start"] - 1 / 30), size, unit, None, image, words)


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)
def moving(q): return False


def _index(L, q): return next(i for i, w in enumerate(L["words"]) if w is q or w == q)


def at_rest(L, q):
    """The second at which a word stands and can be read."""
    end = min(leaves(L, q["group"]), L["end"] - L["start"])
    return round(min(q["t"] + .42, max(q["t"] + .1, end - .04)), 2)


def on_screen(L, q, size):
    """The word's place on the picture at that second."""
    j = _index(L, q)
    x, y, v = setting(L, tuple(size))[j]
    b = letters(q["text"], font(L, j))[2]
    box = [x + b[0] * v, y + b[1] * v, x + b[2] * v, y + b[3] * v]
    return box, box


def word_at(L, q, t, size):
    S, b = B.stage(*size), on_screen(L, q, size)[0]
    return [(v - size[i % 2] / 2) / S["zoom"] + (S["lift"] if i % 2 else 0) for i, v in enumerate(b)]


def hero_box(L, t, size):
    """The figure's box at second t, without hands that reach out: [left, top, right, bottom]."""
    V, i = view(*size), scene_at(L, t)
    q = L["scenes"][i]
    if not q.get("hero"):
        return None
    F, (z, x, y) = figure(L, q), camera(L, V, i, t)
    hx, wide = steps_aside(L, V, q, t), 175 if not F.thing else 110 * F.tk
    return [x + (hx - wide) * z, y - F.top() * z, x + (hx + wide) * z, y]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if not L.get("scenes"):
        return [*out, "needs scenes: the places of the tale"]
    before = -1.
    for i, q in enumerate(L["scenes"]):
        if miss := [a for a in ("t", "place") if a not in q]:
            out.append(f"scenes.{i} has no {', '.join(miss)}")
            continue
        if q["place"] not in PLACES:
            out.append(f"scenes.{i}: unknown place '{q['place']}' (use {', '.join(PLACES)})")
        if q["t"] <= before:
            out.append(f"scenes.{i} does not begin after the one before it")
        before = q["t"]
        out += [f"scenes.{i}: {p}" for p in hero_problems(q.get("hero"))]
        if q.get("side") not in (None, 1, -1):
            out.append(f"scenes.{i}: side is 1 (the things stand on the right) or -1")
        if q.get("shot", "full") not in SHOTS:
            out.append(f"scenes.{i}: unknown shot '{q['shot']}' (use {', '.join(SHOTS)})")
        if len(q.get("things") or ()) > MOST:
            out.append(f"scenes.{i} has {len(q['things'])} things; {MOST} can stand together")
        for v in q.get("things") or ():
            if "t" not in v:
                out.append(f"scenes.{i}: a thing has no t")
            if v.get("who"):
                out += [f"scenes.{i}: {p}" for p in hero_problems(v["who"])]
            elif not v.get("asset") and v.get("thing") not in THINGS:
                out.append(f"scenes.{i}: unknown thing '{v.get('thing')}' (use {', '.join(THINGS)}, or give an asset)")
        if 0 < sum(bool(v.get("who")) for v in q.get("things") or ()) < len(q.get("things") or ()):
            out.append(f"scenes.{i}: people and things cannot stand together in one scene; make two scenes")
        if q.get("cut", "brush") not in ("brush", "cut"):
            out.append(f"scenes.{i}: unknown cut '{q['cut']}' (use brush or cut)")
        for v in q.get("acts") or ():
            if v.get("act") not in ACTS or "t" not in v:
                out.append(f"scenes.{i}: unknown act '{v.get('act')}' (use {', '.join(ACTS)}), with its t")
    last = (-1, -1.)
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "t", "group") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
            continue
        if not str(q["text"]).strip():
            out.append(f"words.{i} is empty")
        if (q["group"], q["t"]) < last:
            out.append(f"words.{i} ('{q['text']}') is not in the order of the groups and their seconds")
        last = q["group"], q["t"]
    if (m := L.get("mark")) and (miss := [a for a in ("asset", "t") if a not in m]):
        out.append(f"mark has no {', '.join(miss)}")
    return out


def hero_problems(h):
    if h is None:
        return []
    h = {"figure": h} if isinstance(h, str) else h
    out = []
    if h.get("figure", "girl") not in FIGURES and h.get("figure") not in THINGS:
        out.append(f"unknown figure '{h.get('figure')}' (people: {', '.join(FIGURES)}; or a thing: {', '.join(THINGS)})")
    for k, known in (("hair", HAIRS), ("wear", WEAR), ("beard", BEARDS)):
        if h.get(k) and h[k] not in known:
            out.append(f"unknown {k} '{h[k]}' (use {', '.join(known)})")
    return out


def assets(L): return [v["asset"] for q in L.get("scenes") or () for v in q.get("things") or () if v.get("asset")] + ([L["mark"]["asset"]] if L.get("mark") else [])
