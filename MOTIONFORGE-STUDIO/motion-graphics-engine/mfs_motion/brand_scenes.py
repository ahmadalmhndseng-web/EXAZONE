"""The scenes of the brand motion style: flat brand colours, one large word, one cut-out, and a new way out of every scene.

One timeline layer of type "motion" is one scene that fills the frame. Positions are in units from the middle of the picture (x right,
y down); the short side of the frame is 1080 units. Times inside a scene are seconds from its start. Curves are given at 30 frames
a second, as they were measured on the reference, and hold at any rate.
"""
import math
from functools import lru_cache

import cv2
import numpy as np
import skia
from scipy.interpolate import PchipInterpolator

from mfs_core.paths import PROPS
from mfs_type.draw import color
from mfs_type.layout import cached, fit_size

from . import collage_scenes
from .collage_scenes import sized, word_box
from .ease import clamp
from .ease import progress as P

KINDS = ("reveal", "card", "flat", "arch", "turn", "word", "scroll", "dots", "wall", "ring", "jump", "end")
FOOTAGE = ("reveal", "card")  # they show the footage itself, with the person as a layer in front of the type
GREY = ("flat", "turn", "scroll")  # they show the cut-out in black and white
ENTER, LEAVE = ("cut", "spin", "doors", "peel", "iris"), ("cut", "whip", "dive", "spin", "zoom", "shrink")
ACTS = ("ache", "talk", "hop", "float")
GROUND = ("light", "main", "hot")  # what a word scene stands on; the last two take white type
COLOURS = ("main", "hot", "deep", "night", "light", "ink")
LAST = {"whip": 0.12, "dive": 0.68, "spin": 0.40, "zoom": 0.10, "shrink": 0.27}  # how long each way out takes
# name: (where it stands, width of the frame it takes, shown in black and white)
THINGS = {"keys": ("left", 0.80, True), "cash": ("right", 0.86, True), "megaphone": ("foot", 0.44, True), "astronaut": ("stand", 0.62, False),
          "tower": ("foot", 0.80, False), "flats": ("foot", 1.02, False)}
FACES = ("face-sad", "face-happy", "face-neutral")


# --- tools --------------------------------------------------------------------------------------------

_curves = {}


def k(f, keys):
    """The value at frame f on a smooth curve through {frame: value}."""
    i = tuple(keys.items())
    if i not in _curves:
        x, y = zip(*sorted(i))
        _curves[i] = x[0], x[-1], PchipInterpolator(x, y), y
    a, b, p, y = _curves[i]
    return float(y[0] if f <= a else y[-1] if f >= b else p(f))


def paint(c, a=1.0, **kw): return skia.Paint(AntiAlias=True, Color=color(c, a), **kw)
def blurred(c, a, r): return paint(c, a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r))
def rect(x0, y0, x1, y1): return skia.Rect.MakeLTRB(x0, y0, x1, y1)


class at:
    """with at(canvas, x, y, scale, angle): draw around a point."""
    def __init__(self, c, x=0.0, y=0.0, scale=1.0, angle=0.0, px=0.0, py=0.0):
        self.c, self.v = c, (x, y, scale, angle, px, py)

    def __enter__(self):
        x, y, s, r, px, py = self.v
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(r)
        self.c.scale(s, s)
        self.c.translate(-px, -py)

    def __exit__(self, *_):
        self.c.restore()


NEAR, FAR = skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def put(c, im, r, a=1.0, soft=False):
    big = r.width() * abs(c.getTotalMatrix().getScaleX() or 1) > im.width() * 1.05
    c.drawImageRect(im, r, NEAR if big and not soft else FAR, skia.Paint(AntiAlias=True, Alphaf=clamp(a)))


# --- where things go ------------------------------------------------------------------------------------

def stage(w, h):
    """Layout for a frame: half its size, areas for type (middle x, middle y, width, height), and where the cut-out stands (middle x, top)."""
    z = min(w, h) / 1080
    hw, hh = w / z / 2, h / z / 2
    S = {"zoom": z, "lift": 0, "hw": hw, "hh": hh, "wide": w > 1.15 * h}
    if S["wide"]:
        return {**S, "type": (0.46 * hw, 10, 0.90 * hw, 620), "low": (0, 330, 1.7 * hw, 240), "centre": (0, 10, 1.6 * hw, 660), "figure": (-0.47 * hw, -0.80 * hh)}
    if h > 1.5 * w:
        return {**S, "type": (0, -455, 930, 500), "low": (0, 505, 930, 380), "centre": (0, -30, 930, 820), "figure": (0, -165)}
    return {**S, "type": (0, -0.50 * hh, 930, 0.62 * hh), "low": (0, 0.60 * hh, 930, 0.50 * hh), "centre": (0, 10, 930, 1.35 * hh), "figure": (0, -0.14 * hh)}


def layout(L, size):
    """The stage of one scene. In a wide frame "flip" puts the cut-out on the right and the type on the left."""
    S = stage(*size)
    return {**S, "figure": (-S["figure"][0], S["figure"][1])} if L.get("flip") and S["wide"] else S


def figure_rect(L, S, ratio=None):
    """Where the cut-out stands when it has settled: (left, top, right, bottom). ratio: width over height of the picture."""
    x, top = S["figure"]
    hw, hh, half = S["hw"], S["hh"], S["hw"] * (0.52 if S["wide"] else 1)
    fig = L.get("figure")
    if L.get("kind") == "end":  # below the cards
        room = L.get("foot", 0.3) * 2 * hh - 50
        h = min(room, 1.3 * half / (ratio or 1.0))
        return -h * (ratio or 1) / 2, hh - 50 - h, h * (ratio or 1) / 2, hh - 50
    if fig == "person":  # stands on the edge of the frame; where the footage cut an arm off, the cut lies outside the frame
        ratio, (left, right) = L.get("ratio", 0.9), L.get("edges", (False, False))
        h = max(hh - top + 40, (2 * hw + 24) / ratio if left and right and not S["wide"] else 0)
        if h * ratio > 2.5 * half:
            h = 2.5 * half / ratio
        w = h * ratio
        if left and right or not (left or right):
            x0 = x - w / 2
        else:
            x0 = min(x - w / 2, -hw - 12) if left else max(x - w / 2, hw + 12 - w)
        y0 = max(top, hh + 40 - h)
        return x0, y0, x0 + w, y0 + h
    ratio = ratio or 1.0
    if isinstance(fig, dict) and fig.get("prop") in THINGS:
        where, share, _ = THINGS[fig["prop"]]
        room = hh - top
        w = share * 2 * half
        if where in ("left", "right"):  # arms that reach in from the side
            w = min(w, 0.86 * room * ratio)
            h, side = w / ratio, 1 if where == "right" else -1
            edge = side * (hw if not S["wide"] else hw) + side * 0.06 * w
            if S["wide"]:
                edge = -hw - 0.06 * w if where == "left" else x + 0.55 * w
            y0 = top + (room - h) * 0.42
            return (edge - w, y0, edge, y0 + h) if side > 0 else (edge, y0, edge + w, y0 + h)
        if where == "stand":
            h = min(w / ratio, 0.86 * room)
            return x - h * ratio / 2, hh - 0.07 * room - h, x + h * ratio / 2, hh - 0.07 * room
        w = max(w, (room + 60) * ratio) if where == "foot" else w
        return x - w / 2, top, x + w / 2, top + w / ratio
    h = min(0.80 * (hh - top), 1.7 * half / ratio)  # a product hangs in the middle of its room
    y = (top + hh) / 2 - 0.03 * hh
    return x - h * ratio / 2, y - h / 2, x + h * ratio / 2, y + h / 2


def person_box(L, size):
    """Where the part of the footage named by "box" lies in the settled picture, or nothing if no person shows."""
    S = layout(L, size)
    if L["kind"] in FOOTAGE:
        return [-S["hw"], -S["hh"], S["hw"], S["hh"]]
    return list(figure_rect(L, S)) if L.get("figure") == "person" else None


