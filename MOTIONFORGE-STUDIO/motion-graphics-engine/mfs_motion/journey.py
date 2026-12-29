"""One journey without a cut (style 23, layer type "journey"): a camera flies after a thread through places in 3D, and every word stands there as a thing.

The layer (kind "film") has "words" (text, t, end, group, row, stuff) and "places" ({"place", "start"}: the second its first group is said). Words of a group stand
together; the camera reaches them as the first is said, the thread draws its line under them while they are said, and then runs on to the next.
A word may play out its meaning ("act"), the thread may draw a sign above a group or a client's mark ("signs"), and "hook" opens on the first word from close by: see journey_acts.
"calm": true is the way for the Quran: a ray of light instead of a thread, whole phrases in Uthmani script that light up and fade, nothing playful, nothing torn apart.
"""
import functools
import hashlib
import json
import math

import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator

from . import app3d_art as A
from . import brand_scenes as B
from . import journey_acts as X
from . import journey_mesh as J
from . import journey_places as P

KINDS = ("film",)
COLOURS = ("thread", "main", "second", "ink")
STUFF = {"gold": 0, "flower": 1, "wax": 2, "glow": 3, "gloss": 4, "wood": 5, "stone": 6, "ice": 7, "book": 8, "tile": 9}
ENTER = ("pop", "rise", "drop", "turn", "write")
MOST = 12
PLATES = 20
OWN = 10  # the stuff of a client's mark: its own colour, hardly touched by the light of the place
SHOTS = ((0., 0.), (1.15, -.30), (-.35, -.95), (-1.15, .55), (.2, 1.15), (1., .5), (-.9, -.5))  # from where the camera comes to a group: straight, round it, from below, from above
EM, PITCH, GAP, DEEP = 420, 1.16, .24, .20  # letters are drawn EM points high; a line, a space and the depth of a letter in parts of its height

linear = J.lin
def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ez(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x): x = cl(x); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2
def rtl(s): return any("\u0590" <= c <= "\u08ff" or "\ufb50" <= c <= "\ufeff" for c in s)


