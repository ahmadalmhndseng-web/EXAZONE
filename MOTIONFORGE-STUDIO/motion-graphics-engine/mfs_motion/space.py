"""Layers of the style whose type stands in the room with the speaker ("directing": "space").

Each function draws one layer at layer time t around its x, y, in pixels of the final frame. All of them are pinned to
the scene by `attach`, so the camera flies past them. Times inside a layer ("t", "roll", "open") are seconds of that layer.
"""
import functools
import math
import random

import skia

from mfs_type.draw import color
from mfs_type.layout import cached

from . import ease
from .ease import clamp, progress

STEP = 1 / 15  # two frames of the reference: how far apart the parts of a word come in


def _paint(c, a=1.0, width=None, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=color(c, clamp(a)))
    if width:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur > 0.3:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def mix(a, b, k):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))


def _gone(t, n, d=0.16):
    return 1 - progress(t, n - d, d, "in_cubic")


def _down(cols, top, bottom, a=1.0):
    return skia.Paint(AntiAlias=True, Alphaf=clamp(a), Shader=skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, bottom)], [color(c) for c in cols]))


def _tilt(cv, yaw=0.0, pitch=0.0, depth=1400.0):
    """Turn what is drawn next around the vertical and horizontal axis, seen in perspective. Degrees."""
    y, p = math.radians(yaw), math.radians(pitch)
    m = skia.Matrix.MakeAll(math.cos(y), math.sin(p) * math.sin(y), 0, 0, math.cos(p), 0, -math.sin(y) / depth, math.sin(p) * math.cos(y) / depth, 1)
    cv.concat(m)


# --- the huge word --------------------------------------------------------------------------------

def _solid(cv, path, ink, L, a, gloss=None):
    """One part of a word as a thick body: sides, a light rim, and a face with a gradient."""
    s, (top, bottom) = L["size"], L["span"]
    c0, c1 = L["colors"][:2]
    deep = max(4, round(s * L.get("depth", 0.055)))
    side = mix(c1, "#1a0800", 0.55)
    for j in range(deep, 0, -2):
        cv.save()
        cv.translate(j * 0.45, j * 0.8)
        cv.drawPath(path, _paint(mix(side, c1, 0.35 * (1 - j / deep)), a))
        cv.restore()
    cv.drawPath(path, _paint(mix(c0, "#ffffff", 0.62), a, max(1.5, s * 0.016)))
    cv.drawPath(path, _down([mix(c0, "#ffffff", 0.18), c0, c1], top, bottom, a))
    if gloss:
        cv.drawPath(path, skia.Paint(AntiAlias=True, Alphaf=clamp(a), Shader=gloss))


def _sweep(L, t, bounds, x):
    """A band of light that runs over the word in reading direction. Returned in the coordinates of a part that stands at x."""
    for at in L.get("sweeps", []):
        p = (t - at) / 0.55
        if 0 <= p <= 1:
            wide = (bounds[2] - bounds[0]) + 2 * L["size"]
            q = 1 - p if L.get("rtl", True) else p
            c = bounds[0] - L["size"] + wide * q - x
            w = L["size"] * 0.7
            return skia.GradientShader.MakeLinear([skia.Point(c - w, -w * 0.4), skia.Point(c + w, w * 0.4)],
                                                  [color("#ffffff", 0), color("#fff6b0", 0.92), color("#ffffff", 0)], [0.0, 0.5, 1.0])
    return None


def big_layout(L):
    return cached(L["text"], L["font"], round(L["size"], 2), None, "center", L.get("line_height", 1.02), 0.0, "parts")


