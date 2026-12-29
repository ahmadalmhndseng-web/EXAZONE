"""The places of the drawn tale (style 27). A figure stands on y = 0; the ground is in front of it, the sky reaches to y = -1800. Every place is a few sheets of paper, one behind the other.

A place: ([(how near the sheet is, 0 to 1, how it is painted)], its Arabic name, the words that bring it up). The part above y = -950 stays calm: words stand there.
"""
import math

import numpy as np

from .tale_kit import arch, blob, bow, dark, light, mix, oval, poly, rect
from .tale_things import CREAM, INK, THINGS

X0, X1, TOP, FOOT = -1350, 1350, -1850, 460
WIDE = X1 - X0


def _rng(n): return np.random.default_rng(n)
def _all(p, c, turn=8): p.fill(rect(X0 - 40, TOP - 40, WIDE + 80, FOOT - TOP + 80), c, turn, 1, 0, .8, 2.4, .5)
def _ground(p, y, c, wave=16, turn=0, rim=True):
    q = blob((X0 - 90, FOOT + 90), (X0 - 90, y), *[(x, y + wave * math.sin(x * .0071 + y)) for x in range(X0, X1 + 1, 150)], (X1 + 90, y), (X1 + 90, FOOT + 90))
    p.fill(q, c, turn, 2, .7, 1, 1.8)
    if rim:
        p.line(bow(*[(x, y + wave * math.sin(x * .0071 + y)) for x in range(X0, X1 + 1, 150)]), dark(c, .35), 7, .6)


def _thing(p, name, x, y, k, m, a, turn=0.):
    with p.at(x, y, k, turn):
        THINGS[name][0](p, m, a)


def _cloud(p, x, y, k, c=CREAM):
    with p.at(x, y, k):
        b = blob((-140, 40), (-126, -26), (-76, -42), (-44, -94), (30, -96), (62, -46), (118, -40), (142, 26), (108, 66), (0, 70), (-100, 72))
        p.fill(b, c, 0, 1.6, .4)


def _grass(p, y, c, n=60, seed=3):
    r = _rng(seed)
    for _ in range(n):
        x, h, d = r.uniform(X0, X1), r.uniform(26, 58), r.uniform(-16, 16)
        z = y + r.uniform(0, 260)
        p.line(bow((x, z), (x + d * .4, z - h * .6), (x + d, z - h)), c, 7, .8)


def _flowers(p, y0, y1, colours, n=16, seed=5):
    r = _rng(seed)
    for i in range(n):
        x, y, c = r.uniform(X0, X1), r.uniform(y0, y1), colours[i % len(colours)]
        for j in range(5):
            p.fill(oval(x + 13 * math.cos(j * 1.257), y + 13 * math.sin(j * 1.257), 11), c, 0, .6, 0)
        p.flat(oval(x, y, 7), "#ffd84a")


def _window(p, x, y, w, h, sky, frame, city=None):
    p.fill(rect(x - 16, y - 16, w + 32, h + 32, 10), frame, 90)
    p.fill(rect(x, y, w, h, 4), sky, 30)
    with p.inside(rect(x, y, w, h, 4)):
        if city:
            city(p, x, y, w, h)
    p.fill(rect(x + w / 2 - 8, y, 16, h), frame, 90); p.fill(rect(x, y + h / 2 - 8, w, 16), frame, 0)
    p.fill(rect(x - 34, y + h + 12, w + 68, 26, 8), light(frame, .2), 0)


def _dome(p, x, y, w, c):
    p.fill(blob((x - w * .5, y), (x - w * .56, y - w * .30), (x - w * .30, y - w * .62), (x, y - w * .92), (x + w * .30, y - w * .62), (x + w * .56, y - w * .30), (x + w * .5, y)), c, 60)
    p.line(bow((x, y - w * .9), (x, y - w * 1.12)), c, 9)


