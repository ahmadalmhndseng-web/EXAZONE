"""The scenes of the halftone style: the speaker on a clean, light set, and everything that is said is built around them.

The film is one timeline layer of type "halftone" and kind "film", so words, cards and light can cross from one sentence into the next;
the offer at the end is a second layer of kind "end". Units are those of the brand motion style: positions from the middle of the picture,
1080 units on its short side. Times are seconds from the start of the layer.

From back to front: the set, rings of dots and lines, cards and words that stand behind the person, the person at their desk, things in
front, light. "who" says how the person stands: "full" (head to foot on the ground), "desk" (cut at the waist by a desk that is drawn in
front of them, and stands on the ground), or neither (cut off by the lower edge of the picture).
"""
import math

import cv2
import numpy as np
import skia

from mfs_type.layout import cached, direction

from . import brand_scenes as B
from . import world
from .brand_scenes import at, blurred, k, paint, put, rect, sized, word_box
from .collage import _mix
from .ease import clamp
from .ease import progress as P
from .pop_scenes import pin, spring, stroke

KINDS = ("film", "end")
ICONS = world.ICONS + ("search", "home")
COLOURS = ("ground", "deep", "hot", "spark", "ink")
WAVES = {"dots": 0.95, "lines": 0.85, "fill": 0.34}  # how long each runs
FLASH = 5 / 30  # seconds of a negative
SWAP = 11 / 30
GONE = 0.18  # how long a word or a card takes to go

stage, to_frame = B.stage, B.to_frame
layout = B.layout


# --- the set ----------------------------------------------------------------------------------------------

def ground(c, S, pal):
    r = math.hypot(S["hw"], S["hh"])
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0, -0.05 * S["hh"]), r, [B.color(_mix(pal["ground"], "#ffffff", 0.42)), B.color(pal["ground"]), B.color(_mix(pal["ground"], "#6b6048", 0.025))], [0, 0.55, 1])))


def wall(pal):
    """The brand's colour as a painted wall: what the offer hangs on."""
    return _mix(pal["hot"], "#b9a9a0", 0.16)


def _field(x, y, cx, cy, u, reach):
    """How strong a ring is at points x, y (0..1), u of the way through its life: a soft star that opens and runs out of the picture."""
    dx, dy = x - cx, y - cy
    far, turn = np.hypot(dx, dy), np.arctan2(dy, dx)
    r = reach * (1 - (1 - u) ** 2.0)
    shape = 1 + (0.075 * np.cos(5 * turn + 1.57) + 0.045 * np.sin(3 * turn + 4 * u)) * (1 - 0.6 * u)
    out, hollow = r * shape, reach * 0.98 * max(0.0, u - 0.16) ** 0.9 * (1 + 0.6 * (shape - 1))
    soft = 90 + 0.10 * r
    return np.clip((out - far) / soft, 0, 1) * np.clip((far - hollow) / (1.3 * soft) + (hollow <= 0), 0.10 * (1 - u), 1)


def wave(c, q, t, S, pal):
    """A ring of dots or of lines that opens behind the person. "fill": large dots that close over the whole picture."""
    d, kind = t - q["t"], q.get("kind", "dots")
    u = d / WAVES[kind]
    if not 0 <= u < 1 and not (kind == "fill" and u >= 1):
        return
    hw, hh, cx, cy = S["hw"], S["hh"], q.get("x", 0), q.get("y", 0)
    if kind == "fill":
        n = 60
        xs, ys = np.meshgrid(np.arange(-hw - n, hw + n, n), np.arange(-hh - n, hh + n, n))
        far = np.hypot(xs - cx, ys - cy) / math.hypot(hw + abs(cx), hh + abs(cy))
        r = n * 0.74 * np.clip((1.75 * u - far) / 0.62, 0, 1)
        path = skia.Path()
        for x, y, z in zip(xs.ravel(), ys.ravel(), r.ravel()):
            if z > 0.8:
                path.addCircle(float(x), float(y), float(z))
        c.drawPath(path, paint(wall(pal)))
        return
    reach, a, tint = 1.12 * math.hypot(hw, 0.72 * hh), 0.58 * (1 - max(0.0, u - 0.45) / 0.55) ** 1.2, _mix(pal["spark"], "#ffffff", 0.08)
    path = skia.Path()
    if kind == "dots":
        n = 19
        xs, ys = np.meshgrid(np.arange(-hw, hw + n, n), np.arange(-hh, hh + n, n))
        for x, y, v in zip(xs.ravel(), ys.ravel(), (0.46 * n * _field(xs, ys, cx, cy, u, reach) ** 0.7).ravel()):
            if v > 0.7:
                path.addCircle(float(x), float(y), float(v))
    else:
        n, step = 15, 36
        xs = np.arange(-hw - step, hw + 2 * step, step)
        for y in np.arange(-hh, hh + n, n):
            v = 0.40 * n * _field(xs, np.full_like(xs, y), cx, cy, u, reach)
            on = v > 0.35
            i = 0
            while i < len(xs):
                if not on[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(xs) and on[j + 1]:
                    j += 1
                if j > i:
                    top = [skia.Point(float(xs[m]), float(y - v[m])) for m in range(i, j + 1)]
                    path.addPoly([skia.Point(float(xs[i] - step), float(y)), *top, skia.Point(float(xs[j] + step), float(y)), *[skia.Point(p.x(), float(2 * y - p.y())) for p in reversed(top)]], True)
                i = j + 1
    c.drawPath(path, paint(tint, a))


def squares(c, q, t, pal):
    """A cluster of small squares on a grid that flickers for a moment, as if the picture were still being made."""
    d, long = t - q["t"], q.get("long", 0.55)
    if not 0 <= d < long:
        return
    n, r = (54, 72)[int(q.get("seed", 1)) % 2], np.random.default_rng(int(q.get("seed", 1)) * 977 + int(d * 15))
    keep = np.random.default_rng(int(q.get("seed", 1)))
    much = math.sin(math.pi * min(1, 0.12 + 0.88 * d / long)) ** 0.6
    x0, y0 = round(q["x"] / n) * n, round(q["y"] / n) * n
    for i in range(-2, 3):
        for j in range(-1, 2):
            home, now = keep.random(), r.random()
            if home * (1 + 0.18 * (abs(i) + abs(j))) > 0.62 or now > 0.85 * much:
                continue
            a = (1.0, 0.42, 0.22, 0.12)[int(r.integers(0, 4))]
            c.drawRect(rect(x0 + i * n, y0 + j * n, x0 + (i + 1) * n, y0 + (j + 1) * n), paint(pal["hot"] if home < 0.12 else pal["spark"], a))


def bar(c, q, t, pal):
    """A thick line that is there for a moment and is taken back to where the first word begins."""
    d = (t - q["t"]) * 30
    if -1.5 <= d < 8:
        w = q["w"] * k(max(d, 0), {0: 1.0, 2: 0.94, 4: 0.62, 6: 0.30, 8: 0.05})
        a, x = 1 - clamp((d - 5) / 3), q["x"]
        c.drawRoundRect(rect(min(x, x + q["way"] * w), q["y"] - 14, max(x, x + q["way"] * w), q["y"] + 14), 14, 14, paint(pal["hot"], a))


def _strip(points, widths):
    """A closed shape along a line whose thickness changes."""
    p = np.array(points, float)
    d = np.gradient(p, axis=0)
    m = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None] * np.array(widths)[:, None] / 2
    path = skia.Path()
    path.addPoly([skia.Point(float(x), float(y)) for x, y in [*(p + m), *(p - m)[::-1]]], True)
    return path


