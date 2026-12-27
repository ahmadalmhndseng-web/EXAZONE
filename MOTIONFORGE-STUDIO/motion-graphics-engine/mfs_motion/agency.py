"""Layers of the agency style ("directing": "agency"): the words said walk through the room with the speaker.

Four voices speak in the type: "plain" (round, white, with a warm glow), "key" (the same shape, heavy, in the accent
colour, with a body behind it), "script" (small, handwritten, for linking words) and "shock" (very tall, for the word that
has to hit). In a brief and in `row` they are written as  word  *word  ~word  !word.

Layers of ROOM are pinned to the scene by `attach`; those of FLAT belong to the frame. All times are seconds of the layer.
"""
import functools
import math
import random

import numpy as np
import skia

from mfs_type.draw import color
from mfs_type.layout import cached, is_arabic_char

from . import ease
from .ease import clamp, progress
from .space import _gone, _paint, _tilt, bent, mix

MARKS = {"*": "key", "~": "script", "!": "shock"}
IN = 0.13  # seconds in which one part of a word straightens up
STEP = 0.045  # from one part to the next
LIVE = ("ag_tiles",)  # show the footage itself


def voice_of(text):
    """("words", voice) of a piece of text as the brief writes it."""
    return (text[1:].strip(), MARKS[text[0]]) if text[:1] in MARKS else (text.strip(), "plain")


def tall_of(text):
    return 1.62 if any(is_arabic_char(c) for c in text) else 1.28  # Latin display type is condensed already


def shape(L, q):
    """(layout, how much taller than wide it is drawn) of a row."""
    v = q.get("voice", "plain")
    return cached(q["text"], L["fonts"][v], round(q["size"], 2), None, "center", 1.0, 0.0, "parts"), (tall_of(q["text"]) if v == "shock" else 1.0)


def bounds(L, q):
    """Upright box around a row where it stands, relative to its layer."""
    lay, k = shape(L, q)
    a, b, c, d = lay.bounds
    r = math.radians(q.get("rot", 0))
    pts = [(math.cos(r) * x - math.sin(r) * y * k, math.sin(r) * x + math.cos(r) * y * k) for x in (a, c) for y in (b, d)]
    x, y = q.get("x", 0), q.get("y", 0)
    return [min(p[0] for p in pts) + x, min(p[1] for p in pts) + y, max(p[0] for p in pts) + x, max(p[1] for p in pts) + y]


def _luma(c):
    r, g, b = (int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def light(c):
    """A colour like yellow, on which white cannot be read and which cannot be read on white."""
    return _luma(c) > 0.42


def vivid(c):
    """The same colour as bright as it gets."""
    v = [int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    k = max(1.0, 238 / max(*v, 1))
    return mix("#" + "".join(f"{min(255, round(x * k)):02x}" for x in v), "#ffffff", 0.06)


def paper(L):
    """The colour of large areas: the client's second colour, or the accent."""
    return L["colors"][1] if len(L["colors"]) > 1 else L["colors"][0]


def print_(L):
    """The colour of type on white paper: the first of the client's colours that can be read there."""
    return next((c for c in L["colors"] if not light(c)), "#1a1614")


def inks(L):
    """(light, mid, deep) of the accent colour. On a dark place it is brighter, or it would sink into it."""
    c = L["colors"][0]
    if light(c):  # it has one shade, and a dark one under it
        return (print_(L), mix(print_(L), "#ffffff", 0.2), mix(c, "#000000", 0.05)) if L.get("pale") else (c, mix(c, "#000000", 0.10), mix(mix(c, "#000000", 0.55), "#201000", 0.4))
    if L.get("pale"):  # where neither red can be read: a white face, the accent stays in its body
        return "#ffffff", "#e8e0d8", mix(c, "#000000", 0.12)
    if L.get("paper") and paper(L) == c:  # on paper of the accent colour the same word has to be light
        return "#ffffff", "#d9d2ca", "#3a0c08"
    return (vivid(c), mix(vivid(c), c, 0.5), mix(c, "#000000", 0.30)) if L.get("dark") else (c, mix(c, "#000000", 0.14), mix(c, "#000000", 0.50))


def _rim(L):
    return mix(print_(L), "#000000", 0.35) if light(L["colors"][0]) else "#ffffff"


# --- one word, in its voice -----------------------------------------------------------------------

def _soft(cv, s, draw):
    if s > 0.6:
        cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(s, s)))
        draw()
        cv.restore()
    else:
        draw()


def _body(cv, path, s, a, cols, face, rim=0.0, k=1.0, edge="#ffffff"):
    """A word with a body that goes down and to the side, then its face."""
    deep = max(3, round(0.060 * s))
    for j in range(deep, 0, -2):
        cv.save()
        cv.translate(0.42 * j, 0.62 * j / k)
        cv.drawPath(path, _paint(mix(cols[2], "#000000", 0.45 * j / deep), a))
        cv.restore()
    if rim:
        cv.drawPath(path, _paint(edge, a * rim, 0.050 * s))
    cv.drawPath(path, _paint(face, a))


def _part(cv, path, ink, voice, s, q, a, L, way, under, k=1.0):
    """One part of a word, q seconds after it starts. under: only its glow and shade, so that they lie below every part."""
    if q <= 0 or under and L.get("glow", 1) is None:  # "glow": null draws the letters alone
        return
    e = ease.out_cubic(clamp(q / IN))
    cols, cx, cy = inks(L), ink.centerX(), ink.centerY()
    if voice in ("plain", "script"):
        cv.save()
        cv.translate(cx, cy)
        cv.rotate(way * 40 * (1 - e))
        cv.translate(-cx, -cy)
        if under:
            flare = 0.34 + 0.55 * math.exp(-max(0.0, q - 0.6 * IN) * 5.5)
            cv.drawPath(path, _paint("#000000", (0.62 if L.get("dark") else 0.80) * a * e, blur=(0.06 if L.get("dark") else 0.09) * s))
            cv.drawPath(path, _paint(L.get("glow", "#ffc27a"), flare * a * e, blur=0.15 * s))
        else:
            cv.drawPath(path, _paint(mix("#8c8c8c", "#ffffff", clamp(q / IN)), a * (0.25 + 0.75 * e)))
        cv.restore()
    elif voice == "key":
        z = clamp(q / 0.10)
        if under:
            cv.drawPath(path, _paint("#000000", 0.55 * a * z, blur=0.10 * s))
            if L.get("dark"):
                cv.drawPath(path, _paint(cols[0], 0.55 * a * z, blur=0.16 * s))
        else:
            _soft(cv, (1 - z) * 0.10 * s, lambda: _body(cv, path, s, a * z, cols, cols[0]))
    else:  # shock: grey, white, then the accent colour runs through it
        z = clamp(q / 0.07)
        c = mix("#7a7a7a", "#ffffff", clamp(q / 0.10))
        c = mix(c, cols[0], clamp((q - 0.16) / 0.10))
        if under:
            cv.drawPath(path, _paint("#ffffff", 0.75 * a * z * math.exp(-max(0.0, q - 0.12) * 9), blur=0.10 * s))
            cv.drawPath(path, _paint("#000000", 0.6 * a * z, blur=0.09 * s))
        else:
            _body(cv, path, s, a * z, cols, c, L.get("rim", 0.95), k, _rim(L))


