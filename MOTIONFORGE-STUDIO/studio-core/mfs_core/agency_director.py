"""Automatic editor for the agency style ("directing": "agency"): what is said walks through the room with the speaker.

Without instructions the first words stand by the speaker and every strong word after that gets a scene of another kind.
For a film worth sending, the brief names its scenes in order:

  scenes [{"say": "words the scene opens with", "kind": .., "until": "word at which it goes"}, ..]
    path    text, whose words walk down across the body, each at its own angle
    stack   rows ["small words", "*KEY", "~linking words", "!TALL"], beside or over the head, never touching the person
    box     word in a designer's selection box, lead (words before it)
    ring    text on a ring around the person: read over the head, mirrored and out of focus where it passes in front
            ("front": false leaves that half out, for a speaker who holds something up)
    shock   word, very tall, lead; it breaks into splinters at the end unless "shatter" is false
    tear    top [rows], then the paper tears over band (a word) or asset (a picture), then below [rows] under the edge
    sheets  text printed on sheets that float in, or assets [..]; black bars close and the last sheet covers the picture
    tiles   live close-ups of the eyes and the mouth, with rows under the face
    sides   first [rows] on one side, second [rows] on the other, one camera move between them at the word `turn`
    card    rows, strip (a word on a white strip), tall (a word that a circle paints), over (a handwritten word on top)
    tunnel  rows of one or two words that hang round the person nearer to the camera; the camera goes through them and they fly out one after the other
    talk    nothing but the speaker and captions
  At the end of a scene its words fly past the camera and out of the picture ("leave": "still" lets them fade where they stand).
  colors in the brief: "accent, second": the accent is for words, the second for large areas, such as "#fdc50a,#0b3a7a".
  Any scene may add "print": true (black and white print, the accent stays, a brush stroke) and "cut": focus | flash | move.
  Inside every text a mark in front of a word gives it its voice:  *key  ~handwritten  !tall

What stands behind the person never touches them. Layers are composed for the moment the camera has arrived.
"""
import itertools
import math

import cv2
import numpy as np

from mfs_audio import synth
from mfs_comp.stack import crop_matrix
from mfs_footage.visual import FaceDetector
from mfs_motion import agency, ease
from mfs_motion.agency import voice_of
from mfs_qc import checks
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, direction, fit_size

from . import director as D
from . import scene_director as SD
from .errors import StudioError
from .space_director import Room, _captions, find, times

NEEDS = {"path": "text", "stack": "rows", "box": "word", "ring": "text", "shock": "word", "tear": "top", "sheets": "text", "tiles": "rows", "sides": "first", "card": "rows", "tunnel": "rows", "talk": None}
# how the camera stands in each scene: closeness at the start and at the end (0 wide .. 1 close), where the face is in the frame
POSE = {"path": (0.10, 0.0, 0.5, 0.33), "stack": (0.0, 0.18, 0.5, 0.42), "box": (0.62, 0.78, 0.5, 0.38), "ring": (0.0, 0.42, 0.5, 0.42), "shock": (0.0, 0.16, 0.5, 0.45), "tear": (0.2, 0.2, 0.5, 0.4),
        "sheets": (0.12, 0.0, 0.5, 0.42), "tiles": (0.18, 0.34, 0.5, 0.45), "sides": (0.72, 0.80, 0.30, 0.46), "card": (0.0, 0.10, 0.5, 0.44), "tunnel": (0.0, 0.46, 0.5, 0.42), "talk": (0.72, 0.86, 0.5, 0.40)}
DARK = {"path": 0.42, "stack": 0.62, "box": 0.40, "ring": 0.62, "shock": 0.66, "sheets": 0.45, "tiles": 0.62, "sides": 0.60, "tunnel": 0.62, "card": 0.45}
SIGN = 3.3  # seconds of the ending
FACTOR = {"plain": 0.62, "key": 1.0, "script": 0.56, "shock": 0.92}


# --- words in their voices ------------------------------------------------------------------------

def bare(text):
    """Text without the marks of its voices."""
    return " ".join(voice_of(w)[0] for w in (" ".join(text) if isinstance(text, (list, tuple)) else text).split())


def spelled(text):
    """[(word, voice)] of a text with marks inside it."""
    return [voice_of(w) for w in text.split()]


def voiced(rows):
    """[(row text, voice)]: the mark in front of a row speaks for the whole row."""
    return [voice_of(r) for r in ([rows] if isinstance(rows, str) else rows)]


def stacked(L, rows, size, width, tilt=0.0, rtl=True):
    """Rows of type set tightly under each other around 0, 0, small and large in turn, each a little off the middle."""
    out, y = [], 0.0
    for i, (text, voice) in enumerate(rows):
        s = min(size * FACTOR[voice], fit_size(text, L["fonts"][voice], width * (0.80 if voice in ("plain", "script") else 1.0), 9000, 1.0, wrap=False))
        q = {"text": text, "voice": voice, "size": round(s, 1), "times": [0.0]}
        a, b, c, d = agency.bounds(L, q)
        side = (0.10 if i % 2 else -0.10) * (width - (c - a)) * (-1 if rtl else 1)
        q["x"], q["y"] = round(side - (a + c) / 2, 1), round(y - b, 1)
        y += d - b + (0.05 if voice != "script" else 0.02) * size
        out.append(q)
    for q in out:
        q["y"] = round(q["y"] - y / 2, 1)
    return {**L, "rows": out, "rotation": tilt}


def _timed(L, words, a, b, early=0.0):
    """Give every word of the rows its moment."""
    ts, i = times(" ".join(q["text"] for q in L["rows"]), words, a, b) if words else [a + 0.05 + 0.16 * k for k in range(99)], 0
    for q in L["rows"]:
        k = len(q["text"].split())
        q["times"] = [round(max(0.0, t - a - 0.05 - (early if q["voice"] == "shock" else 0)), 3) for t in ts[i:i + k]]
        i += k
    return L


# --- scenes ---------------------------------------------------------------------------------------

def scripted(words, brief, end):
    rows, k = [], 0
    for n, q in enumerate(brief["scenes"]):
        kind = q.get("kind", "stack")
        if kind not in NEEDS:
            raise StudioError(f"Unknown kind of scene '{kind}' in the brief. Use: {', '.join(NEEDS)}")
        if (need := NEEDS[kind]) and not q.get(need) and not (kind == "sheets" and q.get("assets")):
            raise StudioError(f"Scene {n + 1} of the brief ({kind}) needs '{need}'")
        if q.get("cut", "move") not in ("move", "focus", "flash"):
            raise StudioError(f"Scene {n + 1} of the brief: cut must be move, focus or flash")
        hit = find(words, q["say"], k + 1 if n else 0) if q.get("say") else (0 if not n else None)
        if hit is None:
            raise StudioError(f"Scene {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after scene {n}. Said: {' '.join(w['w'] for w in words[k:])}")
        k = hit
        rows.append({**q, "kind": kind, "i": k, "a": round(max(0.0, words[k]["s"] - 0.08), 3)})
    for p, q in zip(rows, [*rows[1:], None]):
        p["b"] = q["a"] if q else end
        if p.get("until") and (hit := find(words, p["until"], p["i"] + 1)) is not None:
            p["b"] = min(p["b"], round(words[hit]["s"] - 0.04, 3))
    return rows


def _scene(kind, before, key, after):
    """The fields of a scene of this kind for a phrase with a strong word in it, or None if the phrase does not suit it."""
    lead, tail = " ".join(before), " ".join(after)
    if kind == "box":
        return {"word": key, "lead": lead}
    if kind == "ring":
        return {"text": " ".join([*before, *("*" + w for w in key.split()), *after])} if len(before) + len(after) >= 2 else None
    if kind == "shock":
        return {"word": key, "lead": lead}
    if kind == "tear":
        return {"top": [lead], "band": key, "below": [tail] if tail else []} if lead else None
    if kind == "card":
        return {"rows": [lead], "tall": key, **({"over": tail} if tail and len(after) < 3 else {})} if lead else None
    return {"rows": [*([lead] if lead else []), "*" + key, *(["~" + tail] if tail else [])]}


