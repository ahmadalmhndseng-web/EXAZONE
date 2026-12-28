"""One film in one layer: a name whose dot is missing. The dot falls, takes its place, turns into the things on offer, into the button
that is pressed and into the tick, and ends as the dot of the name again.

The layer (type "dot", kind "film") says when each thing happens in "beats"; the dot is one shape all the way and never cuts. Every
change of ground is a flood of colour that starts at the dot and wipes the words before it. Positions are in units from the middle of
an upright picture whose short side is 1080 (x right, y down); times are seconds from the start of the layer.
"""
import math
from functools import lru_cache

import numpy as np
import skia

from mfs_type.layout import cached, shape_word

from . import brand_scenes as B
from .brand_scenes import at, blurred, paint, rect, stage
from .collage_scenes import sized, word_box
from .ease import clamp
from .ease import progress as P

KINDS = ("film",)
COLOURS = ("light", "main", "deep", "hot", "ink", "mint")
BEATS = ("fall", "seat", "name", "leave", "drop", "plus", "goods", "turn", "near", "ask", "press", "tick", "end", "stand")
TONES = ("ink", "key", "white")
SHEET = (4, 12, 520)  # pictures in a row, pictures in all, side of one: how a thing that turns is stored
CX, CY = 877.0, -220.0  # middle of the ink of the name, for the name this film was drawn for; others are measured


def lerp(a, b, k): return a + (b - a) * k


def spring(t, d=0.45, over=0.18):
    """0 to 1 with one visible overshoot, at rest after about d seconds."""
    if t <= 0:
        return 0.0
    if t >= 1.6 * d:
        return 1.0
    return 1 - math.exp(-5.2 * t / d) * math.cos(2 * math.pi * 0.62 * t / d) * (1 + 0 * over)


def mix(a, b, k):
    f = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(lerp(u, v, clamp(k))):02x}" for u, v in zip(f(a), f(b)))


# --- the letters -------------------------------------------------------------------------------------

@lru_cache(8)
def letters(name, font):
    """The name taken apart, in font units: the last letter without its dot, everything else without its dot, the dots, and the box."""
    path = shape_word(name, font, "rtl")[0][0][0]
    parts, m = [], skia.PathMeasure(path, True)
    while True:
        q = skia.Path()
        m.getSegment(0, m.getLength(), q, True)
        q.close()
        parts.append(q)
        if not m.nextContour():
            break
    small = lambda q: q.computeTightBounds().width() < 0.13 * path.computeTightBounds().width() and q.computeTightBounds().bottom() < -0.2 * 1000
    dots = sorted((q.computeTightBounds() for q in parts if small(q) and abs(q.computeTightBounds().width() - q.computeTightBounds().height()) < 12), key=lambda b: b.left())
    solid = [q for q in parts if not (small(q) and abs(q.computeTightBounds().width() - q.computeTightBounds().height()) < 12)]
    last = min(solid, key=lambda q: q.computeTightBounds().left())
    rest = skia.Path()
    for q in solid:
        if q is not last:
            rest.addPath(q)
    b, e = path.computeTightBounds(), last.computeTightBounds()
    return {"last": last, "rest": rest, "dots": [(d.centerX(), d.centerY(), d.width() / 2) for d in dots], "box": (b.left(), b.top(), b.right(), b.bottom()),
            "mid": (b.centerX(), b.centerY()), "own": (e.centerX(), e.centerY(), e.width())}


def _place(L, t):
    """(scale, x, y) of the middle of the name, and how far the other letters still have to come."""
    G, b = letters(L["name"], L["font"]), L["beats"]
    s0 = 640 / G["own"][2]
    big = (s0, (G["mid"][0] - G["own"][0]) * s0, 175 + (G["mid"][1] - G["own"][1]) * s0)
    wide = G["box"][2] - G["box"][0]
    small, last = (800 / wide, 0.0, -90.0), (780 / wide, 0.0, L.get("name_y", -470.0))
    if t >= b["end"] - 0.5:
        return last, 0.0
    k = B.k((t - b["name"]) * 30, {0: 0.0, 4: 0.30, 9: 0.93, 12: 1.02, 16: 1.0})
    return tuple(lerp(u, v, k) for u, v in zip(big, small)), 1 - spring(t - b["name"] - 0.06, 0.42)