def _own(L, q):
    """The layer with the colours a row asks for itself."""
    return {**L, **{k: q[k] for k in ("dark", "pale") if k in q}}


def _row(cv, L, q, t, a, under):
    """A row of words. q: {"text", "voice", "size", "x", "y", "rot", "times": when each word comes}; dark, pale: its own colours."""
    L = _own(L, q)
    lay, k = shape(L, q)
    voice, s, way = q.get("voice", "plain"), q["size"], -1 if lay.rtl else 1
    cv.save()
    cv.translate(q.get("x", 0), q.get("y", 0))
    cv.rotate(q.get("rot", 0))
    cv.scale(1, k)
    seen, times = {}, q["times"]
    for u in lay.units:
        i = seen[u.word] = seen.get(u.word, -1) + 1
        if u.ink.isEmpty():
            continue
        w = min(u.word, len(times) - 1)
        room = (times[w + 1] - times[w]) if w + 1 < len(times) else 0.5
        cv.save()
        cv.translate(u.x, u.y)
        _part(cv, u.path, u.ink, voice, s, t - times[w] - i * min(STEP, 0.13 * room), a, L, way, under, k)
        cv.restore()
    cv.restore()


def flight(q, t):
    """(scale, blur) of a row that hangs nearer to the camera than the person: it grows as it is passed and flies out of the picture.
    drift: growth a second while it is read. fly: [from, to]: the seconds in which it goes past the camera."""
    k = 1 + q.get("drift", 0) * max(0.0, t - q["times"][0])
    if not q.get("fly"):
        return k, 0.0
    p = clamp((t - q["fly"][0]) / (q["fly"][1] - q["fly"][0]))
    return k * (1 + 4.2 * p ** 2.4), 0.10 * max(0.0, p - 0.45)


def _rows(cv, L, rows, t, a):
    r, (x, y) = math.radians(L.get("rotation", 0)), L.get("eye") or (0, 0)
    x, y = x - L.get("x", 0), y - L.get("y", 0)  # where the camera looks, in the layer's own directions
    x, y = math.cos(r) * x + math.sin(r) * y, -math.sin(r) * x + math.cos(r) * y

    def one(q, under):
        k, blur = flight(q, t)
        if k == 1:
            _row(cv, L, q, t, a, under)
        elif not (q.get("fly") and t >= q["fly"][1]):
            cv.save()
            cv.translate(x, y)
            cv.scale(k, k)
            cv.translate(-x, -y)
            _soft(cv, blur * q["size"], lambda: _row(cv, L, q, t, a, under))
            cv.restore()
    for under in (True, False):
        for q in rows:
            one(q, under)


def lines(cv, L, t, n, ctx):
    """Rows of words in their voices, standing at an angle in the room (yaw, pitch)."""
    if L.get("yaw") or L.get("pitch"):
        _tilt(cv, L.get("yaw", 0), L.get("pitch", 0), 2600)
    z = _gone(t, n, 0.10)
    _soft(cv, (1 - z) * 0.18 * max(q["size"] for q in L["rows"]), lambda: _rows(cv, L, L["rows"], t, z))


# --- the selection box ----------------------------------------------------------------------------

def box(cv, L, t, n, ctx):
    """A designer's selection grows out of one dot; the word inside lights up, the dashes close, sparks fly off a corner."""
    q = {"text": L["text"], "voice": "key", "size": L["size"], "times": [0.10]}
    a, b, c, d = bounds(L, q)
    s, g, cols = L["size"], _gone(t, n, 0.10), inks(L)
    pad = 0.16 * s
    a, b, c, d = a - 1.5 * pad, b - pad, c + 1.5 * pad, d + pad
    cx, cy = (a + c) / 2, (b + d) / 2
    flare = math.exp(-((t - 0.52) / 0.16) ** 2)
    if t > 0.10:
        for under in (True, False):
            if under:
                lay, _ = shape(L, q)
                for u in lay.units:
                    cv.save()
                    cv.translate(u.x, u.y)
                    cv.drawPath(u.path, _paint(cols[0], g * (0.35 + 0.65 * flare) * clamp((t - 0.25) / 0.2), blur=(0.12 + 0.16 * flare) * s))
                    cv.restore()
            _row(cv, L, q, t, g, under)
        if flare > 0.03:
            lay, _ = shape(L, q)
            for u in lay.units:
                cv.save()
                cv.translate(u.x, u.y)
                cv.drawPath(u.path, _paint(mix(cols[0], "#ffffff", 0.55), 0.8 * g * flare))
                cv.restore()
    wide, high = ease.out_quint(clamp((t - 0.04) / 0.16)), ease.out_quint(clamp((t - 0.13) / 0.18))
    x0, x1 = cx + (a - cx) * wide, cx + (c - cx) * wide
    y0, y1 = cy + (b - cy) * high, cy + (d - cy) * high
    drawn = ease.in_out_cubic(clamp((t - 0.24) / 0.22))
    if drawn > 0:
        path = skia.Path()
        for (px, py), (qx, qy) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            path.moveTo(px, py)
            path.lineTo(px + (qx - px) * drawn, py + (qy - py) * drawn)
        close = clamp((t - 0.62) / 0.12)
        line = _paint(cols[0], g, max(1.6, 0.014 * s))
        line.setStrokeCap(skia.Paint.kButt_Cap)
        if close < 1:
            line.setPathEffect(skia.DashPathEffect.Make([0.075 * s, 0.055 * s * (1 - close) + 0.01], -0.10 * s * t))
        cv.drawPath(path, line)
    q = 0.046 * s * (1 + 0.6 * math.exp(-t * 14)) * ease.out_back(clamp(t / 0.10))
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        cv.drawRect(skia.Rect(x - q, y - q, x + q, y + q), _paint(cols[0], g))
        cv.drawRect(skia.Rect(x - q, y - q, x + q, y + q), _paint("#ffffff", 0.55 * g, max(1.0, 0.008 * s)))
    p = (t - 0.76) / 0.42  # three sparks from the last corner
    if 0 < p < 1:
        side = -1 if L.get("rtl", True) else 1
        for i, (ang, far, long) in enumerate(((28, 1.0, 0.34), (52, 1.25, 0.28), (79, 0.9, 0.22))):
            r = (0.10 + ease.out_cubic(p) * far) * s
            th = math.radians(ang)
            ux, uy = side * math.cos(th), math.sin(th)
            bx, by = (x1 if side > 0 else x0) + ux * r, y1 + uy * r
            m = long * s * (1 - p) + 0.02 * s
            tri = skia.Path()
            tri.moveTo(bx + ux * m, by + uy * m)
            tri.lineTo(bx - uy * 0.045 * s, by + ux * 0.045 * s)
            tri.lineTo(bx + uy * 0.045 * s, by - ux * 0.045 * s)
            tri.close()
            cv.drawPath(tri, _paint(cols[0], g * (1 - p) ** 0.5))