def ribbon(c, q, t, S, pal):
    """Two threads of light, wound round each other: up past the person, or across the picture."""
    d, long = t - q["t"], q.get("long", 0.62)
    if not 0 <= d < long:
        return
    u = d / long
    head, tail = 1.12 * P(u, 0, 0.80, "in_out_cubic"), 1.12 * P(u, 0.30, 0.70, "in_out_cubic")
    s = np.linspace(tail, max(head, tail + 0.01), 60)
    hw, hh = S["hw"], S["hh"]
    thin = np.sin(np.pi * np.linspace(0, 1, 60)) ** 0.7
    for lag, w, tint, phase in ((0, 13, pal["spark"], 0.0), (0.03, 7, "#ffffff", 1.0)):
        v = np.clip(s - lag, 0, 2)
        if q.get("way", "up") == "up":
            y = hh + 60 - v * (hh + 60 - q.get("top", -0.42 * hh))
            x = q.get("x", 0) + 78 * np.sin(5.0 * v + phase) * (1 - 0.3 * v)
        else:
            x = (-hw - 80 + v * (2 * hw + 160)) * q.get("go", 1)
            y = q.get("y", 0) + 105 * np.sin(6.0 * v + phase)
        path = _strip(np.stack([x, y], 1), np.maximum(w * thin, 0.6))
        if lag == 0:
            for a, soft in ((0.30, 70), (0.55, 24)):  # its light falls on whoever it passes
                c.drawPath(_strip(np.stack([x, y], 1), np.maximum(3.0 * w * thin, 0.6)) if soft > 30 else path, paint(tint, a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, soft)))
        c.drawPath(path, paint(tint))


# --- type ----------------------------------------------------------------------------------------------------

def _pair(q, pal):
    """(colour at the first letter, colour at the last)."""
    return {"white": ("#ffffff", "#ffffff"), "ink": (pal["ink"], pal["ink"]), "thin": (pal["deep"], _mix(pal["deep"], pal["hot"], 0.55)), "front": (_mix(pal["deep"], pal["hot"], 0.62), _mix(pal["hot"], "#ffffff", 0.10)), "ground": (pal["ground"], pal["ground"])}.get(q.get("tone"), (pal["deep"], pal["hot"]))


def _shade(x0, x1, cols, a=1.0, stops=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, 0), skia.Point(x1, 0)], [B.color(v, a) for v in cols], stops)


RISE = 0.27  # what one letter takes to come


def spread(text):
    """Seconds between the first letter of a word and its last."""
    return min(0.34, 0.052 * max(0, len(text) - 1))


def _moved(path, dx, dy):
    out = skia.Path(path)
    out.offset(dx, dy)
    return out


def _letters(c, path, box, d, wide, ltr, cols, ends, size, a, rim=False):
    """A word that is made from its first letter to its last. Every letter comes grey, soft and a little low, and turns into its colour.

    The work is done across the width of the word and not letter by letter, so joined Arabic letters never come apart.
    """
    x0, y0, x1, y1 = box
    tint = lambda g, al=1.0: skia.Paint(AntiAlias=True, Shader=_shade(*(ends if ltr else ends[::-1]), [_mix("#a7a196", v, g) for v in cols], al))
    if d >= wide + RISE:
        c.drawPath(path, tint(1.0, a))
        if rim and (g := clamp((d - wide - RISE) / 0.12)) > 0:  # a thin light edge above and a dark one below: letters with a little body
            for way, col, much in ((1, "#ffffff", 0.34), (-1, "#000000", 0.30)):
                c.save()
                c.clipPath(path, True)
                c.clipPath(_moved(path, -0.006 * size * way, 0.009 * size * way), skia.ClipOp.kDifference, True)
                c.drawRect(rect(x0 - 9, y0 - 9, x1 + 9, y1 + 9), paint(col, much * g * a))
                c.restore()
        return
    pad, levels = 0.5 * size, (0.0, 0.3, 0.55, 0.8, 1.0)
    whole = rect(x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    s = np.linspace(0, 1, 13)
    p = np.clip((d - s * wide) / RISE, 0, 1)
    p = 1 - (1 - p) ** 1.6
    c.saveLayer(whole, paint("#000000", a))
    for i, v in enumerate(levels):
        near = [abs(v - levels[j]) for j in (i - 1, i + 1) if 0 <= j < len(levels)]
        w = np.clip(1 - np.where(p < v, (v - p) / (near[0] if i else 1), (p - v) / (near[-1] if i + 1 < len(levels) else 1)), 0, 1)
        if v == 0 or w.max() <= 0:
            continue
        c.saveLayer(whole, skia.Paint(BlendMode=skia.BlendMode.kPlus))
        soft = 0.075 * size * (1 - v) ** 1.2
        c.save()
        c.translate(0, 0.11 * size * (1 - v))
        q = tint(v, v ** 1.4)
        if soft > 0.4:
            q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, soft))
        c.drawPath(path, q)
        c.restore()
        e = (x0, x1) if ltr else (x1, x0)
        mask = skia.GradientShader.MakeLinear([skia.Point(e[0], 0), skia.Point(e[1], 0)], [skia.Color4f(0, 0, 0, float(m)).toColor() for m in w], [float(m) for m in s])
        c.drawRect(whole, skia.Paint(Shader=mask, BlendMode=skia.BlendMode.kDstIn))
        c.restore()
    c.restore()


def number(q, t):
    """The text of a line: a price runs up to its amount and slows down."""
    if q.get("count") is None or t >= q["t"] + q["run"]:
        return q["text"]
    a, b = q["count"]
    v = a + (b - a) * P(t, q["t"], q["run"], "out_quint")
    return q["text"].replace(q["digits"], f"{int(v):,}" if "," in q["digits"] else str(int(v)))


