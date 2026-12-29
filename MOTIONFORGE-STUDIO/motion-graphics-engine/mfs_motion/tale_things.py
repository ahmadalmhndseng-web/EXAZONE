"""The things of the drawn tale (style 27). Each is painted round (0, 0), about 300 units high, and any of them can have a face, arms and legs and speak.

A thing: (how it is painted, where its face sits: x, y and size, what it is called, the Arabic and English words that bring it up).
"""
import math

from .tale_kit import arch, blob, bow, dark, light, mix, oval, poly, rect, star, thick

INK, CREAM = "#2a2036", "#fff6e3"


def tooth(p, m, a):
    b = blob((-112, -60), (-96, -128), (-40, -142), (0, -122), (40, -142), (96, -128), (112, -60), (98, 20), (82, 96), (58, 146), (34, 128), (16, 62), (0, 40), (-16, 62), (-34, 128), (-58, 146), (-82, 96), (-98, 20))
    p.fill(b, "#fffaf0", 100, streak=.4, edge=.8)
    p.rub(blob((60, -110), (112, -60), (92, 40), (70, 120), (44, 120), (70, 20), (74, -60)), "#9fc3d6", .55, 10, inside=b)
    p.rub(oval(-62, -100, 26, 13, -30), "#ffffff", .95, 3, inside=b)
    p.line(b, INK, 7)


def phone(p, m, a):
    b = rect(-80, -150, 160, 300, 28)
    p.fill(b, "#2d2b44", 80)
    s = rect(-66, -128, 132, 252, 14)
    p.fill(s, light(m, .55), 60)
    for i, c in enumerate((a, m, CREAM)):
        p.fill(rect(-52, -20 + 44 * i, 104, 34, 10), c, 0)
    p.fill(oval(0, -78, 32), a, 40)
    p.line(b, INK, 6)


def cup(p, m, a):
    p.line(oval(112, -8, 40, 46), INK, 32); p.line(oval(112, -8, 40, 46), CREAM, 20)
    b = poly((-112, -72), (112, -72), (88, 122), (-88, 122))
    p.fill(b, CREAM, 90)
    p.fill(poly((-104, -10), (104, -10), (97, 50), (-97, 50)), m, 90)
    p.fill(oval(0, -72, 112, 26), "#6b3e26", 0)
    p.line(b, INK, 6); p.line(oval(0, -72, 112, 26), INK, 5)
    for x in (-40, 30):
        p.line(bow((x, -112), (x + 20, -134), (x - 6, -156), (x + 14, -182)), light("#8a7f98", .4), 8, .8)


def burger(p, m, a):
    top = blob((-138, -14), (-118, -96), (0, -136), (118, -96), (138, -14), (0, 2))
    p.fill(blob((-132, 62), (0, 54), (132, 62), (118, 122), (0, 134), (-118, 122)), "#e09a45", 0)
    p.fill(rect(-136, 26, 272, 44, 20), "#6d3a26", 0)
    p.fill(poly((-128, 4), (128, 4), (80, 30), (40, 62), (0, 30), (-60, 30)), "#ffc83d", 0)
    p.fill(blob((-146, 8), (-100, -14), (-50, 6), (0, -14), (50, 6), (100, -14), (146, 8), (90, 26), (30, 14), (-30, 26), (-90, 14)), "#7cb342", 0)
    p.fill(top, "#eba34e", 20)
    for x, y, t in ((-70, -74, 20), (-20, -104, -10), (36, -78, 30), (84, -62, 0), (-8, -56, 60)):
        p.flat(oval(x, y, 10, 6, t), CREAM)
    p.line(top, INK, 6)


def bag(p, m, a):
    p.line(bow((-52, -66), (-46, -140), (46, -140), (52, -66)), INK, 11)
    b = poly((-112, -72), (112, -72), (130, 144), (-130, 144))
    p.fill(b, m, 80)
    p.rub(poly((60, -72), (112, -72), (130, 144), (74, 144)), dark(m, .4), .5, 8, inside=b)
    p.fill(star(0, 40, 48), a, 20)
    p.line(b, INK, 6)


