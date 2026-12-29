"""The miniature sets of style 24, built inside Blender with diorama_kit. x to the right, y away from the camera, z up; a set stands on z = 0 and looks towards -y.
Every set has a way in or out through something of its own, so that one place can stand inside another."""
import math

from diorama_kit import back, cl, ez


PHONE = {"at": (1.5, -.7, .84), "size": .25}  # the small telephone on the counter of the shop; its screen is 3 × 6 of the measure of "screen"


def shop(K, o):
    """A small shop at night: three shelves and a counter. The camera leaves it backwards through its window (y = -12)."""
    K.box(5.5, .3, 9.2, "wall", (0, 1.6, -1.2), soft=0)
    for i in range(-3, 4):  # panels of the wall
        K.box(.07, .06, 9, "wall2", (i * .8, 1.43, -.2), soft=.02)
    K.box(5.5, 13.4, .2, "boards", (0, -5.1, -1.2), soft=0)
    for s in (-1, 1):
        K.box(.15, 13.4, 9.2, "wall", (s * 2.68, -5.1, -1.2), soft=0)
    K.box(5.5, 13.4, .2, "wall2", (0, -5.1, 7.8), soft=0)
    for z in (5.0, 3.62, 2.3):  # shelves
        K.box(5.2, .75, .15, "wood", (0, 1.05, z - .15), soft=.03)
        for x in (-2.2, 2.2):
            K.box(.1, .5, .3, "gold", (x, 1.15, z - .45), soft=.02)
    K.box(5.2, 1.7, .2, "wood", (0, -.25, .62), soft=.05)
    K.box(5.2, 1.4, 1.9, "counter", (0, -.15, -1.2), soft=.03)
    for i in range(-2, 3):
        K.box(.72, .08, 1.35, "counter2", (i * 1.0, -.88, -.95), soft=.05)
    for x, z, c, r, h in ((2.1, 5, "pink", .22, .5), (2.52, 5, "gold", .16, .72), (-2.45, 3.62, "pink", .2, .5), (2.4, 3.62, "teal", .24, .62), (-2.35, 2.3, "gold", .2, .62), (-1.95, 2.3, "pink", .16, .42), (2.05, 2.3, "side", .2, .5), (2.5, 2.3, "teal", .18, .7)):
        K.jar((x, 1.0, z), c, r, h)
    for x, z, w, h, c in ((-2.05, 3.62, .3, .7, "cream2"), (1.98, 3.62, .32, .44, "side")):
        K.box(w, .3, h, c, (x, 1.05, z), soft=.02)
        K.box(.05, .32, h + .01, "gold", (x, 1.04, z), soft=.004)
    K.lamp((-1.75, -.9, 6.25), 1.6, power=95)
    K.lamp((1.75, -.9, 6.25), 1.6, power=95)
    K.light("AREA", (-1.5, -8.5, 6.8), 300, "#c4bcff", 1.6, (0, 1, 2.6))
    K.light("AREA", (1.7, -9.4, 5.6), 380, "#ffd9b4", 1.6, (0, 0, 2.4))
    K.light("POINT", (0, .55, 1.6), 26, "#ffb463", .3)
    if o.get("phone", True):
        K.phone(3., 6., PHONE["at"], PHONE["size"])
    K.hero(.42, o, (-1.62, .86, 5.44), (0, 0, .2))


