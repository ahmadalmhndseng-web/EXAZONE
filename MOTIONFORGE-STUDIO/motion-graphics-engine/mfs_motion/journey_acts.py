"""What makes the words of style 23 live: acts a word plays out for its meaning, signs the thread draws above it, a client's mark, and the bits that fly.

None of this is ever used with the Quran ("calm"): journey.problems says so."""
import functools
import math

import cv2
import numpy as np

from . import journey_mesh as J

ACTS = ("heavy", "stop", "beat", "grow", "shake", "spin", "run", "fly", "wave", "rain", "burn", "shine", "snap", "fall", "bloom", "break", "burst")
DUST, PETAL, DROP, SPARKLE, EMBER = 1, 2, 7, 5, 8  # kinds of bits, as the shader of the dust knows them


def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ez(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x): x = cl(x); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2


# --- acts --------------------------------------------------------------------------------------------------------------

def _rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.]], "y": [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]], "z": [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]}[axis])


def _at(x, y, z):
    m = np.eye(4); m[:3, 3] = x, y, z; return m


def about(M, x, y): return _at(x, y, 0) @ M @ _at(-x, -y, 0)


STARTS = {"heavy": -.16, "stop": -.16, "run": -.14, "fly": -.10, "burst": -.05}  # when a word is first seen, before the second it is said


def move(act, t, box, right, first=False):
    """(movement of a word, in parts of its own height, about its baseline; warp (wave, phase, lean); light that runs over it or None) t seconds after it is said.
    None while it is not there. A quarter of a second after it was said it stands where it can be read."""
    if t < STARTS.get(act, -.07):
        return None
    x0, y0, x1, y1 = box
    mx, my, w = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
    M, warp, sweep = np.eye(4), (0., 0., 0.), None
    size = lambda k, kx=1.: about(np.diag([k * kx, k, k, 1.]), mx, my)
    if act == "heavy":  # falls out of the lens and the ground feels it
        u = cl((t + .16) / .20); q = max(0., t - .04)
        d = math.exp(-q * 9) * math.cos(q * 21) if t > .04 else 0.
        M = _at(0, (1 - u ** 2) * 1.1, (1 - u ** 1.6) * 2.4) @ about(np.diag([1 + .14 * d, 1 - .30 * d, 1, 1.]), mx, y0) @ _rot("z", (1 - u) * .22 * (1 if right else -1))
    elif act == "stop":  # comes at full speed and stands
        u = cl((t + .16) / .18); q = max(0., t - .02)
        M = _at(0, 0, (1 - u) * 3.) @ about(_rot("x", .75 * math.exp(-q * 8) * math.cos(q * 17) * (t > .02)), mx, y0)
    elif act == "beat":
        p = t % .92
        M = size(back((t + .07) / .22) * (1 + .13 * math.exp(-((p - .10) / .055) ** 2) + .09 * math.exp(-((p - .30) / .07) ** 2)))
    elif act == "grow":
        M = about(np.diag([.55 + .45 * back(t / .55 + .1)] * 3 + [1.]), mx, y0)
        sweep = -.3 + 1.6 * (t - .25) / .7
    elif act == "shake":
        k = .30 + .70 * math.exp(-t * 2.2)
        M = _at(.035 * k * math.sin(t * 61), .02 * k * math.sin(t * 47 + 1), 0) @ about(_rot("z", .035 * k * math.sin(t * 53 + 2)), mx, my) @ size(back((t + .07) / .18))
    elif act == "spin":
        M = about(_rot("y", -2 * math.pi * (1 - (1 - cl((t + .07) / .75)) ** 3) * (1 if right else -1)), mx, 0) @ size(ez((t + .07) / .16))
    elif act == "run":  # shoots in from where reading begins, leans, and springs back
        u = cl((t + .14) / .20); q = max(0., t - .06); d = 1 if right else -1
        lean = .55 * (1 - u) + .42 * math.exp(-q * 9) * math.cos(q * 20) * (t > .06)
        M = _at(d * 5.5 * (1 - u) ** 1.5 - d * .10 * math.exp(-q * 9) * math.sin(q * 20), 0, 0)
        warp = (0., 0., lean * d)
    elif act == "fly":
        u = ez((t + .10) / .36)
        M = _at((1 - u) * -1.2, -(1 - u) * 1.4 + .05 * math.sin(t * 2.6) * u, (1 - u) * 1.2) @ about(_rot("z", (1 - u) * .5 + .02 * math.sin(t * 2.1)), mx, my)
        warp = (.13 * (1 - u) + .022, t * 9, 0.)
    elif act == "wave":
        M = size(back((t + .07) / .22)); warp = (.05 + .10 * math.exp(-max(t, 0) * 3), t * 5.5, 0.)
    elif act == "fall":  # one end lets go and it hangs
        q = max(0., t - .30)
        M = size(back((t + .07) / .18)) @ about(_rot("z", (-1 if right else 1) * .13 * (1 - math.exp(-q * 3.2) * math.cos(q * 9))), x1 if right else x0, y1)
    elif act == "shine":
        M = size(back((t + .07) / .22)); sweep = -.3 + 1.6 * ((t + .02) % 1.9) / .62
    elif act == "burst":  # the word that opens the film: it is there with the first picture
        q = max(0., t - .02)
        M = size(1 + .16 * math.exp(-q * 7) * math.cos(q * 15) if first else back((t + .05) / .16)); sweep = -.3 + 1.6 * (t + .10) / .5
    elif act in ("snap", "bloom", "rain", "burn", "break"):
        M = size(back((t + .07) / .18))
        if act == "snap":
            sweep = -.3 + 1.6 * (t + .03) / .4
        if act == "break" and t > .35:
            k = math.exp(-(t - .35) * 5)
            M = about(_rot("z", .03 * k * math.sin(t * 60)), mx, my) @ M
    if sweep is not None and not -.35 < sweep < 1.35:
        sweep = None
    return M, warp, sweep


