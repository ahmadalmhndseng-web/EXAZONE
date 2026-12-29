"""The places of style 23. Each is a function that fills a Heap with solid things along the way the camera flies.

A place lies between z0 (where the camera comes in) and z1 < z0, on the height y. zs are the depths at which words stand; the way itself, |x| < 2.4 and up to
seven units above the ground, stays free. pal gives the brand's colours as light: "thread", "main", "second". calm leaves out everything playful (Quran).
"""
import math

import numpy as np

from . import journey_mesh as J
from .journey_mesh import (BRICK, CLOTH, CLOUD, GLOSS, GLOW, GOLD, ICE, LATTICE, LEAF, PAGE, PLAIN, PLASTER, SAND, SNOW, STONE, WATER, WAX, WINDOWS, WOOD, THREAD,
                           arch_line, archway, ball, box, curve, ground, join, lathe, leaves, lin, many, moved, rod, tube, turned)

WARM, AMBER = "#ffcf8a", "#ff9c3f"
GOLDC, DARKWOOD, REDWOOD = "#d9a13c", "#4a2714", "#8a4a26"
GREEN, TEAL, CREAM, ROSE = "#1f6b45", "#0f5b57", "#efd9b8", "#e2476a"


def sky(top, hor, low, sun, power, sund, disc=None, size=0., moon=0., stars=0., clouds=0., amb=1., fog=(0.016, 6., 0.00), expo=1., warm=1., gnd=None):
    """The light of a place. sund: where the light comes from; disc: where the sun or moon is seen."""
    k = .60 if power > 2.2 and not stars else 1.  # by day the sky must leave room for what stands before it
    t, h, l = lin(top) * k, lin(hor) * k, lin(low) * k
    s = np.asarray(sund, float)
    return {"top": t, "hor": h, "low": l, "sunc": lin(sun) * power * (.50 if k < 1 else .66), "sund": s / np.linalg.norm(s), "disc": np.asarray(disc or sund, float), "sk": np.array([stars, clouds, size, moon]),
            "amb": (t * .62 + h * .38) * amb, "gnd": lin(gnd) * amb if gnd else (l * .5 + h * .2) * amb, "fog": np.array(fog), "expo": expo, "warm": warm}


# --- things ----------------------------------------------------------------------------------------------------------

def lantern(H, x, y, z, s=1., rope=2., ink=AMBER, power=3., grow=1.):
    """A brass lantern that hangs from a chain."""
    H.add(lathe([(0, 0), (.16, .02), (.16, .06), (.24, .10), (.24, .10), (.26, .14), (.24, .17)], 8), GOLDC, GOLD, (x, y, z), grow, .03, x + z, (x, y + 1, z), s)
    H.add(lathe([(.20, .17), (.25, .34), (.20, .56)], 8), ink, GLOW, (x, y, z), grow, .03, x + z, (x, y + 1, z), s)
    for a in range(8):
        t = a * math.pi / 4
        H.add(tube([(math.cos(t) * r, h, math.sin(t) * r) for r, h in ((.215, .16), (.265, .34), (.215, .57))], .012, 4), GOLDC, GOLD, (x, y, z), grow, .03, x + z, (x, y + 1, z), s)
    H.add(lathe([(.25, .56), (.27, .60), (.20, .66), (.10, .78), (.05, .84), (.06, .88), (0, .92)], 8), GOLDC, GOLD, (x, y, z), grow, .03, x + z, (x, y + 1, z), s)
    H.add(rod(.012, rope, 4), "#6a4a20", GOLD, (x, y + .9 * s, z), grow, .02, x + z, (x, y + 1, z))
    H.lamp((x, y + .36 * s, z), ink, power)


def candle(H, x, y, z, h=.7, r=.13, lamp=True):
    H.add(lathe([(0, 0), (r * 1.15, 0), (r, .06), (r * .96, h), (r * .8, h - .03), (0, h - .05)], 12), "#f3e2c0", WAX, (x, y, z))
    H.add(lathe([(0, 0), (.035, .05), (.045, .10), (.02, .20), (0, .28)], 8), "#ffb348", GLOW, (x, y + h - .02, z), 1., .012, x * 9)
    if lamp:
        H.lamp((x, y + h + .3, z), AMBER, 1.3)


def tree(H, x, y, z, h, rng, green=GREEN, trunk=.12, thick=1.):
    """A round tree of real leaves."""
    H.add(tube(curve([(0, 0, 0), (.06 * h, h * .3, 0), (-.03 * h, h * .62, .02)], 5), np.linspace(trunk, trunk * .5, 11), 6), DARKWOOD, WOOD, (x, y, z))
    c = rng.normal(0, 1, (int(70 * thick), 3)); c /= np.linalg.norm(c, axis=1, keepdims=True)
    k = np.array([[0, .72, 0], [.16, .62, .1], [-.17, .66, -.05]]) * h
    for q, r in zip(k, (.27, .20, .20)):
        H.add(ball(r * h, 10, 7), np.asarray(lin(green)) * .45, LEAF, tuple(q + [x, y, z]), 1., .02, x, (x, y, z))
        H.add(leaves(c * r * h * .98 + q, c, .11 * h ** .5, rng), green, LEAF, (x, y, z), 1., .02, x)


def palm(H, x, y, z, h, rng, lean=0.):
    top = np.array([lean, h, 0])
    H.add(tube(curve([(0, 0, 0), (lean * .3, h * .5, .05), top], 7), np.linspace(.17, .10, 15) * (1 + .18 * (np.arange(15) % 2)), 7), "#6b4a2c", WOOD, (x, y, z))
    P, N, I, b = [], [], [], 0
    for a in np.linspace(0, 2 * math.pi, 13, endpoint=False) + rng.uniform(0, 1):
        L, up = h * rng.uniform(.34, .44), rng.uniform(.25, .6)
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]])
        t = np.linspace(0, 1, 9)[:, None]
        mid = top + d * L * t + np.array([0, 1, 0]) * (up * t - 1.25 * t ** 2 * (.6 + up)) * L * .62
        w = (np.sin(t * math.pi * .93 + .12) * .16 * L)
        for g in (1, -1):
            q = np.stack([mid, mid + s * g * w - [0, .45, 0] * w], 1)
            P.append(q.reshape(-1, 3)); N.append(np.tile(np.array([0, 1, 0]) + s * g * .5, (18, 1))); I.append(J._grid(9, 2) + b); b += 18
    n = np.concatenate(N)
    H.add((np.concatenate(P), n / np.linalg.norm(n, axis=1, keepdims=True), np.concatenate(I)), "#3c7a34", LEAF, (x, y, z), 1., .05, x + z)
    H.add(many(ball(.09, 7, 5), top + rng.normal(0, 1, (14, 3)) * [.14, .10, .14] - [0, .28, 0]), "#a8561c", GLOSS, (x, y, z))


def rosebush(H, at, normals, rng, red=ROSE, size=.13, share=.12):
    """Roses on some of the points of a hedge."""
    at, normals = np.asarray(at), np.asarray(normals)
    k = rng.random(len(at)) < share
    rose = join(ball(1., 9, 6, .8), *[moved(turned(lathe([(.55, -.1), (1.05, .25), (1.1, .62)], 9, .34), 0, a, 0), 0, 0, 0) for a in (0, 120, 240)], *[moved(turned(lathe([(.4, .1), (.72, .5), (.68, .85)], 7, .4), 0, a, 0), 0, 0, 0) for a in (60, 180, 300)])
    if k.any():
        H.add(many(rose, at[k] + normals[k] * size * .6, size * rng.uniform(.7, 1.25, k.sum()), rng.uniform(0, 6, k.sum())), red, CLOTH, (0, 0, 1e-6), 1., 0., 0., tuple(at.mean(0)))