def big(cv, L, t, n, ctx):
    """The key word. enter: turn, chain, letters, slide, box."""
    lay, s, how, m = big_layout(L), L["size"], L.get("enter", "turn"), -1 if L.get("rtl", True) else 1
    a, b, c, d = lay.bounds
    out = _gone(t, n)
    whole = 1.0
    sky = -1 if L.get("above") else 1  # above: nothing comes from below, where the person is
    if how == "box":
        e = ease.out_cubic(clamp(t / 0.17))
        k = 0.62 + 0.38 * e
        cx, cy = (c if m < 0 else a), b  # it is pulled open from the corner where reading starts
        cv.translate(cx * (1 - k), cy * (1 - k))
        cv.scale(k, k)
        whole = clamp(t / 0.06)
        pad = 0.10 * s
        r = skia.Rect(a - pad, b - pad, c + pad * 1.4, d + pad * 1.5)
        p = _paint("#ffffff", 0.9 * whole * out, max(2.0, 0.012 * s))
        p.setStrokeCap(skia.Paint.kButt_Cap)
        p.setPathEffect(skia.DashPathEffect.Make([0.05 * s, 0.035 * s], -t * 0.12 * s))
        cv.drawRect(r, p)
        for x, y in ((r.left(), r.top()), (r.right(), r.top()), (r.left(), r.bottom()), (r.right(), r.bottom())):
            q = 0.028 * s
            cv.drawRect(skia.Rect(x - q, y - q, x + q, y + q), _paint("#ffffff", whole * out))
    elif how == "slide":
        e = ease.out_expo(clamp(t / 0.33))
        cv.translate(-m * (1 - e) * 2.2 * s, 0)
        whole = clamp(t / 0.08)
    parts = [u for u in lay.units if not u.ink.isEmpty()]
    step = min(L.get("step", STEP), 0.45 * n / max(1, len(parts)))
    if L.get("shadow"):  # a soft shade on what is behind, so that the word stands off a busy place
        cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(0, 0.03 * s, 0.075 * s, 0.075 * s, skia.ColorSetARGB(round(255 * L["shadow"]), 0, 0, 0))))
    for i, u in enumerate(parts):
        q = t - i * step
        alpha, soft = whole * out, 0.0
        cv.save()
        cx, cy = u.x + u.ink.centerX(), u.y + u.ink.centerY()
        if how == "turn":
            e = clamp(q / 0.24)
            if e <= 0:
                cv.restore()
                continue
            alpha *= clamp(e * 3)
            cv.translate(cx, cy)
            _tilt(cv, 88 * m * (1 - ease.out_back(e, 1.4)))
            cv.translate(-cx, -cy)
        elif how == "letters":
            e = clamp(q / 0.2)
            if e <= 0:
                cv.restore()
                continue
            z = ease.out_back(e, 1.6)
            k = 0.35 + 0.65 * z
            alpha, soft = alpha * clamp(e * 2.4), (1 - ease.out_cubic(e)) * 0.10 * s
            cv.translate(cx - m * (1 - z) * 0.25 * s, cy + sky * (1 - z) * 0.35 * s)
            cv.scale(k, k)
            cv.translate(-cx, -cy)
        elif how == "chain":  # the word is a ribbon that is thrown in from below and lands part by part
            e = clamp(q / 0.42)
            if e <= 0:
                cv.restore()
                continue
            z = ease.out_cubic(e)
            far = 1 - z
            x0 = cx - m * (1.5 * far + 1.1 * math.sin(math.pi * z)) * 1.6 * s
            y0 = cy + sky * far * 4.2 * s
            k = 1 + 0.9 * far
            alpha, soft = alpha * clamp(e * 4), far * 0.12 * s
            cv.translate(x0, y0)
            cv.rotate(-m * sky * 74 * far)
            cv.scale(k, k)
            _tilt(cv, -m * 70 * far)
            cv.translate(-cx, -cy)
        cv.translate(u.x, u.y)
        if soft > 0.6:
            cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(soft, soft)))
        _solid(cv, u.path, u.ink, {**L, "span": (b - u.y, d - u.y)}, alpha, _sweep(L, t, lay.bounds, u.x))
        if soft > 0.6:
            cv.restore()
        cv.restore()
    if L.get("shadow"):
        cv.restore()


# --- small words that a white block types ---------------------------------------------------------

def _block(cv, path, ink, h, t, a, tint, rtl=True, ground="#ffffff"):
    """A block runs over the place of a word (two frames), stands, and turns into the word (two frames)."""
    if t < 0:
        return
    w = ink.width() + 0.18 * h
    x0 = ink.left() - 0.09 * h
    grow = ease.out_cubic(clamp((t + 0.034) / 0.10))
    solid = 1 - clamp((t - 0.10) / 0.10)
    if solid > 0:
        x = x0 + w * (1 - grow) if rtl else x0
        cv.drawRect(skia.Rect.MakeXYWH(x, ink.centerY() - h * 0.42, w * grow, h * 0.84), _paint(ground, a * solid))
    shown = clamp((t - 0.08) / 0.09)
    if shown > 0:
        cv.drawPath(path, _paint("#000000", 0.42 * a * shown, blur=0.10 * h))
        cv.drawPath(path, _paint(tint, a * shown))


