"""Five inserts that land on a spoken word, over any film with someone talking.

photo_ring    pictures turn on a ring around the person: one layer with half "back" behind them, one with half "front" over them
photo_prints  black and white prints that flash in next to the person, like pictures being taken
photo_grid    small pictures and clips that flash in around the face, one after the other
map_card      a map of the place that is named, behind the head
photo_word    a word with a picture moving inside its letters

x, y are places in the final frame. `u` is the size of one unit in pixels (1 on a frame whose short side is 1080). Times inside a layer are
seconds from its start.
"""
import functools
import math

import cv2
import numpy as np
import skia

from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import ease
from .ease import progress

SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
STEP, HALF, TALL, FAR, LOW, FOCAL = 36.0, 14.2, 0.553, 3.0, 0.52, 1131.0  # the ring, in degrees and ring radii, and the lens that sees it
BLACK_WHITE = skia.ColorFilters.Matrix([.32, .60, .11, 0, -.02, .32, .60, .11, 0, -.02, .32, .60, .11, 0, -.02, 0, 0, 0, 1, 0])


def _paint(c, a=1.0, **more):
    return skia.Paint(AntiAlias=True, Color=color(c, a), **more)


def _cover(cv, img, box, zoom=1.0, paint=None):
    """The picture fills the box; what is too much is cut off."""
    k = max(box.width() / img.width(), box.height() / img.height()) * zoom
    cv.save()
    cv.clipRect(box, True)
    cv.translate(box.centerX(), box.centerY())
    cv.scale(k, k)
    cv.drawImage(img, -img.width() / 2, -img.height() / 2, SMOOTH, paint)
    cv.restore()


def _shown(L, i, it, t, ctx):
    """Picture of one item: a photo, or a clip that plays from the item's own second."""
    if it.get("clip"):
        return ctx["clip"]({"id": f"{L['id']}/{i}/{it['asset']}", "asset": it["asset"], "from": it.get("from", 0)}, max(0.0, t))
    return ctx["asset"](it["asset"]).withDefaultMipmaps()


def _words(cv, text, font, size, x, y, c, a=1.0, align="center"):
    lay, p = cached(text, font, round(size, 2), None, align), _paint(c, a)
    for q in lay.units:
        cv.save()
        cv.translate(x + q.x, y + q.y)
        cv.drawPath(q.path, p)
        cv.restore()


# --- the ring ------------------------------------------------------------------------------------

def _turned(t, n, L):
    """Degrees the ring has turned: an even speed that comes to rest while the pictures leave."""
    v, rest = L.get("speed", 64.0), 0.55
    a = max(0.0, t - (n - rest))
    return v * (min(t, n - rest) + a - a * a / (2 * rest))


def _ring(cv, L, t, n, ctx):
    u, k, F = L.get("u", 1.0), len(L["items"]), FOCAL * L.get("u", 1.0)
    count = L.get("count", 10)
    poses = []
    for i in range(count):
        a = math.radians(L.get("from_angle", -20.0) + _turned(t, n, L) + 360 / count * i)
        side = math.sin(a)  # they come from the right and leave from the left
        s = progress(t, 0.10 * (1 - side), 0.30, "out_cubic") * (1 - progress(t, n - 0.42 + 0.13 * (1 + side), 0.15, "in_cubic"))
        if s > 0.01:
            poses.append((math.cos(a), i, a, s))
    half = math.radians(HALF * 36.0 / STEP * min(1.0, 10 / count))
    for z, i, a, s in sorted(poses):
        ends = [(math.sin(a + q), math.cos(a + q)) for q in (-half, half)]  # the card is flat, so depth changes evenly along it
        z0, z1 = ends[0][1], ends[1][1]
        lo, hi = 0.0, 1.0
        if (z0 < 0) != (z1 < 0):
            c = z0 / (z0 - z1)
            lo, hi = ((0.0, c) if (z0 < 0) == (L["half"] == "back") else (c, 1.0))
        elif (z < 0) != (L["half"] == "back"):
            continue
        w, h = 2 * math.sin(half) * 1000, TALL * 1000
        to = []
        for (X, Z), Y in ((ends[0], -1), (ends[1], -1), (ends[1], 1), (ends[0], 1)):
            d = FAR - Z
            to.append(skia.Point(F * X / d, F * (LOW + Y * TALL / 2) / d))
        m = skia.Matrix()
        m.setPolyToPoly([skia.Point(0, 0), skia.Point(w, 0), skia.Point(w, h), skia.Point(0, h)], to)
        cv.save()
        cv.concat(m)
        cv.clipRect(skia.Rect(w * lo - 1e-3, -h, w * hi + 1e-3, 2 * h), True)
        cv.translate(w / 2, h / 2)
        inside = to[0].x() > to[1].x()  # seen from its inner side: printed there as well, the right way round
        cv.scale(-s if inside else s, s)
        box = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        cv.clipRRect(skia.RRect.MakeRectXY(box, w * .075, w * .075), True)
        _cover(cv, _shown(L, i % k, L["items"][i % k], t, ctx), box, 1.02)
        dim = 0.5 if inside else 0.22 * (1 - max(0.0, z)) ** 1.5
        cv.drawRect(box, _paint("#05070b", dim))
        cv.restore()


