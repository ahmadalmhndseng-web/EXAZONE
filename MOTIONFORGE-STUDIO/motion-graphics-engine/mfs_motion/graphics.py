"""Graphic layer types. Each draws one layer at layer time t onto a Skia canvas in final-frame pixels.

signature: draw(cv, layer, t, length, ctx) with ctx = {"w", "h", "fps", "asset": name -> skia.Image}
"""
import math
import random

import skia

from mfs_type import draw as type_draw
from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import ease
from .ease import progress


def _paint(c, a=1.0, width=None, blur=0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=color(c, a))
    if width is not None:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def _out(t, length, d=0.3):
    """1 while alive, easing to 0 over the last d seconds."""
    return 1 - progress(t, length - d, d, "in_cubic")


def _label(cv, text, font, size, x, y, c, alpha=1.0, align="center", width=None):
    """Static text; returns its bounds relative to x, y."""
    lay = cached(text, font, round(size, 2), width, align)
    cv.save()
    cv.translate(x, y)
    p = _paint(c, alpha)
    for u in lay.units:
        cv.save()
        cv.translate(u.x, u.y)
        cv.drawPath(u.path, p)
        cv.restore()
    cv.restore()
    return lay.bounds


def shape(cv, L, t, n, ctx):
    """kind: rect, circle, ring, line, arrow. Lines and rings draw themselves on."""
    k, w, h = L.get("kind", "rect"), L.get("w", 200), L.get("h", 200)
    p = progress(t, 0, L.get("in_time", 0.5), "out_expo")
    a = ease.value(L, "opacity", t, 1.0) * _out(t, n)
    if k in ("line", "arrow", "ring"):
        paint = _paint(L["color"], a, L.get("stroke", 10))
        if k == "ring":
            path = skia.Path()
            path.addArc(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), -100, 359.9 * p)
            cv.drawPath(path, paint)
        else:
            x1, y1, x2, y2 = -w / 2, 0, -w / 2 + w * p, 0
            cv.drawLine(x1, y1, x2, y2, paint)
            if k == "arrow" and p > 0.05:
                s = L.get("stroke", 10) * 3
                cv.drawLine(x2, y2, x2 - s, y2 - s, paint)
                cv.drawLine(x2, y2, x2 - s, y2 + s, paint)
    elif k == "circle":
        cv.drawOval(skia.Rect.MakeXYWH(-w * p / 2, -h * p / 2, w * p, h * p), _paint(L["color"], a))
    elif k == "rect":
        r = L.get("radius", 0)
        cv.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w * p, h), r, r, _paint(L["color"], a))
    else:
        raise ValueError(f"Unknown shape kind '{k}'")


def lower_third(cv, L, t, n, ctx):
    """Name bar. x, y is the outer corner; it grows inwards from the side given by `side`."""
    s = L["size"]
    rtl = L.get("side", "left") == "right"
    al = "right" if rtl else "left"
    d = -1 if rtl else 1
    a = _out(t, n, 0.35)
    grow = progress(t, 0, 0.5, "out_expo") * a
    name, sub = L["title"], L.get("subtitle", "")
    b1 = cached(name, L["font"], round(s, 2), None, al).bounds
    b2 = cached(sub, L.get("font2", L["font"]), round(s * 0.58, 2), None, al).bounds if sub else (0, 0, 0, 0)
    w = max(b1[2] - b1[0], b2[2] - b2[0]) + s * 1.3
    h = s * (2.3 if sub else 1.5)
    left = -w * grow if rtl else 0
    if L.get("panel"):
        cv.drawRect(skia.Rect.MakeXYWH(left, -h / 2, w * grow, h), _paint(L["panel"], 1))
    cv.drawRect(skia.Rect.MakeXYWH(-s * 0.14 if rtl else 0, -h / 2 * grow, s * 0.14, h * grow), _paint(L["accent"], 1))
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(left, -h / 2, w * grow, h))
    for text, font, size, y, delay, c in ((name, L["font"], s, -s * 0.36 if sub else 0, 0.12, L["color"]),
                                          (sub, L.get("font2", L["font"]), s * 0.58, s * 0.6, 0.22, L.get("color2", L["color"]))):
        if text:
            p = progress(t, delay, 0.5, "out_quint")
            _label(cv, text, font, size, d * s * 0.55 - d * (1 - p) * s, y, c, p * a, al)
    cv.restore()