def blocks(cv, L, t, n, ctx):
    """Words typed one after another by a white block. times: when each one is said."""
    lay, a = cached(L["text"], L["font"], round(L["size"], 2), L.get("width"), L.get("align", "center"), L.get("line_height", 1.06)), _gone(t, n)
    for u in lay.units:
        if u.ink.isEmpty():
            continue
        cv.save()
        cv.translate(u.x, u.y)
        at = L["times"][min(u.word, len(L["times"]) - 1)]
        _block(cv, u.path, u.ink, L["size"] * 1.05, t - at, a, L["tints"][u.word % len(L["tints"])] if L.get("tints") else L.get("color", "#ffffff"), lay.rtl)
        cv.restore()


# --- type on a circle -----------------------------------------------------------------------------

@functools.lru_cache(maxsize=64)
def bent(text, font, size, r, low):
    """[(word, path)] of one line bent around a circle at the origin: over its top, or along the bottom when `low`. Joined letters bend without breaking."""
    lay, out = cached(text, font, size, None, "center", 1.0), []
    mid = (lay.bounds[1] + lay.bounds[3]) / 2

    def at(p, u):
        x, y = p.x() + u.x, p.y() + u.y - mid
        k = x / r
        return skia.Point((r + y) * math.sin(k), (r + y) * math.cos(k)) if low else skia.Point((r - y) * math.sin(k), -(r - y) * math.cos(k))
    for u in lay.units:
        p, here = skia.Path(), None
        for verb, pts in u.path:
            if verb == skia.Path.kMove_Verb:
                p.moveTo(at(pts[0], u))
            elif verb == skia.Path.kLine_Verb:  # a straight stroke has to follow the circle too
                q0, q1 = pts[0], pts[1]
                m = max(1, int(abs(q1.x() - q0.x()) / (0.08 * size)))
                for i in range(1, m + 1):
                    p.lineTo(at(skia.Point(q0.x() + (q1.x() - q0.x()) * i / m, q0.y() + (q1.y() - q0.y()) * i / m), u))
            elif verb == skia.Path.kQuad_Verb:
                p.quadTo(at(pts[1], u), at(pts[2], u))
            elif verb == skia.Path.kCubic_Verb:
                p.cubicTo(at(pts[1], u), at(pts[2], u), at(pts[3], u))
            elif verb == skia.Path.kClose_Verb:
                p.close()
        p.setFillType(u.path.getFillType())
        out.append((u.word, p))
    return out, lay


def arc(cv, L, t, n, ctx):
    """A line of type around a circle of radius r whose centre is x, y. times: when each word swings in. line: colour of a stroke that follows it."""
    s, r, low = L["size"], L["r"], L.get("low", False)
    words, lay = bent(L["text"], L["font"], round(s, 1), round(r, 1), low)
    a, turn = _gone(t, n), (1 if lay.rtl else -1) * (-1 if low else 1)
    half = (lay.bounds[2] - lay.bounds[0]) / 2 / r
    if L.get("line"):
        p = progress(t, L.get("line_at", 0.1), 0.5, "in_out_cubic")
        rr, w = r + (0.86 if low else -0.80) * s, 0.055 * s
        if p > 0:
            span = math.degrees(half) * 2 * p
            path = skia.Path()
            if low:
                start = 90 - math.degrees(half) if lay.rtl else 90 + math.degrees(half)
                path.addArc(skia.Rect(-rr, -rr, rr, rr), start, span if lay.rtl else -span)
            else:
                start = -90 + math.degrees(half) if lay.rtl else -90 - math.degrees(half)
                path.addArc(skia.Rect(-rr, -rr, rr, rr), start, -span if lay.rtl else span)
            cv.drawPath(path, _paint(L["line"], a, w))
    for word, path in words:
        q = t - L["times"][min(word, len(L["times"]) - 1)]
        e = ease.out_cubic(clamp(q / 0.27))
        if q <= 0:
            continue
        cv.save()
        cv.rotate(turn * (1 - e) * 58)
        k = L["tints"][word % len(L["tints"])] if L.get("tints") else "#ffffff"
        blur = (1 - e) * 0.13 * s
        if blur > 0.6:
            cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)))
        cv.drawPath(path, _paint("#000000", 0.45 * a * e, blur=0.10 * s))
        cv.drawPath(path, _paint(k, a * clamp(e * 1.6)))
        if blur > 0.6:
            cv.restore()
        cv.restore()