# --- words as things ---------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=256)
def ink(text, font):
    """(picture of the word, its baseline and its middle in points of the picture, (left, foot, right, top) of its ink in parts of its size)."""
    px, w, h, base, _ = A.line(text[0] if text[0] == "\u06dd" else text, font, EM, 40)
    a = np.asarray(px)[..., 3]
    if text[0] == "\u06dd" and len(text) > 1:  # the sign at the end of a verse carries its number
        a = cv2.dilate(a, np.ones((3, 3), np.uint8))
        n = np.asarray(A.line(text[1:], font, EM, 4)[0])[..., 3]
        k = min(a.shape[0] * .27 / n.shape[0], (a.shape[1] - 80) * .60 / n.shape[1])
        n = cv2.resize(n, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        y, x = (a.shape[0] - n.shape[0]) // 2, (a.shape[1] - n.shape[1]) // 2
        a = a.copy()
        a[y:y + n.shape[0], x:x + n.shape[1]] = np.maximum(a[y:y + n.shape[0], x:x + n.shape[1]], n)
    ys, xs = np.where(a > 60)
    if not len(xs):
        xs = ys = np.array([40])
    x0, x1 = xs.min(), xs.max() + 1
    mid = (x0 + x1) / 2
    return a, base * EM, mid, ((x0 - mid) / EM, (base * EM - ys.max() - 1) / EM, (x1 - mid) / EM, (base * EM - ys.min()) / EM)


def solid(text, font, deep=DEEP):
    """The word as a solid thing, 1 high, its middle at x = 0 and its line at y = 0: (points, triangles, field). field: how full a point is and how far from the edge."""
    a, base, mid, _ = ink(text, font)
    return cut(a, base, mid, deep)


def cut(a, base, mid, deep, em=EM):
    """A picture of ink as a body. Its front is a picture on a plate, its sides follow the line round it."""
    h, w = a.shape
    x0, x1, y0, y1 = -mid / em, (w - mid) / em, (base - h) / em, base / em
    V, I = [], []
    for s, z in ((0, deep / 2), (1, -deep / 2)):
        for k in range(PLATES):  # in strips, so that a word can wave
            n, a_, b_ = len(V), k / PLATES, (k + 1) / PLATES
            V += [(x0 + (x1 - x0) * u, y, z, 0, 0, 1 - 2 * s, u, v, 0, s) for u, y, v in ((a_, y0, 1), (b_, y0, 1), (b_, y1, 0), (a_, y1, 0))]
            I += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    V, I = [np.array(V, float)], [np.array(I)]
    soft = cv2.GaussianBlur(a, (0, 0), 2.).astype(float)
    n, edges = len(V[0]), []
    for c in cv2.findContours((cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR) > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        q = c[:, 0].astype(float) / 2
        if len(q) < 24:
            if len(q) > 6:
                edges.append(np.round(q * 32).astype(np.int32))
            continue
        k = np.exp(-(np.arange(-9, 10) / 3.6) ** 2); k /= k.sum()
        q = np.stack([np.convolve(np.r_[q[-9:, i], q[:, i], q[:9, i]], k, "valid") for i in (0, 1)], 1)[::3]
        edges.append(np.round(q * 32).astype(np.int32))
        d = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        m = np.stack([d[:, 1], -d[:, 0]], 1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
        at = lambda p: soft[np.clip(p[:, 1].astype(int), 0, h - 1), np.clip(p[:, 0].astype(int), 0, w - 1)]
        if at(q + m * 4).sum() > at(q - m * 4).sum():
            m = -m
        k = len(q)
        X, Y = (q[:, 0] - mid) / em, (base - q[:, 1]) / em
        for z in (deep / 2, -deep / 2):
            V.append(np.stack([X, Y, np.full(k, z), m[:, 0], -m[:, 1], np.zeros(k), np.zeros(k), np.zeros(k), np.zeros(k), np.full(k, 2.)], 1))
        i = np.arange(k); j = (i + 1) % k
        I.append(np.concatenate([np.stack([n + i, n + j, n + k + j], 1), np.stack([n + i, n + k + j, n + k + i], 1)]))
        n += 2 * k
    full = np.zeros((h * 2, w * 2), np.uint8)  # the front is cut along the same line as the sides
    cv2.fillPoly(full, edges, 255, cv2.LINE_AA, 4)
    far = cv2.GaussianBlur(cv2.distanceTransform((full > 127).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32), (0, 0), 3.4) / em / 2
    tex = np.stack([full.astype(np.float32) / 255, far], -1)
    return np.concatenate(V).astype("f4"), np.concatenate(I).astype("i4"), tex


def dressed(text, font, stuff, colour, seed):
    """What grows or burns on a word: leaves and roses, or small flames. A Heap, or None."""
    a, base, mid, _ = ink(text, font)
    rng = np.random.default_rng(seed)
    H = J.Heap()
    if stuff == "flower":
        ys, xs = np.where(a > 200)
        deep = cv2.distanceTransform((a > 127).astype(np.uint8), cv2.DIST_L2, 3)[ys, xs]  # flowers grow along the middle of the strokes, so the letters keep their edges
        in_ = np.where(deep > min(np.percentile(deep, 55), EM * .03))[0]
        ys, xs = ys[in_], xs[in_]
        k = rng.integers(0, len(xs), int(min(1600, 420 * len(xs) / EM ** 2 * 9)))
        at = np.stack([(xs[k] - mid) / EM, (base - ys[k]) / EM, np.full(len(k), DEEP / 2)], 1)
        n = np.tile([0., 0., 1.], (len(k), 1)) + rng.normal(0, .35, (len(k), 3))
        H.add(J.leaves(at, n, .046, rng, 1.4), "#3a8f4c", J.LEAF, grow=0.)
        P.rosebush(H, at, n / np.linalg.norm(n, axis=1, keepdims=True), rng, colour, .040, .135)
        P.rosebush(H, at, n / np.linalg.norm(n, axis=1, keepdims=True), rng, "#ffd9e0", .034, .06)
    elif stuff == "wax":
        cols = np.where((a > 127).any(0))[0]
        for x in np.arange(cols.min() + EM * .10, cols.max(), EM * .30):
            r = a[:, int(max(0, x - EM * .07)):int(x + EM * .07)] > 127
            if not r.any():
                continue
            y = np.where(r.any(1))[0].min()
            x_ = x - EM * .07 + np.where(r[y])[0].mean()
            p = ((x_ - mid) / EM, (base - y) / EM, 0.)
            H.add(J.rod(.007, .06, 5), "#2a1a10", J.PLAIN, p, 0.)
            H.add(J.lathe([(0, 0), (.022, .03), (.028, .06), (.012, .12), (0, .17)], 8), "#ffb348", J.GLOW, (p[0], p[1] + .04, 0.), 0., .010, x)
    return H if H.v else None


def groups(L):
    out = {}
    for i, q in enumerate(L["words"]):
        out.setdefault(q.get("group", i), []).append(i)
    return out


def _wide(size):
    """(angle of the lens up and down, how wide words may stand, how high)."""
    a = size[0] / size[1]
    return (68., 3.6, 5.2) if a < .7 else (52., 4.0, 3.6) if a < 1.2 else (42., 6.0, 2.9)


@functools.lru_cache(maxsize=512)
def _block(key, wide, tall):
    """Where the words of a group stand about its middle: [(x, y, size)], and its half width and half height."""
    words = json.loads(key)
    rows = {}
    for i, (text, row, k, font) in enumerate(words):
        rows.setdefault(row, []).append((i, text, k, ink(text, font)[3]))
    lines, out = [], {}
    for r in sorted(rows):
        q = rows[r]
        full = sum((b[2] - b[0]) * k for _, _, k, b in q) + GAP * (len(q) - 1)
        lines.append((q, full))
    s = min(1.75, wide / max(f for _, f in lines))
    each = [min(1.75, wide / f, s * 1.45) for _, f in lines]
    top = [max(b[3] * k for _, _, k, b in q) for q, _ in lines]
    foot = [max(-min(b[1] * k, 0) for _, _, k, b in q) for q, _ in lines]
    high = sum((t + f) * z for t, f, z in zip(top, foot, each)) + .16 * sum(each[1:])
    if high > tall:
        each = [z * tall / high for z in each]
        high = tall
    y = high / 2
    for (q, full), z, t, f in zip(lines, each, top, foot):
        y -= t * z
        right = rtl(" ".join(w for _, w, _, _ in q))
        x = full * z / 2 * (1 if right else -1)
        for i, _, k, b in q:
            w = (b[2] - b[0]) * k * z
            out[i] = x + (-w / 2 if right else w / 2), y, k * z
            x += (-1 if right else 1) * (w + GAP * z)
        y -= f * z + .16 * z
    return [out[i] for i in range(len(words))], max(f * z for (_, f), z in zip(lines, each)) / 2, high / 2


def font_of(L, q): return q.get("font") or L["font"]


def _turn(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]])


def _to(x, y, z):
    m = np.eye(4); m[:3, 3] = x, y, z; return m


# --- the way -------------------------------------------------------------------------------------------------------------

class Way:
    """Where everything stands and when the camera and the head of the thread are where."""

    def __init__(self, L, size):
        self.L, self.size = L, tuple(size)
        self.end = L["end"] - L["start"]
        self.calm = bool(L.get("calm"))
        fov, wide, tall = _wide(size)
        self.fov = fov
        th = math.tan(math.radians(fov) / 2)
        G = groups(L)
        W = L["words"]
        order = sorted(G, key=lambda g: min(W[i]["t"] for i in G[g]))
        places = L["places"]
        rng = np.random.default_rng(L.get("seed", 5))
        self.stops, z, last, base = [], 0., None, 0.
        self.places = []
        for n, g in enumerate(order):
            ids = G[g]
            a, b = min(W[i]["t"] for i in ids), max(W[i]["t"] for i in ids)
            pi = max([j for j, q in enumerate(places) if q["start"] <= a + .05] or [0])
            name = places[pi]["place"]
            at, hw, hh = _block(json.dumps([[W[i]["text"], W[i].get("row", 0), W[i].get("scale", 1), font_of(L, W[i])] for i in ids], ensure_ascii=False), wide, tall)
            sg = next((q for q in L.get("signs", []) if q["group"] == g), None) if not self.calm else None
            if sg:  # room for what the thread draws above the words
                ws, hs = (sg.get("ratio", 1.) / 2, .5) if sg["form"] == "mark" else X.sign(sg["form"])[1:]
                k = min(sg.get("tall", 1.7) / (2 * hs), wide * .86 / (2 * ws))
                up = (2 * hs * k + .42) / 2
                at, hh, hw = [(x, y - up, z) for x, y, z in at], hh + up, max(hw, ws * k)
                sg = {**sg, "k": k, "y": hh - hs * k}
                a = min(a, sg["t"])
            dist = max(hw / (.79 * th * size[0] / size[1]), hh / (.60 * th), 3.4)
            if pi != last:
                y = P.PLACES[name][2]
                base = y if last is None else base + max(-8., min(8., y - P.PLACES[places[last]["place"]][2]))
                if last is not None:
                    z -= 9.5
                self.places.append({"i": pi, "name": name, "y": base, "zs": [], "t": a})
            if self.stops:
                z -= max(6.8, min(24., 5.0 + 4.2 * (a - self.stops[-1]["b"]))) + max(0., hh - 1.2)
            here = self.places[-1]
            high = P.PLACES[name][3]
            k = len(here["zs"])
            yaw = 0. if self.calm else (0., .08, -.08, .04)[n % 4]
            c = np.array([0. if self.calm else (0., -.28, .28, .1)[n % 4], base + max(high, hh + .75) + (0. if self.calm else (0., .25, -.1)[k % 3]), z])
            here["zs"].append(z)
            self.stops.append({"g": g, "ids": ids, "a": a, "b": b, "at": at, "hw": hw, "hh": hh, "c": c, "yaw": yaw, "dist": dist, "place": len(self.places) - 1, "n": n, "sign": sg, "from": min([a, *(W[i].get("from", a) for i in ids)]), "rtl": rtl(" ".join(W[i]["text"] for i in ids)),
                               "out": max((W[i].get("end", 1e9) for i in ids), default=1e9)})
            last = pi
        S = self.stops
        for i, q in enumerate(self.places):  # where a place begins and ends
            q["z0"] = q["zs"][0] + 7.5
            q["z1"] = min(self.places[i + 1]["zs"][0] + 7.5 if i + 1 < len(self.places) else q["zs"][-1] - 11., q["zs"][-1] - 4.5)
        eye, turn, t, focus, left = [], [], [], [], []
        def key(u, e, d):
            eye.append(e); t.append(u); turn.append((math.atan2(-d[0], -d[2]), math.atan2(d[1], math.hypot(d[0], d[2])))); focus.append(np.linalg.norm(d))
        for n, s in enumerate(S):
            nxt = S[n + 1]["a"] if n + 1 < len(S) else self.end + 1.2
            quiet = nxt - s["b"]
            go = max(.45, min(1.1, quiet - .30), quiet - 2.0 if n + 1 < len(S) else 0)  # the camera leaves once the last word has been read; where nobody sings it flies on slowly
            s["go"] = min(go, 1.1)
            s["in"] = s["a"] + (0. if not n else .16 if not self.calm else .5)
            s["leave"] = max(s["in"] + .12, nxt + .12 - go)
            if self.calm:  # nothing is left before its last word has been heard
                s["leave"] = max(s["in"] + .12, min(s["b"] + 5., max(s["b"] + .35, nxt - .9)))
                s["go"] = nxt + .5 - s["leave"]
            f = np.array([math.sin(s["yaw"]), 0., math.cos(s["yaw"])])
            r = np.array([math.cos(s["yaw"]), 0., -math.sin(s["yaw"])])
            sg = -1 if n % 2 else 1
            wob = .22 if self.calm else .5
            far, near = (1.07, .97) if self.calm else (1.10, .90)
            if n == 0:
                far += .10 if not L.get("hook") or self.calm else -.10
            if n + 1 == len(S) and not self.calm:  # it draws back from the last words
                near = 1.42 if quiet > 4 else 1.02
            if n == 0 and L.get("hook") and not self.calm and s["a"] < 4:  # it opens on the face of the first word and is thrown back as the next are said
                i = min(range(len(s["ids"])), key=lambda i: W[s["ids"][i]]["t"])
                b, (x, y, z_) = ink(W[s["ids"][i]]["text"], font_of(L, W[s["ids"][i]]))[3], s["at"][i]
                c = s["c"] + r * x + [0, y + (b[1] + b[3]) / 2 * z_, 0]
                near_ = max((b[2] - b[0]) * z_ / 2 / (.72 * th * size[0] / size[1]), (b[3] - b[1]) * z_ / 2 / (.5 * th), 1.5)
                hold = max(.10, s["a"] + .10)
                for u, k in ((-.05, 1.), (hold, .93 if hold < .4 else .80)):
                    e = c + f * near_ * k + r * .34 * near_ + [0, -.20 * near_, 0]
                    key(u, e, c - e)
                s["in"] = hold + .50
                s["leave"] = max(s["leave"], s["in"] + .15)
                self.hook = c, near_
            shot = SHOTS[n % len(SHOTS)] if not self.calm and n else (0., 0.)
            for u, k, w in ((s["in"], far, 1), (s["leave"], near, -1)):
                e = s["c"] + f * s["dist"] * k + r * sg * w * wob + [0, .16 * sg * w - .12, 0]
                if w > 0:
                    e = e + (r * shot[0] + [0, shot[1], 0]) * s["dist"] / 4.5
                elif n + 1 == len(S) and quiet > 2.5 and not self.calm:  # and goes round them a little
                    e = e + r * .16 * s["dist"] * sg * w
                e[1] = max(e[1], self.places[s["place"]]["y"] + .45)
                d = s["c"] - e
                d = d + [0, -.17 * s["hh"], 0]
                key(u, e, d)
            left.append(len(t) - 1)
        t[0] = min(t[0], 0.) if len(t) < 2 or t[1] > .2 else -.3
        t = np.array(t)
        for i in range(1, len(t)):
            t[i] = max(t[i], t[i - 1] + .08)
        self._eye, self._turn, self._focus = PchipInterpolator(t, np.array(eye)), PchipInterpolator(t, np.array(turn)), PchipInterpolator(t, np.array(focus))
        self.t0, self.t1 = t[0], t[-1]
        for s, n in zip(S, range(len(S))):
            s["leave"] = float(t[left[n]])
        self._line(rng)

    def _line(self, rng):
        """The thread: under every group from the side where reading begins, then on to the next."""
        pts, keys = [], []
        S = self.stops
        put = lambda s, x, y, z: s["c"] + (_turn(s["yaw"])[:3, :3] @ np.array([x, y, z], float))
        s = S[0]
        d = 1 if s["rtl"] else -1
        lead = [put(s, -d * 1.6, -s["hh"] - 1.2, s["dist"] * 1.25), put(s, -d * .9, -s["hh"] - 1.05, s["dist"] * .72), put(s, d * .7, -s["hh"] - .85, s["dist"] * .42), put(s, d * (s["hw"] + .75), -s["hh"] - .35, 1.5)]
        pts += lead
        for n, s in enumerate(S):
            d, w, y = (1 if s["rtl"] else -1), s["hw"], -s["hh"] - .30
            a = len(pts)
            pts += [put(s, d * (w + .12), y, .34), put(s, d * w * .4, y - .10, .40), put(s, -d * w * .3, y + .05, .40), put(s, -d * (w + .10), y + .02, .34)]
            keys.append((n, a, a + 3))
            if n + 1 < len(S):
                q = S[n + 1]
                e = 1 if q["rtl"] else -1
                pts.append(put(s, -d * (w + .75), y + .75, -1.0))
                gap = s["c"][2] - q["c"][2]
                if gap > 11:
                    m = (s["c"] + q["c"]) / 2
                    pts.append(m + [d * 1.6, -1.5, 0])  # below the way of the camera
                    pts.append(m + [-d * 1.2, -1.6, -gap * .16])
                pts.append(put(q, e * (q["hw"] + .85), -q["hh"] + .25, 2.2))
            elif not self.calm:  # it ties itself into a bow at the end
                c = np.array([0., y - .62, .55])
                pts.append(put(s, -d * (w * .75), y - .55, .6))
                self.bow = len(pts)
                pts += [put(s, *(c + [d * -1.05 * math.sin(u) * (1 if u < 6.4 else .55), .40 * math.sin(2 * u) - (0 if u < 6.4 else .5 * (u - 6.4)), .10 * math.cos(u)])) for u in np.arange(0, 7.4, .52)]
            else:
                pts.append(put(s, -d * (w + 2.5), y + .4, -2.))
        m = 14
        self.points = J.curve(pts, m)
        for q in S:  # on its way to a group it runs below the words, never in front of them
            z = self.points[:, 2] - q["c"][2]
            far = q["dist"] * 1.25
            k = np.clip((z - .42) / .5, 0, 1) * np.clip((far + 2.5 - z) / 2.5, 0, 1)
            over = self.points[:, 1] - (q["c"][1] - q["hh"] - .34)
            self.points[:, 1] -= k * np.maximum(over, 0)
        z = self.points[:, 2]  # it never runs into the ground, and slopes from the height of one place to that of the next
        floor = np.full(len(z), float(self.places[0]["y"]))
        for q in self.places[1:]:
            k = np.clip((q["z0"] + 6.5 - z) / 6.5, 0, 1)
            floor += (q["y"] - floor) * k * k * (3 - 2 * k)
        d = self.points[:, 1] - floor - .12
        self.points[:, 1] = floor + .12 + (d + np.sqrt(d * d + .05)) / 2
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))]
        at = lambda i: self.s[min(i * m, len(self.s) - 1)]
        t, v = [-.4], [at(1) * .6]
        for n, a, b in keys:
            s = S[n]
            for u, i in ((s["a"] - .10, a), (max(s["b"] + .30, s["a"] + .35), b)):
                t.append(u); v.append(at(i))
        t.append(max(t[-1] + 1.0, min(self.end - .15, t[-1] + 1.6))); v.append(self.s[-1])
        for i in range(1, len(t)):
            t[i] = max(t[i], t[i - 1] + .05)
        self._head = PchipInterpolator(t, v)
        self.h1 = t[-1]

    def eye(self, T):
        T = cl(T, self.t0, self.t1)
        e, (yaw, pitch) = self._eye(T), self._turn(T)
        return e, e + np.array([-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])

    def head(self, T): return float(self._head(cl(T, -.4, self.h1)))

    def tip(self, s): return np.array([np.interp(s, self.s, self.points[:, i]) for i in range(3)])

    def speed(self, T): return float(np.linalg.norm(self.eye(T + .02)[0] - self.eye(T - .02)[0])) / .04

    def stop(self, T):
        """The group that is on, and the next while the camera flies to it."""
        n = max([i for i, s in enumerate(self.stops) if T >= s["a"] - .12] or [0])
        return n

    def crossing(self, T):
        """(place seen, place that comes or None, how far 0..1)."""
        for i in range(1, len(self.places)):
            s = self.stops[next(j for j, q in enumerate(self.stops) if q["place"] == i)]
            p = self.stops[s["n"] - 1]
            a = p["leave"] - .05
            b = max(a + .55, min(s["a"] + .30, a + (1.1 if not self.calm else 1.9)))
            if T < a:
                return i - 1, None, 0.
            if T < b:
                return i - 1, i, (T - a) / (b - a)
        return len(self.places) - 1, None, 0.

    def matrix(self, s, k, T, beat=0.):
        """(matrix of word k of a stop, how much of it is shown, how much is gone) or None while it is not there."""
        L, i = self.L, s["ids"][k]
        q = L["words"][i]
        x, y, z = s["at"][k]
        t = T - q["t"]
        how = q.get("enter") or ("write" if q.get("stuff") == "glow" else "rise" if q.get("stuff") == "flower" else ENTER[(s["n"] * 2 + k) % 4])
        M, shown, gone = np.eye(4), 1., 0.
        size = z * (1 + .04 * beat)
        act = q.get("act") if not self.calm else None
        if act:
            m = self.lively(q, T)
            if m is None:
                return None
            M = m[0]
        elif self.calm:  # a word of the Quran is always whole: it comes and goes as light does
            if t < -.10:
                return None
            shown = ez((t + .10) / .40)
        elif how == "write":
            n = min(.30, max(.18, (s["b"] - s["a"]) / max(1, len(s["ids"])) + .1))
            if t < -.04:
                return None
            shown = cl((t + .04) / n)
        else:
            u = (t + .07) / .20
            if u <= 0:
                return None
            if how == "pop":
                size *= back(u)
            elif how == "rise":
                size *= .5 + .5 * back(u); y -= (1 - back(u)) * 1.1
            elif how == "drop":
                v = (t + .07) / .34
                y += (1 - ez(v * 1.6)) * 2.6 + .16 * math.sin(cl(v - .62, 0, .38) / .38 * math.pi) * (v < 1); size *= ez(u * 2)
            else:
                M = _turn((1 - back(u * .8)) * 1.5); size *= ez(u * 1.5)
        if not self.calm:  # what lands beside it makes it hop
            for j in s["ids"]:
                if j != i and (b := X.BLOWS.get(L["words"][j].get("act"))) and 0 < (u := T - L["words"][j]["t"] - b[0]) < .6:
                    y += .16 * b[1] * math.exp(-u * 7) * abs(math.sin(u * 15))
        off = T - (min(s["leave"], s["out"]) + s["go"] * (.30 if self.calm else .18) if s["n"] + 1 < len(self.stops) else 1e9)
        sx = 0.
        if off > 0:
            multi = len({q for q in range(len(s["ids"]))}) > 1
            if self.calm:
                shown *= 1 - ez(off / .45)
                if off >= .45:
                    return None
            elif act == "fly":
                y += 13 * off ** 2; sx = 2.2 * off ** 2
            elif multi and s["n"] % 3 != 2:
                sx = (1 if x > 0 else -1) * 7. * (off / .55) ** 2 * .9
                size *= 1.
                M = M @ _turn(-(1 if x > 0 else -1) * cl(off / .5) * .9)
            else:
                gone = cl(off / .42) * 1.2
            if gone >= 1.2 or off > .9:
                return None
        if abs(size) < .02:  # nothing to see yet, and nothing to light
            return None
        G = _to(*s["c"]) @ _turn(s["yaw"]) @ _to(x + sx, y, 0)
        G = G @ np.diag([size, size, size, 1.]) @ M if act else G @ M @ np.diag([size, size, size, 1.])
        return G, shown, gone

    def lively(self, q, T):
        """(movement, warp, light that runs over it) of a word that plays out its meaning, or None while it is not there."""
        a = q.get("from", q["t"])
        t = T - a
        if a < q["t"] and T > q["t"]:  # it stood there before it was said
            t = max(.8, T - q["t"])
        return X.move(q["act"], t, ink(q["text"], font_of(self.L, q))[3], rtl(q["text"]), first=a <= .05)