def box(p, m, a):
    l, r, t = poly((-130, -44), (0, 10), (0, 146), (-130, 86)), poly((130, -44), (0, 10), (0, 146), (130, 86)), poly((-130, -44), (0, -98), (130, -44), (0, 10))
    p.fill(l, "#d79a5a", 90); p.fill(r, "#b8773c", 90); p.fill(t, "#edbb7c", 20)
    p.fill(poly((-82, -64), (-48, -78), (82, -24), (48, -10)), a, 20)
    for q in (l, r, t):
        p.line(q, INK, 6)


def scooter(p, m, a):
    for x in (-96, 104):
        p.fill(oval(x, 100, 44), "#2d2b44", 30); p.fill(oval(x, 100, 18), CREAM, 0)
    p.fill(rect(-150, -74, 104, 96, 14), a, 20)
    p.fill(blob((-128, 34), (-40, 24), (10, 66), (44, 66), (66, -60), (96, -66), (128, 70), (86, 60), (60, 98), (-40, 100), (-116, 84)), m, 30)
    p.line(bow((72, -60), (62, -122), (30, -132)), INK, 11)
    p.fill(oval(94, -44, 17), "#ffe27a", 0)
    p.line(rect(-150, -74, 104, 96, 14), INK, 6)


def car(p, m, a):
    b = blob((-150, 60), (-146, 4), (-96, -10), (-60, -72), (50, -74), (92, -10), (146, 8), (150, 62), (0, 74))
    p.fill(b, m, 10)
    p.fill(poly((-70, -8), (-44, -56), (-4, -56), (-4, -8)), "#cfe9f2", 60); p.fill(poly((14, -8), (14, -56), (44, -56), (70, -8)), "#cfe9f2", 60)
    for x in (-86, 88):
        p.fill(oval(x, 70, 38), "#2d2b44", 0); p.fill(oval(x, 70, 15), CREAM, 0)
    p.fill(oval(136, 20, 13, 10), "#ffe27a", 0); p.line(b, INK, 6)


def house(p, m, a):
    w = rect(-110, -30, 220, 174, 4)
    p.fill(w, "#f3dcae", 90); p.fill(poly((-146, -22), (0, -146), (146, -22)), m, 20)
    p.fill(arch(-34, 44, 68, 100), a, 90)
    for x in (-86, 46):
        p.fill(rect(x, 6, 42, 42, 4), "#ffe27a", 0); p.line(rect(x, 6, 42, 42, 4), INK, 4)
    p.line(w, INK, 6); p.line(poly((-146, -22), (0, -146), (146, -22)), INK, 6); p.flat(oval(20, 96, 5), INK)


def key(p, m, a):
    k = thick(oval(-66, -40, 48), 30)
    p.fill(k, "#f2b632", 20); q = thick(bow((-28, -4), (110, 116)), 28)
    p.fill(q, "#f2b632", 40)
    for x, y in ((62, 74), (98, 106)):
        p.fill(thick(bow((x, y), (x + 28, y - 34)), 24), "#f2b632", 0)
    p.line(oval(-66, -40, 63), INK, 5); p.line(oval(-66, -40, 33), INK, 5)


def book(p, m, a):
    p.fill(poly((-150, -84), (0, -60), (150, -84), (150, 104), (0, 130), (-150, 104)), m, 90)
    for s in (-1, 1):
        q = blob((0, -62), (s * 60, -100), (s * 136, -92), (s * 136, 82), (s * 60, 78), (0, 112))
        p.fill(q, CREAM, 0, streak=.3)
        for i in range(4):
            p.line(bow((s * 24, -36 + 32 * i), (s * 70, -54 + 32 * i), (s * 116, -50 + 32 * i)), dark(CREAM, .45), 5, .7)
        p.line(q, INK, 5)


def pencil(p, m, a):
    with p.at(turn=35):
        p.fill(rect(-26, -130, 52, 200, 4), "#ffc83d", 90); p.fill(rect(-26, -152, 52, 34, 10), "#f0828f", 0); p.fill(poly((-26, 70), (26, 70), (0, 140)), "#f3dcae", 0)
        p.flat(poly((-9, 116), (9, 116), (0, 142)), INK); p.line(poly((-26, -130), (26, -130), (26, 70), (0, 140), (-26, 70)), INK, 6)