def line(c, q, t, pal, a=1.0):
    """One line of type around its place."""
    end = q.get("end", 1e9)
    if t < q["t"] - 1e-6 or t > end + GONE or a <= 0:
        return
    out = clamp((t - end) / GONE)
    q = {**sized(q), "text": number(q, t)}
    text, size = q["text"], q["size"]
    L = cached(text, q["font"], size, None, "center")
    b, slant = L.bounds, q.get("slant", 0.0)
    c.save()
    hx, hy = q.get("to", (q["x"], q["y"]))
    z = 1 - 0.16 * out ** 1.3
    c.translate(hx, hy)
    c.scale(z, z)
    c.translate(q["x"] - hx, q["y"] - hy)
    if out > 0:
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(0.05 * size * out + 0.1, 0.05 * size * out + 0.1), Alphaf=1 - out ** 1.2))
    if q.get("tab"):  # a small word on a tab of colour
        v = spring(t - q["t"], 0.8, 0.34)
        w, h = (b[2] - b[0]) / 2 + 0.36 * size, 0.62 * size
        c.scale(max(0.01, v), max(0.01, v))
        c.drawRoundRect(rect(-w, -h, w, h), 0.26 * size, 0.26 * size, paint(pal["hot"]))
    if slant:
        c.skew(-slant, 0)
    c.translate(-(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
    cols, ts = _pair(q, pal), q.get("times") or [q["t"]]
    ltr = direction(text) == "ltr"
    for u in L.units:
        d = t - ts[min(u.word, len(ts) - 1)]
        if d <= 0 or u.ink.isEmpty():
            continue
        c.save()
        c.translate(u.x, u.y)
        word = text.split()[u.word]
        mine = direction(word) == "ltr"
        if q.get("still") or q.get("tab"):
            c.drawPath(u.path, paint("#ffffff" if q.get("tab") else cols[0], a * clamp(d / 0.10)))
        else:
            i = u.ink
            _letters(c, u.path, (i.left(), i.top(), i.right(), i.bottom()), d, spread(word), mine, cols, ((b[0] - u.x, b[2] - u.x) if ltr == mine else (b[2] - u.x, b[0] - u.x)), size, a, q.get("main") and not q.get("flat"))
        c.restore()
    if out > 0:
        c.restore()
    c.restore()


# --- things -----------------------------------------------------------------------------------------------------

def leaving(q, t):
    """0 while a thing stands, up to 1 when it has gone."""
    return clamp((t - q.get("end", 1e9)) / GONE)


def card(c, q, t, pal, image):
    """A picture on a rounded card that jumps out from where the person stands and comes to rest."""
    d = t - q["t"]
    if d <= 0 or t > q.get("end", 1e9) + GONE:
        return
    out, v = leaving(q, t), spring(d, 0.30, 0.46)
    w, h = q["w"], q["h"]
    x0, y0 = q.get("from", (q["x"], q["y"] + 60))
    x, y = x0 + (q["x"] - x0) * v, y0 + (q["y"] - y0) * v + 5 * math.sin(1.4 * d + q["x"])
    if q.get("line") and d < 0.5:  # a stroke is drawn first, and the card opens from it
        u = clamp(d / 0.5)
        s = np.linspace(P(u, 0.35, 0.65), max(P(u, 0, 0.5), P(u, 0.35, 0.65) + 0.01), 24)
        side = 1 if q["x"] >= 0 else -1
        c.drawPath(_strip(np.stack([x - side * (0.34 * w - 0.55 * w * s), y + 0.62 * h - 0.9 * h * s ** 1.5], 1), 13 * np.sin(np.pi * np.linspace(0, 1, 24)) + 0.5), paint(pal["spark"]))
        d -= 0.10
        if d <= 0:
            return
    a = clamp(d / 0.12) * (1 - out)
    with at(c, x, y, max(0.02, (0.30 + 0.70 * v) * (1 - 0.14 * out)), q.get("tilt", 0) + q.get("spin", -16) * (1 - v)):
        r = rect(-w / 2, -h / 2, w / 2, h / 2)
        soft = 16 * (1 - clamp(d / 0.16)) + 14 * out
        if soft > 0.5:
            c.saveLayer(r.makeOutset(80, 80), skia.Paint(Alphaf=a, ImageFilter=skia.ImageFilters.Blur(soft, soft)))
        else:
            c.saveLayer(r.makeOutset(80, 80), paint("#000000", a))
        c.drawRoundRect(r.makeOffset(0, 16), 34, 34, blurred("#2a1f12", 0.30, 20))
        c.drawRoundRect(r.makeOutset(5, 5), 39, 39, paint(q.get("rim") or pal["hot"]))
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(r, 34, 34), True)
        c.drawRect(r, paint(_mix(pal["ground"], "#ffffff", 0.6)))
        im = B.picture(q, image, {"night": pal["ink"]})
        if q.get("whole") or "body" in q:  # a product on its own is shown whole
            z = 0.84 * min(w / im.width(), h / im.height())
        else:
            z = max(w / im.width(), h / im.height()) * (1.10 - 0.06 * clamp(d / 3))
        slide = q.get("scroll", 0) * P(d, 0.7, 1.4, "in_out_cubic") * max(0.0, im.height() * z - h) / 2
        m = im.width() * z / 2, im.height() * z / 2
        put(c, im, rect(-m[0], -m[1] - slide, m[0], m[1] - slide))
        c.restore()
        c.restore()


def icon(c, name, col, back):
    """The signs of the world style and two of this one, in a box of 100 units around 0, 0."""
    if name == "search":
        c.drawCircle(-9, -11, 24, stroke(col, 1, 12))
        c.drawLine(9, 9, 31, 33, stroke(col, 1, 14))
    elif name == "home":
        p = skia.Path()
        p.addPoly([skia.Point(*v) for v in ((-40, 2), (0, -34), (40, 2), (28, 2), (28, 34), (9, 34), (9, 12), (-9, 12), (-9, 34), (-28, 34), (-28, 2))], True)
        c.drawPath(p, paint(col))
        c.drawPath(p, stroke(col, 1, 5))
    else:
        world.icon(c, name, col, back)


def tile(c, q, t, pal, image):
    """A small square with a sign on it, like the icon of an app."""
    d = t - q["t"]
    if d <= 0 or t > q.get("end", 1e9) + GONE:
        return
    out, v, s = leaving(q, t), spring(d, 1.0, 0.44), q.get("s", 170)
    with at(c, q["x"], q["y"] + 6 * math.sin(1.7 * d), max(0.02, v * (1 - 0.3 * out)), q.get("tilt", 8) - 40 * (1 - v)):
        r = rect(-s / 2, -s / 2, s / 2, s / 2)
        c.saveLayer(r.makeOutset(60, 60), paint("#000000", 1 - out))
        c.drawRoundRect(r.makeOffset(0, 12), 0.24 * s, 0.24 * s, blurred("#2a1f12", 0.32, 16))
        c.drawRoundRect(r.makeOutset(6, 6), 0.27 * s, 0.27 * s, paint("#ffffff"))
        if q.get("asset"):
            im = image(q["asset"])
            c.save()
            c.clipRRect(skia.RRect.MakeRectXY(r, 0.24 * s, 0.24 * s), True)
            z = 0.88 * s / max(im.width(), im.height())
            put(c, im, rect(-im.width() * z / 2, -im.height() * z / 2, im.width() * z / 2, im.height() * z / 2))
            c.restore()
        else:
            sh = skia.GradientShader.MakeLinear([skia.Point(-s / 2, -s / 2), skia.Point(s / 2, s / 2)], [B.color(_mix(pal["hot"], "#ffffff", 0.12)), B.color(_mix(pal["hot"], pal["deep"], 0.35))])
            c.drawRoundRect(r, 0.24 * s, 0.24 * s, skia.Paint(AntiAlias=True, Shader=sh))
            with at(c, 0, 0, s / 150):
                icon(c, q.get("icon", "chat"), "#ffffff", pal["hot"])
        c.restore()


def _flat(c, text, font, size, x, y, tint, a=1.0, right=None, left=None, width=None):
    """Plain text for things that are drawn: the screen of the phone. Kept inside its place."""
    if not text:
        return 0
    if width:
        size = min(size, B.fit_size(text, font, width, 999, 1.0, wrap=False))
    L = cached(text, font, size, None, "center")
    b = L.bounds
    x = right - b[2] if right is not None else left - b[0] if left is not None else x - (b[0] + b[2]) / 2
    for u in L.units:
        c.save()
        c.translate(x + u.x, y + u.y)
        c.drawPath(u.path, paint(tint, a))
        c.restore()
    return b[2] - b[0]


def _space(w, h, x, y, yaw, pitch, roll):
    """The matrix that lays a flat drawing of w by h into space around x, y."""
    a, b, g = (math.radians(v) for v in (yaw, pitch, roll))
    R = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]) @ np.array(
        [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])

    def f(px, py):
        v = R @ np.array([px, py, 0])
        s = 2300 / (2300 + v[2])
        return skia.Point(x + v[0] * s, y + v[1] * s)
    m, q = skia.Matrix(), [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    m.setPolyToPoly([skia.Point(*v) for v in q], [f(*v) for v in q])
    return m


PHONE = (560, 1190)


def rocket(c, pal, burn=0.0):
    """A sticker of a small rocket, about 200 units high, that points up."""
    body, dark = skia.Path(), "#241512"
    body.moveTo(0, -100)
    body.cubicTo(34, -72, 42, -20, 32, 42)
    body.lineTo(-32, 42)
    body.cubicTo(-42, -20, -34, -72, 0, -100)
    body.close()
    fins, flame, core = skia.Path(), skia.Path(), skia.Path()
    for w in (-1, 1):
        fins.moveTo(33 * w, 4)
        fins.cubicTo(62 * w, 14, 72 * w, 44, 70 * w, 78)
        fins.cubicTo(58 * w, 56, 44 * w, 46, 30 * w, 44)
        fins.close()
    for p, w, h in ((flame, 24, 66 + 10 * burn), (core, 12, 36 + 8 * burn)):
        p.moveTo(-w, 46)
        p.cubicTo(-w * 1.2, 46 + 0.5 * h, -0.3 * w, 46 + 0.7 * h, 0, 46 + h)
        p.cubicTo(0.3 * w, 46 + 0.7 * h, w * 1.2, 46 + 0.5 * h, w, 46)
        p.close()
    for p in (flame, fins, body):  # the white edge of a sticker
        c.drawPath(p, blurred("#2a1f12", 0.25, 8))
    for p in (flame, fins, body):
        c.drawPath(p, stroke("#ffffff", 1, 20))
    for p, tint in ((flame, "#f59a23"), (core, "#ffd34d"), (fins, pal["hot"]), (body, "#ffffff")):
        c.drawPath(p, paint(tint))
        c.drawPath(p, stroke(dark, 1, 4.5))
    c.save()
    c.clipPath(body, True)
    c.drawRect(rect(-60, -110, 60, -46), paint(pal["hot"]))
    c.drawLine(-60, -46, 60, -46, stroke(dark, 1, 4.5))
    c.restore()
    c.drawCircle(0, -8, 17, paint(pal["hot"]))
    c.drawCircle(0, -8, 17, stroke(dark, 1, 4.5))
    c.drawCircle(0, -8, 8, paint("#9fd9e8"))
    c.drawLine(0, 26, 0, 50, stroke(dark, 1, 4.5))


def phone(c, q, t, L, pal):
    """A phone of light: the name is typed into a search, its line climbs to the top, a chart grows, and the place is marked on a map."""
    d = t - q["t"]
    if d <= 0 or t > q.get("end", 1e9) + GONE:
        return
    (w, h), out, v = PHONE, leaving(q, t), spring(d, 0.25, 0.62)
    x, y = 0, (1 - v) * (h + 300)
    sway = clamp(d / max(q.get("end", t + 1) - q["t"], 1.0))
    c.saveLayer(None, skia.Paint(Alphaf=1 - out, **({"ImageFilter": skia.ImageFilters.Blur(16 * out, 16 * out)} if out > 0 else {})))
    c.translate(q.get("x", 0), q["y"])
    c.scale(q.get("s", 1.0), q.get("s", 1.0))
    c.concat(_space(w, h, x, y, 24 * (1 - v) + 13 - 26 * P(sway, 0, 1, "in_out_cubic"), 9 * (1 - v) + 3, 7 * (1 - v) + 2.2 - 4.4 * sway))
    r, rad, F, thin = rect(-w / 2, -h / 2, w / 2, h / 2), 0.165 * w, L["font"], L["small"]
    paper, grey = _mix(pal["ground"], "#ffffff", 0.45), _mix(pal["ground"], pal["ink"], 0.035)
    line_ = _mix(pal["ground"], pal["ink"], 0.12)
    c.drawRoundRect(r.makeOffset(10, 30), rad, rad, blurred("#2a1f12", 0.20, 34))
    c.drawRoundRect(r.makeOutset(4, 4), rad + 4, rad + 4, blurred(pal["hot"], 0.62, 20))
    c.drawRoundRect(r, rad, rad, paint(paper))
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(r, rad, rad), True)
    glow = stroke(pal["hot"], 0.55, 30)
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    c.drawRoundRect(r.makeInset(8, 8), rad - 8, rad - 8, glow)  # the light of the tube falls inwards too
    c.restore()
    for at_, a, thick in ((4, 0.75, 20), (4, 1.0, 9)):
        c.drawRoundRect(r.makeInset(at_, at_), rad - at_, rad - at_, stroke(_mix(pal["hot"], "#ffffff", 0.45) if thick > 10 else _mix(pal["hot"], "#ffffff", 0.88), a, thick))
    top = -h / 2
    c.drawRoundRect(rect(-54, top + 40, 54, top + 70), 15, 15, paint(pal["hot"]))
    rtl = q.get("rtl", True)
    side = 1 if rtl else -1  # where a line of the list begins
    inside = w / 2 - 44
    shown = clamp(d / 0.15)

    def sign(size):
        sh = skia.GradientShader.MakeLinear([skia.Point(-size, -size), skia.Point(size, size)], [B.color(_mix(pal["hot"], "#ffffff", 0.18)), B.color(_mix(pal["hot"], pal["deep"], 0.35))])
        c.drawRoundRect(rect(-size, -size, size, size), 0.34 * size, 0.34 * size, skia.Paint(AntiAlias=True, Shader=sh))

    # the search
    y0 = top + 100
    c.drawRoundRect(rect(-inside, y0, inside, y0 + 84), 32, 32, paint(line_, 0.6))
    with at(c, side * (inside - 44), y0 + 42, 1):
        sign(27)
        with at(c, 0, 0, 0.55):
            icon(c, "search", "#ffffff", pal["hot"])
    text, wait = q.get("type", ""), q.get("wait", 0.35)
    n = int(clamp((d - wait) / max(0.05 * len(text), 0.3)) * len(text) + 1e-6)
    edge = dict(right=inside - 88) if rtl else dict(left=-inside + 88)
    wide = _flat(c, text[:n].rstrip(), thin, 42, 0, y0 + 42, pal["ink"], width=2 * inside - 130, **edge)
    if d < wait + 0.05 * len(text) + 0.9 and int(d * 5) % 2 == 0:
        x_ = side * (inside - 88) - (side * (wide + 10) if n else 0)
        c.drawLine(x_, y0 + 22, x_, y0 + 62, stroke(pal["hot"], 1, 4))

    # the list, and the line that climbs over it to the top
    row0, high = y0 + 98, 84
    climb = P(d, q.get("climb", 1.0), 0.42, "in_out_cubic")
    found = clamp((d - wait - 0.05 * len(text)) / 0.2)
    for i in range(3):
        y_ = row0 + high * (i + 0.5) + 104 * climb
        c.drawRoundRect(rect(-inside, y_ - 36, inside, y_ + 36), 14, 14, paint(grey, shown))
        c.drawCircle(side * (inside - 26), y_, 21, paint(line_, shown))
        for w_, dy, a in ((196, -12, 1), (124, 10, 0.6)):
            x1 = side * (inside - 64)
            c.drawRoundRect(rect(min(x1, x1 - side * w_), y_ + dy - 6, max(x1, x1 - side * w_), y_ + dy + 6), 6, 6, paint(line_, shown * a))

    # the chart: one bar after the other, and the line over them
    c0, c1 = row0 + 3 * high + 114, row0 + 3 * high + 350
    c.drawRoundRect(rect(-inside, c0, inside, c1), 20, 20, paint(grey, shown))
    grow, bars, tops = q.get("climb", 1.0) + 0.20, (0.24, 0.33, 0.45, 0.42, 0.60, 0.76, 0.97), []
    step = (2 * inside - 34) / len(bars)
    way = 1  # up is to the right in every language
    for i, v_ in enumerate(bars):
        e = P(d, grow + 0.09 * i, 0.34, "out_back")
        x_, y_ = way * (-inside + 17 + step * (i + 0.5)), c1 - 20 - (c1 - c0 - 48) * v_
        tops.append((x_, y_ - 20))
        if e > 0:
            y_ = c1 - 20 - (c1 - 20 - y_) * e
            sh = skia.GradientShader.MakeLinear([skia.Point(0, y_), skia.Point(0, c1 - 20)], [B.color(_mix(pal["hot"], "#ffffff", 0.10)), B.color(_mix(pal["hot"], "#ffffff", 0.66))])
            c.drawRoundRect(rect(x_ - 0.31 * step, y_, x_ + 0.31 * step, c1 - 20), 11, 11, skia.Paint(AntiAlias=True, Shader=sh))
    if d > grow + 0.15:
        p, cut = skia.Path(), skia.Path()
        p.moveTo(*tops[0])
        for a_, b_ in zip(tops, tops[1:]):
            m_ = (a_[0] + b_[0]) / 2
            p.cubicTo(m_, a_[1], m_, b_[1], *b_)
        m_ = skia.PathMeasure(p, False)
        m_.getSegment(0, m_.getLength() * P(d, grow + 0.15, 0.75, "in_out_cubic"), cut, True)
        c.drawPath(cut, stroke(pal["deep"], 1, 7))

    # the map
    m = rect(-inside, c1 + 22, inside, h / 2 - 104)
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(m, 26, 26), True)
    a = clamp(d / 0.2)
    c.drawRect(m, paint(line_, 0.75 * a))
    with at(c, m.centerX(), m.centerY(), 1.0 + 0.08 * clamp(d / 4), 8):
        for pts, tint in ((((-320, 10), (-150, -8), (-60, 60), (-60, 200), (-320, 200)), "#d5e6cf"), (((110, -200), (320, -200), (320, -20), (170, -50)), "#c3dcea")):
            c.drawPath(skia.Path().addPoly([skia.Point(*v_) for v_ in pts], True), paint(tint, a))
        for x_, y_, x2, y2 in ((-400, -95, 400, -118), (-400, -30, 400, -10), (-400, 92, 400, 70), (-140, -300, -40, 300), (70, -300, 34, 300), (140, -60, 200, 300)):
            c.drawLine(x_, y_, x2, y2, stroke(paper, a, 15))
    c.restore()
    if q.get("pin") is not None:
        e, px, py = d - q["pin"], 0, m.centerY() + 46
        if e > 0.16:
            for lag in (0.0, 0.35, 0.7):
                u = ((e - 0.16 - lag) % 1.15) / 1.15 if e > 0.16 + lag else -1
                if u > 0:
                    with at(c, px, py):
                        c.scale(1, 0.58)
                        c.drawCircle(0, 0, 110 * u, stroke(pal["hot"], 0.8 * (1 - u), 6))
        if e > 0:
            with at(c, px, py - 520 * (1 - P(e, 0, 0.18, "in_cubic")) - 26 * math.sin(math.pi * clamp((e - 0.18) / 0.16))):
                pin(c, pal["hot"], 0.98)

    # the line that is found lies over the edges of the phone
    if q.get("row") and found > 0:
        y_ = row0 + high * 2.5 * (1 - climb) + 46 * climb
        z = 1 + 0.055 * math.sin(math.pi * clamp((d - q.get("climb", 1.0)) / 0.42)) + 0.05 * climb
        with at(c, 0, y_, z):
            b = rect(-w / 2 + 16, -46, w / 2 - 16, 46)
            c.drawRoundRect(b.makeOffset(0, 10), 20, 20, blurred("#2a1f12", 0.26 * found, 12))
            c.drawRoundRect(b.makeOutset(3, 3), 23, 23, paint("#ffffff", found))
            c.drawRoundRect(b, 20, 20, stroke(pal["hot"], found, 4))
            e_ = w / 2 - 16
            with at(c, side * (e_ - 48), 0, 1):
                c.drawCircle(0, 0, 32, paint(pal["hot"], found))
                with at(c, 0, 0, 0.48):
                    icon(c, q.get("icon", "home"), "#ffffff", pal["hot"])
            title, sub = q["row"]
            e = dict(right=e_ - 96) if rtl else dict(left=-e_ + 96)
            _flat(c, title, F, 36, 0, -15 if sub else 0, pal["ink"], found, width=2 * e_ - 190, **e)
            _flat(c, sub, L.get("plain", F), 25, 0, 23, "#3f8f6d", found, width=2 * e_ - 190, **e)
            with at(c, -side * (e_ - 40), 0, 1):
                c.drawRoundRect(rect(-26, -30, 26, 30), 12, 12, paint(pal["hot"], 0.10 * found))
                up = -4 * climb
                p = skia.Path()
                p.moveTo(-13, up)
                p.lineTo(0, -14 + up)
                p.lineTo(13, up)
                p.moveTo(0, -13 + up)
                p.lineTo(0, 16 + up)
                c.drawPath(p, stroke(pal["hot"], found, 6))
    if q.get("rocket", True):  # it climbs with the line and stays beside the chart
        e = P(d, q.get("climb", 1.0) - 0.05, 0.75, "out_cubic")
        if e > 0:
            with at(c, side * (w / 2 - 4) + 14 * math.sin(2.2 * d) * (1 - e), 900 * (1 - e) + c0 - 20 + 7 * math.sin(3.1 * d), 1.02, 3 * math.sin(2.3 * d)):
                rocket(c, pal, math.sin(26 * d))
    c.restore()