def hedge(H, x, y, z, w, h, d, rng, red=ROSE, green=GREEN, share=.05):
    H.add(box(w, h, d, .06), lin(green) * .35, LEAF, (x, y, z))
    n = int(95 * (w * h + d * h + w * d))
    f = rng.integers(0, 3, n)
    P, N = rng.uniform(-.5, .5, (n, 3)), np.zeros((n, 3))
    s = np.where(rng.random(n) < .5, 1., -1.)
    P[f == 0, 0], N[f == 0, 0] = s[f == 0] * .5, s[f == 0]
    P[f == 1, 1], N[f == 1, 1] = .5, 1
    P[f == 2, 2], N[f == 2, 2] = .5, 1
    P = (P + [0, .5, 0]) * [w, h, d] + [x, y, z]
    H.add(leaves(P, N, .10, rng), green, LEAF, (0, 0, 1e-6), 1., 0., 0., (x, y, z))
    rosebush(H, P, N, rng, red, .11, share)


def cloud(H, x, y, z, s, rng, tint="#ffffff", grow=.5, n=9):
    c = rng.normal(0, 1, (n, 3)) * [1.25, .32, .7]
    r = rng.uniform(.55, 1.05, n) * (1.25 - .28 * np.abs(c[:, 0]))
    c[:, 1] = np.abs(c[:, 1]) * .8 + r * .25
    H.add(many(ball(1., 16, 11, .86), c * s, np.maximum(r, .35) * s), tint, CLOUD, (x, y, z), grow, .05 * s, x)


def balloon(H, x, y, z, s, colour, rng, basket=True):
    """A hot-air balloon in two colours."""
    P, N, I = lathe([(.10, 0), (.22, .12), (.62, .62), (.92, 1.15), (1.0, 1.65), (.90, 2.12), (.58, 2.5), (.22, 2.68), (0, 2.71)], 32)
    a = np.arctan2(P[:, 2], P[:, 0])
    c = np.where((np.floor(a / (math.pi / 8) + .02) % 2 == 0)[:, None], lin(colour), lin("#f6e6cf"))
    H.add((P, N, I), c, CLOTH, (x, y, z), 1., .10, x * 3, None, s)
    if basket:
        H.add(box(.34, .28, .34, .03), "#7a4a22", WOOD, (x, y - .62 * s, z), 1., .10, x * 3, (x, y, z), s)
        for u in (-.15, .15):
            for v in (-.15, .15):
                H.add(tube([(u, -.36, v), (u * .8, .06, v * .8)], .010, 4), "#caa36a", PLAIN, (x, y, z), 1., .10, x * 3, None, s)


def star(H, x, y, z, s, colour="#ffd27a", rope=6., glow=True):
    t = np.linspace(0, 2 * math.pi, 11)[:-1] + math.pi / 2
    r = np.where(np.arange(10) % 2 == 0, 1., .42)
    q = np.stack([np.cos(t) * r, np.sin(t) * r], 1)
    P = np.concatenate([[[0, 0, .26]], np.c_[q, np.zeros(10)], [[0, 0, -.26]], np.c_[q, np.zeros(10)]])
    F = [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)] + [(11, 12 + (i + 1) % 10, 12 + i) for i in range(10)]
    V, N, I = [], [], []
    for a, b, c in F:
        n = np.cross(P[b] - P[a], P[c] - P[a]); n /= np.linalg.norm(n) + 1e-9
        i = len(V); V += [P[a], P[b], P[c]]; N += [n] * 3; I.append((i, i + 1, i + 2))
    H.add((np.array(V), np.array(N), np.array(I)), colour, GLOW if glow else GOLD, (x, y, z), 1., .06, x * 2, None, s)
    if rope:
        H.add(rod(.008, rope, 4), "#d8c49a", PLAIN, (x, y + s * .95, z), 1., .04, x * 2, (x, y, z))


def onion(H, x, y, z, r, colour=TEAL, stuff=GLOSS, tip=True):
    """A dome with a point, on a drum."""
    H.add(lathe([(r * .86, 0), (r * .86, r * .5), (r * .92, r * .52), (r * .92, r * .6), (r * .86, r * .6), (r * 1.0, r * .82), (r * 1.03, r * 1.1), (r * .93, r * 1.45), (r * .66, r * 1.8), (r * .33, r * 2.08), (r * .10, r * 2.3), (0, r * 2.4)], 24), colour, stuff, (x, y, z))
    if tip:
        H.add(lathe([(0, 0), (.02, 0), (.02, .16), (.07, .22), (.02, .29), (.02, .36), (.045, .40), (0, .47)], 8), GOLDC, GOLD, (x, y + r * 2.36, z), 1., 0., 0., (x, y, z), max(.6, r))


def pillar(H, x, y, z, h, r=.32, colour=CREAM, stuff=STONE):
    H.add(join(moved(box(r * 3, r * .5, r * 3, .03)), moved(lathe([(r * 1.3, 0), (r * 1.35, r * .2), (r * 1.1, r * .5), (r, r * .7), (r * .92, h - r * 1.8), (r * 1.05, h - r * 1.6), (r * 1.0, h - r * 1.4), (r * 1.4, h - r * .7), (r * 1.4, h - r * .5)], 20), 0, r * .5), moved(box(r * 3.1, r * .55, r * 3.1, .03), 0, h - r * .1)), colour, stuff, (x, y, z))


def trim(H, a, spring, x, y, z, r=.06, colour=GOLDC, stuff=GOLD, grow=1.):
    q = arch_line(a, spring)
    H.add(tube(np.c_[q, np.zeros(len(q))], r, 7), colour, stuff, (x, y, z), grow)


def bunting(H, x0, x1, y, z, colours, rng, drop=.7, n=11):
    t = np.linspace(0, 1, 25)
    line = np.stack([x0 + (x1 - x0) * t, y - drop * 4 * t * (1 - t), np.full(25, z)], 1)
    H.add(tube(line, .012, 4), "#efe2c8", PLAIN, grow=.5)
    for i in range(n):
        u = (i + .5) / n
        p = np.array([x0 + (x1 - x0) * u, y - drop * 4 * u * (1 - u), z])
        P = np.array([[-.15, 0, 0], [.15, 0, 0], [0, -.36, .03]])
        H.add((np.concatenate([P, P]), np.repeat([[0, .1, 1.], [0, .1, -1.]], 3, 0), np.array([[0, 2, 1], [3, 4, 5]])), colours[i % len(colours)], CLOTH, tuple(p), 1., .035, i * .6)


def bulbs(H, x0, x1, y, z, drop=.8, n=9, ink=WARM):
    t = np.linspace(0, 1, 25)
    H.add(tube(np.stack([x0 + (x1 - x0) * t, y - drop * 4 * t * (1 - t), np.full(25, z)], 1), .012, 4), "#1a1410", PLAIN, grow=.5)
    u = (np.arange(n) + .5) / n
    H.add(many(ball(.065, 8, 6), np.stack([x0 + (x1 - x0) * u, y - drop * 4 * u * (1 - u) - .06, np.full(n, z)], 1)), lin(ink) * 3.2, GLOW, grow=.5)


