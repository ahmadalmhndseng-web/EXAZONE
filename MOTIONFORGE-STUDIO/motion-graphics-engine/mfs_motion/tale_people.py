"""The figures of the drawn tale (style 27): people, and things with a face. They stand on (0, 0), about 900 units high, look, blink, speak and act.

They are drawings and stand for nobody: no real person's likeness is made here.
"""
import functools
import math

import numpy as np
import skia

from .tale_kit import Pen, blob, bow, cl, curve, dark, light, mix, oval, poly, rect, rgb, thick
from .tale_things import CREAM, INK, THINGS

SKINS = {"light": "#f6cfae", "wheat": "#e8b48a", "tan": "#cf9064", "brown": "#9a6242"}
HAIRS = ("short", "side", "curly", "long", "bun", "tails", "hijab", "ghutra", "cap", "bald")
WEAR = ("shirt", "stripes", "coat", "dress", "dishdasha", "suit", "apron")
BEARDS = ("none", "stubble", "beard", "moustache")
# presets: what the figure is when only its name is given
FIGURES = {
    "girl": {"hair": "long", "wear": "stripes", "age": "child"}, "boy": {"hair": "side", "wear": "shirt", "age": "child"},
    "woman": {"hair": "bun", "wear": "dress", "lips": True}, "hijabi": {"hair": "hijab", "wear": "dress", "lips": True}, "man": {"hair": "short", "wear": "shirt", "beard": "stubble"},
    "doctor": {"hair": "hijab", "wear": "coat", "lips": True}, "doctor_m": {"hair": "side", "wear": "coat", "glasses": True}, "uncle": {"hair": "ghutra", "wear": "dishdasha", "beard": "moustache"},
    "grandpa": {"hair": "bald", "wear": "dishdasha", "beard": "beard", "age": "old", "glasses": True}, "seller": {"hair": "curly", "wear": "apron", "beard": "beard"}, "boss": {"hair": "short", "wear": "suit"},
    "courier": {"hair": "cap", "wear": "shirt", "beard": "stubble"},
}

BASE = {"lean": 0., "nod": 0., "hop": 0., "squash": 0., "hl": (-140., -268.), "hr": (140., -268.), "brow": 0., "sad": 0., "smile": .55, "look": (0., 0.), "wide": 0., "tear": 0., "step": None, "shut": 0., "point": 0.}


def _s(t, f, a=1., p=0.): return a * math.sin(t * f * 2 * math.pi + p)