def progress_bar(cv, L, t, n, ctx):
    w, h = ctx["w"], L.get("h", 10)
    if L.get("track"):
        cv.drawRect(skia.Rect.MakeXYWH(0, 0, w, h), _paint(L["track"]))
    k = ease.clamp(t / n)
    x = w * (1 - k) if L.get("side") == "right" else 0
    cv.drawRect(skia.Rect.MakeXYWH(x, 0, w * k, h), _paint(L["color"]))


def counter(cv, L, t, n, ctx):
    p = progress(t, 0.05, L.get("count_time", min(1.1, n * 0.5)), "out_cubic")
    v = L.get("from", 0) + (L["to"] - L.get("from", 0)) * p
    text = L.get("prefix", "") + f"{v:,.{L.get('decimals', 0)}f}" + L.get("suffix", "")
    k = progress(t, 0, 0.35, "out_back") * (1 + 0.08 * (p >= 1) * (1 - progress(t, L.get("count_time", 1.1) + 0.05, 0.3)))
    cv.scale(max(k, 1e-3), max(k, 1e-3))
    s, a = L["size"], _out(t, n)
    if L.get("shadow", True):
        _label(cv, text, L["font"], s, 0, s * 0.05, "#000000", 0.45 * a)
    _label(cv, text, L["font"], s, 0, 0, L["color"], a)
    if L.get("label"):
        _label(cv, L["label"], L.get("font2", L["font"]), s * 0.3, 0, s * 0.78, L.get("color2", L["color"]), a * progress(t, 0.3, 0.4))


def bars(cv, L, t, n, ctx):
    """Bar chart. items: [{"label", "value"}]"""
    w, h, items = L["w"], L["h"], L["items"]
    top = max(i["value"] for i in items) or 1
    gap = w / len(items)
    a = _out(t, n)
    for i, it in enumerate(items):
        p = progress(t, 0.12 * i, 0.7, "out_back")
        bh, x = max(0.0, h * it["value"] / top * p), -w / 2 + gap * (i + 0.5)
        c = L["accent"] if it["value"] == top else L["color"]
        r = gap * 0.12
        cv.drawRoundRect(skia.Rect.MakeXYWH(x - gap * 0.32, h / 2 - bh, gap * 0.64, bh), r, r, _paint(c, a))
        _label(cv, f"{it['value']:g}", L["font"], gap * 0.3, x, h / 2 - bh - gap * 0.25, c, a * ease.clamp(p))
        _label(cv, it["label"], L["font"], gap * 0.24, x, h / 2 + gap * 0.28, L["text"], a * ease.clamp(p))