def book(H, x, y, z, w, h, d, colour, turn=0.):
    H.add(turned(join(moved(box(w, h * .14, d)), moved(box(w, h * .14, d), 0, h * .86), moved(box(w * .05, h, d), -w * .475)), 0, turn), colour, CLOTH, (x, y, z))
    H.add(turned(moved(box(w * .93, h * .74, d * .94), .01 * w, h * .13), 0, turn), "#efe0bd", PAGE, (x, y, z))


def beads(H, points, r, colour, stuff=GLOSS):
    """Prayer beads or pearls along a line."""
    p = np.asarray(points)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.arange(0, s[-1], r * 2.04)
    H.add(many(ball(r, 12, 8), np.stack([np.interp(u, s, p[:, i]) for i in range(3)], 1)), colour, stuff, grow=0.)


# --- places ----------------------------------------------------------------------------------------------------------

def room(H, z0, z1, y, zs, rng, pal, calm=False):
    """A great table at night: books, candles, beads, a lantern and glasses of tea, as large as houses, and a window at its end."""
    H.add(ground(-8, 8, z0 + 9, z1 + .5, 2, 2), "#6e4026", WOOD, (0, y, 0), 0.)
    H.add(archway(2.7, 5.0, 26, 17, .7), "#7a3b34", PLASTER, (0, y - 3, z1), 0.)
    trim(H, 2.78, 5.0, 0, y - 3, z1 + .38, .13, "#b9772e", GOLD, 0.)
    for s in (-1, 1):
        H.add(box(3.2, 9.2, .22, .04), "#2f6a4d", LATTICE, (s * 4.75, y - .2, z1 + .5), 0.)
        H.add(box(3.6, 9.8, .16, .04), DARKWOOD, WOOD, (s * 4.75, y - .4, z1 + .36), 0.)
        H.add(turned(curtain(3.0, 13, 5), 0, 0, 0), "#8e1f2f", CLOTH, (s * 7.6, y - 1, z1 + 1.1), 0.)
    cols = ("#8e2433", "#1d5a4c", "#c98a2e", "#27406b", "#6a3a6a", "#b5532c")
    z, i = z0 - 1., 0
    while z > z1 + 2.2:
        s = -1 if i % 2 else 1
        for side in (s, -s):
            k, x = rng.integers(0, 5), side * rng.uniform(3.0, 3.9)
            if k <= 1:
                h = 0.
                for j in range(rng.integers(3, 7)):
                    t = rng.uniform(.26, .46)
                    book(H, x + rng.uniform(-.12, .12), y + h, z, rng.uniform(1.5, 2.1), t, rng.uniform(1.1, 1.4), cols[(i + j) % 6], rng.uniform(-14, 14))
                    h += t
                candle(H, x, y + h, z, rng.uniform(.5, .9))
            elif k == 2:
                for j in range(3):
                    candle(H, x + rng.uniform(-.7, .7), y, z + rng.uniform(-.7, .7), rng.uniform(.8, 2.0), .17, j == 0)
            elif k == 3:
                tea(H, x, y, z, 1.25)
            else:
                lantern(H, x, y + .02, z, 2.1, .01, AMBER, 2.6)
        beads(H, curve([(s * 2.5, y + .13, z + 1.0), (s * 2.0, y + .13, z + .2), (s * 2.9, y + .13, z - .5), (s * 2.1, y + .13, z - 1.2)], 12), .125, ("#f2e6d4", "#1d6a58", "#b3472f")[i % 3])
        z -= rng.uniform(2.1, 2.7); i += 1