@functools.lru_cache(maxsize=8)
def _way(key, w, h): return Way(json.loads(key), (w, h))
def way(L, size): return _way(json.dumps(L, sort_keys=True, ensure_ascii=False), *size)


# --- the film ------------------------------------------------------------------------------------------------------------

BITS = {"drop": linear("#cfeaff"), "ember": np.array([3.2, 1.1, .25])}
INKS = {"gold": None, "flower": "#1d5c34", "wax": "#efe0c0", "glow": "#ffc070", "gloss": None, "wood": "#8a4f28", "stone": "#dcb27c", "ice": "#8fd0ea", "book": "#fff0d8", "tile": "#14716e"}


class Film:
    def __init__(self, L, w, h, size, image=None):
        from .journey_gl import Stage
        self.L, self.w, self.h, self.size = L, w, h, tuple(size)
        self.g = Stage(w, h)
        self.way = way(L, size)
        C = {k: linear(v) for k, v in L["colors"].items()}
        self.pal = C
        self.worlds, self.forms = {}, {}
        self.hidden = frozenset()
        W = self.way
        p = W.points
        r = .030 if W.calm else .052
        V, N, I = J.tube(p, r, 8)
        s = np.repeat(W.s, 8)
        a = np.tile(np.arange(8) / 8, len(p))
        self.line = self.g.line(np.concatenate([V, N, np.stack([s, a, s * 0], 1)], 1).astype("f4"), I.astype("i4"))
        self.blows = [] if W.calm else [(q.get("from", q["t"]) + b[0], b[1]) for q in L["words"] if (b := X.BLOWS.get(q.get("act")))]
        self.flashes = [] if W.calm else [q["t"] for q in L["words"] if q.get("act") == "snap"]
        self.signs = []
        for st in W.stops:
            if not (q := st["sign"]):
                continue
            mark = X.read_mark(image(q["asset"])) if q["form"] == "mark" and image else None
            if q["form"] == "mark" and not mark:
                continue
            V, I, n, S = X.tube(X.mark_strokes(mark) if mark else X.sign(q["form"])[0], (.034 if mark else .068) / q["k"], .06)
            body = []
            for k, (m, c) in enumerate([(None, mark["tile"])] * bool(mark["tile"]) + mark["parts"] if mark else []):
                h_, w_ = mark["seen"].shape
                if m is None:  # its own ground becomes a tile
                    m = np.zeros((h_ + 40, w_ + 40), np.uint8)
                    p = np.array(X._round(-mark["ratio"] / 2, -.5, mark["ratio"] / 2, .5, .13)) * h_ + [w_ / 2 + 20, h_ / 2 + 20]
                    cv2.fillPoly(m, [np.round(p * 32).astype(np.int32)], 255, cv2.LINE_AA, 5)
                    body.append((self.g.wordform(*cut(m, h_ / 2 + 20, w_ / 2 + 20, .10, h_)), c, -.09))
                else:
                    m = np.pad(m, 20)
                    body.append((self.g.wordform(*cut(m, h_ / 2 + 20, w_ / 2 + 20, .07, h_)), c, .0))
            self.signs.append({**q, "stop": st, "line": self.g.line(V, I), "long": n, "S": S, "body": body, "ratio": mark["ratio"] if mark else 1.})

    def world(self, i):
        if i not in self.worlds:
            while len(self.worlds) > 2:
                k = min(self.worlds)
                for v in self.worlds.pop(k)[0].values():
                    v.release()
            q = self.way.places[i]
            H = P.build(q["name"], q["z0"], q["z1"], q["y"], q["zs"], np.random.default_rng(self.L.get("seed", 5) * 31 + i), self.pal, self.way.calm)
            self.worlds[i] = self.g.heap(*H.arrays()), H.lamps
        return self.worlds[i]

    def form(self, q):
        key = q["text"], font_of(self.L, q), q.get("stuff", "gold")
        if key not in self.forms:
            f = self.g.wordform(*solid(key[0], key[1], .10 if self.way.calm else DEEP))
            d = dressed(*key, self.pal["thread"], len(self.forms))
            self.forms[key] = f, self.g.heap(*d.arrays()) if d else None
        return self.forms[key]

    def state(self, T):
        L, W = self.L, self.way
        now, new, k = W.crossing(T)
        lights = [P.PLACES[W.places[i]["name"]] for i in ([now] if new is None else [now, new])]
        u = ez(k)
        mixd = lambda a, b: a * (1 - u) + b * u
        light = lights[0][1] if new is None else {n: mixd(lights[0][1][n], lights[1][1][n]) for n in lights[0][1]}
        if new is not None:
            main = lights[1 if k > .45 else 0][1]
            light["disc"], light["sk"] = main["disc"], np.array([*light["sk"][:2], *main["sk"][2:]])
            light["sund"] = light["sund"] / np.linalg.norm(light["sund"])
        lead = new if new is not None and k > .4 else now
        here = W.places[lead]
        water = P.PLACES[here["name"]][4]
        eye, at = W.eye(T)
        eye0, at0 = W.eye(T - 1 / 60)
        v = W.speed(T)
        side = float((W.eye(T + .05)[0] - W.eye(T - .05)[0])[0]) * 10
        roll = lambda t: (.012 if W.calm else .022) * math.sin(t * .9) - cl(side * .010, -.09, .09)
        hits = [h for h in L.get("hits", []) if h <= T]
        beat = 0. if W.calm else math.exp(-(T - hits[-1]) * 7) if hits else 0.
        sh = 0. if W.calm else .010
        if self.blows:
            a, b = X.jolt(self.blows, T), X.jolt(self.blows, T - 1 / 60)
            eye, at, eye0, at0 = eye + a, at + a, eye0 + b, at0 + b
        eye = eye + sh * np.array([math.sin(T * 2.1), math.sin(T * 2.7 + 1), 0])
        front = eye[2] - 17. + 20. * (1 - ez((T + .12) / .60)) if not W.calm else -1e6
        shapes = []
        if new is None:
            shapes = [(self.world(now)[0], 0., front)]
            ball = (0., 0., 0., 0.)
        else:
            c = W.stops[next(j for j, q in enumerate(W.stops) if q["place"] == new)]["c"]
            ball = (*c, 70. * k ** 1.9 - 2.)
            shapes = [(self.world(now)[0], 2., front), (self.world(new)[0], 1., min(front, c[2] - 12))]
        s = W.head(T)
        tip = W.tip(s)
        lamps = [(q[:3], q[3:6]) for i in ([now] if new is None else [now, new]) for q in self.world(i)[1]]
        if new is not None:
            inside = lambda p, i: (math.dist(p, ball[:3]) < ball[3]) == (i == new)
            lamps = [(q[:3], q[3:6]) for i in (now, new) for q in self.world(i)[1] if inside(q[:3], i)]
        ahead = eye + (at - eye) * 6
        lamps.sort(key=lambda q: np.sum((np.asarray(q[0]) - ahead) ** 2))
        lamps = [(tuple(map(float, a)), tuple(map(float, np.asarray(b) / max(b))), float(max(b)) * (1 + .3 * beat)) for a, b in lamps[:7]]
        lamps.append((tuple(map(float, tip + [0, .1, .25])), (1., .62, .30) if not W.calm else (1., .86, .6), 2.6 if not W.calm else 1.8))
        words, bits, lines, sparks = [], [], [], []
        for st in W.stops:
            if T < min(st["a"], st["from"]) - .3 or T > st["leave"] + 1.2 and st["n"] + 1 < len(W.stops):
                continue
            for j, i in enumerate(st["ids"]):
                if i in self.hidden or (m := W.matrix(st, j, T, beat)) is None:
                    continue
                q = L["words"][i]
                act = None if W.calm else q.get("act")
                stuff = q.get("stuff", "gold")
                lit = W.calm and W.places[st["place"]]["name"] in ("river", "desert", "space", "sea")  # a verse stands out from its ground: gold where it is bright, light where it is dark
                if W.calm and not lit:
                    stuff = "gold"
                f, extra = self.form(q)
                b = ink(q["text"], font_of(L, q))[3]
                box = (b[2], b[1], b[0], b[3]) if rtl(q["text"]) else b
                c = linear(q["color"]) if q.get("color") else self.pal["thread"] if stuff == "gloss" else self.pal["main"] if stuff == "gold" else linear(INKS[stuff])
                if stuff == "glow":
                    c = c * 1.15
                warm = not W.calm and stuff == "gold" and (act == "burst" or W.places[st["place"]]["name"] in ("alley", "desert", "room", "city", "street"))  # gold does not stand out from bricks, sand, candle light and the night: there it shines
                if stuff == "gold" and (lit or warm):
                    part = .55 if lit else .22
                    c = c * (1 - part) + self.pal["ink"] * part
                words.append({"form": f, "extra": extra if m[2] < .5 and m[1] >= 1 else None, "M": m[0], "shown": 1. if W.calm else m[1], "seen": m[1] if W.calm else 1., "gone": m[2], "glow": 3. if lit else 4.5 + beat if warm else beat, "stuff": STUFF[stuff], "ink": tuple(map(float, c)), "ink2": tuple(map(float, self.pal["thread"] if stuff == "book" else self.pal["main"])), "bevel": .035, "box": tuple(map(float, box))})
                if act == "break" and T > q["t"] + .34:  # it goes in two
                    open_ = back((T - q["t"] - .34) / .30)
                    whole, x = words.pop(), (b[0] + b[2]) / 2
                    for side, e in ((-1, b[0]), (1, b[2])):
                        words.append({**whole, "M": whole["M"] @ X.about(X._rot("z", side * .15 * open_), e, b[1]) @ _to(side * .05 * open_, 0, 0), "crack": (float(side), x)})
                if act:
                    live = W.lively(q, T)
                    for o in words[-2 if "crack" in words[-1] else -1:]:
                        o.update(warp=(*(live[1] if not extra else (0., 0., 0.)), 0.), sweep=-9. if live[2] is None else live[2])
                    for t in dict.fromkeys((q.get("from", q["t"]), q["t"])):
                        for kind, p, big, clear, name in X.bits(act, T - t, None, (q["text"], font_of(L, q)), b, i):
                            if len(p):
                                p = p @ m[0][:3, :3].T + m[0][:3, 3]
                                bits.append((float(kind), np.c_[p, np.broadcast_to(big, len(p)) * np.linalg.norm(m[0][:3, 0]), np.broadcast_to(clear * (1 - min(1., m[2])), len(p)), np.arange(len(p)) * 1.7 + i].astype("f4"), tuple(map(float, BITS[name] if name in BITS else self.pal[name]))))
        for q in self.signs:
            st, long = q["stop"], q["d"]
            gone = ez((T - st["leave"]) / .42) if st["n"] + 1 < len(W.stops) else 0.
            if T < q["t"] or gone >= 1:
                continue
            done = (T - q["t"]) / long
            G = _to(*st["c"]) @ _turn(st["yaw"]) @ _to(0, q["y"], .10) @ np.diag([q["k"] * (1 + .02 * beat)] * 3 + [1.])
            to = q["long"] * (1 - (1 - cl(done)) ** 1.6)
            tail = q["long"] * (ez((T - q["t"] - long - .1) / .55) if q["body"] else gone)  # once the mark is filled its outline runs off, so that it stands as it is
            if tail < q["long"]:
                lines.append((q["line"], G, to, tail, 1.))
            if done < 1.12:
                p = (G @ [*X.pen(q["S"], to), 1.])[:3]
                sparks.append((p, .26 * (1 - ez((done - 1) / .12))))
            for j, (f, c, z) in enumerate(q["body"]):
                come = (T - q["t"] - long * .72 - .09 * j) / .34
                if come > 0:
                    big = back(come)
                    M = G @ _to(0, 0, z - .10 + (1 - big) * -.5) @ np.diag([big, big, max(.05, big), 1.])
                    sw = -.3 + 1.6 * (T - q["t"] - long - .45) / .7
                    words.append({"form": f, "extra": None, "M": M, "shown": 1., "seen": 1., "gone": 0., "glow": 0., "stuff": OWN, "ink": tuple(map(float, linear("#%02x%02x%02x" % tuple(c)))), "ink2": (1., 1., 1.), "bevel": .02, "box": (-q["ratio"] / 2, -.5, q["ratio"] / 2, .5), "warp": (0., 0., 0., 0.), "sweep": sw if 0 < come and -.3 < sw < 1.3 else -9.})
        dust = []
        for i, w in ([(now, 1. - k)] if new is None else [(now, 1 - u), (new, u)]):
            q = P.PLACES[W.places[i]["name"]]
            surf = W.places[i]["y"] + 40.
            for kind, big, fall, drift, colour, many in q[5]:
                if W.calm and kind == 2 and q[0] is P.heart:
                    continue
                c = self.pal["thread"] if colour == "#e2476a" else linear(colour)
                dust.append(((float(kind), big, fall, drift), tuple(map(float, c * max(.35, min(1.2, float(light["expo"]))))), int(many * w), (11., 11., 22.)))
        st = W.stops[W.stop(T)]
        free = (0., 0., 0., 0.)
        ending = ez((T - st["from"]) / .8) if st["sign"] and st["sign"]["form"] == "mark" else 0.  # the place steps back behind a client's name
        if not W.calm and (big := ez((T - st["from"] + .45) / .4) * (1 - ez((T - st["leave"]) / .25) * (st["n"] + 1 < len(W.stops)))) > .02:  # lights and flags that hang between the camera and the words make room
            free = (float(st["c"][0]), float(st["c"][1]), float((st["hw"] + .30) * big), float((st["hh"] + .30) * big))
        fade = (1. if L.get("hook") and not W.calm else ez((T + .25) / .35)) * (1 - ez((T - (W.end - L.get("fade", .5))) / max(.05, L.get("fade", .5) - .04)))
        sea = 1. if here["name"] == "sea" else 0.
        return {"T": T, "eye": eye, "at": at, "roll": roll(T), "eye0": eye0, "at0": at0, "roll0": roll(T - 1 / 60), "fov": W.fov + (0 if W.calm else min(9., v * .42)) - 1.2 * beat,
                "light": {"top": tuple(light["top"]), "hor": tuple(light["hor"]), "low": tuple(light["low"]), "sunc": tuple(light["sunc"]), "sund": tuple(light["sund"]), "disc": (light["disc"][0], light["disc"][1] * (.45 if W.calm else 1.), *light["disc"][2:]), "sk": tuple(light["sk"]), "amb": tuple(light["amb"]), "gnd": tuple(light["gnd"]), "fog": (*map(float, light["fog"]), float(here["y"])), "sea": sea},
                "shapes": shapes, "ball": tuple(map(float, ball)), "ember": (3.4, 1.35, .35) if not W.calm else (1.6, 1.35, .95), "words": words, "free": free, "freez": float(st["c"][2]) + .3, "lines": [(self.line, np.eye(4), s, -1., 0.), *lines], "bits": bits, "sparks": sparks, "thread": tuple(map(float, self.pal["thread"] if not W.calm else linear("#ffdf9e"))),
                "still": float(W.calm), "calm": W.calm, "lamps": lamps, "beat": beat, "surf": surf, "water": water or (1., 0., 0.), "mirror": here["y"] if water else None, "dust": dust,
                "spark": tip, "sparksize": .40 * (1 - .75 * ez((T - W.h1 + .5) / .8)) * (1 + .25 * beat + .10 * math.sin(T * 23)) if not W.calm else .42, "sparkink": (1., .55, .22) if not W.calm else (1., .82, .5), "dim": .52 if W.calm else .66 - .26 * ending, "focus": float(W._focus(cl(T, W.t0, W.t1))), "open": .55 if not W.calm else .42,
                "drag": 1., "fade": fade, "expo": float(light["expo"]), "warm": float(light["warm"]), "flash": 1.7 * sum(math.exp(-(T - t) * 10) for t in self.flashes if T >= t) + .10 * beat + (.5 * math.exp(-((k - .30) / .12) ** 2) if new is not None and not W.calm else 0.)}

    def picture(self, T): return self.g.picture(self.state(T))
    def close(self): self.g.close()


