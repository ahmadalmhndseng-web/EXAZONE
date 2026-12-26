"""Draw text and caption layers on a Skia canvas. Units: pixels of the final frame."""
import skia

from mfs_motion import ease

from . import animate
from .layout import cached


def color(c, alpha=1.0):
    """'#rrggbb' or '#rrggbbaa' -> Skia colour"""
    c = c.lstrip("#")
    if len(c) not in (6, 8):
        raise ValueError(f"Colour must be #rrggbb or #rrggbbaa, got '{c}'")
    a = int(c[6:8], 16) if len(c) == 8 else 255
    return skia.Color(int(c[:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(round(a * ease.clamp(alpha))))


def fill_paint(style, alpha, bounds, override=None, ink=None):
    p = skia.Paint(AntiAlias=True, Color=color(override or style.get("color", "#ffffff"), alpha))
    if style.get("gradient") and not override:
        cols = [color(c, 1) for c in style["gradient"]]
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, bounds[1]), skia.Point(0, bounds[3])], cols))
        p.setAlphaf(ease.clamp(alpha))
    if ink and not override:
        p.setShader(ink)
        p.setAlphaf(ease.clamp(alpha))
    return p


def _paint_unit(cv, u, style, st, size, bounds, override=None, under=False, ink=None):
    """under=True draws only shadow and glow, so no unit's shadow falls on its neighbour's face."""
    alpha = st["alpha"]
    blur = skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, st["blur"] / 2) if st["blur"] > 0.6 else None
    cx, cy = u.x + u.ink.centerX(), u.y + u.ink.centerY()
    cv.translate(cx + st["dx"], cy + st["dy"])
    cv.rotate(st["rot"])
    cv.scale(st["sx"] or 1e-3, st["sy"] or 1e-3)
    cv.translate(-cx, -cy)
    local = (0, bounds[1] - u.y, 0, bounds[3] - u.y)
    cv.translate(u.x, u.y)
    if under and (sh := style.get("shadow")):
        p = skia.Paint(AntiAlias=True, Color=color(sh.get("color", "#000000a0"), alpha))
        if sh.get("blur", 0) > 0:
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sh["blur"] * size / 2))
        cv.save()
        cv.translate(sh.get("dx", 0) * size, sh.get("dy", 0.04) * size)
        cv.drawPath(u.path, p)
        cv.restore()
    if under and (gl := style.get("glow")):
        p = skia.Paint(AntiAlias=True, Color=color(gl["color"], alpha))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, gl.get("blur", 0.2) * size / 2))
        cv.drawPath(u.path, p)
    if under:
        return
    if sk := style.get("stroke"):
        p = skia.Paint(AntiAlias=True, Color=color(sk["color"], alpha), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=sk["width"] * size, StrokeJoin=skia.Paint.kRound_Join)
        if blur:
            p.setMaskFilter(blur)
        cv.drawPath(u.path, p)
    if not style.get("outline_only"):
        if ink:  # the ink picture lies still on the screen while the type moves over it
            back = skia.Matrix()
            ink = ink.makeWithLocalMatrix(back) if cv.getTotalMatrix().invert(back) else None
        p = fill_paint(style, alpha, local, override, ink)
        if blur:
            p.setMaskFilter(blur)
        cv.drawPath(u.path, p)


def _box(cv, lay, box, size, alpha):
    p = skia.Paint(AntiAlias=True, Color=color(box["color"], alpha))
    px, py = box.get("pad", 0.35) * size, box.get("pad", 0.35) * size * 0.55
    b = lay.bounds
    r = box.get("radius", 0.25) * size
    cv.drawRoundRect(skia.Rect(b[0] - px, b[1] - py, b[2] + px, b[3] + py), r, r, p)


def text_layout(layer, size=None):
    letters = layer.get("unit", "word") == "letter"
    return cached(layer["text"], layer["font"], round(size or layer["size"], 2), layer.get("width"), layer.get("align", "center"),
                  layer.get("line_height", 1.12), layer.get("tracking", 0.0), letters, layer.get("dir"), layer.get("word_space", 0.26))