def photo_ring(cv, L, t, n, ctx):
    """items[].{asset, clip}, half: back or front, speed (degrees a second), count (cards on the ring). x: the person's middle, y: their eyes; the front pictures pass 140 u under it."""
    many = L.get("blur", 6)
    if many < 2:
        return _ring(cv, L, t, n, ctx)
    u = L.get("u", 1.0)
    area = skia.Rect(-640 * u, -20 * u, 640 * u, 490 * u)
    cv.saveLayer(area)  # the moments are added up on their own, or the film would shine through
    for q in range(many):  # what a camera sees while its shutter is open for a third of a frame
        cv.saveLayer(area, skia.Paint(Alphaf=1 / many, BlendMode=skia.BlendMode.kPlus))
        _ring(cv, L, t + (q / (many - 1) - .5) * .35 / ctx["fps"], n, ctx)
        cv.restore()
    cv.restore()


# --- prints --------------------------------------------------------------------------------------

def _white(since, second):
    """The two frames of a camera flash: full, then `second`."""
    f = int(since * 30 + 1e-3)
    return 1.0 if f == 0 else second if f == 1 else 0.0


def photo_prints(cv, L, t, n, ctx):
    """items[].{asset, x, y, w, h, rot, t}. tone: bw or colour. They leave together: smaller, soft and white."""
    u = L.get("u", 1.0)
    for i, it in enumerate(L["items"]):
        since = t - it.get("t", 0.0)
        if since < 0:
            continue
        w, h, p = it.get("w", 282 * u), it.get("h", 355 * u), ease.clamp((t - (n - 7 / 30)) * 30 / 7)
        a = 1 - ease.in_out_cubic(p)
        if a <= 0.004:
            continue
        cv.save()
        cv.translate(it["x"], it["y"])
        cv.rotate(it.get("rot", 0))
        light = max(0.9 * math.exp(-since * 16), math.sin(math.pi * p) * .8)
        box = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        k = 1 - .2 * ease.out_cubic(p)
        cv.scale(k, k)
        if light > .02:
            cv.drawRect(box, _paint("#ffffff", .75 * light, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26 * u)))
        cv.saveLayer(None, skia.Paint(Alphaf=a, ImageFilter=skia.ImageFilters.Blur(14 * u * p, 14 * u * p) if p > .01 else None))
        cv.drawRect(box.makeOffset(0, 7 * u), _paint("#000000", .34, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 * u)))
        cv.drawRect(box, _paint("#efede8"))
        inner = box.makeInset(13 * u, 13 * u)
        paint = skia.Paint(AntiAlias=True)
        if L.get("tone", "bw") == "bw":
            paint.setColorFilter(BLACK_WHITE)
        _cover(cv, _shown(L, i, it, since, ctx), inner, 1.01 + .012 * since, paint)
        x = inner.left() + inner.width() * (.30 + .37 * (i % 2))  # a soft crease in the paper
        cv.drawRect(inner, skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(x - 15 * u, 0), skia.Point(x + 15 * u, 6 * u)],
                    [color("#ffffff", 0), color("#ffffff", .16), color("#000000", .08), color("#000000", 0)], [0, .45, .55, 1])))
        if (q := _white(since, .7)) > 0:
            cv.drawRect(box, _paint("#ffffff", q))
        cv.restore()
        cv.restore()


# --- the grid ------------------------------------------------------------------------------------

