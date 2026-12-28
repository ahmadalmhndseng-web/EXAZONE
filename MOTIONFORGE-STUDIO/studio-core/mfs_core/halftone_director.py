"""Automatic editor for the halftone style ("directing": "halftone"): an agency's ad on a clean set, built around the speaker.

The words alone make a film: a small line and a huge word for everything that is read together, spoken lists that build up line by line,
products that jump out from behind the speaker, the place on the map of a phone. For a film worth sending the brief names its scenes:

  scenes [{"say": "words it opens with", "kind": .., "lines": ["small", "*HUGE", "small after it"], "enter": ..}, ..]
    word    lines over and beside the head. "icon": a sign on a tile that pops up beside the head
    cards   items (up to three) that jump out from behind the person, lines above them
    side    the person moves aside and items stack up beside them, each when its "say" is spoken
    list    items ["256GB", ..] that build up line by line next to the person, each when it is said
    phone   nobody on the set: "type" is typed into a search, "row" [title, line below] climbs to the top, "pin" the word at which the
            place is marked on the map
    name    the brand in upright letters, with the logo if there is one
  items are {"asset": name} or {"body": colour, "screen": [colours]}; with "whole" a product is shown whole on its card, "scroll" runs a tall picture
          "tabs": ["small", "words"] for the first and the last card; "front": a word over the desk, in front of everything
  enter   flash (negative) | swap (the person comes nearer and settles, with a ring of lines) | wave (a ring of dots) | ribbon (light, then dots) | none
  colors  "type, light": the first colour is for words, the second for dots, squares and light. The one that can be read is used for words
  person  "desk" (as a rule in a tall picture): they stand small in the middle of the set, at a studio desk that begins where the footage, or a
          table in it, cuts them off. "bust": large, cut off by the edge of the picture. "full": the whole body on the ground, for someone
          who was filmed from head to foot
  behind  "overlap": the huge word stands behind the head, as in the film this style was learnt from. "clear" (as a rule): words never touch the person

The offer is cta {"headline", "note" (such as "for one month"), "items": [..], "price": "7000 AED", "unit", "button", "handle", "icon"}.
"""
import colorsys
import itertools
import math
import re

import numpy as np

from mfs_audio import synth
from mfs_isolation.matting import matte_size
from mfs_motion import halftone as H
from mfs_motion.collage import _mix
from mfs_roto.refine import FINE_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, direction, fit_size

from . import brand_director as B
from . import collage_director as C
from . import director as D
from .errors import StudioError
from .scene_director import CONTACT, _find

KINDS = ("word", "cards", "side", "list", "phone", "name")
ENTER = ("flash", "swap", "wave", "ribbon", "none")
NEEDS = {"cards": "items", "side": "items", "list": "items"}
EARLY = 0.13  # a word starts to come this long before it is said: it is whole when it is heard
OPEN = 0.16  # a scene opens this long before its first word
CLEAR = 26  # units between hair and type


# --- colours ----------------------------------------------------------------------------------------------

def colours(st, brief):
    """Type runs from a dark shade of the brand's colour to a bright one; the brand's second colour is for dots and light."""
    from mfs_qc.checks import _rgb, contrast
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",") if c.strip()] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the colour of the type first, then that of the dots and the light")
    pal = st["palette"]
    ground = _rgb(pal["ground"])
    read = lambda c: contrast(_rgb(c), ground)
    own = asked[0] if asked else pal["hot"]
    spark = asked[1] if len(asked) > 1 else own
    if len(asked) > 1 and read(own) < 3 and read(spark) > read(own):
        own, spark = spark, own
    h, s, v = colorsys.rgb_to_hsv(*_rgb(own))

    def tone(v_): return "#" + "".join(f"{round(255 * q):02x}" for q in colorsys.hsv_to_rgb(h, s, min(1.0, v_)))
    top = v
    while read(tone(top)) < 4.0 and top > 0.05:  # large type must be read on a light ground
        top *= 0.95
    while s > 0.35 and top < 0.80 and read(tone(top * 1.05)) >= 5.2:  # and a dark brand colour gets a bright end
        top *= 1.05
    hot = tone(top)
    return {"ground": pal["ground"], "deep": tone(min(top, v) * 0.42), "hot": hot, "spark": spark if len(asked) > 1 else hot, "ink": _mix(pal["ink"], tone(0.12), 0.5)}


# --- the person ---------------------------------------------------------------------------------------------