def seat(L, t, i=0):
    """Where dot i of the name belongs at t: x, y, radius."""
    G = letters(L["name"], L["font"])
    (s, x, y), _ = _place(L, t)
    dx, dy, r = G["dots"][i]
    return x + (dx - G["mid"][0]) * s, y + (dy - G["mid"][1]) * s, r * s


# --- the dot --------------------------------------------------------------------------------------------

ANGLES = np.linspace(0, 2 * np.pi, 361)[:-1]


@lru_cache(16)
def outline(shape):
    """Distance from the middle to the edge at each angle. Every shape can be seen whole from its middle, so any two can be mixed."""
    c, s = np.cos(ANGLES), np.sin(ANGLES)

    def box(x, y, w, h, r):
        qx, qy = np.abs(x) - w + r, np.abs(y) - h + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def inside(r):
        x, y = r * c, r * s
        if shape == "ball":
            return np.hypot(x, y) - 1
        if shape == "pill":
            return box(x, y, 1.45, 0.66, 0.66)
        if shape == "button":
            return box(x, y, 1.72, 0.60, 0.60)
        if shape == "plus":
            return np.minimum(box(x, y, 1.12, 0.40, 0.14), box(x, y, 0.40, 1.12, 0.14))
        a, tip, h = 0.88, 0.13, 1.50  # drop: two balls, a large one below and a small one above, in one skin drawn tight
        px, py = np.abs(x), -(y - 0.30)
        b = (a - tip) / h
        g = math.sqrt(1 - b * b)
        k = py * g - px * b
        return np.where(k < 0, np.hypot(px, py) - a, np.where(k > g * h, np.hypot(px, py - h) - tip, px * g + py * b - a))
    lo, hi = np.zeros(360), np.full(360, 3.0)
    for _ in range(26):
        mid = (lo + hi) / 2
        ok = inside(mid) < 0
        lo, hi = np.where(ok, mid, lo), np.where(ok, hi, mid)
    return lo


def _shape(L, t):
    """(outline, shape names with their share) at t."""
    b = L["beats"]
    steps = [("ball", -9.0), ("pill", b["leave"] + 0.12), ("drop", b["drop"]), ("plus", b["plus"]), ("ball", b["ask"] - 0.12), ("button", b["ask"] + 0.05), ("ball", b["tick"] - 0.16)]
    i = max(n for n, s in enumerate(steps) if s[1] <= t)
    v = spring(t - steps[i][1], 0.34) if i else 1.0
    old = outline(steps[max(i - 1, 0)][0])
    share = {n: 0.0 for n, _ in steps}
    share[steps[max(i - 1, 0)][0]] += 1 - clamp(v)
    share[steps[i][0]] += clamp(v)
    return np.maximum(0.05, old + (outline(steps[i][0]) - old) * v), share, steps[i][1]