# --- a pile of growing words in front -------------------------------------------------------------

def pile(cv, L, t, n, ctx):
    """rows: [{"text", "size", "y", "t", "tint"}], each thrown in from the side. leave "through": the camera flies through the letters."""
    side = L.get("side", 1)
    k, a, soft = 1.0, _gone(t, n), 0.0
    if L.get("leave") == "through":
        e = clamp((t - (n - 0.30)) / 0.30)
        k = 1 + 10.5 * e ** 3.0
        a, soft = 1 - clamp((e - 0.80) / 0.20), 12 * e ** 2
    cv.scale(k, k)
    if soft > 0.6:
        cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(soft, soft)))
    for i, row in enumerate(L["rows"]):
        q = t - row["t"]
        if q <= 0:
            continue
        s = row["size"]
        lay = cached(row["text"], L["font"], round(s, 2), None, "center", 1.0)
        a0, b0, c0, d0 = lay.bounds
        e = ease.out_cubic(clamp(q / 0.27))
        smear = (1 - e) * 0.42 * s
        cv.save()
        cv.translate(side * (1 - e) * 2.6 * s, row["y"])
        if smear > 0.6:
            cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(smear, 0.01)))
        tint = row.get("tint", "#ffffff")
        for u in lay.units:
            cv.save()
            cv.translate(u.x, u.y)
            cv.drawPath(u.path, _paint("#000000", 0.55 * a, blur=0.12 * s))
            low = d0 - u.y
            # the foot of a row fades a little, which sets it behind the next one
            cv.drawPath(u.path, _down([tint, tint, mix(tint, "#000000", 0.0 if i + 1 == len(L["rows"]) else 0.34)], b0 - u.y, low, a * clamp(e * 2)))
            cv.restore()
        if smear > 0.6:
            cv.restore()
        cv.restore()
    if soft > 0.6:
        cv.restore()


# --- a square that becomes a star -----------------------------------------------------------------

def _shape(k, r):
    """k: 0 square .. 1 star, both as ten points."""
    p = skia.Path()
    for i in range(10):
        th = math.radians(-90 + 36 * i)
        c, s_ = math.cos(th), math.sin(th)
        sq = r * 0.86 / max(abs(c), abs(s_))
        st = r * (1.42 if i % 2 == 0 else 0.62)
        # near a corner of the square its points move onto the corner
        x, y = sq * c, sq * s_
        if abs(abs(c) - abs(s_)) < 0.25:
            x, y = math.copysign(r * 0.86, c), math.copysign(r * 0.86, s_)
        x, y = x + (st * c - x) * k, y + (st * s_ - y) * k
        p.lineTo(x, y) if i else p.moveTo(x, y)
    p.close()
    return p


def star(cv, L, t, n, ctx):
    """A word on a square that pops in, rocks, then rolls by dx, dy and lands as a star. roll: when it starts."""
    r, a = L["r"], _gone(t, n)
    if t < 0:
        return
    e = ease.out_back(clamp(t / 0.24), 2.0)
    p = clamp((t - L["roll"]) / 0.34)
    z = ease.in_out_cubic(p)
    way = 1 if L["dx"] >= 0 else -1
    cv.translate(L["dx"] * z, L["dy"] * z - math.sin(math.pi * p) * 0.5 * r)
    rock = 4 * math.sin(t * 3.1) * (1 - z) + way * 5 * math.sin((t - L["roll"]) * 9) * math.exp(-max(0, t - L["roll"] - 0.3) * 3.2) * (p >= 1)
    k = 0.4 + 0.6 * e
    cv.scale(k, k)
    cv.save()
    cv.rotate(rock + way * 72 * z)
    path = _shape(ease.out_cubic(clamp(p * 1.4 - 0.4)), r)
    cv.save()
    cv.translate(0.03 * r, 0.09 * r)
    cv.drawPath(path, _paint("#000000", 0.45 * a * clamp(t / 0.1), 0, 0.12 * r))
    cv.restore()
    fill = _down(L["colors"][:2], -r, r, a * clamp(t / 0.1))
    fill.setPathEffect(skia.CornerPathEffect.Make(0.10 * r))
    cv.drawPath(path, fill)
    cv.restore()
    lay = cached(L["text"], L["font"], round(L["size"] * (1 - 0.12 * z), 1), None, "center", 1.0)
    y = -(lay.bounds[1] + lay.bounds[3]) / 2 + 0.10 * r * z
    cv.rotate(rock * 0.8 + way * 360 * (z if p < 1 else 0))
    for u in lay.units:
        cv.save()
        cv.translate(u.x, u.y + y)
        cv.drawPath(u.path, _paint(L.get("ink", "#ffffff"), a * clamp((t - 0.05) / 0.1)))
        cv.restore()