class Cast:
    """Who stands on the set: which part of the footage is cut out, where it stands, and where its outline runs."""

    def __init__(self, eye, segs, brief, size, end):
        self.eye, self.S, self.fps = eye, H.stage(*size), eye.fps
        self.full = brief.get("person") == "full"
        self.desk = None
        self.box, self.rect, self.cuts, self.seen = {}, {}, {}, []
        S, self.wide = self.S, self.S["wide"]
        for s in segs:
            a, b = s["start"] / self.fps, min(end, (s["start"] + s["out"] - s["in"]) / self.fps)
            if b - a < 0.1:
                continue
            got = eye.cut(a, b)[0] if eye.person(a, b) else {}
            if not got:
                continue
            q, old = list(got[s["source"]]), self.box.get(s["source"])
            self.box[s["source"]] = q if not old else [min(q[0], old[0]), min(q[1], old[1]), max(q[2], old[2]), min(q[3], old[3])]
            self.seen.append((a, b))
        want = brief.get("person") or ("desk" if S["hh"] > 700 else "bust")
        self.at_desk = want == "desk"
        for src in self.box:
            self._place(src, end)
        if self.at_desk and self.box:
            self._furnish()
        self.here = bool(self.box)
        x = [self._free(src) for src in self.box]
        self.side = -1 if any(c[0] for c in self.cuts.values()) and not any(c[1] for c in self.cuts.values()) else 1  # where there is room to step to
        self.fixed = any(c[0] and c[1] for c in self.cuts.values())
        self.home = max(x, key=abs) if x else 0.0

    def _mattes(self, src, a, b, step):
        for s, f0, f1 in self.eye.parts(a, b):
            if s["source"] == src:
                for n, m in enumerate(self.eye.r.store.read(src, f0, f1, self.eye.r.info(src))):
                    if n % step == 0:
                        yield m

    def _place(self, src, end):
        S, i = self.S, self.eye.an[src]["info"]
        see = np.zeros(matte_size(self.eye.r.info(src))[::-1], np.uint8)
        for m in self._mattes(src, 0, end, 12):
            see = np.maximum(see, m)
        see = see > 128
        if self.at_desk and not self._table(src, end):
            self.at_desk = False
        if self.full:
            ys = np.where(see.any(1))[0]
            self.box[src][3] = min(1.0, ys.max() / see.shape[0] + 0.004)
        x0, y0, x1, y1 = self.box[src] = [round(float(v), 4) for v in self.box[src]]
        mh, mw = see.shape
        body = see[int(y0 * mh):int(y1 * mh)]
        edge = lambda col: float(body[:, col].mean()) > 0.05
        self.cuts[src] = [x0 < 0.01 and edge(1), x1 > 0.99 and edge(-2)]
        if self.at_desk:  # an elbow that touches the edge now and then is rounded off; a body that is cut all along is not
            self.cuts[src] = [bool(v) and float(body[:, c].mean()) > 0.30 for v, c in zip(self.cuts[src], (1, -2))]
            if any(self.cuts[src]):
                self.at_desk = False
                return self._place(src, end)
        ratio = (x1 - x0) * i["width"] / ((y1 - y0) * i["height"])
        hair = np.where(body.any(1))[0].min() / len(body)
        hw, hh = S["hw"], S["hh"]
        if self.at_desk:
            top, foot = -0.31 * hh, 0.345 * hh
            h = (foot - top) / (1 - hair)
        elif self.full:
            h = (0.78 * hh + 0.12 * hh) if not self.wide else 1.62 * hh
            foot = 0.80 * hh if not self.wide else 0.86 * hh
        else:
            top = -0.05 * hh if hh > 700 else -0.12 * hh if not self.wide else -0.74 * hh
            foot = 1.045 * hh  # the last of the footage, where a table begins, stays below the frame
            h = (foot - top) / (1 - hair)
            if all(self.cuts[src]) and not self.wide:
                h = max(h, (2 * hw + 24) / ratio)
        w = h * ratio
        heads = self.eye.faces(0, end).get(src)
        mid = (float(np.median(np.array(heads), 0)[[0, 2]].mean()) - x0) / (x1 - x0) if heads else 0.5
        x = -0.47 * hw if self.wide else 0.0
        self.rect[src] = [round(float(v), 1) for v in (x - mid * w, foot - h, x + (1 - mid) * w, foot)]

    def _table(self, src, end):
        """Where the desk begins: the height at which a table or the edge of the footage cuts the person off. False if that is too high up."""
        x0, y0, x1, y1 = self.box[src]
        heads = self.eye.faces(0, end).get(src)
        ends = []
        for m in self._mattes(src, 0, end, 12):
            mh, mw = m.shape
            f = np.median(np.array(heads), 0) if heads else [x0 + 0.35 * (x1 - x0), 0, x1 - 0.35 * (x1 - x0), y0 + 0.2 * (y1 - y0)]
            half = 1.1 * (f[2] - f[0]) * mw
            mid = (f[0] + f[2]) / 2 * mw
            part = m[:, max(0, int(mid - half)):max(1, int(mid + half))] > 128
            low = np.where(part.any(0), mh - part[::-1].argmax(0), mh)
            ends.append(np.percentile(low, 8) / mh)
        if not ends or not heads:
            return False
        face = float(np.median(np.array(heads), 0)[3] - np.median(np.array(heads), 0)[1])
        cut = float(np.percentile(ends, 15)) - 0.004
        if cut - y0 < 2.0 * face:
            return False
        self.box[src][3] = min(cut, y1) if y1 > cut else y1
        return True

    def _furnish(self):
        """A desk as wide as the arms ever reach where they meet it."""
        lo, hi = [], []
        for src, (l, t, r, b) in self.rect.items():
            q = self.box[src]
            for m in self._mattes(src, 0, 1e9, 6):
                mh, mw = m.shape
                row = np.where((m[int((q[3] - 0.05) * mh):int(q[3] * mh), int(q[0] * mw):int(q[2] * mw)] > 128).any(0))[0]
                if len(row):
                    n = int(q[2] * mw) - int(q[0] * mw)
                    lo.append(l + row[0] / n * (r - l) - (l + r) / 2)
                    hi.append(l + row[-1] / n * (r - l) - (l + r) / 2)
        if not lo:
            return
        a, b = float(np.percentile(lo, 1)) - 26, float(np.percentile(hi, 99)) + 26
        self.desk = {"w": round(b - a), "h": round(0.395 * self.S["hh"]), "x": round((a + b) / 2, 1)}

    def _free(self, src, z=1.0, x=0.0):
        """How far the person must step aside so that an arm the footage cut off ends outside the frame."""
        r, (left, right), hw = self.rect[src], self.cuts[src], self.S["hw"]
        if self.wide and not (left and right):
            return x
        mid = (r[0] + r[2]) / 2
        a, b = mid + (r[0] - mid) * z + x, mid + (r[2] - mid) * z + x
        if left and right:
            return x + max(0, hw + 8 - b) - max(0, a + hw + 8)
        return x + (max(0, hw + 8 - b) if right else -max(0, a + hw + 8) if left else 0)

    def stand(self, z=1.0, x=0.0):
        """(x, size) for a wish, with cut-off arms kept outside the frame."""
        if self.fixed:
            z, x = max(z, 1.0), 0.0
        far = [self._free(src, z, x) for src in self.box]
        return round(max(far, key=lambda v: abs(v - x)) if far else x, 1), z

    def table_at(self, pose):
        """The height of the desk's upper edge, or a place over the chest for someone without one."""
        r = next(iter(self.rect.values()), [0, 0, 0, 0.5 * self.S["hh"]])
        return r[3] + self.desk["h"] * (1 - pose[1]) if self.desk else 0.42 * self.S["hh"]

    def who(self): return {"rect": self.rect, "full": self.full, **({"desk": self.desk} if self.desk else {})}

    def outline(self, a, b, poses):
        """A function (x0, x1) -> the highest point of the person between two places across the frame, for the time from a to b."""
        rows = []
        for src, q in self.box.items():
            see = None
            for m in self._mattes(src, max(0, a - 0.1), b + 0.1, 3):
                see = m > 90 if see is None else see | (m > 90)
            if see is None:
                continue
            mh, mw = see.shape
            part = see[int(q[1] * mh):max(int(q[3] * mh), int(q[1] * mh) + 2), int(q[0] * mw):max(int(q[2] * mw), int(q[0] * mw) + 2)]
            top = np.where(part.any(0), part.argmax(0) / part.shape[0], 9.0)
            for x, z in poses:
                r = self.rect[src]
                r = H._stand({"pose": [[0, x, z, 0]], "who": self.who()}, 0.0, self.S, r)[0]
                xs = r[0] + (np.arange(len(top)) + 0.5) / len(top) * (r[2] - r[0])
                rows.append((xs, np.where(top < 2, r[1] + top * (r[3] - r[1]), 1e9)))

        def low(x0, x1):
            v = [ys[(xs >= x0 - 14) & (xs <= x1 + 14)] for xs, ys in rows]
            return min([float(q.min()) for q in v if len(q)], default=1e9)
        return low


# --- type ------------------------------------------------------------------------------------------------------

def ink(text, font, size):
    b = cached(text, font, size, None, "center").bounds
    return b[2] - b[0], b[3] - b[1]


