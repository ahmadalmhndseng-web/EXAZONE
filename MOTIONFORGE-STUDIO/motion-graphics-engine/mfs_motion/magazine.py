"""A magazine that moves (style 22, layer type "magazine"): one endless sheet of pages, and a camera that slides from one page to the next without a cut.

Every page has its ground (paper, night, main: never the same twice in a row), few words that become sharp one by one, a huge blurred word behind
everything, and one thing to look at ("show"):

  person   the speaker, cut out and in black and white, before a circle that grows, melting into the ground at the bottom
  player   the footage in colour in a player's card; at "cue" it goes off like an old television. Without footage: a drawn place of poem.SCENES_ ("scene")
  frame    the footage in a picture frame that tips over at "cue", loses its colour and, at "strike", is crossed out
  podium   three pillars that rise, with "items" [{"thing", "t"}] that drop on them
  picture  the client's own picture ("asset")
  end      the client's mark, and how to reach them ("mark", "pill")
  none     words alone
  or the name of a solid thing of props3d.THINGS (heart, hook, clapper, scale, tag ..), which does its act at "cue" and can be crossed out at "strike"

Units: positions from the middle of the page, 1080 units on its short side. Times are seconds from the start of the layer.
"""
import functools
import math

import cv2
import numpy as np
import skia
from scipy.interpolate import PchipInterpolator

from mfs_type.layout import cached

from . import brand_scenes as B
from . import halftone, poem, props3d, world
from .brand_scenes import at, blurred, paint, put, rect
from .collage import _mix
from .collage_scenes import sized, word_box
from .ease import clamp
from .ease import progress as P
from .pop_scenes import stroke

KINDS = ("film",)
GROUNDS = ("paper", "night", "main")
MOVES = ("left", "right", "up", "down")  # where the camera goes
SHOWS = ("person", "player", "frame", "podium", "picture", "end", "none")
COLOURS = ("paper", "night", "main", "hot", "ink", "on")
SLIDE = 0.52  # seconds from one page to the next
IN = 0.32  # what a word takes to become sharp
_S = PchipInterpolator(np.arange(14) / 13, [0, .008, .021, .058, .128, .264, .486, .686, .811, .8865, .9355, .9675, .9900, 1])  # measured, frame by frame
OWN = ("mic", "camera", "lens", "eye", "clapper", "scale")  # these keep the brand's colour on a page of that colour

stage, to_frame = B.stage, B.to_frame


def spots(S):
    """Where things go on a page: type (middle x, top, width, bottom), stand (middle x, y, size of what is shown), head (y of the line under the header)."""
    hw, hh = S["hw"], S["hh"]
    if S["wide"]:
        return {"type": (0.46 * hw, -0.62 * hh, 0.88 * hw, 0.62 * hh), "stand": (-0.47 * hw, 0.04 * hh, 1.62 * hh), "head": -0.80 * hh, "margin": 0.055 * hw}
    if hh > 700:
        return {"type": (0, -0.745 * hh, 880, -0.19 * hh), "stand": (0, 0.345 * hh, min(1000, 1.06 * hh)), "head": -0.782 * hh, "margin": 118}
    return {"type": (0, -0.74 * hh, 880, -0.13 * hh), "stand": (0, 0.43 * hh, 1.06 * hh), "head": -0.80 * hh, "margin": 90}


def page_at(L, t):
    return max((i for i, p in enumerate(L["pages"]) if t >= p["t"] - 1e-6), default=0)


def leaves(L, i):
    """The second at which page i is out of sight."""
    ps = L["pages"]
    return ps[i + 1]["t"] + slide(L, i + 1) if i + 1 < len(ps) else L["end"] - L["start"]


def slide(L, i):
    """How long the camera takes to come to page i."""
    ps, end = L["pages"], L["end"] - L["start"]
    if i == 0:
        return 0.0
    return min(SLIDE, 0.8 * ((ps[i + 1]["t"] if i + 1 < len(ps) else end) - ps[i]["t"]))


# --- grounds -------------------------------------------------------------------------------------------------

def _rgb(c): return np.float32([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])


@functools.lru_cache(12)
def ground(kind, tint, main, w, h, cone, sx, sy):
    """A page with nothing on it. cone: light from above on what stands at sx, sy (parts of the page)."""
    s = 4 if w > 500 else 2
    gw, gh = max(2, w // s), max(2, h // s)
    y, x = np.mgrid[0:gh, 0:gw].astype(np.float32)
    x, y = (x + .5) / gw, (y + .5) / gh
    asp = w / h
    base = _rgb(tint)
    if kind == "paper":
        r = np.hypot((x - .5) * asp / max(asp, 1) * 1.25, (y - .47) / max(1, 1 / asp) * 1.55)
        v = 1.045 - .16 * np.clip(r, 0, 1.2) ** 2.2
        px = base * v[..., None]
        px[..., 2] -= .012 * np.clip(r, 0, 1)
    elif kind == "main":
        r = np.hypot((x - .5) * .9, (y - .55) * .8)
        px = base * (1.06 - .42 * np.clip(r, 0, .8) ** 1.7)[..., None]
    else:
        haze = np.exp(-(y / .30) ** 2) * (.55 + .45 * np.cos((x - .45) * 2.2))
        px = base * (.85 + .3 * (1 - y))[..., None] + _rgb(main) * (.115 * haze)[..., None]
        if cone:
            half = .035 + .20 * np.clip(y / max(sy, .3), 0, 1.2)
            q = np.clip(1 - np.abs(x - sx) / half / (1 if asp < 1.2 else .55), 0, 1)
            beam = q * q * (3 - 2 * q) * np.clip(1.05 - y / (sy + .22), 0, 1) ** .8 * .20
            floor = np.exp(-(((x - sx) / .34) ** 2 + ((y - min(.93, sy + .20)) / .045) ** 2)) * .13
            px += (beam + floor)[..., None] * np.float32([1, .96, .97])
    px = cv2.resize(px.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    n = np.random.default_rng(3).normal(0, 1, (h, w)).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), .8 * max(1, w / 1080)) * (.010 if kind == "paper" else .007)
    px = np.clip(px + n[..., None], 0, 1)
    return skia.Image.fromarray(np.dstack([(px * 255 + .5).astype(np.uint8), np.full((h, w), 255, np.uint8)]), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)