def particles(cv, L, t, n, ctx):
    """kind: confetti, dust, sparks. The same seed always gives the same motion."""
    rnd, w, h, kind = random.Random(L.get("seed", 7)), ctx["w"], ctx["h"], L.get("kind", "dust")
    a0 = ease.value(L, "opacity", t, 1.0) * _out(t, n, 0.5)
    cols = L["colors"]
    for i in range(L.get("count", 60)):
        c, u, v, s, q = cols[i % len(cols)], rnd.random(), rnd.random(), rnd.random(), rnd.random()
        if kind == "confetti":
            x = w * u + math.sin(t * 3 + 6 * q) * w * 0.03
            y = -h * 0.1 - v * h * 0.5 + (0.45 + 0.5 * s) * h * t + 0.12 * h * t * t
            if y > h * 1.05:
                continue
            cv.save()
            cv.translate(x, y)
            cv.rotate(360 * q + t * 300 * (s - 0.5))
            z = w * (0.008 + 0.010 * s)
            cv.scale(1, max(0.12, abs(math.cos(t * 5 * (0.5 + q)))))
            cv.drawRect(skia.Rect.MakeXYWH(-z, -z * 0.6, 2 * z, 1.2 * z), _paint(c, a0))
            cv.restore()
        elif kind == "sparks":
            ang, d = u * 2 * math.pi, progress(t, 0, 0.5 + 0.5 * s, "out_expo") * w * (0.15 + 0.45 * v)
            life = 1 - ease.clamp(t / (0.5 + 0.6 * s))
            x, y = L.get("x", w / 2), L.get("y", h / 2)
            e = d * (0.80 + 0.2 * (1 - life))
            cv.drawLine(x + math.cos(ang) * e, y + math.sin(ang) * e, x + math.cos(ang) * d, y + math.sin(ang) * d,
                        _paint(c, a0 * life, w * 0.004))
        elif kind == "dust":
            x = (u + 0.03 * math.sin(t * (0.3 + q) + 6 * v)) * w
            y = ((v - t * (0.01 + 0.03 * s)) % 1.0) * h
            cv.drawCircle(x, y, w * (0.0015 + 0.004 * s), _paint(c, a0 * (0.25 + 0.5 * abs(math.sin(t * (0.5 + q) + 9 * u))), blur=w * 0.0015))
        else:
            raise ValueError(f"Unknown particle kind '{kind}'")


def burst(cv, L, t, n, ctx):
    """Radial accent lines."""
    r, k = L.get("r", 200), L.get("count", 12)
    a, b = progress(t, 0, 0.35, "out_expo"), progress(t, 0.08, 0.4, "out_expo")
    if a - b < 0.002:
        return
    for i in range(k):
        g = 2 * math.pi * i / k
        cv.drawLine(math.cos(g) * r * (0.6 + 0.6 * b), math.sin(g) * r * (0.6 + 0.6 * b),
                    math.cos(g) * r * (0.6 + 0.6 * a), math.sin(g) * r * (0.6 + 0.6 * a), _paint(L["color"], 1, r * 0.05))


def badge(cv, L, t, n, ctx):
    """A pill or starburst with text, for prices, offers and tags."""
    s = L["size"]
    b = cached(L["text"], L["font"], round(s, 2), None, "center").bounds
    k = progress(t, 0, 0.45, "out_back") * _out(t, n, 0.2)
    cv.rotate(L.get("tilt", 0) + 2.0 * math.sin(t * 2.2) * (L.get("tilt", 0) != 0))
    cv.scale(max(k, 1e-3), max(k, 1e-3))
    if L.get("kind") == "star":
        r = max(b[2] - b[0], b[3] - b[1]) * 0.5 + s * 0.75
        path, m = skia.Path(), 32
        for i in range(m):
            rr = r if i % 2 else r * 0.88
            pt = (rr * math.cos(2 * math.pi * i / m), rr * math.sin(2 * math.pi * i / m))
            path.lineTo(*pt) if i else path.moveTo(*pt)
        path.close()
        cv.drawPath(path, _paint(L["fill"]))
    else:
        rect = skia.Rect(b[0] - s * 0.6, -s * 0.85, b[2] + s * 0.6, s * 0.85)
        cv.drawRoundRect(rect, s * 0.85, s * 0.85, _paint("#000000", 0.25, blur=s * 0.15))
        cv.drawRoundRect(rect, s * 0.85, s * 0.85, _paint(L["fill"]))
    _label(cv, L["text"], L["font"], s, 0, -(b[1] + b[3]) / 2, L["color"])


