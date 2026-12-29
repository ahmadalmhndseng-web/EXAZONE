"""The tower of words (style 25, layer type "tower"): words pile up on two faces of a block that turns to each new one, and the last word of a line slams over the picture.

The layer (kind "film") has "words": {text, t, end, line, face, size, key, slam, from, act}. The words of a "line" make one tower. They stand on its two faces ("R" the right one, "L" the left
one), close to the edge both share; every word brings its own move of the camera. The word with "slam" ends its line: it hits the whole picture, and when the next line begins it lies
back and becomes the roof of the next tower. "size" is the height of the letters in parts of a common one, "key" the word in colour, "from" the second at which a word can already be seen dark,
"act" what it plays out ("tall", "sink"). A word with "under" stands small below the slam of its line. "echo": false leaves out the outlines that repeat a slam while nothing is said.
"glow": how loud the sound is, ten times a second (0 to 1): the light of the ground breathes with it. "dim": the second at which the light goes. "mark": {"asset", "t"}: the client's mark above the last slam.
"""
import functools
import json
import math

import cv2
import numpy as np
import skia
from mfs_type.layout import layout

from . import brand_scenes as B

KINDS = ("film",)
COLOURS = ("ground", "key", "ink")
FACES = ("R", "L")
ACTS = {"tall": "stands twice as tall", "sink": "loses size and sinks"}
WIDE, GAP, EDGE = 3.3, .16, .1  # the widest a word may be, between two rows, from the edge: in heights of a common letter
SHUTTER, MOST = 1 / 60, 14  # seconds the picture is open, and the most pictures laid over each other for it
RISE, ENDS = .16, .14  # seconds a word takes to come, and the old tower to go behind the word that slams


# --- letters ----------------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=512)
def shape(text, font, tall=1.):
    """(path with y down and its ink from (0, 0), width, height) for letters of size 1."""
    p = skia.Path()
    for u in layout(text, font, 1000).units:
        q = skia.Path(u.path)
        q.offset(u.x, u.y)
        p.addPath(q)
    b = p.computeTightBounds()
    p.transform(skia.Matrix.Translate(-b.left(), -b.top()))
    p.transform(skia.Matrix.Scale(.001, .001 * tall))
    return p, max(b.width(), 1.) * .001, max(b.height(), 1.) * .001 * tall


@functools.lru_cache(maxsize=64)
def outline(text, font, w=.022):
    big, out = skia.Path(shape(text, font)[0]), skia.Path()
    big.transform(skia.Matrix.Scale(1000, 1000))
    skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w * 1000, StrokeJoin=skia.Paint.kRound_Join).getFillPath(skia.Simplify(big) or big, out)
    out.transform(skia.Matrix.Scale(.001, .001))
    return out


# --- movement ---------------------------------------------------------------------------------------------------------

def cl(x): return 0. if x < 0 else 1. if x > 1 else x


def ease(x):
    """Quick to leave, long to arrive."""
    x = cl(x)
    k = min(1., x * 5)
    return (1 - (1 - x) ** 4) * k * k * (3 - 2 * k)


def grow(x): return 0. if x <= 0 else 1 - (1 - min(1., x / (RISE + .04))) ** 4


def rot(yaw, pitch, roll):
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])


# y points down, z away from the eye. The edge of the block is x = z = 0; the face R runs to (1, 0, 0), the face L to (0, 0, 1)
RIGHT = {"R": np.array([1., 0, 0]), "L": np.array([0, 0, -1.])}
NORMAL = {"R": np.array([0, 0, -1.]), "L": np.array([-1., 0, 0]), "roof": np.array([0, -1., 0])}
DOWN = np.array([0, 1., 0])


def _quad(a, r, d, w, h): return np.array([a, a + r * w, a + d * h, a + r * w + d * h])


def tipped(o, deg):
    """(top left corner, right, down) of a slammed word: 0 it stands on the edge, 90 it lies as the roof."""
    a = math.radians(deg)
    up = np.array([0, -math.cos(a), math.sin(a)])
    return np.array([o["x"], 0, 0]) + up * (o["h"] + .12), RIGHT["R"], -up