def _minaret(p, x, y, h, c):
    p.fill(poly((x - 21, y), (x - 15, y - h), (x + 15, y - h), (x + 21, y)), c, 90); p.fill(rect(x - 27, y - h * .74, 54, 20, 5), light(c, .2), 0); _dome(p, x, y - h, 44, c)


# --- places --------------------------------------------------------------------------------------------------------------

def day(m, a):
    def sky(p):
        _all(p, "#a9d8e6"); p.rub(rect(X0, -820, WIDE, 760), "#ffe3ad", .55, 60, 0)
        p.flat(oval(330, -900, 190), "#ffe27a", .35, 40); p.fill(oval(330, -900, 118), "#ffcf4a", 30)
        for x, y, k in ((-420, -1010, 1.25), (-900, -1300, 1.5), (470, -1650, 1.3), (900, -1240, 1.4), (760, -820, .9), (-1150, -800, 1.1)):
            _cloud(p, x, y, k)
    def far(p):
        _ground(p, -430, "#8cc3a0", 60); _ground(p, -290, "#6fb07e", 44)
        for x, k in ((-880, 1.), (-560, .7), (560, .8), (860, 1.15), (1150, .9)):
            p.fill(rect(x - 12, -420, 24, 130 * k), "#8a5a3a", 90); p.fill(oval(x, -470 - 30 * k, 92 * k, 112 * k), "#4f9a63", 40, 2)
    def near(p):
        _ground(p, -110, "#9ccb5c", 14); _grass(p, -40, "#6aa23f"); _flowers(p, 60, 330, (a, CREAM, m))
    return [(.12, sky), (.45, far), (1., near)]


