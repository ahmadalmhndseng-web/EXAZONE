"""Style 24: a flight through real miniature sets. The words are solid things in a night shop, before its window, in a present, in a photo studio and behind the screen of a telephone;
the camera goes from one place into the next through something that stands there, and at the end it comes out of a small telephone on the counter where it began.

This side plans the film: where every word stands, how the camera goes, and which part of the flight (leg) needs which sets. The pictures are made by Blender (diorama_shoot), a separate
program, and kept in the project's work folder, so that a film that was stopped goes on where it was and a change makes only its own part again."""
import functools
import json
import math
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from mfs_core import jsonio, paths
from mfs_core.errors import StudioError

from . import brand_scenes as B
from . import diorama_path as Q
from . import diorama_type as D

KINDS, COLOURS = ("film",), ("letters", "main", "second", "gold")
PLACES = {"shop": "دكان بالليل", "street": "واجهة الدكان", "gift": "هدية تنفتح", "studio": "استوديو تصوير", "screen": "داخل شاشة التلفون"}
NEXT = {"shop": ("street", "screen", "studio"), "street": ("gift", "studio"), "gift": ("studio",), "studio": ("screen",), "screen": ("shop",)}  # where one can go from a place
STUFF = {"letters": ("cream", "side"), "main": ("side", "cream"), "second": ("candy", "cream"), "gold": ("coin", "side"), "glow": ("glow", "gold")}
ACTS = ("bounce", "fall", "leave", "shiver")
PHONE = {"studio": ((6, .9, .35), 1.), "shop": ((1.5, -.7, .84), .25)}  # where the telephone stands through whose screen one gets into "screen", and how large that set is in it
HOME = ((0, -8.4, 3.35), (0, 1, 3.2))  # the picture a film begins and ends with
SPAN = {"shop": 1.7, "street": 1.4, "gift": 1.5, "studio": 1.5, "screen": 1.5}  # seconds a place needs at least
QUALITY = {"preview": (24, .05), "final": (16, .05)}  # rays for a point at most, and the noise that may be left
# (x, y, z, size, widest, what it stands on) of the rows of words in a place, by their number
ROWS = {
    "shop": {1: [(0, .7, 3.62, 1.2, 3.5, 0)], 2: [(0, .7, 3.62, 1.1, 3.4, 0), (-.52, -1.1, .82, 1., 2.3, 0)], 3: [(.05, .7, 3.62, 1., 3.3, 0), (-.1, .7, 2.3, .95, 3.2, 0), (-.52, -1.1, .82, 1., 2.3, 0)],
             4: [(.25, .7, 5., 1.05, 2.6, 0), (.05, .7, 3.62, 1., 3.3, 0), (-.1, .7, 2.3, .95, 3.2, 0), (-.52, -1.1, .82, 1., 2.3, 0)]},
    "street": {1: [(.5, -.7, 5.34, 1.1, 3.5, 0)], 2: [(.5, -.7, 5.34, 1., 3.5, 0), (.75, -3., .4, 1.1, 3.1, "stone")], 3: [(.5, -.7, 5.34, 1., 3.5, 0), (1.5, -2., .9, .85, 2.7, "stone"), (.6, -3., .4, 1.05, 3., "stone")]},
    "gift": {1: [(0, -.1, .75, 1., 2.4, 0)], 2: [(0, -1.3, 2.4, 1., 2.8, 0), (0, -.1, .75, 1., 2.4, 0)], 3: [(-.75, -2.6, .36, .85, 1.9, "stone"), (0, -1.3, 2.4, 1., 2.8, 0), (0, -.1, .75, 1., 2.4, 0)]},
    "studio": {1: [(.2, -.47, 1.79, 1.15, 2.5, 0)], 2: [(.2, -.47, 1.79, 1.15, 2.5, 0), (.35, -1.5, .86, 1.15, 2.5, "ink")], 3: [(.2, -.47, 1.79, 1.15, 2.5, 0), (.35, -1.5, .86, 1.15, 2.5, "ink"), (6, -.9, .85, 1., 2.6, ("ink", .85))]},
    "screen": {1: [(0, 5.95, 1.6, 1.1, 2.4, 0)], 2: [(0, 6.7, 2.75, 1.05, 2.5, ("side", 1.15)), (0, 5.95, 1.6, 1.05, 2.4, 0)], 3: [(0, 6.7, 2.75, 1.05, 2.5, ("side", 1.15)), (0, 5.95, 1.6, 1., 2.4, 0), (0, 4.25, .8, .8, 1.75, 0)]},
}
MOST = {k: max(v) for k, v in ROWS.items()}


# --- the plan of a film ------------------------------------------------------------------------------------------------

def _spans(L):
    P = L["places"]
    end = L["end"] - L["start"]
    return [(q["start"], P[i + 1]["start"] if i + 1 < len(P) else end) for i, q in enumerate(P)]


def loops(L):
    """The last place is the first one again, with the words the film began with."""
    return len(L["places"]) > 1 and bool(L["places"][-1].get("again"))