# --- a line that draws itself, and a beam ---------------------------------------------------------

def curve(points):
    p = skia.Path()
    p.moveTo(*points[0])
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1])
    return p


def stroke(cv, L, t, n, ctx):
    """points: where the line runs, around x, y. It draws itself and leaves the way it came."""
    m = skia.PathMeasure(curve(L["points"]), False)
    end = progress(t, 0, L.get("time", 0.45), "in_out_cubic") * m.getLength()
    start = progress(t, n - 0.3, 0.3, "in_cubic") * m.getLength()
    part = skia.Path()
    if end - start > 1 and m.getSegment(start, end, part, True):
        cv.drawPath(part, _paint("#000000", 0.35, L["w"], L["w"] * 0.7))
        cv.drawPath(part, _paint(L["color"], 1, L["w"]))


@functools.lru_cache(maxsize=4)
def _crowd(length, spread, d):
    r, out = random.Random(4), []
    x = d
    while x < length:
        wide = x * math.tan(spread)
        y = -wide
        while y < wide:
            out.append((x + r.uniform(-0.2, 0.2) * d, y + r.uniform(-0.2, 0.2) * d, d * r.uniform(0.30, 0.42), r.random()))
            y += d
        x += d * 0.9
    return out


def beam(cv, L, t, n, ctx):
    """A beam that opens from its tip at x, y, full of people as dots, with a line of type along its upper edge. angle in degrees, 0 = to the right."""
    a, spread = _gone(t, n), math.radians(L["spread"]) * progress(t, 0, 0.34, "out_cubic")
    far, left = L["length"] * progress(t, 0, 0.3, "out_cubic"), abs(L["angle"]) > 90
    if far < 2:
        return
    cv.save()
    cv.rotate(L["angle"])
    p = skia.Path()
    p.moveTo(0, 0)
    p.lineTo(far, -far * math.tan(spread))
    p.lineTo(far, far * math.tan(spread))
    p.close()
    c0, c1 = L["colors"][:2]
    cv.drawPath(p, skia.Paint(AntiAlias=True, Alphaf=a, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(L["length"], 0)], [color(c0), color(c1)])))
    cv.clipPath(p, True)
    for x, y, r, k in _crowd(L["length"], math.radians(L["spread"]), L["dot"]):
        q = clamp((t - 0.12 - 0.5 * x / L["length"] - 0.1 * k) / 0.15)
        if q > 0 and x < far:
            cv.drawCircle(x, y + math.sin(t * 2.4 + k * 9) * 0.05 * L["dot"], r * ease.out_back(q, 2), _paint("#ffffff", 0.95 * a))
    cv.restore()
    if L.get("text"):
        lay = cached(L["text"], L["font"], round(L["size"], 1), None, "center", 1.0)
        cv.rotate(L["angle"] + (180 + L["spread"] if left else -L["spread"]))  # along the upper edge, the right way up
        w = lay.bounds[2] - lay.bounds[0]
        mid = (L.get("gap", 0.12) * L["length"] + w / 2) * (-1 if left else 1)
        cv.translate(mid - (lay.bounds[0] + lay.bounds[2]) / 2, -lay.bounds[3] - 0.34 * L["size"])
        for u in lay.units:
            cv.save()
            cv.translate(u.x, u.y)
            _block(cv, u.path, u.ink, L["size"] * 1.05, t - L["times"][min(u.word, len(L["times"]) - 1)], a, "#ffffff", lay.rtl)
            cv.restore()


# --- a wall of cards that a mouse opens -----------------------------------------------------------

ARROW = ((0, 0), (0, 17.2), (4.1, 13.6), (6.9, 20), (9.7, 18.8), (7.0, 12.5), (12.4, 12.1))