# --- the ring -------------------------------------------------------------------------------------

def ring(cv, L, t, n, ctx):
    """Words on a ring around the person. part "back": over the head, readable. part "front": the same words come past
    before the camera, out of focus and seen from behind, so mirrored."""
    front, s, r = L.get("part") == "front", L["size"], L["r"]
    words, lay = bent(L["text"], L["fonts"]["plain"], round(s, 1), round(r, 1), front)
    keys, voiced = bent(L["text"], L["fonts"]["key"], round(s, 1), round(r, 1), front)[0], L.get("voices") or []
    g, cols, way = _gone(t, n, 0.12), inks(L), -1 if lay.rtl else 1
    if front:
        cv.saveLayer(None, skia.Paint(Alphaf=0.72 * g, ImageFilter=skia.ImageFilters.Blur(0.085 * s, 0.085 * s)))
        cv.rotate(way * L.get("turn", 10) * (0.5 - t / n))
        cv.scale(-1, 1)
    for under in ((False,) if front else (True, False)):
        for i, ((w, plain), (_, heavy)) in enumerate(zip(words, keys)):
            key = w < len(voiced) and voiced[w] == "key"
            path = heavy if key else plain
            q = t - L["times"][min(w, len(L["times"]) - 1)] - (0.18 if front else 0)
            if q <= 0:
                continue
            ink = path.computeTightBounds()
            if front:
                cv.drawPath(path, _paint(cols[0] if key else "#ffffff", clamp(q / 0.25)))
            else:
                _part(cv, path, ink, "key" if key else "plain", s, q, g, L, way * 0.5, under)
    if front:
        cv.restore()


# --- strokes: brush, exclamation marks, splinters -------------------------------------------------

def brush(cv, L, t, n, ctx):
    """A dry red brush runs along an arc. r, from, sweep (degrees)."""
    p, g, rnd, r, w = ease.out_cubic(clamp(t / 0.34)), _gone(t, n, 0.14), random.Random(L.get("seed", 5)), L["r"], L["w"]
    cols = inks(L)
    for i in range(30):
        at = (i / 29 - 0.5) * 2
        late, long = rnd.uniform(0, 0.12), rnd.uniform(0.78, 1.0) * (1 - 0.18 * at * at)
        q = clamp((p - late) / (1 - late))
        width = w / 30 * rnd.uniform(0.7, 2.6)
        dx = at * w / 2
        path, a0 = skia.Path(), L.get("from", -90) + rnd.uniform(0, 6)
        rr = r + dx
        path.addArc(skia.Rect(-rr, -rr * 1.12, rr, rr * 1.12), a0, L.get("sweep", 120) * long * q)
        paint = _paint(mix(cols[0], cols[2], rnd.random() * 0.8), g * rnd.uniform(0.55, 1.0), width)
        if i % 3 == 0:
            paint.setPathEffect(skia.DashPathEffect.Make([rnd.uniform(0.2, 0.7) * r, rnd.uniform(0.01, 0.05) * r], rnd.uniform(0, r)))
        cv.drawPath(path, paint)


def marks(cv, L, t, n, ctx):
    """Three strokes with dots: something is wrong here."""
    s, g = L["size"], _gone(t, n, 0.12)
    for i, (ang, long) in enumerate(((-16, 0.92), (6, 1.0), (28, 0.86))):
        q = ease.out_back(clamp((t - 0.03 * i) / 0.13), 1.4)
        if q <= 0:
            continue
        cv.save()
        cv.translate(L.get("side", 1) * (i - 1) * 0.30 * s, 0)
        cv.rotate(ang * L.get("side", 1) + 3 * math.sin(t * 9 + i))
        h = long * s * q
        path = skia.Path()
        path.moveTo(-0.085 * s, -h)
        path.lineTo(0.085 * s, -h)
        path.lineTo(0.030 * s, -0.24 * s)
        path.lineTo(-0.030 * s, -0.24 * s)
        path.close()
        path.addCircle(0, -0.07 * s, 0.062 * s)
        for paint in (_paint("#000000", 0.5 * g, blur=0.08 * s), _paint("#ffd98a", 0.75 * g, blur=0.13 * s), _paint("#ffffff", g)):
            cv.drawPath(path, paint)
        cv.restore()


@functools.lru_cache(maxsize=16)
def _splinters(a, b, c, d, seed):
    """Triangles that cover a box, with the way each one flies."""
    r, nx, ny = np.random.default_rng(seed), 9, 4
    x, y = np.meshgrid(np.linspace(a, c, nx), np.linspace(b, d, ny))
    x[:, 1:-1] += r.uniform(-0.36, 0.36, (ny, nx - 2)) * (c - a) / (nx - 1)
    y[1:-1] += r.uniform(-0.36, 0.36, (ny - 2, nx)) * (d - b) / (ny - 1)
    out = []
    for i in range(ny - 1):
        for j in range(nx - 1):
            p = [(float(x[i + u, j + v]), float(y[i + u, j + v])) for u, v in ((0, 0), (0, 1), (1, 1), (1, 0))]
            for tri in (((0, 1, 2), (0, 2, 3)) if r.random() < 0.5 else ((0, 1, 3), (1, 2, 3))):
                q = [p[k] for k in tri]
                mx, my = sum(v[0] for v in q) / 3, sum(v[1] for v in q) / 3
                out.append((q, mx, my, *(float(v) for v in r.uniform((0.5, -0.5, -220, 0.0), (1.3, 0.5, 220, 1.0)))))
    return out


