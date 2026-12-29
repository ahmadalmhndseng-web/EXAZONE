"""Graphic layer types. Each draws one layer at layer time t onto a Skia canvas in final-frame pixels.

signature: draw(cv, layer, t, length, ctx) with ctx = {"w", "h", "fps", "asset": name -> skia.Image}
"""
import math
import random

import skia

from mfs_type import draw as type_draw
from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import agency, ease, inserts, space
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


def clip(cv, L, t, n, ctx):
    """A finished clip, transparent or not, over the frame: its middle at x, y and w wide; without them it fills the frame."""
    img = ctx["clip"](L, t)
    k = L.get("w", ctx["w"]) / img.width() * ease.value(L, "scale", t, 1.0)
    cv.translate(ease.value(L, "x", t, ctx["w"] / 2), ease.value(L, "y", t, ctx["h"] / 2))
    cv.rotate(ease.value(L, "rotation", t, 0.0))
    cv.scale(k, k)
    cv.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(Alphaf=ease.clamp(ease.value(L, "opacity", t, 1.0))))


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
    if L.get("neon"):
        cv.save()
        cv.translate(w / 2, cy)
        neon(cv, {"text": L["headline"], "font": L["font"], "size": size, "colors": L["neon"], "on": 0.25}, max(0, t - 0.2), 99, ctx)
        cv.restore()
    else:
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
        _label(cv, L["handle"], L.get("font2", L["font"]), min(w, h) * L.get("handle_size", 0.045), w / 2, h * 0.72, L["color"], 0.85 * progress(t, 0.8, 0.4))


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


def _outline(text, font, size):
    """Static text as one path around the origin, vertically centred on its ink, with its bounds."""
    lay, path = cached(text, font, round(size, 2), None, "center"), skia.Path()
    for u in lay.units:
        path.addPath(u.path, u.x, u.y)
    a, b, c, d = lay.bounds
    path.offset(0, -(b + d) / 2)
    return path, (a, (b - d) / 2, c, (d - b) / 2)


def _blend(a, b, k):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))


def laptop(cv, w, body, screen, a=1.0):
    """A plain open laptop seen from the front and a little above, w wide, around the origin. body: metal colour; screen: wallpaper colours."""
    def poly(*pts):
        return skia.Path.Polygon([skia.Point(x * w, y * w) for x, y in pts], True)

    def metal(y0, y1, light=0.35, dark=0.12):
        return skia.Paint(AntiAlias=True, Alphaf=a, Shader=skia.GradientShader.MakeLinear([skia.Point(-w * 0.3, y0 * w), skia.Point(w * 0.3, y1 * w)], [color(_blend(body, "#ffffff", light)), color(_blend(body, "#000000", dark))]))
    top, sh, sw = -0.42, 0.50, 0.80
    lid = skia.Rect.MakeXYWH(-sw / 2 * w, top * w, sw * w, sh * w)
    cv.drawRoundRect(lid, w * 0.034, w * 0.034, metal(top, top + sh))
    cv.drawRoundRect(lid.makeInset(w * 0.012, w * 0.012), w * 0.024, w * 0.024, _paint("#08090c", a))
    face = lid.makeInset(w * 0.028, w * 0.028)
    cv.save()
    cv.clipRRect(skia.RRect.MakeRectXY(face, w * 0.012, w * 0.012), True)
    cv.drawRect(face, skia.Paint(Alphaf=a, Shader=skia.GradientShader.MakeLinear([skia.Point(face.left(), face.top()), skia.Point(face.right(), face.bottom())], [color(c) for c in screen])))
    for i, c in enumerate(screen[::-1]):  # soft waves
        cv.drawOval(skia.Rect.MakeXYWH(face.left() + w * (0.42 * i - 0.25), face.centerY() + w * (0.02 + 0.05 * i), w * 0.75, w * 0.5), _paint(c, 0.55 * a, blur=w * 0.03))
    cv.restore()
    y0, y1 = top + sh + 0.008, 0.36
    cv.drawPath(poly((-0.395, y0), (0.395, y0), (0.5, y1), (-0.5, y1)), metal(y0, y1, 0.22, 0.04))
    cv.drawPath(poly((-0.34, y0 + 0.028), (0.34, y0 + 0.028), (0.385, y0 + 0.150), (-0.385, y0 + 0.150)), _paint("#17181c", 0.92 * a))
    for r in range(1, 4):
        y = y0 + 0.028 + 0.122 * r / 4
        x = 0.34 + 0.045 * r / 4
        cv.drawLine(-x * w, y * w, x * w, y * w, _paint(body, 0.35 * a, w * 0.004))
    cv.drawPath(poly((-0.125, y0 + 0.168), (0.125, y0 + 0.168), (0.138, y0 + 0.248), (-0.138, y0 + 0.248)), _paint(_blend(body, "#000000", 0.14), a))
    cv.drawRoundRect(skia.Rect.MakeXYWH(-0.5 * w, y1 * w, w, 0.024 * w), w * 0.012, w * 0.012, _paint(_blend(body, "#000000", 0.32), a))