def choose(words, brief, st, end):
    """Scenes from the words alone."""
    clean = lambda w: w["w"].strip(D.PUNCT)
    phrases, kinds, out = D.group_words(words, 6, 34, 0.3), list(st["hero"]["enter"]), []
    asked, busy = [k.replace("|", " ") for k in brief.get("keywords") or []], 0.0
    if brief.get("headline"):
        rows = [r for r in brief["headline"].replace("|", "\n").split("\n") if r.strip()]
        busy = min(end, 2.6)
        out.append({"kind": "stack", "rows": [*rows[:-1], "*" + rows[-1]], "a": 0.0, "b": busy, "free": True})
    elif phrases and len(phrases[0]["words"]) >= 2 and not asked:
        g = phrases[0]["words"][:6]
        cut = max(1, len(g) // 2)
        busy = round(min(end, max(g[-1]["e"] + 0.45, 1.3)), 3)
        out.append({"kind": "stack", "rows": [" ".join(clean(w) for w in g[:cut]), "*" + " ".join(clean(w) for w in g[cut:])], "a": round(max(0.0, g[0]["s"] - 0.08), 3), "b": busy})
    if asked:
        picks = sorted((i, k) for i, k in ((find(words, k), k) for k in asked) if i is not None)
    else:
        good = {round(w["s"], 3) for w in D.pick_keywords(words, max(st["hero"]["count"], round(end / 3.0)))}
        picks = [(i, clean(w)) for i, w in enumerate(words) if round(w["s"], 3) in good]
    n = 0
    for i, k in picks:
        last = min(len(words), i + len(k.split())) - 1
        g = next((g for g in phrases if g["s"] - 1e-6 <= words[i]["s"] < g["e"]), None)
        near = g["words"] if g else [words[i]]
        before, after = [w for w in near if w["s"] < words[i]["s"] - 1e-6 and w["s"] >= busy][-3:], [w for w in near if w["s"] > words[last]["s"] + 1e-6][:2]
        a = (before or [words[i]])[0]["s"]
        b = min(end, max((after or [words[last]])[-1]["e"] + 0.35, words[last]["e"] + 0.9))
        if a < busy - 1e-6 or b - words[i]["s"] < 0.7:
            continue
        for q in range(len(kinds)):  # the next kind that suits these words
            kind = kinds[(n + q) % len(kinds)]
            what = _scene(kind, [clean(w) for w in before], k, [clean(w) for w in after])
            if what and (b - a >= 1.5 or kind in ("box", "stack", "shock")):
                kinds.append(kinds.pop((n + q) % len(kinds)))
                out.append({"kind": kind, **what, "a": round(max(0, a - 0.08), 3), "b": round(b, 3), **({"print": True} if kind == "stack" and len(out) > 1 else {})})
                break
        busy = b
    for p, q in zip(out, out[1:]):
        p["b"] = min(p["b"], q["a"])
    return [p for p in out if p["b"] - p["a"] >= 0.7]


def _shown(m):
    """Every word a scene shows, for the captions that fill in the rest."""
    return bare([*(m.get(k, "") for k in ("text", "lead", "word", "band", "strip", "tall", "over")), *(r for k in ("rows", "top", "below", "first", "second") for r in ([m[k]] if isinstance(m.get(k), str) else m.get(k, [])))])


# --- camera ---------------------------------------------------------------------------------------

def _stops(shots, words, end, st, cuts, turns):
    """[{"t", "z0", "z1", "px", "py", "d"}]: where the camera stands from each moment on. d: seconds of the move there, 0 for a cut hidden by a transition."""
    move, out, starts = st["camera"]["move"], [], sorted({*cuts, *(w["s"] for w in words)})
    stop = lambda t, kind, d, **k: {"t": round(t, 3), **dict(zip(("z0", "z1", "px", "py"), POSE[kind])), "d": d, **k}
    at = 0.0
    for m in [*shots, {"kind": None, "a": end}]:
        t, close = at, True
        while m["a"] - t > (0.25 if t == at else 1.4):  # nobody writes anything: the camera goes to the person, and changes now and then
            out.append(stop(t, "talk", move if t else 0, **({} if close else {"z0": 0.30, "z1": 0.42})))
            t, close = next((s for s in starts if s > t + st["pace"]["change"]), m["a"]), not close
        if not m["kind"]:
            break
        if m["kind"] == "talk":
            out.append(stop(m["a"], "talk", move if m["cut"] == "move" else 0))
        elif m["kind"] == "sides":
            out.append(stop(m["a"], "sides", move if m["cut"] == "move" else 0))
            out.append(stop(turns[id(m)], "sides", 0.72, px=1 - POSE["sides"][2]))
        else:
            out.append(stop(m["a"], m["kind"], move if m["cut"] == "move" and m["a"] > 0.3 else 0))
        at = m["b"]
    return out or [stop(0.0, "talk", 0)]


def _shoot(segs, analyses, stops, zmax, st, fps, end):
    """Write the stops into the segments as camera keys. Returns the moments the camera moves within a shot."""
    by, moves = {a["id"]: a for a in analyses}, []
    level = lambda v: 1 + (zmax - 1) * v

    def pose(t, s):
        """(zoom, x, y in the source) at second t of the film, for the face of segment s."""
        i = max(k for k, q in enumerate(stops) if k == 0 or q["t"] - q["d"] / 2 <= t + 1e-6)
        n = (stops[i + 1]["t"] if i + 1 < len(stops) else end)
        k = min(max((t - stops[i]["t"]) / max(n - stops[i]["t"], 0.1), 0), 1)

        def still(q, k):
            z = level(q["z0"] + (q["z1"] - q["z0"]) * k)
            x, y = SD.aim(by[s["source"]], s, *s["near"], z, q["py"])
            return z, x + (0.5 - q["px"]) * s["crop"][0] / z, y
        here = still(stops[i], k)
        if i and stops[i]["d"]:
            p = (t - stops[i]["t"] + stops[i]["d"] / 2) / stops[i]["d"]
            if p < 1:
                e, was = ease.glide(p), still(stops[i - 1], 1.0)
                return tuple(u * (v / u) ** e if j == 0 else u + (v - u) * e for j, (u, v) in enumerate(zip(was, here)))
        return here
    for s in segs:
        a, n = s["start"] / fps, s["out"] - s["in"]
        s["near"] = (s["in"], s["out"])
        at = {0, n - 1}
        for q in stops:
            f0, f1 = round((q["t"] - q["d"] / 2 - a) * fps), round((q["t"] + q["d"] / 2 - a) * fps)
            at |= {f for f in (*range(f0, f1 + 1, 2), f1, f0 - 1) if 0 <= f < n}
            if q["d"] and 0 < f0 < n:
                moves.append((round(q["t"], 3), q["d"]))
        at |= set(range(0, n, 8))  # follows a slow push without a corner in it
        w, h = by[s["source"]]["info"]["width"], by[s["source"]]["info"]["height"]
        keys = []
        for f in sorted(at):
            z, x, y = pose(a + f / fps, s)
            cw, ch = s["crop"][0] / z, s["crop"][1] / z
            keys.append({"f": f, "z": round(z, 4), "x": round(min(max(x, cw / 2), w - cw / 2), 1), "y": round(min(max(y, ch / 2), h - ch / 2), 1), "curve": "linear"})
        s["camera"], s["punch"] = keys, 0
        del s["near"]
    return moves


# --- the edit -------------------------------------------------------------------------------------

class Set(Room):
    """The room as the camera sees it, with what this style asks about it."""

    def sees(self, t):
        """[left, top, right, bottom] of the head, or where one would be. The camera may have jumped since the face was last looked for."""
        f = min(int(t * self.fps), self.tl["duration_frames"] - 1)
        s = next((s for s in self.tl["segments"] if s["start"] <= f < s["start"] + T.length(s)), None)
        a = next((a for a in self.an if s and a["id"] == s["source"]), None)
        src = s and s["in"] + min(f - s["start"], s["out"] - s["in"] - 1)
        q = min((q for q in a["faces"] if abs(q["f"] - src) < self.fps), key=lambda q: abs(q["f"] - src), default=None) if a else None
        if q:
            m, _ = crop_matrix(s, src - s["in"], a["info"]["width"], a["info"]["height"], self.w, self.h)
            x, y, w, h = q["box"]
            x0, y0, x1, y1 = x * m[0, 0] + m[0, 2], y * m[1, 1] + m[1, 2], (x + w) * m[0, 0] + m[0, 2], (y + h) * m[1, 1] + m[1, 2]
            return [float(v) for v in (x0, y0 - 0.45 * (y1 - y0), x1, y1)]  # hair included: the box of the detector starts at the eyebrows
        return [self.w * 0.33, self.h * 0.34, self.w * 0.67, self.h * 0.56]

    def dark(self, box, t, dim=0.0):
        """Is the picture dark behind a box at a moment?"""
        return self.light(box, t) * (1 - dim) < 0.42

    def light(self, box, t):
        """Brightness 0..1 of a part of the picture at a moment."""
        k, f = self.r.w / self.w, min(int(t * self.fps), self.tl["duration_frames"] - 1)
        _, plate, _ = next(iter(self.r.plates(f, f + 1)))
        x0, y0, x1, y1 = (int(max(0, v * k)) for v in box)
        zone = plate[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)]
        return float((zone @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean()) if zone.size else 0.0

    def field(self, at, a, b, eye, grow):
        """[left, top, right, bottom]: what stays in the picture from a to b, for words pinned at `at` that grow by `grow` a second round the eye."""
        out = [-1e9, -1e9, 1e9, 1e9]
        for m in np.linspace(a, b, 7):
            k, z = self.r.view(int(m * self.fps)).matrix(at), 1 + grow * (m - a)
            s, x, y = k.getScaleX(), k.getTranslateX(), k.getTranslateY()
            q = [(0.045 * self.w - x) / s, (0.055 * self.h - y) / s, (0.955 * self.w - x) / s, (0.85 * self.h - y) / s]
            q = [eye[i % 2] + (v - eye[i % 2]) / z for i, v in enumerate(q)]
            out = [max(out[0], q[0]), max(out[1], q[1]), min(out[2], q[2]), min(out[3], q[3])]
        return out

    def keep(self, L, a, b, bottom=0.85):
        """Move and, if it must be, shrink a layer so that its words stay in the picture while the camera moves."""
        boxes = [q[1] for q in agency.words({**L, "x": 0, "y": 0}, (self.w, self.h))] if L["type"] != "ag_lines" else [_turned(L)]
        l, t, r, d = min(q[0] for q in boxes), min(q[1] for q in boxes), max(q[2] for q in boxes), max(q[3] for q in boxes)
        lo, hi = [-1e9, -1e9], [1e9, 1e9]
        for m in np.linspace(a, b, 7):
            k = self.r.view(int(m * self.fps)).matrix(L["attach"])
            s, x, y = k.getScaleX(), k.getTranslateX(), k.getTranslateY()
            lo = [max(lo[0], (0.045 * self.w - x) / s - l), max(lo[1], (0.055 * self.h - y) / s - t)]
            hi = [min(hi[0], (0.955 * self.w - x) / s - r), min(hi[1], (bottom * self.h - y) / s - d)]
        for i, k in enumerate("xy"):
            L[k] = round(min(max(L[k], lo[i]), hi[i]) if lo[i] <= hi[i] else (lo[i] + hi[i]) / 2, 1)
        return L


def _turned(L):
    """Box around the rows of a layer at 0, 0, with its tilt."""
    r = math.radians(L.get("rotation", 0))
    pts = [(math.cos(r) * x - math.sin(r) * y, math.sin(r) * x + math.cos(r) * y) for q in L["rows"] for a, b, c, d in [agency.bounds(L, q)] for x in (a, c) for y in (b, d)]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, (w, h) = project.data["brief"], project.fps, size
    F, u = st["fonts"], min(size)
    fonts = {"plain": F["body"], "key": F["display"], "script": F["script"], "shock": F["shock"]}
    cols = [c.strip() for c in brief["colors"].split(",") if c.strip()][:2] if brief.get("colors") else list(st["colors"])
    tl = T.new(*size, fps, name)
    spoken = any(a["speech"]["words"] for a in analyses)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta = brief.get("cta")
    body = segs[-1]["start"] + T.length(segs[-1])
    if cta:
        segs[-1]["hold"] = round(SIGN * fps)
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    notes.append(f"{len(segs)} cuts, {sum(a['info']['duration'] for a in analyses):.1f}s of footage became {end:.1f}s")
    words = D.words_on_timeline(segs, analyses, fps)
    if brief.get("scenes") and words:
        shots = scripted(words, brief, body_end)
    elif words:
        shots = choose(words, brief, st, body_end)
    else:
        shots = [{"kind": "stack", "rows": ["*" + k], "a": a, "b": b, "free": True} for k, a, b in D.hero_moments([], brief, st, body_end)]
    rtl = direction(" ".join([*(x["w"] for x in words[:12]), *(_shown(m) for m in shots)])) == "rtl"

    # how each scene is reached: a move of the camera, the lens out of focus, or the person as a flash of colour
    way = itertools.cycle(("focus", "move", "flash", "focus", "move"))
    for i, m in enumerate(shots):
        before = shots[i - 1]["kind"] if i else None
        m["cut"] = m.get("cut") or ("move" if not i else "flash" if before in ("sheets", "card") else "focus" if "tear" in (before, m["kind"]) else next(way))
    turns = {}
    for m in shots:
        if m["kind"] == "sides":
            q = m.get("turn") or (voiced(m["second"])[0][0].split()[0] if m.get("second") else "")
            t = times(q, words, m["a"], m["b"])[0] if words and q else (m["a"] + m["b"]) / 2
            turns[id(m)] = round(min(max(t, m["a"] + 0.6), max(m["b"] - 0.6, m["a"] + 0.6)), 3)
    cuts = [s["start"] / fps for s in segs[1:]]
    zmax = SD.zoom_limit(analyses, st, size)
    moves = _shoot(segs, analyses, _stops(shots, words, body_end, st, cuts, turns), zmax, st, fps, body_end)
    notes.append(f"{len(moves)} camera moves inside shots, up to {zmax:.2f}x, and {len(cuts)} cuts")

    video = {"id": "footage", "type": "video", "look": st["look"], "background_fx": None}
    person = {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0.15}
    tl["layers"] = [video, person]
    room = Set(project, tl, analyses, st, say)
    back, front, flat, fx, over, sfx, quiet, covered, light, dim, drops, under = [], [], [], [], [], [], [], [], [], [], [], []
    hit = lambda t, n, g: sfx.append({"t": round(max(0.0, t), 3), "name": n, "gain_db": g})
    base = {"fonts": fonts, "colors": cols, "rtl": rtl}
    lean = itertools.cycle((-6, 5, -4, 7) if rtl else (-6, 4, -5, 6))

    def rows_behind(rows, a, b, at, n, tilt, region=(0.075, 0.56), block=None, biggest=0.34, pre="hero"):
        """Rows of words behind the person, clear of them, as large as there is room. None if there is none."""
        outline = room.outline(a, b, at)
        if outline.mean() < 0.01:
            return None
        if block is not None:  # one half of the picture only
            outline = np.maximum(outline, block(outline))
        L = {"type": "ag_lines", **base, "start": 0.0, "end": 9.0, "dark": True}
        for less in (1.0, 0.88, 0.77, 0.67):
            spot = room.apart(lambda s: stacked(L, rows, s, 0.86 * w * less, tilt, rtl), outline, *region, [biggest * less * u * 0.94 ** i for i in range(34) if biggest * less * 0.94 ** i > 0.075])
            if not spot:
                return None
            kept = room.keep({**spot, "attach": at}, at, b)  # the camera goes on moving
            if math.hypot(kept["x"] - spot["x"], kept["y"] - spot["y"]) < 2 or room.free({**kept, "attach": None}, outline):
                return {**kept, "id": f"{pre}-{n}", "start": a, "end": b, "clear": True, "shadow": 0.5}
        return None

    def rows_front(rows, a, b, at, n, tilt, chin, low=0.82, biggest=0.24, pre="hero", width=0.82):
        """Rows under the face, on the body."""
        L = {"type": "ag_lines", **base, "id": f"{pre}-{n}", "start": a, "end": b, "attach": at, "x": w / 2, "y": 0.0}
        for s in (biggest * u * 0.94 ** i for i in range(40)):
            q = stacked(L, rows, s, width * w, tilt, rtl)
            box = _turned(q)
            if box[3] - box[1] <= low * h - chin and box[2] - box[0] <= 0.88 * w:
                break
        q["y"] = round(chin - box[1], 1)
        f = room.sees(at)
        q["x"] = round(min(max((f[0] + f[2]) / 2 - (box[0] + box[2]) / 2, 0.06 * w - box[0]), 0.94 * w - box[2]), 1)
        return room.keep(q, at, b)

    def ink(L, t, d):
        """Choose the red for the ground it stands on."""
        q = [x[1] for x in agency.words(L, size)]
        L["dark"] = room.dark([min(x[0] for x in q), min(x[1] for x in q), max(x[2] for x in q), max(x[3] for x in q)], t, d) if q else True
        return L

    def speak(L, t0):
        """The small sounds of words that arrive."""
        for q in L.get("rows", []):
            for i, t in enumerate(q["times"]):
                hit(t0 + t, {"shock": "boom", "key": "whip_in"}.get(q["voice"], "tick") if i == 0 or q["voice"] in ("plain", "script") else "tick", {"shock": -10, "key": -17}.get(q["voice"], -27) if i == 0 else -27)
            if q["voice"] == "shock":
                drops.append(t0 + q["times"][0])

    def leave(L, a, b, eye, m, together=False):
        """The rows of a layer go past the camera as the scene ends, once they have been read: one after the other, or together where they would fly through each other."""
        if m.get("leave") == "still" or not L.get("rows"):
            return L
        L["eye"], long, rows = [round(v, 1) for v in eye], b - a, sorted(L["rows"], key=lambda q: q["times"][-1])
        for i, q in enumerate(rows):
            q["drift"] = round(0.07 / long, 4)
            t1 = long - (0 if together else 0.05 * (len(rows) - 1 - i))
            t0 = max(t1 - 0.52, (rows[-1] if together else q)["times"][-1] + 0.30)
            if t1 - t0 >= 0.18:
                q["fly"] = [round(t0, 3), round(t1, 3)]
        if any(q.get("fly") for q in rows):
            hit(a + max(q["fly"][0] for q in rows if q.get("fly")) + 0.18, "fly_through", -17)
        return L

    for n, m in enumerate(shots, 1):
        a, b, kind = m["a"], round(min(m["b"], body_end), 3), m["kind"]
        if kind == "talk" or b - a < 0.5:
            continue
        nxt = shots[n] if n < len(shots) else None
        at = round(min(a + (st["camera"]["move"] / 2 + 0.05 if m["cut"] == "move" and a > 0.3 else 0.05), (a + b) / 2), 3)
        f = room.sees(at)
        chin = min(max(f[3] + 0.026 * h, 0.40 * h), 0.72 * h)
        tilt, d = next(lean), DARK.get(kind, 0)
        eye = ((f[0] + f[2]) / 2, f[3] - 0.25 * (f[3] - f[1]))
        if kind in DARK:
            dim.append((a, b, d))
            light.append((a, b, (f[0] + f[2]) / 2, (f[1] + f[3]) / 2 + 0.35 * (f[3] - f[1]), 1.35 * (f[3] - f[1])))
        if kind == "stack":
            rows = voiced(m["rows"])
            L = rows_behind(rows, a, b, at, n, tilt)
            (back if L else front).append(L := _timed(L or rows_front(rows, a, b, at, n, tilt, chin, 0.66 if m.get("free") else 0.82), [] if m.get("free") else words, a, b, 0.12))
            leave(L, a, b, eye, m, L in front)
            if L in front:
                ink(L, at, 0)
                (under if m.get("free") else quiet).append((a, b))  # captions go on below a headline that nobody says
            speak(L, a)
        elif kind == "path":
            said = spelled(m["text"])
            ts = times(bare(m["text"]), words, a, b) if words else [a + 0.05 + 0.2 * i for i in range(len(said))]
            pts = [(0.90, 0.045), (0.62, 0.055), (0.34, 0.085), (0.165, 0.150), (0.115, 0.240)]
            pts = [((x if rtl else 1 - x) * w, chin + y * h * min(1.0, (0.80 * h - chin) / (0.24 * h))) for x, y in pts]
            k = np.linspace(0, 4, 161)
            px, py = (np.interp(k, range(5), [p[i] for p in pts]) for i in (0, 1))
            smooth = lambda v: np.convolve(np.pad(v, 20, mode="reflect", reflect_type="odd"), np.hanning(41) / np.hanning(41).sum(), "valid")
            px, py = smooth(px), smooth(py)
            run = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(py)))]
            for s in (0.115 * u * 0.94 ** i for i in range(30)):
                sizes = [s * {"key": 1.35, "script": 0.95, "shock": 1.2}.get(v, 1.0) for _, v in said]
                wide = [agency.bounds(base, {"text": t, "voice": v, "size": q}) for (t, v), q in zip(said, sizes)]
                wide = [q[2] - q[0] for q in wide]
                if sum(wide) + 0.24 * s * (len(wide) - 1) <= run[-1]:
                    break
            rows, at_run = [], 0.0
            for (t, v), q, wd, when in zip(said, sizes, wide, ts):
                mid = at_run + wd / 2
                x, y = float(np.interp(mid, run, px)), float(np.interp(mid, run, py))
                x2, y2 = float(np.interp(mid + 0.35 * wd, run, px)), float(np.interp(mid + 0.35 * wd, run, py))
                x1, y1 = float(np.interp(mid - 0.35 * wd, run, px)), float(np.interp(mid - 0.35 * wd, run, py))
                rot = math.degrees(math.atan2((y1 - y2) if rtl else (y2 - y1), (x1 - x2) if rtl else (x2 - x1)))
                c = agency.bounds(base, {"text": t, "voice": v, "size": q})
                rows.append({"text": t, "voice": v, "size": round(q, 1), "x": round(x - w / 2 - (c[0] + c[2]) / 2, 1), "y": round(y - chin - (c[1] + c[3]) / 2, 1), "rot": round(rot, 1), "times": [round(max(0.0, when - a - 0.05), 3)]})
                at_run += wd + 0.24 * s
            L = room.keep({"id": f"hero-{n}-path", "type": "ag_lines", **base, "rows": rows, "start": a, "end": b, "attach": at, "x": w / 2, "y": round(chin, 1)}, at, b)
            front.append(ink(leave(L, a, b, eye, m), at, 0))
            quiet.append((a, b))
            speak(L, a)
        elif kind == "tunnel":
            rows = voiced(m["rows"])
            ts, i = times(bare(m["rows"]), words, a, b) if words else [a + 0.05 + 0.35 * i for i in range(60)], 0
            cx, cy, way = eye[0], f[3] + 0.03 * h, 1 if rtl else -1
            # clockwise for a script that runs to the left, so that every word is read in its own direction
            spots = [(-97, 5), (-4, -58), (84, 4), (172, 60), (40, -30), (128, 26), (-60, -14)]
            side = (0.97 * w - f[2] if way > 0 else f[0] - 0.03 * w)
            spots = [z for z in spots if z[0] != -4 or side > 0.24 * w]  # no word is squeezed in between the face and the edge
            L = {"id": f"hero-{n}-tunnel", "type": "ag_lines", **base, "rows": [], "start": a, "end": b, "attach": at, "x": round(cx, 1), "y": round(cy, 1), "eye": [round(cx, 1), round(cy, 1)]}
            head = [f[0] - 0.02 * w, f[1] - 0.005 * h, f[2] + 0.02 * w, f[3] + 0.012 * h]
            said = []
            for text, _ in rows:
                said.append([round(max(0.0, t - a - 0.05), 3) for t in ts[i:i + len(text.split())]])
                i += len(said[-1])
            flies = []
            for j, q in enumerate(said):  # a word goes when the one after the next has come, or with the scene
                t1 = min(max(said[j + 2][0] + 0.55, q[-1] + 1.05) if j + 2 < len(said) else 9e9, b - a - 0.04 * (len(said) - 1 - j))
                flies.append((max(t1 - 0.62, q[-1] + 0.36), t1))
            for j, (text, voice) in enumerate(rows):
                see = room.field(at, a + said[j][0], a + max(min(flies[j]) + 0.12, said[j][-1] + 0.1), (cx, cy), 0.13)
                ang, rot = spots[j % len(spots)]
                ang, rot = math.radians(ang if way > 0 else 180 - ang), rot * way
                for s in ({"key": 0.235, "shock": 0.27, "script": 0.12}.get(voice, 0.145) * u * 0.93 ** z for z in range(30)):
                    q = {"text": text, "voice": voice, "size": round(s, 1), "rot": rot, "x": 0.0, "y": 0.0}
                    c = agency.bounds(L, q)
                    wide, tall = c[2] - c[0], c[3] - c[1]
                    x = min(max(cx + 0.37 * w * math.cos(ang), see[0] + wide / 2), see[2] - wide / 2)
                    y = min(max(cy + 0.255 * h * math.sin(ang), see[1] + tall / 2), see[3] - tall / 2)
                    meets = min(x + wide / 2, head[2]) > max(x - wide / 2, head[0]) and min(y + tall / 2, head[3]) > max(y - tall / 2, head[1])
                    if meets and head[1] - tall > see[1] and math.sin(ang) < -0.5:
                        y, meets = head[1] - tall / 2, False
                    if wide <= see[2] - see[0] and not meets:
                        break
                q.update(x=round(x - cx - (c[0] + c[2]) / 2, 1), y=round(y - cy - (c[1] + c[3]) / 2, 1), times=said[j], drift=0.13)
                t0, t1 = flies[j]
                if t1 - t0 >= 0.22:
                    q["fly"] = [round(t0, 3), round(t1, 3)]
                    hit(a + t0 + 0.25, "swish" if j % 2 else "fly_through", -19)
                L["rows"].append(q)
            front.append(ink(L, at, 0))
            quiet.append((a, b))
            speak(L, a)
        elif kind == "box":
            on = times(m["word"].split()[0], words, a, b)[0] - 0.10 if words else a + 0.3
            on = round(max(a, min(on, b - 0.7)), 3)
            y0 = chin
            if m.get("lead"):
                T_ = _timed(rows_front(voiced(m["lead"]), a, b, at, n, 0, chin, chin / h + 0.075, 0.16, "lead"), words, a, on + 0.12)
                front.append(ink(T_, at, 0))
                speak(T_, a)
                y0 = T_["y"] + _turned(T_)[3] + 0.018 * h
            room_y = min(0.17 * h, 0.80 * h - y0)
            s = min(0.25 * u, fit_size(m["word"], fonts["key"], 0.66 * w, 0.72 * room_y, 1.0, wrap=False))
            L = {"id": f"hero-{n}-box", "type": "ag_box", **base, "text": m["word"], "size": round(s, 1), "start": on, "end": b, "attach": at, "x": 0.0, "y": 0.0}
            q = agency.words(L, size)[0][1]
            L["x"], L["y"] = round(min(max((f[0] + f[2]) / 2, 0.42 * w), 0.58 * w) - (q[0] + q[2]) / 2, 1), round(y0 - q[1] + 0.01 * h, 1)
            front.append(ink(room.keep(L, at, b), on, 0))
            quiet.append((a, b))
            for t, z, g in ((0.0, "mouse", -12), (0.13, "snap", -15), (0.24, "draw_line", -20), (0.52, "light_sweep", -17), (0.76, "swish", -20)):
                hit(on + t, z, g)
        elif kind == "ring":
            said, text = spelled(m["text"]), bare(m["text"])
            outline, spot = room.outline(a, b, at), None
            ts = [round(max(0.0, t - a - 0.05), 3) for t in (times(text, words, a, b) if words else [a + 0.2 * i for i in range(len(said))])]
            cx, cy, head = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2, f[3] - f[1]
            for s in (0.135 * u * 0.93 ** i for i in range(18)):
                wide = cached(text, fonts["plain"], round(s, 1), None, "center", 1.0).bounds
                wide = wide[2] - wide[0]
                for r in np.linspace(0.62 * head + 0.5 * s, 0.62 * head + 0.5 * s + 0.20 * h, 8):
                    if not 0.9 < wide / r < 3.3:
                        continue
                    L = {"id": f"hero-{n}-ring", "type": "ag_ring", "part": "back", **base, "text": text, "voices": [v for _, v in said], "size": round(s, 1), "r": round(float(r), 1), "times": ts, "start": a, "end": b, "attach": at,
                         "x": round(cx, 1), "y": round(cy, 1), "clear": True, "dark": True}
                    q = agency.words(L, size)[0][1]
                    if q[1] < 0.06 * h or q[0] < 0.05 * w or q[2] > 0.95 * w:
                        continue
                    q = room.keep(dict(L), at, b)
                    if abs(q["x"] - L["x"]) < 0.05 * w and abs(q["y"] - L["y"]) < 0.03 * h and room.free(q, outline):
                        spot = q
                        break
                if spot:
                    break
            if spot:
                back.append(spot)
                r = max(spot["r"] * 1.05, 0.40 * w)
                if m.get("front", True):
                    front.append({**spot, "id": f"ring-{n}-front", "part": "front", "clear": False, "size": round(spot["size"] * 1.25, 1), "r": round(r, 1), "y": round(max(spot["y"] + 0.25 * r, chin + 0.14 * h - r + 0.10 * h), 1)})
                quiet.append((a, b))
                for i, t in enumerate(ts):
                    hit(a + t, "swing_in" if i % 2 == 0 else "tick", -18 if i % 2 == 0 else -27)
            else:
                notes.append(f"'{text}' has no room for a ring around the person: it stands under the face")
                L = _timed(rows_front([(t, v) for t, v in said] if len(said) < 4 else [(bare(m["text"]), "plain")], a, b, at, n, tilt, chin), words, a, b)
                front.append(ink(L, at, 0))
                quiet.append((a, b))
        elif kind == "shock":
            rows = [*(voiced(m["lead"]) if m.get("lead") else []), (m["word"], "shock")]
            L = rows_behind(rows, a, b, at, n, tilt)
            where = back if L else front
            L = _timed(L or ink(rows_front(rows, a, b, at, n, tilt, chin), at, 0), words, a, b, 0.14)
            if where is front:
                quiet.append((a, b))
            speak(L, a)
            tail = min(0.62, 0.35 * (b - a))
            if m.get("shatter", True) and b - a - L["rows"][-1]["times"][0] > tail + 0.5:
                word, r = L["rows"].pop(), math.radians(L.get("rotation", 0))
                stay = round(b - tail, 3)
                where.append({**L, "id": f"hero-{n}-word", "rows": [word], "end": stay})
                over.append({"id": f"shards-{n}", "type": "ag_shards", **base, "dark": L.get("dark", True), "row": {k: word[k] for k in ("text", "voice", "size")}, "start": stay, "end": b, "attach": at, "rotation": L.get("rotation", 0), "lift": 1.2 if where is back else 0.3,
                             "x": round(L["x"] + math.cos(r) * word["x"] - math.sin(r) * word["y"], 1), "y": round(L["y"] + math.sin(r) * word["x"] + math.cos(r) * word["y"], 1)})
                hit(stay, "glass", -9)
            if L["rows"]:
                where.append(leave(L, a, b, eye, m, where is front))
        elif kind == "sides":
            t = turns[id(m)]
            f2 = room.sees(min(t + 0.42, b))
            for part, rows, p, q, when, g in (("a", m["first"], a, round(t + 0.30, 3), at, f), ("b", m.get("second") or [], round(t - 0.12, 3), b, round(min(t + 0.42, b - 0.1), 3), f2)):
                rows, mid = voiced(rows) if rows else [], (g[0] + g[2]) / 2
                if not rows:
                    continue
                right = mid < w / 2 if abs(mid - w / 2) > 0.04 * w else part == "a"
                def half(o, edge=mid, right=right):
                    z = np.zeros_like(o)
                    x = int(edge * o.shape[1] / w)
                    z[:, :x] = right
                    z[:, x:] = not right
                    return z
                still = (when, max(when + 0.1, t - 0.40)) if part == "a" else (when, b)
                L = rows_behind(rows, *still, when, f"{n}-{part}", -7 if right else 6, (0.07, 0.80), half, 0.24)
                if L:
                    L["start"], L["end"], L["clear"] = p, q, False
                    if part == "a":
                        L["away"] = round(q - t + 0.40, 3)  # the camera itself carries it past the person
                    back.append(_timed(L, words, p, q))
                else:
                    L = _timed(rows_front(rows, p, q, when, f"{n}-{part}", -5, min(max(g[3] + 0.02 * h, 0.4 * h), 0.72 * h)), words, p, q)
                    front.append(ink(L, when, 0))
                    quiet.append((p, q))
                if part == "b":
                    leave(L, p, q, ((g[0] + g[2]) / 2, g[3]), m, L in front)
                speak(L, p)
            fx.append({"id": f"swing-{n}", "type": "fx", "kind": "swing", "start": round(t - 0.36, 3), "end": round(t + 0.36, 3), "angle": -8.0 if rtl else 8.0, "travel": 0.30})
            hit(t - 0.05, "fly_through", -12)
        elif kind == "tear":
            ts = times(bare([*m["top"], m.get("band", ""), *m.get("below", [])]), words, a, b) if words else [a + 0.2 * i for i in range(30)]
            k0 = len(bare(m["top"]).split())
            k1 = k0 + len(m.get("band", "").split())
            y, gap = 0.505 * h, 0.225 * h
            mark = ts[k0] if k1 > k0 else a + 0.45 * (b - a)
            L = {"id": f"hero-{n}-tear", "type": "ag_tear", **base, "start": a, "end": b, "y": round(y, 1), "gap": round(gap, 1), "crack": round(max(0.12, mark - a - 0.30), 3), "open": round(max(0.28, mark - a - 0.06), 3), "rows": [], "below": []}
            for key, rows, y0, y1, t0, t1, i in (("rows", m["top"], 0.15 * h, y - 0.62 * gap - 0.02 * h, a, mark, 0), ("below", m.get("below") or [], y + 0.62 * gap + 0.03 * h, 0.82 * h, mark, b, k1)):
                rows = [r for r in voiced(rows) if r[0]]
                if not rows:
                    continue
                for s in (0.23 * u * 0.94 ** i_ for i_ in range(30)):
                    q = stacked({"fonts": fonts}, rows, s, 0.80 * w, 0, rtl)["rows"]
                    box = _turned({"fonts": fonts, "rows": q})
                    if box[3] - box[1] <= y1 - y0:
                        break
                for r in q:
                    k = len(r["text"].split())
                    r.update(x=round(r["x"] + w / 2, 1), y=round(r["y"] + (y0 + y1) / 2 - (box[1] + box[3]) / 2, 1), times=[round(max(0.02, t - a - 0.05), 3) for t in ts[i:i + k]])
                    i += k
                L[key] = q
            if m.get("asset"):
                L["asset"] = m["asset"]
            if m.get("band"):
                text = m["band"]
                L["band"] = {"text": text, "voice": "shock", "size": round(fit_size(text, fonts["shock"], 0.80 * w, 0.56 * gap / agency.tall_of(text), 1.0, wrap=False), 1), "x": 0, "y": 0}
                c = agency.bounds(L, L["band"])
                L["band"]["y"] = round(-(c[1] + c[3]) / 2, 1)
            ghost = brief.get("brand") or (cta or {}).get("headline", "").split("\n")[0] or m.get("band") or bare(m["top"])
            s = round(fit_size(ghost, fonts["shock"], 0.62 * w, 0.12 * h, 1.0, wrap=False), 1)
            L["ghost"] = [{"text": ghost, "voice": "shock", "size": s, "x": round(x * w), "y": round(yy * h), "times": [0]} for x, yy in ((0.30, 0.085), (0.74, 0.925))]
            flat.append(L)
            quiet.append((a, b))
            hit(a + L["crack"], "paper", -14)
            hit(a + L["open"], "paper", -8)
            hit(a + L["open"] + 0.04, "boom", -9)
            drops.append(a + L["open"])
        elif kind == "sheets":
            mid = (f[1] + f[3]) / 2 + 0.02 * h
            L = {"id": f"hero-{n}-sheets", "type": "ag_sheets", **base, "start": a, "end": b, "band": [round(mid - 0.175 * h), round(mid + 0.175 * h)], "sheets": []}
            pics, text = m.get("assets") or [], bare(m.get("text") or "")
            f2, n_ = room.sees(b - 0.1), b - a
            l, r_ = min(f[0], f2[0]) / w, max(f[2], f2[2]) / w
            side = max(0.86, r_ + 0.17) if 1 - r_ >= l else min(0.14, l - 0.17)  # beside the face, never on it
            last = max(0.42, n_ - 1.15) if m.get("rows") else 0.42  # words under the face are read before a sheet comes over them
            for i, (x, y, wide, rot, t) in enumerate(((1 - side, f[1] / h - 0.10, 0.27, -14, 0.0), (side, (f[1] + f[3]) / 2 / h, 0.30, 16, 0.16), (0.62, f[1] / h - 0.15, 0.22, -9, 0.30), (0.50, min(chin / h + 0.13, 0.76), 0.42, -7, last))):
                q = {"x": round(x * w), "y": round(y * h), "w": round(wide * w), "t": t, "rot": rot}
                if pics:
                    q["asset"] = pics[i % len(pics)]
                else:
                    q.update(text=text, size=round(fit_size(text, fonts["shock"], 0.76 * wide * w, 0.36 * wide * w / agency.tall_of(text), 1.0, wrap=False), 1))
                L["sheets"].append(q)
                hit(a + t + 0.12, "soft_air", -20)
            if m.get("rows"):
                T_ = _timed(rows_front(voiced(m["rows"]), a, round(b - 0.45, 3), at, n, tilt, min(chin + 0.02 * h, 0.64 * h), 0.80, 0.15, "lead"), words, a, b)
                front.append(ink(leave(T_, a, round(b - 0.45, 3), eye, m), at, 0))
                speak(T_, a)
                L["sheets"][-1]["y"] = round(min(max(L["sheets"][-1]["y"], T_["y"] + _turned(T_)[3] + 0.17 * w), 0.88 * h))  # the sheet hangs below the words
                L["shut"] = round(min(max(q["times"][-1] for q in T_["rows"]) + 0.15, max(0.15, n_ - 0.95)), 3)
            flat.append(L)
            quiet.append((a, b))
            hit(b - 0.12, "fly_through", -9)
        elif kind == "tiles":
            track = _landmarks(project, segs, analyses, a, b, fps)
            if track:
                outline = room.outline(a, b, at)
                gone = [float(np.median([q[p][i] for _, q in track])) for p in ("left eye", "right eye") for i in (0, 1)]
                apart = max(12.0, math.hypot(gone[2] - gone[0], gone[3] - gone[1]))
                side, tiles = 1 if (f[0] + f[2]) / 2 < w / 2 else -1, []
                for i, (what, zoom, wide, tall, rot, yaw) in enumerate((("left eye", 1.25, 0.34, 0.24, -5, 14), ("right eye", 1.0, 0.24, 0.27, 6, -16), ("mouth", 1.30, 0.34, 0.20, 3, 12))):
                    spot = _hang(outline, tiles, wide * w, tall * w, room, side if i % 2 == 0 else -side, f)
                    if not spot:
                        continue
                    tiles.append({"what": what, "x": round(spot[0]), "y": round(spot[1]), "w": round(wide * w), "h": round(tall * w), "t": round(0.10 + 0.22 * i, 2), "rot": rot, "yaw": yaw,
                                  "track": [[t, round(q[what][0], 1), round(q[what][1], 1), round(zoom * apart, 1)] for t, q in track]})
                    hit(a + 0.10 + 0.22 * i, "snap", -14)
                if apart * 1.25 < 90:
                    notes.append("The face is small in this footage, so the close-ups are soft. A closer shot makes them sharp")
                if tiles:
                    over.append({"id": f"tiles-{n}", "type": "ag_tiles", "tiles": tiles, "start": a, "end": b, "attach": at})
            else:
                notes.append("No eyes were found for the close-ups")
            L = _timed(rows_front(voiced(m["rows"]), a, b, at, n, tilt, chin), words, a, b, 0.12)
            front.append(ink(leave(L, a, b, eye, m, True), at, 0))
            quiet.append((a, b))
            speak(L, a)
        elif kind == "card":
            k, mid = 0.74, 0.560
            top = (f[1] / h - 0.5) * k + mid  # the hair, once the picture is a card
            y0, y1 = 0.075 * h, min(max(top - 0.012, 0.26), 0.52) * h
            rows, tall, strip = [r for r in voiced(m["rows"]) if r[0]], m.get("tall"), m.get("strip")
            want = [*rows, *([(bare(strip), "key")] if strip else []), *([(bare(tall), "shock")] if tall else [])]
            for s in (0.26 * u * 0.94 ** i for i in range(40)):
                q = stacked({"fonts": fonts}, want, s, 0.80 * w, 0, rtl)["rows"]
                extra = (0.36 * q[len(rows)]["size"]) if strip else 0.0
                box = _turned({"fonts": fonts, "rows": q})
                if box[3] - box[1] + 1.35 * extra <= y1 - y0:
                    break
            said = bare(" ".join(r[0] for r in want) + " " + (m.get("over") or ""))
            ts, i = [round(max(0.0, t - a - 0.05), 3) for t in (times(said, words, a, b) if words else [a + 0.2 * i for i in range(30)])], 0
            L = {"id": f"hero-{n}-card", "type": "ag_strip", **base, "dark": True, "start": a, "end": b, "rows": []}
            shift = (y0 + y1 - 1.35 * extra) / 2 - (box[1] + box[3]) / 2
            for j, r in enumerate(q):
                c = len(r["text"].split())
                r.update(x=round(r["x"] + w / 2, 1), y=round(r["y"] + shift + (0.62 * extra if strip and j == len(rows) else 1.35 * extra if j > len(rows) else 0), 1), times=ts[i:i + c])
                i += c
                if strip and j == len(rows):
                    L["strip"] = {**{z: r[z] for z in ("text", "x", "y", "size")}, "t": r["times"][0], "rot": -2}
                    hit(a + r["times"][0], "whip_in", -14)
                elif tall and j == len(q) - 1:
                    L["tall"] = {**{z: r[z] for z in ("text", "x", "y", "size")}, "t": round(max(0.0, r["times"][0] - 0.12), 3), "rot": -3}
                    hit(a + L["tall"]["t"], "boom", -10)
                    hit(a + L["tall"]["t"] + 0.4, "light_sweep", -17)
                    drops.append(a + L["tall"]["t"])
                else:
                    L["rows"].append(r)
            if m.get("over") and tall:
                text, z = bare(m["over"]), L["tall"]
                c = agency.bounds(L, {"text": z["text"], "voice": "shock", "size": z["size"]})
                s = min(0.62 * z["size"], fit_size(text, fonts["script"], 0.7 * w, 0.2 * h, 1.0, wrap=False))
                L["over"] = {"text": text, "voice": "script", "size": round(s, 1), "x": round(z["x"] + (c[0] if rtl else c[2]) * 0.55, 1), "y": round(z["y"] + c[3] + 0.22 * s, 1), "rot": -6, "times": ts[i:] or [z["t"] + 0.5]}
            name_ = brief.get("brand") or (cta or {}).get("headline", "").split("\n")[0]
            if name_:
                s = round(min(0.045 * u, fit_size(name_, fonts["plain"], 0.4 * w, 0.03 * h, 1.0, wrap=False)), 1)
                c = cached(name_, fonts["plain"], s, None, "center", 1.0).bounds
                L["mark"] = {"text": name_, "voice": "plain", "size": s, "x": w / 2, "y": round((mid + 0.5 * k - 0.045) * h - (c[1] + c[3]) / 2, 1)}
            flat.append(L)
            quiet.append((a, b))
            fx.append({"id": f"card-{n}", "type": "fx", "kind": "card", "start": a, "end": b, "in": 0.5, "out": 0.0 if nxt and nxt["cut"] != "move" and nxt["a"] - b < 0.05 else 0.28, "size": k, "y": mid, "colors": [agency.paper(base), agency.mix(agency.paper(base), "#000000", 0.86)]})
            hit(a + 0.10, "open_beam", -16)
        if m.get("print") and kind not in ("tear", "sheets"):
            fx.insert(0, {"id": f"print-{n}", "type": "fx", "kind": "print", "start": round(a + 0.02, 3), "end": b, "keep": cols[0],
                          "gain": round(min(max(0.50 / max(room.light([f[0], f[1] + 0.3 * (f[3] - f[1]), f[2], f[3]], at), 0.05), 0.55), 1.5), 3)})
            back.insert(0, {"id": f"brush-{n}", "type": "ag_brush", **base, "dark": True, "start": round(a + 0.30, 3), "end": b, "attach": at, "x": round((f[0] + f[2]) / 2, 1), "y": round((f[1] + f[3]) / 2, 1), "r": round(0.72 * (f[3] - f[1])),
                            "w": round(0.055 * u), "from": 200 if rtl else -20, "sweep": -170 if rtl else 170})
            hit(a + 0.34, "draw_line", -15)
        covered.append((a, b, _shown(m)))

    # transitions
    cutfx = []
    if spoken and shots and shots[0]["a"] < 0.6 and brief.get("opening", True) and room.outline(0.0, 0.1, 0.0).mean() > 0.02:  # the film opens on the person as one red shape
        f = room.sees(0.0)
        cutfx.append({"id": "opening", "type": "fx", "kind": "silhouette", "start": 0.0, "end": round(6 / fps, 4), "flat": 3, "color": cols[0]})
        side = 1 if (f[0] + f[2]) / 2 < 0.5 * w else -1
        mark = [(f[2] if side > 0 else f[0]) + side * 0.10 * w, f[1] + 0.01 * h]
        near = [q[1] for x in [*back, *front] if x["start"] < 0.6 and x["type"] != "ag_brush" for q in agency.words(x, size)]
        if not any(q[0] - 0.11 * w < mark[0] < q[2] + 0.11 * w and q[1] - 0.07 * h < mark[1] < q[3] + 0.07 * h for q in near):  # not over the first words
            over.append({"id": "marks", "type": "ag_marks", "size": round(0.11 * h * 0.8), "start": 0.0, "end": min(0.95, round(shots[0]["b"], 3)), "attach": 0.0, "side": side,
                         "x": round(mark[0], 1), "y": round(mark[1], 1), "rotation": 14 * side})
        hit(0.0, "boom", -11)
        hit(0.10, "white_flash", -15)
    for i, m in enumerate(shots):
        t = m["a"]
        if m["cut"] == "move" or t < 0.35:
            continue
        t = round(round(t * fps) / fps, 4)
        if m["cut"] == "flash":
            cutfx.append({"id": f"flash-{i + 1}", "type": "fx", "kind": "silhouette", "start": t, "end": round(t + 6 / fps, 4), "flat": 3, "soft": 0.008, "color": agency.mix(agency.paper(base), agency.vivid(agency.paper(base)), 0.6)})
            hit(t, "boom", -14)
            hit(t + 0.1, "white_flash", -16)
        else:
            cutfx.append({"id": f"focus-{i + 1}", "type": "fx", "kind": "defocus", "start": round(max(0, t - 3 / fps), 4), "at": t, "end": round(t + 6 / fps, 4)})
            hit(t, "focus", -13)
    taken = [q["start"] for q in cutfx]
    for p, q in zip(segs, segs[1:]):  # a real jump in the footage that no scene covers
        c = q["start"] / fps
        if (p["source"] != q["source"] or not -3 <= q["in"] - p["out"] <= 1.2 * fps) and all(abs(c - t) > 0.6 for t in taken) and 0.3 < c < body_end - 0.3:
            cutfx.append({"id": f"cut-{len(taken) + 1}", "type": "fx", "kind": "defocus", "start": round(c - 3 / fps, 4), "at": round(c, 4), "end": round(c + 5 / fps, 4), "power": 0.8})
            taken.append(c)
            hit(c, "focus", -16)
    for t, _ in moves:
        if not any(abs(t - q["t"]) < 0.25 and q["name"] != "tick" for q in sfx):
            hit(t, "soft_air", -21)

    if light:
        video["background_fx"] = {"darken": 0, "blur": 0, "keyframes": {"darken": SD._steps(dim, 0, end)}}
        for i, k in enumerate(("light_x", "light_y", "light_r"), 2):
            video["background_fx"][k] = round(light[0][i])
            video["background_fx"]["keyframes"][k] = [q for z in light for q in ([round(z[0] + (0.2 if z[0] > 0.3 else 0), 3), round(z[i])], [round(max(z[1], z[0] + 0.21), 3), round(z[i])])]
    cap = _captions(words, st, segs, analyses, fps, size, body_end, quiet, covered) if words else None
    for g in cap["groups"] if cap else []:
        if any(p <= g["s"] < q for p, q in under):
            g["y"] = round(0.76 * h)
    bars = [x for x in D.graphics({**st, "graphics": []}, brief, {**tl, "layers": []}, end, body_end, None, rtl)[1] if x["type"] != "particles"]
    for x in bars:  # the name and the offer wait until nothing else stands under the face
        x["y"], long = round(h * 0.765), min(x["end"] - x["start"], 3.2)
        gaps = [(p, q) for (_, p), (q, _) in zip([(0, 0.3), *sorted(quiet + under)], [*sorted(quiet + under), (body_end, 0)]) if q - p >= 1.6]
        a, b = max(gaps, key=lambda g: min(g[1] - g[0], long), default=(x["start"], x["end"]))
        x["start"], x["end"] = round(a, 3), round(min(b, a + long), 3)
    if len(bars) > 1 and min(bars[0]["end"], bars[1]["end"]) > max(bars[0]["start"], bars[1]["start"]):  # one after the other
        a, b = min(x["start"] for x in bars), max(x["end"] for x in bars)
        for i, x in enumerate(bars):
            x["start"], x["end"] = round(a + (b - a) * i / len(bars), 3), round(a + (b - a) * (i + 1) / len(bars), 3)
    for g in cap["groups"] if cap else []:
        if any(g["s"] < x["end"] and g["e"] > x["start"] for x in bars):
            g["y"] = round(0.655 * h)  # above the bar

    ending = []
    if cta:
        head, lines = cta.get("headline") or brief.get("brand") or "", [x for x in (cta.get("button"), cta.get("handle")) if x]
        a = round(body_end - 0.95, 3)
        name_ = (brief.get("brand") or head).split("\n")[0]
        for x in back:  # a last word that has been read makes room for it
            if x["end"] > a and x["type"] == "ag_lines" and x["start"] + max(q["times"][-1] for q in x["rows"]) + 0.7 < a:
                x["end"] = a
        if name_ and not any(x["end"] > a for x in [*back, *flat]):  # the name comes up in light behind the speaker first
            at = round(body_end - 0.5, 3)
            outline, k = room.outline(a, body_end, at), agency.tall_of(name_)
            most = fit_size(name_, fonts["shock"], 0.80 * w, 0.20 * h / k, 1.0, wrap=False)
            L = {"id": "neon", "type": "ag_neon", **base, "text": name_, "tall": k, "start": 0.0, "end": 9.0}
            spot = room.apart(lambda s: {**L, "size": round(s, 1)}, outline, 0.09, 0.56, [most * 0.93 ** i for i in range(24) if most * 0.93 ** i > 0.15 * u]) if outline.mean() > 0.01 else None
            if spot:
                back.append({**spot, "start": a, "end": round(body_end, 4), "attach": at, "clear": True})
                dim.append((a, body_end, 0.6))
                hit(a, "tube", -14)
                if video["background_fx"]:
                    f = room.sees(at)
                    video["background_fx"]["keyframes"]["darken"] = SD._steps(dim, 0, end)
                    for k, v in (("light_x", (f[0] + f[2]) / 2), ("light_y", (f[1] + f[3]) / 2 + 0.35 * (f[3] - f[1])), ("light_r", 1.35 * (f[3] - f[1]))):
                        video["background_fx"]["keyframes"][k].append([round(a + 0.2, 3), round(v)])
        s = min(0.26 * u, fit_size(head, fonts["key"], w * 0.80, h * (0.20 if "\n" in head or len(head) > 16 else 0.12), 1.0)) if head else 40
        size2 = min([fit_size(x, fonts["plain"], w * 0.80, h * 0.05, 1.0, wrap=False) for x in lines] + [0.062 * u])
        # the ink needs the picture, so the sign starts a moment before the speech has ended
        ending.append({"id": "end-card", "type": "ag_sign", **base, "text": head, "size": round(s, 1), "size2": round(size2, 1), "lines": lines, "logo": "logo" if "logo" in project.data["assets"] else None,
                       "start": round(body_end, 4), "end": end, "y": round(h * 0.44)})
        for t, z, g in ((agency.INK, "ink", -9), (agency.FALL, "ball", -8), (agency.HOP, "ball", -12), (agency.HOP + 0.05, "draw_line", -16), (agency.WRITE, "boom", -9), (agency.WRITE + 0.05, "shimmer", -15), *((agency.WRITE + 0.12 + 0.24 * i, "swish", -20) for i in range(len(lines)))):
            hit(body_end + t, z, g)

    by_name = {x["id"]: x for x in fx}
    prints, cards = [x for x in fx if x["kind"] == "print"], [x for x in fx if x["kind"] == "card"]
    swings = [x for x in fx if x["kind"] == "swing"]
    layers = [video, *back, person, *prints, *front, *over, *([cap] if cap and cap["groups"] else []), *bars, *swings, *cards, *flat, *cutfx, *ending]
    assert len(by_name) == len(fx)
    for x in layers:
        if "end" in x:
            x["end"] = min(x["end"], end)
    tl["layers"] = [x for x in layers if "start" not in x or x["end"] - x["start"] > 0.02]
    _readable(room, tl)
    if music:
        tl["audio"]["music"] = {**music, **({"gaps": sorted({round(t, 2) for t in drops})} if music.get("mood") else {})}
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes += [f"{m['a']:5.1f}s {m['kind']} ({m['cut']}): {_shown(m)}" for m in shots]
    if not shots:
        notes.append("Nothing is said in this footage and the brief has no words, so there is little for this style to show")
    return tl, notes


