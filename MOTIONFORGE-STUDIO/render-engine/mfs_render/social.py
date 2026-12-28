"""Still pictures for a film's post: covers (thumbnails) and the slides of a carousel, drawn from a plan.

Everything is measured in pixels of the finished picture. A cover keeps its words where the profile grid does not crop them.
The slides of a carousel meet at the same height with the same line, so they join whichever way the phone swipes: an app in
Arabic may turn the order round, and a picture laid across two slides would then be torn.
"""
import math

import cv2
import numpy as np
import skia

from mfs_comp import stack
from mfs_core.errors import StudioError
from mfs_isolation.matting import FineStore
from mfs_motion import dot
from mfs_motion.brand_scenes import color, paint
from mfs_timeline import timeline as T
from mfs_type.fonts import is_arabic_char
from mfs_type.layout import cached, fit_size

from . import art
from .render import Renderer

SIZES = {"reel": (1080, 1920), "youtube": (1920, 1080), "feed": (1080, 1350), "square": (1080, 1080)}
SLIDE = SIZES["feed"]
KINDS = ("cover", "word", "picture", "grid", "steps", "list", "end")
COLOURS = ("main", "hot", "light", "ink", "deep", "soft")
TONES = ("light", "main")
PICTURES = ("asset", "prop", "person", "film", "letter")
SMALLEST = 34  # pixels of a 1080 wide picture: smaller type cannot be read on a phone
FAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
NEAR = skia.SamplingOptions(skia.CubicResampler.Mitchell())
SHEET = dot.SHEET


def mix(a, b, k): return dot.mix(a, b, k)
def rgb(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def contrast(a, b):
    lum = lambda x: float(np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722])
    x, y = sorted((lum(np.asarray(a, float)), lum(np.asarray(b, float))))
    return (y + 0.05) / (x + 0.05)


# --- pictures ---------------------------------------------------------------------------------------------

def _trim(px):
    """Premultiplied RGBA without its empty margin."""
    ys, xs = np.where(px[..., 3] > 6)
    if not len(ys):
        raise StudioError("A picture of the plan is empty")
    return np.ascontiguousarray(px[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def _skia(px):
    return skia.Image.fromarray(np.ascontiguousarray(px), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType).withDefaultMipmaps()


class Shelf:
    """The pictures a plan may use: the project's own files, the studio's drawings, and the film itself."""

    def __init__(self, project, tl):
        self.p, self.tl = project, tl
        if tl:  # a post of its own has no film
            self.film = Renderer(project, tl)
            self.bare = Renderer(project, {**tl, "layers": [x for x in tl["layers"] if x["type"] in ("video", "subject") or x in self.film.scenes]})
        self._got = {}

    def get(self, q, colours):
        key = repr(sorted(q.items())) + repr(colours if "letter" in q else "")
        if key not in self._got:
            self._got[key] = getattr(self, "_" + next(k for k in PICTURES if k in q))(q, colours)
        return self._got[key]

    def _pixels(self, im):
        return im.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)

    def _asset(self, q, colours):
        im = skia.Image.open(str(self.p.path(self.p.data["assets"][q["asset"]]["file"])))
        if im is None:
            raise StudioError(f"Cannot read image asset '{q['asset']}'")
        px = self._pixels(im)
        if (cell := q.get("cell")) is not None:  # one of the views of a thing that turns in the film
            cols, n, side = SHEET
            px = px[cell // cols * side:(cell // cols + 1) * side, cell % cols * side:(cell % cols + 1) * side]
        return {"image": _skia(_trim(px)), "cut": bool((px[0, 0, 3] < 9) or (px[-1, -1, 3] < 9))}

    def _prop(self, q, colours):
        from mfs_motion.brand_scenes import PROPS
        return {"image": _skia(_trim(self._pixels(skia.Image.open(str(PROPS / f"{q['prop']}.webp"))))), "cut": True}

    def frame(self, t):
        return min(max(int(round(t * self.film.fps)), 0), self.tl["duration_frames"] - 1)

    def _film(self, q, colours):
        f = self.frame(q["film"])
        r = self.film if q.get("words", True) else self.bare
        s = next(s for s in self.tl["segments"] if s["start"] <= f < s["start"] + T.length(s))
        if r.needs_matte(s):
            r.store.ensure(s["source"], self.p.path("work", f"{s['source']}.mp4"), r.info(s["source"]), s["in"], s["out"])
        on = r.scene_at((f + 1e-4) / r.fps)
        if on and not q.get("words", True):
            next(iter(r.plates(f, f + 1, skip=True)))
            px = np.rint(np.clip(r.scene(on, f, words=False), 0, 1) * 255).astype(np.uint8)
        else:
            px = r.still(f)
        if box := q.get("box"):
            h, w = px.shape[:2]
            px = px[round(box[1] * h):round(box[3] * h), round(box[0] * w):round(box[2] * w)]
        return {"image": _skia(np.dstack([px, np.full(px.shape[:2], 255, np.uint8)])), "cut": False}

    def _person(self, q, colours):
        f = self.frame(q["person"])
        s = next(s for s in self.tl["segments"] if s["start"] <= f < s["start"] + T.length(s))
        n, src = min(s["in"] + f - s["start"], s["out"] - 1), s["source"]
        info, video = self.film.info(src), self.p.path("work", f"{src}.mp4")
        store = FineStore(self.p.path("work", "mattes"), self.p.config["matting"])
        store.ensure(src, video, info, n, n + 1)
        a = next(iter(store.read(src, n, n + 1, info)))
        a = a.reshape(a.shape[:2])
        cap = cv2.VideoCapture(str(video))
        cap.set(cv2.CAP_PROP_POS_FRAMES, n)
        ok, px = cap.read()
        cap.release()
        if not ok:
            raise StudioError(f"No picture of the footage at {q['person']} s")
        k = max(1.0, 1500 / max(px.shape[:2]))  # phone footage is small: enlarged once, with a good filter, picture and edge alike
        size = (round(px.shape[1] * k), round(px.shape[0] * k))
        px, a = cv2.resize(px[..., ::-1], size, interpolation=cv2.INTER_LANCZOS4), cv2.resize(a, size, interpolation=cv2.INTER_CUBIC)
        if a.max() < 128:
            raise StudioError(f"Nobody is in the picture at {q['person']} s")
        n_, lab, stats, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8))
        keep = cv2.dilate((lab == 1 + int(np.argmax(stats[1:, 4]))).astype(np.uint8), np.ones((9, 9), np.uint8))
        a = a * keep
        if not q.get("whole"):  # down to where the figure is widest: below that a desk or a counter often cuts into it
            wide = (a > 100).sum(1)
            low = int(np.where(wide >= 0.93 * wide.max())[0][-1]) - round(0.012 * size[1])
            px, a = np.ascontiguousarray(px[:low]), np.ascontiguousarray(a[:low])
        out = stack.subject_rgba(px.astype(np.float32) / 255, a.astype(np.float32) / 255, k).astype(np.float32)
        out[..., :3] *= out[..., 3:] / 255
        ys, xs = np.where(a > 100)
        edges = (bool(xs.min() < 6), bool(xs.max() > size[0] - 7))
        top = ys < ys.min() + 0.22 * np.ptp(ys)
        head = (float(np.median(xs[top])) - xs.min()) / max(1, np.ptp(xs))
        return {"image": _skia(_trim(np.rint(out).astype(np.uint8))), "cut": True, "edges": edges, "head": head}

    def _letter(self, q, colours):
        """The last letter of a name whose dot is missing, from the film of the dot."""
        G = dot.letters(q["letter"], next(x["font"] for x in self.tl["layers"] if x["type"] == "dot"))
        b = G["last"].computeTightBounds()
        k = 900 / b.width()
        surf = skia.Surface(960, round(b.height() * k) + 60)
        c = surf.getCanvas()
        c.translate(30, 30)
        c.scale(k, k)
        c.translate(-b.left(), -b.top())
        c.drawPath(G["last"], paint(colours["ink"]))
        x, y, r = G["dots"][0]
        c.drawCircle(x, y, r * 1.02, paint(colours["hot"], 1, Style=skia.Paint.kStroke_Style, StrokeWidth=13, StrokeCap=skia.Paint.kRound_Cap, PathEffect=skia.DashPathEffect.Make([25, 32], 0)))
        return {"image": _skia(_trim(self._pixels(surf.makeImageSnapshot()))), "cut": True}


