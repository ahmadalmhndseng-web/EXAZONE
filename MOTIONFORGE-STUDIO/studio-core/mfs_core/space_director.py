"""Automatic editor for the style whose type stands in the room with the speaker ("directing": "space").

Without instructions the first words fly at the camera, and the strongest word of every few seconds stands huge behind
the head, each time arriving in another way. For a film worth sending, the brief names its scenes in order:

  scenes [{"say": "words the scene opens with", "kind": .., "until": "word at which it goes"}, ..]
    pile  rows ["small", "larger", "*LARGEST"], leave "through" (the camera flies through the letters)
    big   word, lead (small words before it), follow (words on a circle in front), enter box | turn | chain | letters | slide
    arc   text (on a circle over the head), tint [word numbers in colour]
    wall  cards [{"say", "text"} or {"say", "asset"}, ..], opened by a mouse as each is said
    beam  text, along a beam that opens behind the speaker
    line  text, on a line that draws itself
    star  text (one word), roll (the word at which its square turns into a star)
    talk  nothing but the speaker and captions

Every layer is composed for the moment the camera has arrived and stays where it is in the room after that.
"""
import itertools

import cv2
import numpy as np
from scipy.signal import fftconvolve

from mfs_audio import synth
from mfs_comp import placement
from mfs_comp.stack import Canvas
from mfs_motion import space
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, direction, fit_size

from . import director as D
from . import scene_director as SD
from .errors import StudioError

KINDS = ("pile", "big", "arc", "wall", "beam", "line", "star", "talk")
CLOSE = {"pile": 0.55, "big": 0.0, "arc": 0.0, "wall": 0.3, "beam": 0.0, "line": 0.35, "star": 0.15, "talk": 0.8}
DARK = {"pile": 0.45, "big": 0.70, "arc": 0.70, "wall": 0.5, "beam": 0.66, "line": 0.55, "star": 0.55}
BEHIND = ("big", "arc", "beam")
SIGN = 3.0  # seconds of the closing sign


# --- what is said, and when -----------------------------------------------------------------------

def _bare(w):
    return D.norm(w).strip()


def find(words, text, i=0):
    """Index of the first word at or after i where `text` is said. A joined "و", "ب" or "ل" does not matter."""
    ask = [_bare(w) for w in text.split()]
    same = lambda a, b: a == b or (len(b) > 2 and a.endswith(b) and len(a) - len(b) < 3 and set(a[:-len(b)]) <= set("وفبلك"))
    for loose in (False, True):
        for k in range(i, len(words) - len(ask) + 1):
            said = [_bare(w["w"]) for w in words[k:k + len(ask)]]
            if all(same(a, b) or (loose and len(b) > 3 and (b in a or a in b and len(a) > 3)) for a, b in zip(said, ask)):
                return k
    return None


def times(text, words, a, b):
    """When each word of `text` is said between a and b. Words that are not said come in between their neighbours."""
    inside, out, at = [w for w in words if a - 0.25 <= w["s"] < b], [], 0
    for q in text.split():
        k = find(inside, q, at)
        out.append(inside[k]["s"] if k is not None and (not any(out) or k < at + 5) else None)
        at = k + 1 if out[-1] is not None else at
    n = len(out)
    for i, t in enumerate(out):
        if t is None:
            before, after = out[i - 1] if i else None, next((x for x in out[i + 1:] if x is not None), None)
            gap = next((k for k, x in enumerate(out[i + 1:], 1) if x is not None), 1)
            out[i] = after - 0.18 * gap if before is None and after is not None else a + 0.05 if before is None else min(before + 0.22, (before + after) / 2 if after is not None else 1e9)
    for i in range(n):
        out[i] = round(min(max(out[i], a, out[i - 1] + 0.06 if i else a), b - 0.3), 3)
    return out


def scripted(words, brief, end):
    rows, k = [], 0
    for n, q in enumerate(brief["scenes"]):
        kind = q.get("kind", "big")
        if kind not in KINDS:
            raise StudioError(f"Unknown kind of scene '{kind}' in the brief. Use: {', '.join(KINDS)}")
        need = {"pile": "rows", "big": "word", "arc": "text", "wall": "cards", "beam": "text", "line": "text", "star": "text"}.get(kind)
        if need and not q.get(need):
            raise StudioError(f"Scene {n + 1} of the brief ({kind}) needs '{need}'")
        hit = find(words, q["say"], k + 1 if n else 0) if q.get("say") else (0 if not n else None)
        if hit is None:
            raise StudioError(f"Scene {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after scene {n}. Said: {' '.join(w['w'] for w in words[k:])}")
        k = hit
        rows.append({**q, "kind": kind, "i": k, "a": round(max(0.0, words[k]["s"] - 0.06), 3) if words else 0.0})
    for p, q in zip(rows, [*rows[1:], None]):
        p["b"] = q["a"] if q else end
        if p.get("until"):
            hit = find(words, p["until"], p["i"] + 1)
            if hit is not None:
                p["b"] = min(p["b"], round(words[hit]["s"] - 0.04, 3))
    return rows


