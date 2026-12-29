"""The speaker and the goods (style 28): the film moves aside for what is spoken about, and comes back.

A "duo" layer works on the finished picture below it, like an "fx" layer. Its `shots` follow each other:

split    a panel with the goods, the speaker beside it (above and below in an upright film, side by side in a wide one)
product  the goods fill the picture, the speaker is only heard
inset    the goods fill the picture, the speaker stays in a small card in the lower corner
full     the speaker alone, as filmed

shots[]: {t, layout, item}; item: a picture (`asset`), a clip (`clip`, `from`), a cut-out on the brand's colour (`cut`), type (`big`, `sub`), or a proof:
a real screenshot (`proof`) whose lines are marked with a highlighter (`mark`: [[x, y, w, h], ..] as parts of the picture) and whose private parts are made
unreadable (`hide`). Any item may have a `label`. title: {"text", "end"}, the headline of the film, stands on the goods until that second. face[]: [t, left, top, right, bottom] of the head in final pixels, two entries at one time where the film cuts.
Times are seconds from the start of the layer, lengths pixels of the final frame.

The layouts, and marking the line of a cited source, follow ideas of video-short (Peter Yang, MIT licence); this is a new implementation.
"""
import math

import cv2
import numpy as np
import skia

from mfs_motion import ease
from mfs_motion.ease import progress
from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import stack

LAYOUTS = ("full", "split", "product", "inset")
OPEN, CLOSE, SWAP = 0.50, 0.42, 0.42  # seconds: the panel comes, goes, and changes what it shows
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
MARKER = "#ffe23f"
TITLE = 104  # size of the headline on the goods, in 1080ths


def unit(size):
    return min(size) / 1080


def wide(size):
    return size[0] / size[1] > 0.95


def seam(L, size):
    return L.get("seam") or round(size[0] * 0.52 if wide(size) else size[1] * 0.46)


def _lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


# --- where things are ----------------------------------------------------------------------------

def rects(L, layout, size):
    """(speaker, goods, corner radius of the speaker) of a layout at rest: [left, top, right, bottom]."""
    (W, H), s, u = size, seam(L, size), unit(size)
    if layout == "inset":
        w, h = 0.36 * min(size) if not wide(size) else 0.42 * H, 0.45 * min(size)
        x = 60 * u if not L.get("right") else W - 60 * u - w
        y = H * (0.80 if H > 1.2 * W else 0.93) - h
        return (x, y, x + w, y + h), (0, 0, W, H), 44 * u
    if wide(size):
        return {"split": (s, 0, W, H), "product": (W, 0, 2 * W - s, H)}.get(layout, (0, 0, W, H)), {"split": (0, 0, s, H), "product": (0, 0, W, H)}.get(layout, (-s, 0, 0, H)), 0
    return {"split": (0, s, W, H), "product": (0, H, W, 2 * H - s)}.get(layout, (0, 0, W, H)), {"split": (0, 0, W, s), "product": (0, 0, W, H)}.get(layout, (0, -s, W, 0)), 0


def head(L, t):
    """The head at a second of the layer."""
    keys = L.get("face") or []
    if not keys:
        return None
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            return _lerp(a[1:], b[1:], (t - a[0]) / (b[0] - a[0]))
    return keys[-1][1:]


def lens(layout, box, face, size):
    """(z, x, y): the film is drawn at z * point + (x, y), so that the head stands well in `box` and the box is always full."""
    (W, H), w, h = size, box[2] - box[0], box[3] - box[1]
    if layout == "full":
        return 1.0, 0.0, 0.0
    least = max(w / W, h / H)
    f = face or (0.36 * W, 0.24 * H, 0.64 * W, 0.46 * H)
    fw, fh = max(f[2] - f[0], 1), max(f[3] - f[1], 1)
    z = min((0.46 if layout == "inset" else 0.26 * min(size) / w) * w / fw, 0.62 * h / fh, max(1.75, least))
    z = max(z, least)
    x = (box[0] + box[2]) / 2 - z * (f[0] + f[2]) / 2
    top = max(0.13 * h, 0.40 * h - z * fh / 2)  # a little air over the hair
    y = box[1] + top - z * f[1]
    return z, min(max(x, box[2] - z * W), box[0]), min(max(y, box[3] - z * H), box[1])