def groups(L, i):
    """The words of place i as [[index, ...] of a group, ...] in the order they come."""
    out = {}
    for k, w in enumerate(L["words"]):
        if w["place"] == i:
            out.setdefault(w.get("group", 0), []).append(k)
    return [out[g] for g in sorted(out)]


def _phone_word(L, i, ids):
    """Whether the last row of a studio stands at the foot of the large telephone, where the camera goes next."""
    P, (a, b) = L["places"], _spans(L)[i]
    if P[i]["place"] != "studio" or i + 1 == len(P) or ids is not groups(L, i)[-1] and ids != groups(L, i)[-1]:
        return False
    rows = sorted({L["words"][k].get("row", 0) for k in ids})
    t = min(L["words"][k]["t"] for k in ids if L["words"][k].get("row", 0) == rows[-1])
    return len(rows) > 1 and a + .4 <= t <= b - .6


def lay(L):
    """[(place, {"text", "at", "size", "come", "go", ...}), ...]: every word where it stands, in the measure of its set."""
    out, font, P, S = [], L["font"], L["places"], _spans(L)
    last = len(P) - 1
    for i, q in enumerate(P):
        a, b = S[i]
        G = groups(L, i) or (groups(L, 0)[:1] if i == last and loops(L) else [])
        for g, ids in enumerate(G):
            W = [L["words"][k] for k in ids]
            rows = sorted({w.get("row", 0) for w in W})
            n, foot = len(rows), _phone_word(L, i, ids) if W[0]["place"] == i else False
            T = ROWS["studio"][3][:n - 1] + ROWS["studio"][3][-1:] if foot else ROWS[q["place"]][min(n, 2 if q["place"] == "studio" else 9)]
            t_next = min(L["words"][k]["t"] for k in G[g + 1]) if g + 1 < len(G) else None
            for r in range(min(n, len(T))):  # more rows than there is room for share the last one
                x, y, z, size, fit, stand = T[r]
                line = [w for w in W if min(rows.index(w.get("row", 0)), len(T) - 1) == r]
                box = [D.pieces(w["text"], w.get("font", font))["box"] for w in line]
                size *= max(w.get("scale", 1.) for w in line)
                wide = [v[2] - v[0] for v in box]
                size = min(size, fit / (sum(wide) + .30 * (len(line) - 1)))
                right = D.rtl(line[0]["text"])
                left = x - size * (sum(wide) + .30 * (len(line) - 1)) / 2
                order = list(range(len(line)))[::-1] if right else list(range(len(line)))
                for k in order:
                    w = line[k]
                    m = w.get("stuff") or ("glow" if q["place"] == "gift" and r == min(n, len(T)) - 1 else "main" if r == min(n, len(T)) - 1 and n > 1 and q["place"] in ("shop", "street") or foot and r == min(n, len(T)) - 1 else
                                           "second" if q["place"] == "studio" and r else "second" if q["place"] == "screen" and g % 2 and r == 0 else "letters")
                    p = {"text": w["text"], "font": w.get("font", font), "at": [round(left + size * wide[k] / 2 - size * (box[k][0] + box[k][2]) / 2, 4), y, z], "size": round(size, 4), "m": STUFF[m], "come": round(w["t"] - .06, 3), "row": r, "t": w["t"]}
                    left += size * (wide[k] + .30)
                    if stand:
                        p["stand"], p["tall"] = (stand, None) if isinstance(stand, str) else stand
                    if q["place"] == "gift" and r == min(n, len(T)) - 1:
                        p |= {"turn": (-.85, 0, 0), "come": round(w["t"] - .08, 3)}
                    act = w.get("act")
                    if i == 0 and g == 0 or W[0]["place"] != i:  # the sentence a film opens with stands there from the first picture
                        first = w is min(W, key=lambda v: v["t"])
                        p["come"] = None
                        if first and i == 0 and loops(L) and w["t"] < .45 and len(W) > 1:
                            p |= {"come": round(w["t"] - .2, 3), "how": "drop"}
                        elif first and i != 0 and L["words"][ids[0]]["t"] < .45 and len(W) > 1:
                            continue  # the word the film begins with falls into the picture again
                        elif i == 0:
                            act = act or "bounce"
                    if act and i == W[0]["place"]:
                        p["act"] = {"kind": act, "at": round(w["t"] + (.42 if act == "fall" else .02), 3)}
                    if t_next is not None:
                        p["go"] = round(t_next - .16, 3)
                    if q["place"] == "gift" and r < min(n, len(T)) - 1:
                        o = opens(L, i)
                        p["go"] = round(o - .03 if r == min(n, len(T)) - 2 else o + .35, 3)
                    out.append((i, p))
    return out