def dot(L, t):
    """Everything about the dot at t: x, y, radius, how it is stretched (x, y), its turn in degrees."""
    b = L["beats"]
    x0, y0, r0 = seat(L, min(t, b["leave"]))
    sx = sy = 1.0
    turn = 0.0
    if t < b["seat"]:
        rest = y0 - 190
        u = t - b["fall"]
        y = B.k(u * 30, {0: -1130.0, 3: -900.0, 9: rest + 34, 12: rest - 12, 15: rest + 5, 18: rest})
        v = (B.k(u * 30 + 1, {0: -1130.0, 3: -900.0, 9: rest + 34, 12: rest - 12, 15: rest + 5, 18: rest}) - y) if u > 0 else 0
        x = x0 + 5 * math.sin(t * 33) * clamp((t - b["fall"] - 0.6) / 0.3) * clamp((b["seat"] - 0.14 - t) / 0.1)
        y += 7 * math.sin((t - b["fall"]) * 9) * clamp((t - b["fall"] - 0.6) / 0.3)
        w = b["seat"] - 0.20  # it lifts a little, and drops in
        if t > w:
            y = B.k((t - w) * 30, {0: rest, 3: rest - 62, 6: y0})
            v = 45 if t > w + 0.1 else -10
        e = clamp(abs(v) / 230, 0, 0.42)
        sx, sy = 1 - 0.55 * e, 1 + e
        return x, y, r0, sx, sy, 0.0
    if t < b["leave"]:
        q = t - b["seat"]
        w = -0.11 * math.exp(-20 * q) + 0.42 * math.exp(-7 * q) * math.sin(30 * q)
        return x0, y0, r0, 1 + w, 1 - w, 0.0
    mid = (0.0, L.get("goods_y", 215.0))
    if t < b["ask"] - 0.12:
        k = P(t, b["leave"], 0.42, "in_out_cubic")
        x, y = lerp(x0, mid[0], k), lerp(y0, mid[1], k) - 260 * math.sin(math.pi * k)
        r = lerp(r0, 205, P(t, b["leave"], 0.42, "out_cubic"))
        r = lerp(r, 128, spring(t - b["goods"], 0.4))
        r *= 1 + 0.16 * (spring(t - b["near"], 0.45))
        turn = -32 * clamp((t - b["leave"]) / 0.3) + 360 * P(t, b["leave"] + 0.05, 0.42, "out_cubic") if t < b["drop"] else 0.0
        if t >= b["plus"]:
            turn = 90 * (1 - spring(t - b["plus"], 0.45)) + 6 * math.sin((t - b["plus"]) * 2.6)
        return x, y + 8 * math.sin(t * 3.1), r, 1.0, 1.0, turn
    home = (0.0, L.get("button_y", 60.0))
    if t < b["end"]:
        k = P(t, b["ask"] - 0.12, 0.34, "in_out_cubic")
        x, y = lerp(mid[0], home[0], k), lerp(mid[1], home[1], k)
        r = lerp(148, 190, spring(t - b["ask"] - 0.05, 0.4))
        r = lerp(r, 215, spring(t - b["tick"] + 0.16, 0.4))
        q = t - b["press"]
        w = -0.13 * clamp((q + 0.10) / 0.10) if q < 0 else -0.13 * math.exp(-9 * q) * math.cos(24 * q)
        q = t - b["tick"]
        w += 0.10 * math.exp(-7 * q) * math.sin(24 * q) if q > 0 else 0
        return x, y, r, 1 + w, 1 + w, 0.0
    k = P(t, b["end"], 0.34, "in_out_cubic")
    x1, y1, r1 = seat(L, t)
    q = t - b["end"] - 0.34
    w = 0.30 * math.exp(-7 * q) * math.cos(26 * q) if q > 0 else 0
    return lerp(home[0], x1, k) + 150 * math.sin(math.pi * k), lerp(home[1], y1, k), lerp(215, r1, P(t, b["end"], 0.34, "out_cubic")), 1 + w, 1 - w, 0.0


def _dot(c, L, t, pal, words):
    b = L["beats"]
    x, y, r, sx, sy, turn = dot(L, t)
    edge, share, since = _shape(L, t)
    pts = [skia.Point(float(u), float(v)) for u, v in zip(edge * np.cos(ANGLES), edge * np.sin(ANGLES))]
    p = skia.Path()
    p.addPoly(pts, True)
    flat = share.get("button", 0) if t > b["ask"] else 0
    with at(c, x, y, r):
        c.scale(sx, sy)
        c.rotate(turn)
        a = math.radians(-turn)
        c.save()  # its shadow lies below it whichever way it is turned
        o = 0.17
        c.translate(o * math.sin(-a) * -1, o * math.cos(a))
        c.drawPath(p, blurred(pal["deep"], 0.30, 0.13))
        c.restore()
        lx, ly = -0.42 * math.cos(a) + 0.52 * math.sin(a), -0.42 * math.sin(a) - 0.52 * math.cos(a)
        skin = lambda hue: skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(lx, ly), 2.1, [B.color(mix(hue, "#ffffff", 0.30 * (1 - 0.6 * flat)), 1), B.color(hue, 1), B.color(mix(hue, pal["deep"], 0.34 * (1 - 0.6 * flat)), 1)], [0.0, 0.42, 1.0]))
        c.drawPath(p, skin(pal["hot"]))
        green = P(t, b["plus"], 0.17, "linear") * (1 - P(t, b["ask"] - 0.12, 0.17, "linear"))
        if green > 0:  # the other colour grows inside it: two colours mixed would be mud
            c.save()
            c.clipPath(p, skia.ClipOp.kIntersect, True)
            c.drawCircle(0, 0, 1.75 * green, skin(pal["main"]))
            c.restore()
        if (v := share.get("pill", 0)) > 0.02:
            c.save()
            c.clipPath(p, skia.ClipOp.kIntersect, True)
            g = skia.GradientShader.MakeRadial(skia.Point(0.5, -0.4), 1.7, [B.color("#ffffff", 1), B.color("#f4f8f7", 1), B.color("#c4d3d1", 1)], [0.0, 0.5, 1.0])
            c.drawRect(rect(lerp(2.2, 0.0, v), -3, 3, 3), skia.Paint(AntiAlias=True, Shader=g))
            c.restore()
        # light on it
        k = 1 - 0.75 * flat
        c.save()
        c.clipPath(p, skia.ClipOp.kIntersect, True)
        c.rotate(-turn)
        w = 0.36 if share.get("ball", 0) > 0.5 else 0.30
        with at(c, -0.40, -0.44, 1.0, -38):
            c.drawOval(rect(-w, -0.13, w, 0.13), blurred("#ffffff", 0.62 * k * (1 - 0.6 * share.get("plus", 0)), 0.045))
        c.restore()
        if t >= b["tick"] - 0.02 and t < b["end"] + 0.34:  # done
            q, m = skia.Path(), P(t, b["tick"], 0.24, "in_out_cubic")
            q.moveTo(-0.44, 0.04)
            q.lineTo(-0.12, 0.36)
            q.lineTo(0.48, -0.30)
            e = skia.PathMeasure(q, False)
            z = skia.Path()
            e.getSegment(0, e.getLength() * m, z, True)
            c.drawPath(z, B.paint("#ffffff", 1 - P(t, b["end"], 0.24), Style=skia.Paint.kStroke_Style, StrokeWidth=0.20, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))