def wall(cv, L, t, n, ctx):
    """cards: [{"text" or "asset", "x", "y", "open"}] around x, y; each w by h. They are out of focus until the mouse clicks them."""
    w, h, a = L["w"], L["h"], _gone(t, n)
    c0, c1 = L["colors"][:2]
    for i, q in enumerate(L["cards"]):
        up = ease.out_cubic(clamp((t - 0.05 * i) / 0.22))
        d = t - q["open"]
        dip = 1 - 0.10 * math.sin(math.pi * clamp((d + 0.07) / 0.14))
        lift = 1 + 0.05 * math.sin(math.pi * clamp((d - 0.05) / 0.45)) if d > 0.05 else 1
        sharp = ease.out_cubic(clamp((d - 0.03) / 0.10))
        soft = (1 - sharp) * 0.030 * w
        cv.save()
        cv.translate(q["x"], q["y"] + (1 - up) * 0.3 * h)
        k = dip * lift * (0.86 + 0.14 * up)
        cv.scale(k, k)
        r = skia.Rect(-w / 2, -h / 2, w / 2, h / 2)
        if soft > 0.6:
            cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(soft, soft)))
        cv.drawRoundRect(r, 0.09 * w, 0.09 * w, _paint(c1, (0.25 + 0.3 * sharp) * a * up, blur=0.07 * w))
        face = skia.Paint(AntiAlias=True, Alphaf=a * up * (0.55 + 0.45 * sharp), Shader=skia.GradientShader.MakeLinear([skia.Point(-w / 2, -h / 2), skia.Point(w / 2, h / 2)], [color(c0), color(c1)]))
        cv.drawRoundRect(r, 0.09 * w, 0.09 * w, face)
        cv.save()
        cv.clipRRect(skia.RRect.MakeRectXY(r, 0.09 * w, 0.09 * w), True)
        shine = skia.GradientShader.MakeLinear([skia.Point(-0.4 * w, -0.5 * h), skia.Point(0.0, 0.1 * h)], [color("#ffffff", 0.0), color("#ffffff", 0.24), color("#ffffff", 0.0)], [0, 0.5, 1.0])
        cv.drawRect(r, skia.Paint(AntiAlias=True, Alphaf=a * up, Shader=shine))
        if q.get("asset"):
            im = ctx["asset"](q["asset"])
            z = min(0.74 * w / im.width(), 0.66 * h / im.height())
            iw, ih = im.width() * z, im.height() * z
            cv.drawImageRect(im, skia.Rect(-iw / 2, -ih / 2, iw / 2, ih / 2), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True, Alphaf=a * up))
        else:
            lay = cached(q["text"], L["font"], round(L["size"], 1), 0.88 * w, "center", 1.0)
            y = -(lay.bounds[1] + lay.bounds[3]) / 2
            for u in lay.units:
                cv.save()
                cv.translate(u.x, u.y + y)
                cv.drawPath(u.path, _paint(L.get("ink", "#ffffff"), a * up))
                cv.restore()
        cv.restore()
        if soft > 0.6:
            cv.restore()
        cv.restore()
    # the mouse: from below, on a curve from card to card, pressed for a moment at each
    stops = [(0.0, 0.10 * w, 2.0 * h), *((q["open"], q["x"] + 0.34 * w, q["y"] + 0.30 * h) for q in L["cards"])]
    x, y = stops[-1][1:]
    for (t0, x0, y0), (t1, x1, y1) in zip(stops, stops[1:]):
        if t < t1:
            e = ease.in_out_cubic(clamp((t - max(t0 + 0.12, t1 - 0.55)) / max(0.1, min(0.5, t1 - t0 - 0.16))))
            x, y = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e - math.sin(math.pi * e) * 0.16 * h
            break
    press = max((math.sin(math.pi * clamp((t - q["open"] + 0.07) / 0.16)) for q in L["cards"]), default=0)
    k = L.get("mouse", w * 0.012) * (1 - 0.16 * press)
    cv.translate(x, y)
    cv.scale(k, k)
    p = skia.Path.Polygon([skia.Point(*q) for q in ARROW], True)
    cv.drawPath(p, _paint("#000000", 0.5 * a, blur=1.6))
    cv.drawPath(p, _paint("#ffffff", a))
    cv.drawPath(p, _paint("#1b1b1b", a, 1.0))


# --- the closing sign -----------------------------------------------------------------------------

