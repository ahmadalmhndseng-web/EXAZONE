"""The scenes of the collage style. One timeline layer of type "collage" is one scene that fills the frame.

Positions are in scene units from the middle of the picture (x right, y down); on a 9:16 frame of 1080x1920 a unit is close to a
pixel. Times inside a scene are seconds from its start. Everything drawn here is our own; the person and the products are the client's.
"""
import json
import math
from functools import lru_cache

import cv2
import numpy as np
import skia

from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import collage as C
from .ease import progress as P

KINDS = ("speaker", "word", "products", "list", "place", "photo", "card")
ENTER = ("open", "zoom", "whip", "side", "tear")
FPS = 30


def mix(a, b, k): return a + (b - a) * k
def boil(t, seed): return seed + int(t * 8) % 3 * 10  # hand-drawn lines are redrawn eight times a second


# --- where things go ------------------------------------------------------------------------------

def stage(w, h):
    """Layout for a frame: camera zoom, middle and size of the artwork, and areas for type (middle x, middle y, width, height)."""
    if h > 1.5 * w:  # apps cover the lower fifth with the account name, so the camera sits a little low
        return {"zoom": 0.90 * min(w / 1080, h / 1920), "lift": 72, "art": (0, -150, 1.0), "type": (0, 598, 940, 400), "head": (0, -690, 940, 280), "centre": (0, 0, 940, 900), "ring": (412, 640)}
    if h > 0.9 * w:
        return {"zoom": 0.96 * min(w / 1080, h / 1350), "lift": 0, "art": (0, -190, 0.80), "type": (0, 420, 940, 330), "head": (0, -565, 940, 120), "centre": (0, 0, 900, 700), "ring": (430, 500)}
    return {"zoom": 0.96 * min(w / 1920, h / 1080), "lift": 0, "art": (-440, 0, 0.88), "type": (480, 130, 800, 420), "head": (480, -330, 800, 240), "centre": (0, 0, 1300, 640), "ring": (780, 400)}


# --- pictures, drawn once ---------------------------------------------------------------------------

@lru_cache(256)
def words_px(text, font, size, tone, pal):
    fill = {"light": ("#ffffff", "#c3cad9"), "accent": (C._mix(pal["accent"], "#ffffff", 0.35), pal["accent2"]), "ink": (pal["ink"], C._mix(pal["ink"], pal["lit"], 0.35))}[tone]
    return C.text(text, font, size, fill)


class Pal(dict):
    """The colours of a scene, usable as a cache key."""
    def __hash__(self): return hash(tuple(sorted(self.items())))
    def __eq__(self, other): return dict(self) == dict(other)


@lru_cache(32)
def star(seed, c):
    rng = np.random.default_rng(seed)
    r = np.where(np.arange(8) % 2, 0.42, 1) * rng.uniform(0.9, 1.05, 8)
    pts = [skia.Point(210 + math.cos(a) * 193 * k, 210 + math.sin(a) * 193 * k) for a, k in zip(np.linspace(0, 2 * math.pi, 9)[:-1], r)]
    return C.draw(420, 420, lambda cv: cv.drawPath(skia.Path.Polygon(pts, True), skia.Paint(AntiAlias=True, Color=color(c))))


@lru_cache(32)
def scrawl(seed, c):
    im = np.zeros((520, 520, 4), np.float32)
    for i, (a, b) in enumerate((((60, 60), (460, 70)), ((70, 200), (470, 190)), ((130, 20), (120, 420)), ((330, 40), (345, 480)), ((40, 350), (400, 340)))):
        im = C.over(im, C.sketch([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], 520, 520, 17, c, seed + i, 3))
    return im


@lru_cache(None)
def speck():
    return C.draw(200, 60, lambda cv: cv.drawRoundRect(skia.Rect.MakeXYWH(20, 20, 160, 20), 10, 10, skia.Paint(AntiAlias=True, Color=color("#ffffff"))))


def _line(cv, text, font, size, x, y, c):
    """Type centred at x, y on a canvas."""
    lay = cached(text, font, size, None, "center")
    a, b, d, e = lay.bounds
    for u in lay.units:
        cv.save()
        cv.translate(x - (a + d) / 2 + u.x, y - (b + e) / 2 + u.y)
        cv.drawPath(u.path, skia.Paint(AntiAlias=True, Color=color(c)))
        cv.restore()


@lru_cache(64)
def chip(label, font, pal, hot, electronic):
    """A part with an amount on it: a memory chip for computer units, a paper ticket for everything else."""
    size = min(fit_size(label, font, 680, 250, 1.0, wrap=False), 230)
    if electronic:
        v = C.View(700, 560, 560, yaw=-20, pitch=34)

        def face(cv, r):
            cv.drawRoundRect(r, 40, 40, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(900, 500)], [color(C._mix(pal["accent"], "#ffffff", 0.35)), color(pal["accent"]), color(pal["accent2"])])))
            cv.drawRoundRect(r.makeInset(26, 26), 24, 24, skia.Paint(AntiAlias=True, Color=color(pal["ink"], 0.75), Style=skia.Paint.kStroke_Style, StrokeWidth=6))
            _line(cv, label, font, size, r.centerX(), r.centerY(), pal["ink"])

        def go(cv):
            for i in range(9):
                for z in (-0.30, 0.27):
                    v.slab(cv, (-0.40 + i * 0.094, -0.045, z), C.X, C.Z, C.Y, 0.05, 0.05, 0.04, 0.008, "#c9ced8", lambda c, r: c.drawRect(r, skia.Paint(Color=color("#c9ced8"))))
            v.slab(cv, (-0.45, 0, -0.27), C.X, C.Z, C.Y, 0.9, 0.54, 0.075, 0.04, C._mix(pal["accent2"], "#000000", 0.4), face)
        im = C.draw(700, 560, go)
    else:
        def go(cv):
            p = skia.Path()
            p.addRoundRect(skia.Rect.MakeXYWH(60, 130, 580, 300), 34, 34)
            for x in (60, 640):
                p.addCircle(x, 280, 40, skia.PathDirection.kCCW)
            p.setFillType(skia.PathFillType.kEvenOdd)
            cv.save()
            cv.clipRect(skia.Rect.MakeXYWH(60, 130, 580, 300))
            cv.drawPath(p, skia.Paint(AntiAlias=True, Color=color(pal["accent"])))
            cv.restore()
            cv.drawLine(180, 150, 180, 410, skia.Paint(AntiAlias=True, Color=color(pal["ink"], 0.5), StrokeWidth=5, PathEffect=skia.DashPathEffect.Make([16, 14], 0)))
            _line(cv, label, font, min(size, fit_size(label, font, 360, 190, 1.0, wrap=False)), 400, 280, pal["ink"])
        im = C.draw(700, 560, go)
    return im if hot else C.halftone(im, 6, paper="#c8d3e6", ink=pal["ink"], tone=0.5)