def shots(L):
    """The shots, with the way back to the speaker at the end."""
    n = L["end"] - L["start"]
    return [{"t": -9.0, "layout": "full"}, *L["shots"], *([] if L.get("stay") else [{"t": n - CLOSE, "layout": "full", "leave": True}])]


def moment(L, t, size):
    """Everything that is where it is at a second of the layer."""
    all_ = shots(L)
    i = max(j for j, s in enumerate(all_) if s["t"] <= t + 1e-6)
    now, old = all_[i], all_[max(0, i - 1)]
    k = progress(t, now["t"], CLOSE if now.get("leave") else OPEN, "in_out_cubic" if now.get("leave") else "out_quint")
    face = head(L, t)
    out = []
    for s in (old, now):
        who, goods, r = rects(L, s["layout"], size)
        out.append((who, goods, r, lens(s["layout"], who, face, size)))
    a, b = out
    small = "inset" in (old["layout"], now["layout"])
    goods = _lerp(a[1], b[1], k)
    if small and "full" in (old["layout"], now["layout"]):  # the goods are already there when the speaker steps back
        goods = (0, 0, *size)
    under = now if now["layout"] == "inset" else old if old["layout"] == "inset" else None  # what fills the picture while the card grows or shrinks
    show, since = (now, i) if now.get("item") else (old, max(0, i - 1))  # while it leaves, the panel keeps what it showed
    was = old.get("item") if show is now and old.get("item") and old["item"] != now["item"] else None
    while since > 1 and all_[since - 1].get("item") == show.get("item"):  # the same thing in another layout goes on
        since -= 1
    return {"who": _lerp(a[0], b[0], k), "goods": goods, "radius": a[2] + (b[2] - a[2]) * k, "lens": _lerp(a[3], b[3], k), "small": small, "under": under if under is not None and k < 1 and not {"full"} & {old["layout"], now["layout"]} else None, "k": k, "layout": now["layout"], "before": old["layout"],
            "item": show.get("item"), "age": t - all_[since]["t"], "was": was, "was_age": t - old["t"], "swap": progress(t, now["t"], SWAP, "out_quint") if was else 1.0}


def seen(L, t, size, box):
    """Where a box of the film below is seen at a second of the layer, or None when the speaker is out of the picture."""
    m = moment(L, t, size)
    z, x, y = m["lens"]
    q, w = [z * box[0] + x, z * box[1] + y, z * box[2] + x, z * box[3] + y], m["who"]
    q = [max(q[0], w[0], 0), max(q[1], w[1], 0), min(q[2], w[2], size[0]), min(q[3], w[3], size[1])]
    return q if q[2] - q[0] > 1 and q[3] - q[1] > 1 else None


def captions_at(L, layout, size, line):
    """(x, y) of a caption that never touches the speaker: on the goods, over the seam or over the small card. None: where it usually is."""
    (W, H), u = size, unit(size)
    if layout == "split":
        return (seam(L, size) / 2, H * 0.86) if wide(size) else (W / 2, seam(L, size) - 1.45 * line)
    if layout == "inset":
        who = rects(L, "inset", size)[0]
        return W / 2 if not wide(size) else (who[2] + W) / 2, (who[1] - 1.3 * line) if not wide(size) else H * 0.86
    if layout == "product":
        return W / 2, H * (0.76 if H > 1.2 * W else 0.88)
    return None


# --- the goods -----------------------------------------------------------------------------------

def _paint(c, a=1.0, **more):
    return skia.Paint(AntiAlias=True, Color=color(c, a), **more)


def _shadow(s):
    return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)


def ink_on(ground):
    """White or near black, whichever reads better; white when it is close."""
    lum = lambda c: sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for w, v in zip((.2126, .7152, .0722), (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))))
    g = lum(ground)
    return "#ffffff" if 1.35 * 1.05 / (g + .05) >= (g + .05) / (lum("#14161c") + .05) else "#14161c"