# --- the ground ----------------------------------------------------------------------------------------------

def floods(L):
    """The grounds in order: (time, x, y, tone). Each spreads from where the dot is at that moment."""
    b = L["beats"]
    out = [(-9.0, 0.0, 0.0, "light")]
    for t, tone in ((b["seat"], "main"), (b["leave"] + 0.02, "light"), (b["press"], "main")):
        d = dot(L, t + 1e-4)
        out.append((t, d[0], d[1], tone))
    return out


def _ground(c, L, t, S, pal, tone):
    hw, hh = S["hw"] + 60, S["hh"] + 60
    light = tone == "light"
    a, z = (mix(pal["light"], "#ffffff", 0.75), pal["light"]) if light else (mix(pal["main"], pal["mint"], 0.16), mix(pal["main"], pal["deep"], 0.38))
    c.drawRect(rect(-hw, -hh, hw, hh), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0, -120), 1180, [B.color(a, 1), B.color(z, 1)])))
    p, gap = skia.Path(), 108  # a field of small dots, drifting slowly
    dx, dy = (t * 9) % gap, (t * 16) % gap
    for i in range(-6, 7):
        for j in range(-10, 11):
            u, v = i * gap + dx + (gap / 2 if j % 2 else 0), j * gap * 0.9 + dy * 0.9
            p.addCircle(u, v, 3.2 + 2.4 * (0.5 + 0.5 * math.sin(0.011 * u - 0.008 * v + 1.7 * t)))
    c.drawPath(p, paint(pal["deep"] if light else "#ffffff", 0.075 if light else 0.085))


# --- what stands on it ----------------------------------------------------------------------------------------------