def cards(cv, L, t, n, ctx):
    """Cards that come out from one point and stand in a ring around it; put the layer behind the person.

    items: [{"asset"} or {"body", "screen"} (a drawn laptop)]. rx, ry: ring size. turns: moments when the ring steps on by one.
    """
    items, w, h = L["items"], L["w"], L.get("h", L["w"] * 0.8)
    k = len(items)
    turn = sum(progress(t, s, 0.32, "in_out_cubic") for s in L.get("turns", []))
    order = sorted(range(k), key=lambda i: (round(abs(math.sin(-math.pi / 2 + 2 * math.pi * i / k) - 0.0), 2), i))  # the sides first, the top last
    order.sort(key=lambda i: i == 0)
    poses = []
    for i, it in enumerate(items):
        p = progress(t, 0.1 * order.index(i), 0.42, "out_back") * (1 - progress(t, n - 0.28 + 0.03 * order.index(i), 0.25, "in_cubic"))
        if p <= 0.01:
            continue
        g = -math.pi / 2 + 2 * math.pi * (i - turn) / k
        front = (math.sin(g) + 1) / 2
        poses.append((front, i, it, p, math.cos(g) * L["rx"] * p, math.sin(g) * L["ry"] * p, (0.82 + 0.18 * front) * (0.35 + 0.65 * p), math.cos(g) * 7 * p))
    for front, i, it, p, x, y, s, tilt in sorted(poses, key=lambda q: q[:2]):
        cv.save()
        cv.translate(x, y + math.sin(t * 1.6 + i) * w * 0.012)
        cv.rotate(tilt)
        cv.scale(s, s)
        rect, r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), w * 0.1
        cv.drawRoundRect(rect.makeOffset(0, w * 0.04), r, r, _paint("#000000", 0.42, blur=w * 0.06))
        if it.get("asset"):
            img = ctx["asset"](it["asset"])
            z = max(w / img.width(), h / img.height())
            cv.clipRRect(skia.RRect.MakeRectXY(rect, r, r), True)
            cv.scale(z, z)
            cv.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.CubicResampler.Mitchell()))
        else:
            c = L.get("card", ["#f7f8fb", "#cfd6e4"])
            cv.drawRoundRect(rect, r, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -h / 2), skia.Point(0, h / 2)], [color(q) for q in c])))
            cv.drawRoundRect(rect, r, r, _paint("#ffffff", 0.8, w * 0.008))
            cv.translate(0, w * 0.012)
            laptop(cv, w * 0.80, it["body"], it["screen"])
        cv.restore()