def _type(cv, text, font, size, x, y, c, a=1.0):
    lay, p = cached(text, font, round(size, 2), None, "center"), _paint(c, a)
    _, t, _, b = lay.bounds
    for q in lay.units:
        cv.save()
        cv.translate(x + q.x, y + q.y - (t + b) / 2)
        cv.drawPath(q.path, p)
        cv.restore()
    return lay.bounds


def _soft(img):
    """A wide blur, as a picture of a few dozen pixels."""
    k = 40 / max(img.width(), img.height())
    return img.resize(max(2, round(img.width() * k)), max(2, round(img.height() * k)), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))


def _fill(cv, img, box, zoom=1.0, dx=0.0, dy=0.0, soft=False):
    """The picture fills the box. dx, dy: -1..1 of the part that is too much."""
    k = max(box.width() / img.width(), box.height() / img.height()) * zoom
    x, y = (img.width() * k - box.width()) / 2, (img.height() * k - box.height()) / 2
    cv.save()
    cv.translate(box.centerX() + dx * x, box.centerY() + dy * y)
    cv.scale(k, k)
    cv.drawImage(img, -img.width() / 2, -img.height() / 2, skia.SamplingOptions(skia.CubicResampler.Mitchell()) if soft or k > 1.02 else SMOOTH)
    cv.restore()


def ground(cv, box, L, t, u):
    """The brand's colour as a lit wall with a slow, wide circle of light."""
    c = L["colors"]["main"]
    r = math.hypot(box.width(), box.height())
    cv.drawRect(box, _paint(c))
    x, y = box.centerX() + math.sin(t * .5) * 30 * u, box.top() + box.height() * .46
    cv.drawRect(box, skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), r * .62, [color("#ffffff", .26), color("#ffffff", .06), color("#000000", .24)], [0, .5, 1])))
    for i, q in enumerate((.30, .39)):
        cv.drawCircle(x, y, min(box.width(), box.height()) * q * (1 + .015 * math.sin(t * 1.3 + i)), _paint("#ffffff", .10))


def _photo(cv, img, item, box, t, L, u, moving):
    """A photo or clip fills the box when it nearly fits, and is shown whole over a blurred copy when it does not."""
    a, b = img.width() / img.height(), box.width() / box.height()
    keep = min(a / b, b / a)  # the part that stays when it fills
    way = item.get("way", 1)
    if item.get("fit") == "whole" or (item.get("fit") != "fill" and keep < 0.52):
        _fill(cv, _soft(img), box, 1.25, soft=True)
        cv.drawRect(box, _paint("#000000", .30))
        k = min(box.width() * .90 / img.width(), box.height() * .74 / img.height()) * (1 if moving else 1 + .012 * min(t, 6))
        w, h = img.width() * k, img.height() * k
        r = skia.Rect.MakeXYWH(box.centerX() - w / 2, box.top() + box.height() * .47 - h / 2, w, h)
        cv.drawRoundRect(r.makeOffset(0, 10 * u), 22 * u, 22 * u, _paint("#000000", .45, MaskFilter=_shadow(18 * u)))
        cv.save()
        cv.clipRRect(skia.RRect.MakeRectXY(r, 22 * u, 22 * u), True)
        _fill(cv, img, r)
        cv.restore()
        return
    if moving:
        return _fill(cv, img, box, 1.0)
    k = min(t, 7) / 7  # a slow move along the longer way
    _fill(cv, img, box, 1.05 + .10 * k, way * (.5 - k) if a > b else way * .4 * (.5 - k), way * (.5 - k) if a < b else 0)


def _figure(cv, img, box, t, L, u):
    """A cut-out rises on the brand's ground, stands on its shadow and floats a little."""
    ground(cv, box, L, t, u)
    p, room = progress(t, .10, .55, "out_back"), box.height() * .60
    k = min(box.width() * .74 / img.width(), room / img.height()) * (.72 + .28 * p) * (1 + .010 * min(t, 6))
    w, h, x, y = img.width() * k, img.height() * k, box.centerX(), box.top() + box.height() * .47 + (1 - p) * 90 * u + math.sin(t * 1.7) * 6 * u
    a = progress(t, .10, .18, "linear")
    cv.drawOval(skia.Rect(x - w * .40, y + h * .5 - 6 * u, x + w * .40, y + h * .5 + 26 * u), _paint("#000000", .38 * a, MaskFilter=_shadow(16 * u)))
    cv.save()
    cv.translate(x, y)
    cv.rotate(-5 * (1 - p) + .8 * math.sin(t * 1.1))
    cv.scale(k, k)
    cv.drawImage(img, -img.width() / 2, -img.height() / 2, SMOOTH, skia.Paint(Alphaf=a))
    cv.restore()