def to_frame(box, size, grow=1.03):
    """Units to frame pixels, at the closest the camera comes while the scene stands."""
    z = stage(*size)["zoom"] * grow
    return [size[0] / 2 + box[0] * z, size[1] / 2 + box[1] * z, size[0] / 2 + box[2] * z, size[1] / 2 + box[3] * z]


# --- pictures --------------------------------------------------------------------------------------------

def _image(px):
    """Premultiplied RGBA, 0 to 1, as an image."""
    return skia.Image.fromarray(np.ascontiguousarray((np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8)), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()


def _pixels(im):
    return im.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType).astype(np.float32) / 255


def _grey(px, tone=None):
    """Black and white with full contrast. tone: (darkest, lightest) value, so that it does not change from frame to frame."""
    g, a = px[..., :3] @ np.float32([0.30, 0.59, 0.11]), px[..., 3]
    if tone:
        g = np.clip((g - tone[0] * a) / max(tone[1] - tone[0], 0.2), 0, 1) * 0.94 + 0.03 * a
    return np.dstack([g, g, g, a])


@lru_cache(32)
def thing(name, grey=False):
    im = skia.Image.open(str(PROPS / f"{name}.webp"))
    px = _pixels(im)
    return _image(_grey(px) if grey else px)


@lru_cache(48)
def _soft(ident, c, sigma, im=None):
    """The outline of a picture, blurred, in one colour: its shadow or its glow. Returns (image, margin as a part of the width)."""
    im = im or _live[ident]
    s = min(1.0, 300 / im.width())
    w, h = max(2, round(im.width() * s)), max(2, round(im.height() * s))
    a = cv2.resize(_pixels(im)[..., 3], (w, h), interpolation=cv2.INTER_AREA)
    p = max(4, int(3 * sigma * w))
    a = cv2.GaussianBlur(cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT), (0, 0), max(0.6, sigma * w))
    rgb = np.float32([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return _image(np.dstack([a[..., None] * rgb, a])), p / w


_live = {}


def soft(c, im, r, tint, a=0.35, sigma=0.03, dx=0.012, dy=0.02):
    """Draw the shadow or glow of a picture that will stand at r."""
    i = im.uniqueID()
    _live[i] = im
    sh, m = _soft(i, tint, sigma)
    _live.pop(i, None)
    w = r.width()
    q = skia.Rect.MakeXYWH(r.x() - m * w + dx * w, r.y() - m * w + dy * w, w * (1 + 2 * m), r.height() + 2 * m * w)
    put(c, sh, q, a, soft=True)


@lru_cache(16)
def laptop(body, screen, dark):
    """A drawn laptop, for a brief that names colours in place of photographs."""
    px = collage_scenes.laptop(body, screen, False, collage_scenes.Pal(ink=dark, paper="#ffffff")).copy()
    ys, xs = np.where(px[..., 3] > 0.02)
    px = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return _image(np.dstack([px[..., :3] * px[..., 3:], px[..., 3]]))


def picture(item, image, pal):
    """The picture of a product: {"asset": name}, or {"body": colour, "screen": [colours]} for a drawn laptop."""
    if "asset" in item:
        return image(item["asset"])
    return laptop(item.get("body", "#c9ced8"), tuple(item.get("screen", ("#2a5bd7", "#e9d5ff"))), pal["night"])


def person(L, px, unit, size):
    """What a scene needs of one frame of footage: {"full", "cut"}, from (source, picture, matte)."""
    source, rgb, alpha = px
    shows = L["kind"] in FOOTAGE
    if rgb is None or source not in (L.get("box") or {}) or not (shows or L.get("figure") == "person"):
        return None
    H, W = rgb.shape[:2]
    b = L["box"][source]
    x0, y0, x1, y1 = int(b[0] * W), int(b[1] * H), max(int(b[0] * W) + 8, round(b[2] * W)), max(int(b[1] * H) + 8, round(b[3] * H))
    r = person_box(L, size)
    k_ = min(1.0 if shows else 1.6, 1.12 * (r[3] - r[1]) * stage(*size)["zoom"] * unit / (y1 - y0))
    size = max(8, round((x1 - x0) * k_)), max(8, round((y1 - y0) * k_))
    c = cv2.resize(rgb[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA if k_ < 1 else cv2.INTER_CUBIC).astype(np.float32) / 255
    out = {}
    if shows:
        out["full"] = _image(np.dstack([c, np.ones(c.shape[:2], np.float32)]))
    if alpha is None:
        return out
    ah, aw = alpha.shape
    a = alpha.astype(np.float32) / (255 if alpha.dtype == np.uint8 or alpha.max() > 1.5 else 1)
    a = cv2.resize(a[int(b[1] * ah):max(int(b[1] * ah) + 2, round(b[3] * ah)), int(b[0] * aw):max(int(b[0] * aw) + 2, round(b[2] * aw))], size, interpolation=cv2.INTER_CUBIC)
    if shows:
        a = np.clip(a, 0, 1)
    else:  # on a flat colour the old background must not show at the edge: a little tighter, and the edge takes its colour from inside
        r = max(0.8, size[1] / 900)
        a = np.clip((cv2.GaussianBlur(a, (0, 0), 0.7 * r) - 0.24) / 0.62, 0, 1) if L.get("fine") else np.clip((cv2.GaussianBlur(a, (0, 0), 1.4 * r) - 0.5) * 2.6, 0, 1)
        core = (a > 0.98).astype(np.float32)[..., None]
        near, much = cv2.GaussianBlur(c * core, (0, 0), 5 * r), cv2.GaussianBlur(core, (0, 0), 5 * r)[..., None]
        c = np.where((much > 0.02) & (core < 0.5), near / np.maximum(much, 0.02), c)
    cut = np.dstack([c * a[..., None], a])
    if L["kind"] in GREY:
        cut = _grey(cut, L.get("tone"))
    out["cut"] = _image(cut)
    return out


# --- type ---------------------------------------------------------------------------------------------------

def _tone(q, pal): return {"white": "#ffffff", "grey": pal["ink"]}.get(q.get("tone", "main"), pal.get(q.get("tone", "main"), pal["main"]))


def _word_time(q, u):
    ts = q.get("times") or [q["t"]]
    return ts[min(u.word, len(ts) - 1)]


def shown(q, t, dur):
    """How much of a line is there at t: 0 to 1, for leaving. Lines without an end stay until the scene is over."""
    return 1 - clamp((t - q["end"]) / 0.12) if "end" in q else 1.0


def line(c, q, t, dur, pal, x=None, y=None, a=1.0):
    """One line of type around x, y. Each word fades up on its own time while it rises a little."""
    q = sized(q)
    a *= shown(q, t, dur)
    if a <= 0:
        return
    L = cached(q["text"], q["font"], q["size"], None, "center")
    b = L.bounds
    x, y = (q["x"] if x is None else x) - (b[0] + b[2]) / 2, (q["y"] if y is None else y) - (b[1] + b[3]) / 2
    for u in L.units:
        v = clamp((t - _word_time(q, u) + 1 / 30) / 0.30) if q["move"] == "rise" else float(t >= q["t"] - 0.02)
        v = v * v * (3 - 2 * v)
        if v <= 0:
            continue
        c.save()
        c.translate(x + u.x, y + u.y + 14 * (1 - v))
        if q.get("shade"):
            c.drawPath(u.path, blurred("#0c0d12", 0.55 * v * a, max(5, 0.09 * q["size"])))
        c.drawPath(u.path, paint(_tone(q, pal), v * a))
        c.restore()


@lru_cache(64)
def heart(text, font, size):
    """The deepest point inside the ink of a word, from its middle: the camera dives in there."""
    b = cached(text, font, size, None, "center").bounds
    s = 420 / max(b[2] - b[0], 1)
    w, h = 440, max(20, int((b[3] - b[1]) * s) + 20)
    surf = skia.Surface(w, h)
    cv = surf.getCanvas()
    cv.clear(0)
    cv.translate(w / 2, h / 2)
    cv.scale(s, s)
    cv.translate(-(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
    for u in cached(text, font, size, None, "center").units:
        cv.save()
        cv.translate(u.x, u.y)
        cv.drawPath(u.path, paint("#ffffff"))
        cv.restore()
    d = cv2.distanceTransform((surf.toarray()[..., 3] > 128).astype(np.uint8), cv2.DIST_L2, 5)
    y, x = np.unravel_index(d.argmax(), d.shape)
    return (x - w / 2) / s, (y - h / 2) / s


# --- shapes ----------------------------------------------------------------------------------------------------

def ball(c, x, y, r, tint, shade=0.30):
    c.drawCircle(x + 0.10 * r, y + 0.14 * r, r, blurred("#10203a", shade, 0.10 * r + 4))
    c.drawCircle(x, y, r, paint(tint))


@lru_cache(8)
def bead(tint):
    """A soft-focus ball."""
    def go(cv):
        cv.drawCircle(200, 200, 140, skia.Paint(AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5), Shader=skia.GradientShader.MakeRadial(
            skia.Point(155, 145), 215, [color(_mix(tint, "#ffffff", 0.45)), color(tint), color(_mix(tint, "#000000", 0.30))], [0, 0.45, 1])))
    s = skia.Surface(400, 400)
    s.getCanvas().clear(0)
    go(s.getCanvas())
    return s.makeImageSnapshot().withDefaultMipmaps()


def _mix(a, b, m):
    p, q = ([int(z[i:i + 2], 16) for i in (1, 3, 5)] for z in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * m):02x}" for x, y in zip(p, q))


mix = _mix


# --- the scenes -------------------------------------------------------------------------------------------------

class Shot:
    """One scene at one moment. f counts frames from its start at 30 a second."""

    def __init__(self, c, L, t, S, who, image, words):
        self.c, self.L, self.t, self.S, self.who, self.words = c, L, t, S, who or {}, words
        self.f, self.dur, self.pal, self.image = 30 * (t + L.get("ahead", 0)), L["end"] - L["start"], L["colors"], image
        self.quick = clamp(self.dur / 2.4, 0.55, 1.0)  # short scenes settle sooner
        self.left = self.dur - t  # seconds until the next scene
        self.back = "#FDFDFD"

    def fill(self, tint):
        self.back = tint
        self.c.drawPaint(paint(tint))

    def lines(self, pick=lambda q: True, **kw):
        if self.words:
            for q in self.L["words"]:
                if pick(q):
                    line(self.c, q, self.t, self.dur, self.pal, **kw)

    def drift(self): return 1 + 0.025 * self.t / max(self.dur, 1)

    # --- the cut-out: the person, a client's picture, or one of the studio's things
    def figure(self):
        fig = self.L.get("figure")
        if fig == "person":
            return self.who.get("cut")
        if isinstance(fig, dict):
            if "prop" in fig:
                return thing(fig["prop"], THINGS[fig["prop"]][2])
            return picture({**fig, "asset": self._face(fig)} if fig.get("frames") else fig, self.image, self.pal)
        return None

    def level(self):
        """How loud the voice is now, 0 to 1."""
        v = self.L.get("level") or [0.0]
        return v[min(max(0, int(self.t * 30 + 1e-6)), len(v) - 1)]

    def _face(self, fig):
        """A drawn character that speaks: its picture with the mouth as far open as the voice is loud; now and then the eyes close."""
        n = min(len(fig["frames"]) - 1, sum(self.level() > x for x in (0.16, 0.42, 0.72)))
        shut = fig.get("blink") and (self.t + 0.9) % 2.1 < 0.11
        return (fig["blink"] if shut else fig["frames"])[n]

    def act(self, h):
        """What a character does while it stands: (dx, dy, wider, higher, angle)."""
        fig, t, v = self.L.get("figure"), self.t, self.level()
        how = fig.get("act") if isinstance(fig, dict) else None
        if how == "ache":  # a throb that shakes it, and dies down again
            q = math.exp(-5 * (t % 0.9))
            return 7 * q * math.sin(58 * t), 0, 1 + 0.018 * q, 1 - 0.022 * q + 0.012 * v, 2.2 * math.sin(2.6 * t) + 1.1 * q * math.sin(47 * t)
        if how == "talk":
            return 0, 0, 1 - 0.010 * v, 1 + 0.022 * v, 1.8 * math.sin(3.4 * t)
        if how == "hop":
            q = abs(math.sin(math.pi * t / 0.47))
            return 0, -0.035 * h * q, 1 + 0.03 * (1 - q) ** 3, 1 - 0.04 * (1 - q) ** 3, 1.4 * math.sin(math.pi * t / 0.47)
        if how == "float":
            return 5 * math.sin(1.7 * t), 12 * math.sin(2.4 * t), 1, 1, 2.0 * math.sin(1.9 * t)
        return 0, 0, 1, 1, 0

    def stand(self, dx=0.0, dy=0.0, scale=1.0, angle=0.0, a=1.0, shade=("#10203a", 0.34), lights=None):
        im = self.figure()
        if im is None:
            return
        r = rect(*figure_rect(self.L, self.S, im.width() / im.height()))
        cx, cy = r.centerX(), min(r.bottom(), self.S["hh"])
        x, y, wide, high, turn = self.act(r.height())
        r = rect(cx - r.width() * wide / 2, cy - (cy - r.top()) * high, cx + r.width() * wide / 2, cy + (r.bottom() - cy) * high)
        with at(self.c, cx + dx + x, cy + dy + y, scale, angle + turn, cx, cy):
            if lights:
                soft(self.c, im, r, lights, 0.75 * a, 0.05, 0, 0)
            else:
                soft(self.c, im, r, shade[0], shade[1] * a)
            put(self.c, im, r, a)

    # --- the footage, with type between the background and the person
    def footage(self, zoom, middle):
        S, c = self.S, self.c
        full = rect(-S["hw"], -S["hh"], S["hw"], S["hh"])
        px, py = self.L.get("eye", (0, -0.2 * S["hh"]))
        frame = lambda: at(c, px, py, zoom, 0, px, py)
        with frame():
            if "full" in self.who:
                put(c, self.who["full"], full)
        middle()
        if "cut" in self.who:
            with frame():
                put(c, self.who["cut"], full)

    def reveal(self):
        """Out of a close-up; the main word comes from behind the camera and shrinks into its place behind the person."""
        c, S, f = self.c, self.S, self.f
        z = 1.02 * k(f, {0: 2.55, 5: 2.3, 8: 1.95, 10: 1.55, 12: 1.36, 14: 1.26, 17: 1.16, 20: 1.10, 26: 1.05, 36: 1.02, 60: 1.0})
        self.fill(self.pal["night"])

        def fly(q):
            g = self.f - 30 * q["t"]
            if g < -5 or not self.words:
                return
            s = k(g, {-5: 15, -3: 9, -1.5: 6.2, 0: 4.3, 2: 2.75, 4: 2.1, 6: 1.70, 9: 1.42, 12: 1.25, 16: 1.10, 22: 1.0, 60: 0.97})
            with at(c, q["x"], q["y"], s, 0, q["x"], q["y"]):
                line(c, {**q, "t": q["t"] - 0.2}, self.t, self.dur, self.pal, a=clamp((g + 5) / 4))

        def middle():
            for q in self.L["words"]:
                if q.get("behind"):
                    fly(q) if q["move"] == "fly" else self.lines(lambda p: p is q)
        self.footage(z, middle)
        if any(not q.get("behind") for q in self.L["words"]):
            self.dusk()
        for q in self.L["words"]:
            if not q.get("behind"):
                fly(q) if q["move"] == "fly" else self.lines(lambda p: p is q)
        first = min((30 * q["t"] for q in self.L["words"] if q["move"] == "fly"), default=99)
        v = clamp((f - first + 7) / 4) * (1 - clamp((f - first + 2.5) / 2.5))  # a flash as it passes
        if self.words and v > 0:
            c.drawPaint(paint("#ffffff", 0.75 * v))

    def dusk(self, a=0.62):
        S = self.S
        y = S["low"][1] - S["low"][3] / 2 - 160
        self.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y), skia.Point(0, y + 380)], [color("#07090f", 0), color("#07090f", a)])))

    def card(self):
        """The footage as a card that grows until it fills the frame; the brand is a sign on the wall behind the person."""
        c, S, q = self.c, self.S, self.quick
        self.fill(self.pal["light"])
        z = k(self.f / q, {0: 0.60, 6: 0.70, 12: 0.79, 20: 0.88, 30: 0.98, 38: 1.03, 60: 1.05, 110: 1.08})
        if self.L.get("leave") == "shrink":
            z *= k(30 * (LAST["shrink"] - self.left), {0: 1, 1: 0.985, 4: 0.90, 6: 0.85, 8: 0.79})
        y = 0 if z >= 1 else -0.01 * S["hh"]
        with at(c, 0, y, z):
            full = rect(-S["hw"], -S["hh"], S["hw"], S["hh"])
            if z < 1:
                c.drawRect(full, blurred("#10203a", 0.22, 26))
            if "full" in self.who:
                put(c, self.who["full"], full)
            if self.words:
                c.save()
                c.clipRect(full)
                for w in self.L["words"]:
                    if w["move"] == "sign":
                        g = self.f / q
                        line(c, w, self.t, self.dur, self.pal, x=w["x"] + k(g, {0: -760, 6: -700, 12: -560, 20: -330, 26: -180, 32: -70, 40: -12, 48: 0}))
                    elif w.get("behind"):
                        line(c, w, self.t, self.dur, self.pal)
                c.restore()
            if "cut" in self.who:
                put(c, self.who["cut"], full)
            if any(not w.get("behind") and w["move"] != "sign" for w in self.L["words"]):
                c.save()
                c.clipRect(full)
                self.dusk()
                c.restore()
            self.lines(lambda w: not w.get("behind") and w["move"] != "sign")

    def flat(self):
        """A flat, warm colour; the cut-out slides in from the side, fast and then slower and slower."""
        self.fill(self.pal["hot"])
        f, side = self.f, -1 if (self.L.get("figure") or {}) != "person" and THINGS.get((self.L.get("figure") or {}).get("prop"), ("",))[0] == "left" else 1
        x = k(f, {0: 800, 3: 600, 7: 420, 11: 300, 19: 165, 29: 78, 41: 25, 60: 0}) * side
        self.stand(x, 0.05 * x * side, 1.0, k(f, {0: 2.5, 50: -1.5, 90: -2.5}) * side, shade=(_mix(self.pal["hot"], "#200500", 0.75), 0.55))
        self.lines()

    def arch(self):
        """A panel of the brand colour drops into the frame, the cut-out rises in front of it with a glow."""
        c, S, f = self.c, self.S, self.f * 1.45 / self.quick
        self.fill(self.pal["light"])
        h, v = S["hw"] / 540, S["hh"] / 960
        x = h * k(f, {0: 617, 2: 409, 4: 274, 8: 162, 14: 81, 22: 23, 30: 4, 40: -8, 60: 0})
        b = v * k(f, {0: -660, 2: -605, 4: -532, 8: -250, 14: 235, 18: 459, 22: 567, 30: 621, 90: 650})
        r = h * 548
        q = 0.92 * r if not S["wide"] else 0.32 * S["hh"]
        panel = skia.RRect.MakeRectXY(rect(x - r, -S["hh"] - 2 * r, x + r, b * (1.2 if S["wide"] else 1)), q, q)
        c.drawRRect(panel, paint(self.pal["main"]))
        self.back = self.pal["main"] if b > 0 else self.pal["light"]
        self.stand(h * k(f, {0: 560, 2: 383, 4: 256, 8: 160, 14: 83, 22: 30, 40: 0}), v * k(f, {0: 830, 4: 700, 8: 610, 14: 420, 22: 200, 30: 70, 40: 12, 50: 0}), self.drift(), lights=self.pal["hot"])
        c.save()
        c.clipRRect(panel, True)
        self.lines()
        c.restore()

    def turn(self):
        """White, a large curve of the brand colour, and the cut-out: everything turns into place."""
        c, S, f = self.c, self.S, self.f
        self.fill(self.pal["light"])
        spin = self.L.get("enter") == "spin"
        g = f / (0.72 * self.quick)
        d = 0 if spin else k(g, {0: 26, 6: 14, 12: 7, 20: 3, 30: 0})
        x, u = S["figure"][0], min(S["hw"], 540)
        with at(c, x, 0, 1, d, x, 0):
            c.drawCircle(x + (0.95 if not S["wide"] else -0.1) * u, S["hh"] + 1.45 * u, (2.55 if S["hh"] > 700 else 2.2) * u * k(g, {0: 0.7, 12: 0.95, 24: 1}), paint(self.pal["main"]))
            self.stand(k(g, {0: 420, 6: 260, 12: 140, 20: 50, 30: 12, 45: 0}), 0, self.drift(), k(g, {0: 16, 10: 7, 20: 3, 40: 0}))
        self.lines()

    def word(self):
        """Type alone on white, or on a brand colour ("ground"), between soft balls that grow and spread; it can end inside a letter."""
        c, S, f = self.c, self.S, self.f
        ground = self.L.get("ground", "light")
        self.fill(self.pal[ground])
        near, far = {"main": ("hot", "main"), "hot": ("main", "hot")}.get(ground, ("hot", "main"))
        tints = (self.pal[near], self.pal[far], self.pal[far], _mix(self.pal[near], "#ffffff", 0.35)) if ground == "light" else (
            self.pal[near], "#f4f5f7", _mix(self.pal[far], "#ffffff", 0.45), self.pal[near])
        faces = self.L.get("faces")
        z = k(f, {0: 0.94, 28: 1.0, 80: 1.03})
        main = next((q for q in self.L["words"][::-1] if q.get("main")), None)
        px = py = ax = ay = 0.0
        out = 1.0
        if self.L.get("leave") == "dive" and main:
            m = sized(main)
            hx, hy = heart(m["text"], m["font"], m["size"])
            px, py = m["x"] + hx, m["y"] + hy
            g = 30 * (LAST["dive"] - self.left)
            out = k(g, {0: 1, 3: 1.10, 5: 1.32, 8: 2.1, 11: 3.4, 14: 5.8, 17: 13, 19: 28, 21: 75})
            e = k(g, {0: 0, 5: 0.16, 9: 0.55, 15: 1})
            ax, ay = px * (1 - e), py * (1 - e)
        s = k(f, {0: 0.55, 4: 0.70, 8: 0.80, 14: 0.94, 20: 1.05, 28: 1.17, 60: 1.24, 120: 1.32}) * out ** 0.8
        spread = k(f, {0: 0.66, 4: 0.78, 8: 0.86, 14: 0.97, 20: 1.06, 28: 1.17, 60: 1.24, 120: 1.32}) * out
        boxes = [word_box(q) for q in self.L["words"]] or [(0, -100, 0, 100)]
        up, low = min(b[1] for b in boxes) - 40, max(b[3] for b in boxes) + 40  # the balls stay clear of the type
        room = k(f, {0: 0.92, 28: 1.0, 80: 1.05}) * out
        for i, (x, y, r) in enumerate(((-0.70, up - 135 * s, 105), (0.74, up - 330 * s, 90), (-0.62, low + 165 * s, 132), (0.76, low + 330 * s, 100))):
            if S["hh"] < 700 and i in (1, 3):
                continue
            r *= s
            im = thing(FACES[i % 3]) if faces else bead(tints[i])
            m = r / 0.7 if not faces else r
            put(c, im, skia.Rect.MakeXYWH(x * S["hw"] * spread - m, y * room - m, 2 * m, 2 * m), soft=True)
        with at(c, ax, ay, z * out, 0, px, py):
            self.lines()

    def scroll(self):
        """A word wider than the frame runs through it above a dome of the brand colour."""
        c, S, f = self.c, self.S, self.f
        self.fill(self.pal["light"])
        r = 0.78 * max(S["hw"], 540)
        x = S["figure"][0]
        top = S["hh"] - k(f, {0: -60, 4: 160, 8: 190, 14: 268, 22: 335, 60: 350})
        c.drawCircle(x, top + r, r, paint(self.pal["main"]))
        self.stand(k(f, {2: 130, 8: 30, 14: 0}), k(f, {0: 1100, 3: 800, 6: 450, 8: 290, 11: 90, 14: 0}))
        for q in self.L["words"] if self.words else []:
            if q["move"] != "wide":
                self.lines(lambda p: p is q)
                continue
            b = word_box(q)
            half, rtl = (b[2] - b[0]) / 2, cached(q["text"], q["font"], q["size"], None, "center").rtl
            u = clamp((self.t - q["t"] + 0.12) / max(0.6, q.get("end", self.dur) - q["t"] + 0.12))
            go = -S["hw"] - half + (2 * half + 0.15 * S["hw"]) * k(u, {0: 0, 0.12: 0.13, 0.25: 0.30, 0.55: 0.63, 1: 1})
            L_ = {**q, "move": "still", "t": -1}
            L_.pop("end", None)
            with at(c, 8, 18):
                line(c, {**L_, "tone": "night"}, self.t, self.dur, self.pal, x=go if rtl else -go, a=0.10)
            line(c, L_, self.t, self.dur, self.pal, x=go if rtl else -go)

    def dots(self):
        """Amounts said aloud: each flies in on a ball of the brand colour and pushes the one before it out."""
        S, f, items = self.S, self.f, self.L["items"]
        self.fill(self.pal["light"])
        x0, y0 = S["centre"][0], S["centre"][1] + 0.12 * S["hh"]
        r = self.L.get("r", 330)
        fly = {0: 1.28, 1: 1.0, 3: 0.67, 5: 0.38, 7: 0.17, 9: 0.07, 12: 0.017, 16: 0}
        for i, it in enumerate(items):
            g = f - 30 * it["t"] + 6
            if g < 0:
                continue
            go = items[i + 1]["t"] if i + 1 < len(items) else None
            away = k(30 * (self.t - go) + 6, {0: 0, 2: 0.25, 4: 0.62, 7: 1.0, 10: 1.35}) if go is not None and self.t > go - 0.2 else 0
            if away >= 1.34:
                continue
            x = x0 + 2 * S["hw"] * (k(g, fly) - away)
            y = y0 - 0.25 * S["hh"] * k(g, fly)
            stay = 1 + 0.035 * clamp((g - 12) / 45)
            ball(self.c, x, y, r * stay, self.pal["hot"] if i % 2 else self.pal["main"])
            for lag, wide in ((8, 0.34), (17, 0.26)):  # rings that run outwards after the landing
                v = clamp((g - lag) / 22)
                if 0 < v < 1 and away <= 0:
                    self.c.drawCircle(x, y, r * (1.02 + wide * v), paint(self.pal["hot"] if i % 2 else self.pal["main"], 0.55 * (1 - v), Style=skia.Paint.kStroke_Style, StrokeWidth=9 * (1 - v) + 1))
            if self.words:
                for q in self.L["words"]:
                    if q.get("item") == i:
                        line(self.c, {**{a: b for a, b in q.items() if a != "end"}, "move": "still", "t": 0}, self.t, self.dur, self.pal, x=x, y=y)
        # what is counted stands in the middle, large, and makes way for the first ball
        m = _aside(self.L, self.t)
        intro = [q for q in self.L["words"] if q.get("item") is None]
        if intro and self.words:
            mid = sum(q["y"] for q in intro) / len(intro)
            with at(self.c, x0, mid + (S["centre"][1] - mid) * m, 1 + 0.35 * m, 0, x0, mid):
                self.lines(lambda q: q.get("item") is None)
        # the amounts so far collect at the foot
        if self.words and len(items) > 1 and not S["wide"] and S["hh"] > 700:
            said = [q for q in self.L["words"] if q.get("item") is not None]
            for q in said:
                n, j = len(said), q["item"]
                v = P(self.t, items[j]["t"] + 0.30, 0.35, "out_back")
                if v <= 0:
                    continue
                w = min(230, 1.72 * S["hw"] / n - 18)
                rtl = cached(intro[0]["text"], intro[0]["font"], intro[0]["size"], None, "center").rtl if intro else False
                px = (j - (n - 1) / 2) * (w + 18) * (-1 if rtl else 1)
                last = j == n - 1 or self.t < items[j + 1]["t"] + 0.1
                tint = self.pal["hot"] if j % 2 else self.pal["main"]
                with at(self.c, px, 0.72 * S["hh"], max(0.01, v)):
                    box = rect(-w / 2, -44, w / 2, 44)
                    self.c.drawRoundRect(box, 44, 44, paint(tint) if last else paint(tint, 1, Style=skia.Paint.kStroke_Style, StrokeWidth=4))
                    size = min(44, fit_size(q["text"], q["font"], w - 46, 60, 1.0, wrap=False))
                    line(self.c, {"text": q["text"], "font": q["font"], "size": size, "x": 0, "y": 0, "t": -1, "move": "still", "tone": "white" if last else ("hot" if j % 2 else "main")}, self.t, self.dur, self.pal)

    def wall(self):
        """The client's pictures as a wall of posters that turns in from the side."""
        c, S, f, n = self.c, self.S, self.f / (0.8 * self.quick), len(self.L["items"])
        self.fill(self.pal["deep"])
        cx, half = (S["figure"][0], 0.52 * S["hw"]) if S["wide"] else (0, S["hw"])
        top, foot = (-0.62 * S["hh"], 0.80 * S["hh"]) if S["wide"] else (S["figure"][1] - 10, 0.80 * S["hh"])
        h, u = foot - top, half / 540
        lx = cx + u * k(f, {0: 900, 2: 560, 5: 220, 11: -60, 19: -300, 27: -345, 35: -365, 80: -372})
        rx = cx + u * k(f, {0: 1700, 2: 1350, 5: 1050, 11: 760, 19: 560, 27: 480, 35: 425, 80: 395})
        ly, lb = top + h * k(f, {0: -0.10, 5: -0.03, 11: 0.0, 19: 0.02, 35: 0.05, 80: 0.055}), foot + h * k(f, {0: 0.14, 5: 0.05, 11: 0.0, 19: -0.02, 35: -0.05, 80: -0.055})
        ry, rb = top + h * k(f, {0: 0.13, 5: 0.07, 11: 0.05, 19: 0.02, 35: 0.0, 80: -0.005}), foot - h * k(f, {0: 0.16, 5: 0.10, 11: 0.06, 19: 0.02, 35: -0.02, 80: -0.03})
        cols = 2 if n <= 2 else 3
        rows = max(2, min(3, math.ceil(n / cols)))
        W, H, gap = 300.0 * cols, 360.0 * rows, 12
        m = skia.Matrix()
        m.setPolyToPoly([skia.Point(0, 0), skia.Point(W, 0), skia.Point(W, H), skia.Point(0, H)], [skia.Point(lx, ly), skia.Point(rx, ry), skia.Point(rx, rb), skia.Point(lx, lb)])
        c.save()
        c.concat(m)
        c.drawRect(skia.Rect.MakeXYWH(14, 26, W, H), blurred("#04102a", 0.5, 30))
        tints = (self.pal["hot"], "#ffffff", self.pal["main"], _mix(self.pal["hot"], "#ffffff", 0.55), self.pal["night"], _mix(self.pal["main"], "#ffffff", 0.75))
        for i in range(cols * rows):
            x, y = i % cols * 300, i // cols * 360
            cell = skia.Rect.MakeXYWH(x + gap / 2, y + gap / 2, 300 - gap, 360 - gap)
            c.save()
            c.clipRect(cell, True)
            c.drawRect(cell, paint(tints[(i + i // cols) % len(tints)]))
            im = picture(self.L["items"][i % n], self.image, self.pal)
            v, a = P(self.t, 0.25 + 0.05 * i, 0.6), im.width() / im.height()
            if self.solid(im):  # a photograph fills its poster
                w_ = max(cell.width(), cell.height() * a) * (1.12 + 0.05 * math.sin(self.t * 0.9 + i))
            else:
                w_ = min(0.84 * cell.width(), 0.80 * cell.height() * a) * (0.8 + 0.2 * v)
            q = skia.Rect.MakeXYWH(cell.centerX() - w_ / 2, cell.centerY() - w_ / a / 2 + 26 * (1 - v) + 7 * math.sin(self.t * 1.7 + 1.3 * i), w_, w_ / a)
            put(c, im, q)
            c.restore()
        c.restore()
        self.lines()

    @staticmethod
    @lru_cache(64)
    def _solid(ident, im): return bool(_pixels(im)[::8, ::8, 3].min() > 0.95)

    def solid(self, im): return Shot._solid(im.uniqueID(), im)

    def ring(self):
        """A ring of the brand colour grows from the corner while the picture fades up out of white."""
        c, S, f = self.c, self.S, self.f / (0.85 * self.quick)
        self.fill(self.pal["light"])
        h = S["hw"] / 540 * (1.0 if S["hh"] > S["hw"] else 0.8)
        R = h * k(f, {-8: 30, -5: 300, 0: 700, 4: 960, 10: 1090, 16: 1160, 30: 1225, 90: 1250})
        r = h * k(f, {-4: 0, 0: 110, 4: 240, 10: 330, 16: 380, 30: 415, 90: 420})
        x, y = S["hw"] + 0.17 * 540 * h, -S["hh"] + 0.10 * S["hh"]
        p = skia.Path()
        p.addCircle(x, y, R)
        p.addCircle(x + 58 * h, y - 60 * h, r, skia.PathDirection.kCCW)
        p.setFillType(skia.PathFillType.kEvenOdd)
        c.save()
        c.translate(-20, 28)
        c.drawPath(p, blurred("#10203a", 0.30, 40))
        c.restore()
        c.drawPath(p, paint(self.pal["main"]))
        with at(c, 0, S["hh"], self.drift(), 0, 0, S["hh"]):
            self.stand(0, k(f, {0: 320, 6: 270, 12: 180, 18: 80, 24: 24, 32: 0}), 1, 0, k(f, {-4: 0, 0: 0.2, 5: 0.6, 11: 0.88, 17: 1}))
        self.lines()

    def jump(self):
        """The cut-out jumps up from below, a little too far, and lands; then curves of the brand colour grow in at the edges."""
        c, S, f = self.c, self.S, self.f
        self.fill(self.pal["light"])
        g = max(0.0, self.t - 0.55) * 30
        x, hw, hh = S["figure"][0], S["hw"], S["hh"]
        c.drawCircle(x, hh + 830 - k(g, {0: -20, 3: 160, 8: 390, 14: 465, 22: 490, 60: 505}), 830, paint(self.pal["main"]))
        c.drawCircle(hw + 250, -hh - 110, k(g, {0: 180, 3: 385, 7: 517, 14: 586, 22: 610, 60: 625}) * 0.86, paint(self.pal["main"]))
        c.drawCircle(-hw - 540, -0.1 * hh, k(g, {0: 500, 7: 548, 22: 575, 60: 590}), paint(self.pal["main"]))
        self.stand(0, k(f, {0: 1180, 1.5: 1010, 3: 840, 5: 675, 7: 405, 10: 104, 13: -22, 16: 10, 19: 4, 24: 0}), self.drift())
        self.lines()

    def end(self):
        """The end card: a line draws itself and becomes the cursor that types the name; cards open; the logo turns into place."""
        c, L, f, pal = self.c, self.L, self.f, self.pal
        self.fill("#FDFDFD")
        s = L.get("scale", 1.0)
        name = next((sized(q) for q in L["words"] if q["move"] == "type"), None)
        X = lambda v: v * s
        stroke = lambda a=1.0: paint(pal["hot"], a, Style=skia.Paint.kStroke_Style, StrokeWidth=6.5 * s, StrokeCap=skia.Paint.kRound_Cap)
        if name:
            b = word_box(name)
            rtl = cached(name["text"], name["font"], name["size"], None, "center").rtl
            y0, y1 = min(b[1], name["y"] - 50 * s), max(b[3], name["y"] + 50 * s)
            start, stop = (b[2] + 22 * s, b[0] - 12 * s) if rtl else (b[0] - 22 * s, b[2] + 12 * s)
            if f < 13:
                P_ = [(name["x"], y0 - 190 * s), (name["x"], y1 + 60 * s), (start, y1 + 60 * s), (start, y1), (start, y0)]
                D = [0.0]
                for p, q in zip(P_, P_[1:]):
                    D.append(D[-1] + max(1e-3, math.dist(p, q)))
                head = k(f, {-0.5: 0.02 * D[-1], 1: 0.07 * D[-1], 4: 0.45 * D[-1], 7: 0.72 * D[-1], 10: D[-1]})
                tail = k(f, {0.5: 0, 3: 0.12 * D[-1], 6: 0.45 * D[-1], 9: D[3] - 14, 12: D[3]})

                def on(d):
                    i = next((i for i in range(4) if d <= D[i + 1]), 3)
                    m = clamp((d - D[i]) / (D[i + 1] - D[i]))
                    return tuple(a + (e - a) * m for a, e in zip(P_[i], P_[i + 1]))
                p = skia.Path()
                p.moveTo(*on(tail))
                for i in range(1, 4):
                    if tail < D[i] < head:
                        p.lineTo(*P_[i])
                p.lineTo(*on(head))
                c.drawPath(p, stroke())
            u = k(f, {14: 0, 17: 0.16, 20: 0.36, 23: 0.58, 26: 0.72, 29: 0.84, 32: 0.94, 35: 1})
            u = 0.55 * math.floor(u * 9 + 1e-6) / 9 + 0.45 * u
            e = start + (stop - start) * u
            if f >= 14 and self.words:
                c.save()
                c.clipRect(rect(e, y0 - 90 * s, start, y1 + 90 * s) if rtl else rect(start, y0 - 90 * s, e, y1 + 90 * s))
                self._name(name)
                c.restore()
            if 10 <= f < 47 and (f < 35 or int((f - 35) / 4) % 2 == 0):
                q = start if f < 14 else e
                c.drawLine(q, y0, q, y1, stroke())
        if L.get("figure"):  # a character comes up at the foot
            self.stand(0, k(f, {4: 900, 8: 520, 12: 190, 16: 20, 19: -26, 23: 6, 27: 0}))
        # the cards
        groups = {}
        for q in L["words"]:
            groups.setdefault(q.get("part"), []).append(q)
        if part := groups.get("note"):
            y, hh = (part[0]["y"] + part[-1]["y"]) / 2, (part[-1]["y"] - part[0]["y"]) / 2 + X(110)
            h = hh * k(f, {13.5: 0.01, 15: 0.12, 17: 0.45, 19: 0.64, 23: 0.96, 27: 1})
            if f >= 13.5:
                r = skia.RRect.MakeRectXY(rect(-X(385), y - h, X(385), y + h), min(X(30), h), min(X(30), h))
                c.drawRRect(r, paint(pal["main"]))
                c.save()
                c.clipRRect(r, True)
                self.lines(lambda q: q in part)
                c.restore()
        if part := groups.get("button"):
            v = clamp((f - 13) / 7)
            x = 6 * s * math.sin((f - 13) / 6.5) * v
            b = word_box(part[0])
            if v > 0:
                c.drawRoundRect(rect(b[0] - X(70) + x, part[0]["y"] - X(68), b[2] + X(70) + x, part[0]["y"] + X(68)), X(68), X(68), paint(pal["ink"], v))
                self.lines(lambda q: q in part, x=part[0]["x"] + x)
        if part := groups.get("contact"):
            v = clamp((f - 16) / 8)
            top, foot = part[0]["y"] - X(125), part[-1]["y"] + X(125)
            if v > 0:
                c.drawRoundRect(rect(-X(420), top, X(420), foot), X(30), X(30), paint(pal["hot"], v))
                for i, q in enumerate(part):
                    a = clamp((self.t - q["t"]) / 0.25)
                    b, h = word_box(q), max(X(52), 0.9 * q["size"])
                    c.drawRoundRect(rect(min(b[0] - X(50), -X(290)), q["y"] - h, max(b[2] + X(50), X(290)), q["y"] + h), h, h, paint("#ffffff", a, Style=skia.Paint.kStroke_Style, StrokeWidth=3 * s))
                    self.lines(lambda p: p is q)
        if L.get("logo"):
            im = self.image(L["logo"])
            j = P(self.t, 1.45, 0.42)
            if j > 0:
                x, y, w, h = L["logo_at"]
                z = min(w / im.width(), h / im.height()) * (1 + 0.10 * math.sin(clamp((f - 53) / 9) * math.pi))
                with at(c, x, y - 60 * s * (1 - j), z * (0.55 + 0.45 * j), -95 * (1 - j)):
                    put(c, im, rect(-im.width() / 2, -im.height() / 2, im.width() / 2, im.height() / 2), min(1, 2.5 * j))

    def badge(self):
        """A short offer on a ball of colour that pops in beside the cut-out."""
        q, S = self.L["badge"], self.S
        d = self.t - q["t"]
        if d <= 0:
            return
        fr = figure_rect(self.L, S)
        side = -1 if (fr[0] + fr[2]) / 2 > 40 else 1  # beside the person, never on the face
        x, y = (S["figure"][0] - math.copysign(0.36 * S["hw"], S["figure"][0]), 0.62 * S["hh"]) if S["wide"] else (side * (S["hw"] - 185), (0.66 if S["hh"] > 700 else 0.62) * S["hh"])
        with at(self.c, x, y, P(d, 0, 0.42, "out_back") * (1 if S["hh"] > 700 else 0.8), 8 * math.exp(-4 * d) * math.sin(13 * d) - 6):
            ball(self.c, 0, 0, 150, self.pal["main"] if self.L["kind"] == "flat" else self.pal["hot"])
            f = self.L["font"]
            line(self.c, {"text": q["text"], "font": f, "size": min(76, fit_size(q["text"], f, 235, 130, 1.0, wrap=False)), "x": 0, "y": 0, "t": 0, "move": "still", "tone": "white"}, 1, 9, self.pal)

    def _name(self, q):
        """The name in the two colours of the brand: its last word in the warm one."""
        L = cached(q["text"], q["font"], q["size"], None, "center")
        b, last = L.bounds, max(u.word for u in L.units)
        for u in L.units:
            self.c.save()
            self.c.translate(q["x"] - (b[0] + b[2]) / 2 + u.x, q["y"] - (b[1] + b[3]) / 2 + u.y)
            self.c.drawPath(u.path, paint(self.pal["hot"] if last and u.word == last else self.pal["main"]))
            self.c.restore()


# --- signs that stay through the whole film ------------------------------------------------------------------------

def _signs(c, L, S, image, dark):
    """The client's logo, or name, at the top left, and one line at the foot; white for a dark picture, in its own colours for a light one."""
    x, y = -S["hw"] + 62, -S["hh"] + (62 if S["hh"] > 700 else 46)
    if L.get("logo"):
        im = image(L["logo"])
        h = min(100, 330 * im.height() / im.width())
        put(c, _white(im.uniqueID(), im) if dark and not Shot._solid(im.uniqueID(), im) else im, skia.Rect.MakeXYWH(x, y, h * im.width() / im.height(), h))
    elif L.get("brand"):
        q = {"text": L["brand"], "font": L["font"], "size": min(58, fit_size(L["brand"], L["font"], 330, 90, 1.0, wrap=False)), "x": 0, "y": y + 36, "t": -1, "move": "still", "tone": "white"}
        b = word_box(q)
        q["x"] = x + (b[2] - b[0]) / 2
        if dark:
            line(c, q, 0, 9, L["colors"])
        else:
            Shot(c, L, 0, S, None, None, True)._name(q)
    if L.get("footer"):
        q = {"text": L["footer"], "font": L["small"], "size": min(38, fit_size(L["footer"], L["small"], 700, 60, 1.0, wrap=False)), "x": 0, "y": S["hh"] * (0.905 if S["hh"] > 700 else 0.93), "t": -1, "move": "still", "tone": "white" if dark else "grey"}
        line(c, q, 0, 9, L["colors"])


def _signed(px, L, S, z, image):
    """The picture with its signs. Where an edge runs under a sign, each part of the sign takes the colour that can be read there."""
    h, w = px.shape[:2]

    def drawn(dark):
        full = np.dstack([px, np.full((h, w), 255, np.uint8)])
        s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), full, w * 4)
        c = s.getCanvas()
        c.translate(w / 2, h / 2)
        c.scale(z, z)
        _signs(c, L, S, image, dark)
        s.flushAndSubmit()
        return full[..., :3]
    if L["kind"] == "reveal":
        return np.ascontiguousarray(drawn(True))
    small = cv2.resize(px, (max(2, w // 8), max(2, h // 8)), interpolation=cv2.INTER_AREA).astype(np.float32) @ np.float32([0.30, 0.59, 0.11])
    light = small > (225 if L["kind"] == "card" else 185)
    if not light.any() or light.all():
        return np.ascontiguousarray(drawn(not light.any()))
    m = cv2.resize(light.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    out = px.copy()
    for band in (slice(0, int(0.16 * h)), slice(int(0.84 * h), h)):
        if (m[band] > 0).any() and (m[band] < 1).any():
            a, b = drawn(True)[band], drawn(False)[band]
            out[band] = (b * m[band] + a * (1 - m[band]) + 0.5).astype(np.uint8)
        else:
            out[band] = drawn(not m[band].any())[band]
    return out


@lru_cache(8)
def _white(ident, im):
    a = _pixels(im)[..., 3]
    return _image(np.dstack([a, a, a, a]))


# --- one frame -------------------------------------------------------------------------------------------------------

def _busy(L, t):
    """Is something moving fast at t? Then the frame is drawn at several moments, as a shutter sees it."""
    left, kind = L["end"] - L["start"] - t, L["kind"]
    if left < {"dive": 0.62, "spin": 0.36, "zoom": 0.12, "whip": 0.12, "shrink": 0.28}.get(L.get("leave"), 0):
        return True
    if t < {"spin": 0.75, "doors": 0.36, "peel": 0.34, "iris": 0.30}.get(L.get("enter"), 0):
        return True
    if t < {"reveal": 0.65, "flat": 0.45, "arch": 0.45, "turn": 0.45, "scroll": 0.5, "wall": 0.5, "jump": 0.55, "ring": 0.35, "end": 0.45}.get(kind, 0):
        return True
    if kind == "dots" and any(-0.22 < t - i["t"] < 0.2 for i in L["items"]):
        return True
    return any(q["move"] == "fly" and -0.2 < t - q["t"] < 0.45 or q["move"] == "wide" for q in L["words"])


def _draw(c, L, t, S, unit, who, image, words, old):
    """The scene at t on canvas c, with the way it comes in and the way it goes."""
    dur, f = L["end"] - L["start"], 30 * t
    left, enter, leave = dur - t, L.get("enter"), L.get("leave")
    hw, hh = S["hw"], S["hh"]
    c.save()
    c.translate(hw * S["zoom"] * unit, hh * S["zoom"] * unit)
    c.scale(S["zoom"] * unit, S["zoom"] * unit)
    shot = Shot(c, L, t, S, who, image, words)
    x, z, r = 0.0, 1.0, 0.0
    if leave == "whip":
        x = -k(30 * (LAST["whip"] - left), {0: 0, 1.5: 20, 2.5: 60, 3.6: 190})
    elif leave == "zoom":
        z = k(30 * (LAST["zoom"] - left), {0: 1, 1: 1.05, 2: 1.14, 3: 1.32})
    elif leave == "spin":
        g = 30 * (LAST["spin"] - left)
        r, z = k(g, {0: 0, 2: 1, 4: 3.2, 6: 7.5, 8: 15, 10: 31, 12: 57, 13: 78}), k(g, {0: 1, 6: 1.03, 13: 1.14})
    if enter == "spin" and t < 1.4:
        r = k(f / 0.62, {0: -110, 1: -98, 3: -84, 5: -70, 8: -52, 11: -38, 17: -23, 25: -12, 31: -7, 37: -3.6, 45: -1, 52: 0})
    c.save()
    if x or z != 1 or r:
        far = 1.0 if not r else 1.0 + 0.16 * abs(math.sin(math.radians(2 * r)))
        c.translate(x, 0)
        c.rotate(r)
        c.scale(z * far, z * far)
    getattr(shot, L["kind"])()
    if L.get("badge"):
        shot.badge()
    c.restore()
    whole = rect(-hw, -hh, hw, hh)
    if old is not None or enter == "iris":
        if enter == "doors" and f < 10:
            g = hw * k(f, {0: 0, 1: 0.064, 2: 0.136, 5: 0.45, 9: 0.93, 10: 1.05})
            for sg in (-1, 1):
                c.save()
                c.translate(sg * g, 0)
                c.clipRect(rect(-hw, -hh, 0, hh) if sg < 0 else rect(0, -hh, hw, hh))
                put(c, old, whole)
                c.restore()
            if f < 0.99:
                c.drawRect(rect(-9, -hh, 9, hh), paint("#000000"))
        elif enter == "iris" and f < 9:
            p = skia.Path()
            p.addRect(whole)
            p.addCircle(0, 0, math.hypot(hw, hh) * k(f, {0: 0, 1: 0.10, 3: 0.36, 5: 0.66, 7: 0.90, 9: 1.05}), skia.PathDirection.kCCW)
            p.setFillType(skia.PathFillType.kEvenOdd)
            c.drawPath(p, paint(L["colors"]["main"]))
        elif enter == "peel" and f < 10:
            put(c, old, whole.makeOffset(-hw * k(f, {0: 0.04, 2: 0.12, 4: 0.26, 6: 0.55, 8: 1.2, 10: 2.1}), 0))
    c.restore()


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0, signs=True):
    """Finished RGB frame of scene L at t seconds from its start. who: person(); image: asset name to picture; before: the last picture of the scene before."""
    S = layout(L, size)
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    old = _image(np.dstack([before, np.ones(before.shape[:2], np.float32)])) if before is not None else None
    n = (8 if unit > 0.7 else 5) if _busy(L, t) else 1
    if n > 1 and L.get("leave") == "dive" and L["end"] - L["start"] - t < 0.4:
        n = 18  # the letters race past: fewer moments would show as steps
    if n > 1 and (L.get("enter") == "spin" and t < 0.5 or L.get("leave") == "spin" and L["end"] - L["start"] - t < 0.36):
        n += 7
    total = None
    for i in range(n):
        c.clear(skia.ColorWHITE)
        _draw(c, L, t + (0.55 / 30 * i / (n - 1) if n > 1 else 0), S, unit, who, image, words, old)
        px = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        if n == 1:
            total = px
        else:
            total = px.astype(np.uint16) if total is None else total + px
    px = np.ascontiguousarray(total if n == 1 else ((total + n // 2) // n).astype(np.uint8))
    if signs and L["kind"] != "end" and (L.get("logo") or L.get("brand") or L.get("footer")):
        px = _signed(px, L, S, S["zoom"] * unit, image)
    return px


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    """What a scene leaves behind, for the scene that opens or peels it."""
    return frame({**L, "leave": "cut"}, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words, signs=False).astype(np.float32) / 255


def needs_before(L, t): return L.get("enter") in ("doors", "peel") and t < 0.36
def needs_matte(L): return L["kind"] in FOOTAGE or L.get("figure") == "person"
def moving(q): return q["move"] == "wide"


def _aside(L, t):
    """In a scene of amounts: 1 while what is counted still stands large in the middle, 0 once it has made way for the first ball."""
    return k(30 * (t - L["items"][0]["t"]) + 9, {0: 1, 4: 0.7, 9: 0.12, 13: 0})


def word_at(L, q, t, size):
    """Where a line stands at t, in units: [left, top, right, bottom]."""
    b = word_box(q)
    if L["kind"] != "dots" or q.get("item") is not None:
        return b
    S, intro, m = layout(L, size), [p["y"] for p in L["words"] if p.get("item") is None], _aside(L, t)
    x0, mid, z = S["centre"][0], sum(intro) / len(intro), 1 + 0.35 * m
    y0 = mid + (S["centre"][1] - mid) * m
    return [x0 + (b[0] - x0) * z, y0 + (b[1] - mid) * z, x0 + (b[2] - x0) * z, y0 + (b[3] - mid) * z]


def problems(L):
    """What is wrong with a scene's settings, in words."""
    out = []
    if L["kind"] not in KINDS:
        out.append(f"unknown kind of scene '{L['kind']}' (use {', '.join(KINDS)})")
    out += [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t", "move") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a line out")
    for a, known in (("enter", ENTER), ("leave", LEAVE)):
        if L.get(a, "cut") not in known:
            out.append(f"unknown {a} '{L[a]}' (use {', '.join(known)})")
    if L.get("ground", "light") not in GROUND:
        out.append(f"unknown ground '{L['ground']}' (use {', '.join(GROUND)})")
    fig = L.get("figure")
    if fig is not None and fig != "person" and not (isinstance(fig, dict) and ("asset" in fig or "body" in fig or fig.get("prop") in THINGS)):
        out.append(f"figure is \"person\", {{\"asset\": name}} or {{\"prop\": one of {', '.join(THINGS)}}}")
    if isinstance(fig, dict) and fig.get("act") and fig["act"] not in ACTS:
        out.append(f"unknown act '{fig['act']}' (use {', '.join(ACTS)})")
    if isinstance(fig, dict) and fig.get("blink") and len(fig["blink"]) != len(fig.get("frames", [])):
        out.append("figure needs as many blink pictures as frames")
    if L["kind"] in ("dots", "wall") and not L.get("items"):
        out.append("has no items")
    if L["kind"] == "dots" and any("t" not in i for i in L.get("items", [])):
        out.append("every item needs t")
    if L["kind"] == "wall" and any("asset" not in i and "body" not in i for i in L.get("items", [])):
        out.append("every item needs an asset or a body")
    if L["kind"] in KINDS and needs_matte(L) and not L.get("box"):
        out.append("does not say which part of the footage to show (box)")
    return out


def assets(L):
    fig = L.get("figure")
    return [i["asset"] for i in L.get("items", []) if "asset" in i] + ([fig["asset"], *fig.get("frames", []), *fig.get("blink", [])] if isinstance(fig, dict) and "asset" in fig else []) + ([L["logo"]] if L.get("logo") else [])