# what a figure does: s seconds since it began, T seconds of the film. The things stand on its right; the picture is mirrored when they stand on the left
def idle(s, T): return {"hl": (-138 + _s(T, .3, 4), -270 + _s(T, .4, 5)), "hr": (138 + _s(T, .35, 4), -270 + _s(T, .4, 5, 1)), "nod": _s(T, .22, 2)}
def talk(s, T): return {"hl": (-196 + _s(T, .7, 16), -372 + _s(T, 1.1, 28)), "hr": (222 + _s(T, .6, 22, 1), -452 + _s(T, .95, 36, 2)), "nod": _s(T, .55, 4), "lean": _s(T, .3, 1.6), "smile": .7}
def point(s, T): return {"hr": (292 + _s(T, 1.2, 7), -560 + _s(T, 1.2, 5)), "hl": (-120, -330), "look": (.8, -.25), "lean": 3 + _s(T, .4, 1), "nod": 4, "smile": .8, "point": 1.}
def show(s, T): return {"hr": (262 + _s(T, .5, 6), -430 + _s(T, .6, 10)), "hl": (-128, -330), "look": (.7, 0.), "lean": 2 + _s(T, .4, 1.2), "nod": 3 + _s(T, .6, 2), "smile": .85}
def wave(s, T): return {"hr": (214 + _s(T, 1.7, 42), -742 + abs(_s(T, 1.7, 12))), "hl": (-140, -300), "nod": 5 + _s(T, .8, 2), "smile": 1., "brow": .5}
def ache(s, T): return {"hl": ("cheek", -1), "hr": ("cheek", 1), "sad": 1., "smile": -.8, "tear": 1., "lean": _s(T, 5.5, 1.1), "nod": -5 + _s(T, .8, 5), "brow": .4, "look": (0, .15), "squash": .02 + _s(T, 5.5, .008)}
def sad(s, T): return {"hl": (-112, -246), "hr": (112, -246), "sad": 1., "smile": -.7, "nod": 7 + _s(T, .25, 2), "look": (.1, .5), "squash": .02}
def think(s, T): return {"hr": ("chin", 1), "hl": (-40, -392), "look": (.55, -.7), "brow": .7, "smile": .05, "nod": 6 + _s(T, .3, 3), "lean": 1.5}
def wonder(s, T): return {"hl": (-196, -600 + _s(T, 1.2, 8)), "hr": (196, -600 + _s(T, 1.2, 8, 2)), "wide": 1., "brow": 1., "smile": .2, "hop": 34 * math.sin(cl(s / .32) * math.pi), "look": (.3, -.2)}
def cheer(s, T): return {"hl": (-214 + _s(T, 2, 14), -772), "hr": (214 + _s(T, 2, 14, 1), -772), "smile": 1., "hop": 58 * abs(math.sin(T * 2 * math.pi * .95)), "squash": .05 * (1 - abs(math.sin(T * 2 * math.pi * .95))) ** 3, "brow": .7, "shut": .0}
def love(s, T): return {"hl": (-26, -430 + _s(T, .9, 5)), "hr": (30, -412 + _s(T, .9, 5)), "smile": 1., "shut": 1., "nod": _s(T, .45, 6), "lean": _s(T, .45, 2)}
def walk(s, T): return {"step": T * 1.55, "hl": (-120 + _s(T, 1.55, 60), -290), "hr": (120 + _s(T, 1.55, 60), -290), "hop": 12 * abs(_s(T, 1.55)), "lean": 2, "smile": .8, "look": (.5, 0)}
def no(s, T): return {"hr": (150 + _s(T, 2.2, 26), -640), "hl": (-120, -330), "nod": _s(T, 2.2, 7), "brow": -.8, "smile": -.4, "point": .7}


ACTS = {f.__name__: f for f in (idle, talk, point, show, wave, ache, sad, think, wonder, cheer, love, walk, no)}


def pose(acts, t, T, talks):
    """The pose at second t: the last act that began, still coming out of the one before."""
    def of(q): return {**BASE, **ACTS[q["act"]](t - q["t"], T)}
    now = [q for q in acts if q["t"] <= t + 1e-6] or acts[:1]
    b = of(now[-1]) if now else {**BASE, **(talk if talks else idle)(t, T)}
    if len(now) > 1 and (x := (t - now[-1]["t"]) / .34) < 1:
        a, k = of(now[-2]), 1 - (1 - cl(x)) ** 3
        return {**b, "_from": a, "_k": k}
    return b