# --- the person ---------------------------------------------------------------------------------------------------

def pose(L, t):
    """(x, size) of the person at t: keys [second a move starts, x, size, seconds it takes]."""
    keys = L["pose"]
    x, z = keys[0][1:3]
    for a, x1, z1, long in keys[1:]:
        e = P(t, a, long, "in_out_cubic") if long else float(t >= a)
        x, z = x + (x1 - x) * e, z + (z1 - z) * e
    return x, z


def on_set(L, t): return any(a <= t < b for a, b in L.get("show", [[0, 1e9]]))


def _swap(L, t):
    """(how much larger, how soft) a person is who has just come."""
    d = min((t - s for s in L.get("swaps", []) if 0 <= t - s < SWAP), default=None)
    if d is None:
        return 1.0, 0.0
    f = 30 * d
    return k(f, {0: 1.40, 1: 1.33, 2: 1.25, 4: 1.12, 6: 1.05, 9: 1.01, 11: 1.0}), k(f, {0: 20, 1: 12, 2: 6, 3: 2, 4: 0, 11: 0})


def _stand(L, t, S, r):
    """The person's rectangle at t, from the one they have at rest."""
    x, z = pose(L, t)
    big, soft = _swap(L, t)
    z *= big
    full, table = L["who"]["full"], L["who"].get("desk")
    ax, ay = (r[0] + r[2]) / 2, r[3] + table["h"] if table else r[3] if full else S["hh"]
    out = [ax + (r[0] - ax) * z + x, ay + (r[1] - ay) * z, ax + (r[2] - ax) * z + x, ay + (r[3] - ay) * z]
    if not (full or table):  # the end of the picture stays outside the frame
        d = max(0.0, S["hh"] + 6 - out[3])
        out[1], out[3] = out[1] + d, out[3] + d
    return out, soft