def _name(c, L, t, pal, light):
    b, G = L["beats"], letters(L["name"], L["font"])
    end = t >= b["end"] - 0.5
    (s, x, y), away = _place(L, t)
    tone = pal["ink"] if light else "#ffffff"
    turn = hop = 0.0
    qx = qy = 1.0
    if t < b["seat"]:  # it misses something
        e = 1 - clamp((t - b["fall"]) / 0.25)
        turn = e * (5.0 * math.sin(7.4 * t + 0.6)) + 0
        hop = -16 * abs(math.sin(7.4 * t + 0.6)) * e
        look = B.k((t - b["fall"]) * 30, {0: 0.0, 8: -0.04, 11: 0.05, 16: 0.03})
        qx, qy = 1 - look, 1 + look
        w = b["seat"] - 0.10
        if t > w:
            v = clamp((t - w) / 0.08)
            qx, qy = lerp(qx, 0.95, v), lerp(qy, 1.06, v)
    elif t < b["leave"]:
        q = t - b["seat"]
        w = -0.055 * math.exp(-12 * q) + 0.17 * math.exp(-7 * q) * math.sin(26 * q)
        qx, qy = 1 + w, 1 - w
    foot = y + (G["box"][3] - G["mid"][1]) * s
    ox = x + (G["own"][0] - G["mid"][0]) * s

    def draw(path, dx=0.0, dy=0.0, a=1.0):
        c.save()
        c.translate(ox, foot + hop)
        c.rotate(turn)
        c.scale(qx, qy)
        c.translate(-ox + dx, -foot + dy)
        c.translate(x, y)
        c.scale(s, s)
        c.translate(-G["mid"][0], -G["mid"][1])
        c.drawPath(path, paint(tone, a))
        c.restore()
    if end:
        for n, (path, d) in enumerate(((G["last"], 0.0), (G["rest"], 0.07))):
            k = spring(t - b["end"] - 0.07 - d, 0.42)
            if k > 0:
                draw(path, 0, 560 * (1 - k), clamp((t - b["end"] - 0.07 - d) / 0.08))
    else:
        draw(G["last"])
        if t > b["name"]:
            draw(G["rest"], 760 * away)
    for i in range(1, len(G["dots"])):  # the other dots of the name follow the first
        t0 = (b["end"] + 0.34 if end else b["name"] + 0.30) + 0.05 * i
        if t > t0:
            dx, dy, r = seat(L, t, i)
            _ball(c, dx, dy, r * spring(t - t0, 0.36), pal)
    if t < b["seat"] and t < b["fall"] + 0.5:  # the empty place
        dx, dy, r = seat(L, t)
        k = 0.5 + 0.5 * math.sin(t * 9.0)
        a = (0.55 + 0.35 * k) * (1 - clamp((t - b["fall"] - 0.15) / 0.3))
        q = paint(pal["hot"], a, Style=skia.Paint.kStroke_Style, StrokeWidth=9, StrokeCap=skia.Paint.kRound_Cap, PathEffect=skia.DashPathEffect.Make([17, 21.6], t * 60))
        c.save()
        c.translate(ox, foot + hop)
        c.rotate(turn)
        c.translate(-ox, -foot)
        c.drawCircle(dx, dy, r * (1.02 + 0.07 * k), q)
        c.restore()


def _ball(c, x, y, r, pal):
    """A dot like the one that leads the film, small and at rest."""
    if r < 1:
        return
    with at(c, x, y, r):
        c.drawCircle(0, 0.17, 1, blurred(pal["deep"], 0.30, 0.13))
        c.drawCircle(0, 0, 1, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(-0.42, -0.52), 2.1, [B.color(mix(pal["hot"], "#ffffff", 0.30), 1), B.color(pal["hot"], 1), B.color(mix(pal["hot"], pal["deep"], 0.34), 1)], [0.0, 0.42, 1.0])))
        with at(c, -0.40, -0.44, 1.0, -38):
            c.drawOval(rect(-0.36, -0.13, 0.36, 0.13), blurred("#ffffff", 0.62, 0.045))


def _burst(c, x, y, r, t, tones, n=14, seed=1, plus=False):
    """Small dots thrown out of a blow, and a ring that runs ahead of them."""
    if not 0 <= t < 0.75:
        return
    k = P(t, 0, 0.5, "out_cubic")
    if k < 1:
        c.drawCircle(x, y, r + 330 * k, paint(tones[0], 0.75 * (1 - k), Style=skia.Paint.kStroke_Style, StrokeWidth=26 * (1 - k) + 1))
    for i in range(n):
        h = ((i * 0.618 + seed * 0.37) % 1, (i * 0.755 + seed * 0.11) % 1)
        a = 2 * math.pi * (i + 0.5 * h[0]) / n
        d = r + (190 + 240 * h[1]) * P(t, 0, 0.7, "out_cubic")
        z = (9 + 13 * h[0]) * (1 - P(t, 0.25, 0.5, "in_cubic"))
        u, v = x + d * math.cos(a), y + d * math.sin(a) + 130 * t * t
        if plus and i % 2:
            q = paint(tones[i % len(tones)], 1, Style=skia.Paint.kStroke_Style, StrokeWidth=0.75 * z + 0.1, StrokeCap=skia.Paint.kRound_Cap)
            c.drawLine(u - z, v, u + z, v, q)
            c.drawLine(u, v - z, u, v + z, q)
        elif z > 0:
            c.drawCircle(u, v, z, paint(tones[i % len(tones)]))