class Tower:
    """All that is known before the first picture: where every word stands and how the camera goes."""

    def __init__(self, L, size):
        self.L, (self.W, self.H) = L, size
        self.u = min(size) / 1080
        self.f = 1500 * self.u
        wide = self.W > 1.15 * self.H
        k = lambda x0, y0, x1, y1: (x0 * self.W, y0 * self.H, x1 * self.W, y1 * self.H)
        tall = self.H > 1.5 * self.W
        self.at = self.W / 2, self.H * (.42 if tall else .5)
        self.close, self.far, self.full = (k(.10, .20, .90, .69), k(.06, .08, .94, .73), k(.06, .135, .94, .73)) if tall else (k(.10, .16, .90, .84), k(.06, .06, .94, .92), k(.06, .1, .94, .9)) if not wide else (k(.2, .16, .8, .84), k(.12, .06, .88, .93), k(.14, .1, .86, .9))
        self.end = L["end"] - L["start"]
        lines = sorted({q["line"] for q in L["words"]})
        self.lines = [self.build(n) for n in lines]
        self.shown = [q["from"] for q in self.lines] + [1e9]

    def font(self, q): return q.get("font") or self.L["font"]

    def build(self, n):
        L, ws = self.L, [(i, q) for i, q in enumerate(self.L["words"]) if q["line"] == n]
        before = max((q["line"] for q in L["words"] if q["line"] < n), default=None)
        old = next(((i, q) for i, q in enumerate(L["words"]) if q["line"] == before and q.get("slam")), None)  # it becomes the roof of this one
        foot, rows, side = {"R": 0., "L": 0.}, [], "L"
        for i, q in ws:
            if q.get("slam") or q.get("under"):
                continue
            face = side = q.get("face") or ("R" if side == "L" else "L")
            tall = 1.6 if q.get("act") == "tall" else 1.
            w, h = shape(q["text"], self.font(q), tall)[1:]
            k = min(q.get("size", 1.), WIDE / w)
            y = max(foot[face], min(foot.values())) + GAP
            rows.append({"i": i, "s": q["text"], "font": self.font(q), "t": q["t"], "seen": min(q["t"], q.get("from", q["t"])), "f": face, "k": k, "tall": tall, "w": w * k, "h": h * k,
                         "x": EDGE if face == "R" else -w * k - EDGE, "y": y, "key": bool(q.get("key")), "act": q.get("act")})
            foot[face] = y + h * k
        q = {"n": n, "rows": rows, "roof": self.slam(*old) if old else None}
        q["from"] = q["roof"]["t"] if q["roof"] else min([0.] if n == min(v["line"] for v in L["words"]) else [r["seen"] for r in rows] or [ws[0][1]["t"]])
        q["keys"] = self.keys(q)
        return q

    def slam(self, i, q):
        w, h = shape(q["text"], self.font(q))[1:]
        k = min(WIDE / w, 2.1 / h)
        later = [v["t"] for v in self.L["words"] if v["line"] > q["line"]]
        o = {"i": i, "s": q["text"], "font": self.font(q), "t": q["t"], "k": k, "w": w * k, "h": h * k, "x": EDGE, "next": min(later, default=1e9), "key": bool(q.get("key")), "under": []}
        y = 0.
        for j, v in enumerate(self.L["words"]):
            if v["line"] == q["line"] and v.get("under"):
                a, b = shape(v["text"], self.font(v))[1:]
                m = min(v.get("size", .42), WIDE / a)
                o["under"].append({"i": j, "s": v["text"], "font": self.font(v), "t": v["t"], "k": m, "w": a * m, "h": b * m, "x": o["x"] + (o["w"] - a * m) / 2, "y": .14 + .24 + y})
                y += b * m + .16
        return o

    # --- the camera: yaw, pitch, roll, the point it looks at, the logarithm of its distance, where that point stands on the picture ---
    def project(self, P, s):
        q = (P - s[3:6]) @ rot(*s[:3]).T
        z = q[:, 2] + math.exp(s[6])
        zz = np.maximum(z, 1e-3)
        return np.stack([s[7] + self.f * q[:, 0] / zz, s[8] + self.f * q[:, 1] / zz], 1), z

    def fit(self, P, yaw, pitch, roll, focus, box, at):
        """The nearest state from which all of P is inside the box."""
        lo, hi = math.log(1.2), math.log(90)
        for _ in range(40):
            m = (lo + hi) / 2
            p, z = self.project(P, np.array([yaw, pitch, roll, *focus, m, *at]))
            ok = z.min() > .3 and p[:, 0].min() >= box[0] and p[:, 0].max() <= box[2] and p[:, 1].min() >= box[1] and p[:, 1].max() <= box[3]
            lo, hi = (lo, m) if ok else (m, hi)
        return np.array([yaw, pitch, roll, *focus, hi, *at])

    def corners(self, o): return _quad(np.array([o["x"], o["y"], 0.]) if o["f"] == "R" else np.array([0., o["y"], -o["x"]]), RIGHT[o["f"]], DOWN, o["w"], o["h"])

    def keys(self, q):
        rows, K, u = q["rows"], [], self.u
        rng = np.random.default_rng(40 + q["n"])
        x, y = self.at
        if o := q["roof"]:
            P = _quad(*tipped(o, 0), o["w"], o["h"])
            mark = self.L.get("mark") and not rows
            low = [_quad(np.array([v["x"], 0, 0]) + DOWN * (v["y"] - .12), RIGHT["R"], DOWN, v["w"], v["h"]) for v in o["under"]]
            P = np.concatenate([P, *low, *([P[:2] - DOWN * 1.7] if mark else [])])
            K.append((o["t"] - .5, .3, self.fit(P, -22 if not o["under"] else -14, -6 if not o["under"] else -3, 11 if not o["under"] else 5, (P.min(0) + P.max(0)) / 2, self.full, (x, y + 24 * u))))
        for k, o in enumerate(rows):
            P, last = self.corners(o), k == len(rows) - 1
            wide = k > 1 and (k % 4 == 2 or last or (k and rows[k - 1]["tall"] > 1 and o["k"] < .8))
            left = o["f"] == "L"
            yaw = -(62 if left else 27) + rng.uniform(-7, 7)
            pitch = -22 if k < 2 else min(26, 4 + 3.2 * k) + rng.uniform(-3, 3)  # first from above, where the roof is seen, then from below, up the tower
            roll = (-1 if left else 1) * rng.uniform(3, 11)
            c, at = P.mean(0), (x + (-40 if left else 40) * u, y + (60 if wide else 0) * u)
            if wide:
                both = np.concatenate([self.corners(v) for v in rows[:k + 1]])
                m = c * .55 + both.mean(0) * .45
                s, n = self.fit(both, yaw, pitch * .8, roll, m, self.far, at), self.fit(P, yaw, pitch * .8, roll, m, self.far, at)
                s[6] = max(n[6], min(s[6], n[6] + .75))
            else:
                s = self.fit(P, yaw, pitch, roll, c, self.close, at)
                s[6] = max(s[6], math.log(4.4))
            K.append((o["t"] - .07, .46, s))
        if not q["roof"] and K:  # the film begins from close by
            t, _, s = K[0]
            a = s.copy()
            a[6] -= .5; a[0] -= 26
            if t > .5 and rows[0]["seen"] >= rows[0]["t"]:
                K.insert(0, (t - 1., .5, a))
            else:
                K[0] = (min(t, 0.) - .2, .5, a)
                K.insert(1, (min(t, 0.) - .05, .55, s))
        return K

    def camera(self, n, t):
        q = self.lines[n]
        K, roof = q["keys"], q["roof"]
        s = K[0][2].copy()
        for (_, _, a), (t0, d, b) in zip(K, K[1:]):
            s += (b - a) * ease((t - t0) / d)
        s[0] += 1.6 * math.sin(t * 1.3 + n); s[1] += .9 * math.sin(t * .9 + 2 * n)  # it never stands quite still
        for j, (t0, _, v) in enumerate(K):  # while nothing is said it goes on turning; the next word takes that back
            t1, d1 = K[j + 1][:2] if j + 1 < len(K) else (1e9, 1.)
            slam = j == 0 and roof
            x = max(0., min(t, t1) - t0 - (.75 if slam else .4))
            x = min(3., x * x / (x + .35)) * (1 - ease((t - t1) / d1))
            if x:
                s[0] -= (6.5 if slam else 7.5 if v[0] > -45 else -6) * x
                s[1] += (3.5 if slam else -2) * x; s[2] += (-2.6 if slam else 1.8) * x; s[6] += (.03 if slam else -.045) * x
        return s

    # --- a picture as a list of flat things: (id, path or asset, 3x3 to the picture, colour, alpha, gives light) ---
    def matrix(self, a, r, d, s):
        M = rot(*s[:3])
        A = np.stack([M @ r, M @ d, M @ (a - s[3:6]) + [0, 0, math.exp(s[6])]], 1)
        return np.array([[self.f, 0, s[7]], [0, self.f, s[8]], [0, 0, 1.]]) @ A

    def put(self, out, ident, o, key, light, a, r, d, cam, k, alpha=1., line=False):
        w, h = o["w"] / o["k"], o["h"] / o["k"]
        m = self.matrix(a, r * k, d * k, cam)
        z = m[2, 2] + np.array([0, m[2, 0] * w, m[2, 1] * h, m[2, 0] * w + m[2, 1] * h])
        if k < 1e-3 or alpha <= 0 or z.min() < .25:
            return
        m = m / m[2, 2]
        path = outline(o["s"], o["font"]) if line else shape(o["s"], o["font"], o.get("tall", 1.))[0]
        out.append((ident, path, m, "key" if key else "ink", light, alpha, w, h))

    def lit(self, cam, face):
        x = max(0., -(rot(*cam[:3]) @ NORMAL[face])[2])
        return x, .16 + .84 * cl((x - .1) / .62) ** 1.15

    def things(self, t):
        """All that is on the picture at second t, from the back to the front."""
        out, L = [], self.L
        dim = L.get("dim", 1e9)
        fade = 1 - .72 * cl((t - dim) / .06)
        for n, q in enumerate(self.lines):
            hit = q["slam"] if "slam" in q else q.setdefault("slam", next((self.slam(i, v) for i, v in enumerate(L["words"]) if v["line"] == q["n"] and v.get("slam")), None))
            after = self.lines[n + 1] if n + 1 < len(self.lines) else None
            over = hit["t"] if hit else after["from"] if after else 1e9
            if t < q["from"] - 1e-6 or t > over + ENDS and not (hit and not after):
                continue
            left = 1 - cl((t - over) / ENDS)  # it goes behind the word that slams
            cam = self.camera(n, t) if q["keys"] else None
            if q["roof"] and left > 0:
                cam = self.big(out, q["roof"], cam, t, bool(q["rows"]), fade)
            if left > 0:
                for o in sorted(q["rows"], key=lambda o: self.lit(cam, o["f"])[0]):
                    g = grow(t - o["seen"] + .03)
                    if g <= 0:
                        continue
                    a, r, light = self.corners(o)[0], RIGHT[o["f"]], self.lit(cam, o["f"])[1]
                    if t < o["t"]:
                        light *= .3
                    if o["act"] == "sink":
                        x = ease((t - o["t"] - .3) / .6)
                        g *= 1.1 - .4 * x
                        a = a + DOWN * .25 * x
                    if o["f"] == "L":  # it grows out of the edge
                        a = a + r * o["w"] * (1 - g)
                    self.put(out, o["i"], o, o["key"], light * left * (fade if after is None else 1), a, r, DOWN, cam, o["k"] * g, left)
            if hit and not after and t >= hit["t"]:  # the last slam of the film: nothing builds on it
                self.big(out, hit, self.last(t), t, False, fade)
        return out

    @functools.cached_property
    def ending(self):
        o = next(self.slam(i, v) for i, v in enumerate(self.L["words"]) if v["line"] == self.lines[-1]["n"] and v.get("slam"))
        return {"n": self.lines[-1]["n"] + 1, "rows": [], "roof": o, "keys": self.keys({"n": self.lines[-1]["n"] + 1, "rows": [], "roof": o})}

    def last(self, t):
        self.lines.append(self.ending)
        try:
            return self.camera(len(self.lines) - 1, t)
        finally:
            self.lines.pop()

    def big(self, out, o, cam, t, builds, fade):
        """The slammed word: it hits, stands, echoes, and lies back when the next line begins. Returns the shaken camera."""
        x = t - o["t"]
        tip = 90 * ease((t - o["next"] + .12) / .42) if builds else 0.
        k = 1 + .32 * math.exp(-x * 13) * math.cos(x * 9) if x > .05 else .45 + .87 * max(0., x / .05)
        a, r, d = tipped(o, tip)
        mid = a + r * o["w"] / 2 + d * o["h"] / 2
        a = mid + (a - mid) * k
        up = 1 - tip / 90
        lamp = up + (1 - up) * self.lit(cam, "roof")[1]
        c = cam.copy()
        shake = 16 * self.u * math.exp(-x * 11)
        c[7] += shake * math.sin(x * 71); c[8] += shake * math.cos(x * 83)
        wait = (o["next"] if o["next"] < 1e8 else self.end + 1) - o["t"]
        if self.L.get("echo") is not False and wait > 1.2 and not o["under"] and not (self.L.get("mark") and not builds):  # it echoes above and below, line by line
            for row, dt in ((1, .52), (-1, .76), (2, 1.0), (-2, 1.24)):
                e = grow(x - dt) * max(0., 1 - max(0., t - o["next"] + .2) / .1)
                if e > 0:
                    self.put(out, (o["i"], row), o, True, (.95 if abs(row) == 1 else .5) * fade * e, a + d * row * (o["h"] + .16) * (.6 + .4 * e), r, d, c, o["k"] * k, e, True)
        if up > .02:  # its body, behind it
            n = np.array([0, math.sin(math.radians(tip)), math.cos(math.radians(tip))])
            for j in range(9, 0, -1):
                self.put(out, (o["i"], "body", j), o, False, (.07 + .05 * (9 - j) / 9) * fade, a + n * j * .028, r, d, c, o["k"] * k, up)
        self.put(out, o["i"], o, o["key"], lamp * fade, a, r, d, c, o["k"] * k)
        for v in o["under"]:
            g = grow(t - v["t"] + .03)
            if g > 0:
                p = np.array([v["x"] + v["w"] * (1 - g) / 2, v["y"] - .12, 0.])
                self.put(out, v["i"], v, False, lamp * fade * .85, p, RIGHT["R"], DOWN, c, v["k"] * g, up)
        m = self.L.get("mark")
        if m and not builds and t > m["t"]:
            g = grow(t - m["t"])
            h, w = 1.35 * g, 1.35 * g * m.get("ratio", 1.)
            if w > WIDE * g:
                w, h = WIDE * g, WIDE * g / m.get("ratio", 1.)
            p = np.array([o["x"] + o["w"] / 2 - w / 2, -o["h"] - .12 - .3 - h, 0.])
            z = self.matrix(p, RIGHT["R"], DOWN, c)
            out.append(("mark", m["asset"], z / z[2, 2], "ink", fade, g, w, h))
        return c