def shards(cv, L, t, n, ctx):
    """A word breaks into splinters that fly past the camera. The word itself is another layer that ends where this one starts."""
    q = {**L["row"], "x": 0, "y": 0, "rot": 0, "times": [-9.0]}
    a, b, c, d = bounds(L, q)
    s, cols = q["size"], inks(L)
    lay, k = shape(L, q)
    p = ease.out_cubic(clamp(t / n))
    word = skia.Path()
    for u in lay.units:
        word.addPath(u.path, skia.Matrix.Translate(u.x, u.y).postScale(1, k))
    lift = L.get("lift", 0.0)
    for tri, mx, my, far, bend, spin, z in _splinters(round(a, 1), round(b, 1), round(c, 1), round(d, 1), L.get("seed", 3)):
        dx, dy = mx / max(c, 1), my / max(d, 1)
        cv.save()
        cv.translate(mx + (dx * 1.9 + bend * 0.6) * far * p * 2.2 * s, my + ((dy * 0.9 + bend) * far - lift * (0.6 + 0.6 * z)) * p * 1.9 * s + 0.35 * s * p * p)
        cv.rotate(spin * p)
        zoom = 1 + (z * 0.9 - 0.45) * p
        _tilt(cv, spin * 0.9 * p, spin * 0.5 * p, 1800)
        cv.scale(zoom, zoom)
        cv.translate(-mx, -my)
        path = skia.Path()
        path.addPoly([skia.Point(*v) for v in tri], True)
        piece = skia.Op(word, path, skia.PathOp.kIntersect_PathOp)
        alpha = 1 - clamp((t / n - 0.55 - 0.25 * z) / 0.2)
        if piece is not None and not piece.isEmpty():
            cv.drawPath(piece, _paint(mix(cols[0], cols[2], z * 0.8), alpha))
        cv.drawPath(path, _paint(mix(cols[0], cols[2], z), alpha * clamp(p * 6) * 0.55 * (z > 0.45)))
        cv.restore()


# --- live close-ups -------------------------------------------------------------------------------

def tiles(cv, L, t, n, ctx):
    """Cut-outs of the running footage (an eye, the mouth) hang in the room as tilted pictures.
    tiles: [{"x", "y", "w", "h", "t", "yaw", "rot", "track": [[time, cx, cy, width], ..]}], the track in pixels of the source."""
    g = _gone(t, n, 0.12)
    src = ctx["footage"]() if ctx.get("footage") else None
    for q in L["tiles"]:
        e = ease.out_back(clamp((t - q["t"]) / 0.40), 1.1)
        if t <= q["t"]:
            continue
        w, h = q["w"], q["h"]
        cv.save()
        cv.translate(q["x"], q["y"])
        cv.rotate(q.get("rot", 0) * (2 - e))
        _tilt(cv, q.get("yaw", 0) * (1 + 1.6 * (1 - e)) + 2.5 * math.sin(1.3 * t + q["x"]), 0, 1500)
        cv.scale(max(e, 0.01), max(e, 0.01))
        r = skia.Rect(-w / 2, -h / 2, w / 2, h / 2)
        for blur, dy, a in ((0.10, 0.10, 0.55), (0.03, 0.03, 0.45)):
            cv.drawRect(r.makeOffset(0.03 * w, dy * h), _paint("#000000", a * g, blur=blur * w))
        if src is None:
            cv.drawRect(r, _paint("#6b5148", g))
        else:
            ts, H, W = [k[0] for k in q["track"]], *src.shape[:2]
            cx, cy, wide = (float(np.interp(t, ts, [k[i] for k in q["track"]])) for i in (1, 2, 3))
            high = wide * h / w
            x0, y0 = min(max(cx - wide / 2, 0), W - wide), min(max(cy - high / 2, 0), H - high)
            im = skia.Image.fromarray(np.ascontiguousarray(np.dstack([src, np.full((H, W), 255, np.uint8)])), colorType=skia.kRGBA_8888_ColorType)
            cv.drawImageRect(im, skia.Rect.MakeXYWH(x0, y0, wide, high), r, skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True, Alphaf=g))
        cv.drawRect(r, skia.Paint(AntiAlias=True, Alphaf=0.35 * g, Shader=skia.GradientShader.MakeLinear([skia.Point(-w / 2, -h / 2), skia.Point(w / 2, h / 2)], [color("#ffffff", 0.35), color("#ffffff", 0), color("#000000", 0.5)])))
        cv.restore()


# --- frame-filling pieces -------------------------------------------------------------------------

@functools.lru_cache(maxsize=4)
def _grain(seed):
    """Paper fibre as a small picture that tiles."""
    r = np.random.default_rng(seed)
    a = r.normal(0, 1, (256, 256))
    f = np.fft.fft2(a)
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(256), np.fft.fftfreq(256)))
    a = np.real(np.fft.ifft2(f / (0.02 + k)))
    a = a / np.abs(a).max()
    v = np.where(a > 0, 255, 0).astype(np.uint8)
    al = (np.abs(a) * 60).astype(np.uint8)
    px = np.dstack([v, v, v, al])
    return skia.Image.fromarray(np.ascontiguousarray(px), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


def _fibre(k=2.2):
    return skia.Paint(AntiAlias=True, Shader=_grain(4).makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Matrix.Scale(k, k)))


@functools.lru_cache(maxsize=8)
def _tear(w, seed, rough):
    """Offsets of a torn edge from left to right."""
    r = np.random.default_rng(seed)
    n = 72
    y = np.zeros(n + 1)
    for octave, amp in ((5, 1.0), (13, 0.45), (36, 0.20), (73, 0.12)):
        y += amp * np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, octave), r.normal(0, 1, octave))
    return [(i / n * w * 1.1 - 0.05 * w, float(v) * rough) for i, v in enumerate(y)]


def _half(edge, y, far):
    p = skia.Path()
    p.moveTo(edge[0][0], y + edge[0][1])
    for x, d in edge[1:]:
        p.lineTo(x, y + d)
    p.lineTo(edge[-1][0], far)
    p.lineTo(edge[0][0], far)
    p.close()
    return p