@lru_cache(16)
def laptop(body, screen, back, pal):
    v = C.View(1300, 1100, 860, yaw=152 if back else -24, pitch=16 if back else 20, cy=720)
    b, glass = C.laptop(v, body=body, screen=(C._mix(screen[0], "#000000", 0.5), *screen, screen[0]), angle=80 if back else 108)
    return C.over(C.halftone(b, 8, ink=pal["ink"], paper=C._mix(body, "#ffffff", 0.35)), glass)


def photo_print(rgba, pal, border=9, dots=True):
    """A client's picture as a cut-out: true colours under fine print dots, and a paper edge. A logo keeps its own look."""
    ys, xs = np.where(rgba[..., 3] > 0.03)
    if len(ys):
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = min(940 / rgba.shape[1], 820 / rgba.shape[0])
    im = cv2.resize(rgba, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    im = np.clip(im, 0, 1).astype(np.float32)
    if im[..., 3].min() > 0.9:  # a photo without a transparent background becomes a paper print
        h, w = im.shape[:2]
        im[..., 3] = C.draw(w, h, lambda cv: cv.drawRoundRect(skia.Rect.MakeWH(w, h), 18, 18, skia.Paint(AntiAlias=True, Color=color("#ffffff"))))[..., 3]
    if not dots:
        return C.cut(im, border, "#ffffff")
    dots = C.lum(C.halftone(im, 7, ink="#000000", paper="#ffffff", tone=0.6))[..., None]
    return C.cut(np.dstack([np.clip(im[..., :3] * (0.72 + 0.36 * dots), 0, 1), im[..., 3]]).astype(np.float32), border, pal["paper"])


@lru_cache(8)
def towers(pal):
    def tower(v, x, z, bw, hh, c):
        def go(cv):
            for o, u, sh in (((x, hh, z + bw), C.X, 0.0), ((x + bw, hh, z + bw), -C.Z, 0.45)):
                v.plane(cv, o, u, -C.Y, bw, hh)
                cv.drawRect(skia.Rect.MakeWH(bw * 1000, hh * 1000), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, hh * 1000)], [color(C._mix(c, "#000000", sh)), color(C._mix(c, "#000000", 0.35 + sh * 0.6))])))
                rng = np.random.default_rng(int(x * 100 + 500))
                for i in range(int(hh / 0.052)):
                    for j in range(6):
                        cv.drawRect(skia.Rect.MakeXYWH(bw * 1000 * (0.06 + j * 0.152), 26 + i * 52, bw * 115, 32), skia.Paint(AntiAlias=True, Color=color("#ffffff" if rng.random() < 0.22 else "#1a2233")))
                cv.restore()
        return C.draw(v.w, v.h, go)
    v = C.View(1300, 1700, 640, yaw=-32, pitch=9, cy=1480, far=3.2)
    far = [C.halftone(tower(v, x, z, 0.4, h, "#7a8399"), 8, ink=pal["ink"], paper=C._mix(pal["lit"], "#ffffff", 0.35)) for x, h, z in ((-1.0, 0.5, -0.9), (0.75, 0.62, -0.9), (-0.2, 0.4, -1.2))]
    return far, [C.halftone(tower(v, x, -0.3, 0.42, 1.5, "#aeb6c6"), 8, ink=pal["ink"], tone=0.45) for x in (-0.62, 0.12)]


@lru_cache(8)
def pin(pal):
    def go(cv):
        p = skia.Path()
        p.moveTo(200, 500)
        p.cubicTo(150, 390, 50, 320, 50, 200)
        p.arcTo(skia.Rect.MakeXYWH(50, 50, 300, 300), 180, 180, False)
        p.cubicTo(350, 320, 250, 390, 200, 500)
        p.close()
        p.addCircle(200, 200, 62, skia.PathDirection.kCCW)
        p.setFillType(skia.PathFillType.kEvenOdd)
        cv.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 50), skia.Point(0, 500)], [color(C._mix(pal["accent"], "#ffffff", 0.35)), color(pal["accent2"])])))
    return C.draw(400, 520, go)


@lru_cache(16)
def tag(text, font, pal):
    def go(cv):
        p = skia.Path.Polygon([skia.Point(*q) for q in ((40, 190), (160, 60), (680, 60), (680, 320), (160, 320))], True)
        p.addCircle(150, 190, 24, skia.PathDirection.kCCW)
        p.setFillType(skia.PathFillType.kEvenOdd)
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=color(pal["accent"])))
        _line(cv, text, font, min(150, fit_size(text, font, 430, 170, 1.0, wrap=False)), 432, 190, pal["ink"])
    return C.draw(740, 380, go)