def _thing(c, L, m, image, x, y, w, turn, tilt=0.0, a=1.0, shade=0.26, foot=False):
    """A thing seen from one of its sides. turn: 0 to 1 through the pictures that were taken round it."""
    if w < 2 or a <= 0:
        return
    im, (cols, n, side) = image(m["asset"]), SHEET
    u = clamp(turn) * (n - 1)
    i, f = min(int(u), n - 2), u - min(int(u), n - 2)
    with at(c, x, y, w / side, tilt):
        c.drawOval(rect(-0.34 * side, 0.36 * side, 0.34 * side, 0.50 * side) if foot else rect(-0.30 * side, 0.50 * side, 0.30 * side, 0.58 * side), blurred(L["colors"]["deep"], shade * a, 0.045 * side))
        for j, v in ((i, 1.0), (i + 1, f)):
            if v > 0.02:
                s = skia.Rect.MakeXYWH((j % cols) * side, (j // cols) * side, side, side)
                c.drawImageRect(im, s, rect(-side / 2, -side / 2, side / 2, side / 2), B.FAR, skia.Paint(AntiAlias=True, Alphaf=clamp(a * v)))


def _carousel(L, t):
    """The things round the dot: [(z, thing, x, y, width, turn, tilt)]. First a wreath, then a ring that turns, then close by."""
    b, out, n = L["beats"], [], len(L["things"])
    y0 = L.get("goods_y", 215.0)
    ring = P(t, b["turn"], 0.7, "in_out_cubic")
    near = spring(t - b["near"], 0.5)
    gone = P(t, b["ask"] - 0.28, 0.26, "in_cubic")
    for i, m in enumerate(L["things"]):
        v = spring(t - m["t"], 0.46)
        if v <= 0:
            continue
        a = 2 * math.pi * i / n - math.pi / 2 + 0.10 * (t - b["goods"]) + 1.5 * P(t, b["turn"], b["ask"] - b["turn"], "in_out_cubic") + 2.2 * gone
        x1, y1, z1 = 345 * math.cos(a), 385 * math.sin(a), 0.0
        x2, y2, z2 = (385 - 75 * near) * math.cos(a), 60 + 235 * math.sin(a), math.sin(a)
        x, y, z = lerp(x1, x2, ring), lerp(y1, y2, ring), lerp(z1, z2, ring)
        w = m["w"] * (1 + 0.36 * z) * (1 + 0.20 * near) * lerp(1, 0.94, ring)
        k = v * (1 - gone)
        spin = 0.5 + 0.5 * math.cos(3.0 * clamp((t - m["t"]) / 0.7)) if t - m["t"] < 0.7 else 0.5 + 0.5 * math.cos(3.0 + 1.5 * (t - m["t"] - 0.7))
        out.append((z, m, x * k * (1 + 0.10 * near), y0 + (y * (1 + 0.06 * near)) * k + 9 * math.sin(2.3 * t + i), w * max(0.0, v) * (1 - gone), spin, m.get("tilt", 0) + 10 * (1 - v) + 3 * math.sin(1.9 * t + 1.3 * i)))
    return sorted(out, key=lambda q: q[0])


def _stand(c, L, t, S, pal, image):
    """At the end the things stand together on a disc that has risen from below."""
    b = L["beats"]
    k = spring(t - b["stand"], 0.6)
    if k <= 0:
        return
    top = L.get("disc_y", 440.0)
    R = 860
    cy = top + R + 700 * (1 - k)
    c.drawCircle(0, cy + 6, R, blurred(pal["deep"], 0.30, 26))
    c.drawCircle(0, cy, R, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, cy - R), 900, [B.color("#ffffff", 1), B.color(pal["light"], 1), B.color(mix(pal["light"], pal["mint"], 0.5), 1)])))
    for i, m in enumerate(L.get("stand", [])):
        v = spring(t - b["stand"] - 0.16 - 0.07 * i, 0.46)
        if v > 0:
            q = t - b["stand"]
            _thing(c, L, m, image, m["x"], m["y"] + 420 * (1 - v), m["w"] * min(1.0, 0.5 + 0.5 * v), 0.5 + 0.5 * math.cos(0.9 * q + i), 0, clamp(v * 3), 0.30, True)


def _button(c, L, t, pal):
    """The last button breathes, and light runs over it."""
    m = L.get("button")
    if not m or t <= m["t"]:
        return
    k = spring(t - m["t"], 0.42) * (1 + 0.022 * math.sin(6.2 * (t - m["t"])))
    r = rect(-m["w"] / 2, -m["h"] / 2, m["w"] / 2, m["h"] / 2)
    with at(c, m.get("x", 0), m["y"], k):
        u = ((t - m["t"] - 0.35) % 0.95) / 0.95
        if t > m["t"] + 0.35 and u < 1:
            g = 46 * u
            q = rect(r.left() - g, r.top() - g, r.right() + g, r.bottom() + g)
            c.drawRoundRect(q, q.height() / 2, q.height() / 2, paint("#ffffff", 0.5 * (1 - u), Style=skia.Paint.kStroke_Style, StrokeWidth=5))
        c.save()
        c.translate(0, 12)
        c.drawRoundRect(r, m["h"] / 2, m["h"] / 2, blurred(pal["deep"], 0.45, 14))
        c.restore()
        c.drawRoundRect(r, m["h"] / 2, m["h"] / 2, paint("#ffffff"))


