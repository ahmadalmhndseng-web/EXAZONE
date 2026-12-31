"""The paper world of style 36, drawn inside Blender: <python with bpy> paper.py job.json. Everything is cut by hand out of paper and moved twelve times a second; only the camera glides.
The last sheet has the door in it: the letters of one word, which tear out. What lies behind stays transparent."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FPS, J, K, S, V, bpy, cl, cut, ez, lines_of, mix, photo, shoot, sun  # noqa: E402
from shapes import bar, disc, rr, THINGS  # noqa: E402

sin, cos, PI, R0 = math.sin, math.cos, math.pi, random.Random(4)
K.pal.update({k: v + "/paper" for k, v in {"back": "#dedbd8", "b1": "#c9c5c4", "b2": "#b1adaf", "b3": "#9a969b", "ink": "#262130", "wh": "#f7f4ee", "edge": "#ffffff", "mid": "#77727a", "gr": "#c9c4bd", "wall": "#cdcac9"}.items()})
INK = {"a": "mid", "b": "gr", "c": "ink", "w": "wh"}
PARTS, DOOR, STEP = J["paper"], J["door"], 7.5
X = [STEP * i for i in range(len(PARTS))]
F = (X[-1] if X else -10.5) + 10.5
LIVE = DOOR["at"]
f0, f1 = J["frames"][0], J["frames"][-1]
near = lambda i: PARTS[i]["start"] - 1.2 < f1 / FPS and (PARTS[i + 1]["start"] if i + 1 < len(PARTS) else DOOR["start"]) + 1.2 > f0 / FPS  # only what can be seen in these pictures is built


def hand(p, j=.012, step=.16):
    """Cut by hand: a line that is never quite straight."""
    o = []
    for i, a in enumerate(p):
        b = p[(i + 1) % len(p)]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(d / step))
        q = min(j, .22 * d / n)
        o += [(mix(a[0], b[0], k / n) + R0.uniform(-q, q), mix(a[1], b[1], k / n) + R0.uniform(-q, q)) for k in range(n)]
    return o


def sheet(p, m, at, turn=(0, 0, 0), under=None, holes=(), j=.012, size=1.):
    return cut([hand(p, j)] + [list(h) for h in holes], .05, (m, "edge"), at, turn, .006, under, size)


def st(t):
    return math.floor(t * 12 + 1e-6) / 12


def act(o, f, still=.5):
    seed = int(R0.random() * 99000)

    def g(t):
        u = st(t)
        q, r, w = f(u), random.Random(int(u * 12) + seed), still * .012
        if "turn" in q:
            q["turn"] = tuple(a + r.uniform(-w, w) for a in q["turn"])
        return q
    K.move(o, g)
    o.cycles.use_motion_blur = False
    return o


# ---- the theatre: sheets behind sheets
def ridge(z, h, n, x0, x1, ph):
    k = int((x1 - x0) / .25)
    return [(x0, -6)] + [(x := mix(x0, x1, i / k), z + h * sin(x * n + ph) + h * .4 * sin(x * n * 2.3 + ph * 2)) for i in range(k + 1)] + [(x1, -6)]


XR = F - 4.2
sheet([(-9, -6), (XR, -6), (XR, 16), (-9, 16)], "back", (0, 6, 0))
for y, m, z, h, n, ph in ((4.6, "gr", 5.2, .9, .55, .3), (3.4, "b1", 2.9, .8, .7, 2.), (2.2, "b2", 1.0, .55, .9, 4.4)):
    sheet(ridge(z, h, n, -9, XR, ph), m, (0, y, 0), j=.03)
for i in range(int((XR + 1) / 3.7) + 1):  # clouds
    x, z, y = -3 + 3.7 * i, 6.9 + .6 * ((i * 7) % 3), 5.2 + .3 * (i % 2)
    if x < XR - 2:
        o = sheet([(.95 * cos(a) * (1 + .18 * abs(sin(3 * a))), .36 * sin(a) * (1 + .3 * abs(sin(3 * a)))) for a in [2 * PI * k / 60 for k in range(60)]], "wh", (x, y, z))
        act(o, lambda t, x=x, y=y, z=z, i=i: {"at": (x + .05 * sin(t + i), y, z + .05 * sin(t * 1.7 + i)), "turn": (PI / 2, 0, 0)}, 1)
K.box(XR + 9, 9, .1, "b3", (XR / 2 - 4.5, 1.4, -.75), soft=0)
sheet(ridge(-.95, .16, 1.1, -9, XR - 3, 1.), "mid", (0, -2.4, 0), j=.03)

# ---- the thread: a pulse that goes flat when the first thing happens
DEAD = PARTS[0]["on"] + .04 if PARTS else 0
pulse = None
if J["thread"]:
    N, X0, X1 = 900, -8, F - 6.5
    cu = bpy.data.curves.new("p", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .045, 2
    sp = cu.splines.new("POLY")
    sp.points.add(N)
    K.put(cu, "ink", (0, .75, 2.0))

    def ecg(x):
        x = (x + 30) % 2.6 - 1.3
        g = lambda c, w, h: h * math.exp(-((x - c) / w) ** 2)  # noqa: E731
        return g(-.42, .12, .16) + g(-.14, .05, -.25) + g(0, .06, 1.3) + g(.13, .05, -.5) + g(.48, .15, .25)

    def pulse(t):
        u = st(t)
        a = (1 - cl((u - DEAD + .04) / .14)) * .95
        for i, p in enumerate(sp.points):
            x = mix(X0, X1, i / N)
            p.co = (x, 0, a * ecg(x - u * 3), 1)


# ---- words: letter by letter they fall into their place
def row(r, x, z, fit, size, y=-.9):
    q = J["letters"][r["text"]]
    x0, _, x1, _ = q["box"]
    size = min(size, fit / (x1 - x0))
    g = K.group((x - (x0 + x1) / 2 * size, y, z))
    g.scale = (size,) * 3
    for p, t0 in zip(q["pieces"], r["when"]):
        px, py = p["at"]
        o, tilt = cut(lines_of(p), .10, ("ink", "edge"), (px, 0, py), under=g, soft=.008), R0.uniform(-.07, .07)

        def f(t, t0=t0, px=px, py=py, tilt=tilt):
            a = (t - t0 + .06) / .17
            if a <= 0:
                return {"at": (px, 0, py), "turn": (PI / 2, 0, 0), "size": 1e-3}
            u = 1 - cl(a)
            return {"at": (px, -u * 1.6, py + u * 1.5), "turn": (PI / 2 - u * .9, tilt * (1 + 4 * u), 0), "size": 1. + .10 * max(0, 1 - abs(a - 1.2) / .5)}
        act(o, f)


# ---- things
def thing(name, under, k=1., at=(0, 0, 0)):
    """A thing of paper, about 2 k high round at."""
    g = K.group(at, under)
    if name.startswith("sign:"):
        q = J["letters"][name[5:]]
        x0, y0, x1, y1 = q["box"]
        s = min(2.1 * k / (y1 - y0), 2.6 * k / (x1 - x0))
        for p in q["pieces"]:
            cut(lines_of(p, 0, 0), .10, ("mid", "edge"), (-(x0 + x1) / 2 * s, 0, -(y0 + y1) / 2 * s), under=g, soft=.006, size=s)
    elif name.startswith("photo:"):
        q = J["photos"][name[6:]]
        s = 2.2 * k * min(1, 1.25 / q["wide"])
        cut(q["lines"], .05, (photo(q, True), "edge"), (0, 0, -s / 2), under=g, soft=.006, size=s)
    else:
        for lines, c, step in THINGS[name]:
            sheet([(a * k, b * k) for a, b in lines[0]], INK[c], (0, -.07 * step, 0), under=g, holes=[[(a * k, b * k) for a, b in h][::-1] for h in lines[1:]], j=.006)
    return g


def strips(x, z, t0, wide):
    """Crossed out with two strips."""
    for s, t in ((1, t0), (-1, t0 + .126)):
        g = K.group((x, -1.0 + .08 * s, z))
        sheet(rr(wide, .42, .02), "wh", (0, 0, 0), under=g, j=.014)
        act(g, lambda t_, s=s, t=t: {"at": (x + s * 3 * (1 - cl((t_ - t + .05) / .12)), -1.0 + .08 * s, z + 2 * (1 - cl((t_ - t + .05) / .12))), "turn": (0, s * .62, 0), "size": 1. if t_ > t - .05 else 1e-3})


def film_strip(x0, x1, g):
    holes, x = [], x0 + .12
    while x < x1 - .1:
        holes += [rr(.13, .13, .03, x + .02, q, 3) for q in (-.62, .62)]
        x += .29
    sheet([(x0, -.8), (x1, -.8), (x1, .8), (x0, .8)], "ink", (0, 0, 0), under=g, holes=holes, j=.004)
    n = max(1, round((x1 - x0) / 1.25))
    w = (x1 - x0) / n
    for i in range(n):
        c = x0 + w * (i + .5)
        sheet(rr(w - .16, .88, .05, c), ("wh", "gr")[i % 2], (0, -.07, 0), under=g, j=.006)
        sheet([(c - .16, -.2), (c + .2, 0), (c - .16, .2)], "mid", (0, -.13, 0), under=g, j=.004)


def rise(t, t0):
    """A thing is put on the stage: from below, a little too far, and still."""
    k = cl((t - t0) / .25)
    return 1 + 1.4 * (k - 1) ** 3 + .4 * (k - 1) ** 2 if k < 1 else 1.


for i, q in enumerate(PARTS):
    if not near(i):
        continue
    x, on, name, does, a = X[i], q["on"], q["thing"], q["does"], q["start"]
    nxt = PARTS[i + 1]["start"] if i + 1 < len(PARTS) else DOOR["start"]
    falls = does == "falls"
    n = len(q["rows"])
    # where rows stand, from the top: (height, widest, letter, how near)
    ROWS = {1: [(5.0, 4.4, 2.0, -.9)], 2: [(5.35, 4.2, 1.5, -.9), (3.98, 4.4, 1.8, -.9)], 3: [(5.55, 4.2, 1.3, -.9), (4.50, 4.3, 1.45, -.9), (3.45, 4.3, 1.35, -.9)]}
    if falls:
        ROWS = {1: [(4.2, 4.0, 2.6, -.9)], 2: [(5.45, 4.3, 1.5, -.9), (3.32, 3.9, 2.9, -.9)], 3: [(5.45, 4.3, 1.5, -.9), (3.32, 3.9, 2.9, -.9), (2.30, 4.0, 1.2, .35)]}
        if n == 3 and q["rows"][2]["words"][0][1] - .01 <= on:  # it falls on the last row: that one is the large one
            ROWS[3] = [(5.45, 4.3, 1.4, -.9), (4.25, 4.3, 1.35, -.9), (2.75, 4.0, 1.8, -.9)]
    for r, (z, fit, size, y) in zip(q["rows"], ROWS[min(n, 3)]):
        row(r, x, z, fit, size, y)
    top = 3.2 if n == 3 and not falls else 3.6                              # how high a thing may stand
    k, z = (top - .3 + .62) / 2 * (.88 if not falls else 1.), 0.
    if falls:
        k = 2.0 if name in ("phone",) else 1.55
        foot, g, deep = -.62, K.group(), .4
        own = name if name != "phone" else None
        if own:
            thing(own, g, k, (0, 0, k))
        else:  # the phone, whose play sign comes off
            sheet(rr(2.1, 4.2, .32, y=2.1), "ink", (0, 0, 0), under=g)
            sheet(rr(1.84, 3.94, .22, y=2.1), "wh", (0, -.09, 0), under=g)
            sheet(rr(.5, .12, .05, y=3.85), "ink", (0, -.16, 0), under=g, j=.003)
            sheet(rr(1.4, .10, .04, y=.62), "gr", (0, -.16, 0), under=g, j=.004)
            sheet(rr(.35, .10, .04, x=-.52, y=.62), "mid", (0, -.22, 0), under=g, j=.004)

        def fall(t, x=x, on=on, k=k, own=own, a=a, i=i):
            u, d = (t - on + .03) / .30, 0
            if u > 0:
                d = min(1, u * u) if u < 1 else 1 - .07 * abs(sin((u - 1) * 3.2)) * math.exp(-(u - 1) * 1.6)
            sh = .05 * sin(t * 17) * cl((t - a) / .3) * (1 - cl(u * 4))
            up = 1 if not i else rise(t, a - .05)
            side, low = (2.05, .50) if own is None else (k * .95, .35)
            return {"at": (x + side * d, -.1, mix(-.62, low, d) - 5 * (1 - up)), "turn": (-.12 * d, sh + (-PI / 2 + .06) * d, 0), "size": 1.}
        act(g, fall)
        if own is None:
            pg = K.group((x, -.42, 0))
            sheet([(-.42, -.52), (.55, 0), (-.42, .52)], "mid", (0, 0, 0), under=pg)

            def off(t, x=x, on=on, fall=fall):
                u = (t - on) / .34
                if u < 0:
                    b = fall(t)
                    return {"at": (x, -.42, b["at"][2] + 2.27), "turn": (0, b["turn"][1], 0), "size": 1.}
                u = min(u, 1)
                return {"at": (x - 1.75 * u, -.6 - .5 * u, 1.65 - 2.0 * u * u), "turn": (-.2 * u, 2.2 * u, 0), "size": 1.}
            act(pg, off)
        continue
    mid = -.62 + k * (1. if n == 3 else 1.06)                               # its middle
    if does == "cut":  # a strip of film and scissors
        zc = 1.9 if n < 3 else 1.6
        for s in (-1, 1):
            g = K.group((x, 0, zc))
            film_strip(*((-4, -.02) if s < 0 else (.02, 4)), g)
            act(g, lambda t, s=s, x=x, on=on: {"at": (x + s * .42 * (u := ez((t - on - .08) / .42)), 0, zc + .05 - .75 * u), "turn": (0, s * .34 * u, 0), "size": 1.})
        sc = K.group((x, -.6, 0))
        act(sc, lambda t, x=x, on=on, a=a: {"at": (x, -.6, mix(-2.6, .95, ez((t - min(a, on - .43)) / .38)) - 1.6 * ez((t - on - .34) / .3)), "turn": (0, 0, 0), "size": 1.})
        for s in (-1, 1):
            b = K.group((0, -.05 * s, 0), sc)
            sheet([(-.13, -.1), (.15, 0), (.10, 1.2), (0, 1.95), (-.12, 1.2)], "wh" if s > 0 else "gr", (0, 0, 0), under=b, j=.005)
            sheet(disc(.42, -.30 * s, -.78), "mid", (0, 0, 0), under=b, holes=[disc(.24, -.30 * s, -.78)])
            sheet([(-.13, 0), (.13, 0), (-.30 * s + .10, -.5), (-.30 * s - .14, -.5)], "mid", (0, -.02, 0), under=b)
            act(b, lambda t, s=s, on=on: {"turn": (0, s * .42 * (1 - ez((t - on + .04) / .12)) if t < on + .22 else s * .42 * ez((t - on - .22) / .15), 0)}, .2)
        sheet(disc(.09), "ink", (0, -.16, 0), under=sc, j=.002)
        continue
    if does == "pile":  # three of them come in, one for each beat of the line
        ts = q["beats"]
        for j, (t0, dx, z, a_) in enumerate(zip(ts, (-1.0, 1.0, -.1), (2.35, 1.95, .95), (.16, -.14, .05))):
            g, y = K.group(), -.15 - .28 * j
            z *= .88 if n == 3 else 1.
            if name == "clip":
                sheet(rr(2.5, 1.7, .14), "wh", (0, 0, 0), under=g)
                sheet(rr(2.2, 1.4, .08), ("b2", "mid", "ink")[j], (0, -.07, 0), under=g)
                sheet([(-.23, -.29), (.30, 0), (-.23, .29)], "wh", (0, -.14, 0), under=g)
            else:
                sheet(rr(2.2, 1.9, .14), ("b2", "wh", "gr")[j], (0, 0, 0), under=g)
                thing(name, g, .74, (0, -.09, 0))

            def f(t, t0=t0, dx=dx, y=y, z=z, a_=a_, j=j, x=x):
                u, s = 1 - (1 - cl((t - t0 + .12) / .24)) ** 3, (-1, 1, 0)[j]
                return {"at": (x + mix(dx + 5 * s, dx, u), y - .6 * sin(PI * u), mix(z - (4 if s == 0 else 1), z, u)), "turn": (0, a_ + (1 - u) * 1.6 * (s or 1), 0), "size": 1. if u > 0 else 1e-3}
            act(g, f)
        continue
    g = K.group((x, 0, mid))
    k *= .92
    thing(name, g, k)

    def f(t, x=x, on=on, a=a, mid=mid, does=does, i=i):
        up, turn, size, dx, dz = (1 if not i else rise(t, a - .05)), .04 * sin(t * 3), 1., 0, 0
        u = t - on
        if does == "crossed":
            dz, turn = .10 * max(0, sin((t - a) * 9)) * math.exp(-3 * max(0, t - a)), turn - .10 * math.exp(-9 * abs(u - .05))
        elif does == "shakes" and u > -.05:
            turn += .22 * sin(u * 26) * math.exp(-3.2 * max(0, u))
            dz = .22 * abs(sin(u * 13)) * math.exp(-4 * max(0, u))
        elif does == "shrinks":
            e = ez(u / .35)
            size, dz = mix(1., .32, e), -.62 * k * 1.0 * e
        elif does == "leaves":
            e = cl((u + .02) / .55)
            dx, dz, turn = 4.6 * e * e, .5 * sin(PI * e), turn - .5 * e
        elif u > -.04:  # stands: it nods on its word
            size = 1 + .12 * math.exp(-6 * max(0, u)) * abs(sin(u * 12 + .6))
        return {"at": (x + dx, 0, mid + dz - 5 * (1 - up)), "turn": (0, turn, 0), "size": size}
    act(g, f)
    if does == "crossed":
        strips(x, mid, on, 4.4)

# ---- the sheet with the door in it. Islands inside a letter stay with the sheet, as in a stencil
WZ, q = 1.75, J["letters"][DOOR["text"]]
x0, y0, x1, y1 = q["box"]
ws = min(4.75 / (x1 - x0), 2.4 / (y1 - y0))
wx, WZ = F - (x0 + x1) / 2 * ws, WZ - max(0, (y1 - y0) * ws - 1.9) / 2
outer = [[(a * ws, b * ws) for a, b in l] for p in q["pieces"] for l in p["lines"]]
cut([[(F - 6.4 - wx, -9), (F + 14 - wx, -9), (F + 14 - wx, 14), (F - 6.4 - wx, 14)]] + outer, .09, ("wall", "edge"), (wx, 0, WZ), soft=.006)
top = WZ + y1 * ws + .55
for r, (dz, fit, size) in zip(DOOR["rows"], [(0, 4.3, 1.9)] if len(DOOR["rows"]) == 1 else [(1.15, 4.3, 1.3), (0, 4.3, 1.5)]):
    row(r, F, max(3.7, top) + dz, fit, size, -.30)
for i, p in enumerate(q["pieces"]):
    px, py = p["at"]
    o = cut([[(a * ws, b * ws) for a, b in l] for l in lines_of(p)], .075, ("gr", "edge"), (wx + px * ws, 0, WZ + py * ws), soft=.006)

    def f(t, i=i, px=px, py=py):
        k = max(0, (t - LIVE - .05 * min(i, 4)) / .30)
        b = .02 * sin(t * 40) * cl((t - LIVE + .25) / .2) * (k == 0)
        return {"at": (wx + px * ws + (.6 - .5 * (i % 4)) * k, -.012 - 2.2 * k, WZ + py * ws + 1.0 * k - 5.5 * k * k), "turn": (PI / 2 + 2.2 * k, b + (.8 - .9 * (i % 3)) * k, 0), "size": 1.}
    act(o, f, .2)
    o.cycles.use_motion_blur = True


def door():
    """The widest place inside the letters, near the middle: (room, x, z)."""
    best = (0, F, WZ)
    for x in [x0 + (x1 - x0) * i / 110 for i in range(111)]:
        for y in [y0 + (y1 - y0) * i / 40 for i in range(41)]:
            a, b, inside = x * ws, y * ws, False
            for l in outer:
                for (p, r), (s, u) in zip(l, l[1:] + l[:1]):
                    if (r > b) != (u > b) and a < (s - p) * (b - r) / (u - r) + p:
                        inside = not inside
            if inside:
                e = min(math.hypot(mix(p, s, k / 6) - a, mix(r, u, k / 6) - b) for l in outer for (p, r), (s, u) in zip(l, l[1:] + l[:1]) for k in range(7))
                if (d := e - abs(x - (x0 + x1) / 2) * .02) > best[0]:
                    best = (d, a + wx, b + WZ)
    return best


best = door()
print("DOOR", *(round(v, 3) for v in best), flush=True)

# ---- one window on the left, long soft shadows; the camera goes from picture to picture in one breath, then through the word
key, fill = sun((-5, -6, 8), (0, 0, 2), 900, 2.2, "#fffaf2"), sun((6, -8, 3), (0, 0, 2), 260, 6, "#dfe3f2")
STOPS = [(q["start"] if i else 0, X[i]) for i, q in enumerate(PARTS)] + [(DOOR["start"] if PARTS else 0, F)]
IN = LIVE + .19


def view(t):
    x, arc = STOPS[0][1], 0
    for (_, p), (c, n) in zip(STOPS, STOPS[1:]):
        u = cl((t - c + .21) / .42)
        k = u ** 3 * (u * (6 * u - 15) + 10)
        x += (n - p) * k
        arc += sin(PI * k)
    since = t - max(a for a, _ in STOPS if a <= t + .21)
    shock = PARTS[0]["on"] + .27 if PARTS and PARTS[0]["does"] == "falls" else -9
    d = 10.4 - .21 * min(3, max(0, since)) + 1.1 * arc - .55 * math.exp(-9 * abs(t - shock))
    px, pz, lx, lz = x + .18 * sin(t * .9), 2.25 + .06 * sin(t * 1.3), x, 2.25
    k = cl((t - IN) / J["through"])
    if k > 0:
        e, m = k * k * (3 - 2 * k), ez(k * 1.7)
        d = d * (.06 / d) ** e if k < 1 else -.3
        px, pz, lx, lz = mix(px, best[1], m), mix(pz, best[2], m), mix(lx, best[1], m), mix(lz, best[2], m)
    return V((px, -d, pz)), V((lx, 1. if k > 0 else 0, lz)), x


def camera(t, cam, co):
    e, l, x = view(t)
    co.location, co.rotation_euler = e, (l - e).to_track_quat("-Z", "Y").to_euler()
    cam.dof.focus_distance, cam.dof.aperture_fstop = max(.05, -e.y), 2.2
    key.location, fill.location = (x - 5, -6, 8), (x + 6, -8, 3)


shoot(camera, pulse, world=("#d8d8e6", .42), exposure=.12, png=True, bounces=(3, 2, 1, 0), extra=(key, fill))