def photo_grid(cv, L, t, n, ctx):
    """items[].{asset, clip, from, box: [x0, y0, x1, y1], t, label, swap: {asset, clip, t}}. font: for the labels."""
    u, a = L.get("u", 1.0), 1 - progress(t, n - 4 / 30, 4 / 30, "linear")
    for i, it in enumerate(L["items"]):
        since = t - it.get("t", 0.0)
        if since < 0 or a <= 0:
            continue
        box = skia.Rect(*it["box"])
        cv.saveLayer(box.makeOutset(40 * u, 40 * u), skia.Paint(Alphaf=a))
        k = 1 + .05 * math.exp(-since * 14)
        cv.translate(box.centerX(), box.centerY())
        cv.scale(k, k)
        cv.translate(-box.centerX(), -box.centerY())
        cv.drawRoundRect(box.makeOffset(0, 8 * u), 12 * u, 12 * u, _paint("#000000", .38, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14 * u)))
        cv.save()
        cv.clipRRect(skia.RRect.MakeRectXY(box, 12 * u, 12 * u), True)
        new, show, at = it.get("swap"), it, since
        if new and t >= new["t"]:
            show, at = new, t - new["t"]
        soft = 8 * u * math.sin(math.pi * ease.clamp((t - new["t"] + 2 / 30) * 30 / 4)) if new else 0  # one picture melts into the next
        _cover(cv, _shown(L, i, show, at, ctx), box, 1.02 + .048 * at, skia.Paint(AntiAlias=True, ImageFilter=skia.ImageFilters.Blur(soft, soft, skia.TileMode.kClamp)) if soft > .3 else None)
        if it.get("label"):
            cv.drawRect(skia.Rect(box.left(), box.bottom() - box.height() * .42, box.right(), box.bottom()), skia.Paint(Shader=skia.GradientShader.MakeLinear(
                [skia.Point(0, box.bottom() - box.height() * .42), skia.Point(0, box.bottom())], [color("#000000", 0), color("#000000", .72)])))
            s = min(34 * u, fit_size(it["label"], L["font"], box.width() * .84, 60 * u, wrap=False))
            _words(cv, it["label"], L["font"], s, box.centerX(), box.bottom() - 32 * u, "#ffffff")
        if (q := _white(since, .62)) > 0:
            cv.drawRect(box, _paint("#ffffff", q))
        cv.restore()
        cv.restore()


# --- the map -------------------------------------------------------------------------------------

LAND = {"night": ("#0d2b2f", "#1d4a49", "#0a1c33", "#c8e4da", "#5cffe6"), "day": ("#dfe6d6", "#f4f3ea", "#9ccbe6", "#ffffff", "#ff5a3c"), "sand": ("#4a3826", "#7d6243", "#24414a", "#f3e3c4", "#ffc46b")}