@lru_cache(96)
def phone(lines, grown, font, pal):
    """A phone with chat bubbles; grown: how far each has popped, 0 to 10."""
    def go(cv):
        r = skia.Rect.MakeXYWH(60, 60, 440, 920)
        cv.drawRoundRect(r, 70, 70, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(60, 60), skia.Point(500, 980)], [color("#eef1f6"), color("#7f8796"), color("#dfe3ea")])))
        cv.drawRoundRect(r.makeInset(16, 16), 56, 56, skia.Paint(AntiAlias=True, Color=color(C._mix(pal["deep"], pal["lit"], 0.4))))
        cv.drawRoundRect(skia.Rect.MakeXYWH(215, 96, 130, 34), 17, 17, skia.Paint(AntiAlias=True, Color=color("#03060d")))
        cv.drawRoundRect(skia.Rect.MakeXYWH(100, 860, 360, 74), 37, 37, skia.Paint(AntiAlias=True, Color=color(pal["lit"])))
        for i, (text, k) in enumerate(zip(lines, grown)):
            if k <= 0:
                continue
            size = min(46, fit_size(text, font, 290, 60, 1.0, wrap=False))
            b = cached(text, font, size, None, "center").bounds
            bw = max(150, b[2] - b[0] + 70)
            x, y = (470 - bw if i % 2 == 0 else 90), 210 + i * 125
            cv.save()
            cv.translate(x + bw / 2, y + 48)
            cv.scale(k / 10, k / 10)
            cv.drawRoundRect(skia.Rect.MakeXYWH(-bw / 2, -48, bw, 96), 40, 40, skia.Paint(AntiAlias=True, Color=color(pal["accent"] if i % 2 else "#ffffff")))
            _line(cv, text, font, size, 0, 0, pal["ink"])
            cv.restore()
    return C.draw(560, 1050, go)


@lru_cache(16)
def button(text, font, size, pal):
    b = cached(text, font, size, None, "center").bounds
    w, h = b[2] - b[0] + 1.5 * size, 2.0 * size

    def go(cv):
        cv.drawRoundRect(skia.Rect.MakeXYWH(20, 20, w, h), h / 2, h / 2, skia.Paint(AntiAlias=True, Color=color(pal["accent"])))
        _line(cv, text, font, size, 20 + w / 2, 20 + h / 2, pal["ink"])
    return C.draw(w + 40, h + 40, go)


def _tear_line(n, seed):
    x = np.linspace(-0.5, 0.5, n, dtype=np.float32)
    return (-0.10 * x + 0.05 * np.sin(x * 5.2 + 0.4 + seed) + 0.012 * np.sin(x * 23 + seed)) * n


@lru_cache(8)
def strip(width, height, pal):
    """A torn strip of paper across the picture, for type in ink."""
    n = int(width)
    up, lo = _tear_line(n, 0.0) * 0.5, _tear_line(n, 0.6) * 0.5
    top = int(max(-up.min(), 0) + 40)
    h = int(top + height + max(lo.max(), 0) + 40)
    y = np.arange(h, dtype=np.float32)[:, None]
    a = np.clip(y - (top + up)[None], 0, 1) * np.clip((top + height + lo)[None] - y, 0, 1)
    edge = 1 - np.clip(np.minimum(y - (top + up)[None], (top + height + lo)[None] - y) / 12, 0, 1)  # the white core of torn paper
    g = np.linspace(0, 1, n, dtype=np.float32)[None, :, None]
    c = C.rgb(pal["accent"]) * (1 - g) + C.rgb(pal["accent2"]) * g
    c = c * (1 - 0.92 * edge[..., None]) + C.rgb(pal["paper"]) * 0.92 * edge[..., None]
    return np.dstack([np.broadcast_to(c, (h, n, 3)), a]).astype(np.float32), top + height / 2 - h / 2


# --- the person ---------------------------------------------------------------------------------------

def _relief(l, reach):
    return np.clip(l + 0.35 * (l - cv2.GaussianBlur(l, (0, 0), reach)), 0, 1) ** 0.8