def choose(words, brief, st, end):
    """Scenes from the words alone."""
    phrases = D.group_words(words, 6, 34, 0.3)
    enter, out = itertools.cycle(st["hero"]["enter"]), []
    asked, busy = [k.replace("|", " ") for k in brief.get("keywords") or []], 0.0
    if brief.get("headline"):
        busy = min(end, 2.6)
        out.append({"kind": "big", "word": brief["headline"].replace("|", " "), "enter": next(enter), "a": 0.1, "b": busy, "free": True})
    elif phrases and len(phrases[0]["words"]) >= 2 and not asked:
        g = phrases[0]["words"][:5]
        cut = max(1, len(g) // 3)
        rows = [" ".join(w["w"] for w in g[i:i + max(1, cut)]) for i in range(0, len(g), max(1, cut))][:3]
        last = g[min(len(g), cut * len(rows)) - 1]
        b = min(end, max(last["e"] + 0.55, g[0]["s"] + 1.2))
        out.append({"kind": "pile", "rows": [*rows[:-1], "*" + rows[-1]], "leave": "through", "a": round(max(0.0, g[0]["s"] - 0.06), 3), "b": round(b, 3)})
        busy = b
    if asked:
        picks = [(find(words, k), k) for k in asked]
        picks = sorted((i, k) for i, k in picks if i is not None)
    else:
        good = {round(w["s"], 3) for w in D.pick_keywords(words, max(st["hero"]["count"], round(end / 3.2)))}
        picks = [(i, w["w"].strip(D.PUNCT)) for i, w in enumerate(words) if round(w["s"], 3) in good]
    for i, k in picks:
        g = next((g for g in phrases if g["s"] - 1e-6 <= words[i]["s"] < g["e"]), None)
        lead = [w for w in g["words"] if w["s"] < words[i]["s"] - 1e-6][-4:] if g else []
        a = lead[0]["s"] if lead else words[i]["s"]
        if a < busy + 0.05:
            lead, a = [], words[i]["s"]
        b = min(end, words[min(len(words), i + len(k.split())) - 1]["e"] + 1.25)
        if a < busy + 0.05 or b - words[i]["s"] < 0.8:
            continue
        out.append({"kind": "big", "word": k, "lead": " ".join(w["w"].strip(D.PUNCT) for w in lead), "enter": next(enter), "a": round(max(0, a - 0.06), 3), "b": round(b, 3)})
        busy = b
    for p, q in zip(out, out[1:]):
        p["b"] = min(p["b"], q["a"])
    return [p for p in out if p["b"] - p["a"] >= 0.7]


# --- room -----------------------------------------------------------------------------------------

class Room(SD.Stage):
    """The person's outline as the camera sees it at the moment a layer is composed for."""

    def outline(self, a, b, at):
        """Everywhere the person is between a and b, in the picture of moment `at`. Boolean, at the stage's own size."""
        self.mattes(a, b)
        k, out = self.r.w / self.w, None
        f0, f1 = int(a * self.fps), min(int(np.ceil(b * self.fps)), self.tl["duration_frames"])
        for f, _, al in self.r.plates(f0, max(f1, f0 + 1), force_matte=True):
            m = self.r.view(f).matrix(at)
            s, dx, dy = m.getScaleX(), m.getTranslateX() * k, m.getTranslateY() * k
            here = cv2.warpAffine(al.astype(np.float32), np.array([[1 / s, 0, -dx / s], [0, 1 / s, -dy / s]], np.float32), (al.shape[1], al.shape[0]))
            out = here if out is None else np.maximum(out, here)
        return out

    def picture(self, L, t=None):
        """Coverage of a layer that has arrived."""
        c = Canvas(self.r.w, self.r.h, self.w)
        px = c.draw([{**L, "attach": None}], L["end"] - 0.3 if t is None else t, self.r.ctx)
        return None if px is None else px[..., 3].astype(np.float32) / 255

    def free(self, L, outline, room=0.012):
        """True if the layer at rest is inside the frame and does not meet the person."""
        px = self.picture(L)
        if px is None:
            return True
        n = max(1, round(room * self.r.w))
        near = cv2.dilate((px > 0.1).astype(np.uint8), np.ones((2 * n + 1, 2 * n + 1), np.uint8))
        edge = round(0.035 * self.r.w)
        return not (near.astype(bool) & (outline > 0.2)).any() and not (px[:, :edge] > 0.1).any() and not (px[:, -edge:] > 0.1).any()


    def apart(self, make, outline, top, bottom, sizes):
        """The largest version of a layer that does not meet the person, as low as it can stand. make(size) -> layer around 0, 0."""
        k, busy = self.r.w / self.w, (outline > 0.2).astype(np.float32)
        H, W = busy.shape
        edge, y0, y1 = round(0.045 * W), round(top * H), round(bottom * H)
        busy[:, :edge] = busy[:, W - edge:] = 1
        busy[:y0] = busy[y1:] = 1
        for size in sizes:
            L = {**make(size), "x": self.w / 2, "y": self.h / 2}
            px = self.picture(L)
            if px is None or px[0].any() or px[:, 0].any() or px[:, -1].any():
                continue
            n = max(1, round(0.018 * W))
            ink = cv2.dilate((px > 0.1).astype(np.uint8), np.ones((2 * n + 1, 2 * n + 1), np.uint8)).astype(np.float32)
            # how much ink would fall on the person for every way of moving the layer
            meet = fftconvolve(np.pad(busy, H // 2, constant_values=1), ink[::-1, ::-1], "valid")
            rows, cols = np.nonzero(meet < 0.5)
            dy, dx = rows - H // 2, cols - H // 2
            if len(rows):
                i = np.lexsort((np.abs(dx), -dy))
                near = np.flatnonzero(np.abs(dx) < 0.03 * W)  # over the middle if it can, else wherever there is room
                i = near[np.argmax(dy[near])] if len(near) else i[0]
                return {**L, "x": round(L["x"] + float(dx[i]) / k, 1), "y": round(L["y"] + float(dy[i]) / k, 1)}
        return None


def _line(text, font, width, height, most):
    return round(min(fit_size(text, font, width, height, 1.0, wrap=False), most), 1)


def _in_view(stage, L, a, b):
    """Move a layer so that all its words stay in the safe part of the picture while the camera moves."""
    boxes = [q[1] for q in space.words(L, (stage.w, stage.h))]
    if not boxes:
        return L
    l, t, r, d = min(q[0] for q in boxes), min(q[1] for q in boxes), max(q[2] for q in boxes), max(q[3] for q in boxes)
    dx = dy = 0.0
    for m in np.linspace(a, b, 6):
        k = stage.r.view(int(m * stage.fps)).matrix(L["attach"])
        s, x, y = k.getScaleX(), k.getTranslateX(), k.getTranslateY()
        dx = max(dx, (0.045 * stage.w - x) / s - l) if (l + dx) * s + x < 0.045 * stage.w else dx
        dx = min(dx, (0.955 * stage.w - x) / s - r) if (r + dx) * s + x > 0.955 * stage.w else dx
        dy = min(dy, (0.85 * stage.h - y) / s - d) if (d + dy) * s + y > 0.85 * stage.h else dy
        dy = max(dy, (0.055 * stage.h - y) / s - t) if (t + dy) * s + y < 0.055 * stage.h else dy
    L["x"], L["y"] = round(L["x"] + dx, 1), round(L["y"] + dy, 1)
    return L


# --- the edit -------------------------------------------------------------------------------------

def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, (w, h) = project.data["brief"], project.fps, size
    F, u = st["fonts"], min(size)
    cols = [c.strip() for c in brief["colors"].split(",")] if brief.get("colors") else list(st["colors"])
    cols = cols if len(cols) > 1 else [cols[0], space.mix(cols[0], "#000000", 0.28)]
    clear = brief.get("behind", "overlap") == "clear"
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
        shots = [{"kind": "big", "word": k, "enter": e, "a": a, "b": b, "free": True}
                 for (k, a, b), e in zip(D.hero_moments([], brief, st, body_end), itertools.cycle(st["hero"]["enter"]))]
    rtl = direction(" ".join([*(x["w"] for x in words[:12]), *(str(s.get("word", "")) for s in shots)])) == "rtl"

    cuts = [s["start"] / fps for s in segs[1:]]
    zmax = SD.zoom_limit(analyses, st, size)
    plan = _camera(shots, words, body_end, st, cuts)
    moves = SD.shoot(segs, analyses, plan, zmax, st, fps)
    notes.append(f"{len(moves)} camera moves inside shots, up to {zmax:.2f}x, and {len(cuts)} cuts")

    base = st["background_fx"]
    video = {"id": "footage", "type": "video", "look": st["look"], "background_fx": None}
    person = {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0.15}
    tl["layers"] = [video, person]
    room = Room(project, tl, analyses, st, say)
    back, front, sfx, dim, soft, quiet, covered, light = [], [], [], [], [], [], [], []
    chin = 0.64 * h  # of the last scene, for what stands under the face
    hit = lambda t, n, g: sfx.append({"t": round(max(0.0, t), 3), "name": n, "gain_db": g})
    common = {"font": F["display"], "colors": cols, "rtl": rtl}
    small = {"font": F["body"]}

    def lead(text, a, b, at, y, n, width=0.86):
        """Small words that a white block types, standing on y."""
        s = _line(text, F["body"], w * width, h * 0.045, 0.078 * u)
        L = {"id": f"lead-{n}", "type": "space_blocks", **small, "text": text, "size": s, "start": a, "end": b, "attach": at, "x": w / 2, "y": 0.0,
             "times": [round(t - a, 3) for t in times(text, words, a, b)]}
        L["y"] = round(y - cached(text, F["body"], round(s, 2), None, "center", 1.06).bounds[3], 1)
        for t in L["times"]:
            hit(a + t, "tick", -27)
        return L

    def ring(text, a, b, at, n, late):
        """Words on a circle around the head, in front, under the chin."""
        f = room.face(at) or [w * 0.3, h * 0.32, w * 0.7, h * 0.6]
        s = _line(text, F["body"], w * 0.62, h * 0.05, 0.080 * u)
        r = max((f[3] - f[1]) / 2 + 1.7 * s, 0.33 * w)
        cx = min(max((f[0] + f[2]) / 2, 0.40 * w), 0.60 * w)
        L = {"id": f"arc-{n}", "type": "space_arc", **small, "text": text, "size": s, "r": round(r, 1), "low": True, "start": late, "end": b, "attach": at, "x": round(cx, 1),
             "y": round((f[1] + f[3]) / 2, 1), "times": [round(t - late, 3) for t in times(text, words, late, b)], "line": cols[0], "line_at": 0.12}
        hit(late + L["times"][0] + 0.05, "swing_in", -15)
        return _in_view(room, L, at, b)

    for n, m in enumerate(shots, 1):
        a, b, kind = m["a"], round(min(m["b"], body_end), 3), m["kind"]
        if kind == "talk" or b - a < 0.5:
            continue
        nxt = shots[n] if n < len(shots) else {"kind": "talk", "a": body_end, "b": body_end}
        short = b  # a word behind the head stays a moment longer when what follows is in front
        if kind == "big" and nxt["a"] - b < 0.05 and nxt["kind"] in ("wall", "line", "star"):
            b = round(min(b + 1.0, nxt["b"] - 0.5), 3) if nxt["b"] - 0.5 > b else b
        at = room.rest(a, b)
        f = room.face(at) or [w * 0.3, h * 0.34, w * 0.7, h * 0.6]
        chin = min(max(f[3] + 0.02 * h, 0.58 * h), 0.70 * h)
        dim.append((a, b, DARK[kind]))
        light.append((a, b, (f[0] + f[2]) / 2, (f[1] + f[3]) / 2 + 0.35 * (f[3] - f[1]), 1.28 * (f[3] - f[1])))
        soft.append((a, b, 5.0 if kind in ("pile", "wall") else 8.0))
        if kind == "pile":
            rows = [(q.lstrip("*"), q.startswith("*")) for q in m["rows"]]
            tall, y0, grow = 0.83 * h - chin, 0.0, [0.55 + 0.45 * i / max(1, len(rows) - 1) for i in range(len(rows))]
            ts = times(" ".join(r[0] for r in rows), words, a, b) if words else [a + 0.25 * i for i in range(99)]
            out, i, unit = [], 0, tall / (sum(grow) * 1.02)
            for (text, main), g in zip(rows, grow):
                s = _line(text, F["display"], w * 0.80, unit * g * 0.84, 0.24 * u)
                c = cached(text, F["display"], round(s, 2), None, "center", 1.0).bounds
                out.append({"text": text, "size": s, "y": round(y0 - c[1], 1), "t": round(max(0.0, ts[i] - a - 0.04), 3), "tint": cols[0] if main else "#ffffff"})
                y0 += c[3] - c[1] + 0.022 * h
                i += len(text.split())
                hit(a + out[-1]["t"] + 0.08, "whip_in", -15)
            mid = (y0 - 0.022 * h) / 2
            for q in out:
                q["y"] = round(q["y"] - mid, 1)
            L = {"id": f"pile-{n}", "type": "space_pile", "font": F["display"], "rows": out, "start": a, "end": b, "attach": at, "x": round(min(max((f[0] + f[2]) / 2, 0.46 * w), 0.54 * w), 1),
                 "y": round(chin + tall / 2, 1), "side": 1 if rtl else -1}
            if m.get("leave", "through") == "through":
                L["leave"] = "through"
                hit(b - 0.06, "fly_through", -9)
            front.append(_in_view(room, L, at, b))
            quiet.append((a, b))
        elif kind == "big":
            word = m["word"].replace("|", "\n")
            on = times(word.split()[0], words, a, b)[0] - 0.07 if words and not m.get("free") else a
            on = round(max(a, min(on, b - 0.7)), 3)
            how = m.get("enter", "box")
            top = 0.128 if m.get("lead") else 0.085
            outline = room.outline(a, b, at)
            where, L = "behind", None
            if outline.mean() > 0.01:
                if clear:
                    most = fit_size(word, F["display"], w * 0.86, h * 0.30, 1.02, wrap=False)
                    spot = room.apart(lambda s: {"type": "space_big", **common, "text": word, "size": round(s, 1), "enter": how, "start": 0.0, "end": 9.0},
                                      outline, top, 0.60, [most * 0.955 ** i for i in range(40) if most * 0.955 ** i > 0.09 * u])
                    L = spot and {"size": spot["size"], "x": spot["x"], "y": spot["y"], "clear": True}
                else:
                    spot = placement.place_behind(word, F["display"], room.mattes(at, b), w, h, line_height=1.02, want=(0.80, 0.97), top=top, bottom=0.56)
                    L = spot and {"size": round(spot["size"] * 0.94, 1), "x": round(spot["x"], 1), "y": round(spot["y"], 1)}
            else:
                spot = fit_size(word, F["display"], w * 0.86, h * 0.2, 1.02, wrap=False)
                L = {"size": round(spot, 1), "x": w / 2, "y": h * 0.32}
            if L is None:
                where, s = "front", _line(word, F["display"], w * 0.80, 0.77 * h - chin, 0.30 * u)
                c = cached(word, F["display"], round(s, 2), None, "center", 1.02, 0.0, "parts").bounds
                L = {"size": s, "x": w / 2, "y": round(chin + (0.075 if m.get("lead") else 0.02) * h - c[1], 1)}
                quiet.append((on, b))
                notes.append(f"'{word}' is in front, under the face: no readable place behind the person")
            L = {"id": f"hero-{n}", "type": "space_big", **common, "text": word, "start": on, "end": b, "attach": at, "enter": how, "above": bool(L.get("clear")), "rtl": direction(word) == "rtl", "shadow": 0.62, **L}
            lay = [q for q in space.big_layout(L).units if not q.ink.isEmpty()]
            land = {"box": 0.2, "slide": 0.33}.get(how, min(space.STEP, 0.45 * (b - on) / len(lay)) * (len(lay) - 1) + (0.42 if how == "chain" else 0.24))
            L["sweeps"] = [round(land + 0.12, 3)] if b - on > land + 0.6 else []
            L = _in_view(room, L, at, b)
            (back if where == "behind" else front).append(L)
            hit(on + {"box": 0.03, "slide": 0.08}.get(how, 0.0), {"box": "snap", "slide": "whip_in", "chain": "chain"}.get(how, "letters"), {"box": -9, "chain": -10}.get(how, -13))
            hit(on + 0.1, "sub", -17)
            for q in L["sweeps"]:
                hit(on + q + 0.2, "light_sweep", -19)
            box = [q[1] for q in space.words(L, size)][0]
            if m.get("lead"):
                T_ = lead(m["lead"], a, b, at, box[1] - 0.012 * h, n)
                (back if where == "behind" else front).append({**T_, **({"clear": True} if L.get("clear") else {})})
            if m.get("follow") and where == "behind":  # else both would be under the face
                ts = times(m["follow"], words, on + 0.15, b)
                front.append(ring(m["follow"], a, short, at, n, round(max(on + 0.1, ts[0] - 0.05), 3)))
                quiet.append((round(ts[0] - 0.1, 3), short))
        elif kind == "arc":
            text, outline = m["text"], room.outline(a, b, at)
            for part in (1.0, 0.86, 0.72, 0.6):
                s = _line(text, F["display"], w * 1.05 * part, h * 0.09, 0.125 * u * part)
                for r in np.linspace((f[3] - f[1]) / 2 + 0.6 * s, (f[3] - f[1]) / 2 + 0.24 * h, 9):
                    L = {"id": f"hero-{n}-arc", "type": "space_arc", "font": F["display"], "text": text, "size": s, "r": round(float(r), 1), "start": a, "end": b, "attach": at,
                         "x": round((f[0] + f[2]) / 2, 1), "y": round((f[1] + f[3]) / 2, 1), "times": [round(t - a, 3) for t in times(text, words, a, b)], "line": cols[0], "line_at": round(times(text, words, a, b)[0] - a + 0.1, 3), **({"clear": True} if clear else {}),
                         "tints": [cols[0] if i in m.get("tint", []) else "#ffffff" for i in range(len(text.split()))]}
                    L = _in_view(room, L, at, b)
                    if ok := room.free(L, outline):
                        break
                if ok:
                    break
            if not ok and clear:
                notes.append(f"'{text}' on the circle meets the person: there is no room for it behind")
                L.pop("clear")
            back.append(L)
            for t in L["times"]:
                hit(a + t + 0.1, "swing_in", -16)
        elif kind == "wall":
            q, k = m["cards"], len(m["cards"])
            across = k if k < 4 else 2
            cw = round((0.84 * w - 0.03 * w * (across - 1)) / across)
            down = -(-k // across)
            ch = round(min(cw * 0.86, (0.80 * h - chin) / down - 0.03 * w))
            cards, last = [], a
            for i, c in enumerate(q):
                col, row = i % across, i // across
                t = times(c["say"], words, last, b)[0] if c.get("say") and words else a + (b - a) * (i + 0.6) / (k + 0.8)
                last = t + 0.1
                x = ((across - 1) / 2 - col) * (cw + 0.03 * w) * (1 if rtl else -1)
                cards.append({"x": round(x, 1), "y": round((row - (down - 1) / 2) * (ch + 0.03 * w), 1), "open": round(max(0.3 + 0.35 * i, t - a), 3), **{z: c[z] for z in ("text", "asset") if c.get(z)}})
            texts = [c["text"] for c in q if c.get("text")]
            s = min([fit_size(t, F["display"], cw * 0.84, ch * 0.70, 1.0, wrap="\n" not in t) for t in texts] + [cw * 0.21])
            L = {"id": f"wall-{n}", "type": "space_wall", "font": F["display"], "colors": cols, "ink": m.get("ink", "#241203"), "cards": cards, "size": round(s, 1), "w": cw, "h": ch, "start": a, "end": b, "attach": at,
                 "x": w / 2, "y": round(chin + 0.03 * h + (ch * down + 0.03 * w * (down - 1)) / 2, 1), "mouse": round(0.0052 * u, 2)}
            front.append(_in_view(room, L, at, b))
            quiet.append((a, b))
            hit(a + 0.12, "soft_air", -17)
            for c in cards:
                hit(a + c["open"], "mouse", -9)
                hit(a + c["open"] + 0.06, "snap", -17)
        elif kind == "beam":
            text, left = m["text"], (f[0] + f[2]) / 2 > 0.45 * w  # it opens towards the side with more room
            s = _line(text, F["body"], w * 0.70, h * 0.05, 0.072 * u)
            tip = (0.93 if left else 0.07) * w
            y = max(0.155 * h, f[1] - 0.115 * h)
            L = {"id": f"hero-{n}-beam", "type": "space_beam", **small, "colors": cols, "text": text, "size": s, "angle": 172 if left else 8, "spread": 8, "length": round(1.02 * w), "dot": round(0.034 * u),
                 "gap": 0.05, "start": a, "end": b, "attach": at, "x": round(tip, 1), "y": round(y, 1), "times": [round(t - a, 3) for t in times(text, words, a, b)]}
            back.append(_in_view(room, L, at, b))
            hit(a + 0.02, "open_beam", -9)
        elif kind == "line":
            text = m["text"]
            s = _line(text, F["display"], w * 0.60, h * 0.07, 0.135 * u)
            y, half = chin + 0.09 * h, 0.44 * w
            pts = [(half, 0.024 * h), (0.5 * half, 0.008 * h), (0, 0), (-0.45 * half, -0.006 * h), (-0.80 * half, -0.030 * h), (-0.84 * half, -0.062 * h), (-0.66 * half, -0.070 * h), (-0.58 * half, -0.040 * h), (-0.74 * half, -0.004 * h), (-1.0 * half, 0.014 * h)]
            pts = pts if rtl else [(-p, q) for p, q in pts]
            t0 = times(text, words, a, b)
            front.append({"id": f"line-{n}", "type": "space_stroke", "points": [[round(p, 1), round(q, 1)] for p, q in pts], "color": cols[0], "w": round(0.011 * u, 1), "start": a, "end": b, "attach": at, "x": w / 2, "y": round(y, 1)})
            c = cached(text, F["display"], round(s, 2), None, "center", 1.06).bounds
            L = {"id": f"line-{n}-text", "type": "space_blocks", "font": F["display"], "text": text, "size": s, "start": a, "end": b, "attach": at, "x": round(w / 2 + 0.42 * w - c[2] if rtl else w / 2 - 0.42 * w - c[0], 1), "y": round(y - c[3] - 0.014 * h, 1),
                 "rotation": 1.5 if rtl else -1.5, "times": [round(t - a, 3) for t in t0]}
            front.append(_in_view(room, L, at, b))
            quiet.append((a, b))
            hit(a, "draw_line", -11)
        elif kind == "star":
            text, r = m["text"], 0.125 * u
            on = round(max(a, times(text, words, a, b)[0] - 0.05), 3)
            turn = times(m["roll"], words, on + 0.3, b)[0] if m.get("roll") else on + 0.75
            side = 1 if (f[0] + f[2]) / 2 < w / 2 else -1
            L = {"id": f"star-{n}", "type": "space_star", "font": F["display"], "colors": cols, "ink": m.get("ink", "#241203"), "text": text, "r": round(r, 1), "size": _line(text, F["display"], 1.45 * r, 0.9 * r, r), "start": on, "end": b, "attach": at,
                 "x": round(w / 2 - side * 0.30 * w, 1), "y": round(chin + 0.10 * h, 1), "dx": round(side * 0.56 * w, 1), "dy": round(-0.01 * h, 1), "roll": round(turn - on, 3)}
            front.append(_in_view(room, L, at, b))
            quiet.append((on, b))
            hit(on, "snap", -10)
            hit(turn + 0.02, "tumble", -11)
        covered.append((a, b, " ".join(str(v) for v in [m.get("lead", ""), m.get("word", ""), m.get("follow", "") if kind != "big" or where == "behind" else "", m.get("text", ""), *m.get("rows", []), *(c.get("text", "") for c in m.get("cards", []))])))

    fx, last = [], -9.0
    jumps = [q["start"] / fps for p, q in zip(segs, segs[1:]) if p["source"] != q["source"] or not -3 <= q["in"] - p["out"] <= 1.2 * fps]
    for c in jumps:  # a real jump in the footage; small pauses that were cut out stay unseen
        if c - last > 2.0 and c > 0.2 and c + 0.14 < body_end:
            fx.append({"id": f"cut-{len(fx) + 1}", "type": "fx", "kind": "glitch", "start": round(c - 0.1, 4), "at": round(c, 4), "end": round(c + 0.13, 4)})
            hit(c, "white_flash", -12)
            last = c
    for t in moves:
        if not any(abs(t - q["t"]) < 0.25 and q["name"] != "tick" for q in sfx):
            hit(t, "soft_air", -22)

    dark, blur = SD._steps(dim, base.get("darken", 0), end), SD._steps(soft, base.get("blur", 0), end)
    video["background_fx"] = {"darken": base.get("darken", 0), "blur": base.get("blur", 0), "keyframes": {"darken": dark, "blur": blur}}
    for i, k in enumerate(("light_x", "light_y", "light_r"), 2):
        video["background_fx"][k] = round(light[0][i]) if light else 0
        video["background_fx"]["keyframes"][k] = [q for z in light for q in ([round(z[0] + 0.2, 3), round(z[i])], [round(max(z[1], z[0] + 0.21), 3), round(z[i])])] or [[0, 0]]

    cap = _captions(words, st, segs, analyses, fps, size, body_end, quiet, covered) if words else None
    bars = [x for x in D.graphics({**st, "graphics": []}, brief, {**tl, "layers": []}, end, body_end, None, rtl)[1] if x["type"] != "particles"]
    for x in bars:  # the name and the offer wait until nothing else stands under the face
        x["y"], long = round(h * 0.74), min(x["end"] - x["start"], 3.2)
        gaps = [(p, q) for (_, p), (q, _) in zip([(0, 0.3), *sorted(quiet)], [*sorted(quiet), (body_end, 0)]) if q - p >= 1.6]
        a, b = max(gaps, key=lambda g: min(g[1] - g[0], long), default=(x["start"], x["end"]))
        x["start"], x["end"] = round(a, 3), round(min(b, a + long), 3)
    if cap and bars:  # captions and bars share the place under the face: the captions move up to its edge, or they wait
        top, half = min(x["y"] - 1.25 * x["size"] for x in bars), 1.4 * cap["size"]
        if top - half >= chin + 1.1 * cap["size"]:
            cap["y"] = round(min(cap["y"], top - half), 1)
        else:
            cap["groups"] = [g for g in cap["groups"] if all(g["e"] <= x["start"] or g["s"] >= x["end"] for x in bars)]
    layers = [video, *back, person, *front, *([cap] if cap and cap["groups"] else []), *bars, *fx]
    if cta:
        head, lines = cta.get("headline") or brief.get("brand") or "", [x for x in (cta.get("button"), cta.get("handle")) if x]
        s = fit_size(head, F["display"], w * 0.80, h * (0.20 if "\n" in head or len(head) > 16 else 0.12), 1.0) if head else 40
        size2 = min([_line(x, F["body"], w * 0.80, h * 0.05, 0.062 * u) for x in lines] or [40])
        layers.append({"id": "end-card", "type": "space_sign", "text": head, "font": F["display"], "font2": F["body"], "size": round(s, 1), "size2": size2, "lines": lines, "colors": cols,
                       "logo": "logo" if "logo" in project.data["assets"] else None, "start": round(body_end, 4), "end": end, "y": round(h * 0.42)})
        hit(body_end + 0.50, "reverse", -13)
        hit(body_end + 0.54, "shimmer", -9)
        hit(body_end + 0.52, "sub", -9)
    for x in layers:
        if "end" in x:
            x["end"] = min(x["end"], end)
    tl["layers"] = layers
    if music:
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes += [f"{m['a']:5.1f}s {m['kind']}: {m.get('word') or m.get('text') or ' / '.join(m.get('rows', [])) or ' / '.join(c.get('text', c.get('asset', '')) for c in m.get('cards', []))}" for m in shots]
    if not shots:
        notes.append("Nothing is said in this footage and the brief has no words, so there is little for this style to show")
    return tl, notes


def _camera(shots, words, end, st, cuts):
    """[(time, level 0 wide .. 1 close)]: what each scene wants, and slow changes while the person only talks."""
    # a big word that stays through the next scene would leave the picture if the camera went closer
    kept = [p["kind"] == "big" and q["kind"] in ("wall", "line", "star") for p, q in zip([{"kind": ""}, *shots], shots)]
    plan = [(m["a"], 0.0 if k else CLOSE[m["kind"]]) for m, k in zip(shots, kept)]
    if not plan or plan[0][0] > 0.6:
        plan.insert(0, (0.0, 0.6))
    out, every, starts = [], st["pace"]["change"], sorted({*cuts, *(w["s"] for w in words)})
    talk = [(m["b"], n["a"]) for m, n in zip(shots, [*shots[1:], {"a": end}])] + [(m["a"], m["b"]) for m in shots if m["kind"] == "talk"]
    for t, lv in plan:
        out.append((t, lv))
    for a, b in talk:  # between two scenes the camera goes to the person, and once more if it lasts
        t, lv = a, 0.8
        while b - t > 1.0:
            out.append((round(t, 3), lv))
            t, lv = next((s for s in starts if s > t + every), b), 0.35 if lv > 0.5 else 0.9
    out = sorted(dict(sorted(out)).items())
    keep = out[:1]
    for t, lv in out[1:]:
        if t - keep[-1][0] < 0.5:
            keep[-1] = (keep[-1][0], lv) if len(keep) == 1 else (t, lv)
        elif abs(lv - keep[-1][1]) > 0.04:
            keep.append((t, lv))
    return keep


def _captions(words, st, segs, analyses, fps, size, end, quiet, covered):
    """Small captions for what no other type shows."""
    said = [(a, b, [_bare(x.lstrip("*")) for x in text.split()]) for a, b, text in covered]
    shown = lambda q: any(a - 0.1 <= q["s"] < b and any(z == _bare(q["w"]) or len(z) > 3 and z in _bare(q["w"]) for z in text) for a, b, text in said)
    left = [q for q in words if not shown(q) and not any(a <= q["s"] < b for a, b in quiet)]
    if not left:
        return None
    cap, keep = D.captions(left, st, segs, analyses, fps, size, end), []
    for g in cap["groups"]:
        e = min([g["e"], *(a - 0.02 for a, _ in quiet if a > g["s"])])
        if len(g["words"]) > 1 and e - g["s"] >= 0.3:
            keep.append({**g, "e": round(e, 3)})
    cap["groups"] = keep
    return cap


__all__ = ["direct", "find", "times", "choose", "scripted"]