def sign(cv, L, t, n, ctx):
    """The last picture: the outline of the name catches light, bursts into rays, and stands. Owns the whole frame."""
    w, h, s = ctx["w"], ctx["h"], L["size"]
    c0, c1 = L["colors"][:2]
    cv.drawColor(color("#000000", clamp(t / 0.05)))
    z = 1 + 0.85 * (1 - ease.out_cubic(clamp(t / 0.6)))
    lay = cached(L["text"], L["font"], round(s, 1), 0.86 * w, "center", 1.0)
    y0 = L.get("y", h * 0.42)
    path = skia.Path()
    for u in lay.units:
        path.addPath(u.path, u.x, u.y)
    path = skia.Simplify(path) or path  # joined letters overlap; their outline should not show it
    full = clamp((t - 0.50) / 0.14)
    if L.get("logo") and full > 0:
        im = ctx["asset"](L["logo"])
        k = min(0.42 * w / im.width(), 0.15 * h / im.height())
        iw, ih = im.width() * k, im.height() * k
        top = y0 + lay.bounds[1] - 0.5 * s - ih
        cv.drawImageRect(im, skia.Rect.MakeXYWH(w / 2 - iw / 2, top, iw, ih), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True, Alphaf=full))
    rays = math.exp(-max(0.0, t - 0.60) * 3.4) * clamp((t - 0.38) / 0.18)
    run = clamp((t - 0.05) / 0.5)
    cv.save()
    cv.translate(w / 2, y0)
    cv.scale(z, z)
    a, b, c, d = lay.bounds
    if run < 1 or rays > 0.02:  # a lamp that passes behind the name
        lx, k = (c + (a - c) * run if lay.rtl else a + (c - a) * run), max(math.sin(math.pi * min(run, 0.98)) * 0.8, rays)
        cv.drawCircle(lx * (1 - full), 0, 2.2 * s, skia.Paint(AntiAlias=True, Alphaf=clamp(0.75 * k), Shader=skia.GradientShader.MakeRadial(skia.Point(lx * (1 - full), 0), 2.2 * s, [color("#fff3dc"), color("#8a6a45", 0.35), color("#000000", 0)], [0, 0.35, 1])))
    if rays > 0.02:
        for i in range(26, 0, -1):
            q = 1 + 0.055 * i
            cv.save()
            cv.scale(q, q)
            cv.drawPath(path, _paint(mix(c0, "#ffffff", 0.45), 0.075 * rays * (1 - i / 28), blur=1.5 + 0.35 * i))
            cv.restore()
    if run > 0:  # short lights that run along the outline until it is closed
        p = _paint("#fffaf0", clamp(run * 3) * (1 - 0.75 * full), max(2.0, 0.012 * s))
        if run < 1:
            on = 0.12 * s + 0.5 * s * run
            p.setPathEffect(skia.DashPathEffect.Make([on, max(1.0, 0.62 * s * (1 - run))], -t * 1.6 * s))
        cv.drawPath(path, _paint(c0, 0.5 * clamp(run * 2), 0.02 * s, 0.05 * s))
        cv.drawPath(path, p)
    if full > 0:
        cv.drawPath(path, _paint(c0, 0.55 * full * (0.35 + rays), blur=0.10 * s))
        cv.drawPath(path, _paint("#fbf6ee", full))
    cv.restore()
    y = y0 + d + 0.55 * s
    for i, line in enumerate(L.get("lines", [])):
        q = ease.out_cubic(clamp((t - 0.85 - 0.28 * i) / 0.3))
        sub = cached(line, L["font2"], round(L["size2"], 1), 0.84 * w, "center", 1.1)
        cv.save()
        cv.translate(w / 2, y - sub.bounds[1] + (1 - q) * 0.3 * L["size2"])
        for u in sub.units:
            cv.save()
            cv.translate(u.x, u.y)
            cv.drawPath(u.path, _paint(c0 if i % 2 else "#fbf6ee", q))
            cv.restore()
        cv.restore()
        y += sub.bounds[3] - sub.bounds[1] + 0.62 * L["size2"]


# --- where the words are, for whoever has to check them -------------------------------------------