# --- drawing -----------------------------------------------------------------------------------------------------

def rect(x0, y0, x1, y1): return skia.Rect.MakeLTRB(x0, y0, x1, y1)


class Board:
    """One picture being drawn. Remembers where its words stand, so that they can be checked."""

    def __init__(self, size, plan, shelf, tone, words=True):
        self.W, self.H = size
        self.k = min(size) / 1080
        self.plan, self.shelf, self.words, self.tone = plan, shelf, words, tone
        self.pal, self.F = plan["colors"], plan["fonts"]
        self.surface = skia.Surface(*size)
        self.c = self.surface.getCanvas()
        self.said, self.look, self.places = [], [], {}

    def pixels(self):
        return np.ascontiguousarray(self.surface.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3])

    # what a colour is called on the ground it stands on
    def ink(self, name="ink", tone=None):
        p, light = self.pal, (tone or self.tone) == "light"
        if name == "key":
            return p["main"] if light else p["soft"]
        if name == "quiet":
            return mix(p["ink"], p["light"], 0.25) if light else mix("#ffffff", p["main"], 0.12)
        return p["ink"] if light else "#ffffff"

    def ground(self):
        p, light = self.pal, self.tone == "light"
        a, z = (mix(p["light"], "#ffffff", 0.75), p["light"]) if light else (mix(p["main"], "#ffffff", 0.10), mix(p["main"], p["deep"], 0.38))
        self.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(self.W / 2, 0.42 * self.H), 0.62 * math.hypot(self.W, self.H), [color(a, 1), color(z, 1)])))
        q, gap = skia.Path(), 108 * self.k
        for i in range(int(self.W / gap) + 2):
            for j in range(int(self.H / gap / 0.9) + 2):
                q.addCircle((i + (0.5 if j % 2 else 0)) * gap, j * gap * 0.9, (3.0 + 2.0 * math.sin(0.9 * i + 0.7 * j)) * self.k)
        self.c.drawPath(q, paint(p["deep"] if light else "#ffffff", 0.07))

    def disc(self, x, y, r):
        """The quiet round place a picture stands on."""
        p = self.pal
        top, low = (mix(p["main"], "#ffffff", 0.72), mix(p["main"], "#ffffff", 0.86)) if self.tone == "light" else (mix(p["main"], "#ffffff", 0.26), mix(p["main"], "#ffffff", 0.08))
        self.c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(x, y - r), skia.Point(x, y + r)], [color(top, 0.9), color(low, 0.55)])))

    def ball(self, x, y, r, tone=None):
        p, c = {**self.pal, **({"hot": tone} if tone else {})}, self.c
        c.save()
        c.translate(x, y)
        dot._ball(c, 0, 0, r, p)
        c.restore()

    def write(self, text, box, font="display", big=200, tone="ink", align="center", lh=1.25, on=None, place="middle", least=SMALLEST, key="key", wrap=True):
        """Text as large as fits the box. A word that starts with * takes the key colour; | starts a new line. Returns the inked box."""
        rows = [r.split() for r in str(text).replace("|", "\n").split("\n") if r.strip()]
        star = ["*" in w for r in rows for w in r]
        plain = "\n".join(" ".join(w.replace("*", "") for w in r) for r in rows)
        x0, y0, x1, y1 = box
        spec = self.F.get(font, font)
        size = round(min(big * self.k, fit_size(plain, spec, x1 - x0, y1 - y0, lh, wrap=wrap)), 1)
        lay = cached(plain, spec, size, x1 - x0 if wrap else None, align, lh, base="rtl" if any(map(is_arabic_char, plain)) else "ltr")
        a, b, c, d = lay.bounds
        x = {"center": (x0 + x1) / 2 - (a + c) / 2, "right": x1 - c, "left": x0 - a}[align]
        y = {"middle": (y0 + y1) / 2 - (b + d) / 2, "top": y0 - b, "bottom": y1 - d}[place]
        for u in lay.units:
            col = self.ink(key if star[u.word] else tone, on)
            self.said.append({"text": plain, "color": col, "size": size, "least": least * self.k, "box": (x + u.x + u.ink.left(), y + u.y + u.ink.top(), x + u.x + u.ink.right(), y + u.y + u.ink.bottom())})
            if self.words:
                self.c.save()
                self.c.translate(x + u.x, y + u.y)
                self.c.drawPath(u.path, paint(col))
                self.c.restore()
        return x + a, y + b, x + c, y + d

    def shadow(self, x, y, w, a=0.30):
        self.c.drawOval(rect(x - w / 2, y - 0.055 * w, x + w / 2, y + 0.055 * w), paint(self.pal["deep"], a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.05 * w)))

    def picture(self, q, box, foot=True, shade=True):
        """One picture in its box: a cut-out stands on the lower edge, anything else becomes a card with round corners."""
        got = self.shelf.get(q, self.pal)
        im, (x0, y0, x1, y1) = got["image"], box
        k = min((x1 - x0) / im.width(), (y1 - y0) / im.height())
        w, h = im.width() * k, im.height() * k
        x, y = (x0 + x1) / 2, (y1 - h / 2 if foot else (y0 + y1) / 2)
        c = self.c
        if got["cut"] and foot and shade:
            self.shadow(x, y + h / 2 - 0.01 * h, 0.82 * w)
        c.save()
        c.translate(x, y)
        r = rect(-w / 2, -h / 2, w / 2, h / 2)
        p = skia.Paint(AntiAlias=True)
        if not got["cut"]:
            R = skia.RRect.MakeRectXY(r, 46 * self.k, 46 * self.k)
            c.save()
            c.translate(0, 20 * self.k)
            c.drawRRect(R, paint(self.pal["deep"], 0.35, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26 * self.k)))
            c.restore()
            c.clipRRect(R, True)
        c.drawImageRect(im, r, NEAR if k > 1 else FAR, p)
        c.restore()
        return x - w / 2, y - h / 2, x + w / 2, y + h / 2

    def bust(self, q, y0):
        """The person from y0 down to the lower edge, where the picture itself cuts them off."""
        got, W, H = self.shelf.get(q, self.pal), self.W, self.H
        im = got["image"]
        z = (H - y0) / im.height()
        w = im.width() * z
        x = W / 2 - got["head"] * w  # the head in the middle, a side the camera cut off never inside the picture
        if got["edges"][1] and x + w < W + 3:
            x = W + 3 - w
        if got["edges"][0] and x > -3:
            z, x = (z * (x + w + 3) / w, -3) if x + w > W else (z, -3)
            w = im.width() * z
        self.c.drawImageRect(im, rect(x, y0, x + w, y0 + im.height() * z), NEAR if z > 1 else FAR, skia.Paint(AntiAlias=True))

    def pictures(self, qs, box):
        """One picture alone, or several standing side by side: the first in the middle and in front."""
        x0, y0, x1, y1 = box
        if len(qs) == 1:
            return self.picture(qs[0], box)
        n = len(qs)
        if n > 3 and y1 - y0 > 0.5 * (x1 - x0):  # room upwards: one in front, the others behind it, higher up on both sides
            w, h = x1 - x0, y1 - y0
            spots = [(0.50, 0.0, 0.62, 0.62), (0.85, 0.10, 0.36, 0.52), (0.15, 0.10, 0.36, 0.52), (0.31, 0.50, 0.36, 0.50), (0.70, 0.50, 0.36, 0.50)][:n]
            for i in sorted(range(len(spots)), reverse=True):
                x, up, wide, tall = spots[i]
                m, low = x0 + x * w, y1 - up * h
                self.picture(qs[i], (m - wide * w / 2, low - tall * h, m + wide * w / 2, low), shade=up < 0.4)
            return None
        order = sorted(range(n), key=lambda i: (i + 1) // 2 * (1 if i % 2 else -1))  # 0 in the middle, 1 right of it, 2 left of it ...
        big = [1 - 0.16 * ((i + 1) // 2) for i in range(n)]
        rel = [big[i] * (y1 - y0) * min(1.25, self.shelf.get(qs[i], self.pal)["image"].width() / self.shelf.get(qs[i], self.pal)["image"].height()) for i in range(n)]
        lap = 0.88
        k = min(1.0, (x1 - x0) / (sum(rel) * lap + (1 - lap) * max(rel)))
        x, spots = (x0 + x1) / 2 - k * lap * sum(rel) / 2, {}
        for i in order:
            spots[i] = (x + k * lap * rel[i] / 2, k * rel[i])
            x += k * lap * rel[i]
        for i in sorted(range(n), reverse=True):
            m, w = spots[i]
            h, low = k * big[i] * (y1 - y0), y1 - 0.035 * (y1 - y0) * ((i + 1) // 2)
            self.picture(qs[i], (m - w / 2, low - h, m + w / 2, low))

    def pill(self, text, x, y, h, fill, ink, font="display"):
        """A button with its words. Returns its width."""
        size = 0.46 * h
        b = cached(text, self.F[font], size, None, "center").bounds
        w = b[2] - b[0] + 1.15 * h
        r = rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        self.c.save()
        self.c.translate(0, 0.08 * h)
        self.c.drawRoundRect(r, h / 2, h / 2, paint(self.pal["deep"], 0.35, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.10 * h)))
        self.c.restore()
        self.c.drawRoundRect(r, h / 2, h / 2, paint(fill))
        lay = cached(text, self.F[font], size, None, "center")
        for u in lay.units:
            X, Y = x - (b[0] + b[2]) / 2 + u.x, y - (b[1] + b[3]) / 2 + u.y
            self.said.append({"text": text, "color": ink, "size": size, "least": SMALLEST * self.k, "box": (X + u.ink.left(), Y + u.ink.top(), X + u.ink.right(), Y + u.ink.bottom())})
            if self.words:
                self.c.save()
                self.c.translate(X, Y)
                self.c.drawPath(u.path, paint(ink))
                self.c.restore()
        return w

    def brand(self, box, align="center", big=120):
        """The logo if the project has one, or the name."""
        if self.plan.get("logo"):
            im = self.shelf.get({"asset": self.plan["logo"]}, self.pal)["image"]
            x0, y0, x1, y1 = box
            k = min((x1 - x0) / im.width(), (y1 - y0) / im.height())
            w, h = k * im.width(), k * im.height()
            x = {"center": (x0 + x1 - w) / 2, "right": x1 - w, "left": x0}[align]
            self.c.drawImageRect(im, rect(x, (y0 + y1 - h) / 2, x + w, (y0 + y1 + h) / 2), FAR, skia.Paint(AntiAlias=True))
            return x, (y0 + y1 - h) / 2, x + w, (y0 + y1 + h) / 2
        L = next((x for x in self.shelf.tl["layers"] if x["type"] == "dot" and x["name"] == self.plan.get("brand")), None)
        if L:  # a name with a dot of its own keeps it, in its colour
            G, (x0, y0, x1, y1) = dot.letters(L["name"], L["font"]), box
            a, b, c, d = G["box"]
            k = min((x1 - x0) / (c - a), (y1 - y0) / (d - b), big * self.k / 700)
            x = {"center": (x0 + x1) / 2 - k * (a + c) / 2, "right": x1 - k * c, "left": x0 - k * a}[align]
            y = (y0 + y1) / 2 - k * (b + d) / 2
            self.said.append({"text": L["name"], "color": self.ink(), "size": 1000 * k, "least": 30 * self.k, "box": (x + k * a, y + k * b, x + k * c, y + k * d)})
            if self.words:
                self.c.save()
                self.c.translate(x, y)
                self.c.scale(k, k)
                for q in (G["last"], G["rest"]):
                    self.c.drawPath(q, paint(self.ink()))
                self.c.restore()
                for u, v, r in G["dots"]:
                    self.ball(x + k * u, y + k * v, k * r)
            return x + k * a, y + k * b, x + k * c, y + k * d
        if self.plan.get("brand"):
            return self.write(self.plan["brand"], box, "display", big, align=align)


# --- covers -----------------------------------------------------------------------------------------------------------

def cover(plan, q, shelf, words=True):
    """One thumbnail. q: headline, pictures, tone, size, tag."""
    size = SIZES[q.get("size", "reel")]
    B = Board(size, plan, shelf, q.get("tone", "main"), words)
    W, H, k = B.W, B.H, B.k
    if q.get("layers"):
        B.look = art.compose(B, q)
        return B
    pics = q.get("pictures") or []
    B.ground()
    wide = W > H
    keep = 0 if H < 1.4 * W else (H - W * 4 / 3) / 2  # the profile shows the middle 3:4 of a tall cover
    top, low = keep + 70 * k, H - keep - 70 * k
    film = pics and "film" in pics[0]
    if film:  # the film itself, under the words
        im = shelf.get(pics[0], B.pal)["image"]
        z = max(W / im.width(), H / im.height())
        w, h = im.width() * z, im.height() * z
        B.c.drawImageRect(im, rect((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2), NEAR if z > 1 else FAR, skia.Paint(AntiAlias=True))
        tone = B.pal["light"] if B.tone == "light" else mix(B.pal["main"], B.pal["deep"], 0.6)
        up = q.get("place", "top") == "top"
        ends = [skia.Point(0, 0 if up else H), skia.Point(0, 0.56 * H if up else 0.44 * H)]
        if q.get("veil", 1) and q.get("headline"):
            B.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear(ends, [color(tone, 0.96 * q.get("veil", 1)), color(tone, 0.85 * q.get("veil", 1)), color(tone, 0)], [0, 0.62, 1])))
        box = (80 * k, top, W - 80 * k, top + 0.30 * H) if up else (80 * k, low - 0.30 * H, W - 80 * k, low)
        if q.get("headline"):
            B.write(q["headline"], box, big=q.get("big", 250), place="top" if up else "bottom")
    elif wide:
        B.disc(0.27 * W, 0.56 * H, 0.42 * H)
        if pics:
            person = "person" in pics[0]
            B.pictures(pics, (50, 60 if person else 150, 0.52 * W, H + (4 if person else -90)))
        B.write(q["headline"], (0.53 * W, 130, W - 90, H - 230), big=q.get("big", 250))
        B.brand((0.53 * W, H - 200, W - 90, H - 80), big=90)
    else:
        person = pics and "person" in pics[0]
        head = 0.29 * H if person else 0.31 * H
        if pics and "letter" in pics[0]:
            head = 0.27 * H
        B.disc(W / 2, 0.69 * H, 0.47 * W)
        if person:  # the shoulders run out of the picture, as they do in the footage
            B.bust(pics[0], top + head + 40 * k)
        elif pics:
            B.pictures(pics, (70 * k, top + head + 50 * k, W - 70 * k, low - 110 * k))
        if q.get("tag", True) and not person:
            B.brand((200 * k, low - 80 * k, W - 200 * k, low), big=84)
        B.write(q["headline"], (80 * k, top, W - 80 * k, top + head), big=q.get("big", 260))
    return B


# --- slides ------------------------------------------------------------------------------------------------------------------

def thread(B, i, n):
    """The line that runs through every slide. It meets both edges at one height, so any two slides join; the ball on it shows how far one is."""
    W, y, p = B.W, B.H - 104, skia.Path()
    p.moveTo(-10, y)
    for a in range(-10, W + 11, 6):
        p.lineTo(a, y - 24 * math.sin(2 * math.pi * a / W) * math.sin(math.pi * a / W) ** 2)
    B.c.drawPath(p, paint(B.pal["main"] if B.tone == "light" or B.plan["carousel"][i].get("kind") == "end" else "#ffffff", 0.45, Style=skia.Paint.kStroke_Style, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap, PathEffect=skia.DashPathEffect.Make([0.1, 24], 0)))
    if i:
        x = W - W * (i + 0.5) / n
        B.ball(x, y - 24 * math.sin(2 * math.pi * x / W) * math.sin(math.pi * x / W) ** 2, 25)


def _card(B, box, r=44):
    c = B.c
    c.save()
    c.translate(0, 12)
    c.drawRoundRect(rect(*box), r, r, paint(B.pal["deep"], 0.20, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18)))
    c.restore()
    c.drawRoundRect(rect(*box), r, r, paint("#ffffff"))


def _tick(B, x, y, r):
    p = skia.Path()
    p.moveTo(x - 0.42 * r, y + 0.04 * r)
    p.lineTo(x - 0.10 * r, y + 0.36 * r)
    p.lineTo(x + 0.46 * r, y - 0.30 * r)
    B.c.drawPath(p, paint("#ffffff", 1, Style=skia.Paint.kStroke_Style, StrokeWidth=0.20 * r, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))


def slide(plan, i, shelf, words=True):
    """Slide i of the carousel."""
    slides = plan["carousel"]
    q, n = slides[i], len(slides)
    kind = q.get("kind", "picture")
    B = Board(SLIDE, plan, shelf, q.get("tone", "main" if i % 2 else "light"), words)
    W, H, m = B.W, B.H, 84
    if q.get("layers"):
        B.look = art.compose(B, q)
        if plan.get("seam"):
            art.seam(B, plan["seam"])
        return B
    pics = q.get("pictures") or []
    B.ground()
    if kind == "end":
        r = 900
        B.c.drawCircle(W / 2, 880 + r, r, paint(mix(B.pal["light"], "#ffffff", 0.6) if B.tone == "main" else mix(B.pal["main"], "#ffffff", 0.80)))
    thread(B, i, n)
    if kind != "end":  # whose it is, and how far one is
        if i:
            B.brand((W - m - 420, 56, W - m, 116), "right", 58)
            B.write(f"{i + 1}/{n}", (m, 62, m + 200, 110), "body", 40, "quiet", "left")
    if kind == "cover":
        B.disc(W / 2, 880, 370)
        if pics and "person" in pics[0]:
            B.bust(pics[0], 620)
        elif pics:
            B.pictures(pics, (80, 610, W - 80, 1160))
        if q.get("line"):
            B.write(q["line"], (m, 76, W - m, 150), "body", 54, "quiet")
        B.write(q["headline"], (m, 170 if q.get("line") else 110, W - m, 580), big=q.get("big", 220))
        fill, ink = B.pal["hot"], "#ffffff" if contrast(rgb("#ffffff"), rgb(B.pal["hot"])) > 2.6 else B.pal["ink"]
        while contrast(rgb(ink), rgb(fill)) < 3.7:
            fill = mix(fill, "#000000" if ink == "#ffffff" else "#ffffff", 0.05)
        B.pill(plan.get("swipe", "اسحب"), W / 2, H - 104, 88, fill, ink)
    elif kind == "word":
        B.c.drawCircle(W / 2, 640, 430, paint(B.pal["main"] if B.tone == "light" else "#ffffff", 0.06))
        box = B.write(q["headline"], (m, 330, W - m, 1030 if not q.get("line") else 920), big=q.get("big", 250))
        B.ball(W / 2, box[1] - 120, 66)
        if q.get("line"):
            B.write(q["line"], (m, box[3] + 50, W - m, box[3] + 230), "body", 64, "quiet", place="top")
    elif kind == "picture":
        film = pics and not shelf.get(pics[0], B.pal)["cut"]
        if not film:
            B.disc(W / 2, 860, 330)
        box = B.write(q["headline"], (m, 160, W - m, 440 if q.get("line") else 520), big=q.get("big", 170), place="top")
        if q.get("line"):
            box = B.write(q["line"], (m, box[3] + 34, W - m, 560), "body", 58, "quiet", place="top")
        if pics and "person" in pics[0]:
            B.bust(pics[0], max(600, box[3] + 60))
        elif pics:
            B.pictures(pics, (110, max(600, box[3] + 60), W - 110, 1150))
    elif kind in ("grid", "steps", "list"):
        box = B.write(q["headline"], (m, 160, W - m, 350), big=q.get("big", 130), place="top")
        y0, y1, items = box[3] + 60, 1165, q["items"]
        if kind == "grid":
            cols = 2 if len(items) <= 4 else 3
            rows, gap = math.ceil(len(items) / cols), 30
            w, h = (W - 2 * m - gap * (cols - 1)) / cols, (y1 - y0 - gap * (rows - 1)) / rows
            least = min(fit_size(x["text"], B.F["display"], w - 44, 62, 1.0, wrap=False) for x in items)  # one size for all names
            for j, x in enumerate(items):
                in_row = min(cols, len(items) - j // cols * cols)
                X = W / 2 + (in_row * w + (in_row - 1) * gap) / 2 - (j % cols) * (w + gap) - w  # right to left
                Y = y0 + j // cols * (h + gap)
                _card(B, (X, Y, X + w, Y + h))
                if x.get("picture"):
                    B.picture(x["picture"], (X + 34, Y + 34, X + w - 34, Y + h - 104))
                B.write(x["text"], (X + 20, Y + h - 88, X + w - 20, Y + h - 22), big=min(50, least), on="light")
        else:
            gap = 30
            h = min(290, (y1 - y0 - gap * (len(items) - 1)) / len(items))
            Y = y0 + (y1 - y0 - h * len(items) - gap * (len(items) - 1)) / 2
            for j, x in enumerate(items):
                x = x if isinstance(x, dict) else {"text": x}
                _card(B, (m, Y, W - m, Y + h), 54)
                r = min(62, 0.30 * h)
                X = W - m - 44 - r
                B.ball(X, Y + h / 2, r)
                if kind == "steps":
                    B.write(str(j + 1), (X - 0.6 * r, Y + h / 2 - 0.5 * r, X + 0.6 * r, Y + h / 2 + 0.5 * r), big=1.1 * r, on="main")
                else:
                    _tick(B, X, Y + h / 2, r)
                left = m + 40
                if x.get("picture"):
                    B.picture(x["picture"], (m + 30, Y + 22, m + 30 + 0.95 * h, Y + h - 22), foot=False)
                    left = m + 60 + 0.95 * h
                half = Y + 0.56 * h if x.get("line") else Y + h - 26
                spot = (left, Y + 26, X - r - 40, half)
                one = "|" in x["text"] or fit_size(x["text"].replace("*", ""), B.F["display"], spot[2] - spot[0], 200, 1.0, wrap=False) >= 54
                B.write(x["text"], spot, big=84, align="right", on="light", wrap=not one)
                if x.get("line"):
                    B.write(x["line"], (left, half + 8, X - r - 40, Y + h - 24), "body", 44, "quiet", "right", on="light")
                Y += h + gap
    else:
        y = B.brand((150, 90, W - 150, 370), big=300)[3] if plan.get("logo") or plan.get("brand") else 120
        if q.get("headline"):
            y = B.write(q["headline"], (m, y + 40, W - m, y + 180), big=q.get("big", 104), place="top")[3]
        if q.get("line"):
            y = B.write(q["line"], (m, y + 26, W - m, y + 96), "body", 54, "quiet", place="top")[3]
        if q.get("button"):
            fill, ink = ("#ffffff", B.pal["main"]) if B.tone == "main" else (B.pal["main"], "#ffffff")
            B.pill(q["button"], W / 2, y + 102, 116, fill, ink)
            y += 160
        for s in q.get("contact", []):
            y = B.write(s, (m, y + 26, W - m, y + 96), "display", 58, place="top")[3]
        if pics:
            B.pictures(pics, (60, max(y + 50, 850), W - 60, 1165))
    return B


# --- the whole plan ---------------------------------------------------------------------------------------------------------------

def _count(text): return len(str(text).replace("|", " ").split())


def problems(plan, shelf_assets, props, seconds):
    """What is wrong with a plan, in words."""
    out = [f"colors has no '{c}'" for c in COLOURS if c not in plan.get("colors", {})]
    out += [f"fonts has no '{c}'" for c in ("display", "body") if c not in plan.get("fonts", {})]
    covers, slides = plan.get("thumbnails") or [], plan.get("carousel") or []
    if not covers and not slides:
        out.append("give thumbnails, a carousel, or both")
    if slides and not 2 <= len(slides) <= 20:
        out.append("a carousel has 2 to 20 slides")

    def look(q, where, person):
        if q is None:
            return
        kinds = [k for k in PICTURES if k in q]
        if len(kinds) != 1:
            out.append(f"{where}: a picture is one of {', '.join(PICTURES)}")
        elif kinds[0] == "person" and not person:
            out.append(f"{where}: a person stands alone, on a thumbnail or a slide of kind cover or picture; use film here")
        elif kinds[0] == "asset" and q["asset"] not in shelf_assets:
            out.append(f"{where}: unknown asset '{q['asset']}' (there are: {', '.join(shelf_assets)})")
        elif kinds[0] == "prop" and q["prop"] not in props:
            out.append(f"{where}: unknown prop '{q['prop']}' (there are: {', '.join(props)})")
        elif seconds is None and kinds[0] in ("film", "person", "letter"):
            out.append(f"{where}: this project has no film to take a picture from; add a photo with mfs add")
        elif kinds[0] in ("film", "person") and not 0 <= q[kinds[0]] <= seconds:
            out.append(f"{where}: {q[kinds[0]]} s is outside the film, which has {seconds:.1f} s")
    for name, qs in (("thumbnails", covers), ("carousel", slides)):
        for i, q in enumerate(qs):
            w = f"{name}.{i + 1}"
            if q.get("tone", "main") not in TONES:
                out.append(f"{w}: tone is {' or '.join(TONES)}")
            if name == "carousel" and q.get("kind", "picture") not in KINDS:
                out.append(f"{w}: unknown kind '{q['kind']}' (use {', '.join(KINDS)})")
            if name == "thumbnails" and q.get("size", "reel") not in SIZES:
                out.append(f"{w}: size is one of {', '.join(SIZES)}")
            if q.get("layers"):
                out += art.problems(q, w, plan.get("colors", {}), lambda p, at: look(p, at, True))
                continue
            shown = name == "thumbnails" and any("film" in x and x.get("words", True) for x in q.get("pictures") or [])
            if not str(q.get("headline") or "").strip() and q.get("kind") != "end" and not shown:
                out.append(f"{w}: needs a headline")
            if q.get("kind") in ("grid", "steps", "list"):
                top = 6 if q["kind"] == "grid" else 5
                if not 2 <= len(q.get("items") or []) <= top:
                    out.append(f"{w}: needs 2 to {top} items")
                elif any(not str((x if isinstance(x, str) else x.get("text")) or "").strip() for x in q["items"]) or q["kind"] == "grid" and any(isinstance(x, str) for x in q["items"]):
                    out.append(f"{w}: every item needs a text")
            pics = q.get("pictures") or []
            for p in [*pics, *(x["picture"] for x in q.get("items") or [] if isinstance(x, dict) and x.get("picture"))]:
                look(p, w, len(pics) == 1 and (name == "thumbnails" or q.get("kind", "picture") in ("cover", "picture")))
    if plan.get("logo") and plan["logo"] not in shelf_assets:
        out.append(f"logo: unknown asset '{plan['logo']}'")
    return out


def check(B, clean, name, safe):
    """Can every word be read, and does it stand where it is not cropped?"""
    out, seen = [], set()
    for s in B.said:
        x0, y0, x1, y1 = s["box"]
        if x0 < safe[0] or y0 < safe[1] or x1 > safe[2] or y1 > safe[3]:
            seen.add(("fail", f"'{s['text']}' reaches the part that is cropped"))
        a, b, c, d = (int(np.clip(v, 0, e)) for v, e in zip((x0, y0, x1 + 1, y1 + 1), (B.W, B.H, B.W, B.H)))
        v = contrast(rgb(s["color"]), np.median(clean[b:d, a:c].reshape(-1, 3), 0) / 255) if d > b and c > a else 9
        if v < (2.5 if s["size"] > 60 * B.k else 3.5):
            seen.add(("warn", f"'{s['text']}' is hard to read on its ground (contrast {v:.1f}:1)"))
        if s["size"] < s["least"]:
            seen.add(("warn", f"'{s['text']}' is small ({s['size']:.0f} px): use fewer words"))
    seen |= set(art.judge(B, B.look, safe))
    boxes = {}
    for s in B.said:
        b = boxes.setdefault(s["text"], list(s["box"]))
        boxes[s["text"]] = [min(b[0], s["box"][0]), min(b[1], s["box"][1]), max(b[2], s["box"][2]), max(b[3], s["box"][3])]
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            p, q = boxes[a], boxes[b]
            if min(p[2], q[2]) - max(p[0], q[0]) > 4 and min(p[3], q[3]) - max(p[1], q[1]) > 4:
                seen.add(("warn", f"'{a}' and '{b}' overlap"))
    out += [{"level": lv, "check": name, "message": m} for lv, m in sorted(seen)]
    return out or [{"level": "pass", "check": name, "message": f"{len(names) + len(B.look)} texts, all readable and inside the visible part"}]


def _sheet(pics, gap, back, cols=None):
    """The pictures in rows, the first one on the right."""
    cols = cols or len(pics)
    rows = [pics[i:i + cols] for i in range(0, len(pics), cols)]
    out = np.full((sum(max(p.shape[0] for p in r) + gap for r in rows) + gap, max(sum(p.shape[1] + gap for p in r) for r in rows) + gap, 3), back, np.uint8)
    y = gap
    for r in rows:
        x = out.shape[1] - gap
        for p in r:
            out[y:y + p.shape[0], x - p.shape[1]:x] = p
            x -= p.shape[1] + gap
        y += max(p.shape[0] for p in r) + gap
    return out


def _small(px, w): return cv2.resize(px, (w, round(px.shape[0] * w / px.shape[1])), interpolation=cv2.INTER_AREA)


def _numbered(px, n):
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(px.shape[1], px.shape[0], skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), buf := np.ascontiguousarray(np.dstack([px, np.full(px.shape[:2], 255, np.uint8)])), px.shape[1] * 4)
    c = s.getCanvas()
    c.drawCircle(px.shape[1] - 50, 50, 34, paint("#101418"))
    lay = cached(str(n), "inter-tight:800", 40, None, "center")
    b = lay.bounds
    for u in lay.units:
        c.save()
        c.translate(px.shape[1] - 50 - (b[0] + b[2]) / 2 + u.x, 50 - (b[1] + b[3]) / 2 + u.y)
        c.drawPath(u.path, paint("#ffffff"))
        c.restore()
    s.flushAndSubmit()
    return buf[..., :3].copy()


def make(project, tl, plan, out, say=lambda m: None):
    """Draw every picture of the plan into the folder `out`. Returns (files, sheets, report)."""
    shelf, report, files, sheets = Shelf(project, tl), [], [], []
    out.mkdir(parents=True, exist_ok=True)
    for part, name in (("thumbnails", "thumbnail"), ("carousel", "carousel")):
        for f in out.glob(f"{name}-*.png") if plan.get(part) else ():
            f.unlink()  # of an earlier plan

    def keep(B, clean, name, safe):
        px = B.pixels()
        f = out / f"{name}.png"
        cv2.imwrite(str(f), px[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 6])
        files.append(f)
        report.extend(check(B, clean, name, safe))
        for text, at in B.places.items():
            if at:
                say(f"{name}: dots of '{text}' at {at}")
        return px
    covers = []
    for i, q in enumerate(plan.get("thumbnails") or []):
        say(f"thumbnail {i + 1}")
        B = cover(plan, q, shelf)
        k = 0 if B.H < 1.4 * B.W else (B.H - B.W * 4 / 3) / 2
        covers.append(keep(B, cover(plan, q, shelf, False).pixels(), f"thumbnail-{i + 1}", (20, k + 20, B.W - 20, B.H - k - 20)))
        if _count(q.get("headline") or "") > 6:
            report.append({"level": "warn", "check": f"thumbnail-{i + 1}", "message": f"{_count(q['headline'])} words: a cover is read in a second, keep to 5 or fewer"})
    if covers:
        big = [_numbered(_small(p, 480 if p.shape[0] > p.shape[1] else 853), i + 1) for i, p in enumerate(covers)]
        rows = [_sheet(big, 30, 28)]
        tall = [p for p in covers if p.shape[0] > 1.4 * p.shape[1]]
        if tall:  # as they look on the profile: small, and cropped to 3:4
            crop = [_small(p[(p.shape[0] - p.shape[1] * 4 // 3) // 2:][:p.shape[1] * 4 // 3], 200) for p in tall]
            row = _sheet(crop, 6, 255)
            band = np.full((row.shape[0] + 40, rows[0].shape[1], 3), 28, np.uint8)
            x = (band.shape[1] - row.shape[1]) // 2
            if x >= 0:
                band[10:10 + row.shape[0], x:x + row.shape[1]] = row
                rows.append(band)
        f = out / "sheet-thumbnails.jpg"
        cv2.imwrite(str(f), np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        sheets.append(f)
    slides = []
    for i in range(len(plan.get("carousel") or [])):
        say(f"slide {i + 1}")
        slides.append(keep(slide(plan, i, shelf), slide(plan, i, shelf, False).pixels(), f"carousel-{i + 1:02d}", (34 if i == 0 else 20, 20, SLIDE[0] - (34 if i == 0 else 20), SLIDE[1] - 20)))
    if slides:
        f = out / "sheet-carousel.jpg"
        cv2.imwrite(str(f), _sheet([_small(p, 480) for p in slides], 24, 28, min(4, max(3, math.ceil(len(slides) / 2))))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        sheets.append(f)
    if text := str(plan.get("caption") or "").strip():
        f = out / "caption.txt"
        f.write_text(text + "\n", encoding="utf-8")
        files.append(f)
    return files, sheets, report