def split(rows):
    """(small line before, [large lines], small line after), each {"text", "times"}."""
    big = [i for i, r in enumerate(rows) if r["main"]] or [max(range(len(rows)), key=lambda i: len(rows[i]["text"]))]
    one = lambda q: {"text": " ".join(r["text"] for r in q), "times": sum((r["times"] for r in q), [])} if q else None
    return one(rows[:big[0]]), rows[big[0]:big[-1] + 1], one(rows[big[-1] + 1:])


def compose(rows, low, F, S, clear, area=None, most=None):
    """Place the lines of one scene: the large word right over what stands below it, the small one above, the last one beside the head.

    low(x0, x1): the highest point of what stands below. Returns lines with place, size and voice."""
    before, main, after = split(rows)
    hh, hw = S["hh"], S["hw"]
    mid, wide = area or (0, 0.90 * 2 * hw)
    roof = -hh + (225 if hh > 700 else 70)
    z = min(1.0, hh / 960 * 1.25)
    size = min((most or 330) * z, *(fit_size(r["text"], F["display"], wide, 420 * z, 1.0, wrap=False) for r in main))
    thin = 104 * z
    tail = None
    for _ in range(40):
        ws = [ink(r["text"], F["display"], size) for r in main]
        w = max(q[0] for q in ws)
        gap = 0.16 * size
        high = sum(q[1] for q in ws) + gap * (len(ws) - 1)
        s1 = min(thin, 0.42 * size, fit_size(before["text"], F["body"], 0.94 * wide, 200, 1.0, wrap=False)) if before else 0
        h1 = ink(before["text"], F["body"], s1)[1] + 0.12 * size + 18 if before else 0
        base = min(low(mid - w / 2 - 0.05 * size, mid + w / 2 + 0.05 * size), 0.80 * hh)
        foot = base - CLEAR if clear else base + 0.40 * ws[-1][1]
        tail = None
        if after:
            s2 = min(thin, 0.42 * size, fit_size(after["text"], F["body"], 0.94 * wide, 200, 1.0, wrap=False))
            a_w, a_h = ink(after["text"], F["body"], s2)
            way = -1 if direction(main[-1]["text"]) == "rtl" else 1  # where the large word ends
            for side in (way, -way):
                y0 = foot + 24
                room = [mid - wide / 2, mid + wide / 2]
                x = room[0] + a_w / 2 if side < 0 else room[1] - a_w / 2
                if low(x - a_w / 2 - 16, x + a_w / 2 + 16) > y0 + a_h + 10:
                    tail = (x, y0 + a_h / 2, s2)
                    break
            if not tail:  # no room beside the head: it stands between the word and the hair
                b2 = min(low(mid - a_w / 2, mid + a_w / 2) - CLEAR, foot)
                tail = (mid, b2 - a_h / 2, s2)
                foot = b2 - a_h - 0.10 * size - 14
        if foot - high - h1 >= roof:
            break
        size *= 0.94
    out, y = [], foot - high
    if before:
        out.append({"text": before["text"], "times": before["times"], "font": F["body"], "size": round(s1, 1), "x": mid, "y": round(y - h1 + ink(before["text"], F["body"], s1)[1] / 2, 1), "tone": "thin"})
    for r, q in zip(main, ws):
        out.append({"text": r["text"], "times": r["times"], "font": F["display"], "size": round(size, 1), "x": mid, "y": round(y + q[1] / 2, 1), "main": True})
        y += q[1] + gap
    if after:
        out.append({"text": after["text"], "times": after["times"], "font": F["body"], "size": round(tail[2], 1), "x": round(tail[0], 1), "y": round(tail[1], 1), "tone": "thin"})
    return out


# --- scenes -------------------------------------------------------------------------------------------------------

def _timed(lines, words, a, b):
    """The lines of the brief with the time each word is said: words follow each other as they are spoken."""
    said, out, k = [(D.norm(w["w"]), w["s"]) for w in words], [], 0
    last = a + OPEN
    for n, q in enumerate(lines):
        text, ts = q.lstrip("*").strip(), []
        for w in text.split():
            key = D.norm(w)
            hit = next((i for i in range(k, min(len(said), k + 5)) if key and (key in said[i][0] or said[i][0] in key and len(said[i][0]) > 1)), None)
            if hit is not None:
                last, k = said[hit][1], hit + 1
            else:
                last = min(last + (0.14 if ts or out else 0.0), b - 0.3)
            ts.append(last)
        if text:
            out.append({"text": text, "main": q.lstrip().startswith("*") or len(lines) == 1, "times": ts})
    return out


def scripted(words, brief, end):
    rows, k = [], 0
    for n, q in enumerate(brief["scenes"]):
        kind = q.get("kind", "word")
        if kind not in KINDS:
            raise StudioError(f"Unknown kind of scene '{kind}' in the brief. Use: {', '.join(KINDS)}")
        if (need := NEEDS.get(kind)) and not q.get(need):
            raise StudioError(f"Scene {n + 1} of the brief ({kind}) needs '{need}'")
        if q.get("enter", "none") not in ENTER:
            raise StudioError(f"Scene {n + 1} of the brief: enter must be {', '.join(ENTER)}")
        if n:
            hit = _find(words[k + 1:], q.get("say") or "", 0) if q.get("say") else None
            if not hit:
                raise StudioError(f"Scene {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after scene {n}. Said: {' '.join(w['w'] for w in words[k:])}")
            rows[-1]["j"] = k = next(i for i, w in enumerate(words) if w["s"] == hit[0])
        rows.append({**q, "kind": kind, "i": k, "j": len(words), "a": max(0.0, words[k]["s"] - OPEN) if n else 0.0})
    for p, q in zip(rows, [*rows[1:], None]):
        p["b"] = q["a"] if q else end
        mine = words[p["i"]:p["j"]]
        if not p.get("lines") and p["kind"] not in ("list", "name"):
            p["lines"] = _auto_lines(mine)
        p["rows"] = _timed(p.get("lines") or [], mine, p["a"], p["b"])
    return rows


def _auto_lines(mine):
    ws = [w["w"].strip(D.PUNCT) for w in mine]
    big = max(range(len(ws)), key=lambda i: (D.norm(ws[i]) not in D.STOP_N, len(ws[i])))
    return [q for q in (" ".join(ws[:big]), "*" + ws[big], " ".join(ws[big + 1:])) if q.strip("* ")]