def image(cv, L, t, n, ctx):
    img = ctx["asset"](L["asset"])
    k = L["w"] / img.width() * (0.85 + 0.15 * progress(t, 0, 0.5, "out_back"))
    p = skia.Paint(Alphaf=ease.clamp(progress(t, 0, 0.3) * _out(t, n) * ease.value(L, "opacity", t, 1.0)))
    cv.scale(k, k)
    cv.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.CubicResampler.Mitchell()), p)


def end_card(cv, L, t, n, ctx):
    """Call to action: background panel, headline, button, handle, optional logo asset."""
    w, h = ctx["w"], ctx["h"]
    p = progress(t, 0, 0.55, "out_expo")
    cv.drawRect(skia.Rect.MakeXYWH(0, h * (1 - p), w, h * p + 1), _paint(L["bg"]))
    if L.get("bg2"):
        g = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
            skia.Point(w / 2, h * 0.42), h * 0.55, [color(L["bg2"], p), color(L["bg2"], 0.0)]))
        cv.drawRect(skia.Rect.MakeXYWH(0, h * (1 - p), w, h * p + 1), g)
    cy = h * 0.42
    if L.get("logo"):
        cv.save()
        cv.translate(w / 2, h * 0.24)
        image(cv, {"asset": L["logo"], "w": w * 0.28}, t - 0.15, 99, ctx)
        cv.restore()
    size = min(fit_size(L["headline"], L["font"], w * 0.82, h * 0.24), min(w, h) * 0.19)
    type_draw.draw_text(cv, {"text": L["headline"], "font": L["font"], "size": size, "width": w * 0.84, "x": w / 2, "y": cy,
                             "color": L["color"], "anim_in": L.get("anim_in", "rise"), "anim_out": "none", "stagger": 0.08}, t - 0.25, 99)
    if L.get("button"):
        cv.save()
        cv.translate(w / 2, h * 0.62)
        s = 1 + 0.03 * math.sin(max(0, t - 1) * 5)
        cv.scale(s, s)
        badge(cv, {"text": L["button"], "font": L["font"], "size": min(w, h) * 0.066, "fill": L["accent"], "color": L.get("button_text", "#ffffff")}, t - 0.55, 99, ctx)
        cv.restore()
    if L.get("handle"):
        _label(cv, L["handle"], L.get("font2", L["font"]), min(w, h) * 0.045, w / 2, h * 0.72, L["color"], 0.85 * progress(t, 0.8, 0.4))


def waveform(cv, L, t, n, ctx):
    """Audio-reactive bars. levels: rows of band levels 0..1, one row per 1/rate seconds."""
    lv, rate = L["levels"], L["rate"]
    i = min(len(lv) - 1, max(0, int(t * rate)))
    row, w, h = lv[i], L["w"], L["h"]
    gap = w / len(row)
    for j, v in enumerate(row):
        bh = max(gap * 0.5, h * v)
        cv.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 + gap * (j + 0.22), -bh / 2, gap * 0.56, bh), gap * 0.28, gap * 0.28, _paint(L["color"], _out(t, n)))


def frame(cv, L, t, n, ctx):
    """Corner brackets or a full border."""
    w, h, m, s = ctx["w"], ctx["h"], L.get("margin", 60), L.get("stroke", 6)
    p, a = progress(t, 0, 0.8, "out_expo"), _out(t, n)
    paint = _paint(L["color"], a * L.get("opacity", 1.0), s, cap=False)
    if L.get("kind", "corners") == "border":
        path = skia.Path()
        path.addRect(skia.Rect.MakeLTRB(m, m, w - m, h - m))
        total = 2 * (w + h - 4 * m)
        paint.setPathEffect(skia.DashPathEffect.Make([total * p + 0.01, total], 0))
        cv.drawPath(path, paint)
        return
    k = L.get("len", 90) * p
    for x, y, dx, dy in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        path = skia.Path()
        path.moveTo(x + dx * k, y)
        path.lineTo(x, y)
        path.lineTo(x, y + dy * k)
        cv.drawPath(path, paint)