def _hand(c, L, t, image):
    m, b = L.get("hand"), L["beats"]
    if not m:
        return
    a, z = b["press"] - 0.62, b["press"] + 0.16
    if not a <= t < z + 0.5:
        return
    x, y = m["x"], m["y"]
    k = P(t, a, 0.46, "out_cubic")
    x, y = lerp(x + 620, x, k), lerp(y + 900, y, k)
    d = math.sin(math.pi * clamp((t - (b["press"] - 0.16)) / 0.16)) * 30 - 16 * (clamp((t - b["press"] + 0.07) / 0.07) - clamp((t - b["press"] - 0.02) / 0.12))
    k = P(t, z, 0.42, "in_cubic")
    x, y = x + d * 0.4 + 560 * k, y + d + 1000 * k
    im = image(m["asset"])
    s = m["w"] / im.width()
    with at(c, x, y, s, 0, m["tip"][0] * im.width(), m["tip"][1] * im.height()):
        r = rect(0, 0, im.width(), im.height())
        c.drawImageRect(im, r, B.FAR, skia.Paint(AntiAlias=True, ImageFilter=skia.ImageFilters.DropShadow(-14 / s, 26 / s, 20 / s, 20 / s, B.color(L["colors"]["deep"], 0.38))))


def _said(q, t):
    """How a word is at t: (size, rise, opacity)."""
    u = t - q["t"]
    if u <= 0 and q["t"] > 0.02:
        return 0, 0, 0
    k = spring(u, 0.34) if q["t"] > 0.02 else 1.0
    a, s, up = clamp(u / 0.07) if q["t"] > 0.02 else 1.0, 0.55 + 0.45 * k, 64 * (1 - k)
    if "end" in q and t > q["end"] - 0.13:
        v = clamp((t - q["end"] + 0.13) / 0.13)
        a, s, up = a * (1 - v), s * (1 - 0.25 * v), up - 46 * v * v
    return s, up, a


def _word(c, q, t, pal, light):
    s, up, a = _said(q, t)
    if a <= 0:
        return
    q = sized(q)
    lay = cached(q["text"], q["font"], q["size"], None, "center")
    b = lay.bounds
    tone = {"ink": pal["ink"] if light else "#ffffff", "key": pal["main"] if light else pal["mint"], "white": "#ffffff"}[q.get("tone", "ink")]
    with at(c, q["x"], q["y"] + up, s, 0, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2):
        for u in lay.units:
            c.save()
            c.translate(u.x, u.y)
            c.drawPath(u.path, paint(tone, a))
            c.restore()


# --- a picture -------------------------------------------------------------------------------------------------