def street(K, o):
    """The front of the shop, wet cobbles and a sky whose moon is the coin. Its window is an opening of 3.4 × 3.6 at y = 0, z = 1.3."""
    f = "brick"
    K.box(4.2, .5, 9, f, (-3.8, .25, -.2), soft=0); K.box(1.05, .5, 9, f, (2.225, .25, -.2), soft=0)
    K.box(3.4, .5, 1.5, f, (0, .25, -.2), soft=0); K.box(3.4, .5, 3.9, f, (0, .25, 4.9), soft=0)
    K.box(8.8, .9, .4, "stone", (-1.55, .1, 8.7), soft=.06)
    for i in range(-14, 7):
        K.box(.22, .3, .22, "stone", (i * .43, -.3, 8.5), soft=.02)
    for x in (-1.78, 1.78):
        K.box(.22, .62, 3.9, "cream", (x, .16, 1.2), soft=.04)
    K.box(3.9, .8, .2, "stone", (0, 0, 1.14), soft=.04); K.box(3.78, .62, .2, "cream", (0, .16, 4.86), soft=.04)
    K.box(4.9, .9, .22, "stone", (0, -.25, 5.12), soft=.04)
    if o.get("mark"):  # the client's mark on a round sign, or a plain board
        r, n = .78, 48
        V = [(r * math.cos(2 * math.pi * i / n), 0, r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        K.put(K.mesh(V, [tuple(range(n))], uv=[(.5 + .5 * v[0] / r, .5 + .5 * v[2] / r) for v in V]), None, (-.35, -.62, 7.1)).data.materials.append(K.mats[K.picture(o["mark"])])
        K.lathe([(0, 0), (.9, 0), (.9, .12), (0, .12)], "gold", (-.35, -.44, 7.1), (-math.pi / 2, 0, 0))
        K.lathe([(.80, 0), (.9, 0), (.9, .10), (.80, .10)], "gold", (-.35, -.58, 7.1), (math.pi / 2, 0, 0))
    K.box(60, 12, .3, "cobble", (0, -6, -.5), soft=0); K.box(60, 1.6, .22, "stone", (0, -.8, -.2), soft=.05)
    # flower boxes, a street lamp
    K.box(3.2, .5, .42, "wood", (0, -.35, .72), soft=.04)
    for i in range(16):
        x = -1.5 + i * .2
        K.ball(.17, ("leaf", "leaf2")[i % 2], (x, -.4 + .1 * math.sin(i * 2.1), 1.2 + .07 * math.sin(i * 3.7)), seg=10)
        if i % 2:
            K.ball(.09, ("pink", "gold", "cream")[i % 3], (x, -.56, 1.3 + .08 * math.sin(i * 5.)), seg=8)
    K.rod(.07, 5.2, "#15131a/satin", (-3.55, -3.1, 0)); K.lathe([(.22, 0), (.12, .5), (.08, .6)], "#15131a/satin", (-3.55, -3.1, 0))
    K.lathe([(.16, 0), (.3, .55), (.3, .6), (.05, .85)], "#15131a/satin", (-3.55, -3.1, 5.2)); K.ball(.22, "#ffd9a0/glow:16", (-3.55, -3.1, 5.5), (1, 1, 1.2))
    K.light("POINT", (-3.4, -3.6, 5.3), 420, "#ffb46a", .3)
    K.light("AREA", (9, -12, 12), 1300, "#7f9dff", 4, (0, 0, 2))
    K.light("AREA", (1.5, -11, 4.5), 620, "#ffd9b8", 3, (0, -2, 1.6))
    K.light("AREA", (0, -.9, 4.7), 60, "#ffcf90", 2.4, (0, -2.6, 0))
    K.sky(70, 34, 26, 26, 4)
    K.hero(1.75, o, (9.7, 30, 15.6), (0, .35, 0), ("#ffcf73/glow:1.0", "gold"))
    for i, (x, w, h) in enumerate(((-15, 7, 9), (4.5, 4, 6), (9.5, 5, 8), (16, 7, 7), (24, 8, 10))):  # houses far away
        K.box(w, 2, h, "far", (x, 14, 0), soft=0)
        for a in range(int(w)):
            for b in range(int(h) - 2):
                if (a * 7 + b * 3 + i) % 4:
                    K.box(.34, .1, .5, "#ffb85e/glow:3", (x - w / 2 + .5 + a, 12.95, 1.2 + b), soft=0)


def gift(K, o):
    """A present on the ground, 3 wide; its lid flies open at o["opens"] and gold light comes out."""
    t0, w, h = o["opens"], 1.6, 2.0
    for x, y, sx, sy in ((0, -w, 2 * w, .1), (0, w, 2 * w, .1), (-w, 0, .1, 2 * w), (w, 0, .1, 2 * w)):
        K.box(sx + (.1 if sx > 1 else 0), sy + (.1 if sy > 1 else 0), h, "side", (x, y, 0), soft=.03)
    K.box(.5, .06, h, "ribbon", (0, -w - .06, 0), soft=.01)
    K.box(2 * w, 2 * w, .1, "#ffcf6a/satin", (0, 0, 0), soft=0)
    for s in (-1, 1):  # lined with gold
        K.box(.03, 2 * w - .1, h - .1, "#ffd98a/satin", (s * (w - .07), 0, .06), soft=0)
    K.box(2 * w - .1, .03, h - .1, "#ffd98a/satin", (0, w - .07, .06), soft=0)
    g = K.group((0, w, h))
    L = 2 * w + .3
    K.box(L, L, .1, "side", (0, -w, .3), soft=.03, under=g)
    for x, y, sx, sy in ((0, -L / 2, L, .1), (0, L / 2, L, .1), (-L / 2, 0, .1, L), (L / 2, 0, .1, L)):
        K.box(sx, sy, .42, "side", (x, y - w, -.02), soft=.03, under=g)
    K.box(.5, L + .12, .05, "ribbon", (0, -w, .37), soft=.01, under=g); K.box(L + .12, .5, .05, "ribbon", (0, -w, .36), soft=.01, under=g)
    K.box(.5, .05, .44, "ribbon", (0, -w - L / 2 - .05, -.02), soft=.01, under=g)
    for s in (-1, 1):
        K.tube([(s * .62 * (1 - math.cos(a)) * .75, -w, .42 + .42 * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]], .10, "ribbon", closed=True, under=g)
    K.move(g, lambda t: {"turn": (-2.0 * back((t - t0) / .34, 1.2) if t > t0 else .02 * math.sin(38 * t) * ez((t - t0 + .55) / .4), 0, 0), "at": (0, w, h)})
    K.light("POINT", (0, .3, 1.5), 1, "#ffc45c", .5, on=lambda t: 260 * ez((t - t0) / .2))


def studio(K, o):
    """A small photo studio, bright, with a telephone as tall as a door at x = 6: its screen (3 × 6, foot at z = .35) is the way into the next place."""
    K.box(60, 16, .2, "blush", (0, -6, -.2), soft=0)
    K.box(24, .3, 13, "coral", (-7.7, 1.9, -.2), soft=0); K.box(20, .3, 13, "coral", (17.7, 1.9, -.2), soft=0); K.box(3.7, .3, 6, "coral", (6, 1.9, 6.5), soft=0)
    n = 40  # a paper arch behind the plinths
    for r, m, y in ((3.3, "cream2", 1.55), (2.6, "sun", 1.35)):
        K.cutout([[(r * math.cos(math.pi * i / n), 2.6 + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-r, 0), (r, 0)]], .16, (m, m), (0, y, 0))
    K.lathe([(0, 0), (2.1, 0), (2.1, .5), (0, .5)], "cream", (0, -.2, 0), seg=64); K.box(3.0, 1.2, 1.35, "ink", (0, .15, .5), soft=.05); K.box(3.04, 1.24, .06, "gold", (0, .15, 1.72), soft=.01)
    # the toy camera on its three legs
    g = K.group((-1.72, -1.5, 1.62)); g.rotation_euler, g.scale = (0, 0, .5), (.85,) * 3
    for a in (.5, 2.6, 4.7):
        K.tube([(0, 0, 0), (.62 * math.cos(a), .62 * math.sin(a), -1.9)], .045, "wood", under=g)
    K.box(1.0, .5, .68, "ink", (0, 0, 0), soft=.08, under=g); K.box(1.02, .52, .22, "cream", (0, 0, .5), soft=.06, under=g); K.box(.34, .3, .16, "ink", (0, 0, .7), soft=.04, under=g)
    K.lathe([(0, 0), (.27, 0), (.27, .3), (.22, .34), (.2, .2), (0, .2)], "ink", (0, -.2, .3), (math.pi / 2, 0, 0), under=g)
    K.lathe([(0, 0), (.19, 0), (.12, .05), (0, .07)], "#4a7dff/gloss", (0, -.41, .3), (math.pi / 2, 0, 0), under=g)
    K.ball(.07, "#ffffff/glow:12", (.36, -.27, .61), under=g, seg=12)
    for x in (-3.3, 3.2):  # soft lamps
        K.rod(.05, 5, "ink", (x, .2, 0)); K.box(1.3, .16, 1.3, "#ffffff/glow:1.6", (x, 0, 4.9), (.35, 0, 0), soft=.05)
    K.phone(3., 6., (6, .9, .35), 1.)
    K.box(4.4, 1.6, .36, "side", (6, .9, 0), soft=.05)
    K.light("AREA", (-5, -8, 9), 620, "#fff0e0", 4, (1, 0, 2)); K.light("AREA", (7, -9, 8), 520, "#ffe6f2", 4, (5, 0, 3)); K.light("AREA", (2, -9, 1.2), 110, "#ffffff", 4, (2, 0, 2))
    K.hero(.7, o, (.55, .95, 4.75), (0, .3, -.1))


def screen(K, o):
    """The place behind a screen (its opening is 3 × 6 at y = 0, its foot z = 0): stairs that come down to the glass and a clock that runs. o["dark"]: when its light goes out."""
    on = (lambda t: 1 - ez((t - o["dark"]) / .3)) if o.get("dark") is not None else None
    K.box(9, .2, 9, "night", (0, 9.6, -.6), soft=0)
    for s in (-1, 1):
        K.box(.2, 9.4, 9, "night", (s * 4.4, 5., -.6), soft=0)
    K.box(9, 9.4, .2, "night", (0, 5., 8.2), soft=0); K.box(9, 9.4, .2, "night2", (0, 5., -.2), soft=0)
    for y, h in ((3.2, .0), (4.6, .8), (6.3, 1.6)):
        if h:
            K.box(8.4, 3.4, h, "step", (0, y + 1.35, 0), soft=.05); K.box(8.5, .1, .07, "gold", (0, y - .38, h - .06), soft=.01)
    g = K.group((0, 9.2, 5.35))
    K.lathe([(0, 0), (1.62, 0), (1.62, .22), (1.44, .26), (1.44, .12), (0, .12)], "gold", (0, 0, 0), (math.pi / 2, 0, 0), under=g, seg=64)
    K.lathe([(0, .13), (1.44, .13)], "#fffaf0/satin", (0, 0, 0), (math.pi / 2, 0, 0), under=g, seg=64)
    for i in range(12):
        a = math.pi * i / 6
        K.box(.07 if i % 3 else .11, .05, .16 if i % 3 else .26, "ink", (1.2 * math.sin(a), -.17, 1.2 * math.cos(a) - .08), (0, 0, 0), soft=.01, under=g)
    for L, w, k, m in ((.72, .11, .5, "ink"), (1.12, .07, 6., "side")):
        h = K.group((0, -.2, 0), g)
        K.box(w, .05, L, m, (0, 0, 0), soft=.01, under=h)
        K.move(h, lambda t, k=k: {"turn": (0, k * (t - o.get("runs", 0)), 0)})
    K.ball(.1, "gold", (0, -.24, 0), under=g, seg=14)
    for s in (-1, 1):  # tubes of light along the stairs
        K.tube([(s * 3.0, 2.4, .2), (s * 3.0, 2.4, 5.4), (s * 2.5, 2.4, 6.4), (0, 2.4, 7.2)], .05, "#b57bff/glow:7" if not o.get("dark") else "#5a3a86")
    K.light("AREA", (0, 1., 7.4), 520, "#c9a2ff", 3, (0, 5, 1.5), on); K.light("AREA", (-2.6, .8, 3.2), 260, "#ffe3c4", 2, (0, 5, 1.4), on); K.light("POINT", (2.8, 5.4, 4.4), 150, "#ff6fb0", .5, on=on); K.light("POINT", (-2.9, 6.4, 3.6), 130, "#4aa8ff", .5, on=on)
    K.hero(.36, o, (1.45, 4.75, 1.22), (0, -.3, -.2))


SETS = {"shop": shop, "street": street, "gift": gift, "studio": studio, "screen": screen}