def light_leak(cv, L, t, n, ctx):
    w, h = ctx["w"], ctx["h"]
    a = math.sin(math.pi * ease.clamp(t / n)) * L.get("opacity", 0.5)
    x = w * (-0.2 + 1.4 * t / n)
    for i, c in enumerate(L["colors"]):
        g = skia.GradientShader.MakeRadial(skia.Point(x, h * (0.25 + 0.4 * i)), w * 0.9, [color(c, a), color(c, 0)])
        cv.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=g, BlendMode=skia.BlendMode.kScreen))


def transition(cv, L, t, n, ctx):
    """Covers a cut that sits at the middle of the layer. kind: flash, dip, wipe, bars, iris."""
    w, h, k = ctx["w"], ctx["h"], L.get("kind", "flash")
    x = ease.clamp(t / n)
    c = L.get("color", "#ffffff")
    if k in ("flash", "dip"):
        a = (x / 0.5) ** 2 if x < 0.5 else (1 - (x - 0.5) / 0.5) ** 2
        cv.drawRect(skia.Rect.MakeWH(w, h), _paint(c, a * L.get("opacity", 1.0)))
    elif k == "wipe":
        slant = h * 0.12
        band = w + slant + 8
        x0 = -(band + slant) + ease.in_out_cubic(x) * (w + band + slant)
        cv.drawPath(skia.Path.Polygon([skia.Point(x0 + slant, 0), skia.Point(x0 + band + slant, 0), skia.Point(x0 + band, h), skia.Point(x0, h)], True), _paint(c))
    elif k == "bars":
        m = 6
        for i in range(m):
            late = 0.5 * i / (m - 1)
            bot = ease.in_out_cubic(ease.clamp(x / 0.5 * 1.5 - late))
            top = ease.in_out_cubic(ease.clamp((x - 0.5) / 0.5 * 1.5 - late))
            cv.drawRect(skia.Rect.MakeLTRB(w * i / m - 0.5, h * top, w * (i + 1) / m + 0.5, h * bot), _paint(c))
    elif k == "iris":
        r = math.hypot(w, h) / 2 * (ease.out_cubic(x / 0.5) if x < 0.5 else 1)
        hole = 0 if x < 0.5 else math.hypot(w, h) / 2 * ease.in_cubic((x - 0.5) / 0.5)
        path = skia.Path()
        path.addCircle(w / 2, h / 2, r)
        path.addCircle(w / 2, h / 2, hole, skia.PathDirection.kCCW)
        cv.drawPath(path, _paint(c))
    else:
        raise ValueError(f"Unknown transition '{k}'")


# type -> (function, placed): placed graphics are drawn around their x, y; the others own the whole frame.
GRAPHICS = {"shape": (shape, True), "lower_third": (lower_third, True), "progress_bar": (progress_bar, True), "counter": (counter, True),
            "bars": (bars, True), "badge": (badge, True), "burst": (burst, True), "image": (image, True), "waveform": (waveform, True),
            "particles": (particles, False), "end_card": (end_card, False), "frame": (frame, False), "light_leak": (light_leak, False),
            "transition": (transition, False)}


def draw_layer(cv, L, t, length, ctx):
    """Draw any drawable layer (text, captions or graphic) at layer time t."""
    kind = L["type"]
    cv.save()
    try:
        if kind == "text":
            type_draw.draw_text(cv, L, t, length)
        elif kind == "captions":
            type_draw.draw_captions(cv, L, t, length)
        else:
            fn, placed = GRAPHICS[kind]
            if placed:
                cv.translate(ease.value(L, "x", t), ease.value(L, "y", t))
                cv.rotate(ease.value(L, "rotation", t, 0.0))
                k = ease.value(L, "scale", t, 1.0)
                cv.scale(k, k)
            fn(cv, L, t, length, ctx)
    finally:
        cv.restore()