@functools.lru_cache(maxsize=8)
def _ground(seed, water, look, w, h):
    """Drawn land: hills lit from the upper left, water, a town around the pin and its roads. It is a picture of a place, not a survey of it."""
    rng, W, H = np.random.default_rng(seed), w, h
    z = np.zeros((H, W), np.float32)
    for cells, k in ((3, 1.0), (6, .55), (13, .3), (28, .16), (60, .08)):
        z += k * cv2.resize(rng.random((max(2, round(cells * H / W)), cells), np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    z = (z - z.min()) / np.ptp(z)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = W * .5, H * .135
    near = np.exp(-(((x - px) / (W * .30)) ** 2 + ((y - py) / (H * .20)) ** 2))
    low, high, wet, road, _ = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in LAND[look])
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), W / 260))
    light = np.clip(1 + (gx + gy) * W * -.30 * (1 - .75 * near), .55, 1.5)[..., None]
    pic = (low + (high - low) * (z * (1 - .5 * near))[..., None]) * light
    if water == "sea":
        d = (x / W * .8 + (1 - y / H) * .55) + .30 * (z - .5) - 1.02 - .10 * np.sin(y / H * 5)
    elif water == "river":
        d = W * .022 / W - np.abs(x / W - (.33 + .10 * np.sin(y / H * 6.3 + seed) + .035 * np.sin(y / H * 17)))
    else:
        d = np.full_like(z, -1)
    s = np.clip(d * W / 3 + .5, 0, 1)[..., None]
    pic = pic * (1 - s) + wet * (1 + .5 * np.clip(.06 - d, 0, .06) / .06)[..., None] * s
    pic += (high * .35 * near[..., None]) * (1 - s)
    canvas = np.dstack([np.clip(pic, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    canvas = np.ascontiguousarray(canvas)
    cv = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), canvas, W * 4).getCanvas()
    hue = LAND[look][3]
    line = lambda a, width: skia.Paint(AntiAlias=True, Color=color(hue, a), Style=skia.Paint.kStroke_Style, StrokeWidth=width, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    k = W / 481
    for i in range(34):  # streets of the town, on a grid that is a little turned
        v, along = rng.normal(0, .5), rng.normal(0, .35)
        long, a = rng.uniform(.16, .5), math.radians(12 + 90 * (i % 2))
        cx, cy = px + (math.cos(a + math.pi / 2) * v * .30 + math.cos(a) * along * .3) * W, py + (math.sin(a + math.pi / 2) * v * .30 + math.sin(a) * along * .3) * W
        cv.drawLine(cx - math.cos(a) * long * W / 2, cy - math.sin(a) * long * W / 2, cx + math.cos(a) * long * W / 2, cy + math.sin(a) * long * W / 2, line(.20, 1.1 * k))
    for i, a in enumerate((.35, 1.55, 2.75, 3.9, 5.2)):  # five roads out of town
        p = skia.Path()
        p.moveTo(px, py)
        q = a + rng.uniform(-.25, .25)
        p.cubicTo(px + math.cos(a) * W * .22, py + math.sin(a) * W * .22, px + math.cos(q) * W * .5, py + math.sin(q) * W * .45, px + math.cos(q + .2) * W * 1.1, py + math.sin(q + .2) * W * 1.1)
        cv.drawPath(p, line(.22, 5.0 * k))
        cv.drawPath(p, line(.62, 2.1 * k))
    ring = skia.Path()
    ring.addOval(skia.Rect.MakeXYWH(px - W * .20, py - W * .165, W * .40, W * .33))
    cv.drawPath(ring, line(.50, 1.7 * k))
    return skia.Image.fromarray(canvas.copy(), colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()


def _map_words(L):
    """Name and small line: size and place, from the middle of the card."""
    u, w, h = L.get("u", 1.0), L["w"], L["h"]
    s = min(74 * u, fit_size(L["text"], L["font"], w * .80, h * .16, wrap=False))
    return s, -h / 2 + h * .20, 27 * u * w / (481 * u), -h / 2 + h * .282


def map_card(cv, L, t, n, ctx):
    """text: the place, sub: a small line under it. water: none, river or sea. look: night, day or sand. asset: a map of the client's own.
    x, y: middle of the card. The name stands in its upper part, where the head does not cover it."""
    u, w, h = L.get("u", 1.0), L["w"], L["h"]
    p = progress(t, 0, .55, "out_expo")
    out = ease.clamp((t - (n - 5 / 30)) * 6)
    k = .79 + .21 * p + .035 * math.sin(math.pi * ease.clamp(t / .22)) - .42 * out ** 1.6
    a = min(1.0, .9 + t * 3) * (1 - .97 * ease.in_cubic(out))
    glow = max(math.exp(-t * 9), .85 * out)
    hue = L.get("accent", LAND[L.get("look", "night")][4])
    box, r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 40 * u * w / (481 * u)
    cv.translate(0, h * .30 * out ** 1.6)
    cv.scale(k, k)
    if glow > .02:
        cv.drawRoundRect(box, r, r, _paint(hue, .8 * glow * a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30 * u)))
    cv.saveLayer(box.makeOutset(50 * u, 60 * u), skia.Paint(Alphaf=a))
    cv.drawRoundRect(box.makeOffset(0, 12 * u), r, r, _paint("#000000", .42, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22 * u)))
    cv.save()
    cv.clipRRect(skia.RRect.MakeRectXY(box, r, r), True)
    land = ctx["asset"](L["asset"]).withDefaultMipmaps() if L.get("asset") else _ground(L.get("seed", 7), L.get("water", "none"), L.get("look", "night"), 962, round(962 * h / w))
    _cover(cv, land, box, 1.10 - .08 * progress(t, 0, .9, "out_cubic") + .008 * t)
    day = L.get("look") == "day"
    shade = "#f4f3ea" if day else "#04100f"
    cv.drawRect(box, skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, -h * .40), skia.Point(0, -h * .10)], [color(shade, 0), color(shade, .82), color(shade, .74), color(shade, 0)], [0, .25, .62, 1])))
    ink = "#10201e" if day else "#ffffff"
    px, py, drop = 0, -h * .372, progress(t, .16, .30, "out_back")  # the pin
    for q in (0, .55):  # rings that run out from it
        v = ((t - .42 - q) % 1.1) / 1.1
        if t > .42 + q:
            cv.drawCircle(px, py, (10 + 46 * v) * u, skia.Paint(AntiAlias=True, Color=color(hue, .75 * (1 - v)), Style=skia.Paint.kStroke_Style, StrokeWidth=3 * u))
    if drop > 0:
        cv.save()
        cv.translate(px, py - 70 * u * (1 - drop))
        cv.scale(u * .95, u * .95)
        pin = skia.Path()
        pin.moveTo(0, 0)
        pin.cubicTo(-5, -13, -21, -22, -21, -39)
        pin.arcTo(skia.Rect(-21, -60, 21, -18), 180, 180, False)
        pin.cubicTo(21, -22, 5, -13, 0, 0)
        cv.drawOval(skia.Rect(-13, -4, 13, 5), _paint("#000000", .4 * ease.clamp(drop), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3)))
        cv.drawPath(pin, _paint(hue, ease.clamp(drop)))
        cv.drawCircle(0, -39, 8.5, _paint(shade, ease.clamp(drop)))
        cv.restore()
    s, y, s2, y2 = _map_words(L)
    b = progress(t, .08, .3, "out_cubic")
    _words(cv, L["text"], L["font"], s, 0, y + 16 * u * (1 - b), ink, b)
    if L.get("sub"):
        c = progress(t, .2, .3, "out_cubic")
        _words(cv, L["sub"], L.get("font2", L["font"]), s2, 0, y2 + 10 * u * (1 - c), "#2b5d55" if day else hue, c)
    if (q := .5 * math.exp(-t * 14)) > .02:
        cv.drawRect(box, _paint("#ffffff", q))
    cv.restore()
    cv.drawRoundRect(box.makeInset(u, u), r, r, skia.Paint(AntiAlias=True, Color=color("#ffffff", .30), Style=skia.Paint.kStroke_Style, StrokeWidth=2 * u))
    cv.restore()