def bulb(p, m, a):
    p.flat(oval(0, -30, 150), "#ffe27a", .35, 26)
    b = blob((0, -140), (78, -106), (92, -30), (46, 44), (38, 76), (-38, 76), (-46, 44), (-92, -30), (-78, -106))
    p.fill(b, "#ffd84a", 40); p.line(bow((-26, 66), (-34, -8), (0, 14), (34, -8), (26, 66)), "#c76a1c", 6)
    for i in range(3):
        p.fill(rect(-36 + 4 * i, 78 + 22 * i, 72 - 8 * i, 18, 8), "#8a86a0", 0)
    p.line(b, INK, 6)
    for i in range(7):
        t = math.radians(180 + 30 * i)
        p.line(bow((118 * math.cos(t), -34 + 118 * math.sin(t)), (148 * math.cos(t), -34 + 148 * math.sin(t))), "#f0a71c", 9)


def heart(p, m, a):
    b = blob((0, -62), (44, -118), (112, -104), (132, -36), (92, 48), (0, 134), (-92, 48), (-132, -36), (-112, -104), (-44, -118))
    p.fill(b, "#ea4a62", 40); p.rub(oval(-70, -60, 24, 36, 30), "#ffc2c6", .8, 6, inside=b); p.line(b, INK, 6)


def star_(p, m, a):
    b = star(0, 6, 150, inner=.52)
    p.fill(b, "#ffc83d", 40); p.line(b, INK, 7)


def clock(p, m, a):
    p.fill(oval(0, 0, 138), m, 20); p.fill(oval(0, 0, 108), CREAM, 0, streak=.3)
    for i in range(12):
        t = math.radians(30 * i)
        p.line(bow((88 * math.cos(t), 88 * math.sin(t)), (99 * math.cos(t), 99 * math.sin(t))), INK, 7)
    p.line(bow((0, 0), (0, -70)), INK, 11); p.line(bow((0, 0), (44, 26)), a, 11); p.flat(oval(0, 0, 9), INK); p.line(oval(0, 0, 138), INK, 6)