def opens(L, i):
    """The second at which the present opens: with its last row."""
    ids, (a, b) = groups(L, i)[-1], _spans(L)[i]
    row = max(L["words"][k].get("row", 0) for k in ids)
    return max(a + .05 if len({L["words"][k].get("row", 0) for k in ids}) == 1 else a + .35, min(L["words"][k]["t"] for k in ids if L["words"][k].get("row", 0) == row) - .1)


def _said(L, i, but=None):
    """The second of the last word of place i (but: words that do not count)."""
    return max([L["words"][k]["t"] for g in groups(L, i) for k in g if k not in (but or ())], default=_spans(L)[i][0] - .3)


def _foot(L, i):
    """The words at the foot of the large telephone of studio i."""
    G = groups(L, i)
    if not G or not _phone_word(L, i, G[-1]):
        return []
    row = max(L["words"][k].get("row", 0) for k in G[-1])
    return [k for k in G[-1] if L["words"][k].get("row", 0) == row]


def _pan(L, i):
    """The second at which the camera of a studio turns to the large telephone."""
    a, b = _spans(L)[i]
    foot = _foot(L, i)
    t = _said(L, i, foot) + .38
    return max(t, min(L["words"][k]["t"] for k in foot) - .2) if foot else min(max(a + .45, b - .8, t), b - .05)


def keys(L):
    """The way of the camera: [{"t", "place", "eye", "look"}], each in the measure of its set."""
    K, P, S = [], L["places"], _spans(L)
    land = [-9.]  # when the camera has arrived where it is
    add = lambda t, i, eye, look: K.append({"t": t, "place": i, "eye": eye, "look": look})

    def go(i, u0, v0, seen=None):
        """The time of a way out of place i, whose usual beginning and end are u0 and v0 from the first word of the next: later when the last word was only just said."""
        b = S[i][1]
        u = max(b + u0, (_said(L, i) if seen is None else seen) + .28, land[0] + .08)
        v = max(b + v0, u + .5 * (v0 - u0))
        land[0] = v
        return lambda x: u + (x - u0) / (v0 - u0) * (v - u)
    for i, q in enumerate(P):
        (a, b), to, came = S[i], P[i + 1]["place"] if i + 1 < len(P) else None, P[i - 1]["place"] if i else None
        if q["place"] == "shop":
            if not came:
                add(a - .4, i, *HOME); add(a, i, *HOME)
                land[0] = a
            t0 = land[0]
            if to == "street":
                f = go(i, -1.05, .05)
                if f(-1.05) - t0 > .9:
                    add(t0 + (f(-1.05) - t0) * .5, i, (.12, -8.6, 3.33), (0, 1, 3.2))
                add(f(-1.05), i, (.3, -9.3, 3.25), (0, 1, 3.15)); add(f(-.5), i, (.1, -11.2, 2.9), (0, 1, 2.6)); add(f(.05), i + 1, (1., -11.5, 3.9), (1., 0, 3.6))
            elif to == "screen":
                f = go(i, -.75, .33)
                add(f(-.75), i, (.1, -8.2, 3.3), (.05, 1, 3.15)); add(f(-.42), i, (.9, -6.2, 2.8), (1., .5, 2.6)); add(f(-.12), i + 1, (0, -4.6, 3.), (0, 5, 2.45)); add(f(.1), i + 1, (0, -1.3, 3.2), (0, 6, 2.9))
            elif to:
                add(max(t0 + .05, b - .4), i, (0, -8.1, 3.3), (0, 1, 3.15)); add(b + .05, i, (-.1, -6.4, 2.6), (-.2, 1, 2.4))
            elif loops(L):
                add(max(b, t0 + .05), i, *HOME); add(max(b, t0 + .05) + .4, i, *HOME)
            else:
                add(b, i, (0, -7.9, 3.35), (0, 1, 3.2))
        elif q["place"] == "street":
            if to == "gift":
                f = go(i, -.4, .55)
                add(f(-.4), i, (1.15, -12.3, 3.7), (1., 0, 3.5)); add(f(.1), i, (5., -12.2, 3.4), (6.2, -3.2, 2.)); add(f(.55), i + 1, (0, -8.4, 3.7), (0, -.6, 1.5))
            elif to:
                add(max(land[0] + .1, b - .4), i, (1.1, -12.1, 3.75), (1., 0, 3.5)); add(b + .05, i, (1., -9.8, 4.1), (1., 0, 3.9))
            else:
                add(b, i, (1.15, -12.3, 3.7), (1., 0, 3.5))
        elif q["place"] == "gift":
            o = opens(L, i)
            if o > land[0] + .25:
                add(o - .05, i, (.1, -8.2, 3.7), (0, -.6, 1.5))
            add(o + .3, i, (0, -4.9, 6.), (0, 0, 1.1)); add(max(o + .55, min(o + .8, b - .12)), i, (0, -2.9, 4.4), (0, 0, .9))
            add(max(b + .12, o + .8), i, (0, -1.4, 2.6) if to else (0, -2.8, 4.3), (0, .1, .8) if to else (0, 0, .9))
        elif q["place"] == "studio":
            add(a - .28, i, (-.9, -9., 3.3), (-.05, 0, 2.7)); add(a + .05, i, (-.75, -8.7, 3.3), (-.05, 0, 2.7))
            if to:
                p = _pan(L, i)
                h = max(p + .42, b - .15, *(L["words"][k]["t"] + .45 for k in _foot(L, i)))  # the word at the foot of the telephone is read before one goes in
                v = h + .5
                add(p - .10, i, (.25, -7.7, 3.2), (.1, 0, 2.6)); add(p + .30, i, (5.5, -8.8, 3.3), (5.75, 0, 3.1)); add(h, i, (6, -7.6, 3.35), (6, 1, 3.1)); add(h + .30, i + 1, (0, -1.3, 3.2), (0, 6, 2.9))
                land[0] = v
            else:
                add(b, i, (.25, -7.7, 3.2), (.1, 0, 2.6))
        else:
            low = max((len({L["words"][k].get("row", 0) for k in g}) for g in groups(L, i)), default=1) > 2  # three rows: the camera looks lower
            Z = lambda z, y: (z - .2, y - .5) if low else (z, y)
            put = lambda t, x, e, z, y: add(t, i, (x, e, Z(z, y)[0]), (0, 6, Z(z, y)[1]))
            t0 = land[0]
            put(t0, 0, .12, 3.15, 2.75)
            f = go(i, -.6, .4) if to else None
            d = (f(-.6) if to else b) - t0
            put(t0 + .37 * d, .1, .5, 3.1, 2.6); put(t0 + .72 * d, .12, .8, 3.05, 2.5)
            if to:
                put(f(-.6), 0, -1., 3., 2.45); add(f(-.38), i, (0, -4.6, 3.), (0, 5, 2.45)); add(f(0), i + 1, (.9, -6.2, 2.8), (1., .5, 2.6)); add(f(.4), i + 1, *HOME)
            else:
                put(b, .1, .9, 3., 2.45)
    out = []
    for q in sorted(K, key=lambda q: q["t"]):  # in a place that is too short two keys can meet
        if out and q["t"] - out[-1]["t"] < .05:
            q = {**q, "t": out[-1]["t"] + .05}
        out.append({**q, "t": round(q["t"], 4)})
    return out


