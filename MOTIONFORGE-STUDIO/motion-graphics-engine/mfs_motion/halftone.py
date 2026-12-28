"""The scenes of the halftone style: the speaker on a clean, light set, and everything that is said is built around them.

The film is one timeline layer of type "halftone" and kind "film", so words, cards and light can cross from one sentence into the next;
the offer at the end is a second layer of kind "end". Units are those of the brand motion style: positions from the middle of the picture,
1080 units on its short side. Times are seconds from the start of the layer.

From back to front: the set, rings of dots and lines, cards and words that stand behind the person, the person, things in front, light.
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
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0, -0.05 * S["hh"]), r, [B.color(_mix(pal["ground"], "#ffffff", 0.42)), B.color(pal["ground"]), B.color(_mix(pal["ground"], "#6b6048", 0.13))], [0, 0.55, 1])))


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
        n = 78
        xs, ys = np.meshgrid(np.arange(-hw - n, hw + n, n), np.arange(-hh - n, hh + n, n))
        far = np.hypot(xs - cx, ys - cy) / math.hypot(hw + abs(cx), hh + abs(cy))
        r = n * 0.74 * np.clip((1.75 * u - far) / 0.62, 0, 1)
        path = skia.Path()
        for x, y, z in zip(xs.ravel(), ys.ravel(), r.ravel()):
            if z > 0.8:
                path.addCircle(float(x), float(y), float(z))
        c.drawPath(path, paint(pal["hot"]))
        return
    reach, a, tint = 1.12 * math.hypot(hw, 0.72 * hh), 0.62 * (1 - max(0.0, u - 0.45) / 0.55) ** 1.2, _mix(pal["spark"], "#ffffff", 0.08)
    path = skia.Path()
    if kind == "dots":
        n = 26
        xs, ys = np.meshgrid(np.arange(-hw, hw + n, n), np.arange(-hh, hh + n, n))
        for x, y, v in zip(xs.ravel(), ys.ravel(), (0.52 * n * _field(xs, ys, cx, cy, u, reach) ** 0.7).ravel()):
            if v > 0.9:
                path.addCircle(float(x), float(y), float(v))
    else:
        n, step = 17, 36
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
    n, r = 50, np.random.default_rng(int(q.get("seed", 1)) * 977 + int(d * 15))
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
    for lag, w, tint, phase in ((0, 15, pal["spark"], 0.0), (0.03, 7, "#ffffff" if pal["spark"] == pal["hot"] else pal["hot"], 1.0)):
        v = np.clip(s - lag, 0, 2)
        if q.get("way", "up") == "up":
            y = hh + 60 - v * (hh + 60 - q.get("top", -0.42 * hh))
            x = q.get("x", 0) + 78 * np.sin(5.0 * v + phase) * (1 - 0.3 * v)
        else:
            x = (-hw - 80 + v * (2 * hw + 160)) * q.get("go", 1)
            y = q.get("y", 0) + 105 * np.sin(6.0 * v + phase)
        path = _strip(np.stack([x, y], 1), np.maximum(w * thin, 0.6))
        if lag == 0:
            c.drawPath(path, paint(tint, 0.55, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26)))
        c.drawPath(path, paint(tint))


# --- type ----------------------------------------------------------------------------------------------------

def _pair(q, pal):
    """(colour at the first letter, colour at the last)."""
    return {"white": ("#ffffff", "#ffffff"), "ink": (pal["ink"], pal["ink"]), "thin": (pal["deep"], _mix(pal["deep"], pal["hot"], 0.55)), "ground": (pal["ground"], pal["ground"])}.get(q.get("tone"), (pal["deep"], pal["hot"]))


def _shade(x0, x1, cols, a=1.0, stops=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, 0), skia.Point(x1, 0)], [B.color(v, a) for v in cols], stops)


RISE = 0.27  # what one letter takes to come


def spread(text):
    """Seconds between the first letter of a word and its last."""
    return min(0.34, 0.052 * max(0, len(text) - 1))


def _letters(c, path, box, d, wide, ltr, cols, ends, size, a):
    """A word that is made from its first letter to its last. Every letter comes grey, soft and a little low, and turns into its colour.

    The work is done across the width of the word and not letter by letter, so joined Arabic letters never come apart.
    """
    x0, y0, x1, y1 = box
    tint = lambda g, al=1.0: skia.Paint(AntiAlias=True, Shader=_shade(*(ends if ltr else ends[::-1]), [_mix("#a7a196", v, g) for v in cols], al))
    if d >= wide + RISE:
        c.drawPath(path, tint(1.0, a))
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
        w, h = (b[2] - b[0]) / 2 + 0.42 * size, 0.72 * size
        c.scale(max(0.01, v), max(0.01, v))
        c.drawRoundRect(rect(-w, -h, w, h), 0.34 * size, 0.34 * size, paint(pal["hot"]))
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
            _letters(c, u.path, (i.left(), i.top(), i.right(), i.bottom()), d, spread(word), mine, cols, ((b[0] - u.x, b[2] - u.x) if ltr == mine else (b[2] - u.x, b[0] - u.x)), size, a)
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
        c.drawRoundRect(r.makeOutset(6, 6), 40, 40, paint(q.get("rim") or pal["hot"]))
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
                world.icon(c, q.get("icon", "chat"), "#ffffff", pal["hot"])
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


def phone(c, q, t, L, pal):
    """A phone of light: the name is typed into a search, its line climbs to the top, and the place is marked on a map."""
    d = t - q["t"]
    if d <= 0 or t > q.get("end", 1e9) + GONE:
        return
    w, h, out, v = 540, 1100, leaving(q, t), spring(d, 0.25, 0.62)
    x, y = 0, (1 - v) * (h + 300)
    sway = clamp(d / max(q.get("end", t + 1) - q["t"], 1.0))
    c.saveLayer(None, skia.Paint(Alphaf=1 - out, **({"ImageFilter": skia.ImageFilters.Blur(16 * out, 16 * out)} if out > 0 else {})))
    c.translate(q.get("x", 0), q["y"])
    c.scale(q.get("s", 1.0), q.get("s", 1.0))
    c.concat(_space(w, h, x, y, 24 * (1 - v) + 13 - 26 * P(sway, 0, 1, "in_out_cubic"), 9 * (1 - v) + 3, 7 * (1 - v) + 2.2 - 4.4 * sway))
    r, rad, F, thin = rect(-w / 2, -h / 2, w / 2, h / 2), 0.145 * w, L["font"], L["small"]
    c.drawRoundRect(r.makeOffset(0, 26), rad, rad, blurred("#2a1f12", 0.22, 34))
    c.drawRoundRect(r, rad, rad, blurred(pal["hot"], 0.55, 24))
    c.drawRoundRect(r, rad, rad, paint(_mix(pal["hot"], "#ffffff", 0.45)))
    c.drawRoundRect(r.makeInset(9, 9), rad - 9, rad - 9, paint(_mix(pal["ground"], "#ffffff", 0.72)))
    c.drawRoundRect(rect(-0.10 * w, -h / 2 + 34, 0.10 * w, -h / 2 + 60), 13, 13, paint(pal["hot"]))
    rtl = q.get("rtl", True)
    side = 1 if rtl else -1  # where a line of the list begins
    inside = w / 2 - 40
    grey = _mix(pal["ground"], pal["ink"], 0.10)
    top = -h / 2 + 96

    # the search
    c.drawRoundRect(rect(-inside, top, inside, top + 84), 30, 30, paint(grey))
    with at(c, side * (inside - 44), top + 42, 1):
        c.drawRoundRect(rect(-26, -26, 26, 26), 14, 14, paint(pal["hot"]))
        c.drawCircle(-3, -3, 11, stroke("#ffffff", 1, 5))
        c.drawLine(6, 6, 14, 14, stroke("#ffffff", 1, 5))
    text, wait = q.get("type", ""), q.get("wait", 0.35)
    n = int(clamp((d - wait) / max(0.05 * len(text), 0.3)) * len(text) + 1e-6)
    edge = dict(right=inside - 88) if rtl else dict(left=-inside + 88)
    wide = _flat(c, text[:n].rstrip(), thin if direction(text) == "rtl" else F, 38, 0, top + 42, pal["ink"], width=2 * inside - 130, **edge)
    if d < wait + 0.05 * len(text) + 0.9 and int(d * 5) % 2 == 0:
        at_ = side * (inside - 88) - side * (wide + 10) if n else side * (inside - 88)
        c.drawLine(at_, top + 22, at_, top + 62, stroke(pal["hot"], 1, 4))

    # the list, and the line that climbs
    row0, high = top + 112, 104
    climb = P(d, q.get("climb", 1.0), 0.42, "in_out_cubic")
    found = clamp((d - wait - 0.05 * len(text)) / 0.2)
    shown = clamp(d / 0.15)
    for i, y_ in enumerate((row0 + high * (climb + 0.5), row0 + high * (climb + 1.5), row0 + high * 3.5)):  # two of them make room
        c.drawCircle(side * (inside - 40), y_, 24, paint(grey, shown))
        for w_, dy, a in ((250, -13, 1), (170, 14, 0.6)):
            x1 = side * (inside - 84)
            c.drawRoundRect(rect(min(x1, x1 - side * w_), y_ + dy - 7, max(x1, x1 - side * w_), y_ + dy + 7), 7, 7, paint(grey, shown * a))
    if q.get("row") and found > 0:
        shown = found
        y_ = row0 + high * 2 * (1 - climb) + high / 2
        z = 1 + 0.055 * math.sin(math.pi * clamp((d - q.get("climb", 1.0)) / 0.42)) + 0.03 * climb
        with at(c, 0, y_, z):
            b = rect(-inside, -high / 2 + 5, inside, high / 2 - 5)
            c.drawRoundRect(b.makeOffset(0, 8), 22, 22, blurred("#2a1f12", 0.22 * shown, 10))
            c.drawRoundRect(b, 22, 22, paint("#ffffff", shown))
            c.drawRoundRect(b, 22, 22, stroke(pal["hot"], shown, 4))
            with at(c, side * (inside - 48), 0, 0.42):
                c.drawCircle(0, 0, 66, paint(pal["hot"], shown))
                world.icon(c, q.get("icon", "pin"), "#ffffff", pal["hot"])
            title, sub = q["row"]
            e = dict(right=inside - 92) if rtl else dict(left=-inside + 92)
            _flat(c, title, F, 38, 0, -18 if sub else 0, pal["ink"], shown, width=2 * inside - 170, **e)
            _flat(c, sub, thin, 27, 0, 24, _mix(pal["ink"], "#ffffff", 0.25), shown, width=2 * inside - 170, **e)
            c.save()
            c.translate(-side * (inside - 36), 0)
            up = -4 * climb
            for x_, y1 in ((-9, -6), (9, -6)):
                c.drawLine(x_, y1 + 4 + up, 0, -10 + up, stroke(pal["hot"], shown, 5))
            c.drawLine(0, -10 + up, 0, 14 + up, stroke(pal["hot"], shown, 5))
            c.restore()

    # the map
    m = rect(-inside, row0 + 4 * high + 14, inside, h / 2 - 44)
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(m, 34, 34), True)
    a = clamp(d / 0.2)
    c.drawRect(m, paint(_mix(pal["ground"], "#d9d3c2", 0.55), a))
    with at(c, m.centerX(), m.centerY(), 1.0 + 0.10 * clamp(d / 4), -16):
        for x_, y_, w_, h_, tint in ((-250, -190, 150, 120, "#cfe3c4"), (150, 90, 190, 130, "#cfe3c4"), (120, -230, 210, 130, "#c3dcec")):
            c.drawRoundRect(rect(x_, y_, x_ + w_, y_ + h_), 16, 16, paint(tint, a))
        for v_, w_ in ((-160, 15), (-52, 26), (96, 15), (205, 18)):
            c.drawLine(-500, v_, 500, v_ + 26, stroke("#ffffff", a, w_))
        for v_, w_ in ((-200, 16), (-70, 14), (54, 26), (190, 14)):
            c.drawLine(v_, -400, v_ + 22, 400, stroke("#ffffff", a, w_))
    if q.get("pin") is not None:
        e, px, py = d - q["pin"], 18, m.centerY() + 52
        if e > 0.16:
            for lag in (0.0, 0.35, 0.7):
                u = ((e - 0.16 - lag) % 1.15) / 1.15 if e > 0.16 + lag else -1
                if u > 0:
                    with at(c, px, py):
                        c.scale(1, 0.45)
                        c.drawCircle(0, 0, 130 * u, stroke(pal["hot"], 0.8 * (1 - u), 7))
        c.restore()
        if e > 0:
            with at(c, px, py - 520 * (1 - P(e, 0, 0.18, "in_cubic")) - 26 * math.sin(math.pi * clamp((e - 0.18) / 0.16))):
                pin(c, pal["hot"], 1.05)
    else:
        c.restore()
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
    full = L["who"]["full"]
    ax, ay = (r[0] + r[2]) / 2, r[3] if full else S["hh"]
    out = [ax + (r[0] - ax) * z + x, ay + (r[1] - ay) * z, ax + (r[2] - ax) * z + x, ay + (r[3] - ay) * z]
    if not full:  # the end of the picture stays outside the frame
        d = max(0.0, S["hh"] + 6 - out[3])
        out[1], out[3] = out[1] + d, out[3] + d
    return out, soft


def person_at(L, size, t, source):
    """Where the part of the footage named by "box" lies at t, or None while nobody is on the set."""
    if L["kind"] != "film" or not L.get("who") or source not in L["who"]["rect"] or not on_set(L, t):
        return None
    return _stand(L, t, stage(*size), L["who"]["rect"][source])[0]


def person(L, px, unit, size):
    """The cut-out of one frame of footage, from (source, picture, matte)."""
    source, rgb, alpha = px
    if rgb is None or alpha is None or L["kind"] != "film" or not L.get("who") or source not in L["box"]:
        return None
    r = L["who"]["rect"][source]
    got = B.person({"kind": "jump", "figure": "person", "box": L["box"], "ratio": (r[2] - r[0]) / (r[3] - r[1]), "edges": (False, False)}, px, unit, size)
    return got and {**got, "source": source}


# --- one frame -------------------------------------------------------------------------------------------------------

def _figure(c, L, t, S, who):
    """The person, with a soft shadow on the set."""
    if not (who and "cut" in who and on_set(L, t)):
        return
    r, soft = _stand(L, t, S, L["who"]["rect"][who["source"]])
    r = rect(*r)
    if L["who"]["full"]:
        w = r.width()
        c.drawOval(rect(r.centerX() - 0.46 * w, r.bottom() - 0.05 * w, r.centerX() + 0.46 * w, r.bottom() + 0.05 * w), blurred("#2a1f12", 0.30, 22))
    cut = any(not q[3] and abs(q[0] - t) <= 1 / 60 for q in L["pose"])  # a change of place in one cut is no movement
    go = 0 if cut else abs(pose(L, t + 1 / 60)[0] - pose(L, t - 1 / 60)[0])
    if soft or go > 8:
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(max(soft, 0.42 * go) + 0.01, soft + 0.01)))
    B.soft(c, who["cut"], r, "#2a1f12", 0.20, 0.022, 0.0, 0.008)
    put(c, who["cut"], r)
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
    for q in L.get("ribbons", []):
        if q.get("way", "up") == "up":  # behind the head, never over a face
            ribbon(c, q, t, S, pal)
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
        if q.get("way", "up") != "up":
            ribbon(c, q, t, S, pal)
    for q in L.get("waves", []):
        if q.get("kind") == "fill":
            wave(c, q, t, S, pal)


GREEN = "#22b14c"


def _end(c, L, t, S, image, words):
    """The offer: a card flies up, the logo turns into its place, what is in it is ticked off, and the price runs up."""
    pal, hw, hh = L["colors"], S["hw"], S["hh"]
    c.drawPaint(paint(pal["hot"]))
    q = 0.55 * math.sin(0.8 * t)
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0.5 * hw * q, -0.55 * hh), 1.1 * hh, [B.color(_mix(pal["hot"], "#ffffff", 0.16)), B.color(_mix(pal["hot"], "#ffffff", 0))])))
    n, path = 58, skia.Path()  # a breath of dots in two corners
    xs, ys = np.meshgrid(np.arange(-hw, hw + n, n), np.arange(-hh, hh + n, n))
    v = np.maximum((xs / hw - ys / hh) / 2 - 0.30, (ys / hh - xs / hw) / 2 - 0.30 + 0.04 * math.sin(t)) + 0.05 * np.sin(1.3 * t + xs / 190)
    for x, y, z in zip(xs.ravel(), ys.ravel(), (0.62 * n * np.clip(v, 0, 0.75)).ravel()):
        if z > 1:
            path.addCircle(float(x), float(y), float(z))
    c.drawPath(path, paint(_mix(pal["hot"], "#ffffff", 0.30), 0.42))
    C = L["card"]
    w, h, y = C["w"], C["h"], C["y"]
    v = spring(t - 0.02, 0.35, 0.62)
    dy, turn = (1 - v) * (2 * hh - 100), -8 * (1 - v)
    c.save()
    c.translate(0, y + dy)
    c.rotate(turn)
    r = rect(-w / 2, -h / 2, w / 2, h / 2)
    c.drawRoundRect(r.makeOffset(10, 26), 62, 62, blurred("#000000", 0.34, 30))
    c.drawRoundRect(r, 62, 62, paint("#fdfcf9"))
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
    if L.get("rule"):
        g = P(t, L["rule"]["t"], 0.3)
        c.drawLine(-0.41 * w * g, L["rule"]["y"] - y, 0.41 * w * g, L["rule"]["y"] - y, stroke(pal["ink"], 0.85, 4))
    if b := L.get("button"):
        e = spring(t - b["t"], 0.8, 0.40)
        if e > 0:
            press = 0.05 * math.sin(math.pi * clamp((t - b["press"]) / 0.22)) if b.get("press") else 0
            with at(c, 0, b["y"] - y, max(0.02, e) * (1 - press)):
                q = rect(-b["w"] / 2, -b["h"] / 2, b["w"] / 2, b["h"] / 2)
                c.drawRoundRect(q, b["h"] / 2, b["h"] / 2, paint(pal["deep"]))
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
                c.drawCircle(0, 0, R, paint("#ffffff"))
                c.drawCircle(0, 0, R - 5, paint(m.get("tint") or pal["deep"]))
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
                c.drawRoundRect(q, 0.36 * b["h"], 0.36 * b["h"], paint("#ffffff", 0.16 * a))
                c.drawRoundRect(q, 0.36 * b["h"], 0.36 * b["h"], stroke("#ffffff", 0.75 * a, 4))
                with at(c, b["icon_x"], 0, 0.62 * b["h"] / 100):
                    c.drawCircle(0, 0, 50, paint("#ffffff", a))
                    with at(c, 0, 0, 0.62):
                        world.icon(c, b.get("icon", "chat"), pal["hot"], "#ffffff")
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
        if flash is not None:  # the picture turns into its negative and jumps nearer
            g = k(30 * flash, {0: 0.84, 1: 0.90, 2: 0.95, 3: 0.985, 4: 1.0, 5: 1.0})
            c.translate(0, 60 * (1 - g))
            c.scale(g, g)
        _film(c, L, t, S, None if flash is not None else who, image, words)
        if flash is not None:
            px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
            f = int(30 * flash + 1e-3)
            g = np.array([int(L["colors"]["ground"][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            neg = np.clip((g * 0.985 - px) * 1.25, 0, 255)
            mix = (1.0, 1.0, 1.0, 1.0, 0.42)[min(f, 4)]
            px = (neg * mix + px * (1 - mix)).astype(np.uint8)
            if f < 2:
                px = cv2.GaussianBlur(px, (0, 0), (5, 2)[f] * unit + 0.1)
            if who and "cut" in who:  # the set turns, the person stays as they are
                top = skia.Surface(w, h)
                p = top.getCanvas()
                p.translate(w / 2, h / 2)  # without the jump of the set: the end of the picture stays outside the frame
                p.scale(z, z)
                _figure(p, L, t, S, who)
                q = top.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType).astype(np.float32)
                px = np.clip(px * (1 - q[..., 3:] / 255) + q[..., :3], 0, 255).astype(np.uint8)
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
    for name, need in (("cards", ("t", "x", "y", "w", "h")), ("tiles", ("t", "x", "y")), ("phones", ("t", "y")), ("waves", ("t",)), ("ribbons", ("t",)), ("squares", ("t", "x", "y"))):
        for i, q in enumerate(L.get(name, [])):
            if miss := [a for a in need if a not in q]:
                out.append(f"{name}.{i} has no {', '.join(miss)}")
            if name == "cards" and "asset" not in q and "body" not in q:
                out.append(f"cards.{i} needs an asset or a body")
            if name == "waves" and q.get("kind", "dots") not in WAVES:
                out.append(f"waves.{i}: unknown kind '{q['kind']}' (use {', '.join(WAVES)})")
            if name in ("tiles", "phones") and q.get("icon", "chat") not in world.ICONS:
                out.append(f"{name}.{i}: unknown icon '{q['icon']}' (use {', '.join(world.ICONS)})")
    if needs_matte(L) and not L.get("box"):
        out.append("does not say which part of the footage to show (box)")
    return out


def assets(L):
    return [q["asset"] for name in ("cards", "tiles") for q in L.get(name, []) if "asset" in q] + ([L["mark"]["asset"]] if (L.get("mark") or {}).get("asset") else [])