def _big(cv, item, box, t, L, u):
    """A price, a size or a word where there is no picture."""
    ground(cv, box, L, t, u)
    ink, p = ink_on(L["colors"]["main"]), progress(t, .10, .42, "out_back")
    s, y, s2, y2 = big_type(item, box, L)
    cv.save()
    cv.translate(box.centerX(), y)
    cv.scale(.6 + .4 * p, .6 + .4 * p)
    cv.scale(1 + .01 * min(t, 6), 1 + .01 * min(t, 6))
    _type(cv, item["big"], L["font"], s, 0, 0, ink, progress(t, .10, .15, "linear"))
    cv.restore()
    if item.get("sub"):
        b = progress(t, .34, .35)
        _type(cv, item["sub"], L["small"], s2, box.centerX(), y2 + 24 * u * (1 - b), ink, b)


def big_type(item, box, L):
    h = box.height()
    s = min(fit_size(item["big"], L["font"], box.width() * .84, h * .30, wrap=False), h * .34)
    s2 = min(fit_size(item["sub"], L["small"], box.width() * .80, h * .09, wrap=False), h * .10) if item.get("sub") else 0
    return s, box.top() + h * (.42 if item.get("sub") else .47), s2, box.top() + h * .66


def clean(img, hide):
    """The screenshot with its private parts made unreadable: a handful of blocks each, so nothing can be read back."""
    px = img.toarray(colorType=skia.kRGBA_8888_ColorType).copy()
    H, W = px.shape[:2]
    for x, y, w, h in hide or []:
        a, b, c, d = max(0, int(x * W)), max(0, int(y * H)), min(W, math.ceil((x + w) * W)), min(H, math.ceil((y + h) * H))
        if c > a and d > b:
            n = (max(1, min(6, round(3 * (c - a) / (d - b)))), 1)
            px[b:d, a:c] = cv2.resize(cv2.resize(px[b:d, a:c], n, interpolation=cv2.INTER_AREA), (c - a, d - b), interpolation=cv2.INTER_CUBIC if min(c - a, d - b) > 4 else cv2.INTER_NEAREST)
    px[..., 3] = 255
    grey = px[..., :3].mean(-1)
    return skia.Image.fromarray(np.ascontiguousarray(px), skia.kRGBA_8888_ColorType).withDefaultMipmaps(), grey


def _proof(cv, item, box, t, L, u, ctx):
    """What somebody really wrote: the screenshot as a card, and a highlighter over the lines that count."""
    ground(cv, box, L, t, u)
    kept, key = ctx.setdefault("proofs", {}), (item["asset"], str(item.get("hide")))
    if key not in kept:
        kept[key] = clean(ctx["asset"](item["asset"]), item.get("hide"))
    img, grey = kept[key]
    r = proof_box(item, box, img.width() / img.height())
    p = progress(t, .06, .50, "out_quint")
    cv.save()
    cv.translate(r.centerX(), r.centerY() + (1 - p) * box.height() * .55)
    cv.rotate(-7 * (1 - p) - 1.1)
    k = 1 + .010 * min(t, 6)
    cv.scale(k, k)
    q = skia.Rect.MakeXYWH(-r.width() / 2, -r.height() / 2, r.width(), r.height())
    cv.drawRoundRect(q.makeOffset(0, 14 * u), 26 * u, 26 * u, _paint("#000000", .42, MaskFilter=_shadow(24 * u)))
    cv.clipRRect(skia.RRect.MakeRectXY(q, 26 * u, 26 * u), True)
    _fill(cv, img, q)
    for i, (x, y, w, h) in enumerate(item.get("mark", [])):
        d = progress(t, .75 + .60 * i, .50, "in_out_cubic")
        if d <= 0:
            continue
        H, W = grey.shape
        dark = float(np.median(grey[int(y * H):max(int(y * H) + 1, int((y + h) * H)), int(x * W):max(int(x * W) + 1, int((x + w) * W))])) < 120
        pad, a, b = .10 * h * q.height(), q.left() + x * q.width() - 6 * u, q.left() + (x + w) * q.width() + 6 * u
        a, b = (b - (b - a) * d, b) if L.get("rtl") else (a, a + (b - a) * d)
        top, low = q.top() + y * q.height() - pad, q.top() + (y + h) * q.height() + pad
        path = skia.Path()  # a pen held at a slant
        path.addPoly([skia.Point(a + 5 * u, top), skia.Point(b + 3 * u, top + 2 * u), skia.Point(b - 5 * u, low), skia.Point(a - 3 * u, low - 2 * u)], True)
        cv.drawPath(path, _paint(MARKER, .42 if dark else .95, BlendMode=skia.BlendMode.kSrcOver if dark else skia.BlendMode.kMultiply))
    cv.restore()