def exposure(rgb, alpha, box):
    """(darkest, lightest) value of the person, for a print that does not change brightness from frame to frame."""
    H, W = rgb.shape[:2]
    y0, y1, x0, x1 = int(box[1] * H), int(box[3] * H), int(box[0] * W), int(box[2] * W)
    c = cv2.resize(rgb[y0:y1, x0:x1], (max(8, round(250 * (x1 - x0) / (y1 - y0))), 250), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    a = cv2.resize(cv2.resize(alpha.astype(np.float32), (W, H))[y0:y1, x0:x1], c.shape[1::-1])
    l = _relief(C.lum(c), 10)[a > 0.8]
    if l.size < 50:
        return 0.09, 0.82
    lo, hi = np.percentile(l, (3, 97))
    return round(float(lo), 3), round(float(max(hi, lo + 0.25)), 3)


def cut_out(rgb, alpha, box, tone, pal, unit=1.0, height=1000):
    """The person as a black and white print with a paper edge, `height` units tall. box: part of the source picture (0-1).

    Returns (picture, scale to draw it at).
    """
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = int(box[0] * W), int(box[1] * H), int(math.ceil(box[2] * W)), int(math.ceil(box[3] * H))
    r = min(1.0, max(0.4, unit * 1.2))  # no finer than the picture being made
    k = height * r / (y1 - y0)
    size = (max(8, round((x1 - x0) * k)), round(height * r))
    c = cv2.resize(rgb[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC).astype(np.float32) / 255
    ah, aw = alpha.shape
    a = alpha[int(box[1] * ah):int(math.ceil(box[3] * ah)), int(box[0] * aw):int(math.ceil(box[2] * aw))].astype(np.float32)
    a = cv2.resize(a, size, interpolation=cv2.INTER_CUBIC)
    a = np.clip((cv2.GaussianBlur(a, (0, 0), 2.5 * r) - 0.45) * 5, 0, 1)
    a[:, :3] = a[:, -3:] = 0
    l = _relief(C.lum(c), 40 * r)
    p = C.halftone(np.dstack([l, l, l, a]).astype(np.float32), max(3.2, 7 * r), ink=pal["ink"], paper=pal["paper"], contrast=1.05, gamma=0.72, tone=0.62, span=tuple(tone))
    return C.cut(p, max(3, round(8 * r)), pal["paper"]), 1 / r


def footage_print(rgb, box, pal, unit=1.0):
    """The footage itself as a photograph with a paper border."""
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = (int(v * s) for v, s in zip(box, (W, H, W, H)))
    r = min(1.0, max(0.4, unit * 1.2))
    k = min(900 / (x1 - x0), 1040 / (y1 - y0)) * r
    c = cv2.resize(rgb[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    b = max(4, round(26 * r))
    im = np.empty((c.shape[0] + 2 * b, c.shape[1] + 2 * b, 4), np.float32)
    im[..., :3], im[..., 3] = C.rgb(pal["paper"]), 1
    im[b:-b, b:-b, :3] = c.astype(np.float32) / 255
    return np.pad(im, ((3, 3), (3, 3), (0, 0))), 1 / r


def person(L, px, unit, size):
    """The cut-out a scene shows, from (source, picture, matte) as they are in the footage."""
    source, rgb, alpha = px
    if L["kind"] not in ("speaker", "photo") or rgb is None or source not in L["box"]:
        return None
    pal = Pal(L["colors"])
    if L["kind"] == "speaker" and alpha is not None:
        return cut_out(rgb, alpha, L["box"][source], L["tone"], pal, unit)
    return footage_print(rgb, L["box"][source], pal, unit)


def needs_before(L, t): return L.get("enter") == "tear" and t < 0.5
def needs_matte(L): return L["kind"] == "speaker"
def moving(q): return False
def word_at(L, q, t, size): return word_box(q)


# --- moves ----------------------------------------------------------------------------------------------

def pop(w, im, x, y, t, t0, scale=1.0, rot=0, spin=25, dur=0.34, **k):
    if t >= t0:
        p = P(t, t0 - 1 / FPS, dur, "out_back")
        w.add(im, x, y, scale=scale * p, rot=rot + spin * (1 - p), **k)


def shake(t, t0, amp=14, d=0.3):
    k = max(0, 1 - (t - t0) / d) ** 2 if t >= t0 else 0
    return amp * k * math.sin(t * 95), amp * k * math.cos(t * 81)


@lru_cache(512)
def _size(text, font, size, width):
    return min(size, fit_size(text, font, width, 9999, 1.0, wrap=False))


def sized(q):
    """A line of type at the size it is drawn: smaller than asked when a changed text would not fit its place."""
    return {**q, "size": _size(q["text"], q["font"], q["size"], q["width"])} if q.get("width") else q


def draw_word(w, q, t, dur, pal, y=None):
    """One line of type on its own time. slam: a word to remember. wipe: opens from its first letter, so Arabic stays joined."""
    t0, end = q["t"], q.get("end", dur + 9)
    if t < t0 - 1e-6 or t > end + 0.14:
        return
    x, y, accent = q["x"], q["y"] if y is None else y, q.get("tone", "light") == "accent"
    im = button(q["text"], q["font"], q["size"], pal) if q.get("button") else words_px(q["text"], q["font"], q["size"], q.get("tone", "light"), pal)
    out = P(t, end, 0.14, "in_cubic")
    k = {"glow": 0 if q.get("tone") == "ink" else q.get("glow", 0.55 if q["move"] == "slam" else 0.38), "tint": pal["accent2"] if accent or q.get("button") else None, "shadow": 0 if q.get("tone") == "ink" else 0.55}
    if q["move"] == "slam":
        p, d = P(t, t0, 0.30, "out_expo"), t - t0
        s = mix(1.9, 1, p) * (1 + 0.05 * math.sin(min(d, 1.2) / 1.2 * math.pi)) * (1 + 0.5 * out)
        w.add(im, x, y, scale=s, alpha=min(1, (d + 1 / FPS) / 0.12) * (1 - out), blur=26 * (1 - p) ** 1.5 + 22 * out, **k)
    else:
        p = (t - t0 + 1 / FPS) / 0.34
        if p < 1:
            im = im.copy()
            xs = np.linspace(0, 1, im.shape[1], dtype=np.float32)
            im[..., 3] *= C._smooth((p * 1.3 - ((1 - xs) if cached(q["text"], q["font"], q["size"], None, "center").rtl else xs)) / 0.3)
        w.add(im, x, y + 24 * (1 - P(t, t0, 0.34)) + 60 * out, alpha=1 - out, **k)
    if q.get("mark") and t > t0 + 0.28 and not out:
        a, b, c, d = cached(q["text"], q["font"], q["size"], None, "center").bounds
        rx, ry = (c - a) / 2 + 70, (d - b) / 2 + 62
        p, seed = P(t, t0 + 0.28, 0.45, "in_out_cubic"), boil(t, 3)
        if q["mark"] == "ellipse":
            pts = C.ellipse_points(rx + 40, ry + 40, rx, ry)
            w.add(C.sketch(pts[:max(3, int(len(pts) * p))], 2 * rx + 80, 2 * ry + 80, 11, pal["paper"], seed), x, y, glow=0.4)
        else:
            pts = [(40 + 2 * (rx - 70) * i / 10, 50 + 9 * math.sin(i * 0.9)) for i in range(11)][::-1]
            w.add(C.sketch(pts[:max(3, int(11 * p))], 2 * rx - 60, 100, 13, pal["accent"], seed), x, y + (d - b) / 2 + 44, glow=0.4, tint=pal["accent2"])


# --- one scene ---------------------------------------------------------------------------------------

def free(L, x, y, r):
    """No line of type of the scene comes within r of a point: shapes behind letters make them hard to read."""
    return all(math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3])) > r for b in map(word_box, L.get("words", [])))


def _props(w, L, t, S, pal, img):
    """Things that come out from behind the person."""
    ax, ay, s = S["art"]
    paper = C._mix(pal["paper"], pal["lit"], 0.12)
    for i, (sd, x, y, r) in enumerate(((1, -420, -410, 10), (7, 450, -490, 30), (3, 505, 40, 60))):
        if not free(L, ax + x * s, ay + y * s, 150 * s):
            continue
        p = P(t, 0.06 + 0.04 * i, 0.5, "out_back")
        w.add(star(sd + L.get("seed", 0) % 5, paper), ax + x * s * p, ay + y * s * p, 0.1, 1.05 * s * p, r + 5 * t + 60 * (1 - p), shadow=0.4)
    for i, item in enumerate(L.get("props", [])[:2]):
        p, sg = P(t, 0.10 + 0.06 * i, 0.5, "out_back"), (-1, 1)[i]
        im = img(item, i == 0)
        w.add(im, ax + sg * 335 * s * p, ay + mix(100, -285, p) * s + 8 * math.sin(t * 1.3 + i), 0.05, 0.60 * s * p, sg * 19 * p + 1.5 * math.sin(t + i), shadow=0.5)


def _extras(w, L, t, S, pal):
    ax, ay, s = S["art"]
    if (q := L.get("phone")) and t > q["t"]:
        d = t - q["t"]
        grown = tuple(int(round(10 * P(d, 0.45 + 0.42 * i, 0.2))) for i in range(len(q["lines"])))
        p = P(d, 0, 0.5, "out_back")
        w.add(phone(tuple(q["lines"]), grown, L["small"], pal), ax + mix(-900, -345, p) * s, ay + 330 * s + 5 * math.sin(t * 1.5), -0.05, 0.60 * s, mix(-50, -11, p) + math.sin(t * 1.1), shadow=0.6, glow=0.12)
    if (q := L.get("tag")) and t > q["t"]:
        d = t - q["t"]
        p = P(d, 0, 0.45, "out_back")
        w.add(tag(q["text"], L["font"], pal), ax + mix(800, 318, p) * s, ay + 370 * s, -0.08, 0.60 * s, 10 + 40 * (1 - p) + 5 * math.exp(-3 * d) * math.sin(14 * d), shadow=0.55, glow=0.3, tint=pal["accent2"])


def paint(L, t, size, unit=1.0, person=None, image=None, words=True, cover=False, dust=(), still=False):
    """Draw scene L at t seconds from its start. person: (picture, scale) for scenes that show footage. Returns (World, camera effects)."""
    W, H = size
    S, pal, dur = stage(W, H), Pal(L["colors"]), L["end"] - L["start"]
    e, x = 1 - P(t, 0, 0.55, "out_expo"), P(t, dur - 0.28, 0.28, "in_cubic")
    enter, leave = (None, None) if still else (L.get("enter"), L.get("leave"))
    e, x = e if enter else 0, x if leave else 0
    cx, cy, z = 14 * math.sin(t * 0.8), S["lift"] + 10 * math.sin(t * 0.55 + 1), S["zoom"] * (1 + 0.05 * t / max(dur, 1))
    fx = {"zoom": 0.0, "move": [0.0, 0.0], "light": 1.0}
    far = 1.2 * max(W, H) / S["zoom"]
    if enter == "open":
        z, fx["zoom"], fx["light"] = z * (1 + 0.5 * e), 0.25 * e, 1 + 0.5 * e
    elif enter == "zoom":
        z, fx["zoom"], fx["light"] = z * mix(1, 0.35, e), 0.45 * e, 1 + 1.2 * e
    elif enter == "whip":
        cy, fx["move"][1], fx["light"] = cy - far * 0.6 * e, 170 * e, 1 + 0.3 * e
    elif enter == "side":
        cx, fx["move"][0] = cx + far * 0.6 * e, 150 * e
    if leave == "zoom":
        cx, cy = mix(cx, S["art"][0], min(1, 2 * x)), mix(cy, S["art"][1], min(1, 2 * x))
        z, fx["zoom"], fx["light"] = z * (1 + 3.4 * x), max(fx["zoom"], 0.5 * x), fx["light"] + 1.2 * x
    elif leave == "whip":
        cy, fx["move"][1] = cy + far * 0.75 * x, max(fx["move"][1], 190 * x)
    elif leave == "side":
        cx, fx["move"][0] = cx - far * 0.75 * x, max(fx["move"][0], 170 * x)
    for q in L.get("words", []):
        if q["move"] == "slam" and not still:
            dx, dy = shake(t, q["t"] + 0.05, 13)
            cx, cy = cx + dx, cy + dy
            fx["light"] += 0.35 * max(0, 1 - abs(t - q["t"] - 0.06) / 0.08)
    w = C.World(round(W * unit), round(H * unit), (cx, cy, z), pal["deep"], pal["lit"], unit=unit, cover=cover)
    ax, ay, s = S["art"]
    kind, paper = L["kind"], C._mix(pal["paper"], "#c8b88a", 0.25)
    marks = [i["t"] for i in L.get("items", [])] if kind == "list" else []
    now = sum(t >= m for m in marks)

    def img(item, back=False):
        if "asset" in item:
            return image(item["asset"], pal, True)
        return laptop(item.get("body", "#c9ced8"), tuple(item.get("screen", ("#2a5bd7", "#e9d5ff"))), back, pal)

    if kind in ("speaker", "photo"):
        _props(w, L, t, S, pal, img)
        if person is not None:
            im, k = person
            p, big = P(t, -0.04, 0.5, "out_back") if enter else 1, L.get("scale", 1.0)
            w.add(im, ax + L.get("x", 0) * s, ay + (70 + 700 * (1 - p)) * s, scale=k * 0.90 * s * big, rot=L.get("tilt", 0) - 6 * (1 - p) + (0.8 * math.sin(t * 0.9) if kind == "photo" else 0), glow=0.10, shadow=0.6,
                  smear=(0, 120 * max(0, 1 - t / 0.16)) if enter else (0, 0))
        _extras(w, L, t, S, pal)
    elif kind == "word":
        tx, ty = S["centre"][:2]
        for i, (sd, X, y, r) in enumerate(((2, -430, -560, 20), (5, 470, 560, 50), (3, 430, -640, 5))):
            if free(L, X * s, y * s, 130 * s):
                pop(w, star(sd, paper), X * s, y * s, t, 0.1 + 0.08 * i, 0.8 * s, r + 5 * t, z=0.1, shadow=0.4)
        for sd, c, X, y, r, d in ((5, pal["paper"], 400, -300, 6, 0.3), (9, pal["accent"], -420, 380, -12, 0.45)):
            if t > d and free(L, X * s, y * s, 120 * s):
                w.add(scrawl(boil(t, sd), c), X * s, y * s, 0.1, 0.6 * s, r, glow=0.2)
        if L.get("strip"):
            im, off = strip(round(1.35 * W / S["zoom"]), 430, pal)
            p = 1 if L.get("enter") == "tear" else P(t, 0.02, 0.45, "out_back")
            w.add(im * np.array([1, 1, 1, min(1, p)], np.float32), tx + 900 * (1 - min(p, 1)), ty - off, scale=mix(0.8, 1, p), glow=0.30, tint=pal["accent2"], shadow=0.5)
    elif kind == "products":
        items = L["items"]
        turns = [0.42 if len(items) > 1 else 0.0, *L.get("turns", [])]
        n = sum(t >= q for q in turns)
        swap = len(items) > 1 and n == 0
        i = int(t / 0.105) if swap else max(0, n - 1)
        since = (t % 0.105) / 0.105 if swap else P(t, turns[max(0, n - 1)], 0.3)
        for sd, X, y, d in ((1, -470, -430, 0.1), (2, -485, 235, 0.2), (3, 470, -400, 0.3)):
            if free(L, ax + X * s, ay + y * s, 130 * s):
                pop(w, star(sd, paper), ax + X * s, ay + y * s, t, d, 0.8 * s, 20 * sd + 5 * t, z=0.1, shadow=0.4)
        w.add(scrawl(boil(t, 5), pal["accent"]), ax + 430 * s, ay + 190 * s, 0.1, 0.55 * s, 6, alpha=float(t > 0.35), glow=0.2)
        if len(items) > 1 and not swap:
            f = P(t, turns[0], 0.45, "out_back")
            for j, sg in ((i + 1, -1), (i + 2, 1)):
                if j - i < len(items) or sg == -1:
                    w.add(img(items[j % len(items)], True), ax + 300 * sg * f * s, ay + mix(0, -330, f) * s, 0.25, 0.66 * s, 20 * sg * f + 2 * math.sin(t + sg), blur=1.2, shadow=0.4)
        w.add(img(items[i % len(items)]), ax, ay + 40 * s + 8 * math.sin(t * 1.5), scale=0.90 * s * (1 + 0.12 * (1 - since)), rot=((-7, 5, -3, 8, 0)[i % 5] if swap else 0) + 1.2 * math.sin(t * 1.3), glow=0.14, shadow=0.65)
        _extras(w, L, t, S, pal)
    elif kind == "list":
        for m in marks:
            dx, dy = shake(t, m, 9, 0.25)
        for sd, X, y in ((4, -500, -780), (6, 520, 830)):
            pop(w, star(sd, paper), X * S["ring"][0] / 412, y * S["ring"][1] / 640, t, 0.2, 0.85, 10 + 6 * t, z=-0.1, shadow=0.4)
        rx, ry = S["ring"]
        labels = [i["text"] for i in L["items"]]
        n = max(6, len(labels)) if len(labels) in (2, 3, 6) else len(labels) + (len(labels) < 5) * len(labels)
        r = P(t, 0.02, 0.7, "out_back") if enter else 1
        turn = -0.22 - 1.1 * (1 - P(t, 0, 1.2, "out_expo")) + t * 0.42
        for j in sorted(range(n), key=lambda j: math.sin(-math.pi / 2 + turn + j * 2 * math.pi / n)):
            g, k = -math.pi / 2 + turn + j * 2 * math.pi / n, j % len(labels)
            sn, cs, hot = math.sin(g), math.cos(g), now == k + 1
            hit = max(0, 1 - (t - marks[k]) / 0.35) if t >= marks[k] else 0
            size_ = (0.42 + 0.24 * sn * sn) * (6 / n) ** 0.5 * (0.9 if n > 6 else 1) * (0.3 + 0.7 * r) * min(1, ry / 520 + 0.1)
            w.add(chip(labels[k], L["font"], pal, hot, L.get("electronic", False)), cs * rx * r, (40 * (ry > 600) + sn * ry) * r, scale=size_ * (1 + 0.28 * hit), rot=cs * 10 + 10 * math.sin(t + j),
                  glow=(0.45 + 0.6 * hit) if hot else 0.08, tint=pal["accent2"] if hot else None, shadow=0.55)
    elif kind == "place":
        far_, near = towers(pal)
        for i, im in enumerate(far_):
            w.add(im, ax, ay + (150 + 500 * (1 - P(t, 0.1 + 0.08 * i, 0.6))) * s, 0.12, s, alpha=0.8, blur=1.5)
        for i, im in enumerate(near):
            w.add(im, ax, ay + (150 + 900 * (1 - P(t, 0.05 + 0.12 * i, 0.65, "out_back"))) * s, scale=0.95 * s, glow=0.1, shadow=0.4)
        d = t - 0.75
        if d > -0.05:
            y = -330 - 900 * (1 - P(d, -0.05, 0.2, "in_cubic")) - (60 * abs(math.sin(d * 9)) * math.exp(-5 * (d - 0.15)) if d > 0.15 else 0)
            if d > 0.15:
                w.add(C.sketch(C.ellipse_points(300, 90, 260, 62), 600, 180, 10, pal["accent"], boil(t, 8), 2.4), ax + 10 * s, ay - 105 * s, scale=0.7 * s * (1 + 0.5 * (1 - P(d, 0.15, 0.4, "out_expo"))), glow=0.5)
            w.add(pin(pal), ax + 10 * s, ay + y * s, scale=0.82 * s, glow=0.7, tint=pal["accent2"], shadow=0.6, smear=(0, 90 * max(0, 1 - abs(d - 0.07) / 0.1)))
    elif kind == "card":
        if L.get("logo") or L.get("items"):
            im = image(L["logo"], pal, False) if L.get("logo") else img(L["items"][0])
            p = P(t, 0.05, 0.5, "out_back")
            w.add(im, ax, ay - 90 * s + 8 * math.sin(t * 1.3) + 200 * (1 - p), scale=0.80 * s * p, glow=0.12, shadow=0.6)
        for sd, X, y in ((1, -450, -560), (6, 480, 130)):
            if free(L, ax + X * s, ay + y * s, 125 * s):
                pop(w, star(sd, paper), ax + X * s, ay + y * s, t, 0.25, 0.7 * s, 10 * sd + 6 * t, z=0.1, shadow=0.4)
    if L.get("shade"):  # type at the foot of a picture stands on darkness
        w.add(_shade(pal["deep"]), S["type"][0], S["type"][1] + 230, alpha=0.92 * P(t, 0.2, 0.3))
    if words:
        for q in L.get("words", []):
            draw_word(w, sized(q), t, dur, pal)
    dot = speck()
    for i, (px, py, k, r, b) in enumerate(dust):  # light particles
        w.add(dot, px + 12 * math.sin(t * 0.9 + i * 1.7), py - 10 * math.sin(t * 0.7 + i * 1.7), scale=k, rot=r + 14 * math.sin(t * 0.8 + i), blur=b,
              alpha=0.65 if b else 0.7 + 0.3 * math.sin(t * (3 + i % 4) + i), glow=0.4 if b else 0.8)
    fx["move"] = tuple(fx["move"])
    return w, fx


@lru_cache(4)
def _shade(c):
    return C.draw(2400, 1400, lambda cv: cv.drawRect(skia.Rect.MakeWH(2400, 1400), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 480)], [color(c, 0), color(c, 1)]))))