# --- what the renderer and the checks ask of a scene -----------------------------------------------------------------------

_films = {}


def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    w, h = (int(round(v * unit)) // 2 * 2 for v in size)
    key = hashlib.sha1(json.dumps([L, w, h], sort_keys=True, ensure_ascii=False).encode()).hexdigest(), id(getattr(image, "__self__", image)) if assets(L) else None
    if key not in _films:
        while _films:
            _films.popitem()[1].close()
        _films[key] = Film(L, w, h, size, image)
    F = _films[key]
    F.hidden = frozenset() if words is True else frozenset(range(len(L["words"]))) if words is False else frozenset(words)
    with F.g.c:
        px = F.picture(t)
    h, w = (int(round(v * unit)) for v in size[::-1])
    return px if px.shape[:2] == (h, w) else np.pad(px, ((0, max(0, h - len(px))), (0, max(0, w - px.shape[1])), (0, 0)), "edge")


def last_picture(L, size, unit=1.0, who=None, image=None, words=True):
    return frame(L, max(0., L["end"] - L["start"] - 1 / 30), size, unit, None, image, words)


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)
def moving(q): return True


def _stop_of(L, q, size):
    i = next(i for i, w in enumerate(L["words"]) if w is q or w == q)
    W = way(L, tuple(size))
    return W, next(s for s in W.stops if i in s["ids"]), i