def person_at(L, size, t, source):
    """Where the part of the footage named by "box" lies at t, or None while nobody is on the set."""
    if L["kind"] != "film" or not L.get("who") or source not in L["who"]["rect"] or not on_set(L, t):
        return None
    return _stand(L, t, stage(*size), L["who"]["rect"][source])[0]


def _round_off(alpha):
    """An arm that the edge of the footage, or something that stands before it, cuts off along a straight line gets a round end instead."""
    a = alpha.astype(np.float32) / (255 if alpha.dtype == np.uint8 else 1)
    H_, W = a.shape
    for side in (0, 1):
        q = a[:, ::-1] if side else a
        body = q > 0.5
        rows = np.where(body.any(1))[0]
        if len(rows) < 0.05 * H_:
            continue
        first = body.argmax(1)
        near = np.sort(first[rows])[:max(3, len(rows) // 50)].max()
        on = rows[np.abs(first[rows] - near) <= 1 + (near < 3)]  # rows that begin right at one line
        if not len(on):
            continue
        part = max(np.split(on, np.where(np.diff(on) > 4)[0] + 1), key=len)
        long = part[-1] - part[0] + 1
        much = clamp((long - 0.022 * H_) / (0.02 * H_))  # no arm is straight for that long
        if near >= 3 and long >= 8:  # away from the edge of the footage a wide curve may seem straight: its ends lie further in than its middle
            line = first[part[0]:part[-1] + 1].astype(np.float32)
            quarter = long // 4
            much *= clamp(1.4 - 4 * (np.r_[line[:quarter], line[-quarter:]].mean() - line[quarter:-quarter].mean()))
        if not much:
            continue
        half, mid = long / 2, (part[-1] + part[0]) / 2
        v = np.abs(np.arange(H_) - mid) / half  # it runs on a little above and below, to meet the natural outline without a step
        deep = min(0.075 * long, 0.016 * W) * much * np.where(v < 1.6, np.minimum(v, 1.0) ** 2.2, 0)
        q *= np.clip((np.arange(W)[None] - (near + deep[:, None])) / 1.6 + 0.5, 0, 1)
    return a


def person(L, px, unit, size):
    """The cut-out of one frame of footage, from (source, picture, matte)."""
    source, rgb, alpha = px
    if rgb is None or alpha is None or L["kind"] != "film" or not L.get("who") or source not in L["box"]:
        return None
    r = L["who"]["rect"][source]
    if L["who"].get("desk"):
        alpha = _round_off(alpha)
    got = B.person({"kind": "jump", "figure": "person", "fine": bool(L["who"].get("desk") or L["who"].get("fine")), "box": L["box"], "ratio": (r[2] - r[0]) / (r[3] - r[1]), "edges": (False, False)}, px, unit, size)
    return got and {**got, "source": source}


# --- one frame -------------------------------------------------------------------------------------------------------

def desk(c, x, y, z, D, pal):
    """A round studio desk whose upper edge runs through x, y, with its shadow on the ground."""
    w, h, wood = D["w"], D["h"], _mix(pal["ground"], "#cbb79c", 0.42)
    c.save()
    c.translate(x, y)
    c.scale(z, z)
    c.drawOval(rect(-0.60 * w, h - 34, 0.60 * w, h + 50), blurred("#2a1f12", 0.16, 34))
    c.drawOval(rect(-0.51 * w, h - 16, 0.51 * w, h + 20), blurred("#1b130b", 0.38, 11))
    b, ribs = rect(-w / 2, 20, w / 2, h), 34
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(rect(-w / 2, -30, w / 2, h), 24, 24), True)
    c.drawRect(b, paint(wood))
    turn = np.linspace(-math.pi / 2 * 0.90, math.pi / 2 * 0.90, ribs + 1)
    xs = np.sin(turn) / math.sin(turn[-1]) * w / 2  # slats round a curved front: narrower towards its sides
    for a, e in zip(xs, xs[1:]):
        c.drawRect(rect(a, 20, e + 0.5, h), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(float(a), 0), skia.Point(float(e), 0)], [B.color(_mix(wood, "#3b2a18", 0.44)), B.color(_mix(wood, "#ffffff", 0.20)), B.color(_mix(wood, "#ffffff", 0.06)), B.color(_mix(wood, "#3b2a18", 0.34))], [0, 0.32, 0.70, 1])))
    side = [B.color("#2a1a0c", 0.52), B.color("#2a1a0c", 0.10), B.color("#ffffff", 0.14), B.color("#2a1a0c", 0.08), B.color("#2a1a0c", 0.50)]
    c.drawRect(b, skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(-w / 2, 0), skia.Point(w / 2, 0)], side, [0, 0.22, 0.42, 0.72, 1])))
    c.drawRect(rect(-w / 2, 20, w / 2, 62), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 20), skia.Point(0, 62)], [B.color("#22150a", 0.50), B.color("#22150a", 0)])))
    c.drawRect(rect(-w / 2, h - 90, w / 2, h), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, h - 90), skia.Point(0, h)], [B.color("#22150a", 0), B.color("#22150a", 0.26)])))
    c.restore()
    top, stone = rect(-w / 2 - 18, -14, w / 2 + 18, 24), _mix(pal["ground"], "#ffffff", 0.70)
    c.drawRoundRect(top, 17, 17, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -14), skia.Point(0, 24)], [B.color(stone), B.color(_mix(stone, "#8d7f68", 0.16)), B.color(_mix(stone, "#6f6250", 0.42))], [0, 0.45, 1])))
    c.drawLine(-w / 2, -11.5, w / 2, -11.5, stroke("#ffffff", 0.9, 3))
    c.restore()