def choose(words, brief, st, end, eye, blank_ok):
    """Scenes from the words alone."""
    out, way = [], itertools.cycle(("wave", "swap", "ribbon", "none"))
    pictures, products, used = brief.get("pictures") or [], brief.get("products") or [], set()
    for r in C.plan(words, brief, st, end, eye.person):
        mine = words[r["i"]:r["j"]]
        enter = next(way) if out else "flash"
        mine_pic = B.pictured(mine, pictures, used)
        if r["kind"] == "list":
            first = r["items"][0]["s"]
            lead = " ".join(w["w"].strip(D.PUNCT) for w in mine if w["s"] < first - 1e-6)
            out.append({"kind": "list", "i": r["i"], "j": r["j"], "a": r["a"], "b": r["b"], "items": [{"text": q["text"], "t": q["s"]} for q in r["items"]], "enter": enter,
                        "rows": [{"text": lead, "main": False, "times": [w["s"] for w in mine if w["s"] < first - 1e-6]}] if lead else []})
            continue
        if r["kind"] == "place":
            said = " ".join(w["w"].strip(D.PUNCT) for w in mine)
            rows = _timed(_auto_lines(mine), mine, r["a"], r["b"]) if len(mine) < 7 else _timed(["*" + C._rows(brief["place"])[0]], mine, r["a"], r["b"])
            out.append({"kind": "phone", "i": r["i"], "j": r["j"], "a": r["a"], "b": r["b"], "rows": rows, "enter": "none", "pin": C._rows(brief["place"])[0], "place": said})
            continue
        bs = B.stacks(mine, brief, st)
        for n, q in enumerate(bs):
            a = r["a"] if n == 0 else max(r["a"], q["s"] - OPEN)
            b = bs[n + 1]["s"] - OPEN if n + 1 < len(bs) else r["b"]
            text = " ".join(x["text"] for x in q["rows"])
            scene = {"kind": "word", "i": r["i"], "j": r["j"], "a": a, "b": b, "rows": q["rows"], "enter": enter if n == 0 else "none"}
            if n == 0 and mine_pic:
                used.add(mine_pic["asset"])
                scene.update(kind="cards", items=[mine_pic])
            elif n == 0 and r["kind"] == "products":
                scene.update(kind="cards", items=products[:3])
            elif any(k in D.norm(w) for w in text.split() for k in CONTACT):
                scene["icon"] = "chat"
            out.append(scene)
    done = []
    for r in out:  # a phone needs time for its search and its map: what is said next is written over it
        p = done[-1] if done else None
        if p and p["kind"] == "phone" and p["b"] - p["a"] < 2.4 and r["kind"] == "word":
            p["b"], p["j"] = r["b"], r["j"]
            p["rows"] = [*p["rows"], *({**q, "main": False} for q in r["rows"])]
            p["place"] = " ".join(q["text"] for q in p["rows"] if q["times"][0] >= p["rows"][0]["times"][0])
        else:
            done.append(r)
    return done


# --- the whole thing -------------------------------------------------------------------------------------------------