def _readable(room, tl):
    """Give every word in the accent colour the shade of it that stands out from what is really behind it, or a white face where none does."""
    r, fps = room.r, room.fps
    r.tl, r.video = tl, next(x for x in tl["layers"] if x["id"] == "footage")
    for L in tl["layers"]:
        if L["type"] not in ("ag_lines", "ag_box"):
            continue
        f, found = min(int(L["attach"] * fps), tl["duration_frames"] - 1), []
        _, plate, alpha = next(iter(r.plates(f, f + 1, force_matte=True)))
        for i, (_, box, _, _, tint, rim) in enumerate(agency.words(L, (room.w, room.h))):
            q = L["rows"][i] if L["type"] == "ag_lines" else L
            if tint == "#ffffff" or rim:
                continue
            bg = checks.behind_box(r, tl, f, box, r.w / room.w, plate, alpha).reshape(-1, 3).mean(0) * (0.72 if L.get("shadow") else 1)
            v = {d: checks.contrast(checks._rgb(agency.inks({"colors": L["colors"], "dark": d})[0]), bg) for d in (True, False)}
            q["dark"] = v[True] >= v[False]
            found.append((max(v.values()), q))
        if found and np.median([v for v, _ in found]) < 2.1:  # all of them, so that a line keeps one colour
            for _, q in found:
                q["pale"] = True