def tear(cv, L, t, n, ctx):
    """A sheet of paper in the accent colour fills the frame and tears open in two steps over a picture or a tall word.
    crack, open: the two steps. y: where it tears. gap: how wide it opens. rows: words on the upper half; below: on the lower one."""
    w, h = ctx["w"], ctx["h"]
    c, ink = paper(L), print_(L)
    red, deep = mix(c, "#000000", 0.18), mix(c, "#000000", 0.55)
    k = 1.16 - 0.12 * ease.out_cubic(clamp(t / 0.7)) - 0.04 * t / n
    one, two = ease.out_expo(clamp((t - L["crack"]) / 0.18)), ease.out_expo(clamp((t - L["open"]) / 0.22))
    gap = L["gap"] * (0.10 * one + 0.90 * two) + 0.02 * L["gap"] * t / n * two
    y0 = L["y"]
    cv.save()
    cv.translate(w / 2, y0)
    cv.scale(k, k)
    cv.translate(-w / 2, -y0)
    cv.drawRect(skia.Rect(-w, -h, 2 * w, 2 * h), _paint("#0d0505"))
    band = skia.Rect(0, y0 - L["gap"] * 0.62, w, y0 + L["gap"] * 0.62)
    if L.get("asset") and ctx.get("asset"):
        im = ctx["asset"](L["asset"])
        z = max(band.width() / im.width(), band.height() / im.height()) * (1.10 - 0.05 * t / n)
        iw, ih = im.width() * z, im.height() * z
        cv.save()
        cv.clipRect(band)
        cv.drawImageRect(im, skia.Rect.MakeXYWH(w / 2 - iw / 2, y0 - ih / 2, iw, ih), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True))
        cv.restore()
    else:
        cv.drawRect(band, _paint("#f3ece1"))
        cv.drawRect(band, _fibre(3))
    if L.get("band"):
        q = {**L["band"], "times": [-9.0]}
        lay, tall = shape(L, q)
        cv.save()
        cv.translate(w / 2 + (0.5 - t / n) * 0.05 * w, y0 + q.get("y", 0))
        cv.scale(1, tall)
        for u in lay.units:
            cv.save()
            cv.translate(u.x, u.y)
            _body(cv, u.path, q["size"], 1.0, (ink, ink, L["colors"][0] if light(L["colors"][0]) else mix(ink, "#000000", 0.5)), ink if not L.get("asset") else "#ffffff", 0, tall)
            cv.restore()
        cv.restore()
    for up in (True, False):
        e1, e2 = _tear(w, 11 if up else 23, 0.018 * h), _tear(w, 12 if up else 24, 0.007 * h)
        y = y0 + (-1 if up else 1) * gap / 2
        far = -h if up else 2 * h
        edge = [(x, a) for x, a in e1]
        white = [(x, a + (1 if up else -1) * (0.010 * h + abs(b)) * (0.25 + 0.75 * max(one * 0.6, two))) for (x, a), (_, b) in zip(e1, e2)]
        if one <= 0:
            edge, white = [(x, 2 if up else -2) for x, _ in e1], [(x, 0) for x, _ in e1]  # one sheet still, without a seam
        torn, sheet = _half(white, y, far), _half(edge, y, far)
        cv.drawPath(torn, _paint("#000000", 0.75 * max(one, two), blur=0.014 * h))
        cv.drawPath(torn, _paint("#efe9e1"))
        cv.drawPath(torn, _fibre(1.4))
        cv.save()
        cv.clipPath(sheet, True)
        cv.drawRect(skia.Rect(-w, -h, 2 * w, 2 * h), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(w, h)], [color(red), color(mix(red, deep, 0.5)), color(red)])))
        cv.drawRect(skia.Rect(-w, -h, 2 * w, 2 * h), _fibre(2.6))
        for q in L.get("ghost", []):  # the same word printed again and again, a little darker than the paper
            lay, tall = shape(L, q)
            cv.save()
            cv.translate(q["x"], q["y"] + (y - y0))
            cv.scale(1, tall)
            for u in lay.units:
                cv.save()
                cv.translate(u.x, u.y)
                cv.drawPath(u.path, _paint("#000000", 0.24))
                cv.restore()
            cv.restore()
        cv.restore()
        rows = [{**q, "y": q["y"] + (y - y0) - (-1 if up else 1) * L["gap"] / 2} for q in L.get("rows" if up else "below", [])]
        if up:
            _rows(cv, {**L, "paper": True}, rows, t, 1.0)
        elif rows:  # comes up from under the torn edge
            cv.save()
            cv.clipPath(_half(white, y + 0.004 * h, 3 * h), True)
            on = min(q["times"][0] for q in rows)
            cv.translate(0, -(1 - ease.out_expo(clamp((t - on) / 0.20))) * 0.16 * h)
            _rows(cv, {**L, "paper": True, "rim": 0}, rows, t, 1.0)
            cv.restore()
    cv.restore()


def strip(cv, L, t, n, ctx):
    """The words over the card: some in white, one on a glowing white strip that rises, and a tall one that flashes white
    until a circle paints it. rows, strip {"text", "x", "y", "size", "t"}, tall {"text", "x", "y", "size", "t"}, over: a script row, mark."""
    w, h = ctx["w"], ctx["h"]
    a, cols = _gone(t, n, 0.12), inks(L)
    if L.get("mark"):
        q = L["mark"]
        lay, _ = shape(L, q)
        for u in lay.units:
            cv.save()
            cv.translate(q["x"] + u.x, q["y"] + u.y)
            cv.drawPath(u.path, _paint("#ffffff", 0.75 * a * clamp((t - 0.35) / 0.3)))
            cv.restore()
    _rows(cv, L, L.get("rows", []), t, a)
    if (q := L.get("strip")) and t > q["t"]:
        lay, _ = shape(L, {**q, "voice": "key"})
        b, s = lay.bounds, q["size"]
        e = ease.out_back(clamp((t - q["t"]) / 0.16), 1.3)
        top, low = b[1] - 0.17 * s, b[3] + 0.17 * s
        r = skia.Rect(b[0] - 0.26 * s, low + (top - low) * e, b[2] + 0.26 * s, low)
        cv.save()
        cv.translate(q["x"], q["y"])
        cv.rotate(q.get("rot", 0))
        flare = 0.5 + 0.5 * math.exp(-(t - q["t"]) * 4)
        cv.drawRect(r, _paint("#ffe6b8", 0.85 * a * flare, blur=0.30 * s))
        cv.drawRect(r, _paint("#ffffff", a))
        cv.clipRect(r)
        cv.translate(0, (1 - e) * s)
        for u in lay.units:
            cv.save()
            cv.translate(u.x, u.y)
            cv.drawPath(u.path, _paint(print_(L), a))
            cv.restore()
        cv.restore()
    if (q := L.get("tall")) and t > q["t"]:
        q = {**q, "voice": "shock"}
        (lay, k), p = shape(L, q), t - q["t"]
        wipe, z = ease.in_out_cubic(clamp((p - 0.34) / 0.26)), ease.out_back(clamp(p / 0.13), 1.5)
        b = lay.bounds
        reach = math.hypot(b[2] - b[0], (b[3] - b[1]) * k) * 0.62
        cv.save()
        cv.translate(q["x"], q["y"])
        cv.rotate(q.get("rot", 0))
        cv.scale(0.8 + 0.2 * z, 0.8 + 0.2 * z)
        for step in ("shade", "white", "colour"):
            cv.save()
            if step == "colour":
                if wipe <= 0:
                    cv.restore()
                    continue
                c = skia.Path()
                c.addCircle(0, 0, reach * wipe)
                cv.clipPath(c, True)
            cv.scale(1, k)
            for u in lay.units:
                cv.save()
                cv.translate(u.x, u.y)
                if step == "shade":
                    cv.drawPath(u.path, _paint("#000000", 0.6 * a, blur=0.08 * q["size"]))
                    cv.drawPath(u.path, _paint("#fff0d0", a * (0.35 + 0.65 * math.exp(-p * 5)), blur=0.14 * q["size"]))
                elif step == "white":
                    cv.drawPath(u.path, _paint("#ffffff", a * clamp(p / 0.05)))
                else:
                    _body(cv, u.path, q["size"], a, cols, cols[0], 0.9, k, _rim(L))
                cv.restore()
            cv.restore()
        cv.restore()
    if L.get("over"):
        _rows(cv, L, [L["over"]], t, a)