def proof_box(item, box, shape):
    w = min(box.width() * .88, box.height() * .66 * shape)
    h = w / shape
    return skia.Rect.MakeXYWH(box.centerX() - w / 2, box.top() + box.height() * .47 - h / 2, w, h)


def _label_box(text, box, L, size, most=46):
    u = unit(size)
    s = min(most * u, fit_size(text, L["font"], box.width() * .80, 2 * most * u, wrap=False))
    x0, y0, x1, y1 = cached(text, L["font"], round(s, 2), None, "center").bounds
    w, h = x1 - x0 + 56 * u, max(y1 - y0, .8 * s) + 34 * u
    x, y = box.centerX(), box.top() + max(.115 * size[1] if size[1] > 1.2 * size[0] else 60 * u, h * .8)
    return s, skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, h)


def _goods(cv, item, box, t, L, size, ctx, key, now):
    u = unit(size)
    cv.save()
    cv.clipRect(box, True)
    if item.get("big"):
        _big(cv, item, box, t, L, u)
    elif item.get("proof"):
        _proof(cv, item, box, t, L, u, ctx)
    else:
        img = ctx["clip"]({"id": f"{L['id']}/{key}", "asset": item["asset"], "from": item.get("from", 0)}, max(0.0, t)) if item.get("clip") else ctx["asset"](item["asset"]).withDefaultMipmaps()
        _figure(cv, img, box, t, L, u) if item.get("cut") else _photo(cv, img, item, box, t, L, u, bool(item.get("clip")))
    if item.get("label"):  # it waits for the headline to leave
        _plate(cv, item["label"], box, L, size, progress(now, max(now - t + .30, (L.get("title") or {}).get("end", -9) + .1), .34, "out_back"))
    cv.restore()


def _plate(cv, text, box, L, size, p, most=46):
    if p <= 0:
        return
    (s, r), u, c = _label_box(text, box, L, size, most), unit(size), L["colors"]["accent"]
    cv.save()
    cv.translate(r.centerX(), r.centerY())
    cv.scale(p, p)
    q = skia.Rect.MakeXYWH(-r.width() / 2, -r.height() / 2, r.width(), r.height())
    cv.drawRoundRect(q.makeOffset(0, 5 * u), 18 * u, 18 * u, _paint("#000000", .35, MaskFilter=_shadow(9 * u)))
    cv.drawRoundRect(q, 18 * u, 18 * u, _paint(c))
    _type(cv, text, L["font"], s, 0, 0, ink_on(c))
    cv.restore()


# --- the whole picture ---------------------------------------------------------------------------