# --- the client's sign -------------------------------------------------------------------------------------------

def own_ground(path):
    """The colour a logo's picture is filled with up to its edges, or None when it is cut out or stands on white."""
    px = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if px is None or px.ndim < 3 or px.shape[2] == 4 and px[..., 3].min() < 250:
        return None
    n = max(2, min(px.shape[:2]) // 60)
    rim = np.concatenate([q[..., :3].reshape(-1, 3) for q in (px[:n], px[-n:], px[:, :n], px[:, -n:])]).astype(int)
    c = np.median(rim, 0)
    if (np.abs(rim - c).max(1) < 14).mean() < .97 or c.min() > 240:
        return None
    return "#%02x%02x%02x" % tuple(int(v) for v in c[::-1])


@functools.lru_cache(4)
def _bare(im):
    """A sign without the ground of its picture, cropped to itself."""
    px = im.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
    far = np.abs(px[..., :3] - np.median(px[[0, -1]][..., :3].reshape(-1, 3), 0)).max(2)
    a = np.clip((far - 10) / 34, 0, 1)
    ys, xs = np.nonzero(a > .5)
    px[..., 3] = 255 * a
    px = np.ascontiguousarray(px[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8))
    return skia.Image.fromarray(px, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType).withDefaultMipmaps()


# --- type ------------------------------------------------------------------------------------------------------

@functools.lru_cache(512)
def _path(text, font, size):
    L = cached(text, font, size, None, "center")
    p, b = skia.Path(), L.bounds
    for u in L.units:
        p.addPath(u.path, u.x - (b[0] + b[2]) / 2, u.y - (b[1] + b[3]) / 2)
    return p


def _tone(q, g, pal):
    """The colour of a word on ground g."""
    tone = q.get("tone", "bold")
    if tone == "steel":
        return "#1a1517"
    if tone == "white":
        return "#ffffff"
    if tone == "pill":
        return pal["on"] if g == "paper" else pal["main"]
    if g == "paper":
        return pal["hot"] if tone in ("big", "hot") else pal["ink"]
    if g == "main":
        return pal["on"]
    return pal.get("spark", pal["main"]) if tone == "hot" else "#ffffff"


def word(c, q, t, g, pal):
    if t < q["t"] - 1e-6 or t > q.get("end", 1e9):
        return
    q = sized(q)
    d, size, tint = clamp((t - q["t"]) / IN), q["size"], _tone(q, g, pal)
    v = 1 - (1 - d) ** 1.8
    a, soft = min(1, 1.25 * v), 0.095 * size * (1 - v)
    p = _path(q["text"], q["font"], size)
    c.save()
    c.translate(q["x"], q["y"] + 0.17 * size * (1 - v))
    if g != "paper" and q.get("tone", "bold") in ("bold", "big") and tint == "#ffffff":  # white type gives off a little light
        c.drawPath(p, blurred("#ffffff", 0.42 * a, 0.075 * size + soft))
    c.drawPath(p, blurred(tint, a, soft) if soft > 0.35 else paint(tint, a))
    c.restore()


@functools.lru_cache(12)
def _ghost(text, font, size, tint, a, unit):
    """The page's word, huge and out of focus. (image, half its size in units)"""
    p = _path(text, font, size)
    b, m = p.computeTightBounds(), 0.14 * size
    z = min(unit, 0.5)
    w, h = max(2, round((b.width() + 2 * m) * z)), max(2, round((b.height() + 2 * m) * z))
    s = skia.Surface(w, h)
    c = s.getCanvas()
    c.scale(z, z)
    c.translate(m - b.left(), m - b.top())
    c.drawPath(p, blurred(tint, a, 0.026 * size))
    return s.makeImageSnapshot(), (w / z / 2, h / z / 2)


def ghost(c, L, i, t, S, unit):
    p, pal = L["pages"][i], L["colors"]
    if not (text := p.get("ghost")):
        return
    b = cached(text, L["font"], 100, None, "center").bounds
    size = min(1.75 * 2 * S["hw"] / (b[2] - b[0]), (0.46 if not S["wide"] else 0.9) * S["hh"] / (b[3] - b[1])) * 100
    tint, a = {"paper": (pal["ink"], .065), "night": ("#ffffff", .06), "main": (pal["on"], .10)}[p["ground"]]
    im, (hw, hh) = _ghost(text, L["font"], round(size, 1), tint, a, unit)
    y = {"top": -0.42, "low": 0.52}[p.get("ghost_at", "low")] * S["hh"]
    x = -0.16 * S["hw"] + 112 * (t - p["t"] - 0.8)
    put(c, im, rect(x - hw, y - hh, x + hw, y + hh), soft=True)


def header(c, L, i, t, S, words):
    """The line of a magazine page: what it is about, and its number."""
    H = L.get("header")
    if not H or L["pages"][i]["ground"] != "paper" or L["pages"][i]["show"] == "end":
        return
    y, m, pal = spots(S)["head"], spots(S)["margin"], L["colors"]
    x1, x0 = S["hw"] - m, -S["hw"] + m
    a, b = (x1, x0) if L.get("rtl", True) else (x0, x1)
    d = t - L["pages"][i]["t"]
    g = P(d, 0.12, 0.80, "in_out_cubic") if i else P(d, 0.0, 0.80, "in_out_cubic")
    c.drawLine(a, y, a + (b - a) * g, y, paint(pal["ink"], 0.9, StrokeWidth=2.2, Style=skia.Paint.kStroke_Style))
    if not words:
        return
    def side(text, font, x, right, late):
        p = _path(text, font, 31)
        q = p.computeTightBounds()
        base = _path("هـN", font, 31).computeTightBounds()
        c.save()
        c.translate(x - q.right() if right else x - q.left(), y - 26 + (base.height() - q.height()) * 0.1)
        c.drawPath(p, paint(pal["ink"], clamp((d - late) / 0.25)))
        c.restore()
    r = a > b
    side(H["title"], L["font"], a, r, 0.1)
    if H.get("sub"):
        side(H["sub"], L["small"], a + (b - a) * 0.39, r, 0.18)
    side(str(i + 1), L["font"], b, not r, 0.26)


# --- the speaker -------------------------------------------------------------------------------------------------

def person(L, px, unit, size):
    """The footage of one frame; what a page needs of it is made when the page is drawn."""
    return None if px[1] is None else {"px": px, "source": px[0], "made": {}}


def _cut(L, who, unit, size):
    if "cut" not in who["made"]:
        got = halftone.person({**L, "kind": "film"}, who["px"], unit, size) if L.get("who") else None
        if got:
            lo, hi = L.get("tone", (0.08, 0.85))
            q = B._pixels(got["cut"])
            y, a = q[..., :3] @ np.float32([.30, .59, .11]), q[..., 3]
            v = np.clip((y / np.maximum(a, 1e-3) - lo) / max(hi - lo, .25), 0, 1)
            v = (v * .82 + .18 * v * v * (3 - 2 * v)) * .93 + .025  # black and white with full contrast
            got = B._image(np.dstack([v * a] * 3 + [a]))
        who["made"]["cut"] = got
    return who["made"]["cut"]


@functools.lru_cache(24)
def _place(scene, t, n):
    """A drawn place of style 21 as a square video, for a film that has no footage."""
    pal = {"ink": "#ffffff", "main": "#ffffff", "second": "#ffffff", "neon": "#ffffff"}
    px = poem.frame({"kind": "film", "start": 0.0, "end": 12.0, "colors": pal, "font": "", "bold": "", "small": "", "words": [], "scenes": [{"scene": scene, "start": 0.0}]}, t, (1080, 1080), n / 1080, words=False)
    return np.dstack([px, np.full(px.shape[:2], 255, np.uint8)])


def _plate(L, who, unit):
    """The part of the footage that the player and the frame show, in colour: a square."""
    if "plate" not in who["made"]:
        rgb, b = who["px"][1], (L.get("view") or {}).get(who["source"])
        if b is None:
            who["made"]["plate"] = None
        else:
            H, W = rgb.shape[:2]
            q = rgb[int(b[1] * H):max(int(b[1] * H) + 8, round(b[3] * H)), int(b[0] * W):max(int(b[0] * W) + 8, round(b[2] * W))]
            n = max(8, min(round(980 * unit), 2 * max(q.shape[:2])))
            q = cv2.resize(q, (n, round(n * q.shape[0] / q.shape[1])), interpolation=cv2.INTER_AREA if n < q.shape[1] else cv2.INTER_CUBIC)
            who["made"]["plate"] = skia.Image.fromarray(np.dstack([q, np.full(q.shape[:2], 255, np.uint8)]), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()
    return who["made"]["plate"]


def person_at(L, size, t, source):
    i = page_at(L, t)
    if L["pages"][i]["show"] != "person" or not L.get("who") or source not in L["who"]["rect"] or t < L["pages"][i]["t"] + slide(L, i):
        return None
    return L["who"]["rect"][source]


# --- things ------------------------------------------------------------------------------------------------------

@functools.lru_cache(8)
def _decal(text, font, tint, w=512, h=512):
    """A word on a thing."""
    s = skia.Surface(w, h)
    c = s.getCanvas()
    b = cached(text, font, 100, None, "center").bounds
    k = min(0.86 * w / (b[2] - b[0]), 0.62 * h / (b[3] - b[1]))
    c.translate(w / 2, h / 2)
    c.drawPath(_path(text, font, 100 * k), paint(tint))
    return s.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


@functools.lru_cache(8)
def _face(im):
    """A client's picture for the screen or the face of a thing."""
    s = skia.Surface(512, 512)
    z = max(512 / im.width(), 512 / im.height())
    w, h = im.width() * z / 2, im.height() * z / 2
    s.getCanvas().drawImageRect(im, rect(256 - w, 256 - h, 256 + w, 256 + h), B.FAR)
    return s.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def slot(i, n, rtl):
    """The pillar (0 left, 1 middle, 2 right) of thing i of n: they stand in reading order."""
    at = {1: (1,), 2: (0, 2)}.get(n, (0, 1, 2))[i]
    return 2 - at if rtl else at


def _swing(d, amp, beat=5.2, fade=1.5):
    """A pendulum that comes to rest."""
    return amp * math.cos(beat * d) * math.exp(-fade * max(0, d))


def beat(d):
    """A heart: two strokes, and rest."""
    if d < 0:
        return 0.94
    d %= 1.05
    return 1 + 0.075 * math.exp(-((d - 0.06) / 0.055) ** 2) + 0.10 * math.exp(-((d - 0.33) / 0.07) ** 2) - 0.03 * math.exp(-((d - 0.19) / 0.05) ** 2)


def act(name, d, u, far):
    """How a thing stands d seconds after its cue, u seconds after its page began and `far` (0..1) of the way through the page.

    Returns yaw, pitch, roll (added), k, V, and for the picture of it: x, y, scale, angle."""
    yaw, roll = props3d.THINGS[name][2]
    g = far * far * (3 - 2 * far)
    out = {"yaw": yaw * (1.6 * g - 1.0), "pitch": 1.5 * math.sin(1.7 * u), "roll": roll * math.sin(1.3 * u + .6), "k": 1.0, "V": (0, 0, 0), "x": 0, "y": 8 * math.sin(1.5 * u), "s": 1.0, "a": 0.0}
    on = lambda n, curve="out_cubic": P(d, 0, n, curve) if d > 0 else 0.0
    settle = lambda f=9.0, s=6.0: 0.0 if d <= 0 else 1 - math.exp(-s * d) * math.cos(f * d)
    if name == "heart":
        out["s"] = beat(d)
    elif name == "clapper":
        out["k"] = 0.0 if d <= 0 else min(1, d / .16) if d < .16 else 1 - .09 * math.sin(math.pi * clamp((d - .16) / .16))
        out["y"] += 10 * math.sin(math.pi * clamp((d - .12) / .22))
    elif name == "eye":
        w = clamp(d / .42)
        w = w * w * (3 - 2 * w)
        out["V"] = (.46 - .92 * w, .02 - .14 * math.sin(math.pi * w), 0)
        out["k"] = max(clamp(1 - u / .35), .9 * math.exp(-((d - .85) / .06) ** 2))
    elif name == "scale":
        out["k"] = -1 + 2 * settle(f=7.0, s=3.2)
        out["y"] = 0
    elif name == "bulb":
        out["k"] = 0.0 if d <= 0 else (.9 if d < .05 else .15 if d < .10 else P(d, .10, .18))
    elif name == "chart":
        out["k"], out["y"] = on(.95, "out_cubic"), 0
    elif name == "tag":
        out["yaw"] += 360 * P(d, 0, .85, "in_out_cubic") if d > 0 else 0
        out["a"], out["y"], out["roll"] = _swing(u, 7, 4.2, .9), 0, -props3d.THINGS[name][1][2]
    elif name == "hook":
        out["a"], out["y"], out["roll"] = _swing(u, 8, 3.6, .35), 0, -props3d.THINGS[name][1][2]
    elif name == "laptop":
        out["k"], out["y"] = P(u, .15, .75, "out_back"), 0
    elif name == "coins":
        out["k"], out["y"] = (1 - abs(math.cos(min(d, .75) / .75 * math.pi * 1.5)) * (1 - clamp(d / .75))) if d > 0 else 0, 0
    elif name == "clock":
        out["k"] = .1 + P(u, .1, 1.6, "in_out_cubic") + .02 * u
    elif name == "gift":
        out["k"] = .62 * settle(f=8.0, s=5.0)
        out["y"] = 20
    elif name == "lock":
        out["k"] = settle(f=10.0, s=9.0)
    elif name == "target":
        out["k"] = on(.13, "in_cubic")
        out["a"] = 2.2 * math.sin(40 * d) * math.exp(-9 * (d - .13)) if d > .13 else 0
    elif name == "rocket":
        out["y"] = -60 * on(.8, "in_out_cubic") + 5 * math.sin(38 * u)
    elif name == "truck":
        out["x"], out["y"] = -260 * (1 - P(u, 0, 1.0)), 2.5 * math.sin(30 * u) * (1 - P(u, .7, .4))
    elif name == "pin":
        h = clamp(u / .55)
        out["y"] = -520 * (1 - h * h) if h < 1 else -38 * abs(math.sin((u - .55) * 7)) * math.exp(-4 * (u - .55))
    elif name in ("star", "play", "chat", "bag", "phone", "book", "chip"):
        out["s"] = 1 + .07 * math.sin(math.pi * clamp(d / .28)) if d > 0 else 1.0
        if name == "star" and d > 0:
            out["yaw"] += 360 * P(d, 0, .8)
    elif name == "magnet":
        out["x"] = 6 * math.sin(45 * d) * math.exp(-3 * d) if d > 0 else 0
    elif name == "megaphone":
        out["s"] = 1 + .05 * abs(math.sin(9 * d)) * math.exp(-1.2 * d) if d > 0 else 1.0
    return out


class Page:
    """One page at one moment, drawn on canvas c."""

    def __init__(self, c, L, i, t, S, unit, who, image, size, words):
        self.c, self.L, self.i, self.t, self.S, self.unit, self.who, self.image, self.size, self.words = c, L, i, t, S, unit, who, image, size, words
        self.p, self.pal, self.spot = L["pages"][i], L["colors"], spots(S)
        self.u, self.long = t - self.p["t"], leaves(L, i) - self.p["t"]
        self.dark = self.p["ground"] != "paper"

    def draw(self):
        c, L, p, S = self.c, self.L, self.p, self.S
        w, h = round(self.size[0] * self.unit), round(self.size[1] * self.unit)
        thing = p["show"] in props3d.THINGS or p["show"] in ("podium", "picture")
        sx, sy, _ = self.spot["stand"]
        c.save()
        c.resetMatrix()
        c.drawImage(ground(p["ground"], self.pal[p["ground"]], self.pal["main"], w, h, thing, round(.5 + sx / S["hw"] / 2, 3), round(.5 + sy / S["hh"] / 2, 3)), 0, 0)
        c.restore()
        ghost(c, L, self.i, self.t, S, self.unit)
        if p["show"] in props3d.THINGS:
            self.thing(p["show"])
        elif p["show"] != "none":
            getattr(self, p["show"])()
        header(c, L, self.i, self.t, S, self.words)
        if self.words:
            for q in L["words"]:
                if q["page"] == self.i:
                    word(c, q, self.t, p["ground"], self.pal)

    # --- the speaker
    def person(self):
        c, S, p = self.c, self.S, self.p
        im = _cut(self.L, self.who, self.unit, self.size) if self.who else None
        if im is None:
            return
        r = rect(*self.L["who"]["rect"][self.who["source"]])
        face = self.L["who"].get("face", {}).get(self.who["source"], [r.centerX(), r.top()])
        hh = S["hh"]
        c.saveLayer()
        if p.get("circle") and p["ground"] == "paper":
            R = min(470, 0.94 * S["hw"], 0.62 * hh if not S["wide"] else 0.80 * hh)
            g = 0.71 + 0.29 * P(self.u, 0.05, 0.85, "out_cubic")
            c.drawCircle(face[0], min(face[1] + R - 8, hh - 0.62 * R), R * g, paint(self.pal["main"]))
        z = 1 + 0.03 * clamp(self.u / 4)
        c.save()
        c.translate(face[0], hh)
        c.scale(z, z)
        c.translate(-face[0], -hh)
        put(c, im, r)
        c.restore()
        foot = [B.color("#000000", v) for v in ((1, 0.80, 0.22) if self.dark else (1, 0.92, 0.62))]
        c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kDstIn, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0.40 * hh), skia.Point(0, hh)], foot, [0, 0.42, 1])))
        c.restore()

    def _shadow(self, r, a=0.32, dy=26, soft=30, rad=40):
        self.c.drawRoundRect(r.makeOffset(0, dy), rad, rad, blurred("#140a08", a, soft))

    def _video(self):
        """What plays in the player and in the frame."""
        if self.p.get("scene"):
            px = _place(self.p["scene"], round(1.5 + self.u, 3), max(64, round(600 * min(1, self.unit * 1.3))))
            return skia.Image.fromarray(px, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()
        return _plate(self.L, self.who, self.unit) if self.who else None

    def player(self):
        c, p, pal = self.c, self.p, self.pal
        im = self._video()
        if im is None:
            return
        x, y, n = self.spot["stand"]
        n = min(885, 0.90 * n)
        y -= 0.045 * self.S["hh"] if self.S["hh"] > 700 else 0
        d = (self.t - p["cue"]) * 25 if p.get("cue") is not None else -1  # it goes off: flat in four frames, then gone in three
        if d >= 7.5:
            return
        sy, sx = (1.0, 1.0) if d <= 0 else (max(0.010, (1 - d / 4) ** 1.6) if d < 4 else 0.010, 1 + 0.02 * min(d, 4) if d < 4 else max(0.0, 1.08 * (1 - (d - 4) / 3.2)))
        r, rad = rect(-n / 2, -n / 2, n / 2, n / 2), 50
        c.save()
        c.translate(x, y)
        if d <= 0:
            c.drawOval(rect(-0.36 * n, 0.50 * n, 0.36 * n, 0.60 * n), blurred("#000000", 0.42, 22))
        c.scale(sx, sy)
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(r, rad, rad), True)
        put(c, im, r)
        if d <= 0:
            c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0.2 * n), skia.Point(0, 0.5 * n)], [B.color("#000000", 0), B.color("#000000", 0.45)])))
            x0, x1, y0 = -0.43 * n, 0.43 * n, 0.40 * n
            c.drawLine(x0, y0, x1, y0, stroke("#ffffff", 0.35, 7))
            c.drawLine(x0, y0, x0 + (x1 - x0) * clamp(0.02 + 0.10 * self.u), y0, stroke(pal["main"], 1, 9))
            c.save()
            q = _path(f"0:{int(self.u):02d}", self.L["font"], 40)
            c.translate(x0 - q.computeTightBounds().left(), y0 - 46)
            c.drawPath(q, paint("#ffffff"))
            c.restore()
        else:
            c.drawPaint(paint("#ffffff", clamp(0.35 + 0.18 * d)))
        c.restore()
        if d > 2.5:  # its light, in the brand's colour: a white line alone is not seen on paper
            c.drawRoundRect(rect(-n / 2, -n / 2 - 0.30 * n, n / 2, n / 2 + 0.30 * n), rad, rad, paint(pal["main"], 0.30 * clamp((d - 2.5) / 1.5)))
            c.drawRect(rect(-n / 2, -n / 2, n / 2, n / 2), paint("#ffffff" if self.dark else pal["main"], clamp((d - 2.5) / 1.5)))
        if d <= 0:
            z = 1 + 0.12 * math.sin(math.pi * clamp((d + 5) / 5))
            with at(c, 0.5 * n - 102, -0.5 * n + 102, z):
                c.drawCircle(0, 0, 53, paint(pal["main"]))
                for s in (-1, 1):
                    c.drawLine(-19, -19 * s, 19, 19 * s, stroke(pal["on"], 1, 9))
        c.restore()

    def frame(self):
        c, p, pal = self.c, self.p, self.pal
        im = self._video()
        if im is None:
            return
        x, y, n = self.spot["stand"]
        h = min(885, 0.90 * n)
        w = 0.84 * h
        d = self.t - p["cue"] if p.get("cue") is not None else -1
        turn = 0.0 if d <= 0 else 13 * (1 - (1 - d / .44) ** 2) if d < .44 else 8.5 + 4.5 * math.exp(-5 * (d - .44)) * math.cos(6 * (d - .44))
        grey = clamp(d / 1.1) * 0.8 if d > 0 else 0
        with at(c, x, y, 1, turn, 0, 0):
            r = rect(-w / 2, -h / 2, w / 2, h / 2)
            self._shadow(r, 0.42, 30, 26, 6)
            c.drawRect(r, paint("#0c0a0b"))
            for k, a in ((14, .10), (34, .22)):
                c.drawRect(rect(-w / 2 + k, -h / 2 + k, w / 2 - k, h / 2 - k), stroke("#ffffff", a, 2))
            m = 50
            q = rect(-w / 2 + m, -h / 2 + m, w / 2 - m, h / 2 - m)
            c.save()
            c.clipRect(q, True)
            z = q.height()
            s = 1 - grey
            lum = [.2126 * (1 - s), .7152 * (1 - s), .0722 * (1 - s)]
            f = skia.ColorFilters.Matrix([lum[0] + s, lum[1], lum[2], 0, 0, lum[0], lum[1] + s, lum[2], 0, 0, lum[0], lum[1], lum[2] + s, 0, 0, 0, 0, 0, 1, 0])
            c.drawImageRect(im, rect(-z / 2, -z / 2, z / 2, z / 2), B.FAR, skia.Paint(ColorFilter=f, AntiAlias=True))
            c.restore()
            if p.get("label"):
                b = _path(p["label"], self.L["font"], 46)
                bw = b.computeTightBounds().width() / 2 + 26
                with at(c, w / 2 - m - bw - 22, -h / 2 + m + 58):
                    c.drawRoundRect(rect(-bw, -36, bw, 36), 14, 14, paint(pal["main"]))
                    c.drawPath(b, paint(pal["on"]))
        if p.get("strike") is not None and self.t > p["strike"]:
            g = P(self.t, p["strike"], 0.36, "in_out_cubic")
            x0, x1 = x + 0.60 * w, x - 0.60 * w
            c.drawLine(x0, y + 0.30 * h, x0 + (x1 - x0) * g, y + 0.30 * h - 0.52 * h * g, stroke(pal["hot"], 1, 24))

    # --- solid things
    def _hot(self, name):
        return "#f1eee6" if self.p["ground"] == "main" and name not in OWN else self.pal["main"]

    def _draw(self, name, x, y, n, d, u, far, decal=None):
        """A thing n units high and wide around x, y."""
        a = act(name, d, u, far)
        n_ = n * a["s"]
        px = int(min(1300, max(48, n_ * self.S["zoom"] * self.unit * 1.25))) // 4 * 4
        im = props3d.draw(name, px, self._hot(name), a["yaw"], a["pitch"], a["roll"], a["k"], u, a["V"], decal)
        im = skia.Image.fromarray(im, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()
        c = self.c
        c.save()
        if a["a"]:
            top = self._thread(x, y, n) if name in ("hook", "tag") else y
            c.translate(x, top)
            c.rotate(a["a"])
            c.translate(-x, -top)
        if name in ("hook", "tag"):  # the thread goes on to the type above it
            xs = x + ({"hook": .26, "tag": 0}[name] / props3d.HALF) * n / 2
            c.drawLine(xs, y - n / 2 + 4, xs, self._thread(x, y, n), paint("#8d8a86", 1, StrokeWidth=max(2.2, .010 * n), Style=skia.Paint.kStroke_Style))
        x, y = x + a["x"], y + a["y"]
        c.drawImageRect(im, rect(x - n_ / 2, y - n_ / 2, x + n_ / 2, y + n_ / 2), B.FAR, skia.Paint(AntiAlias=True))
        c.restore()
        return a

    def _thread(self, x, y, n):
        """Where the thread of a hanging thing begins: under the type of its page, or out of the picture."""
        low = [word_box(q)[3] for q in self.L["words"] if q["page"] == self.i and word_box(q)[0] < x + n / 4 and word_box(q)[2] > x - n / 4 and word_box(q)[3] < y]
        return min(max(low) if low else -1.05 * self.S["hh"], y - n / 2 - 10)

    def _on_it(self, p, tint):
        if p.get("asset"):
            return _face(self.image(p["asset"]))
        if p.get("scene"):
            return _place(p["scene"], 2.0, 512)
        return _decal(p["on_it"], self.L["font"], tint) if p.get("on_it") else None

    def thing(self, name):
        c, p, pal, u = self.c, self.p, self.pal, self.u
        x, y, n = self.spot["stand"]
        d = self.t - p.get("cue", p["t"] + 0.5)
        far = clamp(u / max(self.long, 0.1))
        self.behind(name, x, y, n, d, u)
        if name in ("heart", "star", "chat", "play", "tooth", "eye", "bulb", "chip", "lock", "phone", "target", "clock", "book") and not self.dark:
            z = 1 / act(name, d, u, far)["s"]
            c.drawOval(rect(x - .26 * n * z, y + .475 * n, x + .26 * n * z, y + .52 * n), blurred("#000000", 0.38, 20))
        elif name in ("scale", "chart", "gift", "bag", "truck", "house", "coins", "laptop") and not self.dark:
            c.drawOval(rect(x - .36 * n, y + .33 * n, x + .36 * n, y + .43 * n), blurred("#000000", 0.30, 24))
        self._draw(name, x, y, n, d, u, far, self._on_it(p, pal["on"] if self._hot(name) == pal["main"] else pal["main"]) if name != "phone" or not p.get("on_it") else self._on_it(p, pal["ink"]))
        if p.get("strike") is not None and self.t > p["strike"]:  # crossed out: a stroke with a light edge, seen on the thing and beside it
            g = P(self.t, p["strike"], 0.30, "in_out_cubic")
            x0, dx, dy = x + .43 * n, -.86 * n * g, -.42 * n * g
            for tint, w in (("#ffffff", 44), (pal["ink"], 26)):
                c.drawLine(x0, y + .27 * n, x0 + dx, y + .27 * n + dy, stroke(tint, 1, w))
        if name == "camera":  # it is recording
            q = _path("REC", self.L["font"], 40)
            X, Y = self.S["hw"] - 170 if not self.S["wide"] else x + .36 * n, min(y + .56 * n, .80 * self.S["hh"])
            if (u / 0.58) % 1 < 0.55:
                c.drawCircle(X - 78, Y, 15, paint(pal["main"]))
            c.save()
            c.translate(X, Y)
            c.drawPath(q, paint("#ffffff" if self.dark else pal["ink"]))
            c.restore()

    def behind(self, name, x, y, n, d, u):
        """What is drawn round a thing."""
        c, pal = self.c, self.pal
        ink = "#ffffff" if self.dark else pal["ink"]
        if name == "lens":
            c.drawCircle(x, y, .36 * n * P(u, .05, .7), paint(pal["main"]))
            for i, r in enumerate((.42, .53, .64, .76)):
                g = P(u, .25 + .12 * i, .7)
                if g > 0:
                    c.drawCircle(x, y, n * r * (0.86 + .14 * g), stroke(ink, (.30 - .055 * i) * g, 1.8))
        elif name == "mic":
            for s in (-1, 1):
                for i in range(9):
                    h = .30 * n * (.25 + .75 * abs(math.sin(5.1 * u + 1.7 * i + (s > 0) * .8)) * abs(math.sin(2.3 * u + .9 * i))) * (1 - .065 * i)
                    X = x + s * (.20 * n + i * .040 * n)
                    if abs(X) < self.S["hw"] - 26 or self.S["wide"]:
                        c.drawRoundRect(rect(X - 7, y - h / 2, X + 7, y + h / 2), 7, 7, paint(pal["on"] if self.p["ground"] == "main" else pal["main"], .42))
        elif name == "megaphone" and d > 0:
            for i in range(3):
                g = (d * 1.1 + i / 3) % 1
                r = n * (.34 + .26 * g)
                c.drawArc(rect(x + .10 * n - r, y - .08 * n - r, x + .10 * n + r, y - .08 * n + r), -48, 72, False, stroke(pal["main"] if self.p["ground"] != "main" else pal["on"], .7 * math.sin(math.pi * g), 13))
        elif name == "bulb" and d > 0:
            g = act(name, d, u, 0)["k"]
            q = skia.GradientShader.MakeRadial(skia.Point(x, y - .12 * n), .62 * n, [B.color(self._hot(name), .50 * g), B.color(self._hot(name), 0)])
            c.drawCircle(x, y - .12 * n, .62 * n, skia.Paint(Shader=q, AntiAlias=True))
            for i in range(9):
                if i not in (4, 5):
                    with at(c, x, y - .10 * n, 1, i * 40 + 10):
                        z = P(d, .10 + .02 * i, .3)
                        c.drawLine(0, -.37 * n - .02 * n, 0, -.37 * n - .07 * n * z, stroke(self._hot(name) if self.p["ground"] != "night" else "#ffffff", z, 9))
        elif name == "pin":
            for i in range(3):
                g = clamp((u - .55 - .22 * i) / .9)
                if 0 < g < 1:
                    c.save()
                    c.translate(x, y + .39 * n)
                    c.scale(1, .28)
                    c.drawCircle(0, 0, .42 * n * g, stroke(pal["main"] if self.p["ground"] != "main" else pal["on"], .8 * (1 - g), 12))
                    c.restore()
        elif name == "rocket":
            X, Y, g = x - .14 * n, y + .28 * n - 60 * P(d, 0, .8, "in_out_cubic"), .8 + .2 * math.sin(51 * u)
            with at(c, x, Y - .28 * n, 1, 16):
                for w, h, col, a in ((.085, .36, pal["main"], .55), (.055, .26, "#ffb14a", .95), (.028, .16, "#fff3d6", 1)):
                    q = skia.Path()
                    q.moveTo(-w * n, .28 * n)
                    q.quadTo(-w * n * .9, (.28 + .6 * h) * n, 0, (.28 + h * g) * n)
                    q.quadTo(w * n * .9, (.28 + .6 * h) * n, w * n, .28 * n)
                    q.close()
                    c.drawPath(q, blurred(col, a, 9))
        elif name == "target" and d > .13:
            g = clamp((d - .13) / .5)
            c.drawCircle(x, y, .42 * n + .16 * n * (1 - (1 - g) ** 2), stroke(pal["main"] if self.p["ground"] != "main" else pal["on"], .6 * (1 - g), 14))

    def podium(self):
        c, p, u = self.c, self.p, self.u
        x, y, n = self.spot["stand"]
        n = min(2 * self.S["hw"], 1.25 * n) if not self.S["wide"] else n * 1.05
        y = self.S["hh"] - n / 2
        up = lambda i, h: -1.7 + (h + 1.7) * P(u, .10 + .10 * i, .75, "out_back")
        V = (up(1, -.12), up(0, .20), up(2, -.20))
        im = props3d.draw("pillars", int(min(1400, n * self.S["zoom"] * self.unit * 1.2)) // 4 * 4, self._hot("pillars"), V=V)
        c.drawImageRect(skia.Image.fromarray(im, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps(), rect(x - n / 2, y - n / 2, x + n / 2, y + n / 2), B.FAR)
        for i, q in enumerate(p.get("items", [])[:3]):
            slot_ = slot(i, len(p["items"]), self.L.get("rtl", True))
            d = self.t - q["t"]
            if d < -0.02:
                continue
            m = (.34 if slot_ != 1 else .40) * n
            top = y - V[slot_] / props3d.HALF * n / 2 * .985
            home = top - .37 * m
            h = clamp(d / .30)
            fall = -(1 - h * h) * 0.9 * n if h < 1 else -.09 * m * abs(math.sin((d - .30) * 9)) * math.exp(-5.5 * (d - .30))
            if q.get("asset"):
                im = self.image(q["asset"])
                z = m * .9 / max(im.width(), im.height())
                put(c, im, rect(x + .84 * (slot_ - 1) / props3d.HALF * n / 2 - im.width() * z / 2, top + fall - im.height() * z, x + .84 * (slot_ - 1) / props3d.HALF * n / 2 + im.width() * z / 2, top + fall))
            else:
                self._draw(q["thing"], x + .84 * (slot_ - 1) / props3d.HALF * n / 2, home + fall, m, d - (.1 if q["thing"] == "chart" else .5), max(0, d), clamp(d / 3), self._on_it(q, self.pal["on"]))

    # --- the client's own things
    def picture(self):
        c, p, u = self.c, self.p, self.u
        im = self.image(p["asset"])
        x, y, n = self.spot["stand"]
        w = min(0.92 * n, 0.92 * n * im.width() / im.height())
        h = w * im.height() / im.width()
        g, turn = 0.90 + 0.10 * P(u, 0.1, 0.6) + 0.02 * u, 2.4 * math.sin(0.9 * u - .8)
        with at(c, x, y + 7 * math.sin(1.5 * u), g, turn):
            r = rect(-w / 2, -h / 2, w / 2, h / 2)
            if B.Shot._solid(im.uniqueID(), im):  # a photograph: a print with a white border
                self._shadow(r, 0.36, 26, 28, 30)
                c.drawRoundRect(r, 30, 30, paint("#ffffff"))
                c.clipRRect(skia.RRect.MakeRectXY(rect(-w / 2 + 14, -h / 2 + 14, w / 2 - 14, h / 2 - 14), 20, 20), True)
            else:
                B.soft(c, im, r, "#140a08", 0.42, 0.03, 0.0, 0.04)
            put(c, im, r)

    def end(self):
        c, p, u, pal = self.c, self.p, self.u, self.pal
        g = p["ground"]
        if (m := p.get("mark")) and self.t > m["t"]:
            e = P(self.t, m["t"], .55, "out_back")
            with at(c, m["x"], m["y"], max(.02, e), -30 * (1 - e)):
                R, how = m["r"], m.get("as", "disc")
                if how != "disc":
                    im = self.image(m["asset"])
                    im = _bare(im) if how == "bare" else im
                    z = 2 * R / max(im.width(), im.height())
                    w, h = im.width() * z / 2, im.height() * z / 2
                    box = rect(-w, -h, w, h)
                    if how == "tile":  # like an app's icon
                        c.drawRoundRect(box.makeOffset(0, 12), .44 * R, .44 * R, blurred("#000000", .30, 22))
                        c.clipRRect(skia.RRect.MakeRectXY(box, .44 * R, .44 * R), True)
                    put(c, im, box)
                else:
                    c.drawCircle(0, 12, R, blurred("#000000", .30, 22))
                    c.drawCircle(0, 0, R, paint("#ffffff" if g != "paper" or m.get("asset") else pal["main"]))
                if how == "disc" and m.get("asset"):
                    im = self.image(m["asset"])
                    z = 1.50 * R / math.hypot(im.width(), im.height()) * 1.12
                    put(c, im, rect(-im.width() * z / 2, -im.height() * z / 2, im.width() * z / 2, im.height() * z / 2))
        if (b := p.get("pill")) and self.t > b["t"]:
            e = P(self.t, b["t"], .45, "out_back")
            with at(c, b["x"], b["y"] + 90 * (1 - e), max(.02, .8 + .2 * e)):
                q = rect(-b["w"] / 2, -b["h"] / 2, b["w"] / 2, b["h"] / 2)
                back = pal["main"] if g == "paper" else "#ffffff"
                c.drawRoundRect(q.makeOffset(0, 12), b["h"] / 2, b["h"] / 2, blurred("#000000", .28 * clamp(e), 18))
                c.drawRoundRect(q, b["h"] / 2, b["h"] / 2, paint(back, clamp(e)))
                s = .30 * b["h"]
                with at(c, b["icon_x"], 0, s / 50):
                    world.icon(c, b.get("icon", "chat"), pal["on"] if g == "paper" else pal["main"], back)


# --- one frame ----------------------------------------------------------------------------------------------------

def _page(L, i, t, S, unit, who, image, size, words):
    w, h = round(size[0] * unit), round(size[1] * unit)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    z = S["zoom"] * unit
    c.translate(w / 2, h / 2)
    c.scale(z, z)
    Page(c, L, i, t, S, unit, who, image, size, words).draw()
    return surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    """Finished RGB frame of the layer at t seconds from its start."""
    S, i = stage(*size), page_at(L, t)
    new = _page(L, i, t, S, unit, who, image, size, words)
    long = slide(L, i)
    u = (t - L["pages"][i]["t"]) / long if long else 1
    if u >= 1:
        return np.ascontiguousarray(new)
    old = _page(L, i - 1, t, S, unit, who, image, size, words)
    way = L["pages"][i].get("move", "left")
    side = way in ("left", "right")
    n = new.shape[1] if side else new.shape[0]
    first = way in ("left", "up")  # the new page lies before the old one on the strip
    strip = np.concatenate([new, old] if first else [old, new], 1 if side else 0)
    edge = strip[:, n - 1:n + 1] if side else strip[n - 1:n + 1]
    edge[:] = (edge * 0.72).astype(np.uint8)  # the fold between two pages
    s = float(_S(clamp(u)))
    speed = (float(_S(clamp(u + .5 / 30 / long))) - float(_S(clamp(u - .5 / 30 / long)))) * n
    k = int(speed * 0.5) // 2 * 2 + 1  # half a frame of light, as a camera has it
    if k >= 3:
        strip = cv2.blur(strip, (k, 1) if side else (1, k), borderType=cv2.BORDER_REPLICATE)
    x = min(n, max(0, round(n * ((1 - s) if first else s))))
    return np.ascontiguousarray(strip[:, x:x + n] if side else strip[x:x + n])


# --- what the renderer and the checks ask of a scene -----------------------------------------------------------

def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, L["end"] - L["start"] - 1 / 30, size, unit, who, image, words).astype(np.float32) / 255


def person_box(L, size): return None  # the person is there on some pages: see person_at
def needs_before(L, t): return False
def needs_matte(L): return bool(L.get("who")) and any(p.get("show") == "person" for p in L["pages"])
def moving(q): return False
def word_at(L, q, t, size): return word_box(q)
def on_screen(L, q, size): return (to_frame(word_box(q), size, 1.0), [v + 1e5 * q["page"] * (n % 2 == 0) for n, v in enumerate(word_box(q))])  # pages lie beside each other


def at_rest(L, q):
    """The second at which a word is sharp and the camera stands."""
    i = q["page"]
    p = L["pages"]
    stop = (p[i + 1]["t"] if i + 1 < len(p) else L["end"] - L["start"]) - 0.02
    return round(min(max(q["t"] + IN + 0.05, p[i]["t"] + slide(L, i) + 0.02), stop), 2)


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if not L.get("pages"):
        return [*out, "needs pages, a list of {\"t\", \"ground\", \"show\"}"]
    end, before = L["end"] - L["start"], -1.0
    shows = (*SHOWS, *(n for n in props3d.THINGS if n != "pillars"))
    for i, p in enumerate(L["pages"]):
        if not isinstance(p.get("t"), (int, float)) or p["t"] < before + 0.3 or p["t"] >= end or (i == 0 and p["t"] != 0):
            out.append(f"pages.{i}: t {p.get('t')} is not in order; the first page is there at 0, each stays at least 0.3 seconds")
        else:
            before = p["t"]
        if p.get("ground") not in GROUNDS:
            out.append(f"pages.{i}: unknown ground '{p.get('ground')}' (use {', '.join(GROUNDS)})")
        if p.get("show") not in shows:
            out.append(f"pages.{i}: unknown show '{p.get('show')}' (use {', '.join(shows)})")
        if p.get("move", "left") not in MOVES:
            out.append(f"pages.{i}: unknown move '{p['move']}' (use {', '.join(MOVES)})")
        if p.get("scene") and p["scene"] not in poem.SCENES_:
            out.append(f"pages.{i}: unknown scene '{p['scene']}' (use {', '.join(n for n in poem.SCENES_ if n != 'own')})")
        if p.get("show") == "picture" and not p.get("asset"):
            out.append(f"pages.{i}: a picture needs an asset")
        if p.get("show") == "podium":
            for n, q in enumerate(p.get("items") or []):
                if "t" not in q or q.get("thing") not in props3d.THINGS and "asset" not in q:
                    out.append(f"pages.{i}.items.{n} needs a t, and a thing or an asset")
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "font", "size", "x", "y", "t", "page") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a word out")
        elif not 0 <= q["page"] < len(L["pages"]):
            out.append(f"words.{i}: there is no page {q['page']}")
    if needs_matte(L) and not L.get("box"):
        out.append("does not say which part of the footage to cut out (box)")
    if any(p.get("show") in ("player", "frame") and not p.get("scene") for p in L["pages"]) and not L.get("view"):
        out.append("does not say which part of the footage to show (view)")
    return out


def assets(L):
    return [q["asset"] for p in L["pages"] for q in (p, *(p.get("items") or []), p.get("mark") or {}) if q.get("asset")]