def steps(cv, L, t, n, ctx):
    """A number that runs from one amount to the next. items: [{"t", "n", "unit"}]; the last one lands in colour `done`."""
    items, s = L["items"], L["size"]
    i = max((j for j, it in enumerate(items) if it["t"] <= t), default=None)
    if i is None:
        return
    it, last = items[i], i == len(items) - 1
    run = L.get("run", 0.36)
    p = progress(t, it["t"], run, "out_cubic")
    before = items[i - 1] if i else {"n": 0, "unit": it["unit"]}
    if before["unit"] == it["unit"]:
        v, unit = before["n"] + (it["n"] - before["n"]) * p, it["unit"]
    else:  # 512GB runs up to 999GB, then turns into 1TB
        v, unit = (before["n"] + (999 - before["n"]) * p * 1.12, before["unit"]) if p < 0.89 else (it["n"], it["unit"])
    small = it["n"] < 10 and p < 1 and before["unit"] == it["unit"]
    text = f"{v:.1f}{unit}" if small else f"{int(round(v))}{unit}"
    since = t - it["t"] - run
    hit = math.exp(-max(0, since) * 9) if since >= 0 else 0
    k = 1 + 0.10 * hit
    a = _out(t, n, 0.2) * progress(t, items[0]["t"], 0.12)
    c = L["color"]
    if last and since >= 0:
        c = L.get("done", c)
    path, b = _outline(text, L["font"], s)
    if L.get("align", "center") != "center":  # shorter amounts keep to one side of the widest
        half = max((_outline(f"{q['n']}{q['unit']}", L["font"], s)[1][2] for q in items))
        cv.translate(half - b[2] if L["align"] == "right" else -half - b[0], 0)
    cv.save()
    cv.scale(k, k)
    if last and since >= 0 and L.get("done"):
        cv.drawPath(path, _paint(L["done"], (0.45 + 0.5 * hit) * a, blur=s * 0.11))
    cv.drawPath(path, _paint("#000000", 0.35 * a, blur=s * 0.05))
    cv.drawPath(path, _paint(c, a))
    cv.restore()
    if L.get("label"):
        ls = s * 0.46
        lp, lb = _outline(L["label"], L.get("font2", L["font"]), ls)
        e = progress(t, items[0]["t"], 0.3, "out_cubic")
        cv.translate(b[2] - lb[2] if L.get("side", "right") == "right" else b[0] - lb[0], b[1] - lb[3] - s * 0.03 - (1 - e) * ls * 0.4)
        cv.drawPath(lp, _paint("#000000", 0.7 * a * e, blur=ls * 0.09))
        cv.drawPath(lp, _paint(L.get("color2", "#ffffff"), a * e))


def pill(cv, L, t, n, ctx):
    """A small glowing ring that waits, then stretches into a dark pill with text at `open` seconds."""
    s, at = L["size"], L.get("open", 0.4)
    path, b = _outline(L["text"], L["font"], s)
    r = s * 0.42
    grow = progress(t, at, 0.2, "out_back") * (1 - progress(t, n - 0.22, 0.14, "in_cubic"))
    a = _out(t, n, 0.08)
    birth = progress(t, 0, 0.18, "out_back")
    w = max(0.0, (b[2] - b[0]) + s * 0.95 - s * 1.72) * max(0.0, grow)
    h = r + (s * 0.86 - r) * ease.clamp(grow)
    cv.scale(max(birth, 1e-3), max(birth, 1e-3))
    rect = skia.Rect(-w / 2 - r - (h - r), -h, w / 2 + r + (h - r), h)
    c = L.get("color", "#f6c315")
    pulse = 0.75 + 0.25 * math.sin(t * 9)
    cv.drawRoundRect(rect, h, h, _paint(L.get("glow", "#eb7a1e"), 0.85 * a * pulse, s * 0.16, blur=s * 0.22))
    cv.drawRoundRect(rect, h, h, _paint(L.get("fill", "#0c0c10"), (0.35 + 0.6 * ease.clamp(grow)) * a))
    cv.drawRoundRect(rect, h, h, _paint(c, a, s * 0.055))
    if grow > 0.15:
        cv.save()
        cv.clipRRect(skia.RRect.MakeRectXY(rect.makeInset(s * 0.05, s * 0.05), h, h), True)
        cv.drawPath(path, _paint(L.get("ink", "#ffffff"), a * ease.clamp(grow * 1.3 - 0.3)))
        cv.restore()