def sheets(cv, L, t, n, ctx):
    """Printed sheets float in the room while black bars close in; the last one flies over the bars and fills the picture.
    band: [top, bottom] that stays open at the end. sheets: [{"x", "y", "w", "t", "rot", "text" or "asset"}]."""
    w, h = ctx["w"], ctx["h"]
    close = ease.in_out_cubic(clamp((t - L.get("shut", 0.15)) / max(0.3, n - L.get("shut", 0.15) - 0.35)))
    top, low = L["band"][0] * close, h - (h - L["band"][1]) * close
    last, fly = len(L["sheets"]) - 1, ease.in_cubic(clamp((t - (n - 0.40)) / 0.40))

    def sheet(i, q):
        e = ease.out_cubic(clamp((t - q["t"]) / 0.55))
        if t <= q["t"]:
            return
        grow = fly if i == last else 0.0
        sw, sh = q["w"], q["w"] * 0.70
        x, y = q["x"] + math.sin(1.1 * t + i) * 0.012 * w, q["y"] + (1 - e) * 0.5 * h * (-1 if i % 2 and i != last else 1) + math.cos(0.9 * t + 2 * i) * 0.010 * h
        x, y = x + (w / 2 - x) * grow, y + ((L["band"][0] + L["band"][1]) / 2 - y) * grow
        cv.save()
        cv.translate(x, y)
        cv.rotate(q.get("rot", 0) * (1 + 1.5 * (1 - e)) * (1 - 0.6 * grow) + 3 * math.sin(0.8 * t + i))
        _tilt(cv, (26 * math.sin(0.9 * t + 1.7 * i) + 60 * (1 - e)) * (1 - grow), (14 * math.cos(0.7 * t + i)) * (1 - grow), 1700)
        k = 1 + grow * 2.6 * w / sw
        cv.scale(k, k)
        r = skia.Rect(-sw / 2, -sh / 2, sw / 2, sh / 2)
        cv.drawRect(r.makeOffset(0.03 * sw, 0.06 * sw), _paint("#000000", 0.5, blur=0.07 * sw))
        cv.drawRect(r, _paint("#fbf8f3"))
        if q.get("asset") and ctx.get("asset"):
            im = ctx["asset"](q["asset"])
            z = max(sw / im.width(), sh / im.height())
            cv.save()
            cv.clipRect(r)
            cv.drawImageRect(im, skia.Rect.MakeXYWH(-im.width() * z / 2, -im.height() * z / 2, im.width() * z, im.height() * z), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True))
            cv.restore()
        elif q.get("text"):
            row = {"text": q["text"], "voice": "shock", "size": q["size"]}
            lay, tall = shape(L, row)
            for c, off in ((L["colors"][0] if light(L["colors"][0]) else "#15100f", 0.022 * sw), (print_(L), 0.0)):  # printed twice, a little apart
                cv.save()
                cv.translate(off, off)
                cv.scale(1, tall)
                for u in lay.units:
                    cv.save()
                    cv.translate(u.x, u.y)
                    cv.drawPath(u.path, _paint(c))
                    cv.restore()
                cv.restore()
            cv.drawRect(skia.Rect(-0.42 * sw, 0.36 * sh, 0.42 * sw, 0.375 * sh), _paint(L["colors"][0]))
        cv.drawRect(r, _fibre(1.6))
        cv.drawRect(r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(-sw / 2, 0), skia.Point(sw / 2, 0.3 * sh)], [color("#000000", 0.22), color("#ffffff", 0.12), color("#000000", 0.16)])))
        cv.restore()
    order = list(enumerate(L["sheets"]))
    for i, q in order[:-1]:
        sheet(i, q)
    for r, y in ((skia.Rect(0, 0, w, top), top), (skia.Rect(0, low, w, h), low)):
        if r.height() > 0:
            cv.drawRect(r, _paint("#050303"))
            cv.save()
            cv.clipRect(r)  # a warm light that leaks into the black
            cv.drawCircle(w * (0.8 if y == top else 0.2), y, 0.45 * w, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(w * (0.8 if y == top else 0.2), y), 0.45 * w, [color("#ffcf7a", 0.34 * close), color("#ffcf7a", 0)])))
            cv.restore()
    for i, q in order[-1:]:
        sheet(i, q)


# --- the end --------------------------------------------------------------------------------------

def neon(cv, L, t, n, ctx):
    """The name as a tube of light that comes up behind the speaker."""
    lay, s = cached(L["text"], L["fonts"]["shock"], round(L["size"], 2), None, "center", 1.0, 0.0, "parts"), L["size"]
    a, b, c, d = lay.bounds
    e, k = ease.out_cubic(clamp(t / 0.34)), L.get("tall", 1.0)
    flick = 1.0 if t > 0.42 else 0.55 + 0.45 * (int(t * 30) % 3 > 0)
    cv.save()
    cv.scale(1, k)
    cv.clipRect(skia.Rect(a - s, d + 0.3 * s - (d - b + 0.6 * s) * e, c + s, d + 0.3 * s))
    for blur, wide, al in ((0, 0.048, 1.0),) if L.get("glow", 1) is None else ((0.11, 0.10, 0.65), (0.035, 0.07, 0.8), (0, 0.048, 1.0)):
        for u in lay.units:
            cv.save()
            cv.translate(u.x, u.y)
            cv.drawPath(u.path, _paint("#ffffff" if not blur else mix(L["colors"][0], "#ffffff", 0.35), al * flick * L.get("power", 1.0), wide * s, blur * s))
            cv.restore()
    cv.restore()