def _figure(c, L, t, S, who):
    """The person and what they stand on. Nothing lies around the outline: only the ground carries a shadow."""
    if not (who and "cut" in who and on_set(L, t)):
        return
    r, soft = _stand(L, t, S, L["who"]["rect"][who["source"]])
    r, D = rect(*r), L["who"].get("desk")
    cut = any(not q[3] and abs(q[0] - t) <= 1 / 60 for q in L["pose"])  # a change of place in one cut is no movement
    go = 0 if cut else abs(pose(L, t + 1 / 60)[0] - pose(L, t - 1 / 60)[0])
    if soft or go > 8:
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(max(soft, 0.42 * go) + 0.01, soft + 0.01)))
    if L["who"]["full"]:
        w = r.width()
        c.drawOval(rect(r.centerX() - 0.46 * w, r.bottom() - 0.05 * w, r.centerX() + 0.46 * w, r.bottom() + 0.05 * w), blurred("#2a1f12", 0.30, 22))
    put(c, who["cut"], r)
    if D:
        z = r.width() / (L["who"]["rect"][who["source"]][2] - L["who"]["rect"][who["source"]][0])
        desk(c, r.centerX() + D["x"] * z, r.bottom(), z, D, pal=L["colors"])
    if soft or go > 8:
        c.restore()