BLOWS = {"heavy": (.04, 1.), "stop": (.02, .75), "burst": (0., .55), "break": (.30, .35)}  # when it lands after it is said, and how hard


def jolt(blows, T):
    """How far a landing throws the camera at second T. blows: [(second, how hard)]"""
    o = np.zeros(3)
    for t, k in blows:
        q = T - t
        if 0 <= q < .7:
            d = k * math.exp(-q * 8.5)
            o += [.07 * d * math.sin(q * 57 + 1), .17 * d * math.sin(q * 44), .05 * d * math.sin(q * 38)]
    return o


@functools.lru_cache(maxsize=256)
def grains(key, alpha_shape, n, seed):
    """Points on the ink of a word, in parts of its height."""
    from .journey import EM, ink
    a, base, mid, _ = ink(*key)
    ys, xs = np.where(a[::3, ::3] > 128)
    r = np.random.default_rng(seed)
    k = r.integers(0, len(xs), n)
    return np.stack([(xs[k] * 3 - mid) / EM, (base - ys[k] * 3) / EM, r.uniform(-.1, .1, n)], 1), r.random((n, 5))


def bits(act, t, leaving, key, box, seed):
    """[(kind, points in parts of the word, their size, how clear each is, colour name)] of what flies off a word t seconds after it is said."""
    out = []
    x0, y0, x1, y1 = box
    def thrown(t0, n, kind, colour, fast=(1.5, 4.), up=1.2, fall=4.5, last=.9, size=.10, foot=False, s=0):
        q = t - t0
        if not 0 <= q < last:
            return
        p, r = grains(key, 0, n, seed + s)
        a = r[:, 0] * 2 * math.pi
        v = np.stack([np.cos(a), .75 * np.sin(a) + up * .45, np.where(r[:, 3] < .8, -.25 - r[:, 3], .5 * r[:, 3])], 1) * (fast[0] + (fast[1] - fast[0]) * r[:, 1:2])
        if foot:  # along the ground
            p = np.stack([x0 + (x1 - x0) * r[:, 2], np.full(n, y0), r[:, 4] * .3], 1)
            v = np.stack([(r[:, 2] - .5) * 2 * fast[1], (.15 + .5 * r[:, 1]) * up, (r[:, 3] - .2) * fast[0]], 1)
        else:
            p = p - [0, 0, .22]  # most fly off behind it, so that it can be read
        k = (1 - np.exp(-q * 3.2)) / 3.2
        p = p + v * k
        p[:, 1] -= .5 * fall * q * q
        out.append((kind, p, size * (.5 + r[:, 4]) * (1 if kind != DUST else 1 + 2.5 * q), np.clip((last - q) / last * 1.6, 0, 1) * (1 if kind != DUST else .55), colour))
    def stream(n, kind, colour, v, last, size, low, s=0, swing=0.):
        """Bits that keep coming while the word stands."""
        p, r = grains(key, 0, n, seed + s)
        ph = r[:, 0] * last
        q = np.mod(t - ph, last)
        on = (t - ph > 0) & (q < last)
        if low:
            p = np.stack([p[:, 0], np.minimum(p[:, 1], y0 + (y1 - y0) * .45), p[:, 2] + .12], 1)
        p = p + np.stack([swing * np.sin(q * 5 + r[:, 1] * 6), v[0] * q + .5 * v[1] * q * q, .15 * q], 1)
        out.append((kind, p[on], (size * (.5 + r[:, 4]))[on], (np.clip(q * 8, 0, 1) * np.clip((last - q) / last * 1.8, 0, 1))[on], colour))
    if act == "burst":
        thrown(.0, 90, PETAL, "main", (3., 9.), 1.4, 5., .95, .11); thrown(.0, 70, SPARKLE, "ink", (2., 7.), 1., 2.5, .9, .20, s=1)
    elif act == "heavy":
        thrown(.04, 46, DUST, "ink", (1., 3.4), 1., -.2, .9, .34, True); thrown(.04, 34, PETAL, "main", (2., 5.), 2.2, 9., .7, .09, s=1)
    elif act == "stop":
        thrown(.02, 40, SPARKLE, "main", (2.5, 6.), .6, 2., .6, .17)
    elif act == "snap":
        thrown(.0, 30, SPARKLE, "ink", (1.5, 4.), .6, .5, .7, .20)
    elif act == "bloom":
        thrown(.02, 60, PETAL, "thread", (1.2, 3.4), 1.6, 1.4, 1.8, .13)
    elif act == "break":
        thrown(.34, 60, PETAL, "main", (1., 3.4), .8, 6., .9, .10)
    elif act == "shine":
        stream(14, SPARKLE, "ink", (.05, 0.), 1.1, .26, False)
    elif act == "grow":
        stream(18, SPARKLE, "main", (.9, .4), .9, .16, True)
    elif act == "beat":
        stream(10, 9, "thread", (.8, .3), 1.5, .20, False, swing=.10)
    elif act == "rain":
        stream(46, DROP, "drop", (0., -9.), .66, .13, True)
    elif act == "burn":
        stream(46, EMBER, "ember", (1.0, .9), 1.1, .15, False, swing=.07)
    elif act == "run" and t < .4:
        thrown(-.02, 26, SPARKLE, "thread", (1., 3.), .2, 0., .4, .14)
    elif act == "fly":
        thrown(.0, 16, PETAL, "ink", (.6, 1.6), 1., .7, 1.4, .10)
    return out