def _speaker(pic, m, k):
    """(rows, columns, pixels): the film below in the speaker's window, at k render pixels per final pixel."""
    h, w = pic.shape[:2]
    x0, y0, x1, y1 = (q * k for q in m["who"])
    a, b, c, d = max(0, math.floor(x0)), max(0, math.floor(y0)), min(w, math.ceil(x1)), min(h, math.ceil(y1))
    if c <= a or d <= b:
        return None
    z, x, y = m["lens"]
    if abs(z - 1) < 1e-4 and abs(x) < .01 and abs(y) < .01:
        return np.s_[b:d], np.s_[a:c], pic[b:d, a:c]
    out = stack.warp(pic, np.array([[z, 0, x * k - a], [0, z, y * k - b]], np.float32), z, c - a, d - b)
    return np.s_[b:d], np.s_[a:c], np.clip(out, 0, 1)


def apply(pic, L, t, ctx):
    """pic: float RGB of everything stacked below, or one premultiplied RGBA layer, which only moves with the speaker. t: seconds on the timeline."""
    if not L["start"] <= t < L["end"]:
        return pic
    size, at = (ctx["w"], ctx["h"]), t - L["start"]
    h, w = pic.shape[:2]
    k, m, u = w / size[0], moment(L, at, size), unit(size)
    out = np.zeros_like(pic)
    who = _speaker(pic, m, k)
    px = np.zeros((h, w, 4), np.uint8)
    surface = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    cv = surface.getCanvas()
    cv.scale(k, k)
    if pic.shape[2] == 4:
        if who:
            mask = np.ones(who[2].shape[:2], np.float32)
            if m["radius"] > 1:
                mask = _mask(m, k, w, h)[who[0], who[1]]
            elif not m["small"]:
                gx0, gy0, gx1, gy1 = (int(round(q * k)) for q in m["goods"])
                whole = np.ones((h, w), np.float32)
                whole[max(0, gy0):max(0, gy1), max(0, gx0):max(0, gx1)] = 0
                mask = whole[who[0], who[1]]
            out[who[0], who[1]] = who[2] * mask[..., None]
        return out
    if who and not m["small"]:
        out[who[0], who[1]] = who[2]
    box, bar = skia.Rect(*m["goods"]), 9 * u
    if box.right() > 0 and box.bottom() > 0 and m["item"]:
        if m["under"] is not None:
            _goods(cv, m["under"]["item"], skia.Rect(0, 0, *size), at - m["under"]["t"], L, size, ctx, _key(L, m["under"]["item"]), at)
        edge = not m["small"] and (box.bottom() < size[1] - 1 or box.right() < size[0] - 1)
        if edge:  # the panel lies over the film
            cv.drawRect(box.makeOffset(0, 6 * u), _paint("#000000", .55, MaskFilter=_shadow(20 * u)))
        if m["was"] and m["swap"] < 1:
            way = 1 if L.get("rtl") else -1
            _goods(cv, m["was"], box.makeOffset(way * .30 * box.width() * m["swap"], 0), m["was_age"], L, size, ctx, _key(L, m["was"]), at)
            now = box.makeOffset(-way * box.width() * (1 - m["swap"]), 0)
            cv.save()
            cv.clipRect(box, True)
            cv.drawRect(now, _paint("#000000", .5, MaskFilter=_shadow(24 * u)))
            _goods(cv, m["item"], now, m["age"], L, size, ctx, _key(L, m["item"]), at)
            cv.restore()
        else:
            _goods(cv, m["item"], box, m["age"], L, size, ctx, _key(L, m["item"]), at)
        if (title := L.get("title")) and at < title["end"] + .2:
            _plate(cv, title["text"], box, L, size, progress(at, .22, .36, "out_back") * (1 - progress(at, title["end"], .18, "in_cubic")), TITLE)
        if edge:
            cv.drawRect(skia.Rect(box.right() - bar, 0, box.right(), size[1]) if wide(size) else skia.Rect(0, box.bottom() - bar, size[0], box.bottom()), _paint(L["colors"]["accent"]))
    if m["small"] and m["radius"] > 1:
        r = skia.Rect(*m["who"])
        a = min(1.0, m["radius"] / (44 * u))
        cv.drawRoundRect(r.makeOffset(0, 10 * u), m["radius"], m["radius"], _paint("#000000", .5 * a, MaskFilter=_shadow(20 * u)))
    surface.flushAndSubmit()
    stack.over(out, px)
    if m["small"] and who:
        mask = _mask(m, k, w, h)[who[0], who[1]][..., None]
        out[who[0], who[1]] = out[who[0], who[1]] * (1 - mask) + who[2] * mask
        line = 7 * u * min(1.0, m["radius"] / (44 * u))
        if line * k > .4:
            px[:] = 0
            r = skia.Rect(*m["who"]).makeInset(line / 2, line / 2)
            cv.drawRoundRect(r, m["radius"], m["radius"], _paint(L["colors"]["accent"], Style=skia.Paint.kStroke_Style, StrokeWidth=line))
            surface.flushAndSubmit()
            stack.over(out, px)
    return out