def curtain(w, h, folds):
    u = np.linspace(0, 1, folds * 8 + 1)
    x, z = (u - .5) * w, np.sin(u * folds * 2 * math.pi) * .16
    P = np.stack([np.stack([x, np.full_like(x, v), z * (1 - .25 * v / h)], 1) for v in (0, h * .5, h)])
    n = np.stack([-np.cos(u * folds * 2 * math.pi) * .16 * folds * 2 * math.pi / w, np.zeros_like(u), np.ones_like(u)], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return P.reshape(-1, 3), np.tile(n, (3, 1)), J._grid(3, len(u))


def tea(H, x, y, z, s=1.):
    """An istikan of tea on its saucer."""
    H.add(lathe([(0, 0), (.35, 0), (.62, .07), (.66, .11), (.60, .10), (.3, .05), (0, .05)], 24), "#f4ead8", GLOSS, (x, y, z), 1., 0., 0., None, s)
    H.add(lathe([(0, .06), (.24, .07), (.30, .20), (.27, .42), (.20, .55), (.25, .78), (.30, .92), (0, .90)], 22), "#a8380f", GLOSS, (x, y, z), 1., 0., 0., (x, y, z), s)
    H.add(lathe([(.295, .90), (.31, .93), (.34, 1.10), (.325, 1.10), (.30, .95)], 22), "#f6e6d0", GLOSS, (x, y, z), 1., 0., 0., (x, y, z), s)
    H.add(lathe([(.305, .90), (.325, .92), (.305, .95)], 22), GOLDC, GOLD, (x, y, z), 1., 0., 0., (x, y, z), s)


def alley(H, z0, z1, y, zs, rng, pal, calm=False):
    """An old Baghdad alley: brick walls, wooden bays with lattice, doors, lanterns and flags."""
    H.add(ground(-4.2, 4.2, z0 + 8, z1 - 1), "#7d6a58", STONE, (0, y, 0), 0.)
    H.add(archway(2.6, 4.6, 24, 15, 1.2), "#9a806c", BRICK, (0, y, z0 + .2), 0.)
    trim(H, 2.66, 4.6, 0, y, z0 + .86, .10, "#1f7f86", GLOSS, 0.)
    H.add(archway(2.7, 4.8, 24, 13, 1.2), "#92745f", BRICK, (0, y, z1), 0.)
    trim(H, 2.78, 4.8, 0, y, z1 + .66, .10, "#1f7f86", GLOSS, 0.)
    n = max(2, round((z0 - z1) / 4.6))
    for s in (-1, 1):
        for i in range(n):
            z = z0 - 1 - (i + .5) * (z0 - z1 - 1.5) / n
            L, h = (z0 - z1 - 1.5) / n - .05, rng.uniform(9, 13)
            x = s * (5.1 + rng.uniform(-.15, .2))
            H.add(box(2.6, h, L, .05), ("#a98f78", "#96765f", "#b59c86", "#8a6c5a")[(i * 2 + (s > 0)) % 4], BRICK, (x, y, z))
            w = x - s * 1.3
            H.add(box(.5, .22, L + .1, .04), "#e0bd8c", PLASTER, (w, y + 3.6, z), 1., 0., 0., (x, y, z))
            # the bay
            H.add(box(1.1, 2.6, L * .62, .06), REDWOOD, WOOD, (w - s * .25, y + 4.1, z), 1., 0., 0., (x, y, z))
            H.add(box(.10, 1.75, L * .52, .0), "#5a2f18", LATTICE, (w - s * .82, y + 4.55, z), 1., 0., 0., (x, y, z))
            H.add(box(.95, 1.75, .06, .0), "#5a2f18", LATTICE, (w - s * .25, y + 4.55, z + L * .312), 1., 0., 0., (x, y, z))
            H.add(box(1.35, .18, L * .70, .05), DARKWOOD, WOOD, (w - s * .25, y + 6.7, z), 1., 0., 0., (x, y, z))
            H.add(box(1.25, .16, L * .66, .05), DARKWOOD, WOOD, (w - s * .25, y + 4.0, z), 1., 0., 0., (x, y, z))
            # the door
            if (i + (s > 0)) % 2:
                H.add(turned(archway(.72, 1.5, 2.1, 3.0, .28), 0, -s * 90), "#d9b27c", PLASTER, (w - s * .08, y, z), 1., 0., 0., (x, y, z))
                H.add(box(.16, 2.35, 1.4, .02), (TEAL, "#8e2f2a", "#24507a")[i % 3], WOOD, (w - s * .02, y, z), 1., 0., 0., (x, y, z))
                H.add(many(ball(.045, 6, 4), [(w - s * .12, y + .4 + .42 * a, z + b) for a in range(4) for b in (-.45, -.15, .15, .45)]), GOLDC, GOLD, grow=1., foot=(x, y, z))
            else:
                H.add(box(.10, 1.2, 1.0, .0), "#5a2f18", LATTICE, (w - s * .02, y + 1.2, z), 1., 0., 0., (x, y, z))
                H.add(lathe([(0, 0), (.22, 0), (.34, .3), (.30, .5), (.36, .55), (.3, .55), (0, .45)], 14), "#b4552b", PLASTER, (w - s * .45, y, z + .3))
                q = rng.normal(0, 1, (46, 3)); q[:, 1] = np.abs(q[:, 1]); q /= np.linalg.norm(q, axis=1, keepdims=True)
                at = q * .42 + [w - s * .45, y + .62, z + .3]
                H.add(leaves(at, q, .17, rng), GREEN, LEAF, (0, 0, 1e-6), 1., 0., 0., (x, y, z))
                rosebush(H, at, q, rng, pal["thread"], .09, .22)
            if i % 2 == (s > 0):
                lantern(H, w - s * 1.0, y + 3.0, z - L * .4, 1.0, .5, AMBER, 3.)
    for i, z in enumerate(np.arange(z0 - 2.4, z1 + 1, -3.4)):
        if calm:
            continue
        if i % 2:
            bulbs(H, -4, 4, y + 7.6, z)
        else:
            bunting(H, -4, 4, y + 8.4, z, [pal["thread"], "#f3e4c6", pal["second"], "#e0a63c"], rng)


def river(H, z0, z1, y, zs, rng, pal, calm=False):
    """The Tigris at sunset: palms on both banks, boats, reeds and a city of domes far off."""
    H.add(ground(-60, 60, z0 + 12, z1 - 12), "#0d3a44", WATER, (0, y, 0), 0.)
    for s in (-1, 1):
        hill = lambda x, z, s=s: np.clip((s * x - 4.3 - .7 * np.sin(z * .5) - .4 * np.sin(z * 1.3 + 2)) * .5, -.4, .9) + .10 * np.sin(x * 1.7 + z)
        H.add(ground(s * 3 if s > 0 else -26, 26 if s > 0 else -3, z0 + 6, z1 - 8, 24, max(8, int(z0 - z1) + 12), hill), "#8a7040", SAND, (0, y, 0), 0.)
        for z in np.arange(z0 + 1, z1 - 4, -2.3):
            x = s * rng.uniform(5.8, 8.2)
            palm(H, x, y + .4, z + rng.uniform(-.7, .7), rng.uniform(4.2, 7.4), rng, -s * rng.uniform(.2, 1.1))
            if rng.random() < .7:
                palm(H, s * rng.uniform(9.5, 14), y + .5, z, rng.uniform(5, 8), rng, rng.uniform(-.5, .5))
            q = np.stack([s * rng.uniform(4.1, 5.0, 16), np.zeros(16), z + rng.uniform(-1, 1, 16)], 1)
            H.add(many(rod(.022, 1., 4, .008), q + [0, y - .1, 0], np.stack([np.ones(16), rng.uniform(.7, 1.7, 16), np.ones(16)], 1)), "#7f8f3f", LEAF, (0, 0, 1e-6), 1., 0., 0., tuple(q.mean(0) + [0, y, 0]))
    for i, z in enumerate(np.arange(z0 - 3, z1, -6.5)):
        boat(H, (-1) ** i * rng.uniform(2.9, 3.4), y, z, rng.uniform(-25, 25) + 90 * 0, calm)
    zf = z1 - 13
    for x in np.arange(-24, 25, 4.2):
        h = rng.uniform(2, 4.5)
        H.add(box(4.0, h, 3), "#c08a5c", WINDOWS, (x, y, zf + rng.uniform(-2, 0)), 0.)
    for x, r in ((-9.5, 2.0), (-3.2, 1.3), (6.2, 2.4), (13, 1.5)):
        H.add(rod(.32, 9.5 if x in (-3.2, 13) else 4.5, 10), CREAM, PLASTER, (x + r * 1.7, y, zf), 0.)
        onion(H, x, y + 3.4, zf, r)


def boat(H, x, y, z, turn, calm=False):
    u, v = np.linspace(-1, 1, 21), np.linspace(-1, 1, 9)
    U, W = np.meshgrid(u, v, indexing="ij")
    w = .55 * (1 - np.abs(U) ** 2.6) + .015
    P = np.stack([W * w, .12 + .42 * np.abs(W) ** 2.2 * (1 - .3 * np.abs(U)) + 1.05 * np.abs(U) ** 4.2, U * 2.1], -1)
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    H.add(turned((P.reshape(-1, 3), -n.reshape(-1, 3), J._grid(21, 9)), 0, turn), "#6b3d20", WOOD, (x, y - .16, z), .5, .05, x)
    H.add(turned(join(moved(box(.9, .05, .22), 0, .30, .5), moved(box(.9, .05, .22), 0, .30, -.5)), 0, turn), "#a8683a", WOOD, (x, y - .16, z), .5, .05, x)
    a = math.radians(turn)
    lantern(H, x + math.sin(a) * 1.62, y + .55, z + math.cos(a) * 1.62, .8, .02, AMBER, 3., .5)


def clouds(H, z0, z1, y, zs, rng, pal, calm=False):
    """Above the clouds: soft heaps, balloons and stars on strings."""
    tint = ("#fff1ea", "#ffe3dc", "#fff7f0")
    for i, z in enumerate(np.arange(z0 + 5, z1 - 14, -1.9)):
        for s in (-1, 1):
            cloud(H, s * rng.uniform(3.6, 6.5), y - rng.uniform(1.6, 2.6), z + rng.uniform(-.8, .8), rng.uniform(1.0, 1.6), rng, tint[i % 3], 0.)
            if i % 2 == 0:
                cloud(H, s * rng.uniform(8, 14), y - rng.uniform(1, 3), z, rng.uniform(1.8, 3.2), rng, tint[(i + 1) % 3], 0.)
            if i % 3 == 1:
                cloud(H, s * rng.uniform(5.2, 8), y + rng.uniform(4.0, 8.5), z, rng.uniform(.7, 1.2), rng, tint[2], 0., 6)
        cloud(H, rng.uniform(-2.4, 2.4), y - rng.uniform(2.5, 3.0), z, rng.uniform(1.0, 1.5), rng, tint[(i + 2) % 3], 0.)
    if calm:
        return
    for i, z in enumerate(np.arange(z0 - 3.5, z1 - 6, -4.6)):
        s = (-1) ** i
        balloon(H, s * rng.uniform(3.5, 4.6), y + rng.uniform(1.6, 3.6), z, rng.uniform(1.0, 1.35), (pal["thread"], pal["second"], "#e0a63c")[i % 3], rng)
        balloon(H, -s * rng.uniform(7, 10), y + rng.uniform(3, 7), z - 2, rng.uniform(1.0, 1.6), ("#e0a63c", pal["thread"], pal["second"])[i % 3], rng)
        for j in range(3):
            star(H, rng.uniform(1.8, 4.4) * (1 if j % 2 else -1), y + rng.uniform(5.2, 7.4), z - j * 1.3, rng.uniform(.22, .36), lin("#ffd27a") * 1.6)


def garden(H, z0, z1, y, zs, rng, pal, calm=False):
    """A rose garden: hedges, arches grown over with flowers, columns and a fountain."""
    H.add(ground(-26, 26, z0 + 6, z1 - 6, 40, 40, lambda x, z: np.clip((np.abs(x) - 7) * .12, 0, 2) + .05 * np.sin(x * 2 + z)), "#4f8a3c", LEAF, (0, y - .02, 0), 0.)
    H.add(ground(-2.5, 2.5, z0 + 6, z1 - 6), "#b98f6e", STONE, (0, y + .10, 0), 0.)
    red, second = pal["thread"], pal["second"]
    for i, z in enumerate(np.arange(z0, z1 - 3, -2.5)):
        for s in (-1, 1):
            hedge(H, s * 3.35, y, z, .9, rng.uniform(.8, 1.1), 2.3, rng, red if i % 2 else "#f4a7b5", share=.07)
            if i % 2 == (s > 0):
                pillar(H, s * 4.9, y, z - .3, 4.4, .30, "#f1dcc6")
                q = rng.normal(0, 1, (70, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True)
                at = q * [.62, .5, .62] + [s * 4.9, y + 5.0, z - .3]
                H.add(leaves(at, q, .17, rng), GREEN, LEAF, (0, 0, 1e-6), 1., 0., 0., (s * 4.9, y, z))
                rosebush(H, at, q, rng, red, .14, .4)
            else:
                tree(H, s * rng.uniform(6.2, 8.5), y, z, rng.uniform(3.6, 5.6), rng, ("#2f7a45", "#3f8a3a", "#c76a86")[rng.integers(0, 3)])
    gates = [(a + b) / 2 for a, b in zip([z0 + 1.5, *zs], zs)]
    for z in gates[::2]:
        q = arch_line(2.9, 3.6, 16, "round")
        line = np.c_[q, np.full(len(q), 0.)]
        H.add(tube(line, .12, 6), "#f4ead8", PLAIN, (0, y, z))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        n = 420
        u = rng.uniform(0, s[-1], n)
        c = np.stack([np.interp(u, s, line[:, k]) for k in range(3)], 1) + [0, y, z]
        d = rng.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        H.add(leaves(c + d * .24, d, .15, rng), GREEN, LEAF, (0, 0, 1e-6), 1., 0., 0., (0, y, z))
        rosebush(H, c + d * .25, d, rng, red, .15, .30)
        rosebush(H, c + d * .25, d, rng, "#f7c3cc", .13, .15)
    zf = z1 - 4.5
    H.add(lathe([(0, 0), (2.2, 0), (2.3, .5), (2.1, .55), (2.0, .3), (0, .3)], 28), "#f1dcc6", STONE, (0, y, zf), 0.)
    H.add(lathe([(0, 0), (.4, 0), (.25, .6), (.3, 1.4), (1.1, 1.75), (1.15, 1.85), (.2, 1.7), (.16, 2.4), (.5, 2.6), (0, 2.6)], 22), "#f1dcc6", STONE, (0, y, zf), 0.)


def city(H, z0, z1, y, zs, rng, pal, calm=False):
    """Between the roofs of a city at night: lit windows, domes, water tanks and wires, the street far below."""
    H.add(ground(-30, 30, z0 + 8, z1 - 20), "#2a2430", STONE, (0, y - 7, 0), 0.)
    tones = ("#8a5a48", "#6f4b52", "#9c6d4d", "#5b4a63", "#a0785a")
    for s in (-1, 1):
        for row, x in ((0, 5.0), (1, 9.4), (2, 14.5)):
            for i, z in enumerate(np.arange(z0 + 3, z1 - (6 + 4 * row), -3.5)):
                w, d, h = 3.6 + row * .6, 3.3, rng.uniform(5.2, 8.6) + row * rng.uniform(.6, 2.6)
                X = s * (x + rng.uniform(-.2, .3))
                g = 1. if row == 0 else 0.
                H.add(box(w, h, d, .05), tones[rng.integers(0, 5)], WINDOWS, (X, y - 7, z), g)
                T = y - 7 + h
                H.add(box(w + .2, .28, d + .2, .05), "#d8b48c", PLASTER, (X, T, z), g, 0., 0., (X, y - 7, z))
                k = rng.integers(0, 5)
                if k == 0:
                    onion(H, X, T + .1, z, rng.uniform(.8, 1.2), (TEAL, "#c8923a")[rng.integers(0, 2)])
                elif k == 1:
                    H.add(rod(.5, .9, 14), "#6d7f86", GLOSS, (X, T + .4, z), g, 0., 0., (X, y - 7, z))
                    H.add(join(*[moved(rod(.04, .5, 5), u, 0, v) for u in (-.3, .3) for v in (-.3, .3)]), "#3a3a40", PLAIN, (X, T + .05, z), g, 0., 0., (X, y - 7, z))
                elif k == 2 and row == 0:
                    for j in range(3):
                        c = ("#efe2c8", pal["thread"], "#6f9aa8")[j]
                        H.add(moved(turned(curtain(.6, .8, 2), 0, 20), -.9 + .8 * j, .4, 0), c, CLOTH, (X, T, z), g, .05, j, (X, y - 7, z))
                    H.add(tube([(X - 1.4, T + 1.2, z), (X, T + 1.12, z), (X + 1.6, T + 1.2, z)], .012, 4), "#c8b89a", PLAIN, (0, 0, 1e-6), g, 0., 0., (X, y - 7, z))
                elif k == 3:
                    H.add(rod(.03, 2.0, 5), "#2a2a30", PLAIN, (X, T, z), g, 0., 0., (X, y - 7, z))
                    H.add(join(*[moved(box(1.1 - .2 * j, .025, .025), 0, 1.2 + .22 * j) for j in range(4)]), "#2a2a30", PLAIN, (X, T, z), g, 0., 0., (X, y - 7, z))
    for i, z in enumerate(np.arange(z0 - 2, z1, -3.8)):
        bulbs(H, -4.2, 4.2, y + 5.4 + .5 * (i % 2), z, 1.0, 11)
        if not calm:
            star(H, rng.uniform(-3.8, 3.8), y + 6.8, z - 1.4, .3, lin("#ffd27a") * 1.6)
    for x, h in ((-7.5, 12), (8.2, 10)):
        H.add(lathe([(.9, 0), (.8, h * .72), (1.1, h * .74), (1.1, h * .78), (.6, h * .78), (.55, h * .92), (0, h * 1.06)], 14), CREAM, PLASTER, (x, y - 5, z1 - 9), 0.)


def desert(H, z0, z1, y, zs, rng, pal, calm=False):
    """Dunes, the ziggurat of Ur and a great low sun."""
    f = lambda x, z: np.clip((np.abs(x) - 2.6) * .28, 0, 3.0) * (1 + .5 * np.sin(z * .32 + np.sign(x) * 1.3)) + .16 * np.sin(x * .9 + z * .5) + .05
    H.add(ground(-34, 34, z0 + 10, z1 - 34, 60, 90, f), "#c4946c", SAND, (0, y, 0), 0.)
    zf = z1 - 13
    for i, (w, h) in enumerate(((17, 3.0), (12.5, 2.4), (8.4, 2.0), (4.4, 1.6))):
        b = y + sum((3.0, 2.4, 2.0)[:i])
        H.add(box(w, h, w * .75, .12), "#c68a54", BRICK, (0, b, zf - 2), 0.)
        H.add(box(w + .3, .22, w * .75 + .3, .05), "#e6b57e", PLASTER, (0, b + h - .1, zf - 2), 0.)
    stair = join(*[moved(box(2.2, .3, .34), 0, i * .3, -i * .30) for i in range(18)])
    H.add(stair, "#e6b57e", PLASTER, (0, y, zf + 6.0), 0.)
    for i, z in enumerate(np.arange(z0, z1 - 2, -3.2)):
        s = (-1) ** i
        palm(H, s * rng.uniform(4.0, 5.2), y + .5, z, rng.uniform(3.6, 5.6), rng, -s * .5)
        if i % 2 == 0:
            q = rng.uniform(-1, 1, (5, 3)) * [1.0, 0, .8] + [-s * 4.0, y + .4, z]
            H.add(many(ball(.4, 7, 5, .7), q, rng.uniform(.5, 1.3, 5)), "#b9804e", STONE, (0, 0, 1e-6), 1., 0., 0., tuple(q.mean(0)))
        else:
            H.add(lathe([(0, 0), (.24, 0), (.42, .35), (.40, .62), (.2, .85), (.2, 1.0), (.28, 1.05), (0, 1.0)], 16), "#b4552b", PLASTER, (-s * 3.5, y + .3, z), 1., 0., 0., None, 1.2)


def sea(H, z0, z1, y, zs, rng, pal, calm=False):
    """Under the water: sand, corals, weed, shoals of fish and light from above."""
    f = lambda x, z: np.clip((np.abs(x) - 3) * .35, 0, 4.5) + .22 * np.sin(x + z * .7) + .12 * np.sin(z * 1.9)
    H.add(ground(-24, 24, z0 + 9, z1 - 24, 44, 60, f), "#c8b184", SAND, (0, y, 0), 0.)
    cols = ("#e8506a", "#f08a4b", "#e8b04a", "#b85aa0", "#f3d3c0")
    for i, z in enumerate(np.arange(z0 + 1, z1 - 6, -1.7)):
        for s in (-1, 1):
            x = s * rng.uniform(2.9, 5.6)
            b, k = y + float(f(np.array(x), np.array(z))) - .1, rng.integers(0, 4)
            c = cols[rng.integers(0, 5)]
            if k == 0:
                for j in range(6):
                    a, h = rng.uniform(0, 6.28), rng.uniform(.8, 1.9)
                    d = np.array([math.cos(a) * .4, 1., math.sin(a) * .4])
                    H.add(tube(curve([(0, 0, 0), d * h * .5 + [.1, 0, 0], d * h], 5), np.linspace(.13, .07, 11), 6), c, WAX, (x, b, z))
                    H.add(ball(.085, 7, 5), c, WAX, tuple(d * h + [x, b, z]), 1., 0., 0., (x, b, z))
            elif k == 1:
                H.add(lathe([(.10, 0), (.12, .3), (.7, .8), (1.0, 1.0), (.98, 1.05), (.6, .95), (0, .55)], 20), c, WAX, (x, b, z), 1., 0., 0., None, rng.uniform(.6, 1.1))
            elif k == 2:
                q = rng.normal(0, .5, (9, 3)) * [1, .3, 1] + [x, b + .15, z]
                H.add(many(ball(.32, 10, 7), q, rng.uniform(.5, 1.3, 9)), c, WAX, (0, 0, 1e-6), 1., 0., 0., (x, b, z))
            for j in range(4):
                h = rng.uniform(1.6, 3.8)
                t = np.linspace(0, 1, 11)[:, None]
                m = np.concatenate([.18 * np.sin(t * 7 + j), t * h, .14 * np.cos(t * 5 + j)], 1)
                w = .10 * np.sin(np.clip(t * 3 + .3, 0, math.pi / 2)) * (1.05 - t)
                P = np.stack([m - [1, 0, 0] * w, m + [1, 0, 0] * w], 1).reshape(-1, 3)
                H.add((P, np.tile([0, .3, .95], (22, 1)), J._grid(11, 2)), "#2f8a5a", LEAF, (x + rng.uniform(-.9, .9), b, z + rng.uniform(-.7, .7)), 1., .14, rng.uniform(0, 6))
    if not calm:
        fish = join(moved(ball(1., 12, 8), s=(.16, .30, .55)), (np.array([[0, 0, .45], [0, .30, .85], [0, -.30, .85], [0, 0, .45], [0, .30, .85], [0, -.30, .85]], float), np.repeat([[1., 0, 0], [-1., 0, 0]], 3, 0), np.array([[0, 1, 2], [3, 5, 4]])))
        for i, z in enumerate(np.arange(z0 - 1, z1 - 4, -3.0)):
            s = (-1) ** i
            q = rng.normal(0, 1, (12, 3)) * [.8, .55, .9] + [s * rng.uniform(3.2, 4.4), y + rng.uniform(3.4, 6.2), z]
            H.add(many(fish, q, rng.uniform(.3, .55, 12), s * 1.1 + rng.normal(0, .12, 12)), cols[i % 4], GLOSS, (0, 0, 1e-6), .5, .20, i * 1.7, tuple(q.mean(0)))


def snow(H, z0, z1, y, zs, rng, pal, calm=False):
    """A frozen lake between white mountains and pines."""
    H.add(ground(-60, 60, z0 + 12, z1 - 12), "#16384a", WATER, (0, y, 0), 0.)
    for s in (-1, 1):
        f = lambda x, z, s=s: np.clip((s * x - 3.9 - .8 * np.sin(z * .4 + s)) * .42, -.4, 30) + np.clip(s * x - 9, 0, 30) ** 1.25 * (.55 + .28 * np.sin(z * .23 + s) + .18 * np.sin(z * .61 + x * .3)) * .8 + .12 * np.sin(x * 2.2) * np.sin(z * 1.7)
        H.add(ground(3 if s > 0 else -30, 30 if s > 0 else -3, z0 + 8, z1 - 30, 44, 70, f), "#e8eef7", SNOW, (0, y, 0), 0.)
        for z in np.arange(z0 + 2, z1 - 12, -1.55):
            x = s * rng.uniform(5.0, 10.5)
            h, b = rng.uniform(2.0, 4.4), y + float(f(np.array(x), np.array(z))) - .1
            H.add(rod(.08 * h ** .5, h * .3, 6), DARKWOOD, WOOD, (x, b, z))
            for j in range(4):
                r, u = h * (.27 - .055 * j), h * (.18 + .20 * j)
                H.add(lathe([(r, 0), (r * .92, .02), (r * .45, h * .15), (0, h * .30)], 11), "#23584a", LEAF, (x, b + u, z), 1., 0., 0., (x, b, z))
                H.add(lathe([(r * .80, h * .055), (r * .42, h * .175), (0, h * .32)], 11), "#f3f7fd", SNOW, (x, b + u, z), 1., 0., 0., (x, b, z))
    for i in range(7):
        x, h = -27 + 9 * i, rng.uniform(9, 17)
        H.add(lathe([(h * .95, 0), (h * .6, h * .36), (h * .5, h * .42), (h * .22, h * .78), (h * .10, h * .9), (0, h)], 9), "#cfd9ea", SNOW, (x, y - .5, z1 - 26 - rng.uniform(0, 5)), 0.)


def space(H, z0, z1, y, zs, rng, pal, calm=False):
    """Among the stars: planets, a ring and stones that float."""
    for i, z in enumerate(np.arange(z0 + 2, z1 - 8, -1.9)):
        s = (-1) ** i
        x, r = s * rng.uniform(3.6, 6.2), rng.uniform(.28, .8)
        q = rng.normal(0, 1, (7, 3)) * [1.4, 2.6, 1.] + [x, y + 2.6, z]
        rock = ball(1., 8, 6)
        rock = (rock[0] * (1 + .22 * np.sin(rock[0] @ np.array([[3.1], [2.3], [4.7]]))), rock[1], rock[2])
        H.add(many(rock, q, rng.uniform(.06, .24, 7)), "#6d6480", STONE, (0, 0, 1e-6), .5, .05, i, tuple(q.mean(0)))
        if i % 3 == 0:
            c = ("#c9764f", "#5b86b8", "#c9a25a", "#8b5fa8")[(i // 3) % 4]
            P, N, I = ball(r * 2.0, 30, 20)
            k = .5 + .5 * np.sin(P[:, 1:2] * 7 / r + np.sin(P[:, :1] * 3))
            H.add((P, N, I), lin(c) * (.55 + .7 * k), PLAIN, (x * 1.12, y + rng.uniform(1.2, 5.8), z), .5, .03, i)
            if i % 2 == 0:
                H.add(turned(lathe([(r * 2.7, 0), (r * 3.2, .02), (r * 4.1, 0), (r * 3.2, -.02), (r * 2.7, 0)], 48), 24, 0, 18), "#e6c79a", CLOTH, (x * 1.12, y + 3.4, z), .5, .03, i)


def arches(H, z0, z1, y, zs, rng, pal, calm=False):
    """A hall of pointed arches on a floor that mirrors, with lamps on long chains."""
    wall, side, stone = ("#2f6a72", "#275a64", "#f0dcb8") if calm else ("#e2c59b", "#d8b98e", "#efe0c6")  # gold letters need a dark hall
    H.add(ground(-9, 9, z0 + 9, z1 - 9), "#1a2f33", WATER, (0, y, 0), 0.)
    for s in (-1, 1):
        H.add(turned(box(z0 - z1 + 18, 11, .5), 0, 90), side, PLASTER, (s * 8.2, y, (z0 + z1) / 2), 0.)
    edges = [(a + b) / 2 for a, b in zip([z0 + 3, *zs], [*zs, z1 - 4])]
    for i, z in enumerate(edges):
        H.add(archway(3.3, 5.0, 16.5, 12.5, .9), wall, PLASTER, (0, y, z), 0.)
        trim(H, 3.36, 5.0, 0, y, z + .47, .10, GOLDC, GOLD, 0.)
        trim(H, 3.75, 5.05, 0, y, z + .47, .05, "#1f7f86", GLOSS, 0.)
        for s in (-1, 1):
            pillar(H, s * 3.75, y, z + .8, 4.9, .27, stone)
            H.add(turned(archway(1.0, 2.6, 3.4, 6.2, .3), 0, -s * 90), wall, PLASTER, (s * 7.8, y, z - 2.6), 0.)
            H.add(box(.12, 4.3, 2.1), "#7a5a34", LATTICE, (s * 7.9, y, z - 2.6), 0.)
            lantern(H, s * 2.95, y + 6.0 + .5 * (i % 2), z - 1.9, 1.35, 6., AMBER, 5., 0.)
        t = np.linspace(0, 2 * math.pi, 9)
        for k in range(2):  # an eight-pointed star over each arch
            a = t[::2][:4] + k * math.pi / 4
            q = np.stack([np.cos(a) * .72, np.sin(a) * .72, np.zeros(4)], 1)
            H.add(tube(np.concatenate([q, q[:1]]), .045, 5), GOLDC, GOLD, (0, y + 11.0, z + .5), 0.)


def street(H, z0, z1, y, zs, rng, pal, calm=False):
    """A street in the rain at night: signs of coloured light, lamps, wires, everything mirrored on the wet ground."""
    H.add(ground(-9, 9, z0 + 9, z1 - 16), "#14181f", WATER, (0, y, 0), 0.)
    neon = (pal["thread"], pal["second"], "#28c8d8", "#ffb03a", "#b04aff")
    for s in (-1, 1):
        for i, z in enumerate(np.arange(z0 + 3, z1 - 14, -3.6)):
            h = rng.uniform(8, 14)
            H.add(box(3.6, h, 3.5, .04), ("#39424f", "#4a3b4a", "#30454a", "#54433a")[rng.integers(0, 4)], WINDOWS, (s * 6.3, y, z))
            H.add(box(.9, .10, 3.3), neon[(i + (s > 0)) % 5], CLOTH, (s * 4.2, y + 2.7, z), 1., 0., 0., (s * 6.3, y, z))
            H.add(box(.05, 1.7, 2.6), lin("#ffc27a") * 1.2, GLOW, (s * 4.49, y + .5, z), 1., 0., 0., (s * 6.3, y, z))
            c, k = lin(neon[(i * 2 + (s > 0)) % 5]) * 3.0, rng.integers(0, 3)
            yy = y + rng.uniform(3.6, 5.6)
            if k == 0:
                H.add(tube(np.array([(s * 4.2, yy, z - .8), (s * 3.6, yy, z - .8), (s * 3.6, yy + 2.2, z - .8), (s * 4.2, yy + 2.2, z - .8)]), .05, 5, True), c, GLOW, foot=(s * 6.3, y, z))
                H.add(many(box(.34, .06, .06), [(s * 3.9, yy + .35 + .38 * j, z - .8) for j in range(5)]), c, GLOW, foot=(s * 6.3, y, z))
            elif k == 1:
                q = np.array(J.HEART if not calm else [(math.cos(a), math.sin(a), 0) for a in np.linspace(0, 6.28, 30)[:-1]]) * .55 + [s * 3.75, yy + .8, z - .6]
                H.add(tube(q, .05, 5, True), c, GLOW, foot=(s * 6.3, y, z))
            else:
                H.add(tube(curve([(s * 4.3, yy, z - .6), (s * 3.4, yy + .3, z - .6), (s * 3.9, yy + .9, z - .6), (s * 3.3, yy + 1.5, z - .6), (s * 4.2, yy + 1.9, z - .6)], 8), .05, 5), c, GLOW, foot=(s * 6.3, y, z))
            H.lamp((s * 3.5, yy + .8, z - .5), neon[(i * 2 + (s > 0)) % 5], 3.4)
            if i % 2 == (s > 0):
                H.add(tube(curve([(0, 0, 0), (0, 3.2, 0), (-s * .15, 4.4, 0), (-s * .9, 4.7, 0)], 6), .06, 6), "#20242a", GLOSS, (s * 3.25, y, z + 1.4))
                H.add(ball(.17, 10, 7), lin("#ffd9a0") * 3., GLOW, (s * 2.4, y + 4.55, z + 1.4), 1., 0., 0., (s * 3.25, y, z + 1.4))
                H.lamp((s * 2.4, y + 4.4, z + 1.4), WARM, 4.)
    for z in np.arange(z0, z1 - 4, -2.7):
        d = rng.uniform(.5, 1.1)
        H.add(tube([(x, y + 8.2 + rng.uniform(-.1, .1) - d * (1 - (x / 4.6) ** 2), z + .3 * x / 4.6) for x in np.linspace(-4.6, 4.6, 12)], .015, 4), "#101216", PLAIN, grow=0.)


def heart(H, z0, z1, y, zs, rng, pal, calm=False):
    """Hearts inside hearts, a tunnel that beats."""
    h = np.array(J.HEART)
    n = int((z0 - z1 + 12) / 1.35)
    for i in range(n):
        z, k = z0 + 1 - i * 1.35, 5.6 + .35 * math.sin(i * .8)
        q = h * k + [0, y + 4.6, z]
        H.add(tube(q, .24, 8, True), (pal["thread"], "#f6d6d2", "#a8142c", "#f09aa6")[i % 4], (GLOSS, CLOTH, GLOSS, CLOTH)[i % 4], grow=1., foot=(0, y + 3.4, z))
        if i % 2 == 0:
            H.add(tube(h * (k + .42) + [0, y + 4.6, z - .5], .05, 5, True), lin("#ffb36b") * 2.4, GLOW, grow=.5, foot=(0, y + 3.4, z))
    for i, z in enumerate(np.arange(z0, z1 - 8, -1.6)):
        cloud(H, rng.uniform(-3.4, 3.4), y - 2.7, z, rng.uniform(1.1, 1.7), rng, "#ffd9d6", 0.)
        H.lamp((0, y + 6.5, z), "#ff8a7a", 1.4)


# name: (builder, its light, height of the ground against the others, height of the words above it, water at the foot (ripple, how much it mirrors, least), dust [(kind, size, fall, drift, colour, how many)], stuff of its words, Arabic name)
SCALE = .80  # places are built at their own size and stand this much smaller round the words


def build(name, z0, z1, y, zs, rng, pal, calm=False):
    """The things of a place as a Heap, on the ground y between z0 and z1."""
    H = J.Heap()
    PLACES[name][0](H, z0 / SCALE, z1 / SCALE, 0., [z / SCALE for z in zs], rng, pal, calm)
    H.shrink(SCALE, y)
    return H


PLACES = {
    "room": (room, sky("#1a0f1c", "#5a2a1c", "#1a0c08", "#ffbf7a", 2.6, (.5, .85, .55), amb=.95, fog=(0.009, 14., 0.00), gnd="#6a3218", expo=1.05), 0., 2.0, None, [(1, .035, .06, .25, "#ffcf8a", 160)], ("gold", "wax", "book"), "منضدة الشموع"),
    "alley": (alley, sky("#1f3f8c", "#e89a8c", "#4a3a4a", "#ffc79a", 2.1, (.55, .75, .5), (.1, .12, -1), .05, clouds=.8, amb=1.15, fog=(0.012, 10., 0.08), expo=1.08, warm=.4), 0., 2.3, None, [(1, .035, .05, .3, "#ffe0b0", 160)], ("gold", "gloss", "glow"), "دربونة بغدادية"),
    "river": (river, sky("#3d4a86", "#ff9a62", "#26364a", "#ffb070", 3.2, (.35, .42, .75), (.10, .13, -1), .085, clouds=.9, amb=1.05, fog=(0.009, 12., 0.13)), 0., 2.5, (1., 1., .16), [(1, .04, .02, .35, "#ffd9a0", 130)], ("gold", "gloss", "glow"), "دجلة والنخيل"),
    "clouds": (clouds, sky("#3a7cc8", "#ffbfc4", "#f3a9a4", "#fff0dc", 3.0, (.5, .8, .45), (.12, .30, -1), .075, 0., clouds=.35, amb=1.15, fog=(0.013, 9., 0.00)), 14., 1.6, None, [(1, .05, .03, .4, "#ffffff", 110)], ("gloss", "gold", "tile"), "فوك الغيوم"),
    "garden": (garden, sky("#3f8ed8", "#ffdcd0", "#5a7a4a", "#ffe2ba", 3.6, (.5, .8, .45), (.1, .16, -1), .05, clouds=.8, amb=1.05, fog=(0.012, 9., 0.05)), 2., 2.4, None, [(2, .075, .45, .5, "#e2476a", 120), (1, .035, .05, .3, "#ffe7c0", 90)], ("flower", "gold", "gloss"), "حديقة الورد"),
    "city": (city, sky("#0d1636", "#3f3466", "#120f22", "#a9bdf0", 1.5, (-.45, .8, .45), (.16, .34, -1), .085, 1., stars=1., clouds=.25, amb=1.15, fog=(0.011, 10., 0.04), expo=1.12, warm=.4), 9., 1.6, None, [(1, .03, .03, .3, "#ffcf8a", 90)], ("glow", "gold", "gloss"), "سطوح المدينة بالليل"),
    "desert": (desert, sky("#5a6fae", "#ffb07a", "#b06a3e", "#ffbe82", 3.5, (.55, .5, .65), (.14, .17, -1), .10, clouds=.5, amb=1.0, fog=(0.008, 13., 0.10)), 1., 2.4, None, [(1, .03, .03, 1.3, "#ffd7a0", 220)], ("stone", "gold", "wood"), "صحراء أور والزقورة"),
    "sea": (sea, sky("#2aa6ac", "#0f6a7c", "#07303f", "#bff5ea", 2.3, (.2, 1., .25), amb=1.15, fog=(0.024, 3.5, 0.00), expo=1.05, warm=-.6), -13., 2.8, None, [(6, .085, -.55, .25, "#d8fffa", 150), (1, .03, .02, .2, "#c8fff4", 110)], ("ice", "gloss", "gold"), "جوّه البحر"),
    "snow": (snow, sky("#4a74bd", "#ffbdb4", "#7d97bd", "#ffd9c0", 2.9, (.55, .55, .6), (-.12, .15, -1), .06, clouds=.7, amb=1.1, fog=(0.010, 11., 0.08), warm=.2), 0., 2.5, (.35, 1., .20), [(3, .05, .55, .45, "#ffffff", 420)], ("ice", "gloss", "gold"), "بحيرة الثلج"),
    "space": (space, sky("#060818", "#1d1440", "#0a0a20", "#ffe1b8", 3.0, (.7, .5, .55), (.16, .32, -1), .10, 2., stars=1.4, amb=1.7, fog=(0.003, 20., 0.00), expo=1.15, warm=.2), 20., 2.4, None, [(5, .10, .02, .12, "#fff0d0", 160)], ("glow", "gold", "ice"), "بين النجوم"),
    "arches": (arches, sky("#3f86b8", "#ffd9b4", "#5a4530", "#ffd49a", 3.0, (.45, .9, .55), (.05, .14, -1), .05, clouds=.6, amb=.95, fog=(0.011, 9., 0.04)), 0., 2.6, (.12, .8, .10), [(1, .035, .04, .25, "#ffe2b0", 200)], ("gold", "tile", "glow"), "قاعة الأقواس"),
    "street": (street, sky("#0b1a26", "#1f4a56", "#0a1418", "#9fd0e0", .9, (-.35, .9, .4), stars=0., clouds=.5, amb=1.25, fog=(0.014, 7., 0.10), expo=1.15, warm=-.5), 0., 2.6, (.55, 1., .12), [(4, .40, 11., .1, "#bfe6ee", 420)], ("glow", "gloss", "tile"), "شارع المطر"),
    "heart": (heart, sky("#7a1230", "#ff9a94", "#c23a4e", "#ffd0b8", 2.7, (.4, .75, .6), (0., .05, -1), .05, amb=1.2, fog=(0.014, 9., 0.00)), 8., 3.3, None, [(2, .085, .5, .5, "#ff5a72", 220)], ("gloss", "gold", "flower"), "نفق القلوب"),
}
CALM = ("arches", "clouds", "space", "river", "snow", "sea", "desert", "garden")  # places for the Quran