def _film(c, L, t, S, who, image, words):
    pal = L["colors"]
    ground(c, S, pal)
    for q in L.get("waves", []):
        if q.get("kind") != "fill":
            wave(c, q, t, S, pal)
    for q in L.get("cards", []):
        if not q.get("front"):
            card(c, q, t, pal, image)
    for q in L.get("squares", []):
        squares(c, q, t, pal)
    if words:
        for q in L["words"]:
            if q.get("behind"):
                line(c, q, t, pal)
    for q in L.get("bars", []):
        bar(c, q, t, pal)
    _figure(c, L, t, S, who)
    for q in L.get("cards", []):
        if q.get("front"):
            card(c, q, t, pal, image)
    for q in L.get("phones", []):
        phone(c, q, t, L, pal)
    for q in L.get("tiles", []):
        tile(c, q, t, pal, image)
    if words:
        for q in L["words"]:
            if not q.get("behind"):
                line(c, q, t, pal)
    for q in L.get("ribbons", []):
        ribbon(c, q, t, S, pal)
    for q in L.get("waves", []):
        if q.get("kind") == "fill":
            wave(c, q, t, S, pal)


GREEN = "#43c52f"


def _end(c, L, t, S, image, words):
    """The offer: a card flies up, the logo turns into its place, what is in it is ticked off, and the price runs up."""
    pal, hw, hh = L["colors"], S["hw"], S["hh"]
    base = wall(pal)
    c.drawPaint(paint(base))
    q = 0.4 * math.sin(0.8 * t)
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0.5 * hw * q, -1.0 * hh), 1.0 * hh, [B.color(_mix(base, "#ffffff", 0.10)), B.color(_mix(base, "#ffffff", 0))])))
    C = L["card"]
    w, h, y = C["w"], C["h"], C["y"]
    v = spring(t - 0.02, 0.35, 0.62)
    dy, turn = (1 - v) * (2 * hh - 100), -6 * (1 - v)
    c.save()
    c.translate(0, y + dy)
    c.rotate(turn)
    r = rect(-w / 2, -h / 2, w / 2, h / 2)
    rad = C.get("r", 96)
    c.drawRoundRect(r.makeOffset(12, 22), rad, rad, blurred("#3a0503", 0.55, 24))
    c.drawRoundRect(r, rad, rad, paint("#fdfdfd"))
    for i in L.get("items", []):  # a tick that is drawn
        d = t - i["t"]
        if d > 0:
            p, x, y_, z = skia.Path(), i["x"], i["y"] - y, i.get("s", 1.0)
            p.moveTo(x - 17 * z, y_ + 1 * z)
            p.lineTo(x - 5 * z, y_ + 14 * z)
            p.lineTo(x + 19 * z, y_ - 15 * z)
            m, out = skia.PathMeasure(p, False), skia.Path()
            m.getSegment(0, m.getLength() * P(d, 0, 0.22), out, True)
            c.drawPath(out, stroke(GREEN, 1, 9 * z))
    if L.get("rule") and t > L["rule"]["t"]:
        g = P(t, L["rule"]["t"], 0.3)
        c.drawLine(-0.465 * w * g, L["rule"]["y"] - y, 0.465 * w * g, L["rule"]["y"] - y, stroke("#0b0909", 1, 6))
    if b := L.get("button"):
        e = spring(t - b["t"], 0.8, 0.40)
        if e > 0:
            press = 0.05 * math.sin(math.pi * clamp((t - b["press"]) / 0.22)) if b.get("press") else 0
            with at(c, 0, b["y"] - y, max(0.02, e) * (1 - press)):
                q = rect(-b["w"] / 2, -b["h"] / 2, b["w"] / 2, b["h"] / 2)
                c.drawRoundRect(q, b["h"] / 2, b["h"] / 2, paint("#060505"))
                for at_ in b.get("shine", []):
                    u = (t - at_) / 0.45
                    if 0 < u < 1:
                        c.save()
                        c.clipRRect(skia.RRect.MakeRectXY(q, b["h"] / 2, b["h"] / 2), True)
                        x = -b["w"] / 2 - 60 + (b["w"] + 120) * u
                        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(x - 60, 0), skia.Point(x + 60, 30)], [B.color("#ffffff", 0), B.color("#ffffff", 0.45), B.color("#ffffff", 0)])))
                        c.restore()
    c.restore()
    if m := L.get("mark"):  # the logo on the card's upper edge
        e = spring(t - m["t"], 0.7, 0.55)
        if e > 0:
            with at(c, 0, m["y"], max(0.02, e), -200 * (1 - e)):
                R = m["r"]
                c.drawCircle(0, 8, R, blurred("#000000", 0.35, 14))
                c.drawCircle(0, 0, R, paint(_mix(pal["ground"], "#ffffff", 0.3)))
                c.drawCircle(0, 0, R - 3, paint(m.get("tint") or "#0d0b0b"))
                if m.get("asset"):
                    im = image(m["asset"])
                    z = 1.36 * R / math.hypot(im.width(), im.height()) * 1.25
                    put(c, im, rect(-im.width() * z / 2, -im.height() * z / 2, im.width() * z / 2, im.height() * z / 2))
                elif words:
                    _flat(c, m.get("text", ""), L["font"], 0.9 * R, 0, 0, "#ffffff", width=1.45 * R)
    if b := L.get("bar"):  # how to reach them
        e = P(t, b["t"], 0.45, "out_back") if t > b["t"] else 0
        if e > 0:
            with at(c, 0, b["y"] + 150 * (1 - e)):
                q = rect(-b["w"] / 2, -b["h"] / 2, b["w"] / 2, b["h"] / 2)
                a = clamp((t - b["t"]) / 0.15)
                rad, way = 0.36 * b["h"], 1 if b["icon_x"] > 0 else -1
                c.drawRoundRect(q, rad, rad, paint("#ffffff", 0.10 * a))
                glow = stroke("#ffffff", 0.35 * a, 12)
                glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
                c.drawRoundRect(q, rad, rad, glow)
                c.drawRoundRect(q, rad, rad, stroke(_mix(pal["ground"], "#ffffff", 0.3), 0.85 * a, 4))
                s_ = 0.64 * b["h"] / 2
                with at(c, b["icon_x"], 0, 1):
                    c.drawRoundRect(rect(-s_, -s_, s_, s_), 0.42 * s_, 0.42 * s_, paint("#ffffff", 0.16 * a))
                    with at(c, 0, 0, 1.15 * s_ / 50):
                        icon(c, b.get("icon", "chat"), "#4be36a", base)
                with at(c, -way * (b["w"] / 2 - 0.44 * b["h"]), 0, 1):
                    c.drawCircle(0, 0, 0.18 * b["h"], stroke("#ffffff", 0.95 * a, 3.5))
                    e_ = 0.065 * b["h"]
                    c.drawLine(way * e_, -e_, -way * e_, e_, stroke("#ffffff", a, 3.5))
                    c.drawLine(-way * e_, e_, -way * e_, -0.6 * e_, stroke("#ffffff", a, 3.5))
                    c.drawLine(-way * e_, e_, way * 0.6 * e_, e_, stroke("#ffffff", a, 3.5))
    if words:
        for q in L["words"]:
            if q.get("part") == "button":
                e = spring(t - L["button"]["t"], 0.8, 0.40)
                if e > 0:
                    with at(c, q["x"], q["y"], max(0.02, e), 0, q["x"], q["y"]):
                        line(c, q, t, pal)
            else:
                line(c, q, t, pal)


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of the layer at t seconds from its start."""
    S = stage(*size)
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    z = S["zoom"] * unit
    c.translate(w / 2, h / 2)
    c.scale(z, z)
    if L["kind"] == "end":
        _end(c, L, t, S, image, words)
    else:
        flash = next((t - q for q in L.get("flashes", []) if 0 <= t - q < FLASH), None)
        if flash is not None:  # the whole picture turns into its negative and jumps nearer
            g = k(30 * flash, {0: 0.84, 1: 0.90, 2: 0.95, 3: 0.985, 4: 1.0, 5: 1.0})
            c.translate(0, 60 * (1 - g))
            c.scale(g, g)
        _film(c, L, t, S, who, image, words)
        if flash is not None:
            px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
            f = int(30 * flash + 1e-3)
            g = np.array([int(L["colors"]["ground"][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            mix = (1.0, 1.0, 1.0, 1.0, 0.50)[min(f, 4)]
            px = (np.clip((g * 0.985 - px) * 1.25, 0, 255) * mix + px * (1 - mix)).astype(np.uint8)
            if f < 2:
                px = cv2.GaussianBlur(px, (0, 0), (5, 2)[f] * unit + 0.1)
            return np.ascontiguousarray(px)
    return np.ascontiguousarray(surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3])


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words).astype(np.float32) / 255


def person_box(L, size): return None  # the person moves: see person_at
def needs_before(L, t): return False
def needs_matte(L): return L["kind"] == "film" and bool(L.get("who"))
def moving(q): return False
def word_at(L, q, t, size): return word_box(q)


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
    if L["kind"] == "end":
        return out + ([] if L.get("card") else ["needs a card"])
    if not L.get("pose"):
        out.append("needs a pose")
    for name, need in (("cards", ("t", "x", "y", "w", "h")), ("tiles", ("t", "x", "y")), ("phones", ("t", "y")), ("waves", ("t",)), ("ribbons", ("t",)), ("bars", ("t", "x", "y", "w", "way")), ("squares", ("t", "x", "y"))):
        for i, q in enumerate(L.get(name, [])):
            if miss := [a for a in need if a not in q]:
                out.append(f"{name}.{i} has no {', '.join(miss)}")
            if name == "cards" and "asset" not in q and "body" not in q:
                out.append(f"cards.{i} needs an asset or a body")
            if name == "waves" and q.get("kind", "dots") not in WAVES:
                out.append(f"waves.{i}: unknown kind '{q['kind']}' (use {', '.join(WAVES)})")
            if name in ("tiles", "phones") and q.get("icon", "chat") not in ICONS:
                out.append(f"{name}.{i}: unknown icon '{q['icon']}' (use {', '.join(ICONS)})")
    if needs_matte(L) and not L.get("box"):
        out.append("does not say which part of the footage to show (box)")
    return out


def assets(L):
    return [q["asset"] for name in ("cards", "tiles") for q in L.get(name, []) if "asset" in q] + ([L["mark"]["asset"]] if (L.get("mark") or {}).get("asset") else [])