def _handset(cv, r, turned):
    cv.save()
    cv.rotate(0 if turned else -135)
    p = _paint("#ffffff", 1, r * 0.24, cap=False)
    arc = skia.Path()
    arc.addArc(skia.Rect.MakeXYWH(-r * 0.62, -r * 0.30, r * 1.24, r * 1.10), 205, 130)
    cv.drawPath(arc, p)
    for side in (-1, 1):
        cv.save()
        cv.translate(side * r * 0.50, r * 0.06)
        cv.rotate(side * 14)
        cv.drawRoundRect(skia.Rect.MakeXYWH(-r * 0.17, -r * 0.16, r * 0.34, r * 0.32), r * 0.09, r * 0.09, _paint("#ffffff"))
        cv.restore()
    cv.restore()


def call_bar(cv, L, t, n, ctx):
    """An incoming call at the top of a phone. title, subtitle; side: where the name stands."""
    w = L["w"]
    h = w * 0.21
    g = progress(t, 0, 0.3, "out_back") * (1 - progress(t, n - 0.22, 0.2, "in_cubic"))
    if g <= 0.01:
        return
    rtl = L.get("side", "right") == "right"
    d = 1 if rtl else -1
    cw, ch = w * (0.24 + 0.76 * g), h * (0.42 + 0.58 * ease.clamp(g))
    cv.rotate(1.1 * math.sin(t * 46) * math.exp(-((t - 0.75) / 0.22) ** 2))  # one buzz
    rect = skia.Rect.MakeXYWH(-cw / 2, -ch / 2, cw, ch)
    a = ease.clamp(g * 3)
    cv.drawRoundRect(rect.makeOffset(0, h * 0.10), ch / 2, ch / 2, _paint("#000000", 0.45 * a, blur=h * 0.16))
    cv.drawRoundRect(rect, ch / 2, ch / 2, _paint(L.get("fill", "#101116f2"), a))
    cv.drawRoundRect(rect, ch / 2, ch / 2, _paint("#ffffff", 0.16 * a, w * 0.003))
    cv.clipRRect(skia.RRect.MakeRectXY(rect, ch / 2, ch / 2), True)
    inside = progress(t, 0.16, 0.22) * (1 - progress(t, n - 0.24, 0.12))
    r = h * 0.33
    x = d * (w / 2 - h * 0.5)
    cv.drawCircle(x, 0, r, _paint("#8d93a3", inside))
    cv.save()
    cv.clipPath(skia.Path().addCircle(x, 0, r), True)
    cv.drawCircle(x, -r * 0.22, r * 0.36, _paint("#ffffff", inside))
    cv.drawOval(skia.Rect.MakeXYWH(x - r * 0.68, r * 0.24, r * 1.36, r * 1.2), _paint("#ffffff", inside))
    cv.restore()
    tx, al = x - d * r * 1.35, "right" if rtl else "left"
    for text, font, size, y, c, late in ((L.get("subtitle", ""), L.get("font2", L["font"]), h * 0.19, -h * 0.17, "#a9afbf", 0), (L["title"], L["font"], h * 0.30, h * 0.13, "#ffffff", 0.05)):
        if text:
            b = cached(text, font, round(size, 2), None, al).bounds
            _label(cv, text, font, size, tx, y - (b[1] + b[3]) / 2, c, progress(t, 0.18 + late, 0.2) * inside, al)
    for i, (c, turned) in enumerate((("#ff453a", True), ("#30d158", False))):
        k = progress(t, 0.26 + 0.09 * i, 0.26, "out_back") * inside
        if k > 0.02:
            cv.save()
            cv.translate(-d * (w / 2 - h * 0.5 - (1 - i) * r * 2.35), 0)
            k *= 1 + 0.06 * i * math.sin(max(0, t - 0.7) * 11)
            cv.scale(k, k)
            cv.drawCircle(0, 0, r, _paint(c))
            _handset(cv, r, turned)
            cv.restore()