# --- a picture inside a word ---------------------------------------------------------------------

@functools.lru_cache(maxsize=8)
def _marble(colours, seed=3):
    """Veined stone in the given colours, for a word without a picture."""
    rng, W, H = np.random.default_rng(seed), 1200, 600
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) / W
    n = sum(k * cv2.resize(rng.random((c, 2 * c), np.float32), (W, H), interpolation=cv2.INTER_CUBIC) for c, k in ((3, 1.0), (6, .5), (12, .28), (24, .15)))
    v = .5 + .5 * np.sin((x * 9 + y * 5 + n * 5.2))
    c = np.array([[int(q[i:i + 2], 16) for i in (1, 3, 5)] for q in colours], np.float32)
    f = np.clip(v, 0, 1) * (len(c) - 1)
    i = np.minimum(f.astype(int), len(c) - 2)
    px = c[i] + (c[i + 1] - c[i]) * (f - i)[..., None]
    px += 70 * np.exp(-((v - .5) * 14) ** 2)[..., None]
    return skia.Image.fromarray(np.dstack([np.clip(px, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()


@functools.lru_cache(maxsize=32)
def _outline(text, font, size):
    """The word as one shape: joined letters overlap a little in the font, and an edge drawn on them would show it."""
    lay, path = cached(text, font, size, None, "center"), skia.Path()
    for q in lay.units:
        path.addPath(q.path, q.x, q.y)
    a, b, c, d = lay.bounds
    path.offset(0, -(b + d) / 2)
    path = skia.Simplify(path) or path
    return path, (a, (b - d) / 2, c, (d - b) / 2)


def photo_word(cv, L, t, n, ctx):
    """text with a picture (asset) or marble (colors) moving inside. drift: pixels a second. blinks: false keeps it lit. glow: a dark edge for a light picture."""
    path, (x0, y0, x1, y1) = _outline(L["text"], L["font"], round(L["size"], 2))
    u, w, h = L.get("u", 1.0), x1 - x0, y1 - y0
    f = int(t * 30 + 1e-3)
    if L.get("blinks", True) and f in (5, 7, 9):
        return
    p, out = progress(t, 0, 8 / 30, "out_quint"), ease.clamp((t - (n - 5 / 30)) * 6)
    a = (.3 + .7 * p) * (1 - ease.in_cubic(out))
    k = 1 + .09 * out ** 2
    cv.translate(-22 * u * (1 - p) * (1 if L.get("side") != "right" else -1), -50 * u * (1 - p) + 40 * u * out ** 2)
    cv.scale(k, k)
    img = _shown(L, 0, L, t, ctx) if L.get("asset") else _marble(tuple(L["colors"]))
    move = L.get("drift", 27 * u) * t
    room = w * .12 + move + 60 * u
    z = max((w + 2 * room) / img.width(), h * 1.25 / img.height())
    m = skia.Matrix.Translate(-img.width() * z / 2 - w * .06 + move, -img.height() * z * L.get("focus", .5))
    m.preScale(z, z)
    cv.saveLayer(skia.Rect(x0 - 60 * u, y0 - 60 * u, x1 + 60 * u, y1 + 70 * u), skia.Paint(Alphaf=a))
    if L.get("glow", True):
        cv.drawPath(path, _paint("#000000", .8, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 20 * u)))
        cv.drawPath(path, _paint("#000000", .45, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3 * u)))
    cv.drawPath(path, skia.Paint(AntiAlias=True, Shader=img.makeShader(skia.TileMode.kMirror, skia.TileMode.kMirror, SMOOTH, m)))
    cv.save()  # a thin light on the upper edges keeps the letters whole where the picture is dark
    cv.clipPath(path, True)
    cv.drawPath(path, skia.Paint(AntiAlias=True, Color=color("#ffffff", .5), Style=skia.Paint.kStroke_Style, StrokeWidth=max(2 * u, L["size"] * .022)))
    cv.restore()
    cv.restore()


LAYERS = {"photo_ring": (photo_ring, True), "photo_prints": (photo_prints, False), "photo_grid": (photo_grid, False), "map_card": (map_card, True), "photo_word": (photo_word, True)}
NEEDS = {"photo_ring": ("items", "half", "x", "y"), "photo_prints": ("items",), "photo_grid": ("items",), "map_card": ("text", "font", "w", "h", "x", "y"), "photo_word": ("text", "font", "size", "x", "y")}


def problems(L):
    """What is wrong with the settings of an insert."""
    k, bad = L["type"], []
    if k == "photo_ring" and (L["half"] not in ("back", "front") or not L["items"]):
        bad.append("a ring needs pictures, and half is back or front")
    if k == "photo_word" and not L.get("asset") and len(L.get("colors") or []) < 2:
        bad.append("a photo_word needs a picture (asset) or at least two colors")
    if k == "photo_grid" and any(it.get("label") for it in L["items"]) and not L.get("font"):
        bad.append("labels need a font")
    if k == "map_card" and (L.get("water", "none") not in ("none", "river", "sea") or L.get("look", "night") not in LAND):
        bad.append(f"water is none, river or sea; look is {', '.join(LAND)}")
    need = {"photo_prints": ("x", "y"), "photo_grid": ("box",)}.get(k, ())
    if k in ("photo_ring", "photo_prints", "photo_grid"):
        bad += [f"item {i} has no {q}" for i, it in enumerate(L["items"]) for q in ("asset", *need) if q not in it]
    return bad


def assets(L):
    """Names of the pictures and clips an insert shows."""
    return ([L["asset"]] if L.get("asset") else []) + [q["asset"] for it in L.get("items", []) for q in (it, it.get("swap") or {}) if q.get("asset")]


def words(L, size):
    """Type of an insert for the checks: (text, box, from, to, colour, ground)."""
    n = L["end"] - L["start"]
    if L["type"] == "photo_word":
        _, (a, b, c, d) = _outline(L["text"], L["font"], round(L["size"], 2))
        return [(L["text"], [L["x"] + a, L["y"] + b, L["x"] + c, L["y"] + d], .34, n - .17, L.get("ink", "#ffffff"), None)]
    if L["type"] == "map_card":
        s, y, _, _ = _map_words(L)
        a, b, c, d = cached(L["text"], L["font"], round(s, 2), None, "center").bounds
        return [(L["text"], [L["x"] + a, L["y"] + y + b, L["x"] + c, L["y"] + y + d], .3, n - .17, *(("#10201e", "#f4f3ea") if L.get("look") == "day" else ("#ffffff", "#0b2224")))]
    return []