@lru_cache(64)
def _dust(key, size, near, count):
    """Places for light particles that stay empty for the whole scene. Next to a letter a particle would read as one of its dots."""
    L, (W, H), u = json.loads(key), size, 0.25
    dur, box = L["end"] - L["start"], np.ones((250, max(8, round(250 * L.get("ratio", 0.9))), 4), np.float32)
    used = 0
    for t in sorted({min(dur * 0.98, q) for q in (0.6, dur * 0.35, dur * 0.6, dur * 0.85, dur, *(q["t"] + 0.45 for q in L.get("words", [])))}):
        w, _ = paint(L, t, size, u, (box, 4.0) if L["kind"] in ("speaker", "photo") else None, lambda *_: np.ones((820, 940, 4), np.float32), cover=True, still=True)
        used = np.maximum(used, w.cover)
    free = cv2.distanceTransform((used < 0.05).astype(np.uint8), cv2.DIST_L2, 3) / u
    S, rng, out = stage(W, H), np.random.default_rng(30 + L.get("seed", 0)), []
    room = 100 * S["zoom"] / 0.9
    for big, n in ((1, near), (0, count)):
        for _ in range(n):
            for _ in range(500):
                x, y = rng.uniform(0.015, 0.985) * W, rng.uniform(0.02, 0.98) * H
                ux, uy = (x - W / 2) / S["zoom"], (y - H / 2) / S["zoom"] + S["lift"]
                if free[min(int(y * u), used.shape[0] - 1), min(int(x * u), used.shape[1] - 1)] > room * (1.05 if big else 1) and all(math.hypot(ux - q[0], uy - q[1]) > 185 for q in out):
                    out.append((ux, uy, 1.3 if big else rng.uniform(0.12, 0.30), rng.uniform(0, 180), 9 if big else 0))
                    break
    return tuple(out)