def words(L, size):
    """[(text, [left, top, right, bottom], from, to, colour)] of a layer at rest: pixels of the frame, seconds of the layer."""
    kind, x, y, s, n = L["type"], L.get("x", 0), L.get("y", 0), L.get("size", 0), L["end"] - L["start"]
    at = lambda b, dx=0, dy=0: [x + dx + b[0], y + dy + b[1], x + dx + b[2], y + dy + b[3]]
    if kind == "space_big":
        b, pad = big_layout(L).bounds, 0.15 * s if L.get("enter") == "box" else 0
        return [(L["text"], at([b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad]), 0, n, L["colors"][0])]
    if kind == "space_blocks":
        return [(L["text"], at(cached(L["text"], L["font"], round(s, 2), L.get("width"), L.get("align", "center"), L.get("line_height", 1.06)).bounds), L["times"][0], n, L.get("color", "#ffffff"))]
    if kind == "space_arc":
        r = skia.Rect.MakeEmpty()
        for _, p in bent(L["text"], L["font"], round(s, 1), round(L["r"], 1), L.get("low", False))[0]:
            r.join(p.computeTightBounds())
        return [(L["text"], at([r.left(), r.top(), r.right(), r.bottom()]), L["times"][0], n, "#ffffff")]
    if kind == "space_pile":
        return [(q["text"], at(cached(q["text"], L["font"], round(q["size"], 2), None, "center", 1.0).bounds, 0, q["y"]), q["t"], n, q.get("tint", "#ffffff")) for q in L["rows"]]
    if kind == "space_star":
        r = 1.42 * L["r"]
        return [(L["text"], at([-r, -r, r, r], L["dx"], L["dy"]), 0, n, L.get("ink", "#ffffff"))]
    if kind == "space_wall":
        w, h = L["w"], L["h"]
        return [(q["text"], at([-w / 2, -h / 2, w / 2, h / 2], q["x"], q["y"]), q["open"], n, L.get("ink", "#ffffff")) for q in L["cards"] if q.get("text")]
    if kind == "space_beam" and L.get("text"):
        lay, left = cached(L["text"], L["font"], round(s, 1), None, "center", 1.0), abs(L["angle"]) > 90
        th = math.radians(L["angle"] + (180 + L["spread"] if left else -L["spread"]))
        a, b, c, d = lay.bounds
        x0 = (L.get("gap", 0.12) * L["length"] + (c - a) / 2) * (-1 if left else 1) - (a + c) / 2
        pts = [(math.cos(th) * (x0 + p) - math.sin(th) * (q - d - 0.34 * s), math.sin(th) * (x0 + p) + math.cos(th) * (q - d - 0.34 * s)) for p in (a, c) for q in (b, d)]
        return [(L["text"], at([min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]), L["times"][0], n, "#ffffff")]
    if kind == "space_sign":
        w, h = size
        b, y0 = cached(L["text"], L["font"], round(s, 1), 0.86 * w, "center", 1.0).bounds, L.get("y", h * 0.42)
        out, y1 = [(L["text"], [w / 2 + b[0], y0 + b[1], w / 2 + b[2], y0 + b[3]], 0.6, n, "#fbf6ee")], y0 + b[3] + 0.55 * s
        for i, line in enumerate(L.get("lines", [])):
            q = cached(line, L["font2"], round(L["size2"], 1), 0.84 * w, "center", 1.1).bounds
            out.append((line, [w / 2 + q[0], y1, w / 2 + q[2], y1 + q[3] - q[1]], 1.0 + 0.28 * i, n, "#fbf6ee"))
            y1 += q[3] - q[1] + 0.62 * L["size2"]
        return out
    return []


# type -> (function, placed around x, y)
LAYERS = {"space_big": (big, True), "space_blocks": (blocks, True), "space_arc": (arc, True), "space_pile": (pile, True), "space_star": (star, True),
          "space_stroke": (stroke, True), "space_beam": (beam, True), "space_wall": (wall, True), "space_sign": (sign, False)}
NEEDS = {"space_big": ("text", "font", "size", "x", "y", "colors"), "space_blocks": ("text", "font", "size", "x", "y", "times"), "space_arc": ("text", "font", "size", "x", "y", "r", "times"),
         "space_pile": ("rows", "font", "x", "y"), "space_star": ("text", "font", "size", "r", "x", "y", "dx", "dy", "roll", "colors"), "space_stroke": ("points", "color", "w", "x", "y"),
         "space_beam": ("angle", "spread", "length", "dot", "x", "y", "colors"), "space_wall": ("cards", "font", "size", "w", "h", "x", "y", "colors"), "space_sign": ("text", "font", "font2", "size", "size2", "colors")}