# --- signs ------------------------------------------------------------------------------------------------------------

def _arc(x, y, r, a, b, n=None, ry=None):
    n = n or max(6, int(abs(b - a) / 9))
    return [(x + r * math.cos(math.radians(q)), y + (r if ry is None else ry) * math.sin(math.radians(q))) for q in np.linspace(a, b, n)]


def _star(n, R, r, a0=90):
    p = [((R if i % 2 == 0 else r) * math.cos(math.radians(a0 + 180 / n * i)), (R if i % 2 == 0 else r) * math.sin(math.radians(a0 + 180 / n * i))) for i in range(2 * n)]
    return p + p[:1]


def _round(x0, y0, x1, y1, r):
    p = _arc(x1 - r, y1 - r, r, 90, 0, 7) + _arc(x1 - r, y0 + r, r, 0, -90, 7) + _arc(x0 + r, y0 + r, r, -90, -180, 7) + _arc(x0 + r, y1 - r, r, 180, 90, 7)
    return p + p[:1]


def _soft(p, n=10): return [tuple(q) for q in J.curve([(x, y, 0.) for x, y in p], n)[:, :2]]


HEART = [(x * .5, y * .5 + .06) for x, y, _ in J.HEART]
SIGNS = {  # every one a few strokes of the pen in a field about one high, in the order they are drawn
    "heart": [HEART[24:] + HEART[:25]],
    "star": [_star(5, .52, .22)],
    "moon": [_arc(0, 0, .5, 62, 298) + _arc(.23, 0, .44, 270, 90, 16) [1:] + _arc(0, 0, .5, 62, 63, 2)],
    "sun": [_arc(0, 0, .24, 90, 450)] + [[(.33 * math.cos(a), .33 * math.sin(a)), (.5 * math.cos(a), .5 * math.sin(a))] for a in np.arange(8) * math.pi / 4],
    "boat": [_soft([(-.75, -.16), (-.45, -.42), (0, -.48), (.45, -.42), (.75, -.12)]) + [(-.75, -.16)], [(.02, -.16), (.02, .52)] + _soft([(.02, .52), (-.30, .16), (-.55, -.06)]) + [(.02, -.06)], [(.12, .40)] + _soft([(.12, .40), (.34, .16), (.46, -.04)]) + [(.12, -.04)]],
    "bird": [_soft([(-.80, .24), (-.52, .40), (-.24, .26), (0, -.04), (.24, .26), (.52, .40), (.80, .24)]), _soft([(-.80, .24), (-.44, .22), (-.14, -.02), (0, -.22), (.14, -.02), (.44, .22), (.80, .24)])],
    "house": [[(-.62, .06), (0, .54), (.62, .06)], [(-.46, .16), (-.46, -.46), (.46, -.46), (.46, .16)], [(-.12, -.46), (-.12, -.08)] + _arc(0, -.08, .12, 180, 0, 8) + [(.12, -.46)]],
    "door": [[(-.34, -.5), (-.34, .16)] + _arc(0, .16, .34, 180, 0, 14) + [(.34, -.5), (-.34, -.5)], [(0, -.5), (0, .5)], _arc(.09, -.06, .035, 0, 360, 8), _arc(-.09, -.06, .035, 0, 360, 8)],
    "camera": [_round(-.66, -.42, .66, .28, .10), [(-.26, .28), (-.17, .46), (.17, .46), (.26, .28)], _arc(0, -.07, .25, 90, 450), _arc(0, -.07, .11, 90, 450, 14), _arc(.48, .13, .045, 0, 360, 8)],
    "play": [_arc(0, 0, .5, 90, -270), [(-.15, .24), (.27, 0), (-.15, -.24), (-.15, .24)]],
    "eye": [_soft([(-.72, 0), (-.38, .27), (0, .36), (.38, .27), (.72, 0)]) + _soft([(.72, 0), (.38, -.27), (0, -.36), (-.38, -.27), (-.72, 0)]), _arc(0, 0, .20, 90, 450), _arc(.04, .05, .06, 0, 360, 8)],
    "question": [_soft([(.26, .22), (.16, .43), (-.08, .48), (-.27, .32), (-.25, .10), (-.05, -.04), (0, -.20)]), _arc(0, -.44, .05, 90, 450, 12)],  # as Arabic writes it
    "coin": [_arc(0, 0, .5, 90, 450), _soft([(.17, .17), (.02, .25), (-.15, .15), (-.10, .02), (.10, -.04), (.16, -.16), (0, -.26), (-.17, -.17)]), [(0, .34), (0, -.34)]],
    "clock": [_arc(0, 0, .5, 90, -270), [(0, .32), (0, 0), (.22, -.12)], [(0, .42), (0, .5)], [(.42, 0), (.5, 0)], [(0, -.42), (0, -.5)], [(-.42, 0), (-.5, 0)]],
    "bulb": [_soft([(-.13, -.24), (-.18, -.08), (-.32, .08), (-.33, .28), (-.17, .47), (0, .51), (.17, .47), (.33, .28), (.32, .08), (.18, -.08), (.13, -.24)]) + [(-.13, -.24)], [(-.12, -.34), (.12, -.34)], [(-.08, -.44), (.08, -.44)], _soft([(-.05, -.22), (-.11, .12), (0, .04), (.11, .12), (.05, -.22)]), [(-.50, .22), (-.66, .24)], [(.50, .22), (.66, .24)], [(-.44, .48), (-.57, .58)], [(.44, .48), (.57, .58)]],
    "crown": [[(-.52, -.30), (-.60, .26), (-.28, .02), (0, .44), (.28, .02), (.60, .26), (.52, -.30), (-.52, -.30)], [(-.50, -.42), (.50, -.42)]],
    "tick": [_arc(0, 0, .5, 40, 380), [(-.26, .02), (-.06, -.20), (.38, .34)]],
    "arrow": [_soft([(-.66, -.42), (-.30, -.14), (-.08, -.20), (.16, .06)]) + [(.60, .46)], [(.24, .47), (.61, .47), (.61, .10)]],
    "scissors": [_arc(-.40, .26, .15, 0, 360), [(-.27, .18), (.62, -.32)], _arc(-.40, -.26, .15, 0, 360), [(-.27, -.18), (.62, .32)]],
    "palm": [_soft([(-.10, -.5), (-.02, -.2), (.04, .12)]), *[_soft([(.04, .12), (.04 + .26 * math.cos(math.radians(a)), .14 + .30 * math.sin(math.radians(a)) + .08), (.04 + .52 * math.cos(math.radians(a)), .10 + .36 * math.sin(math.radians(a)) - .06)]) for a in (-12, 32, 74, 112, 150, 192)]],
    "wave": [_soft([(-.80, .10 - .28 * k)] + [(-.80 + .2 * i, .10 - .28 * k + (.13 if i % 2 else -.05)) for i in range(1, 8)] + [(.80, .10 - .28 * k)]) for k in range(2)],
    "rose": [_soft([(.02, .26), (.10, .30), (.06, .16), (-.08, .18), (-.10, .34), (.06, .42), (.22, .30), (.18, .10), (-.02, .02), (-.22, .12), (-.26, .34), (-.10, .50), (.14, .52), (.31, .38)]), _soft([(0, .02), (.02, -.24), (-.02, -.52)]), _soft([(.01, -.22), (.18, -.12), (.32, -.18), (.18, -.28), (.01, -.24)])],
    "cloud": [_soft([(-.50, -.06), (-.66, .08), (-.52, .26), (-.32, .24), (-.18, .44), (.10, .46), (.26, .28), (.50, .30), (.64, .10), (.50, -.06)]) + [(-.50, -.06)], [(-.30, -.20), (-.38, -.44)], [(0, -.20), (-.08, -.44)], [(.30, -.20), (.22, -.44)]],
    "book": [_soft([(0, .22), (-.24, .34), (-.64, .28)]) + [(-.64, -.34)] + _soft([(-.64, -.34), (-.24, -.28), (0, -.40)]) + [(0, .22)], _soft([(0, .22), (.24, .34), (.64, .28)]) + [(.64, -.34)] + _soft([(.64, -.34), (.24, -.28), (0, -.40)]), [(-.50, .12), (-.16, .13)], [(-.50, -.06), (-.16, -.05)], [(.16, .13), (.50, .12)], [(.16, -.05), (.50, -.06)]],
    "phone": [_round(-.27, -.52, .27, .52, .09), [(-.08, .42), (.08, .42)], _arc(0, -.40, .045, 90, 450, 10), _soft([(.40, .10), (.48, .24), (.40, .38)]), _soft([(.54, .02), (.66, .24), (.54, .46)])],
    "tea": [_soft([(-.24, .30), (-.17, .06), (-.13, -.08), (-.22, -.24), (-.16, -.38)]) + _soft([(-.16, -.38), (.16, -.38), (.22, -.24), (.13, -.08), (.17, .06), (.24, .30)]) + [(-.24, .30)], [(-.42, -.46), (.42, -.46)], _soft([(-.06, .38), (-.10, .46), (-.02, .52), (-.06, .60)]), _soft([(.08, .38), (.04, .46), (.12, .52), (.08, .60)])],
}