def flashes(L):
    """The seconds at which light hides that the next place stands somewhere else."""
    P = L["places"]
    return [round(q["start"] - .03, 3) for p, q in zip(P, P[1:]) if q["place"] == "studio"]


def through(k, place):
    """A key of the camera in front of a telephone, in the measure of what is behind its screen."""
    at, n = PHONE[place]
    f = lambda v: tuple((a - b) / n for a, b in zip(v, at))
    return {**k, "eye": f(k["eye"]), "look": f(k["look"]), "n": 1 / n}


def coin(L, i):
    """How much is left of the coin in place i: all of it at the start and at the end, a sickle in between."""
    n = len(L["places"])
    return 1. if i == 0 or L["places"][i]["place"] == "shop" and i == n - 1 else round(1 - 1.65 * i / max(1, n - 2 if L["places"][-1]["place"] == "shop" and n > 2 else n - 1), 2)


def legs(L, fps):
    """The parts of the flight as jobs without size: each has its sets, words, the bag, the camera and its frames."""
    P, S, K, W = L["places"], _spans(L), keys(L), lay(L)
    total = int(round((L["end"] - L["start"]) * fps))
    chain, i = [], 0  # places that stand together: a shop with the street and the present before it, or a studio; a screen belongs to what is on both sides of it
    while i < len(P):
        j = i
        while j + 1 < len(P) and P[j + 1]["place"] in ("street", "gift"):
            j += 1
        chain.append([k for k in range(i, j + 1)])
        i = j + 1
    out, marks = [], [("mark", L["mark"])] if L.get("mark") else []
    for c in chain:
        kind = P[c[0]]["place"]
        before = c[0] - 1 if kind == "shop" and c[0] else None
        after = c[-1] + 1 if c[-1] + 1 < len(P) and P[c[-1] + 1]["place"] == "screen" else None
        sets, where = [], {}
        if kind != "screen":
            for k in c:
                at = {"shop": (0, 0, 0), "street": (0, -12, -1.2), "gift": (6.4, -15.2, -1.2), "studio": (0, 0, 0)}[P[k]["place"]]
                where[k] = len(sets)
                sets.append({"set": P[k]["place"], "at": at, "size": 1, "coin": coin(L, k), "stage": k, **({"opens": opens(L, k)} if P[k]["place"] == "gift" else {}), **(dict(marks) if P[k]["place"] == "street" else {})})
            at, n = PHONE[kind]
            q = {"set": "screen", "at": at, "size": n, "through": (3, 6)}
            if (s := after if after is not None else before) is not None:
                q |= {"runs": S[s][0], "coin": coin(L, s), "stage": s}
            if after is None:
                q["dark"] = -9 if before is None else round(S[c[0]][0] + .05, 3)
            for s in (before, after):
                if s is not None:
                    where[s] = len(sets)
            sets.append(q)
            cam = [{**k, "set": where[k["place"]]} for k in K if k["place"] in where]
        else:
            where[c[0]] = 0
            sets.append({"set": "screen", "at": (0, 0, 0), "size": 1, "coin": coin(L, c[0]), "runs": S[c[0]][0], "stage": c[0]})
            a = next(n for n, k in enumerate(K) if k["place"] == c[0])
            z = max(n for n, k in enumerate(K) if k["place"] == c[0])
            near = lambda q, i: [through(k, P[i]["place"]) for k in q if k["place"] == i]  # the way goes on as it does outside
            cam = [{**k, "set": 0} for k in near(K[max(0, a - 2):a], c[0] - 1) + K[a:z + 1] + near(K[z + 1:z + 3], c[0] + 1)]
        cam = [{a: v for a, v in k.items() if a != "place"} for k in cam]
        out.append({"places": c, "sets": sets, "where": where, "words": [{**w, "set": where[i]} for i, w in W if i in where], "bag": bag(L, c, before, after, where) if L.get("bag", True) else [], "camera": cam,
                    **({"sky": "#f7c9c0", "air": .45} if kind == "studio" else {})})
    # where one leg hands over to the next: under a flash, or while the eye is close to the glass
    first = 0
    for n, l in enumerate(out):
        l["first"] = first
        if n + 1 == len(out):
            l["last"] = total - 1
            break
        nxt = P[out[n + 1]["places"][0]]
        if nxt["place"] == "studio":
            cut = math.ceil((nxt["start"] - .03) * fps)
        else:
            inside = l if P[l["places"][0]]["place"] == "screen" else out[n + 1]
            s, w = inside["places"][0], Q.way(inside["camera"], inside["sets"])
            y = lambda f: Q.along(*w, f / fps)[1]
            span = range(max(first + 1, math.floor((S[s][0] - .3) * fps)), min(total, math.ceil((S[s][1] + .4) * fps)))
            cut = next((f for f in span if y(f) > -1.25), first + 1) if inside is not l else next((f for f in reversed(span) if y(f) > -1.25), first) + 1
        l["last"] = max(first, cut - 1)
        first = l["last"] + 1
    return [l for l in out if l["last"] >= l["first"]]