def _ik(a, b, L, side):
    """The elbow between the shoulder a and the hand b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1., math.hypot(dx, dy))
    h = math.sqrt(max(0., L * L - d * d / 4))
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    n = (-dy / d, dx / d)
    if n[0] * side < 0 or abs(n[0]) < .15 and n[1] < 0:
        n = (-n[0], -n[1])
    return mx + n[0] * h, my + n[1] * h


@functools.lru_cache(maxsize=64)
def reach(thing):
    """(how far a thing reaches to the sides where its arms begin, how far up, how far down)."""
    s = skia.Surface(500, 500)
    s.getCanvas().translate(250, 250)
    THINGS[thing][0](Pen(s.getCanvas()), "#808080", "#808080")
    a = s.toarray()[..., 3]
    x, y = np.where(a[266:280].max(0) > 200)[0], np.where((a > 150).sum(1) > 4)[0]
    return float(max(40, min(250 - x.min(), x.max() - 250))) if len(x) else 60., float(250 - y.min()), float(y.max() - 250)


class Figure:
    def __init__(self, who, main, accent):
        who = {"figure": who} if isinstance(who, str) else dict(who or {})
        kind = who.get("figure", "girl")
        self.thing = kind if kind in THINGS else None
        q = {**(FIGURES["girl"] if self.thing else FIGURES[kind]), **who}
        self.q, self.main, self.accent = q, q.get("color") or main, accent
        self.skin = SKINS.get(q.get("skin"), q.get("skin")) or SKINS["light" if kind in ("girl", "woman", "doctor", "hijabi") else "wheat"]
        old = q.get("age") == "old"
        self.hair = q.get("hair_color") or ("#d9d5dc" if old else "#2b1c22")
        self.kid = q.get("age") == "child"
        self.k = .86 if self.kid else 1.
        self.head = (0., -640.) if self.kid else (0., -686.)
        self.hs = 1.16 if self.kid else 1.  # size of the head
        self.shoulder = (92., -492.) if not self.kid else (80., -452.)
        if self.thing:
            self.tk, self.foot = 1.95, 120.
            fx, fy, fk = THINGS[kind][1]
            self.mid = (0., -self.foot - min(150., reach(kind)[2]) * self.tk)
            self.head, self.hs, self.k = (fx * self.tk, self.mid[1] + fy * self.tk), fk * self.tk * .96, 1.
            self.shoulder = (reach(kind)[0] * self.tk - 6, self.mid[1] + 22 * self.tk)

    def top(self):
        """How high the figure stands, in units above the ground."""
        return self.k * ((-self.mid[1] + (reach(self.thing)[1] + 6) * self.tk) if self.thing else -self.head[1] + (242 if self.q["hair"] == "bun" else 178) * self.hs)

    def _hand(self, v, side):
        sx, sy = self.shoulder
        if isinstance(v[0], str):
            hx, hy = self.head
            x, y = (112 * v[1], 74) if v[0] == "cheek" else (22, 150)
            return hx + x * self.hs, hy + y * self.hs
        if self.thing:  # the same gesture from its own shoulders
            return (side * sx + (v[0] - side * 92) * .92, sy + (v[1] + 492) * .92)
        return (v[0] * (.92 if self.kid else 1), v[1] + (40 if self.kid else 0))

    def draw(self, p, P, open_=0., wide=0., blink=0.):
        a, k = P.get("_from"), P.get("_k", 1.)
        mixed = dict(P)
        if a:
            for n, v in BASE.items():
                if isinstance(v, float) and P[n] is not None and a[n] is not None:
                    mixed[n] = a[n] + (P[n] - a[n]) * k
            mixed["look"] = tuple(u + (v - u) * k for u, v in zip(a["look"], P["look"]))
        hands = []
        for n, side in (("hl", -1), ("hr", 1)):
            h = self._hand(P[n], side)
            if a:
                h0 = self._hand(a[n], side)
                kk = k + .10 * math.sin(k * math.pi)
                h = tuple(u + (v - u) * kk for u, v in zip(h0, h))
            hands.append(h)
        P = mixed
        sq = P["squash"]
        p.c.save()
        p.c.translate(0, -P["hop"])
        p.c.rotate(P["lean"])
        p.c.scale(self.k * (1 + sq * .8), self.k * (1 - sq))
        (self._thing if self.thing else self._person)(p, P, hands, open_, wide, blink)
        p.c.restore()

    # --- limbs ---
    def _legs(self, p, P, y, spread, col, shoe, w):
        for i, s in enumerate((-1, 1)):
            x0, x1, up = s * spread, s * (spread + 6), 0.
            if P["step"] is not None:
                t = P["step"] * 2 * math.pi + i * math.pi
                x1, up = x0 + 58 * math.cos(t), max(0., 46 * math.sin(t))
            knee = ((x0 + x1) / 2 + 10 * s, (y - up) / 2 - 14)
            p.fill(thick(bow((x0, y), knee, (x1, -26 - up)), w), col, 90, .8)
            q = blob((x1 - 34, -28 - up), (x1 + 4, -42 - up), (x1 + 44 + 10 * s, -18 - up), (x1 + 46 + 10 * s, 2 - up), (x1 - 38 + 10 * s, 2 - up))
            p.fill(q, shoe, 0, .8); p.line(q, INK, 4)

    def _arm(self, p, side, hand, sleeve, w, skin, L, cuff=True, pointing=0.):
        a = (side * self.shoulder[0], self.shoulder[1])
        L = min(L, max(92., math.dist(a, hand) / 2 * 1.05))
        e = _ik(a, hand, L, side)
        path = curve([a, e, hand], tight=.9)
        q = thick(path, w)
        p.fill(q, sleeve, 80, .8)
        p.line(q, dark(sleeve, .55), 3.5, .8)
        d = math.atan2(hand[1] - e[1], hand[0] - e[0])
        with p.at(hand[0], hand[1], w / 58 if cuff else .8, math.degrees(d)):
            if cuff:
                p.fill(rect(-17, -30, 20, 60, 8), light(sleeve, .3), 0, .6)
            if pointing > .5:
                p.fill(thick(bow((20, -10), (74, -14)), 17), skin, 0, .5)
            h = blob((0, -23), (30, -27), (52, -12), (52, 14), (30, 26), (0, 22))
            p.fill(h, skin, 0, .6)
            p.fill(thick(bow((16, -20 * side), (34, -40 * side)), 16), skin, 0, .5)
            p.line(h, dark(skin, .55), 3)
            if pointing <= .5:
                for y in (-6, 6):
                    p.line(bow((34, y), (50, y)), dark(skin, .45), 2.6, .7)

    # --- the face: 1 is a head of 300 units ---
    def _face(self, p, P, open_, wide, blink, skin, lips=False, beard="none", cheeks=True):
        sad, lx, ly = P["sad"], P["look"][0], P["look"][1]
        if cheeks:
            for s in (-1, 1):
                p.rub(oval(s * 98, 46, 36, 26), "#ee6f74", .62, 7)
        ink = INK
        for s in (-1, 1):
            x, y = s * 60, -12
            rx, ry = 37 + 4 * P["wide"], 42 + 10 * P["wide"]
            shut = max(blink, P["shut"])
            if shut > .6:
                arc = bow((x - 32, y + (12 if P["shut"] > .6 else 2)), (x, y + (-16 if P["shut"] > .6 else 18)), (x + 32, y + (12 if P["shut"] > .6 else 2)))
                p.line(arc, ink, 9)
            else:
                eye = oval(x, y, rx, ry * (1 - .55 * shut))
                p.flat(eye, "#fffdf8")
                with p.inside(eye):
                    px, py = x + lx * 15 - s * 3, y + ly * 15 + 2
                    p.flat(oval(px, py, 21, 23), ink); p.flat(oval(px + 7, py - 9, 7), "#ffffff"); p.flat(oval(px - 7, py + 9, 3.4), "#ffffff", .8)
                    p.flat(rect(x - 50, y - 70, 100, 70 - ry * .62 + (14 if sad > .5 else 0), 0), dark(skin, .12))  # the upper lid
                p.line(eye, ink, 4.5)
                if lips:
                    for d in (0, 1, 2):
                        p.line(bow((x + s * (24 + 5 * d), y - 34 + 9 * d), (x + s * (40 + 6 * d), y - 48 + 12 * d)), ink, 4.5)
            by, slope = -76 - 16 * P["brow"], 15 * sad - (13 * -P["brow"] if P["brow"] < 0 else 0)
            p.line(bow((x - s * 32, by - slope), (x, by - 9 + 2 * sad), (x + s * 34, by + slope * .8 + 4)), ink if beard == "none" or self.q.get("age") != "old" else "#a9a4ae", 10)
            if P["tear"] > .3:
                T = (P.get("_t", 0) * .9 + (.5 if s > 0 else 0)) % 1
                p.fill(blob((x + s * 26, 28 + 74 * T), (x + s * 26 + 12, 54 + 74 * T), (x + s * 26, 64 + 74 * T), (x + s * 26 - 12, 54 + 74 * T)), "#6fc3e8", 90, .4, 0)
        if not self.thing:
            p.line(bow((-4, 18), (13, 34), (-6, 40)), dark(skin, .5), 6)
        self._mouth(p, P["smile"], open_, wide, lips)

    def _mouth(self, p, smile, o, wide, lips):
        y, w = 80, 34 + 15 * wide + 6 * max(0, smile)
        c = 15 * smile  # how far the corners are up
        if o < .1:
            w2 = w * (1 if smile > -.2 else .8)
            p.line(bow((-w2, y - c * .8), (0, y + c * .9), (w2, y - c * .8)), "#b2384a" if lips else INK, 10 if lips else 8)
            return
        h = 12 + 46 * o * (1 - .28 * wide)
        w *= 1 - .22 * o * (1 - wide)
        q = curve([(-w, y - c * .4), (0, y - 5 - h * .12), (w, y - c * .4), (w * .62, y + h * .74), (0, y + h), (-w * .62, y + h * .74)], True, .9)
        p.flat(q, "#4a1523")
        with p.inside(q):
            p.flat(rect(-w * .66, y - 24, w * 1.32, 28, 6), "#fffdf5")
            p.flat(oval(0, y + h * .96, w * .62, h * .42), "#ec6a72")
        p.line(q, "#b2384a" if lips else INK, 8 if lips else 5.5)

    # --- people ---
    def _person(self, p, P, hands, o, wide, blink):
        q, skin, main, acc = self.q, self.skin, self.main, self.accent
        wear, hair, hc = q.get("wear", "shirt"), q.get("hair", "short"), self.hair
        kid = self.kid
        sx, sy = self.shoulder
        hx, hy = self.head
        hip = -236 if not kid else -214
        cloth = {"coat": "#fbf6ea", "dishdasha": "#fbf6ea", "suit": "#33385a"}.get(wear, main)
        trousers = {"coat": mix(main, "#2d2b44", .35), "suit": "#33385a"}.get(wear, "#3c4a73" if lum_far(main, "#3c4a73") else "#6d4a3a")
        L = 128 if not kid else 116
        turn = P["nod"]
        # what hangs behind the head
        with p.at(hx, hy, self.hs, turn * .7):
            if hair == "long":
                b = blob((-150, -40), (-120, -150), (0, -176), (120, -150), (152, -40), (166, 120), (150, 236), (90, 216), (0, 196), (-90, 216), (-150, 236), (-166, 120))
                p.fill(b, hc, 90)
                for i in range(7):
                    x = -138 + 46 * i
                    p.line(bow((x * .9, -20), (x * 1.04, 100), (x * .98, 206)), mix(hc, acc, .55), 5, .65)
            elif hair == "tails":
                for s in (-1, 1):
                    p.fill(blob((s * 120, -40), (s * 190, -10), (s * 216, 90), (s * 184, 170), (s * 150, 90)), hc, 90); p.fill(oval(s * 142, -22, 20), acc, 0)
            elif hair == "bun":
                p.fill(oval(18, -186, 62, 56), hc, 30); p.fill(blob((-146, -30), (-110, -150), (0, -178), (112, -150), (148, -30), (120, 70), (-120, 70)), hc, 40)
            elif hair == "hijab":
                b = blob((-158, -30), (-118, -158), (0, -186), (118, -158), (158, -30), (156, 100), (190, 206), (90, 250), (-90, 250), (-190, 206), (-156, 100))
                p.fill(b, acc if wear != "coat" else main, 90)
            elif hair == "ghutra":
                p.fill(blob((-160, -40), (-120, -156), (0, -180), (120, -156), (160, -40), (196, 130), (174, 236), (100, 206), (-100, 206), (-174, 236), (-196, 130)), "#fbf6ea", 90)
        # legs
        if wear == "dishdasha":
            self._legs(p, P, -40, 44, skin, "#7a4a2c", 40)
            b = blob((-sx - 8, sy - 2), (0, sy - 26), (sx + 8, sy - 2), (118, -220), (134, -34), (0, -22), (-134, -34), (-118, -220))
        elif wear == "dress":
            hem = 192 if hair == "hijab" else 96
            self._legs(p, P, -170, 40, skin, acc, 36)
            b = blob((-sx - 2, sy), (0, sy - 24), (sx + 2, sy), (74, sy + 152), (120, hip + hem / 3), (156, hip + hem), (0, hip + hem + 16), (-156, hip + hem), (-120, hip + hem / 3), (-74, sy + 152))
        else:
            self._legs(p, P, hip + 6, 44, trousers, "#2d2b44" if wear != "shirt" else acc, 62 if not kid else 56)
            b = blob((-sx - 10, sy + 6), (-52, sy - 24), (52, sy - 24), (sx + 10, sy + 6), (96, hip - 30), (90, hip + 18), (-90, hip + 18), (-96, hip - 30))
        if wear == "coat":
            b = blob((-sx - 12, sy + 6), (-52, sy - 24), (52, sy - 24), (sx + 12, sy + 6), (110, hip), (122, hip + 104), (0, hip + 108), (-122, hip + 104), (-110, hip))
        p.fill(b, cloth, 86)
        with p.inside(b):
            if wear == "stripes":
                for i in range(9):
                    p.fill(rect(-140, sy - 20 + 62 * i, 280, 29), CREAM, 0, 1.6, 0)
            elif wear == "coat":
                p.fill(poly((-40, sy - 40), (40, sy - 40), (10, sy + 120), (-10, sy + 120)), main, 90)
                p.line(bow((0, sy + 110), (4, hip + 110)), dark(cloth, .4), 5)
                for s in (-1, 1):
                    p.fill(poly((s * 42, sy - 34), (s * 8, sy + 122), (s * 66, sy + 60)), "#efe6d2", 60)
                    p.line(bow((s * 34, hip + 20), (s * 88, hip + 14)), dark(cloth, .4), 5)
                p.line(bow((-54, sy - 20), (-40, sy + 70), (0, sy + 100), (40, sy + 70), (54, sy - 20)), "#4a4f6a", 9); p.fill(oval(0, sy + 116, 17), "#aab2c4", 0)
            elif wear == "suit":
                p.fill(poly((-46, sy - 34), (46, sy - 34), (0, sy + 170)), CREAM, 90); p.fill(poly((-15, sy - 20), (15, sy - 20), (19, sy + 90), (0, sy + 126), (-19, sy + 90)), acc, 90)
                p.line(bow((0, sy + 150), (0, hip + 20)), dark(cloth, .5), 5)
            elif wear == "apron":
                p.fill(rect(-66, sy + 66, 132, 300, 14), acc, 90); p.line(bow((-60, sy + 70), (-44, sy - 26)), acc, 13); p.line(bow((60, sy + 70), (44, sy - 26)), acc, 13); p.line(bow((-34, sy + 190), (0, sy + 198), (34, sy + 190)), dark(acc, .4), 5)
            elif wear == "dishdasha":
                p.line(bow((0, sy - 10), (0, sy + 120)), dark(cloth, .35), 5)
                for i in range(3):
                    p.flat(oval(0, sy + 24 + 34 * i, 4.5), dark(cloth, .5))
            elif wear == "dress":
                p.fill(rect(-120, sy + 142, 240, 26, 6), acc, 0)
                for i, (x, y) in enumerate(((-90, 60), (-30, 20), (40, 66), (100, 40), (0, 84), (-60, -10), (64, -14))):
                    p.flat(oval(x, hip + y, 9), CREAM, .85)
            else:
                p.fill(blob((-46, sy - 40), (46, sy - 40), (30, sy + 2), (0, sy + 12), (-30, sy + 2)), light(main, .35), 0)
                p.line(bow((-56, sy + 128), (0, sy + 118), (56, sy + 128)), light(main, .5), 9, .8)
            p.rub(blob((sx - 6, sy - 10), (sx + 40, sy), (150, hip + 100), (74, hip + 110), (60, sy + 120)), dark(cloth, .35), .40, 12)
        p.line(b, dark(cloth, .62), 4.5, .85)
        # neck and head
        if hair != "hijab":
            p.fill(rect(-30, hy + 96, 60, sy - hy - 92, 20), dark(skin, .10), 90)
        with p.at(hx, hy, self.hs, turn):
            covered = hair in ("hijab", "ghutra")
            h = blob((-128, -30), (-104, -122), (0, -152), (104, -122), (128, -30), (118, 66), (62, 134), (0, 148), (-62, 134), (-118, 66))
            if not covered:
                for s in (-1, 1):
                    p.fill(oval(s * 130, 10, 24, 30), skin, 0, .6); p.line(bow((s * 124, -2), (s * 137, 6), (s * 128, 22)), dark(skin, .45), 4)
            p.fill(h, skin, 30, .8, streak=.7)
            p.rub(blob((70, -110), (124, -40), (116, 66), (60, 134), (20, 144), (84, 60)), dark(skin, .28), .34, 14, inside=h)
            beard = q.get("beard", "none")
            bc = "#d9d5dc" if q.get("age") == "old" else hc
            if beard == "beard":
                p.fill(blob((-124, 10), (-104, 34), (-62, 52), (0, 44), (62, 52), (104, 34), (124, 10), (118, 86), (64, 156), (0, 172), (-64, 156), (-118, 86)), bc, 90)
            elif beard == "stubble":
                p.rub(blob((-120, 30), (-60, 48), (0, 46), (60, 48), (120, 30), (110, 80), (60, 134), (0, 146), (-60, 134), (-110, 80)), bc, .42, 5, inside=h)
            self._face(p, P, o, wide, blink, skin, q.get("lips"), beard)
            if beard in ("moustache", "beard"):
                for s in (-1, 1):
                    p.fill(blob((0, 50), (s * 30, 46), (s * 62, 62), (s * 28, 68), (0, 62)), bc, 0, .7)
            if q.get("glasses"):
                for s in (-1, 1):
                    p.line(oval(s * 60, -10, 52, 50), "#3a3654", 7); p.line(bow((s * 112, -16), (s * 130, -10)), "#3a3654", 7)
                p.line(bow((-9, -14), (0, -20), (9, -14)), "#3a3654", 7)
            self._hair(p, hair, hc, h, acc, main, wear)
            if not covered:
                p.line(bow((-122, 40), (-62, 134), (0, 148), (62, 134), (122, 40)), dark(skin, .55), 4, .8)
        for s, hand in zip((-1, 1), hands):
            sl = cloth if wear != "dress" else main
            self._arm(p, s, hand, sl, 54 if not kid else 48, skin, L, pointing=P["point"] if s > 0 else 0)

    def _hair(self, p, hair, hc, head, acc, main, wear):
        strand = mix(hc, acc, .5) if hair in ("long", "tails", "bun") else light(hc, .22)
        if hair in ("long", "bun", "tails"):
            f = blob((-134, -6), (-132, -90), (-82, -152), (10, -170), (92, -146), (134, -80), (134, 0), (112, -52), (60, -98), (4, -112), (-60, -88), (-108, -50))
            p.fill(f, hc, 20)
            for a, b, c in (((-20, -160), (-84, -124), (-124, -40)), ((6, -160), (-50, -122), (-96, -72)), ((30, -158), (84, -126), (122, -48)), ((14, -160), (54, -130), (92, -88))):
                p.line(bow(a, b, c), strand, 5.5, .75)
        elif hair in ("short", "side"):
            f = blob((-136, 0), (-140, -86), (-92, -150), (-10, -178), (84, -162), (136, -92), (136, 0), (118, -44), (100, -84), (30, -92), (-40, -78) if hair == "side" else (-30, -96), (-96, -88), (-118, -44))
            p.fill(f, hc, 10)
            with p.inside(f):
                for i in range(6):
                    x = -96 + 38 * i
                    p.line(bow((x, -96 - 6 * (i % 2)), (x + 12, -132), (x + 34, -160 + 5 * abs(i - 3))), strand, 5, .55)
            if hair == "side":
                p.fill(blob((-50, -160), (20, -196), (96, -170), (40, -130)), hc, -10)
        elif hair == "curly":
            for i in range(11):
                t = math.radians(188 + 16.5 * i)
                p.fill(oval(122 * math.cos(t), -34 + 118 * math.sin(t), 42 - 5 * (i % 2)), hc, 30 * i, 1.4)
            for i in range(6):
                p.line(oval(-80 + 32 * i, -128 - 12 * (i % 2), 14), strand, 4, .5)
        elif hair == "hijab":
            col = acc if wear != "coat" else main
            hole = blob((-108, -8), (-88, -96), (0, -122), (88, -96), (108, -8), (96, 76), (52, 128), (0, 140), (-52, 128), (-96, 76))
            with p.outside(hole):
                p.fill(blob((-152, -20), (-124, -142), (0, -186), (124, -142), (152, -20), (146, 96), (84, 184), (0, 204), (-84, 184), (-146, 96)), col, 60)
            for a in (((-60, -164), (-128, -90), (-134, 20)), ((60, -164), (128, -90), (134, 20)), ((-112, 110), (-20, 178), (96, 140)), ((-90, 150), (0, 196), (110, 118))):
                p.line(bow(*a), dark(col, .4), 5, .6)
            p.line(hole, dark(col, .5), 4, .8)
        elif hair == "ghutra":
            f = blob((-152, 30), (-150, -80), (-96, -160), (0, -186), (96, -160), (150, -80), (152, 30), (120, -20), (92, -92), (0, -106), (-92, -92), (-120, -20))
            p.fill(f, "#fbf6ea", 60)
            with p.inside(f):
                for i in range(-6, 7):
                    p.line(bow((i * 34 - 60, -200), (i * 34 + 60, 40)), "#c9383f", 5, .55); p.line(bow((i * 34 + 60, -200), (i * 34 - 60, 40)), "#c9383f", 5, .55)
            for y in (-126, -106):
                p.line(bow((-126, y + 24), (0, y - 12), (126, y + 24)), "#1d1a26", 15)
        elif hair == "cap":
            f = blob((-138, -56), (-110, -150), (0, -184), (110, -150), (138, -56), (0, -80))
            p.fill(f, main, 10); p.fill(blob((-8, -84), (110, -76), (196, -40), (140, -34), (40, -58)), dark(main, .25), 0); p.fill(oval(0, -182, 12, 8), acc, 0); p.line(f, INK, 4)
            for s in (-1, 1):
                p.fill(blob((s * 134, -56), (s * 116, -54), (s * 118, 0), (s * 134, 6)), hc, 90)
        elif hair == "bald":
            for s in (-1, 1):
                p.fill(blob((s * 122, -60), (s * 148, -30), (s * 142, 20), (s * 120, 10)), hc, 90)

    # --- a thing that lives ---
    def _thing(self, p, P, hands, o, wide, blink):
        fn, main, acc = THINGS[self.thing][0], self.main, self.accent
        self._legs(p, P, -self.foot - 26, 62, INK, acc, 24)
        with p.at(self.mid[0], self.mid[1], self.tk, P["nod"] * .35):
            fn(p, main, acc)
        with p.at(self.head[0], self.head[1], self.hs, P["nod"] * .35):
            self._face(p, P, o, wide, blink, "#fffaf0" if self.thing == "tooth" else CREAM)
        for s, hand in zip((-1, 1), hands):
            self._arm(p, s, hand, INK, 22, CREAM, 150, False, P["point"] if s > 0 else 0)


def lum_far(a, b):
    return sum(abs(x - y) for x, y in zip(rgb(a), rgb(b))) > .45