@functools.lru_cache(maxsize=4)
def _blots(w, h, seed=8):
    """Ink drops: (outline of radius 1, x, y, final radius, when it falls)."""
    r, out = np.random.default_rng(seed), []
    spots = [(0.12, 0.10), (0.85, 0.22), (0.30, 0.52), (0.92, 0.66), (0.10, 0.84), (0.62, 0.92), (0.55, 0.30), (0.70, 0.48), (0.38, 0.72)]
    for i, (x, y) in enumerate(spots):
        n = 40
        rad = 1 + 0.10 * np.interp(np.arange(n), np.linspace(0, n, 9), np.r_[(q := r.normal(0, 1, 8)), q[0]]) + (r.random(n) > 0.86) * r.uniform(0.10, 0.42, n)
        p = skia.Path()
        pts = [(rad[j] * math.cos(2 * math.pi * j / n), rad[j] * math.sin(2 * math.pi * j / n)) for j in range(n)]
        mid = lambda u, v: ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2)
        p.moveTo(*mid(pts[-1], pts[0]))
        for j in range(n):
            p.quadTo(*pts[j], *mid(pts[j], pts[(j + 1) % n]))
        p.close()
        out.append((p, x * w, y * h, 0.50 * w * float(r.uniform(0.85, 1.25)), 0.018 * i))
    return out


INK, FALL, HOP, WRITE = 0.36, 0.60, 0.86, 1.36  # the ink has closed, the ball lands, it is at the first letter, the name stands


def sign(cv, L, t, n, ctx):
    """Ink eats the picture; a white ball falls, bounces, and rolls the name out; small balls wipe in the lines below."""
    w, h = ctx["w"], ctx["h"]
    if t < INK + 0.05:
        e = ease.in_cubic(clamp(t / INK)) * 0.75 + 0.25 * clamp(t / INK)
        for p, x, y, r, late in _blots(w, h):
            q = r * 1.75 * clamp((e - late) / (1 - late))
            if q > 0:
                cv.save()
                cv.translate(x, y)
                cv.scale(q, q)
                cv.drawPath(p, _paint("#050303"))
                cv.restore()
    if t >= INK:
        cv.drawRect(skia.Rect(0, 0, w, h), _paint("#050303"))
        glow = (0.34 if paper(L) == L["colors"][0] else 0.62) * ease.out_cubic(clamp((t - INK) / 0.25))  # a breath of the accent, so that the room is dark and not switched off
        cv.drawRect(skia.Rect(0, 0, w, h), skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeRadial(skia.Point(w / 2, L.get("y", 0.44 * h)), 0.62 * h, [color(paper(L), glow), color(paper(L), 0.30 * glow), color(paper(L), 0.0)], [0.0, 0.5, 1.0])))
    y0, s = L.get("y", 0.44 * h), L["size"]
    lay = cached(L["text"], L["fonts"]["key"], round(s, 1), 0.86 * w, "center", 1.0)
    a, b, c, d = lay.bounds
    logo = ctx["asset"](L["logo"]) if L.get("logo") and ctx.get("asset") else None
    way = -1 if lay.rtl else 1
    first, final = (c + 0.16 * s, a - 0.16 * s) if lay.rtl else (a - 0.16 * s, c + 0.16 * s)
    r, floor = 0.030 * w, d - 0.02 * s
    x, y, sx, sy, on = 0.0, floor, 1.0, 1.0, t > INK - 0.02
    if t < FALL:
        p = clamp((t - INK) / (FALL - INK))
        y = floor - (0.36 * h) * (1 - p * p)
        sx, sy = 1 - 0.25 * p, 1 + 0.45 * p
    elif t < HOP:
        p = (t - FALL) / (HOP - FALL)
        flat = math.exp(-((t - FALL) / 0.045) ** 2) + math.exp(-((HOP - t) / 0.035) ** 2)
        x, y = first * ease.in_out_cubic(p), floor - 0.10 * h * 4 * p * (1 - p)
        sx, sy = 1 + 0.75 * flat, 1 - 0.55 * flat
    else:
        p = ease.in_out_cubic(clamp((t - HOP) / (WRITE - HOP)))
        x = first + (final - first) * p
        sx = 1 + 0.5 * math.sin(math.pi * p)
        gone = clamp((t - WRITE) / 0.16)
        on = gone < 1
        sx, sy = sx * (1 - gone), sy * (1 - gone)
        for k in ((0.55, 0.25), (1, 0)) if p < 1 else ((1, 0),):
            cv.save()
            cv.translate(w / 2, y0)
            edge = x if p < 1 else final
            cv.clipRect(skia.Rect(edge, b - s, c + s, d + s) if lay.rtl else skia.Rect(a - s, b - s, edge, d + s))
            for u in lay.units:
                cv.save()
                cv.translate(u.x, u.y)
                glow = math.exp(-max(0.0, t - WRITE) * 3)
                if k[1]:
                    cv.drawPath(u.path, _paint(L["colors"][0], 0.8, blur=0.12 * s))
                else:
                    cv.drawPath(u.path, _paint("#ffffff", 0.20 + 0.5 * glow, blur=0.10 * s))
                    cv.drawPath(u.path, _paint("#ffffff"))
                cv.restore()
            cv.restore()
    if on and t >= INK - 0.02:
        cv.save()
        cv.translate(w / 2 + x, y0 + y - r * sy)
        ghost = clamp((t - INK) / 0.1) * (1 - clamp((t - HOP) / 0.2))
        if ghost > 0:  # a thin ring that comes a moment late
            cv.drawCircle(-way * 0.25 * r, -0.35 * r, 1.45 * r, _paint("#ffffff", 0.45 * ghost, 0.06 * r))
        cv.scale(max(sx, 0.01), max(sy, 0.01))
        cv.drawCircle(0, 0, r, _paint("#ffffff", 0.5, blur=0.6 * r))
        cv.drawCircle(0, 0, r, _paint("#ffffff"))
        cv.restore()
    if logo is not None and t > WRITE - 0.1:
        q = ease.out_back(clamp((t - WRITE + 0.1) / 0.3), 1.2)
        k = min(0.42 * w / logo.width(), 0.15 * h / logo.height())
        iw, ih = logo.width() * k * q, logo.height() * k * q
        cy = y0 + b - 0.5 * s - logo.height() * k / 2
        cv.drawImageRect(logo, skia.Rect.MakeXYWH(w / 2 - iw / 2, cy - ih / 2, iw, ih), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True))
    y = y0 + d + 0.55 * s
    for i, line in enumerate(L.get("lines", [])):
        sub, s2 = cached(line, L["fonts"]["plain"], round(L["size2"], 1), 0.84 * w, "center", 1.1), L["size2"]
        p = ease.in_out_cubic(clamp((t - WRITE - 0.12 - 0.24 * i) / 0.36))
        a, b, c, d = sub.bounds
        edge = (c + (a - c) * p) if sub.rtl else (a + (c - a) * p)
        if p > 0:
            cv.save()
            cv.translate(w / 2, y - b)
            cv.save()
            cv.clipRect(skia.Rect(edge, b - s2, c + s2, d + s2) if sub.rtl else skia.Rect(a - s2, b - s2, edge, d + s2))
            for u in sub.units:
                cv.save()
                cv.translate(u.x, u.y)
                cv.drawPath(u.path, _paint(vivid(L["colors"][0]) if i % 2 == 0 and len(L["lines"]) > 1 else "#ffffff"))
                cv.restore()
            cv.restore()
            if p < 1:
                cv.drawCircle(edge, (b + d) / 2, 0.26 * s2, _paint(vivid(L["colors"][0])))
            cv.restore()
        y += d - b + 0.62 * s2