def dust(L, size, near=1, count=12):
    # only what changes the picture is part of the key
    return _dust(json.dumps(L, sort_keys=True), tuple(size), near, count) if L.get("dust", True) else ()


def last_picture(L, size, unit=1.0, person=None, image=None, words=True):
    """What a scene leaves behind, for the scene that tears it open."""
    w, _ = paint(L, L["end"] - L["start"] - 1e-3, size, unit, person, image, words, dust=dust(L, size))
    return np.clip(w.px, 0, 1)


def frame(L, t, size, unit=1.0, person=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of scene L at t seconds from its start. before: last_picture() of the scene that this one tears open."""
    w, fx = paint(L, t, size, unit, person, image, words, dust=dust(L, size))
    dur, n = 0.5, int(round(t * FPS))
    if L.get("enter") == "tear":
        fx["negative"] = n == 0
        fx["split"] = 0.006 * max(0.0, 1 - t / 0.3)
        fx["light"] *= 1 + 0.9 * max(0.0, 1 - abs(t - 0.06) / 0.10)
        if before is not None and t < dur:  # the old scene is paper: it rips along a wave and its halves leave
            p = P(t, 0, dur, "in_cubic") * 0.9 + 0.1 * P(t, 0, 0.12)
            hh, ww = w.px.shape[:2]
            line = hh * 0.46 + _tear_line(ww, 0.0) * 0.6
            gap = p * (hh * 0.62 + 0.08 * ww)
            y = np.arange(hh, dtype=np.float32)[:, None]
            edge = max(3.0, 16 * unit)
            for sg in (-1, 1):
                a = np.clip((line[None] - y) * -sg + 0.5, 0, 1)
                core = a * (1 - np.clip((line[None] - y) * -sg / edge, 0, 1))
                half = np.dstack([before * (1 - 0.9 * core[..., None]) + C.rgb(L["colors"]["paper"]) * 0.9 * core[..., None], a]).astype(np.float32)
                m = cv2.getRotationMatrix2D((ww / 2, hh / 2), -sg * 5 * p, 1)
                m[1, 2] += sg * gap
                half[..., :3] *= half[..., 3:]
                half = cv2.warpAffine(half, m.astype(np.float32), (ww, hh))
                shade = cv2.GaussianBlur(half[..., 3], (0, 0), 24 * unit)[..., None]
                w.px = w.px * (1 - 0.5 * shade * (1 - half[..., 3:])) * (1 - half[..., 3:]) + half[..., :3]
    return C.finish(w, seed=n // 2 + seed, **fx)[..., ::-1]


def problems(L):
    """What is wrong with a scene's settings, in words."""
    out = []
    if L["kind"] not in KINDS:
        out.append(f"unknown kind of scene '{L['kind']}' (use {', '.join(KINDS)})")
    out += [f"colors has no '{c}'" for c in ("accent", "accent2", "lit", "deep", "ink", "paper") if c not in L["colors"]]
    for i, q in enumerate(L["words"]):
        if miss := [k for k in ("text", "font", "size", "x", "y", "t", "move") if k not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
    if L["kind"] in ("list", "products") and not L.get("items"):
        out.append("has no items")
    if L["kind"] == "list" and any("t" not in i or "text" not in i for i in L.get("items", [])):
        out.append("every item needs text and t")
    if L["kind"] in ("speaker", "photo") and not L.get("box"):
        out.append("does not say which part of the footage to show (box)")
    return out


def assets(L):
    return [i["asset"] for i in [*L.get("items", []), *L.get("props", [])] if "asset" in i] + ([L["logo"]] if L.get("logo") else [])


# --- for the director and the checks ---------------------------------------------------------------------

def word_box(q):
    """[left, top, right, bottom] of a line in scene units."""
    q = sized(q)
    a, b, c, d = cached(q["text"], q["font"], q["size"], None, "center").bounds
    m = (0.75 * q["size"], 0.4 * q["size"]) if q.get("button") else (0, 0)
    return [q["x"] - (c - a) / 2 - m[0], q["y"] - (d - b) / 2 - m[1], q["x"] + (c - a) / 2 + m[0], q["y"] + (d - b) / 2 + m[1]]


def to_frame(box, size, grow=1.05):
    """Scene units to frame pixels, at the closest the camera comes while the scene stands."""
    S = stage(*size)
    z = S["zoom"] * grow
    return [size[0] / 2 + box[0] * z, size[1] / 2 + (box[1] - S["lift"]) * z, size[0] / 2 + box[2] * z, size[1] / 2 + (box[3] - S["lift"]) * z]


def lines(rows, area, big=330, small=190):
    """Place one or two lines of type in an area (x, y, width, height), so that together they stand in its middle.

    rows: [{"text", "font", "main": bool}]. Returns [{"size", "x", "y", "width"}].
    """
    x, y, w, h = area
    gap = 30 if len(rows) > 1 else 0
    share = [0.63 if q["main"] else 0.37 for q in rows] if len(rows) > 1 else [1.0]
    sizes = [min(big if q["main"] else small, fit_size(q["text"], q["font"], w, (h - gap) * k, 1.0, wrap=False)) for q, k in zip(rows, share)]
    ink = [cached(q["text"], q["font"], s, None, "center").bounds for q, s in zip(rows, sizes)]
    high = [b[3] - b[1] for b in ink]
    at, out = y - (sum(high) + gap) / 2, []
    for s, k in zip(sizes, high):
        out.append({"size": round(s, 1), "x": x, "y": round(at + k / 2, 1), "width": w})
        at += k + gap
    return out


def person_box(L, size):
    """Where the cut-out of a speaker stands, in scene units: [left, top, right, bottom]; nothing if none shows. Its picture is 1000 units tall before scaling."""
    if L["kind"] != "speaker":
        return None
    ax, ay, s = stage(*size)["art"]
    k, hw = 0.90 * s * L.get("scale", 1.0), 500 * L.get("ratio", 0.9)
    x, y = ax + L.get("x", 0) * s, ay + 70 * s
    return [x - hw * k, y - 500 * k, x + hw * k, y + 500 * k]