def trend(cv, L, t, n, ctx):
    """A glowing line that draws itself and carries a dot. points: [[x, y]] from 0 to 1, y upwards."""
    w, h, pts = L["w"], L["h"], [skia.Point((x - 0.5) * L["w"], (0.5 - y) * L["h"]) for x, y in L["points"]]
    path = skia.Path()
    path.moveTo(pts[0])
    for a, b in zip(pts, pts[1:]):
        m = (a.x() + b.x()) / 2
        path.cubicTo(m, a.y(), m, b.y(), b.x(), b.y())
    measure = skia.PathMeasure(path, False)
    p, a = progress(t, 0, L.get("draw_time", 1.2), "in_out_cubic"), _out(t, n)
    part = skia.Path()
    measure.getSegment(0, measure.getLength() * p, part, True)
    s, cols = L.get("stroke", 14), L["colors"]
    grad = skia.GradientShader.MakeLinear([skia.Point(-w / 2, 0), skia.Point(w / 2, 0)], [color(c) for c in cols])
    for width, blur, k in ((s * 2.2, s * 1.4, 0.7), (s, 0, 1.0)):
        q = _paint(cols[0], 1, width, blur=blur)
        q.setShader(grad)
        q.setAlphaf(a * k)
        cv.drawPath(part, q)
    end, _ = measure.getPosTan(measure.getLength() * p)
    cv.drawCircle(end, s * 2.0, _paint(cols[-1], 0.8 * a, blur=s))
    cv.drawCircle(end, s * 1.05, _paint("#ffffff", a))


def neon(cv, L, t, n, ctx):
    """Type like an unlit sign that lights up from below, then goes dark in reading direction."""
    s = L["size"]
    path, b = _outline(L["text"], L["font"], s)
    on = L.get("on", 0.16)
    lit = progress(t, on, 0.2, "out_cubic")
    glow = 0.45 if on + 0.24 < t < on + 0.30 else 1.0  # one flicker
    off = progress(t, n - 0.34, 0.3, "linear")
    a = progress(t, 0, 0.14) * _out(t, n, 0.08)
    cv.drawPath(path, _paint("#ffffff", 0.20 * a))
    cv.drawPath(path, _paint("#ffffff", 0.45 * a, s * 0.008))
    if lit <= 0 or off >= 1:
        return
    pad, cols = s, L["colors"]
    left, right = b[0] - pad, b[2] + pad
    cut = (right - left) * off
    cv.save()
    cv.clipRect(skia.Rect(left + (0 if L.get("side") == "right" else cut), b[3] + pad - (b[3] - b[1] + 2 * pad) * lit, right - (cut if L.get("side") == "right" else 0), b[3] + pad))
    for blur, k in ((s * 0.22, 0.75), (s * 0.07, 0.8)):
        cv.drawPath(path, _paint(cols[-1], k * a * glow, blur=blur))
    cv.drawPath(path, skia.Paint(AntiAlias=True, Alphaf=a * (0.5 + 0.5 * glow), Shader=skia.GradientShader.MakeLinear([skia.Point(0, b[1]), skia.Point(0, b[3])], [color(c) for c in cols])))
    cv.restore()


# type -> (function, placed): placed graphics are drawn around their x, y; the others own the whole frame.
GRAPHICS = {"shape": (shape, True), "lower_third": (lower_third, True), "progress_bar": (progress_bar, True), "counter": (counter, True),
            "bars": (bars, True), "badge": (badge, True), "burst": (burst, True), "image": (image, True), "waveform": (waveform, True),
            "cards": (cards, True), "steps": (steps, True), "pill": (pill, True), "call_bar": (call_bar, True), "trend": (trend, True), "neon": (neon, True),
            "particles": (particles, False), "end_card": (end_card, False), "frame": (frame, False), "light_leak": (light_leak, False),
            "transition": (transition, False), "clip": (clip, False), **space.LAYERS, **agency.LAYERS, **inserts.LAYERS}


def draw_layer(cv, L, t, length, ctx, ink=None):
    """Draw any drawable layer (text, captions or graphic) at layer time t. ink: shader for adaptive type."""
    kind = L["type"]
    cv.save()
    try:
        if kind == "text":
            type_draw.draw_text(cv, L, t, length, ink)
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
