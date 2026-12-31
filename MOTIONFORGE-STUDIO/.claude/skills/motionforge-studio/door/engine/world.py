"""The other world of style 36, drawn inside Blender: <python with bpy> world.py job.json. The same things as in the paper world, solid, shining and in the brand's colour, and all of it moves without a stop."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import D, J, K, V, Matrix, back, bpy, cl, cut, ez, lines_of, mix, photo, shoot, sun  # noqa: E402
from shapes import PLAY, THINGS, rr, smooth  # noqa: E402

sin, cos, PI = math.sin, math.cos, math.pi
C = J["colors"]
MAIN, LT, DK, PALE = C["main"], C["light"], C["dark"], D.mix(C["main"], "#ffffff", .8)
K.pal.update({"cream": "#ffffff/type:.42", "side": MAIN + "/gloss", "v": MAIN + "/gloss", "dk": DK + "/gloss", "lt": LT + "/gloss", "ink": D.mix(DK, "#000000", .5) + "/gloss", "wh": "#ffffff/gloss",
              "glow": "#ffffff/glow:7", "neon": PALE + "/glow:9", "lit": D.mix(MAIN, "#ffffff", .15) + "/glow:1.15"})
SOLID = {"a": "lt", "b": "wh", "c": "ink", "w": "wh"}
LIVE, PARTS, MARK = J["door"]["at"], J["world"], J["mark"]
BEAT = .62
beat = lambda t: math.exp(-7 * ((t - LIVE) % BEAT)) if t > LIVE - .1 else 0  # noqa: E731
STARTS = [q["start"] for q in PARTS] + ([MARK["start"]] if MARK else [])
STARTS[0] = LIVE - 9  # the first one stands there when the door opens
ENDS = [s - .26 for s in STARTS[1:]] + [1e9]
LAST = ENDS[-2] if MARK and len(ENDS) > 1 else LIVE - 9 if MARK else 1e9  # when the brand takes the middle

# ---- the room: one sweep in the brand's colour, no edge
pr = [(-9, -3)] + [(4 + 5 * sin(a * PI / 28), -3 + 5 * (1 - cos(a * PI / 28))) for a in range(15)] + [(9, 26)]
K.put(K.mesh([(x, y, z) for y, z in pr for x in (-26, 26)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)], True), D.mix(MAIN, "#000000", .12) + "/satin")


# ---- things
def phone(g):
    cut([rr(2.16, 4.3, .34)], .30, ("ink", MAIN + "/metal"), under=g, soft=.05)
    cut([rr(1.96, 4.10, .27)], .03, ("lit", "ink"), (0, -.155, 0), under=g, soft=.008)
    cut([rr(.5, .12, .06)], .02, ("ink", "ink"), (0, -.18, 1.86), under=g, soft=.004)
    pl = cut([smooth([(mix(a[0], b[0], s) * 1.2, mix(a[1], b[1], s) * 1.2) for a, b in zip(PLAY, PLAY[1:] + PLAY[:1]) for s in (.16, .84)], 2)], .26, ("wh", "lt"), (0, -.42, .55), under=g, soft=.05)
    K.move(pl, lambda t: {"at": (0, -.42 - .12 * beat(t), .55), "turn": (PI / 2, 0, .25 * sin(t * 2.4)), "size": 1.2 + .16 * beat(t)})
    cut([rr(1.5, .09, .045)], .03, ("lt", "lt"), (0, -.2, -1.55), under=g, soft=.01)
    K.move(K.ball(.12, "wh", under=g), lambda t: {"at": (mix(.62, -.55, cl((t - LIVE - .24) / max(1.5, min(ENDS[0], LIVE + 6) - LIVE))), -.24, -1.55)})
    for i, (x, w, c, z) in enumerate(((-.52, .62, "lt", -.95), (.18, .66, "wh", -.95), (.74, .32, "dk", -.95), (-.3, 1.06, "wh", -1.24), (.56, .52, "lt", -1.24))):  # what is worked on, laid piece by piece
        t0 = LIVE + .34 + .07 * i
        K.move(cut([rr(w, .21, .06)], .12, (c, c), (x, -.24, z), under=g, soft=.02),
               lambda t, x=x, z=z, t0=t0: {"at": (x, -.24 - .10 * ez((t - t0 - .1) / .3), z), "size": max(.001, back((t - t0) / .28)) if t > t0 else .001, "turn": (PI / 2, 0, 0)})


def camera(g):
    cut([rr(2.1, 1.4, .22)], .86, ("v", "dk"), under=g, soft=.07)
    cut([rr(.84, .36, .1)], .6, ("dk", "dk"), (0, 0, .84), under=g, soft=.04)
    for r, h, c, y in ((.56, .48, "ink", -.40), (.46, .22, "lt", -.84), (.36, .07, "ink", -1.04)):
        K.rod(r, h, c, (0, y, 0), (PI / 2, 0, 0), 40, g)
    K.ball(.10, "glow", (-.14, -1.12, .15), under=g)
    K.ball(.10, "lt", (.81, -.48, .48), under=g)


def clapper(g):
    cut([rr(2.1, 1.45, .1)], .17, ("ink", "dk"), (0, 0, -.2), under=g, soft=.03)
    for i in range(3):
        cut([rr(1.68 - .42 * (i == 2), .1, .04)], .03, ("lt", "lt"), (0, -.105, -.03 - .3 * i), under=g, soft=.005)
    h = K.group((1.05, 0, .6), g)
    K.move(h, lambda t: {"turn": (0, .42 * abs(cos((t - LIVE) * PI / BEAT)) ** .7, 0)})
    cut([rr(2.1, .3, .05)], .18, ("wh", "dk"), (-1.05, 0, .14), under=h, soft=.02)
    for i in range(4):
        x = -1.9 + .52 * i
        cut([[(x - .14, -.01), (x + .11, -.01), (x + .25, .28), (x, .28)]], .03, ("ink", "ink"), (0, -.10, .005), under=h, soft=.004)


def film(g):
    n, P = 60, lambda u: (3.4 * (u - .5), .62 * sin(u * 7), .34 * sin(u * 4.4 + .6))
    pts = [P(i / n) for i in range(n + 1)]
    o = K.put(K.mesh([(x, y, z + s) for x, y, z in pts for s in (-.42, .42)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], True), "dk", under=g)
    o.modifiers.new("s", "SOLIDIFY").thickness = .035
    for i in range(9):
        q = [P(mix((i + .1) / 9, (i + .9) / 9, j / 6)) for j in range(7)]
        K.put(K.mesh([(x, y - .03, z + s) for x, y, z in q for s in (-.25, .25)], [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(6)], True), ("wh", "lt", "v")[i % 3], under=g)
    for i in range(26):
        for s in (-.34, .34):
            x, y, z = P((i + .5) / 26)
            K.box(.06, .02, .07, "wh", (x, y - .03, z + s - .035), soft=0, under=g)


def thing(name, g, k):
    """A solid thing, about 2 k high round the middle of g."""
    if name in ("phone", "camera", "clapper", "film"):
        q = K.group(under=g)
        q.scale = (k / 2.15 if name == "phone" else k,) * 3
        {"phone": phone, "camera": camera, "clapper": clapper, "film": film}[name](q)
    elif name.startswith("sign:"):
        q = J["letters"][name[5:]]
        x0, y0, x1, y1 = q["box"]
        s = min(2.2 * k / (y1 - y0), 2.5 * k / (x1 - x0))
        for p in q["pieces"]:
            cut(lines_of(p, 0, 0), .34, ("wh", "v"), (-(x0 + x1) / 2 * s, 0, -(y0 + y1) / 2 * s), under=g, soft=.03, size=s)
    elif name.startswith("photo:"):
        q = J["photos"][name[6:]]
        s = 2.2 * k * min(1, 1.05 / q["wide"])
        cut(q["lines"], .10, (photo(q), "wh"), (0, 0, -s / 2), under=g, soft=.012, size=s)
    else:
        for lines, c, step in THINGS[name]:
            deep = .36 if step == 0 else .12
            cut([[(a * k, b * k) for a, b in l] for l in lines], deep * k, (SOLID[c], SOLID[c]), (0, (0 if step <= 0 else -(.18 + .05 * step)) * k + (.1 * k if step < 0 else 0), 0), under=g, soft=.03 * k if step == 0 else .012 * k)


# ---- the thing in the middle: it turns, and comes round as the next one
def turning(i, t):
    """(angle, whether it is seen) of the i-th thing of the middle."""
    a, b = STARTS[i], ENDS[i]
    if t < (a + .08 if i else -1e9) or t >= b + .34:
        return 0, 0.
    return ez((t - b) / .34) * PI / 2 - (PI / 2 * (1 - ez((t - a - .08) / .42)) if i else 0), 1.


f0, f1 = J["frames"][0] / J["fps"], J["frames"][-1] / J["fps"]
for i, q in enumerate(PARTS):
    if STARTS[i] - 1 > f1 or ENDS[i] + 1 < f0:
        continue
    g = K.group((0, 0, 2.35))
    n = len(q["rows"])
    k = 2.15 if q["thing"] == "phone" else 1.55

    def f(t, i=i, k=k):
        r, s = turning(i, t)
        sway = .21 * cos((t - LIVE - .74) * .9)
        e = ez((t - LIVE + .01) / .9)
        jump = 1 + .07 * beat(t) * (k < 2)
        return {"at": (0, 0, 2.35 + .09 * sin(t * 2.1)), "turn": (-.05 + .05 * sin(t * 1.3), .03 * sin(t * 1.7), sway + r - (1 - e) * 1.3 * (i == 0)), "size": s * jump}
    K.move(g, f)
    thing(q["thing"], g, k)

# ---- the pulse, flat in the other world: here it beats right through the room
pulse = None
if J["thread"]:
    N = 420
    pts = [(-6.2 + 12.4 * i / N, .95) for i in range(N + 1)]
    cu = bpy.data.curves.new("p", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .055, 3
    sp = cu.splines.new("POLY")
    sp.points.add(N)
    K.put(cu, "neon", (0, 0, 2.0))

    def ecg(x):
        x = (x + 20) % 3.2 - 1.6
        g = lambda c, w, h: h * math.exp(-((x - c) / w) ** 2)  # noqa: E731
        return g(-.52, .13, .16) + g(-.16, .05, -.25) + g(0, .065, 1.45) + g(.15, .06, -.55) + g(.55, .17, .28)

    def pulse(t):
        a = ez((t - LIVE + .05) / .35) * 1.25
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, a * ecg(x + 60 - (t - LIVE) * 2.6), 1)


# ---- what floats round it, and flies aside for the brand
def floats(g, at, turn, p0, s):
    def f(t):
        e, k = ez((t - LIVE + .05) / .8), ez((t - LAST) / .5)
        x, z = at[0] * (1 + .9 * (1 - e)) * (1 + .55 * k), 2.2 + (at[2] - 2.2) * (1 + .9 * (1 - e)) * (1 + .35 * k)
        return {"at": (x, at[1], z + .14 * sin(t * 1.6 + p0)), "turn": (turn[0] + .10 * sin(t * 1.2 + p0), turn[1] + .12 * sin(t * 1.5 + p0 * 2), turn[2] + .35 * sin(t * .8 + p0) + (1 - e) * 2.2), "size": s}
    K.move(g, f)


for name, (at, turn, s, p0) in zip(J["around"], (((-2.1, .9, 4.0), (.1, -.18, .5), .52, 0), ((2.0, .6, .95), (.05, .16, -.45), .56, 1.4), ((-1.8, .8, .95), (.2, -.5, .35), .56, 2.6))):
    g = K.group()
    thing(name, g, 1.)
    floats(g, at, turn, p0, s * (1.15 if name == "film" else 1))
for i, (x, y, z, r, c) in enumerate(((2.3, 1.5, 3.9, .34, "wh"), (1.95, -1.2, 3.2, .17, "lt"), (-2.35, 1.8, 3.1, .26, "lt"), (2.55, 2.2, 2.3, .2, "wh"), (-2.3, -1.2, -1.6, .15, "lt"), (1.7, -2.6, -.75, .2, "wh"))):
    floats(K.ball(r, c), (x, y, z), (0, 0, 0), i * 1.9, 1.)


# ---- words
def row(r, z, fit, size, go=None, deep=.30):
    q = J["letters"][r["text"]]
    x0, _, x1, _ = q["box"]
    size = min(size, fit / (x1 - x0))
    g = K.group((-(x0 + x1) / 2 * size, -.5, z))
    g.scale = (size,) * 3
    for p, t0 in zip(q["pieces"], r["when"]):
        px, py = p["at"]
        o = cut(lines_of(p), deep, ("cream", "side"), (px, 0, py), under=g, soft=.012)

        def f(t, t0=t0, px=px, py=py):
            a, k = (t - t0 + .05) / .24, 0 if go is None else ez((t - go + .03) / .18)
            b = max(0, a - 1) * 1.3
            return {"at": (px, -(1 - cl(a)) ** 2 * 3, py + .35 * sin(PI * cl(a))), "turn": (PI / 2 + (1 - back(a, 1.4)) * 1.3 if a < 1 else PI / 2, 0, 0),
                    "size": max(1e-3, (back(a) if a > 0 else 0) * (1 - k) * (1 + .05 * math.exp(-5 * b) * sin(14 * b)))}
        K.move(o, f)


for i, q in enumerate(PARTS):
    if STARTS[i] - 1 > f1 or ENDS[i] + 1 < f0:
        continue
    go = ENDS[i] + .14 if ENDS[i] < 1e8 else None
    for r, (z, fit, size) in zip(q["rows"], ((5.02, 3.9, 2.2), (-.80, 4.25, 1.6), (-1.95, 4.2, 1.2))):
        row(r, z, fit, size, go)

# ---- the brand
if MARK:
    i, t0 = len(PARTS), MARK["start"] + .08
    if ENDS[i - 1] - 1 < f1:
        g = K.group((0, 0, 2.55))

        def f(t):
            r, s = turning(i, t)
            u = max(0, t - t0 - .36)
            return {"at": (0, 0, 2.85 + .05 * sin(t * 2)), "turn": (0, 0, r + .10 * sin((t - t0 - .4) * 1.5) * cl((t - t0) / .42)), "size": s * (3.15 + .12 * math.exp(-6 * u) * sin(16 * u))}
        K.move(g, f)
        logo = MARK["logo"]
        if logo and logo["ground"]:  # a mark with a ground of its own is that tile
            n = K.shown({"file": logo["file"], "map": [1, 1, .5, .5]})
            cut([rr(1, 1, .2)], .16, (n, logo["ground"] + "/gloss"), under=g, soft=.025)
        else:
            face = "v" if not logo else "wh" if logo["dark"] else "ink"
            cut([rr(1, 1, .2)], .16, (face, "lt"), under=g, soft=.025)
            if logo:
                s = .66 * min(1, 1 / logo["wide"])
                for ls in logo["lines"]:
                    cut(ls, .07, (photo(logo), "v"), (0, -.11, -s / 2), under=g, soft=.004, size=s)
            else:
                h = K.group((0, -.14, 0), g)
                thing(MARK["thing"], h, .33)
        for r, (z, fit, size) in zip(MARK["rows"], ((-.30, 4.1, 1.5), (-1.45, 4.1, 1.1))):
            row(r, z, fit, size, deep=.24)

# ---- light, and a camera that rushes in out of the word, settles, breathes and leans on the brand
sun((-5, -7, 9), (0, 0, 2.5), 1100, 4)
sun((6, -5, 4), (0, 0, 2), 500, 3, D.mix(MAIN, "#ffffff", .72))
sun((0, 5, 9), (0, 0, 2.5), 900, 5)
sun((0, -6, -2), (0, 0, 2), 160, 4, D.mix(MAIN, "#ffffff", .6))
END = J["seconds"]


def view(t):
    e = 1 - (1 - cl((t - LIVE + .15) / 1.25)) ** 3
    d = mix(30, 10.4, e) - .35 * ez((t - LIVE - 1.15) / 1.2) - (.55 * ez((t - LAST - .14) / .8) + .10 * max(0, t - LAST - .94) if MARK else 0)
    x = .55 * sin((t - LIVE - 1.05) * .8) * (1 - ez((t - LAST - .14) / .7))
    return V((x, -d, 2.35 + .25 * cos((t - LIVE + .05) * .7))), V((0, 0, 2.25)), (1 - e) * .35


def eye(t, cam, co):
    e, l, r = view(t)
    co.location, co.rotation_euler = e, ((l - e).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(r, 3, "Z")).to_euler()
    cam.dof.focus_distance, cam.dof.aperture_fstop = (l - e).length - .4, 1.1


shoot(eye, pulse, world=(D.mix(MAIN, "#ffffff", .22), .5), exposure=-.55, png=False, bounces=(4, 2, 3, 1))