def _draw(c, L, t, S, unit, pal, image, words):
    b, F = L["beats"], floods(L)
    k = S["zoom"] * unit
    c.save()
    c.translate(S["hw"] * k, S["hh"] * k)
    c.scale(k, k)
    on = max(i for i, f in enumerate(F) if f[0] <= t)
    first = on - 1 if on and t < F[on][0] + 0.62 else on
    for i in range(first, on + 1):
        t0, x, y, tone = F[i]
        light = tone == "light"
        c.save()
        if i == on and first < on:
            r = 1500 * P(t, t0, 0.60, "in_out_cubic") ** 0.8 + 60
            for g, h, a in ((150, pal["mint"], 0.55), (70, pal["hot"], 0.9)):  # colour runs ahead of the ground
                c.drawCircle(x, y, r + g * clamp((t - t0) / 0.12), paint(h, a))
            q = skia.Path()
            q.addCircle(x, y, r)
            c.clipPath(q, skia.ClipOp.kIntersect, True)
        _ground(c, L, t, S, pal, tone)
        if i <= 1 and t < b["leave"] + 0.7:
            _name(c, L, min(t, b["leave"]), pal, light)
        if i == 3 and t >= b["end"]:
            _stand(c, L, t, S, pal, image)
            _name(c, L, t, pal, light)
            _button(c, L, t, pal)
            if words:
                for q in L["words"]:
                    if q.get("on") == "button":
                        _word(c, q, t, pal, True)
        if words:
            for q in L["words"]:
                if i == max(n for n, f in enumerate(F) if f[0] <= q["t"] + 0.06) and not q.get("on"):
                    _word(c, q, t, pal, light)
        c.restore()
    d = dot(L, t)
    white, hot = "#ffffff", pal["hot"]
    s = dot(L, b["seat"] + 0.001)
    _burst(c, s[0], s[1], s[2], t - b["seat"], (white, pal["mint"], hot), 16, 1)
    s = (0, L.get("goods_y", 215.0), 150)
    _burst(c, *s, t - b["goods"], (pal["main"], hot, pal["mint"]), 12, 3, True)
    s = (0, L.get("button_y", 60.0), 215)
    _burst(c, *s, t - b["press"], (white, pal["mint"], hot), 10, 5)
    _burst(c, *s, t - b["tick"] - 0.06, (white, pal["mint"], hot), 18, 2, True)
    if t >= b["end"] + 0.34:
        s = seat(L, t)
        _burst(c, *s, t - b["end"] - 0.34, (white, pal["mint"], hot), 12, 4)
    round_it = _carousel(L, t) if b["goods"] <= t < b["ask"] + 0.05 else []
    for q in round_it:
        if q[0] < 0:
            _thing(c, L, q[1], image, *q[2:])
    _dot(c, L, t, pal, words)
    for q in round_it:
        if q[0] >= 0:
            _thing(c, L, q[1], image, *q[2:])
    if words:
        for q in L["words"]:
            if q.get("on") == "dot":
                c.save()
                c.translate(d[0], d[1])
                c.scale(d[3], d[4])
                c.translate(-d[0], -d[1])
                _word(c, q, t, pal, False)
                c.restore()
    _hand(c, L, t, image)
    c.restore()


def _quick(L, t):
    """Is something fast enough at t to leave a trace?"""
    b = L["beats"]
    spans = [(b["fall"], 0.45), (b["seat"] - 0.2, 0.3), (b["name"], 0.45), (b["leave"], 0.6), (b["drop"], 0.2), (b["plus"], 0.25), (b["turn"], 0.7), (b["near"], 0.4), (b["ask"] - 0.35, 0.6), (b["press"] - 0.62, 0.45),
             (b["press"], 0.55), (b["end"], 0.55), (b["stand"], 0.6), *((m["t"], 0.3) for m in L["things"]), *((q["t"], 0.16) for q in L["words"] if q["t"] > 0.02)]
    return any(a <= t < a + n for a, n in spans)


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of the layer at t seconds from its start."""
    S, pal = stage(*size), L["colors"]
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf, total = skia.Surface(w, h), None
    n = 6 if _quick(L, t) else 1
    for i in range(n):
        _draw(surf.getCanvas(), L, t + (0.55 / 30 * i / n), S, unit, pal, image, words)
        px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        if n == 1:
            return np.ascontiguousarray(px)
        total = px.astype(np.uint16) if total is None else total + px
    return np.ascontiguousarray(((total + n // 2) // n).astype(np.uint8))


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words).astype(np.float32) / 255


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def moving(q): return False
def to_frame(box, size): return B.to_frame(box, size, 1.0)
def word_at(L, q, t, size): return word_box(q)


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if miss := [k for k in ("name", "beats", "things") if k not in L]:
        return [*out, f"needs {', '.join(miss)}"]
    if miss := [k for k in BEATS if k not in L["beats"]]:
        return [*out, f"beats has no {', '.join(miss)}"]
    v = [L["beats"][k] for k in BEATS]
    out += [f"beats: {b} comes before {a}" for a, b, x, y in zip(BEATS, BEATS[1:], v, v[1:]) if y < x]
    if not letters(L["name"], L["font"])["dots"]:
        out.append(f"the name '{L['name']}' has no dot that could be missing")
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
        elif q.get("tone", "ink") not in TONES:
            out.append(f"words.{i} has an unknown tone '{q['tone']}' (use {', '.join(TONES)})")
    for k in ("things", "stand"):
        out += [f"{k}.{i} has no {a}" for i, m in enumerate(L.get(k, [])) for a in (("asset", "t", "w") if k == "things" else ("asset", "x", "y", "w")) if a not in m]
    return out


def assets(L):
    return [m["asset"] for m in [*L["things"], *L.get("stand", [])]] + ([L["hand"]["asset"]] if L.get("hand") else [])