def calendar(p, m, a):
    b = rect(-120, -108, 240, 236, 18)
    p.fill(b, CREAM, 0, streak=.3); p.fill(rect(-120, -108, 240, 62, 18), m, 0)
    for x in (-60, 60):
        p.line(bow((x, -134), (x, -84)), INK, 12)
    for i in range(12):
        x, y = -78 + 52 * (i % 4), -10 + 50 * (i // 4)
        p.fill(rect(x - 16, y - 16, 32, 32, 6), a if i == 6 else dark(CREAM, .14), 0)
    p.line(b, INK, 6)


def coin(p, m, a):
    for i in range(3):
        p.fill(oval(-40, 116 - 34 * i, 84, 30), "#e39a1f", 0); p.line(oval(-40, 116 - 34 * i, 84, 30), INK, 5)
    p.fill(oval(44, -42, 88), "#ffc83d", 40); p.line(oval(44, -42, 88), INK, 6); p.line(oval(44, -42, 66), "#c97f12", 6); p.fill(star(44, -40, 38), "#c97f12", 0)


def gift(p, m, a):
    b = rect(-116, -34, 232, 172, 6)
    p.fill(b, m, 90); p.fill(rect(-132, -76, 264, 56, 8), light(m, .15), 0); p.fill(rect(-22, -76, 44, 214), a, 90)
    for s in (-1, 1):
        q = blob((0, -78), (s * 40, -142), (s * 100, -134), (s * 88, -84))
        p.fill(q, a, 20); p.line(q, INK, 5)
    p.line(b, INK, 6); p.line(rect(-132, -76, 264, 56, 8), INK, 6)


def medicine(p, m, a):
    b = rect(-82, -74, 164, 212, 26)
    p.fill(b, "#e98a2f", 90); p.fill(rect(-94, -140, 188, 62, 12), CREAM, 0); p.fill(rect(-82, -16, 164, 96), CREAM, 0, streak=.3)
    p.fill(rect(-13, -8, 26, 80, 4), "#ea4a62", 0); p.fill(rect(-40, 19, 80, 26, 4), "#ea4a62", 0); p.line(b, INK, 6); p.line(rect(-94, -140, 188, 62, 12), INK, 6)


def brush(p, m, a):
    with p.at(turn=-38):
        for i in range(6):
            p.fill(rect(-22, -146 + 17 * i, 62, 14, 5), CREAM if i % 2 else "#9fd8e6", 0)
        b = blob((-52, -152), (-22, -156), (-18, -40), (-20, 60), (-18, 146), (-40, 156), (-58, 140), (-54, 20))
        p.fill(b, m, 90); p.line(b, INK, 6)
        q = blob((20, -164), (44, -172), (50, -120), (46, -60), (20, -62), (30, -110))
        p.fill(q, a, 0)


def pliers(p, m, a):
    for s in (-1, 1):
        with p.at(flip=s < 0):
            q = thick(bow((64, 148), (56, 70), (8, -14), (-26, -70), (-14, -138)), 30)
            p.fill(q, "#9aa6b8", 70); p.fill(thick(bow((64, 148), (58, 76)), 40), m, 80)
    p.fill(oval(0, -30, 24), "#5d6780", 0); p.line(oval(0, -30, 24), INK, 5)


def filling(p, m, a):
    tooth(p, m, a)
    q = blob((-50, -112), (0, -96), (50, -112), (44, -52), (0, -34), (-44, -52))
    p.fill(q, "#c3ccd8", 30); p.line(q, INK, 5)
    p.line(bow((34, -160), (58, -196)), "#f0a71c", 9); p.line(bow((0, -168), (0, -206)), "#f0a71c", 9); p.line(bow((-34, -160), (-58, -196)), "#f0a71c", 9)


def camera(p, m, a):
    p.fill(rect(-54, -112, 108, 50, 10), "#3a3654", 0)
    b = rect(-140, -78, 280, 196, 26)
    p.fill(b, "#3a3654", 10); p.fill(rect(-140, -20, 280, 46), m, 0); p.fill(oval(0, 22, 76), CREAM, 0); p.fill(oval(0, 22, 58), "#274060", 30); p.flat(oval(-20, 2, 13), "#ffffff", .9); p.line(b, INK, 6)


def laptop(p, m, a):
    p.fill(rect(-116, -104, 232, 160, 12), "#3a3654", 0); p.fill(rect(-100, -88, 200, 128, 4), light(m, .5), 60); p.fill(poly((-116, 58), (116, 58), (152, 104), (-152, 104)), "#c9c6d6", 0)
    p.line(bow((-70, 10), (-30, -30), (10, -8), (66, -64)), a, 11); p.line(rect(-116, -104, 232, 160, 12), INK, 6); p.line(poly((-116, 58), (116, 58), (152, 104), (-152, 104)), INK, 6)


def flower(p, m, a):
    p.line(bow((0, 0), (8, 80), (0, 150)), "#4d8f45", 13); p.fill(blob((4, 100), (50, 64), (82, 78), (48, 112)), "#63a84f", 0)
    for i in range(7):
        t = 360 / 7 * i
        p.fill(oval(64 * math.cos(math.radians(t)), -50 + 64 * math.sin(math.radians(t)), 46, 30, t), a, t)
    p.fill(oval(0, -50, 36), "#ffc83d", 0)


def palm(p, m, a):
    t = blob((-20, 150), (-8, 20), (-22, -60), (12, -60), (16, 20), (28, 150))
    p.fill(t, "#a8703f", 0)
    for i in range(6):
        p.line(bow((-16, 128 - 32 * i), (4, 136 - 32 * i), (22, 126 - 32 * i)), "#6e4526", 5)
    for q in ((-150, 0), (-138, -84), (-60, -148), (50, -152), (134, -92), (150, -6)):
        x, y = q
        p.fill(blob((0, -64), (x * .5 - y * .10, -64 + (y + 64) * .5 - 34), (x, y), (x * .5, -64 + (y + 64) * .5 + 4)), "#4f9a4b", math.degrees(math.atan2(y + 64, x)))
    for x in (-18, 2, 20):
        p.fill(oval(x, -44, 13, 17), "#c4652a", 0)


def plane(p, m, a):
    q = poly((-150, 6), (150, -112), (34, 122), (-8, 44))
    p.fill(q, CREAM, -20, streak=.4); p.fill(poly((-8, 44), (150, -112), (-20, 110)), dark(CREAM, .25), -40); p.fill(poly((-8, 44), (150, -112), (34, 122)), light(m, .3), -40); p.line(q, INK, 6)


def megaphone(p, m, a):
    q = poly((-70, -34), (104, -120), (104, 96), (-70, 26))
    p.fill(thick(bow((-40, 30), (-24, 112)), 34), dark(m, .3), 90); p.fill(rect(-122, -42, 60, 74, 14), a, 0); p.fill(q, m, -20); p.fill(oval(104, -12, 26, 108), light(m, .5), 0); p.line(q, INK, 6); p.line(oval(104, -12, 26, 108), INK, 6)
    for y in (-60, -12, 36):
        p.line(bow((146, y), (176, y * 1.5 + 6)), a, 10)


def question(p, m, a):
    p.fill(thick(bow((-64, -78), (-34, -132), (36, -134), (70, -80), (38, -20), (2, 18), (0, 58)), 52), a, 40)
    p.fill(oval(0, 126, 31), a, 0)


def check(p, m, a):
    b = blob((0, -140), (100, -100), (140, 0), (100, 100), (0, 140), (-100, 100), (-140, 0), (-100, -100))
    p.fill(b, "#3fa86b", 20); p.fill(thick(bow((-62, 6), (-18, 56), (70, -56)), 34), CREAM, 0); p.line(b, INK, 6)


def cross(p, m, a):
    b = oval(0, 0, 138)
    p.fill(b, "#e2453f", 20); p.fill(thick(bow((-52, -52), (52, 52)), 34), CREAM, 0); p.fill(thick(bow((52, -52), (-52, 52)), 34), CREAM, 0); p.line(b, INK, 6)


def pin(p, m, a):
    b = blob((0, -146), (78, -118), (106, -44), (68, 40), (0, 146), (-68, 40), (-106, -44), (-78, -118))
    p.flat(oval(0, 146, 60, 14), INK, .25, 6); p.fill(b, a, 90); p.fill(oval(0, -46, 44), CREAM, 0); p.line(b, INK, 6)


def dress(p, m, a):
    b = poly((-36, -140), (-18, -112), (18, -112), (36, -140), (64, -128), (46, -44), (118, 138), (-118, 138), (-46, -44), (-64, -128))
    p.fill(b, a, 90); p.fill(rect(-50, -56, 100, 26, 6), m, 0)
    for x, y in ((-50, 60), (0, 20), (50, 70), (-20, 104), (76, 112)):
        p.flat(oval(x, y, 9), CREAM, .9)
    p.line(b, INK, 6)


def perfume(p, m, a):
    b = rect(-90, -46, 180, 184, 30)
    p.fill(b, light(a, .4), 60); p.fill(rect(-74, 34, 148, 90, 20), a, 0); p.fill(rect(-28, -92, 56, 48, 6), "#f2b632", 0); p.fill(rect(-44, -146, 88, 58, 16), m, 0); p.rub(oval(-52, 0, 14, 36, 10), "#ffffff", .9, 4, inside=b); p.line(b, INK, 6)


def ball(p, m, a):
    p.fill(oval(0, 0, 140), CREAM, 30, streak=.3); p.fill(poly(*[(50 * math.cos(math.radians(72 * i - 90)), 50 * math.sin(math.radians(72 * i - 90))) for i in range(5)]), INK, 0)
    for i in range(5):
        t = math.radians(72 * i - 90)
        p.line(bow((50 * math.cos(t), 50 * math.sin(t)), (104 * math.cos(t), 104 * math.sin(t))), INK, 6)
        with p.inside(oval(0, 0, 138)):
            p.fill(oval(138 * math.cos(t), 138 * math.sin(t), 38), INK, 0)
    p.line(oval(0, 0, 140), INK, 7)


def cake(p, m, a):
    for y, w, h, c in ((40, 280, 100, "#f6c9d0"), (-44, 200, 88, CREAM)):
        p.fill(rect(-w / 2, y, w, h, 12), c, 0)
        d = blob(*[(-w / 2 + w / 8 * i, y + (36 if i % 2 else 12)) for i in range(9)], (w / 2, y - 6), (-w / 2, y - 6))
        p.fill(d, a, 0); p.line(rect(-w / 2, y, w, h, 12), INK, 5)
    for x in (-50, 0, 50):
        p.fill(rect(x - 6, -92, 12, 48, 3), m, 80); p.fill(blob((x, -134), (x + 11, -106), (x, -94), (x - 11, -106)), "#ffb02e", 0)


def plate(p, m, a):
    p.fill(oval(0, 66, 150, 50), CREAM, 0); p.line(oval(0, 66, 150, 50), INK, 6); p.fill(blob((-106, 58), (-70, -14), (0, -46), (70, -14), (106, 58), (0, 84)), "#f4c451", 0)
    p.fill(blob((-48, -6), (-10, -62), (46, -40), (44, 4), (0, 16)), "#a7552c", 40); p.line(bow((46, -40), (74, -70)), CREAM, 14)
    for x, y in ((-70, 34), (-20, 40), (30, 36), (74, 44), (4, 60)):
        p.flat(oval(x, y, 8, 5, x), "#8a4b22")
    for x in (-40, 10, 56):
        p.line(bow((x, -86), (x + 16, -110), (x - 4, -132)), light("#8a7f98", .4), 7, .7)


def cloud(p, m, a):
    b = blob((-140, 40), (-126, -26), (-76, -42), (-44, -94), (30, -96), (62, -46), (118, -40), (142, 26), (108, 66), (0, 70), (-100, 72))
    p.fill(b, CREAM, 0, streak=.4); p.rub(blob((-130, 40), (0, 28), (136, 30), (108, 66), (0, 72), (-100, 72)), "#9db6cf", .5, 12, inside=b)


def person(p, m, a):  # somebody, seen from afar
    p.fill(blob((-90, 140), (-78, 40), (0, 4), (78, 40), (90, 140)), m, 90); p.fill(oval(0, -62, 60, 66), "#eab48c", 0); p.fill(blob((-64, -66), (-50, -130), (10, -140), (62, -106), (62, -60), (20, -96), (-40, -92)), "#33211d", 20)


# name: (how, face (x, y, size of a head's face), Arabic name, words)
THINGS = {
    "tooth": (tooth, (0, -52, .62), "سن", "سن سنون سنك اسنان ضرس ضروس اضراس tooth teeth"),
    "brush": (brush, (0, 0, .4), "فرشاة أسنان", "تنظيف فرشاه تبييض معجون تلميع cleaning"),
    "filling": (filling, (0, 20, .4), "حشوة", "حشو حشوه حشوات ترميم filling"),
    "pliers": (pliers, (0, -30, .3), "قلع", "قلع خلع extraction"),
    "medicine": (medicine, (0, 32, .42), "دواء", "دوا دواء علاج حبوب صيدليه ادويه مريض medicine pharmacy"),
    "phone": (phone, (0, -60, .4), "تلفون", "تلفون موبايل جوال هاتف تطبيق ابلكيشن برنامج اتصل راسلنا واتساب انستغرام phone app call"),
    "laptop": (laptop, (0, -24, .45), "لابتوب", "لابتوب كمبيوتر حاسبه موقع برمجه اونلاين ماك شغل عمل مكتب laptop computer website work"),
    "cup": (cup, (0, 20, .5), "كوب", "قهوه كهوه كوفي چاي شاي كوب مشروب كافيه coffee tea cafe"),
    "burger": (burger, (0, -58, .42), "برگر", "برگر برجر همبرگر سندويچ وجبه جوعان جوع burger hungry"),
    "plate": (plate, (0, 20, .4), "صحن أكل", "اكل طعام مطعم غدا عشا صحن رز كباب دولمه طبخ مطبخ food restaurant lunch dinner"),
    "cake": (cake, (0, 80, .42), "كيك", "كيك كيكه حلويات حلي ميلاد cake birthday"),
    "bag": (bag, (0, 0, .5), "كيس تسوق", "تسوق متجر محل سوق كيس شنطه حقيبه اشتري شراء منتج منتجات بضاعه shop shopping store buy"),
    "box": (box, (0, 0, .4), "صندوق", "طلب طلبات اطلب توصيل شحن كارتون صندوق طرد order parcel shipping"),
    "scooter": (scooter, (0, 60, .3), "دراجة توصيل", "دليفري دراجه سايق مندوب يوصل يوصلك وصل delivery scooter"),
    "car": (car, (0, 30, .34), "سيارة", "سياره سيارات تكسي طريق car taxi"),
    "house": (house, (0, 40, .4), "بيت", "بيت بيتك دار شقه عقار عقارات منزل سكن house home flat"),
    "key": (key, (-66, -40, .3), "مفتاح", "مفتاح مفاتيح استلم تملك key"),
    "book": (book, (0, 0, .5), "كتاب", "كتاب كتب قصه قصص اقرا قراءه رواي روايه book story read"),
    "pencil": (pencil, (0, 0, .4), "قلم", "قلم دراسه مدرسه طالب طلاب امتحان درس دوره كورس تعلم study school learn course"),
    "bulb": (bulb, (0, -40, .5), "فكرة", "فكره افكار حل الحل ابداع سر سرك idea solution secret"),
    "heart": (heart, (0, -16, .55), "قلب", "حب قلب احبك عشق عنايه نهتم اهتمام love heart care"),
    "star": (star_, (0, 10, .5), "نجمة", "نجمه مميز تميز تجميل ابتسامه افضل احسن جوده ممتاز star best quality"),
    "clock": (clock, (0, 0, .5), "ساعة", "ساعه وقت دقيقه دقايق دقائق ثانيه سرعه سريع بسرعه وقتك time minute minutes fast hour"),
    "calendar": (calendar, (0, 40, .4), "تقويم", "شهر يوم ايام اسبوع سنه موعد حجز احجز تاريخ day days week month date booking"),
    "coin": (coin, (44, -42, .4), "فلوس", "فلوس دينار سعر اسعار رخيص غالي ادفع توفير وفر راتب ربح price money pay save cheap"),
    "gift": (gift, (0, 50, .42), "هدية", "هديه هدايا مجانا مجاني عرض عروض خصم تخفيض خصومات gift free offer discount"),
    "camera": (camera, (0, 22, .4), "كاميرا", "كاميرا تصوير صوره صور فيديو مونتاج ريلز camera photo video"),
    "flower": (flower, (0, -50, .3), "وردة", "ورد ورده زهور ربيع طبيعه flower spring nature"),
    "palm": (palm, (0, 0, .3), "نخلة", "نخله نخل تمر عراق بغداد بصره palm iraq baghdad"),
    "plane": (plane, (0, 0, .3), "طيارة ورق", "سفر طياره رحله سافر ارسل رساله travel trip send message"),
    "megaphone": (megaphone, (0, 0, .3), "مكبر صوت", "اعلان تسويق اعلن خبر انتبه شارك ad marketing news"),
    "question": (question, (0, 0, .3), "سؤال", "ليش شلون شنو وين منو سؤال why how what question"),
    "check": (check, (0, 0, .5), "صح", "صح اكيد مضمون ضمان تمام نعم جاهز yes sure done guaranteed"),
    "cross": (cross, (0, 0, .5), "غلط", "غلط خطا مشكله ممنوع لا wrong mistake problem"),
    "pin": (pin, (0, -46, .4), "موقع", "موقعنا عنوان عنواننا مكان زورونا ننتظركم تعال جامعه فرع address place visit"),
    "dress": (dress, (0, 20, .4), "فستان", "فستان ملابس ازياء ثوب موضه بدله dress clothes fashion"),
    "perfume": (perfume, (0, 50, .42), "عطر", "عطر عطور ريحه مكياج بشره كريم perfume makeup skin"),
    "ball": (ball, (0, 0, .5), "طوبة", "طوبه كره رياضه لعب جيم لياقه ball sport gym play"),
    "cloud": (cloud, (0, 0, .5), "غيمة", "غيمه مطر جو حلم cloud rain dream"),
    "person": (person, (0, -62, .4), "شخص", ""),
}