def night(m, a):
    def sky(p):
        _all(p, "#1c2350", 0); p.rub(rect(X0, -760, WIDE, 700), "#5a4b8f", .55, 60, 0)
        r = _rng(8)
        for i in range(70):
            x, y, k = r.uniform(X0, X1), r.uniform(TOP, -420), r.uniform(3, 8)
            p.flat(oval(x, y, k), "#fff1c2", r.uniform(.5, 1))
        p.flat(oval(-330, -900, 180), "#ffe9b0", .28, 40)
        with p.outside(oval(-280, -930, 100)):
            p.fill(oval(-330, -900, 112), "#ffe9b0", 30)
    def far(p):
        _ground(p, -420, "#2d3a72", 60)
        for x, w, h in ((-1100, 170, 260), (-860, 130, 340), (-600, 190, 220), (-410, 120, 330), (400, 150, 300), (590, 180, 230), (820, 140, 360), (1120, 180, 250)):
            p.fill(rect(x - w / 2, -250 - h, w, h + 60, 6), "#232c5e", 90)
            for i in range(4):
                p.fill(rect(x - w * .28 + (i % 2) * w * .34, -210 - h + 90 * (i // 2) + 20, 34, 44, 5), "#ffd66b", 0, 1, 0)
    def near(p): _ground(p, -110, "#33427f", 14); _grass(p, -40, "#5a6bb0")
    return [(.12, sky), (.45, far), (1., near)]


def room(m, a):
    wall = light(mix(m, "#ffd9a8", .72), .35)
    def back(p):
        _all(p, wall, 90)
        for i in range(-9, 10):
            p.fill(rect(i * 150 - 34, TOP, 68, FOOT - TOP), light(wall, .30), 90, 1, 0, .5)
        _window(p, 250, -900, 330, 430, "#a9d8e6", CREAM, lambda p, x, y, w, h: (_cloud(p, x + 210, y + 130, .8), p.fill(oval(x + 80, y + 440, 200, 130), "#6fb07e", 0)))
        for s in (0, 1):
            x = 190 + 390 * s
            p.fill(blob((x - 20, -950), (x + 76, -950), (x + 66 - 30 * s, -700), (x + 84 - 60 * s, -440), (x - 30 + 20 * s, -440)), a, 90)
        p.line(bow((150, -956), (700, -956)), "#8a5a3a", 14)
        p.fill(rect(-620, -880, 250, 200, 6), "#8a5a3a", 0); p.fill(rect(-598, -858, 206, 156), CREAM, 0); _thing(p, "heart", -495, -780, .36, m, a)
        p.fill(rect(-1180, -860, 300, 380, 6), "#8a5a3a", 0); p.fill(rect(-1158, -838, 256, 336), "#a9d8e6", 0); _thing(p, "palm", -1030, -660, .8, m, a)
    def floor(p):
        p.fill(rect(X0, -210, WIDE, 46), light(CREAM, .2), 0); p.fill(rect(X0, -166, WIDE, 700), "#c98a55", 0, 1, .5, 1, 1.6)
        for y in (-90, 10, 130, 280):
            p.line(bow((X0, y), (X1, y + 6)), "#8f5a33", 6, .55)
        p.fill(oval(0, 40, 520, 96), m, 0, 2); p.line(oval(0, 40, 460, 78), light(m, .5), 11, .8)
        p.line(bow((-770, -120), (-770, -700)), "#5d4037", 15); p.flat(oval(-770, -690, 210), "#ffe27a", .30, 46); p.fill(poly((-840, -830), (-700, -830), (-650, -680), (-890, -680)), a, 90)
        p.fill(poly((700, -90), (860, -90), (834, 40), (726, 40)), "#c4652a", 0)
        for d in (-1, -.5, 0, .5, 1):
            p.fill(blob((780, -90), (780 + d * 90 - 20, -240), (780 + d * 150, -370 + abs(d) * 90), (780 + d * 100 + 20, -210)), "#4f9a63", 90)
    return [(.3, back), (1., floor)]


def clinic(m, a):
    wall, tile = light(m, .74), light(m, .5)
    def back(p):
        _all(p, wall, 90)
        p.fill(rect(X0, -640, WIDE, 480), tile, 0)
        for x in range(X0, X1, 120):
            p.line(bow((x, -640), (x, -170)), light(tile, .55), 6, .8)
        for y in (-520, -400, -280):
            p.line(bow((X0, y), (X1, y)), light(tile, .55), 6, .8)
        p.fill(rect(X0, -660, WIDE, 26), m, 0)
        p.fill(rect(-560, -930, 236, 236, 26), CREAM, 0); _thing(p, "tooth", -442, -812, .56, m, a)
        p.fill(rect(-1000, -930, 290, 210, 14), CREAM, 0); p.fill(rect(-873, -900, 36, 150, 6), a, 90); p.fill(rect(-930, -843, 150, 36, 6), a, 0)
        _window(p, 330, -960, 300, 330, "#cfeaf2", CREAM); _window(p, -1160, -960, 300, 330, "#cfeaf2", CREAM)
    def mid(p):
        p.fill(rect(X0, -170, WIDE, 700), light(mix(m, "#d9d2c4", .8), .3), 0, 1, .4, 1, 1.6)
        for i in range(-10, 11):
            p.line(bow((i * 150, -166), (i * 270, FOOT)), dark(CREAM, .22), 5, .5)
        # cupboard
        p.fill(rect(-850, -430, 420, 330, 14), CREAM, 90); p.fill(rect(-870, -456, 460, 34, 10), m, 0)
        for x in (-830, -630):
            p.line(rect(x, -400, 180, 270, 8), dark(CREAM, .35), 5, .7); p.flat(oval(x + (156 if x < -700 else 24), -262, 9), a)
        for x, k in ((-770, "medicine"), (-650, "cup"), (-500, "brush")):
            _thing(p, k, x, -520, .42, m, a)
        # lamp over the chair
        p.line(bow((980, -160), (980, -700), (760, -800), (640, -760)), "#8a90a6", 15); p.fill(blob((560, -790), (680, -830), (706, -742), (586, -704)), CREAM, 20); p.flat(oval(600, -650, 130), "#ffe9a8", .35, 40)
        p.fill(blob((640, -420), (760, -470), (850, -260), (1010, -230), (1020, -170), (780, -180)), m, 40); p.fill(rect(820, -180, 70, 130, 8), "#8a90a6", 0); p.fill(rect(740, -60, 230, 30, 12), "#6f768e", 0)
    return [(.35, back), (.85, mid)]


def street(m, a):
    def sky(p):
        _all(p, "#f7cf9b"); p.rub(rect(X0, TOP, WIDE, 700), "#8ec9d8", .8, 80, 0)
        p.fill(oval(-300, -760, 100), "#fff0b8", 0)
        for x, y, k in ((420, -1080, 1.2), (-700, -1240, 1.5), (980, -1330, 1.4)):
            _cloud(p, x, y, k, "#fff3e0")
        c = "#c9907c"
        for x, w in ((60, 150), (-1000, 170), (1040, 160)):
            _dome(p, x, -560, w, "#5fa9a3"); p.fill(rect(x - w * .6, -565, w * 1.2, 300), c, 90); _minaret(p, x + w * .95, -300, 480, c)
        p.fill(rect(X0, -470, WIDE, 330), c, 90)
    def houses(p):
        for i, (x, w, h, c) in enumerate(((-1040, 330, 760, "#e3b679"), (-690, 350, 620, "#d99a6c"), (-395, 250, 700, "#ecc890"), (385, 260, 660, "#e3b679"), (685, 330, 760, "#d99a6c"), (1025, 340, 640, "#ecc890"))):
            p.fill(rect(x - w / 2, -110 - h, w, h + 30, 4), c, 90, 1.6); p.fill(rect(x - w / 2 - 12, -126 - h, w + 24, 30, 6), dark(c, .2), 0)
            for r in range(3):
                for k in range(int(w // 60)):
                    p.line(bow((x - w / 2 + 20 + 60 * k + 24 * (r % 2), -210 - 170 * r), (x - w / 2 + 52 + 60 * k + 24 * (r % 2), -210 - 170 * r)), dark(c, .25), 5, .4)
            # a bay of carved wood
            y, bw = -110 - h * .62, w * .62
            p.fill(rect(x - bw / 2, y - 150, bw, 190, 6), "#7a4a2c", 90); p.fill(poly((x - bw / 2, y + 40), (x + bw / 2, y + 40), (x + bw / 2 - 26, y + 76), (x - bw / 2 + 26, y + 76)), "#5f3821", 0)
            for k in range(3):
                q = arch(x - bw / 2 + 12 + k * (bw - 16) / 3, y - 124, (bw - 16) / 3 - 12, 136)
                p.fill(q, "#ffd98a" if (i + k) % 2 else "#8fc7c4", 0, 1, .5); p.line(bow((x - bw / 2 + 12 + k * (bw - 16) / 3, y - 40), (x - bw / 2 + k * (bw - 16) / 3 + (bw - 16) / 3, y - 40)), "#5f3821", 5)
            q = arch(x - 52, -290, 104, 190)
            p.fill(q, (m, a, "#3f6f8a")[i % 3], 90); p.line(q, INK, 5, .7)
        for x in (-860, 850):
            _thing(p, "palm", x, -500, 2.5, m, a)
    def road(p):
        _ground(p, -112, "#cfa27a", 6); _ground(p, 70, "#a98672", 8)
        r = _rng(4)
        for _ in range(26):
            x, y = r.uniform(X0, X1), r.uniform(-70, 40)
            p.line(bow((x, y), (x + r.uniform(30, 70), y + 3)), "#a37a55", 6, .5)
    return [(.15, sky), (.6, houses), (1., road)]


def shop(m, a):
    wall = light(mix(a, "#ffe0b0", .7), .3)
    def back(p):
        _all(p, wall, 90)
        kinds = ["bag", "perfume", "box", "cup", "gift", "book", "medicine", "dress", "camera", "phone", "ball", "cake"]
        for r, y in enumerate((-760, -520, -290)):
            p.fill(rect(X0, y, WIDE, 26), "#9c6238", 0)
            for i in range(17):
                _thing(p, kinds[(i * 5 + r * 3) % len(kinds)], X0 + 80 + 160 * i, y - 64, .42, m if (i + r) % 2 else a, a if (i + r) % 2 else m)
        n = 18
        for i in range(n):
            x = X0 + i * WIDE / n
            p.fill(blob((x, -1000), (x + WIDE / n, -1000), (x + WIDE / n, -900), (x + WIDE / n / 2, -868), (x, -900)), m if i % 2 else CREAM, 90)
        p.fill(rect(X0, -1040, WIDE, 46), dark(m, .2), 0)
    def front(p):
        p.fill(rect(X0, -170, WIDE, 700), "#d8ab7c", 0, 1, .4, 1, 1.6)
        for y in range(-150, 420, 110):
            p.line(bow((X0, y), (X1, y)), "#a97c50", 6, .5)
    return [(.4, back), (1., front)]


def kitchen(m, a):
    wall = light(mix("#ffc88a", m, .15), .35)
    def back(p):
        _all(p, wall, 90)
        for i, x in enumerate(range(X0, X1, 110)):
            for j, y in enumerate(range(-700, -330, 110)):
                p.fill(rect(x + 4, y + 4, 102, 102, 8), CREAM if (i + j) % 2 else light(m, .55), 0, 1, .4, .6)
        p.line(bow((-900, -930), (900, -930)), "#6d5b4b", 12)
        for i, x in enumerate((-700, -520, -330, 380, 560, 760)):
            p.line(bow((x, -930), (x, -850)), "#6d5b4b", 8); p.fill(oval(x, -800, 62 + 9 * (i % 3), 58), (a, "#5d6780", "#c4652a")[i % 3], 40); p.line(oval(x, -800, 62 + 9 * (i % 3), 58), INK, 5, .7)
    def desk(p):
        p.fill(rect(X0, -170, WIDE, 700), "#c98a55", 0, 1, .5, 1, 1.6)
        for x in (-760, 760):
            p.fill(rect(x - 330, -350, 660, 280, 12), dark(CREAM, .05), 90); p.fill(rect(x - 350, -384, 700, 44, 10), "#9c6238", 0)
            for k in (-1, 1):
                p.line(rect(x + 160 * k - 140, -316, 280, 220, 10), dark(CREAM, .35), 5, .7)
        p.fill(blob((-700, -390), (-710, -520), (-440, -520), (-450, -390)), m, 0); p.fill(rect(-730, -548, 320, 34, 14), dark(m, .2), 0); p.flat(oval(-570, -566, 18), INK)
        for x in (-630, -570, -500):
            p.line(bow((x, -590), (x + 26, -640), (x - 10, -690), (x + 18, -750)), "#ffffff", 13, .6)
        _thing(p, "plate", 590, -440, .8, m, a)
    return [(.35, back), (.9, desk)]


def school(m, a):
    def sky(p):
        _all(p, "#bfe0e6"); p.rub(rect(X0, -700, WIDE, 500), "#fff0c4", .6, 60, 0)
        for x, y, k in ((-380, -1120, 1.3), (520, -1290, 1.5), (-960, -1400, 1.4), (1010, -1060, 1.1)):
            _cloud(p, x, y, k)
        p.fill(oval(380, -950, 96), "#ffcf4a", 0)
    def house(p):
        c = "#eac58c"
        p.fill(rect(-820, -700, 1640, 580, 4), c, 90); p.fill(rect(-840, -730, 1680, 44, 6), dark(c, .2), 0); p.fill(poly((-260, -720), (0, -880), (260, -720)), m, 0); p.fill(oval(0, -778, 40), CREAM, 0); p.line(bow((0, -800), (0, -778), (16, -768)), INK, 7)
        for i, x in enumerate(range(-760, 761, 190)):
            if abs(x) < 60:
                continue
            p.fill(arch(x - 58, -620, 116, 190), "#8fc7d4", 90); p.fill(arch(x - 58, -360, 116, 240), dark(c, .35), 90)
        q = arch(-105, -480, 210, 360)
        p.fill(q, a, 90); p.line(q, INK, 6, .7); p.line(bow((0, -470), (0, -124)), INK, 6, .7)
        for x in (-960, 960):
            _thing(p, "palm", x, -420, 2.2, m, a)
    def yard(p): _ground(p, -130, "#d9c08f", 5); _ground(p, 90, "#8fbf62", 14); _grass(p, 130, "#64993f", 50); _flowers(p, 170, 380, (a, CREAM), 14)
    return [(.15, sky), (.6, house), (1., yard)]


def river(m, a):
    def sky(p):
        _all(p, "#f8b98a"); p.rub(rect(X0, TOP, WIDE, 720), "#7fb6cf", .8, 80, 0); p.flat(oval(220, -640, 210), "#ffe9a8", .4, 46); p.fill(oval(220, -640, 118), "#fff0b8", 0)
        for x, y, k in ((-420, -1110, 1.3), (640, -1290, 1.4), (-980, -1350, 1.5)):
            _cloud(p, x, y, k, "#ffe6cf")
        c = "#8a6a86"
        p.fill(rect(X0, -480, WIDE, 120), c, 90)
        for x, w in ((-820, 150), (-300, 120), (560, 170), (980, 130)):
            _dome(p, x, -470, w, c); _minaret(p, x + w, -470, 260, c)
    def water(p):
        p.fill(rect(X0, -380, WIDE, 320), "#3f8fa8", 0, 1, .4, 1.4, 1.8)
        r = _rng(6)
        for _ in range(34):
            x, y = r.uniform(X0, X1), r.uniform(-360, -110)
            p.line(bow((x, y), (x + 40, y - 7), (x + 90, y)), "#ffe2b0" if abs(x - 220) < 180 else "#a5d3dc", 6, .7)
        for x, k in ((-520, 1.), (760, .75)):
            p.fill(blob((x - 120 * k, -250), (x + 120 * k, -250), (x + 84 * k, -190), (x - 84 * k, -190)), "#7a4a2c", 0); p.line(bow((x, -250), (x, -430 * k - 40)), "#5f3821", 9); p.fill(poly((x + 6, -256), (x + 6, -430 * k - 20), (x + 104 * k, -266)), a if k == 1. else m, 60)
    def bank(p):
        _ground(p, -100, "#c9b06a", 16); _grass(p, -50, "#7f9a45", 70)
        for x in (-700, 680, 1080):
            _thing(p, "palm", x, -420, 2.6, m, a)
    return [(.12, sky), (.5, water), (1., bank)]


def office(m, a):
    wall = light(mix(m, "#dfe6f2", .75), .3)
    def city(p, x, y, w, h):
        for i in range(6):
            p.fill(rect(x + i * w / 6, y + h * (.3 + .13 * ((i * 5) % 4)), w / 6 - 6, h), dark("#a9c8dc", .10 + .05 * (i % 3)), 90)
    def back(p):
        _all(p, wall, 90); _window(p, 260, -930, 420, 470, "#cfeaf2", CREAM, city); _window(p, -1200, -930, 380, 470, "#cfeaf2", CREAM, city)
        p.fill(rect(-650, -920, 330, 250, 10), CREAM, 0); p.line(rect(-650, -920, 330, 250, 10), "#8a90a6", 9)
        p.line(bow((-610, -720), (-540, -790), (-480, -750), (-370, -870)), a, 12)
        for i, h in enumerate((60, 100, 80, 140)):
            p.fill(rect(-610 + 62 * i, -690 - h * .5, 34, h * .5), m, 90)
    def floor(p):
        p.fill(rect(X0, -170, WIDE, 700), light("#9aa0b8", .35), 0, 1, .4, 1, 1.6)
        p.fill(rect(520, -360, 640, 36, 8), "#9c6238", 0)
        for x in (560, 1090):
            p.fill(rect(x, -326, 30, 280), "#7a4a2c", 90)
        _thing(p, "laptop", 700, -436, .7, m, a); _thing(p, "cup", 940, -416, .4, a, m)
        p.fill(poly((-900, -190), (-740, -190), (-766, -20), (-874, -20)), a, 0)
        for d in (-1, -.5, 0, .5, 1):
            p.fill(blob((-820, -190), (-820 + d * 90 - 20, -330), (-820 + d * 150, -470 + abs(d) * 90), (-820 + d * 100 + 20, -300)), "#4f9a63", 90)
    return [(.35, back), (1., floor)]


def idea(m, a):
    """Coloured paper with a few signs: for a question, a thought, the end."""
    c = light(m, .50)
    def back(p):
        _all(p, c)
        p.fill(blob((-900, -500), (-560, -940), (80, -1010), (640, -860), (900, -420), (700, 40), (0, 130), (-720, 40)), light(m, .70), 30, 3, 0, 1, 2)
        r, k = _rng(12), 0
        for x in range(-1200, 1201, 300):
            for y in (-1720, -1420, -760, -480):
                if y > -900 and abs(x) < 460 or y == -1420 and abs(x) < 640:
                    continue
                q, w = (x + r.uniform(-60, 60), y + r.uniform(-50, 50)), light(m, .82)
                k += 1
                if k % 4 == 0:
                    p.line(oval(*q, 26), w, 9, .8)
                elif k % 4 == 1:
                    p.line(bow((q[0] - 34, q[1]), (q[0] - 12, q[1] - 22), (q[0] + 10, q[1]), (q[0] + 34, q[1] - 22)), a, 10, .8)
                elif k % 4 == 2:
                    p.line(bow((q[0] - 24, q[1]), (q[0] + 24, q[1])), w, 10, .8); p.line(bow((q[0], q[1] - 24), (q[0], q[1] + 24)), w, 10, .8)
                else:
                    _thing(p, "star", *q, .22, m, a)
    def front(p): _ground(p, -100, dark(m, .16), 22)
    return [(.3, back), (1., front)]


PLACES = {
    "day": (day, "تلال بالنهار", "شمس صباح صبح نهار ربيع حديقه طبيعه مزرعه رحله سفره الجو day morning sun garden"),
    "night": (night, "ليل ونجوم", "ليل الليل مساء نجوم قمر نوم سهر حلم night moon sleep dream"),
    "room": (room, "غرفة بيت", "بيت بيتك غرفه صاله اثاث كنبه عائله عايله ام اب home room family furniture"),
    "clinic": (clinic, "عيادة", "عياده دكتور دكتوره للدكتوره طبيب طبيبه اسنان سن سنك علاج مريض وجع صحه مستشفى تبييض clinic doctor dentist hospital"),
    "street": (street, "دربونة بغداد", "شارع محله منطقه بغداد توصيل دليفري سايق سياره طريق يوصل street delivery road baghdad"),
    "shop": (shop, "محل", "محل متجر سوق تسوق منتج منتجات بضاعه ملابس عطور عرض عروض خصم سعر shop store market sale"),
    "kitchen": (kitchen, "مطبخ", "مطبخ مطعم اكل طبخ وجبه جوعان برگر قهوه كهوه كافيه غدا عشا kitchen restaurant food coffee"),
    "school": (school, "جامعة أو مدرسة", "جامعه بجامعه مدرسه كليه طلاب طالب دراسه امتحان معهد كورس university school college students"),
    "river": (river, "دجلة", "دجله نهر ماي بحر شاطئ غروب عراق بصره river sea sunset iraq"),
    "office": (office, "مكتب", "مكتب شركه شغل عمل موظف مشروع مشاريع تسويق برمجه بنك office company work business marketing"),
    "idea": (idea, "ورقة أفكار", "فكره سؤال ليش شلون شنو حل سر idea question why how"),
}