@functools.lru_cache(maxsize=8)
def _tower(key, w, h): return Tower(json.loads(key), (w, h))
def tower(L, size): return _tower(json.dumps(L, sort_keys=True, ensure_ascii=False), *size)


# --- light and pictures -----------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=64)
def rgb(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def breath(L, t):
    g = L.get("glow")
    return float(np.interp(t * 10, range(len(g)), g)) if g else .55


def ground(L, t, w, h):
    e, c, tall = breath(L, t), rgb(L["colors"]["key"]), h > w
    y, x = np.mgrid[0:h // 8 + 1, 0:w // 8 + 1].astype(np.float32)
    x /= w / 8; y /= h / 8
    rx, ry = (.62, .36) if tall else (.42, .62)
    cx, cy = -.08 + .1 * math.sin(t * .7), .16 + .16 * math.sin(t * .43 + 1)
    v = np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * (.34 + .36 * e) + np.exp(-(((x - 1.1) / rx * 1.24) ** 2 + ((y - 1.) / ry * .86) ** 2)) * (.10 + .07 * e)
    if t > L.get("dim", 1e9):
        v *= .22
    deep = c * c  # darker is also deeper in colour
    px = rgb(L["colors"]["ground"]) + v[..., None] * (deep * .7 + c * .3)
    return cv2.resize(px, (w, h), interpolation=cv2.INTER_CUBIC)


def _far(a, b):
    """How many points things move between two lists of them."""
    was, far = {q[0]: q for q in a}, 0.
    for q in b:
        p = was.get(q[0])
        if p is None or not isinstance(q[0], int):
            far = max(far, 0. if not isinstance(q[0], int) else 30.)
            continue
        c = np.array([[0, 0, 1], [q[6], 0, 1], [0, q[7], 1], [q[6], q[7], 1]]).T
        u, v = q[2] @ c, p[2] @ c
        far = max(far, float(np.abs(u[:2] / u[2] - v[:2] / v[2]).max()))
    return far


def _paint(canvas, light, things, colours, image, hidden):
    for ident, what, m, tone, lamp, alpha, w, h in things:
        if (ident[0] if isinstance(ident, tuple) else ident) in hidden:
            continue
        q = skia.Matrix.MakeAll(*[float(v) for v in m.reshape(-1)])
        if ident == "mark":
            px = image(what) if image else None
            if px is not None:
                canvas.save()
                canvas.concat(q)
                paint = skia.Paint(AntiAlias=True, Alphaf=min(1., alpha * lamp))
                canvas.drawImageRect(px, skia.Rect.MakeWH(px.width(), px.height()), skia.Rect.MakeWH(w, h), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), paint)
                canvas.restore()
            continue
        c = colours[tone] * lamp
        p = skia.Path(what)
        p.transform(q)
        canvas.drawPath(p, skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*map(float, np.minimum(c, 1.)), alpha)))
        if tone == "key" and lamp > .4:
            light.drawPath(p, skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*map(float, np.minimum(c, 1.)), alpha)))


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    F = tower(L, tuple(size))
    w, h = (int(round(v * unit)) for v in size)
    colours = {k: rgb(L["colors"][k]) for k in ("key", "ink")}
    hidden = frozenset() if words is True else frozenset(range(len(L["words"]))) if words is False else frozenset(words)
    a, b = F.things(t), F.things(t + SHUTTER)
    n = int(min(MOST, max(1, math.ceil(_far(a, b) * unit / 2.5))))
    back, u = ground(L, t, w, h), unit * F.u
    full, small = skia.Surface(w, h), skia.Surface(w // 4 + 1, h // 4 + 1)
    px, over, glow = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 1), np.float32), np.zeros((h // 4 + 1, w // 4 + 1, 3), np.float32)
    for j in range(n):
        things = a if j == 0 else F.things(t + SHUTTER * j / n)
        for s, k in ((full, unit), (small, unit / 4)):
            s.getCanvas().restoreToCount(1); s.getCanvas().resetMatrix(); s.getCanvas().clear(skia.ColorTRANSPARENT); s.getCanvas().scale(k, k)
        _paint(full.getCanvas(), small.getCanvas(), things, colours, image, hidden)
        p, q = (s.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255 for s in (full, small))
        px += p[..., :3] * p[..., 3:] / n; over += p[..., 3:] / n; glow += q[..., :3] * q[..., 3:] / n
    out = back * (1 - over) + px
    if glow.any():
        g = cv2.GaussianBlur(glow, (0, 0), max(.3, 5 * u)) * .5 + cv2.GaussianBlur(glow, (0, 0), max(.5, 22 * u)) * .55
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR) * (.75 + .5 * breath(L, t))
    out += np.random.default_rng(seed).normal(0, .0065, (h, w, 1)).astype(np.float32)
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


# --- what the renderer and the checks ask of a scene ------------------------------------------------------------------

def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, max(0., L["end"] - L["start"] - 1 / 30), size, unit, None, image, words)


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)
def moving(q): return True