def at_rest(L, q):
    """The second at which a word stands and can be read."""
    W, s, _ = _stop_of(L, q, (1080, 1920))
    return round(max(q["t"] + .24, min(s["b"] + .30, s["leave"] - .03, W.end - .6)), 2)


def on_screen(L, q, size):
    """The word's place on the picture at that second."""
    from .gl import look, persp
    W, s, i = _stop_of(L, q, size)
    T = at_rest(L, q)
    e, a = W.eye(T)
    PV = persp(W.fov, size[0] / size[1], .08, 220.) @ look(e, a, (0, 1, 0))
    x, y, z = s["at"][s["ids"].index(i)]
    b = ink(q["text"], font_of(L, q))[3]
    M = PV @ _to(*s["c"]) @ _turn(s["yaw"]) @ _to(x, y, 0) @ np.diag([z, z, z, 1.])
    p = np.array([M @ [u, v, DEEP / 2, 1.] for u in (b[0], b[2]) for v in (b[1], b[3])])
    p = p[:, :2] / p[:, 3:]
    box = [float((p[:, 0].min() * .5 + .5) * size[0]), float((.5 - p[:, 1].max() * .5) * size[1]), float((p[:, 0].max() * .5 + .5) * size[0]), float((.5 - p[:, 1].min() * .5) * size[1])]
    return box, box