# --- where the words are, for whoever has to check them -------------------------------------------

def words(L, size):
    """[(text, [left, top, right, bottom], from, to, colour, ground or None)] of a layer at rest."""
    kind, x, y, n, red = L["type"], L.get("x", 0), L.get("y", 0), L["end"] - L["start"], inks(L)[0] if L.get("colors") else "#ffffff"
    at = lambda q, dx=x, dy=y: [bounds(L, q)[0] + dx, bounds(L, q)[1] + dy, bounds(L, q)[2] + dx, bounds(L, q)[3] + dy]
    tint = lambda q: "#ffffff" if q.get("voice", "plain") in ("plain", "script") else inks(_own(L, q))[0]
    if kind == "ag_lines":  # away: seconds before the end at which the camera carries the words out of the picture. A tall word stands on its white rim
        return [(q["text"], at(q), q["times"][0], max(min(n - L.get("away", 0), q["fly"][0] + 0.12 if q.get("fly") else n), q["times"][0] + 0.1), tint(q), _rim(L) if q.get("voice") == "shock" and tint(q) != "#ffffff" else None) for q in L["rows"]]
    if kind == "ag_box":
        a, b, c, d = at({"text": L["text"], "voice": "key", "size": L["size"]})
        p = 0.16 * L["size"]
        return [(L["text"], [a - 1.6 * p, b - 1.2 * p, c + 1.6 * p, d + 1.2 * p], 0.1, n, red, None)]
    if kind == "ag_ring" and L.get("part") != "front":
        r = skia.Rect.MakeEmpty()
        for _, p in bent(L["text"], L["fonts"]["key"], round(L["size"], 1), round(L["r"], 1), False)[0]:
            r.join(p.computeTightBounds())
        return [(L["text"], [x + r.left(), y + r.top(), x + r.right(), y + r.bottom()], L["times"][0], n, "#ffffff", None)]
    if kind == "ag_tear":
        sheet, on = mix(paper(L), "#000000", 0.3), inks({**L, "paper": True})[0]
        out = [(q["text"], at(q, 0, 0), q["times"][0], n, "#ffffff" if q.get("voice", "plain") in ("plain", "script") else on, sheet) for q in [*L.get("rows", []), *L.get("below", [])]]
        if L.get("band"):
            out.append((L["band"]["text"], at(L["band"], size[0] / 2, L["y"]), L["open"] + 0.1, n, print_(L) if not L.get("asset") else "#ffffff", "#f3ece1" if not L.get("asset") else "#3a2a26"))
        return out
    if kind == "ag_strip":
        out = [(q["text"], at(q, 0, 0), q["times"][0], n, "#ffffff", None) for q in L.get("rows", [])]
        if q := L.get("strip"):
            out.append((q["text"], at({**q, "voice": "key"}, 0, 0), q["t"], n, print_(L), "#ffffff"))
        if q := L.get("tall"):
            out.append((q["text"], at({**q, "voice": "shock"}, 0, 0), q["t"], n, "#ffffff", None))
        return out
    if kind == "ag_neon":
        a, b, c, d = cached(L["text"], L["fonts"]["shock"], round(L["size"], 2), None, "center", 1.0, 0.0, "parts").bounds
        k = L.get("tall", 1.0)
        return [(L["text"], [x + a, y + b * k, x + c, y + d * k], 0.3, n, "#ffffff", None)]
    if kind == "ag_sign":
        w, h = size
        b, y0 = cached(L["text"], L["fonts"]["key"], round(L["size"], 1), 0.86 * w, "center", 1.0).bounds, L.get("y", h * 0.44)
        out, y1 = [(L["text"], [w / 2 + b[0], y0 + b[1], w / 2 + b[2], y0 + b[3]], WRITE, n, "#ffffff", "#050303")], y0 + b[3] + 0.55 * L["size"]
        for i, line in enumerate(L.get("lines", [])):
            q = cached(line, L["fonts"]["plain"], round(L["size2"], 1), 0.84 * w, "center", 1.1).bounds
            out.append((line, [w / 2 + q[0], y1, w / 2 + q[2], y1 + q[3] - q[1]], WRITE + 0.5 + 0.24 * i, n, "#ffffff", "#050303"))
            y1 += q[3] - q[1] + 0.62 * L["size2"]
        return out
    return []


# type -> (function, placed around x, y)
LAYERS = {"ag_lines": (lines, True), "ag_box": (box, True), "ag_ring": (ring, True), "ag_brush": (brush, True), "ag_marks": (marks, True), "ag_shards": (shards, True), "ag_tiles": (tiles, False),
          "ag_neon": (neon, True), "ag_tear": (tear, False), "ag_strip": (strip, False), "ag_sheets": (sheets, False), "ag_sign": (sign, False)}
FLAT = ("ag_tear", "ag_strip", "ag_sheets", "ag_sign")  # they belong to the frame, not to the room
NEEDS = {"ag_lines": ("rows", "fonts", "colors", "x", "y"), "ag_box": ("text", "fonts", "size", "colors", "x", "y"), "ag_ring": ("text", "fonts", "size", "r", "times", "colors", "x", "y"),
         "ag_brush": ("r", "w", "colors", "x", "y"), "ag_marks": ("size", "x", "y"), "ag_shards": ("row", "fonts", "colors", "x", "y"), "ag_tiles": ("tiles",),
         "ag_neon": ("text", "fonts", "size", "colors", "x", "y"), "ag_tear": ("y", "gap", "crack", "open", "fonts", "colors"), "ag_strip": ("fonts", "colors"),
         "ag_sheets": ("sheets", "band", "fonts", "colors"), "ag_sign": ("text", "fonts", "size", "size2", "colors")}


def assets(L):
    """Names of the client's pictures a layer shows."""
    return [L[k] for k in ("asset", "logo") if L.get(k)] + [q["asset"] for q in L.get("sheets", []) if q.get("asset")]