def bag(L, c, before, after, where):
    """The customer, a small shopping bag that comes along: [{"t", "set", "at", "size", "hop"}] for one leg."""
    P, S, out = L["places"], _spans(L), []
    add = lambda t, i, at, size=1., **k: out.append({"t": round(t, 3), "set": where[i], "at": at, "size": size, **k})
    counter = (.87, -.8, .82)

    def leave(s):  # out of the screen
        b = S[s][1]
        add(b - .78, s, (-1.3, 3.3, 0)); add(b - .48, s, (-1.9, -1.4, 0), hop=1.)

    def enter(s, t):  # into the screen
        add(t, s, (-.95, 2.4, 0), hop=1.6); add(t + .6, s, (-1.3, 3.3, 0))
    kind = P[c[0]]["place"]
    if kind == "screen":
        s = c[0]
        enter(s, _pan(L, s - 1) + .58 if s and P[s - 1]["place"] == "studio" else S[s][0] - .15)
        if s + 1 < len(P):
            leave(s)
            add(S[s][1] - .1, s, (-2.5, -.4, 0), 2.)
    elif kind == "studio":
        i, (a, b) = c[0], S[c[0]]
        add(a - 1, i, (2.35, -.9, 0))
        if after is not None:
            p = _pan(L, i)
            add(max(a - .5, p - .4), i, (2.35, -.9, 0)); add(p + .23, i, (4.6, -1.4, 0)); enter(after, p + .58)
    else:
        i, (a, b) = c[0], S[c[0]]
        if before is not None:
            leave(before)
            add(a - .1, i, counter, .5, hop=1.2)
        else:
            add(a - .5, i, counter, .5)
        said = [L["words"][k]["t"] for g in groups(L, i) for k in g]
        end = b - .65 if len(c) > 1 else b - .5 if after is not None else b + 1
        for t in sorted({said[0], said[-1]} if said else ()):
            if out[-1]["t"] < t < end - .3:
                add(t, i, counter, .5, jump=1)
        add(max(end, out[-1]["t"] + .02), i, counter, .5)
        if len(c) > 1:
            i, (a, b) = c[1], S[c[1]]
            add(out[-1]["t"] + .05, i, (3.1, -2.2, 0)); add(max(a + .4, b - 1.4), i, (3.1, -2.2, 0)); add(max(a + .9, b - .2), i, (3.9, -4.4, 0))
        elif after is not None:
            enter(after, S[after][0] - .15)
    return out


# --- colours and pictures of the client ----------------------------------------------------------------------------------