def _mask(m, k, w, h):
    px = np.zeros((h, w, 4), np.uint8)
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    cv = s.getCanvas()
    cv.scale(k, k)
    cv.drawRoundRect(skia.Rect(*m["who"]), m["radius"], m["radius"], _paint("#ffffff"))
    s.flushAndSubmit()
    return px[..., 3].astype(np.float32) / 255


def _key(L, item):
    return next((i for i, s in enumerate(L["shots"]) if s.get("item") == item), 0)


# --- for the timeline and the checks ---------------------------------------------------------------

def assets(L):
    return list(dict.fromkeys(s["item"]["asset"] for s in L["shots"] if (s.get("item") or {}).get("asset")))


def problems(L):
    bad, last = [], -1e-6
    if not L["shots"]:
        return ["a duo needs at least one shot"]
    if missing := [k for k in ("main", "accent") if k not in (L["colors"] or {})]:
        bad.append(f"colors has no {', '.join(missing)}")
    for i, s in enumerate(L["shots"]):
        it = s.get("item") or {}
        if s.get("layout") not in LAYOUTS[1:]:
            bad.append(f"shot {i}: unknown layout '{s.get('layout')}' (use {', '.join(LAYOUTS[1:])})")
        if not it.get("asset") and not it.get("big"):
            bad.append(f"shot {i} shows nothing: it needs an item with an asset, or big for type")
        if s.get("t", -1) < last or s.get("t", 0) >= L["end"] - L["start"]:
            bad.append(f"shot {i} is out of order or after the end")
        last = s.get("t", 0) + .3
        for k in ("mark", "hide"):
            if any(len(q) != 4 or not all(0 <= v <= 1 for v in q) or q[2] <= 0 or q[3] <= 0 or q[0] + q[2] > 1.001 or q[1] + q[3] > 1.001 for q in it.get(k, [])):
                bad.append(f"shot {i}: {k} is a list of [x, y, width, height] as parts of the picture, from 0 to 1")
    if L["shots"][0].get("t", 0) > 1e-3:
        bad.append("the first shot starts at 0")
    return bad


def words(L, size):
    """Type of the goods for the checks: (text, box, from, to, colour, ground)."""
    out, n, h = [], L["end"] - L["start"] - (0 if L.get("stay") else CLOSE), L.get("title") or {"end": -9}
    for i, s in enumerate(L["shots"]):
        it, a, b = s.get("item") or {}, s["t"] + .5, L["shots"][i + 1]["t"] if i + 1 < len(L["shots"]) else n
        box = skia.Rect(*rects(L, s["layout"], size)[1])
        for text, most, a1, b1 in ((it.get("label"), 46, max(a, h["end"] + .45), b), (None if i else h.get("text"), TITLE, .6, h["end"])):
            if not text or b1 - a1 < .1:
                continue
            _, r = _label_box(text, box, L, size, most)
            out.append((text, [r.left(), r.top(), r.right(), r.bottom()], a1, b1, ink_on(L["colors"]["accent"]), L["colors"]["accent"]))
        if it.get("big"):
            z, y, z2, y2 = big_type(it, box, L)
            for text, font, q, at in ((it["big"], L["font"], z, y), (it.get("sub"), L["small"], z2, y2)):
                if text:
                    x0, y0, x1, y1 = cached(text, font, round(q, 2), None, "center").bounds
                    out.append((text, [box.centerX() + x0, at - (y1 - y0) / 2, box.centerX() + x1, at + (y1 - y0) / 2], a, b, ink_on(L["colors"]["main"]), L["colors"]["main"]))
    return out