def _index(L, q): return next(i for i, w in enumerate(L["words"]) if w is q or w == q)


def stands(L, i):
    """The seconds between which the camera is turned to word i."""
    q = L["words"][i]
    later = min([w["t"] for w in L["words"] if w["t"] > q["t"] + .02 and not (w.get("under") and q["line"] == w["line"])], default=L["end"] - L["start"])
    return q["t"], later


def at_rest(L, q):
    """The second at which a word stands and can be read."""
    a, b = stands(L, _index(L, q))
    return round(min(a + .36, max(a + .1, b - .05)), 2)


def on_screen(L, q, size):
    """The word's place on the picture at that second."""
    F, i = tower(L, tuple(size)), _index(L, q)
    v = next((v for v in F.things(at_rest(L, q)) if v[0] == i), None)
    if v is None:
        return ([-1., -1., -1., -1.],) * 2
    c = v[2] @ np.array([[0, 0, 1], [v[6], 0, 1], [0, v[7], 1], [v[6], v[7], 1]]).T
    p = c[:2] / c[2]
    box = [float(p[0].min()), float(p[1].min()), float(p[0].max()), float(p[1].max())]
    return box, box


def word_at(L, q, t, size):
    S, b = B.stage(*size), on_screen(L, q, size)[0]
    return [(v - size[i % 2] / 2) / S["zoom"] + (S["lift"] if i % 2 else 0) for i, v in enumerate(b)]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if not L["words"]:
        return [*out, "needs words: the tower is built of them"]
    slams, before = {}, -1.
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "t", "line") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
            continue
        if not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L.get('id')} words' with a shorter list to take a word out")
        if q.get("face", "R") not in FACES:
            out.append(f"words.{i}: unknown face '{q['face']}' (use {', '.join(FACES)})")
        if q.get("act") and q["act"] not in ACTS:
            out.append(f"words.{i}: unknown act '{q['act']}' (use {', '.join(ACTS)})")
        if q["t"] < before - 1e-6:
            out.append(f"words.{i} ('{q['text']}') comes before the word above it: the words must be in the order of their seconds")
        before = q["t"]
        if q.get("slam"):
            slams[q["line"]] = slams.get(q["line"], 0) + 1
    if out:
        return out
    if [q["line"] for q in L["words"]] != sorted(q["line"] for q in L["words"]):
        out.append("the lines are not in order")
    lines = {q["line"] for q in L["words"]}
    for n in sorted(lines):
        ws = [q for q in L["words"] if q["line"] == n]
        if slams.get(n, 0) != 1:
            out.append(f"line {n} needs one word with slam, the last one said")
        elif any(q["t"] > next(w["t"] for w in ws if w.get("slam")) and not q.get("under") for q in ws):
            out.append(f"line {n}: a word is said after its slam")
        if any(q.get("under") for q in ws) and n != max(lines):
            out.append(f"line {n}: only the last slam has words under it")
    if (m := L.get("mark")) and (miss := [a for a in ("asset", "t") if a not in m]):
        out.append(f"mark has no {', '.join(miss)}")
    return out


def assets(L): return [L["mark"]["asset"]] if L.get("mark") else []