def _mix(a, b, k): return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def palette(c):
    """The colours of the sets that follow the client's."""
    m, s, g, l = c["main"], c["second"], c["gold"], c["letters"]
    return {"cream": f"{l}/type:.16", "side": f"{m}/type:.14", "candy": f"{s}/type:.2", "coin": f"{g}/metal", "gold": f"{g}/metal", "ribbon": f"{g}/satin", "night": _mix(m, "#07060f", .80), "night2": _mix(m, "#04030a", .86) + "/gloss",
            "step": _mix(m, "#101028", .52) + "/satin", "pink": _mix(s, "#e8c0cc", .25) + "/gloss"}


@functools.lru_cache(maxsize=8)
def outline(path):
    """The client's product as a body: its outline (one high, foot at 0) and where its picture lies on it."""
    px = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if px is None:
        raise StudioError(f"Cannot read the picture of the product: {path}")
    h, w = px.shape[:2]
    a = px[..., 3] if px.ndim == 3 and px.shape[2] == 4 else np.full((h, w), 255, np.uint8)
    a = (cv2.GaussianBlur(a, (0, 0), max(h, w) / 500) > 127).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    if n < 2:
        raise StudioError("The picture of the product is empty")
    a = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)  # one thing that stands by itself
    a = cv2.erode(np.pad(a, 1), np.ones((3, 3)))[1:-1, 1:-1]
    ys = np.where(a.any(1))[0]
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    xs = np.where(a.any(0))[0]
    mid, tall = (xs.min() + xs.max() + 1) / 2, y1 - y0
    lines = []
    for q in cv2.findContours(a, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        q = cv2.approxPolyDP(q, max(1., tall / 700), True)[:, 0].astype(float)
        if len(q) > 3 and cv2.contourArea(q.astype(np.float32)) > tall * tall * 4e-4:
            lines.append([[round((x + .5 - mid) / tall, 4), round((y1 - y - .5) / tall, 4)] for x, y in q])
    return {"file": path, "lines": lines, "map": [round(tall / w, 6), round(tall / h, 6), round(mid / w, 6), round(1 - y1 / h, 6)]}


# --- Blender ---------------------------------------------------------------------------------------------------------------

def blender():
    """The Python that has Blender in it, or an error that says how to get it."""
    p = Path(os.environ.get("MFS_BLENDER") or paths.BLENDER / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    if not p.exists():
        raise StudioError("Style 24 (diorama) is drawn by Blender, which is not installed. Install it once with: mfs setup --blender (about 430 MB to load, 1.3 GB on disk). It stays apart from the studio")
    return str(p)


def _code():
    d = Path(__file__).parent
    return jsonio.digest([(d / f"diorama_{n}.py").read_text(encoding="utf-8") for n in ("kit", "path", "sets", "shoot")])


def jobs(L, fps, folder, files=None):
    """The legs of a film with all that Blender needs but the size, each with the folder its pictures are kept in."""
    files, out = files or {}, []
    for l in legs(L, fps):
        texts = {(w["text"], w["font"]) for w in l["words"]}
        q = {**{k: v for k, v in l.items() if k not in ("places", "where")}, "fps": fps, "palette": palette(L["colors"]), "letters": {f"{t}|{f}": D.pieces(t, f) for t, f in sorted(texts)}, "words": [{**w, "text": f"{w['text']}|{w['font']}"} for w in l["words"]]}
        q["sets"] = [{**s, "mark": files[s["mark"]]} if s.get("mark") else s for s in q["sets"]]
        if L.get("product"):
            q["thing"] = outline(files[L["product"]])
        same = {k: v for k, v in q.items() if k not in ("first", "last")}
        key = jsonio.digest([_code(), same, [Path(f).stat().st_size for f in sorted(files.values())]])[:16]
        out.append({**q, "folder": Path(folder) / key})
    return out


def _made(job, n, w):
    """The picture of frame n that was made at width w or more, the smallest of them."""
    if not job["folder"].is_dir():
        return None
    for v in sorted(int(d.name) for d in job["folder"].iterdir() if d.name.isdigit() and int(d.name) >= w):
        p = job["folder"] / str(v) / f"{n:05d}.jpg"
        if p.exists():
            return p
    return None


def shoot(J, frames, w, h, quality, say=lambda m: None, workers=None):
    """Make the pictures that are missing. Everything finished stays, so it can be stopped and goes on later."""
    want, py = set(frames), None
    todo = [(j, [n for n in range(j["first"], j["last"] + 1) if n in want and not _made(j, n, w)]) for j in J]
    total = sum(len(f) for _, f in todo)
    if not total:
        return 0
    py = blender()
    cpus = os.cpu_count() or 2
    workers = workers or max(1, cpus // 2)
    part = max(4, min(20, math.ceil(total / workers / 2)))
    done, t0, tail = [0], time.time(), []
    with tempfile.TemporaryDirectory(prefix="mfs-diorama-") as d:
        runs = []
        for j, f in todo:
            out = j["folder"] / str(w)
            if f:
                out.mkdir(parents=True, exist_ok=True)
            for k in range(0, len(f), part):
                g = f[k:k + part]
                p = Path(d) / f"{len(runs):04d}.json"
                p.write_text(json.dumps({**{a: v for a, v in j.items() if a != "folder"}, "out": str(out), "size": [w, h], "samples": QUALITY[quality][0], "noise": QUALITY[quality][1], "threads": max(1, cpus // workers), "frames": g, "first": g[0], "last": g[-1]}), encoding="utf-8")
                runs.append(p)

        def run(p):
            with subprocess.Popen([py, "-I", str(Path(__file__).with_name("diorama_shoot.py")), str(p)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as c:
                own = []
                try:
                    for line in c.stdout:
                        own = [*own[-30:], line.rstrip()]
                        if line.startswith("FRAME"):
                            done[0] += 1
                            if done[0] in (2, 5) or done[0] % 20 == 0 or done[0] == total:
                                left = (time.time() - t0) / done[0] * (total - done[0])
                                say(f"Blender: {done[0]} of {total} pictures, about {left / 60:.0f} minutes left")
                except BaseException:
                    c.kill()
                    raise
            if c.returncode:
                tail.append("\n".join(own[-12:]))
        say(f"Blender: {total} pictures of {w}x{h} to make")
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(run, runs))
    if tail or any(not _made(j, n, w) for j, f in todo for n in f):
        raise StudioError("Blender did not make every picture (what is finished is kept; start again to go on):\n" + (tail[0] if tail else ""))
    return total


def _finish(px, t, L, f):
    """Light that hides a change of place, darker corners and a little grain."""
    x = px.astype(np.float32)
    h, w = x.shape[:2]
    y = (np.linspace(-1, 1, h)[:, None] ** 2 * .8 + np.linspace(-1, 1, w)[None] ** 2 * .5).astype(np.float32)
    x *= (1 - .15 * y ** 1.4)[..., None]
    x += cv2.resize(np.random.default_rng(f).normal(0, 1, (max(2, round(h / max(1, w / 540))), max(2, round(540 * min(1, w / 540))))).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)[..., None] * 1.4
    for a in flashes(L):
        k = max(0., 1 - (a - t) / .10) if t < a else math.exp(-((t - a) / .13) ** 1.4)
        if k > .01:
            x += (np.array([255, 250, 240], np.float32) - x) * min(1., k)
    return np.clip(x, 0, 255).astype(np.uint8)


def _shape(L, w, h):
    """The size Blender works at and how carefully. "quick": a final is shot 720 wide and enlarged, in less than half the time."""
    m = min(w, h)
    k = 720 / m if L.get("quick") and m > 720 else 1
    return round(w * k / 2) * 2, round(h * k / 2) * 2, "final" if m > 600 else "preview"


def prepare(L, fps, w, h, folder, files, say=lambda m: None):
    """Make every picture of the film that is not there yet."""
    n = int(round((L["end"] - L["start"]) * fps))
    return shoot(_plan(L, fps, folder, files), range(n), *_shape(L, w, h), say)


def _plan(L, fps, folder, files):
    return _jobs(json.dumps({k: v for k, v in L.items() if k != "quick"}, sort_keys=True, ensure_ascii=False), fps, str(folder), tuple(sorted(files.items())))


def picture(L, f, fps, w, h, folder, files):
    """The finished picture of frame f; it is made if it is not there."""
    f = min(max(f, 0), int(round((L["end"] - L["start"]) * fps)) - 1)
    j = next(j for j in _plan(L, fps, folder, files) if j["first"] <= f <= j["last"])
    W, H, quality = _shape(L, w, h)
    p = _made(j, f, W)
    if p is None:
        shoot([j], [f], W, H, quality)
        p = _made(j, f, W)
    px = cv2.imread(str(p))[..., ::-1]
    if px.shape[:2] != (h, w):
        px = cv2.resize(px, (w, h), interpolation=cv2.INTER_AREA if px.shape[1] > w else cv2.INTER_LANCZOS4)
    return _finish(px, f / fps, L, f)


@functools.lru_cache(maxsize=8)
def _jobs(L, fps, folder, files):
    return jobs(json.loads(L), fps, folder, dict(files))


# --- what a scene has to answer -----------------------------------------------------------------------------------------------

def frame(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
    raise StudioError("A diorama is drawn through the renderer, which knows where its pictures are kept")


def person(L, px, unit, size): return None
def person_box(L, size): return None
def needs_before(L, t): return False
def needs_matte(L): return False
def stage(w, h): return B.stage(w, h)
def moving(q): return True  # the camera travels: on_screen says where a word can be read


def _view(L, k, size, fps):
    """f(t) → the box of word k in the picture at that second."""
    w = L["words"][k]
    i = w["place"]
    l = next(l for l in _legs(json.dumps(L, sort_keys=True), fps) if i in l["where"] and i in l["places"])
    q = next(q for q in l["words"] if q["text"] == w["text"] and q["t"] == w["t"] and q["set"] == l["where"][i])
    b, s, way = D.pieces(q["text"], q["font"])["box"], l["sets"][q["set"]], Q.way(l["camera"], l["sets"])
    c, z = (math.cos(q["turn"][0]), math.sin(q["turn"][0])) if q.get("turn") else (1, 0)
    P0 = (np.array([[x, -z * y, c * y] for x in (b[0], b[2]) for y in (b[1], b[3])]) * q["size"] + q["at"]) * s["size"] + s["at"]
    W, H = size

    def f(t):
        v = Q.along(*way, t)
        e, a = v[:3], v[3:6]
        f = (a - e) / np.linalg.norm(a - e)
        r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r)
        P = P0 - e
        p = np.stack([P @ r / (P @ f), P @ np.cross(r, f) / (P @ f)], 1) / (18 / v[8])
        x, y = W / 2 + p[:, 0] * H / 2, H / 2 - p[:, 1] * H / 2 - LIFT * H
        return [float(x.min()), float(y.min()), float(x.max()), float(y.max())]
    return f


def seen(L, k, size=(1080, 1920), fps=24):
    """For how many seconds word k stands wholly in the picture, above what the apps write, once it is said."""
    w, n, f = L["words"][k], 0, _view(L, k, size, fps)
    W, H = size
    later = [v["t"] for v in L["words"] if v["place"] == w["place"] and v.get("group", 0) > w.get("group", 0)]
    for t in np.arange(w["t"] + .08, min([_spans(L)[w["place"]][1] + .3, *later]), .05):
        b = f(float(t))
        n += b[0] >= 0 and b[2] <= W and b[1] >= 0 and b[3] <= (.91 if H > 1.5 * W else .99) * H
    return round(n * .05, 2)


def on_screen(L, k, size=(1080, 1920), fps=24, t=None):
    """(box, second): where word k is in the picture when it can be read."""
    t = L["words"][k]["t"] + .2 if t is None else t
    return _view(L, k, size, fps)(t), t


@functools.lru_cache(maxsize=4)
def _legs(L, fps): return legs(json.loads(L), fps)


LIFT = .06  # as in diorama_shoot


def assets(L): return [L[k] for k in ("mark", "product") if L.get(k)]


def problems(L):
    """What is wrong with the layer's settings, in words."""
    if L["kind"] not in KINDS:
        return [f"unknown kind '{L['kind']}' (use {', '.join(KINDS)})"]
    out = [f"colors has no '{c}'" for c in COLOURS if c not in L["colors"]]
    P = L.get("places")
    if not P:
        return [*out, "needs places, a list of {\"place\", \"start\"}"]
    if any(q.get("place") not in PLACES for q in P):
        return [*out, *(f"places.{i}: unknown place '{q.get('place')}' (use {', '.join(PLACES)})" for i, q in enumerate(P) if q.get("place") not in PLACES)]
    if P[0]["place"] != "shop":
        out.append("a film begins in the shop")
    if any(not isinstance(q.get("start"), (int, float)) for q in P) or P[0]["start"] != 0:
        return [*out, "every place needs its start in seconds, the first one 0"]
    for i, (a, b) in enumerate(_spans(L)):
        if b - a < (.4 if P[i].get("again") else .8):
            out.append(f"places.{i} ({P[i]['place']}): {b - a:.1f}s is too short, a place needs about {SPAN[P[i]['place']]}s")
        if i and P[i]["place"] not in NEXT[P[i - 1]["place"]]:
            out.append(f"places.{i}: there is no way from {P[i - 1]['place']} to {P[i]['place']} (from there one gets to {', '.join(NEXT[P[i - 1]['place']])})")
    for i, w in enumerate(L["words"]):
        if miss := [a for a in ("text", "t", "place") if a not in w]:
            out.append(f"words.{i} has no {', '.join(miss)}")
        elif not str(w["text"]).strip():
            out.append(f"words.{i} is empty; use a shorter list to take a word out")
        elif not (isinstance(w["place"], int) and 0 <= w["place"] < len(P)):
            out.append(f"words.{i}: there is no place {w['place']}")
        elif w.get("stuff") and w["stuff"] not in STUFF:
            out.append(f"words.{i}: unknown stuff '{w['stuff']}' (use {', '.join(STUFF)})")
        elif w.get("act") and w["act"] not in ACTS:
            out.append(f"words.{i}: unknown act '{w['act']}' (use {', '.join(ACTS)})")
    if out:
        return out
    for i, q in enumerate(P):
        G = groups(L, i)
        if q["place"] == "gift" and not G:
            out.append(f"places.{i}: the present needs words, its last one lies in it")
        if q["place"] == "gift" and len(G) > 1:
            out.append(f"places.{i}: the present holds one group of words")
        for g in G:
            if (n := len({L["words"][k].get("row", 0) for k in g})) > MOST[q["place"]]:
                out.append(f"places.{i} ({q['place']}): {n} rows, it has room for {MOST[q['place']]}")
    return out