# --- close-ups ------------------------------------------------------------------------------------

def _landmarks(project, segs, analyses, a, b, fps):
    """[[seconds after a, {"left eye": [x, y], ..}], ..] in pixels of the source, every fifth of a second, smoothed."""
    by, det, out = {q["id"]: q for q in analyses}, FaceDetector(), []
    caps = {}
    for f in range(int(a * fps), int(b * fps) + 1, max(1, fps // 5)):
        s = next((s for s in segs if s["start"] <= f < s["start"] + T.length(s)), None)
        if not s:
            continue
        src = min(s["in"] + f - s["start"], s["out"] - 1)
        faces = [q for q in by[s["source"]]["faces"] if abs(q["f"] - src) < fps]
        if not faces:
            continue
        cap = caps.setdefault(s["source"], cv2.VideoCapture(str(project.path("work", f"{s['source']}.mp4"))))
        cap.set(cv2.CAP_PROP_POS_FRAMES, src)
        ok, pic = cap.read()
        p = det.points(pic[..., ::-1], min(faces, key=lambda q: abs(q["f"] - src))["box"]) if ok else None
        if p:
            out.append([round(f / fps - a, 3), p])
    if len(out) > 4:
        for k in out[0][1]:
            for i in (0, 1):
                v = np.array([q[1][k][i] for q in out])
                v = np.convolve(np.pad(v, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
                for q, x in zip(out, v):
                    q[1][k][i] = float(x)
    return out


def _hang(outline, tiles, wide, tall, room, side, f):
    """Where a tile of this size can hang near the face without touching the person or another tile."""
    k, H, W = room.r.w / room.w, *outline.shape
    free, best = (outline > 0.2).astype(np.uint8), None
    for q in tiles:
        x, y = q["x"] * k, q["y"] * k
        free[max(0, int(y - 0.60 * q["h"] * k)):int(y + 0.60 * q["h"] * k), max(0, int(x - 0.58 * q["w"] * k)):int(x + 0.58 * q["w"] * k)] = 1
    s = cv2.integral(free)
    a, b = int(0.58 * wide * k), int(0.60 * tall * k)
    cx, cy = (f[0] + f[2]) / 2 * k, (f[1] + f[3]) / 2 * k
    for y in range(b + int(0.05 * H), int(0.80 * H) - b, 3):
        for x in range(a + 2, W - a - 2, 3):
            if s[y + b, x + a] - s[y - b, x + a] - s[y + b, x - a] + s[y - b, x - a] == 0:
                far = math.hypot(x - cx, (y - cy) * 0.9) - 0.10 * W * ((x - cx) * side > 0)
                if best is None or far < best[0]:
                    best = (far, x / k, y / k)
    return best and best[1:]


__all__ = ["direct", "choose", "scripted", "bare", "voiced"]