def even(p, step=.022):
    """Points along a stroke, equally far from each other; a corner keeps its place."""
    p = np.asarray(p, float)
    out = [p[:1]]
    for a, b in zip(p, p[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    p = np.concatenate(out)
    k = np.array([1, 2, 1.]) / 4
    for _ in range(2):  # a thread has no sharp corner
        p[1:-1] = np.stack([np.convolve(p[:, i], k, "valid") for i in (0, 1)], 1)
    return p


@functools.lru_cache(maxsize=64)
def sign(name):
    """(strokes, half width, half height, middle) of a sign."""
    s = [even(q) for q in SIGNS[name]]
    a = np.concatenate(s)
    lo, hi = a.min(0), a.max(0)
    return [q - (lo + hi) / 2 for q in s], (hi - lo)[0] / 2, (hi - lo)[1] / 2


# --- a client's mark ----------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=4)
def _mark(raw, w, h):
    px = np.frombuffer(raw, np.uint8).reshape(h, w, 4)
    k = 640 / max(w, h)
    px = cv2.resize(px, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    h, w = px.shape[:2]
    rgb, a = px[..., :3].astype(int), px[..., 3].astype(int)
    n = max(2, min(h, w) // 60)
    rim = np.concatenate([q.reshape(-1, 4) for q in (px[:n], px[-n:], px[:, :n], px[:, -n:])]).astype(int)
    ground = None
    if a.min() > 250:
        c = np.median(rim[:, :3], 0)
        if (np.abs(rim[:, :3] - c).max(1) < 14).mean() > .9:
            seen = np.abs(rgb - c).max(2) > 34
            ground = tuple(int(v) for v in c) if c.min() <= 240 else None  # a sign on white is taken off it, a sign on its own colour keeps its tile
        else:
            seen = np.ones((h, w), bool); ground = "photo"
    else:
        seen = a > 128
    return px, seen, ground


def read_mark(image):
    """A logo's picture as parts of single colours: {"ratio", "tile": colour or None, "parts": [(mask, colour)]} or None when it is a photograph. Its height is one."""
    im = image if isinstance(image, np.ndarray) else image.toarray(colorType=__import__("skia").kRGBA_8888_ColorType)
    im = np.ascontiguousarray(im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]))
    px, seen, ground = _mark(im.tobytes(), im.shape[1], im.shape[0])
    if ground == "photo" or seen.sum() < 200:
        return None
    if ground is None:
        ys, xs = np.where(seen)
        px, seen = px[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5], seen[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
        seen = np.pad(seen[1:-1, 1:-1], 1)
    h, w = seen.shape
    deep = cv2.erode(seen.astype(np.uint8), np.ones((3, 3))) > 0
    v = px[..., :3][deep if deep.sum() > 200 else seen].astype(np.float32)
    v = v[:: max(1, len(v) // 20000)]
    cv2.setRNGSeed(1)
    _, lab, mid = cv2.kmeans(v, min(7, len(v)), None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    many = np.bincount(lab[:, 0], minlength=len(mid)) / len(lab)
    keep = []
    for i in np.argsort(-many):  # colours that are nearly one are one
        if many[i] > .02 and all(np.abs(mid[i] - mid[j]).max() > 40 for j in keep):
            keep.append(i)
    near = np.argmin(np.stack([np.abs(px[..., :3].astype(np.float32) - mid[i]).sum(2) for i in keep], 0), 0)
    parts = []
    for n, i in enumerate(keep):
        m = cv2.medianBlur(((near == n) & seen).astype(np.uint8) * 255, 5)
        k, lab, st, _ = cv2.connectedComponentsWithStats(m)
        for j in range(1, k):
            if st[j, 4] < 60 or min(st[j, 2], st[j, 3]) < 5:
                m[lab == j] = 0  # the soft edge between two colours is no part
        if m.any():
            parts.append((m, tuple(int(round(float(c))) for c in mid[i])))
    return {"ratio": w / h, "tile": ground, "parts": parts, "seen": seen}


def mark_strokes(mark):
    """The outlines of a mark as the pen draws them, in a field one high."""
    h, w = mark["seen"].shape
    out = []
    if mark["tile"]:
        r = mark["ratio"] / 2
        out.append(_round(-r, -.5, r, .5, .13))
    lines = []
    for m, _ in mark["parts"]:
        for c in cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
            if len(c) > 24:
                q = c[:, 0].astype(float)
                k = np.ones(7) / 7
                q = np.stack([np.convolve(np.r_[q[-3:, i], q[:, i], q[:3, i]], k, "valid") for i in (0, 1)], 1)[::3]
                lines.append(np.stack([(q[:, 0] - w / 2) / h, (h / 2 - q[:, 1]) / h], 1))
    lines.sort(key=lambda q: -len(q))
    lines = lines[:40]
    lines.sort(key=lambda q: -q[:, 1].max())
    out += [np.concatenate([q, q[:1]]) for q in lines]
    return [even(q) for q in out]


def tube(strokes, r, z=0.):
    """(points and colours for Stage.line, length of all strokes, the strokes with the length at which each point is reached)."""
    V, I, S, n, s0 = [], [], [], 0, 0.
    for q in strokes:
        p = np.c_[q, np.full(len(q), z)]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] + s0
        P, N, i = J.tube(p, r, 7)
        a = np.tile(np.arange(7) / 7, len(p))
        V.append(np.concatenate([P, N, np.stack([np.repeat(d, 7), a, a * 0], 1)], 1)); I.append(i + n)
        S.append((d, p)); n += len(P); s0 = d[-1]
    return np.concatenate(V).astype("f4"), np.concatenate(I).astype("i4"), s0, S


def pen(S, s):
    for d, p in S:
        if s <= d[-1]:
            return np.array([np.interp(s, d, p[:, i]) for i in range(3)])
    return S[-1][1][-1]