def word_at(L, q, t, size):
    S, b = B.stage(*size), on_screen(L, q, size)[0]
    return [(v - size[i % 2] / 2) / S["zoom"] + (S["lift"] if i % 2 else 0) for i, v in enumerate(b)]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    if not L.get("places"):
        return [*out, "needs places, a list of {\"place\", \"start\"}"]
    before = -1.
    for i, q in enumerate(L["places"]):
        if q.get("place") not in P.PLACES:
            out.append(f"places.{i}: unknown place '{q.get('place')}' (use {', '.join(P.PLACES)})")
        if not isinstance(q.get("start"), (int, float)) or q["start"] <= before or (i == 0 and q["start"] != 0):
            out.append(f"places.{i} ({q.get('place')}): start {q.get('start')} is not in order; the first place starts at 0")
        else:
            before = q["start"]
    if not L["words"]:
        out.append("needs words: the camera flies from one group of words to the next")
    for i, q in enumerate(L["words"]):
        if miss := [a for a in ("text", "t") if a not in q]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(q["text"]).strip():
            out.append(f"words.{i} is empty; use 'mfs set P {L['id']} words' with a shorter list to take a word out")
        elif q.get("stuff", "gold") not in STUFF:
            out.append(f"words.{i}: unknown stuff '{q['stuff']}' (use {', '.join(STUFF)})")
        elif q.get("enter", "pop") not in ENTER:
            out.append(f"words.{i}: unknown enter '{q['enter']}' (use {', '.join(ENTER)})")
        elif q.get("act") and q["act"] not in X.ACTS:
            out.append(f"words.{i}: unknown act '{q['act']}' (use {', '.join(X.ACTS)})")
    if L.get("calm") and (L.get("hook") or L.get("signs") or any(q.get("act") for q in L["words"])):
        out.append("a calm film (the Quran) has no hook, no acts and no signs")
    for i, q in enumerate(L.get("signs", [])):
        if q.get("form") not in (*X.SIGNS, "mark"):
            out.append(f"signs.{i}: unknown form '{q.get('form')}' (use {', '.join(X.SIGNS)}, or mark with an asset)")
        elif miss := [a for a in ("group", "t", "d", *(("asset",) if q["form"] == "mark" else ())) if a not in q]:
            out.append(f"signs.{i} ({q['form']}) has no {', '.join(miss)}")
        elif q["d"] <= 0 or q["group"] not in groups(L):
            out.append(f"signs.{i} ({q['form']}): needs a d above 0 and a group that has words")
    out += [f"more than {MOST} words stand together in group {g}" for g, ids in groups(L).items() if len(ids) > MOST]
    return out


def assets(L): return [q["asset"] for q in L.get("signs", []) if q.get("asset")]