def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, files = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    if brief.get("person", "bust") not in ("bust", "full", "desk"):
        raise StudioError("person must be desk, bust or full")
    tl = T.new(*size, fps, name)
    spoken = any(a["speech"]["words"] for a in analyses)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta, body = brief.get("cta"), segs[-1]["start"] + T.length(segs[-1])
    words = [w for w in C.mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body / fps]
    whole = body
    if cta:  # the last words can be said over the offer
        last = _find(words, brief["end_on"], 0) if brief.get("end_on") and words else None
        if last:
            body = round(max(0, last[0] - OPEN) * fps)
            words = [w for w in words if w["s"] < last[0] - 1e-6]
        elif words:
            body = min(body, round((words[-1]["e"] + 0.30) * fps))
        need = 3.0 + 0.22 * len(cta.get("items") or []) + (0.5 if cta.get("price") else 0)
        segs[-1]["hold"] = max(round(need * fps) - (whole - body), 0)
        if brief.get("length"):
            segs[-1]["hold"] = max(segs[-1]["hold"], min(round(float(brief["length"]) * fps) - whole, segs[-1]["hold"] + 2 * fps))
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = math.floor(T.seconds(tl) * 1e4) / 1e4, body / fps  # never past the last frame by rounding
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "isolation": "fine", "matte": dict(FINE_EDGE), "shapes": [], "shadow": 0}]
    pal, S, eye = colours(st, brief), H.stage(*size), C.Eye(project, tl, analyses, say)
    hw, hh, wide = S["hw"], S["hh"], S["wide"]
    cast = Cast(eye, segs, brief, size, body_end)
    clear = brief.get("behind", "clear") == "clear"
    rtl = direction(" ".join(w["w"] for w in words) or brief.get("headline") or "م") == "rtl"

    if words and brief.get("scenes"):
        rows = scripted(words, brief, body_end)
    elif words:
        rows = choose(words, brief, st, body_end, eye, cast.here)
    else:  # silent footage: what the brief says, on the beat
        texts = [q for q in [brief.get("headline"), *(brief.get("keywords") or [])] if q]
        if not texts:
            raise StudioError("Nothing is said in this footage and the brief has no words. This style is made of words: give the brief a headline and keywords")
        step = body_end / len(texts)
        rows = []
        for n, q in enumerate(texts):
            ls = C._rows(q)
            rows.append({"kind": "word", "i": 0, "j": 0, "a": n * step, "b": (n + 1) * step, "enter": "flash" if not n else ("wave", "swap", "ribbon")[n % 3],
                         "rows": [{"text": x, "main": k == len(ls) - 1, "times": [n * step + 0.25 + 0.16 * (k + m) for m in range(len(x.split()))]} for k, x in enumerate(ls)]})
    if words and brief.get("headline") and not C.spoken_early(C._rows(brief["headline"]), words):
        notes.append("The headline is not said, so it is not shown: this style writes what is heard. Give the first of the brief's scenes lines to show it")

    L = {"id": "film", "type": "halftone", "kind": "film", "start": 0.0, "end": round(body_end if cta else end, 4), "font": F["display"], "small": F["body"], "colors": pal, "words": [],
         "pose": [], "show": [], "swaps": [], "flashes": [], "waves": [], "ribbons": [], "bars": [], "squares": [], "cards": [], "tiles": [], "phones": []}
    if cast.here:
        L["who"], L["box"] = cast.who(), cast.box
    sfx, seed, turn = [], itertools.count(1), itertools.cycle(("data", "ping"))
    ding = lambda t, what, g: sfx.append({"t": round(min(max(t, 0), end), 3), "name": what, "gain_db": g})
    area0 = (0.44 * hw, 0.98 * hw) if wide else None
    off = []  # when nobody is on the set
    brand = (brief.get("brand") or (cta or {}).get("headline") or "").replace("|", " ").strip()
    where = cast.stand(1.0, cast.home)
    L["pose"].append([0.0, *where, 0])
    aside = cast.side

    for n, r in enumerate(rows):
        a, b, kind, enter = r["a"], r["b"], r["kind"], r.get("enter", "flash" if n == 0 else "none")
        nxt = rows[n + 1] if n + 1 < len(rows) else None
        if kind == "side" and wide:  # beside the person is where the words are
            kind = "cards"
        stop = round(b - H.GONE - 0.01, 3) if nxt or cta else L["end"] + 1
        after_phone = n and rows[n - 1]["kind"] == "phone"
        if kind != "phone" and after_phone and enter == "none":
            enter = "swap"

        # where the person stands
        if kind == "side" and not wide:
            now = cast.stand(0.74, aside * 0.38 * hw) if cast.desk else cast.stand(0.94, aside * 0.44 * hw)
        elif kind == "list" and not wide:
            now = cast.stand(0.76, 0.0) if cast.desk else cast.stand(0.80, aside * 0.40 * hw)
        elif kind == "cards" and cast.desk:
            now = cast.stand(0.72, 0.0)
        else:
            now = cast.stand(1.0, 0.0)
        near = (now[0], round(now[1] * (1.02 if cast.desk else 1.03), 4))  # they come a little nearer as long as they speak
        if kind != "phone":
            jump = enter == "swap" or after_phone
            L["pose"].append([round(a, 3), *now, 0 if jump or n == 0 else 0.46])
            L["pose"].append([round(a + 0.5, 3), *near, round(max(b - a - 0.5, 0.2), 3)])
        poses = [now, near]

        # how the scene opens
        eye_y = 0.02 * hh
        if enter == "flash":
            L["flashes"].append(round(a, 3))
            ding(a, "whip_in", -12)
            ding(a + 0.10, "boom", -14)
            if n:
                way = -1 if rtl else 1
                L["bars"].append({"t": round(a + 0.12, 3), "x": round(-way * 0.92 * hw, 1), "way": way, "y": round(-0.40 * hh, 1), "w": round(0.78 * hw)})
        elif enter == "swap":
            L["swaps"].append(round(a, 3))
            L["waves"].append({"t": round(a + 0.05, 3), "kind": "lines", "x": now[0], "y": round(0.22 * hh, 1)})
            ding(a - 0.02, "whoosh", -12)
            ding(a + 0.06, "impact", -17)
        elif enter in ("wave", "ribbon"):
            if enter == "ribbon":
                L["ribbons"].append({"t": round(max(0, a - 0.34), 3), "way": "up", "x": round(now[0] - 20, 1), "top": round(-0.36 * hh, 1)})
                ding(a - 0.10, "open_beam", -11)
            L["waves"].append({"t": round(a + 0.02, 3), "kind": "dots", "x": now[0], "y": eye_y})
            ding(a + 0.04, "soft_air" if enter == "wave" else "boom", -13)

        low = cast.outline(a, b, poses) if cast.here and kind != "phone" else (lambda x0, x1: 0.35 * hh)
        area, most, extra = area0, None, []

        if r["rows"] and kind != "list" and stop <= L["end"]:  # a word that is said last still stands for a moment
            for q in r["rows"]:
                if q["main"]:
                    late = q["times"][-1] - EARLY + H.spread(q["text"].split()[-1]) + H.RISE + 0.40 - stop
                    if late > 0:
                        q["times"] = [max(a + 0.10, t - min(late, 0.45)) for t in q["times"]]
        if n == 0 and kind != "list":  # the first picture of the film is what people see before it plays
            for q in r["rows"]:
                q["times"] = [t if t > 2.0 else -0.6 for t in q["times"]]
        if kind == "cards":
            items = r["items"][:3]
            m = len(items)
            order = [0] if m == 1 else [1, 0] if m == 2 else [1, 0, 2]  # the first one stands in the middle
            top = min(low(now[0] - 200, now[0] + 200), 0.5 * hh)
            u = min(1.0, hh / 960 * 1.1)
            cx = 0.44 * hw if wide else now[0]
            if wide:
                top = 0.62 * hh
            for i, q in enumerate(items):
                slot = order.index(i) if m > 1 else 0
                x = cx + ((slot - (m - 1) / 2) * 336 * u if m > 1 else 0)
                x = min(max(x, -hw + 180 * u), hw - 180 * u) if not wide else x
                centre = m != 2 and i == 0
                w, h = (400, 470) if centre else (318, 400)
                if m == 1:
                    w, h = 620, 470
                t = max(a + (0.10 if n else 0.0) + 0.07 * i, (_find(words[r["i"]:r["j"]], q["say"], 0) or [0])[0] - 0.12 if q.get("say") else 0)
                L["cards"].append({**{k: v for k, v in q.items() if k != "say"}, "t": round(t, 3), "end": stop, "x": round(x, 1), "y": round(top - (40 if centre else 10) * u - 0.16 * h * u + (0 if centre else 26 * u), 1),
                                   "w": round(w * u), "h": round(h * u), "from": [cx, round(top + 120, 1)], "tilt": 0 if centre else (3.5 if slot > (m - 1) / 2 else -3.5), "spin": 18 if slot > (m - 1) / 2 else -18})
                ding(t + 0.05, "pop", -13)
            L["cards"].append(L["cards"].pop(-m))  # the middle one lies on top
            on = sorted(L["cards"][-m:], key=lambda q: -q["x"] if rtl else q["x"])
            for text, q in zip(r.get("tabs") or [], [on[0], on[-1]] if m > 1 else on):
                hit = _find(words[r["i"]:r["j"]], text, 0)
                extra.append({"text": text, "times": [hit[0] if hit else q["t"] + 0.3] * len(text.split()), "font": F["body"], "size": round(62 * u, 1), "x": q["x"], "y": round(q["y"] - q["h"] / 2 - 4, 1), "tab": True, "over": True})
            if r.get("front"):
                hit, text = _find(words[r["i"]:r["j"]], r["front"], 0), r["front"]
                size_ = min(150.0, fit_size(text, F["display"], 1.30 * hw, 300, 1.0, wrap=False))
                extra.append({"text": text, "times": [hit[0] if hit else a + 0.9] * len(text.split()), "font": F["display"], "size": round(size_, 1), "x": now[0], "y": round(cast.table_at(now) + 0.24 * hh * now[1], 1), "tone": "front", "main": True, "over": True})
            ding(a + 0.12, "boom", -13)
            roof_ = min(q["y"] - q["h"] / 2 for q in L["cards"][-m:]) - 8
            body_ = low
            low = lambda x0, x1, f=body_, y=roof_: min(f(x0, x1), y)
            most = 250
        elif kind == "side":
            items, u = r["items"][:3], min(1.0, hh / 960 * 1.15)
            spots = [(0.02, -0.02, 6), (-0.05, 0.24, -6), (0.06, 0.47, 5)] if not wide else [(0.0, -0.45, 5), (-0.06, 0.05, -6), (0.06, 0.55, 5)]
            cx = -aside * 0.56 * hw + (0 if not wide else 0.0)
            for i, q in enumerate(items):
                hit = _find(words[r["i"]:r["j"]], q["say"], 0) if q.get("say") else None
                t = max(a + 0.12 + (0.0 if hit else 0.5 * i), hit[0] - 0.14 if hit else 0)
                dx, dy, tilt = spots[i]
                L["cards"].append({**{k: v for k, v in q.items() if k != "say"}, "t": round(t, 3), "end": stop, "x": round(cx + dx * hw, 1), "y": round(dy * hh, 1), "w": round(330 * u), "h": round(430 * u), "tilt": tilt, "line": True, "rim": "#ffffff"})
                L["squares"].append({"t": round(t, 3), "x": round(cx + dx * hw, 1), "y": round(dy * hh, 1), "seed": next(seed)})
                ding(t + 0.02, "draw_line", -15)
                ding(t + 0.18, "pop", -13)
            roof_ = min(q["y"] - q["h"] / 2 for q in L["cards"][-len(items):]) - 16
            body_ = low
            low = lambda x0, x1, f=body_, y=roof_: min(f(x0, x1), y if x0 < cx + 190 and x1 > cx - 190 else 1e9)
        elif kind == "phone":
            top = -0.36 * hh if not wide else -0.86 * hh
            u = min(1.06, (0.92 * hh - top) / H.PHONE[1])
            ph = {"t": round(max(0, a + 0.02), 3), "end": stop, "s": round(u, 3), "y": round(top + H.PHONE[1] / 2 * u, 1), "x": 0 if not wide else round(-0.45 * hw, 1), "rtl": rtl,
                  "type": r.get("type") or brand or " ".join(q["text"] for q in r["rows"]), "row": r.get("row") or [brand or r.get("place", ""), (r.get("place") if brand else None) or (cta or {}).get("handle", "")], "icon": r.get("icon", "home")}
            typed = 0.35 + 0.05 * len(ph["type"])
            ph["climb"] = round(typed + 0.35, 3)
            if r.get("pin"):
                hit = _find(words[r["i"]:r["j"]], r["pin"], 0) if isinstance(r["pin"], str) else None
                ph["pin"] = round(max(typed, (hit[0] - a - 0.18) if hit else ph["climb"] + 0.5), 3)
                ding(a + ph["pin"] + 0.20, "ping", -11)
                ding(a + ph["pin"] + 0.20, "impact", -17)
            L["phones"].append(ph)
            if cast.here and n:  # the person walks out as the light crosses the picture
                L["pose"].append([round(a - 0.14, 3), round(aside * (2.3 * hw), 1), 1.0, 0.32])
                L["ribbons"].append({"t": round(max(0, a - 0.26), 3), "way": "across", "y": round(0.05 * hh, 1), "go": aside, "long": 0.55})
            off.append((round(a + (0.16 if n else 0), 3), b))
            L["waves"].append({"t": round(a + 0.22, 3), "kind": "dots", "x": ph["x"], "y": round(0.1 * hh, 1)})
            ding(a - 0.05, "fly_through", -10)
            for i in range(0, len(ph["type"]), 2):
                ding(a + 0.38 + 0.05 * i, "click", -19)
            ding(a + ph["climb"] + 0.2, "swish", -14)
            low = (lambda x0, x1, y=top - 14: y) if not wide else (lambda x0, x1: 0.45 * hh)
            most = 250
            if r.get("sign", "search"):
                L["tiles"].append({"t": round(a + 0.42, 3), "end": stop, "x": round(ph["x"] - (1 if rtl else -1) * (H.PHONE[0] / 2 * u + 18), 1), "y": round(top + 232 * u, 1), "icon": r.get("sign", "search"), "s": round(136 * u), "tilt": -9 if rtl else 9})
                ding(a + 0.46, "pop", -13)

        # the words
        made = []
        if kind == "list":
            mine = words[r["i"]:r["j"]]
            items = []
            for i, q in enumerate(r["items"]):
                q = {"text": q} if isinstance(q, str) else dict(q)
                if "t" not in q:
                    hit = _find(mine, q.pop("say", q["text"]), items[-1]["t"] + 0.05 if items else 0)
                    q["t"] = hit[0] if hit else (items[-1]["t"] + 0.4 if items else a + 0.3)
                items.append(q)
            side = (1 if rtl else -1) if cast.desk else -aside if not wide else 1  # the lines stand where the person does not
            x_edge = side * (hw - 90)
            room, roof = 1.36 * hw if not wide else 0.95 * hw, -hh + (225 if hh > 700 else 70)
            lead = split(r["rows"])[0] or split(r["rows"])[1][0] if r["rows"] else None
            s = min((235.0 if cast.desk else 190.0) * min(1.0, hh / 960 * 1.2), *(fit_size(q["text"], F["display"], room, 999, 1.0, wrap=False) for q in items))
            right = rtl if not wide else True
            for _ in range(40):
                sizes = [ink(q["text"], F["display"], s) for q in items]
                gap, w = 0.24 * s, max(q[0] for q in sizes)
                s1 = min(0.50 * s, 84, fit_size(lead["text"], F["body"], room, 200, 1.0, wrap=False)) if lead else 0
                h1 = ink(lead["text"], F["body"], s1)[1] + 0.30 * s if lead else 0
                x0, x1 = (x_edge - w, x_edge) if side > 0 else (x_edge, x_edge + w)
                high = sum(q[1] for q in sizes) + gap * (len(items) - 1) + h1
                foot = min(low(x0, x1) - CLEAR, (0.50 if not wide else 0.6) * hh)
                if foot - high >= roof:
                    break
                s *= 0.95
            y = min(foot, max(roof + high, -0.10 * hh)) - high if foot < 0.4 * hh else -0.30 * hh - high / 2
            y = max(y, roof)
            put = lambda text, font, size_, h_, y_: round((x1 if right else x0) + (-1 if right else 1) * ink(text, font, size_)[0] / 2, 1)
            if lead:
                made.append({"text": lead["text"], "times": lead["times"], "font": F["body"], "size": round(s1, 1), "x": put(lead["text"], F["body"], s1, 0, 0), "y": round(y + (h1 - 0.30 * s) / 2, 1), "tone": "thin"})
                y += h1
            for i, (q, (w_, h_)) in enumerate(zip(items, sizes)):
                if i % 2:
                    L["waves"].append({"t": round(max(a, q["t"] - 0.05), 3), "kind": ("dots", "lines")[i // 2 % 2], "x": round((x0 + x1) / 2, 1), "y": round(y + h_ / 2, 1)})
                made.append({"text": q["text"], "times": [q["t"] + 0.08 * i for i in range(len(q["text"].split()))], "font": F["display"], "size": round(s, 1), "x": put(q["text"], F["display"], s, h_, 0), "y": round(y + h_ / 2, 1), "main": True})
                y += h_ + gap
        elif kind == "name":
            text = r.get("text") or brand
            hit = _find(words[r["i"]:r["j"]], text, 0)
            lead = [{**x, "main": False} for x in r["rows"]]
            made = compose([*lead, {"text": text, "main": True, "times": [hit[0] if hit else (r["rows"][-1]["times"][-1] + 0.12 if r["rows"] else a + 0.3)] * len(text.split())}], low, F, S, clear, area, 270)
            for q in made:
                q["upright"] = True
            if "logo" in files:
                big = next(q for q in made if q.get("main"))
                first = min(made, key=lambda q: q["y"])
                y = first["y"] - ink(first["text"], first["font"], first["size"])[1] / 2 - 120
                if y - 95 > -hh + 90:
                    L["tiles"].append({"t": round(big["times"][0] - 0.05, 3), "end": stop, "asset": "logo", "x": big["x"], "y": round(y, 1), "s": 180, "tilt": -6})
                    ding(big["times"][0], "pop", -10)
        elif r["rows"]:
            made = compose(r["rows"], low, F, S, clear or kind in ("cards", "side", "phone"), area, most)
        for i, q in enumerate([*made, *extra]):
            ts = [round(max(t - EARLY, a + 0.02) if n else t - EARLY, 3) for t in q["times"]]
            slant = 0 if q.pop("upright", False) else 0.21 if direction(q["text"]) == "ltr" else 0.15
            q.update(t=ts[0], times=ts, slant=slant, behind=kind != "phone" and not q.pop("over", False), to=[now[0] if kind != "phone" else q["x"], round(min(q["y"] + 160, 0.1 * hh), 1)])
            if stop <= L["end"]:
                q["end"] = max(stop, round(ts[-1] + 0.25, 3)) if stop - ts[-1] < 0.25 else stop
            L["words"].append(q)
            if q.get("main"):
                w_, h_ = ink(q["text"], q["font"], q["size"])
                first = 1 if direction(q["text"]) == "rtl" else -1
                L["squares"] += [{"t": round(ts[0] - 0.03, 3), "x": round(q["x"] + first * 0.46 * w_, 1), "y": round(q["y"] - 0.62 * h_, 1), "seed": next(seed)},
                                 {"t": round(ts[0] + 0.10, 3), "x": round(q["x"] - first * 0.50 * w_, 1), "y": round(q["y"] + 0.35 * h_, 1), "seed": next(seed)}]
                what = next(turn)
                ding(ts[0] + 0.05, what, -17 if what == "data" else -14)
            elif i == 0:
                ding(ts[0], "tick", -20)
        if r.get("icon") and kind == "word":
            spot = _beside(low, made, S, aside, 175)
            t = max([q["times"][0] for q in made if q.get("main")] or [a + 0.3]) + 0.18
            if spot and stop - t > 0.7:  # a sign nobody has time to see is left out
                L["tiles"].append({"t": round(t, 3), "end": stop, "icon": r["icon"], "x": spot[0], "y": spot[1], "s": spot[2], "tilt": 9 if spot[0] > 0 else -9})
                ding(t + 0.05, "pop", -12)

    # when somebody is on the set
    marks = sorted(cast.seen) if cast.here else []
    for a, b in marks:
        for p, q in off:
            if p < b and q > a:
                if p - a > 0.05:
                    L["show"].append([round(a, 3), p])
                a = q
        if b - a > 0.05:
            L["show"].append([round(a, 3), round(max(b, L["end"]) if b >= body_end - 0.05 else b, 3)])
    L["pose"].sort(key=lambda q: q[0])
    _hand_over(L["pose"])
    tl["layers"].append(L)

    if cta:
        L["waves"].append({"t": round(body_end - H.WAVES["fill"], 4), "kind": "fill", "x": 0, "y": round(0.1 * hh, 1)})
        ding(body_end - 0.10, "whoosh", -9)
        ding(body_end + 0.02, "boom", -9)
        for q in L["words"]:
            if q.get("end", 99) > body_end - 0.36 and q["times"][-1] < body_end - 0.8:
                q["end"] = round(body_end - 0.12, 3)
        tl["layers"].append(offer(cta, brief, F, pal, S, round(body_end, 4), end, "logo" in files, rtl, ding))
    for name_ in ("show", "swaps", "flashes", "waves", "ribbons", "bars", "squares", "cards", "tiles", "phones"):
        if not L[name_] and name_ != "show":
            L.pop(name_)
    if music:
        gaps = sorted({round(body_end + 0.02, 2), *(round(t, 2) for t in L.get("flashes", []) if t > 1)})
        tl["audio"]["music"] = {**music, **({"gaps": gaps} if music.get("mood") else {})}
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes.append(f"{sum(a['info']['duration'] for a in analyses):.1f}s of footage became {end:.1f}s in {len(rows)} scenes")
    notes += [f"{r['a']:5.1f}s {r['kind']}" + (f" ({r['enter']})" if r.get("enter", "none") != "none" else "") + ": " + " / ".join(q["text"] for q in L["words"] if (r["a"] - 0.01 <= q["t"] or r is rows[0]) and q["t"] < r["b"] - 0.01) for r in rows]
    shown = {D.norm(w) for q in L["words"] for w in q["text"].split()} | {D.norm(w) for q in L.get("phones", []) for x in q["row"] for w in (x or "").split()}
    if brief.get("scenes") and (gone := [w["w"] for w in words if D.norm(w["w"]) not in shown]):
        notes.append("Said and not written on screen: " + " ".join(gone))
    if not cast.here:
        notes.append("Nobody was found in this footage, so the film is type, cards and light alone")
    elif cast.fixed and not wide:
        notes.append("Both arms are cut off by the edge of the footage, so the person cannot step aside or stand smaller. Filmed from further away, with room on both sides, this style shows more")
    return tl, notes


def _hand_over(keys):
    """A move ends where the next one begins."""
    for p, q in zip(keys, keys[1:]):
        p[3] = round(min(p[3], max(0.0, q[0] - p[0])), 3) if q[3] == 0 else p[3]


def _beside(low, made, S, side, s):
    """Where a tile can stand next to the head, below the words and clear of the person."""
    foot = max((q["y"] + ink(q["text"], q["font"], q["size"])[1] / 2 for q in made), default=-0.4 * S["hh"])
    for s_ in (s, 0.85 * s, 0.7 * s):
        for way in (-side, side):
            x = way * (S["hw"] - 70 - s_ / 2)
            y = foot + 46 + s_ / 2
            if low(x - s_ / 2 - 12, x + s_ / 2 + 12) > y + s_ / 2 + 14:
                return round(x, 1), round(y, 1), round(s_)
    return None


# --- the offer --------------------------------------------------------------------------------------------------------------

def offer(cta, brief, F, pal, S, a, end, logo, rtl, ding):
    """The card at the end: whose offer, what is in it, what it costs, what to do, and how to reach them."""
    hw, hh, long = S["hw"], S["hh"], end - a
    title = (cta.get("headline") or brief.get("brand") or "").replace("|", " ").strip()
    note, items, price = cta.get("note"), list(cta.get("items") or [])[:7], str(cta.get("price") or "").strip()
    L = {"id": "end-card", "type": "halftone", "kind": "end", "start": a, "end": end, "font": F["wide"], "small": F["body"], "colors": pal, "words": []}
    u = 1.0
    w = min(756, 1.72 * hw) * (1 if not S["wide"] else 1.15)
    bold = "ibm-plex-sans-arabic:700 / montserrat:700"
    inside = w - 104
    parts = []  # (what, height, space above)
    if title:
        parts.append(("title", 84 if items or price else 150, 0))
    if note:
        parts.append(("note", 50, 24))
    step = 74 if len(items) > 5 else 84
    if items:
        parts.append(("items", step * len(items) - (step - 44), 46))
    if price:
        parts.append(("price", 132, 84))
        if cta.get("unit"):
            parts.append(("unit", 40, 20))
    if cta.get("button"):
        parts.append(("button", 78, 56))
    R = 80 if logo or brief.get("brand") else 0
    head, foot = (R + 44 if R else 70), 74
    high = sum(h + g for _, h, g in parts) + head + foot
    bar = 146 if cta.get("handle") else 0
    total = high + R + (bar + 38 if bar else 0)
    limit = (0.80 if hh > 700 else 0.90) * 2 * hh
    u = min(1.22 * u, limit / total, 1.84 * hw / w)
    y0 = -total * u / 2 - 0.045 * hh * (hh > 700) + R * u
    L["card"] = {"w": round(w * u), "h": round(high * u), "y": round(y0 + high * u / 2, 1)}
    if R:
        L["mark"] = {"t": 0.30, "y": round(y0, 1), "r": round(R * u), **({"asset": "logo", "tint": "#ffffff"} if logo else {"text": brief["brand"].replace("|", " ")})}
        ding(a + 0.34, "swing_in", -14)
    ding(a + 0.10, "fly_through", -11)
    y, t = y0 + head * u, 0.36
    fit = lambda text, font, most, wide, tall: round(min(most * u, fit_size(text, font, wide * u, tall * u, 1.0, wrap=False)), 1)

    def word(text, font, size, x, y_, t_, **k):
        L["words"].append({"text": text, "font": font, "size": size, "x": round(x, 1), "y": round(y_, 1), "t": round(t_, 3), "times": [round(t_ + 0.05 * i, 3) for i in range(len(text.split()))], "tone": "ink", **k})
    for what, h, gap in parts:
        y += gap * u
        mid = y + h * u / 2
        if what == "title":
            word(title, F["wide"], fit(title, F["wide"], 86 if items or price else 170, inside, h), 0, mid, t, main=True, flat=True)
            ding(a + t + 0.05, "data", -17)
            t += 0.22
        elif what == "note":
            word(note, bold, fit(note, bold, 48, inside, h), 0, mid, t)
            t += 0.14
        elif what == "items":
            side, L["items"] = 1 if rtl else -1, []
            size = min(fit(q, bold, 43, inside - 66, 54) for q in items)
            for i, q in enumerate(items):
                y_ = y + (22 + step * i) * u
                w_ = ink(q, bold, size)[0]
                L["items"].append({"t": round(t, 3), "x": round(side * (inside / 2 - 20) * u, 1), "y": round(y_, 1), "s": round(u, 3)})
                word(q, bold, size, side * ((inside / 2 - 62) * u - w_ / 2), y_, t + 0.03, still=True)
                ding(a + t + 0.04, "tick", -13)
                t += 0.14
        elif what == "price":
            L["rule"] = {"t": round(t, 3), "y": round(y - 42 * u, 1)}
            digits = re.search(r"\d[\d,.]*", price)
            run = {}
            if digits and digits[0].replace(",", "").isdigit():
                n = int(digits[0].replace(",", ""))
                run = {"count": [round(n * 0.12), n], "digits": digits[0], "run": 0.85}
            word(price, F["price"], fit(price, F["price"], 176, inside, h), 0, mid, t + 0.10, main=True, flat=True, still=not run, **run)
            if run:
                L["words"][-1]["still"] = True
                for i in range(9):
                    ding(a + t + 0.12 + 0.85 * (i / 9) ** 1.8, "click", -15)
            ding(a + t + 0.10 + run.get("run", 0), "ding", -12)
            t += 0.30 + run.get("run", 0) * 0.7
        elif what == "unit":
            word(cta["unit"], bold, fit(cta["unit"], bold, 42, inside, h), 0, mid, t)
            t += 0.1
        else:
            text = cta["button"]
            size = fit(text, F["wide"], 52, inside - 160, 44)
            wide = max(ink(text, F["wide"], size)[0] + 150 * u, 416 * u)
            L["button"] = {"t": round(t, 3), "y": round(mid, 1), "w": round(wide), "h": round(h * u), "press": round(min(t + 0.9, long - 0.6), 3), "shine": [round(t + 0.45, 3), round(t + 1.8, 3)]}
            word(text, F["wide"], size, 0, mid, t, tone="white", still=True, part="button")
            ding(a + t + 0.05, "pop", -11)
            ding(a + L["button"]["press"], "mouse", -8)
            ding(a + t + 0.50, "light_sweep", -19)
            t += 0.24
        y += h * u
    if bar:
        rows_, thin = C._rows(cta["handle"])[:2], "ibm-plex-sans-arabic:500 / montserrat:500"
        y = y0 + (high + 38 + bar / 2) * u
        size = min(fit(q, thin, 44 if len(rows_) > 1 else 50, w - 330, 54) for q in rows_)
        side, whole = 1 if rtl else -1, max(600 * u, max(ink(q, thin, size)[0] for q in rows_) + 300 * u)
        L["bar"] = {"t": round(t, 3), "y": round(y, 1), "w": round(whole), "h": round(bar * u), "icon": cta.get("icon", "chat"), "icon_x": round(side * (whole / 2 - 70 * u), 1)}
        for i, q in enumerate(rows_):
            x_ = side * (whole / 2 - 136 * u - ink(q, thin, size)[0] / 2)
            word(q, thin, size, x_, y + ((i - 0.5) * 54 * u if len(rows_) > 1 else 0), t + 0.22 + 0.12 * i, tone="white", still=True)
        ding(a + t + 0.12, "swish", -14)
        ding(a + t + 0.30, "ping", -14)
    late = max((q["t"] for q in L["words"]), default=0)
    if late > long - 1.0:  # a short ending: everything comes sooner
        k = max(0.3, (long - 1.0) / late)
        for q in [*L["words"], *L.get("items", []), *(L[n] for n in ("rule", "button", "bar", "mark") if n in L)]:
            q["t"] = round(q["t"] * k, 3)
            if "times" in q:
                q["times"] = [round(v * k, 3) for v in q["times"]]
    return L