def draw_text(cv, layer, t, length, ink=None):
    size = layer["size"]
    lay = text_layout(layer)
    op = ease.value(layer, "opacity", t, 1.0)
    k = ease.value(layer, "scale", t, 1.0)
    cv.save()
    cv.translate(ease.value(layer, "x", t), ease.value(layer, "y", t))
    cv.rotate(ease.value(layer, "rotation", t, 0.0))
    cv.scale(k, k)
    n = len(lay.units)
    if layer.get("box") and n:
        _box(cv, lay, layer["box"], size, op * min(animate.state(layer, 0, n, t, length, size)["alpha"], 1))
    for under in ((True, False) if layer.get("shadow") or layer.get("glow") else (False,)):
        for i, u in enumerate(lay.units):
            st = animate.state(layer, i, n, t, length, size)
            st["alpha"] *= op
            if st["alpha"] <= 0 or u.ink.isEmpty():
                continue
            cv.save()
            if st["clip"]:
                a, b, c, d = lay.lines[u.line]
                if layer.get("clear"):  # the word may not show outside its resting place, so clip to the line's ink
                    rows = [(v.y + v.ink.top(), v.y + v.ink.bottom()) for v in lay.units if v.line == u.line and not v.ink.isEmpty()]
                    edge = (layer.get("stroke") or {}).get("width", 0) / 2 * size + 0.02 * size
                    cv.clipRect(skia.Rect(a - size, min(q[0] for q in rows) - edge, c + size, max(q[1] for q in rows) + edge))
                else:
                    cv.clipRect(skia.Rect(a - size, min(b, u.y + u.ink.top()) - 0.05 * size, c + size, max(d, u.y + u.ink.bottom()) + 0.05 * size))
            if st["wipe"] < 1:
                gone = (u.ink.width() + 0.3 * size) * (1 - st["wipe"])
                a, b = u.x + u.ink.left() - 0.15 * size, u.x + u.ink.right() + 0.15 * size
                cv.clipRect(skia.Rect(a + gone * lay.rtl, u.y + u.ink.top() - size, b - gone * (not lay.rtl), u.y + u.ink.bottom() + size), True)
            if st["smear"] > 0.5:
                cv.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(st["smear"], 0.01)))
            _paint_unit(cv, u, layer, st, size, lay.bounds, under=under, ink=ink)
            if st["smear"] > 0.5:
                cv.restore()
            cv.restore()
    cv.restore()


def draw_captions(cv, layer, t, length):
    """Word-timed captions. groups: [{"s", "e", "words": [{"w", "s", "e"}]}] in layer time."""
    g = next((g for g in layer["groups"] if g["s"] <= t < g["e"]), None)
    if g is None:
        return
    size = layer["size"]
    text = " ".join(w["w"] for w in g["words"])
    lay = text_layout({**layer, "text": text})
    hl = layer.get("highlight") or {}
    mode = hl.get("mode", "color") if hl else None
    cv.save()
    cv.translate(g.get("x", layer["x"]), g.get("y", layer["y"]))
    age = t - g["s"]
    if layer.get("box"):
        _box(cv, lay, layer["box"], size, ease.clamp(age / 0.08))
    active = max((i for i, w in enumerate(g["words"]) if w["s"] <= t), default=-1)
    pose = {**layer, "stagger": 0.0, "anim_out": "none", "out_time": 0}
    by_word = layer.get("reveal", "group") == "word"
    whole = animate.state(pose, 0, 1, age, 99, size)
    if not by_word:  # the caption enters as one piece, so its words keep their distance
        cx, cy = (lay.bounds[0] + lay.bounds[2]) / 2, (lay.bounds[1] + lay.bounds[3]) / 2
        cv.translate(cx + whole["dx"], cy + whole["dy"])
        cv.rotate(whole["rot"])
        cv.scale(whole["sx"] or 1e-3, whole["sy"] or 1e-3)
        cv.translate(-cx, -cy)
    for u in lay.units:
        if u.ink.isEmpty():
            continue
        w = g["words"][u.word]
        st = animate.state(pose, 0, 1, t - w["s"], 99, size) if by_word else {**animate.state(pose, 0, 1, 50, 99, size), "alpha": whole["alpha"], "blur": whole["blur"]}
        if st["alpha"] <= 0:
            continue
        on = u.word == active
        fill = None
        cv.save()
        _paint_unit(cv, u, layer, dict(st), size, lay.bounds, under=True)
        cv.restore()
        cv.save()
        if on and mode == "box":
            pop = 0.7 + 0.3 * ease.progress(t, w["s"], 0.14, "out_cubic")
            r = skia.Rect(u.x + u.ink.left(), lay.lines[u.line][1], u.x + u.ink.right(), lay.lines[u.line][3])
            r = r.makeOutset(0.16 * size * pop, -0.06 * size)
            cv.drawRoundRect(r, 0.16 * size, 0.16 * size, skia.Paint(AntiAlias=True, Color=color(hl["color"])))
            fill = hl.get("text")
        elif on and mode in ("color", "pop"):
            fill = hl["color"]
            if mode == "pop":
                k = 1.02 + 0.05 * (1 - ease.progress(t, w["s"], 0.25, "out_cubic"))
                st["sx"] *= k
                st["sy"] *= k
        elif mode == "fill" and u.word <= active:
            fill = hl["color"]
        _paint_unit(cv, u, layer, st, size, lay.bounds, fill)
        cv.restore()
    cv.restore()
