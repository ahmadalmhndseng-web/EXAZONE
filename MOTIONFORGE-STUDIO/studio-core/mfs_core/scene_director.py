"""Automatic editor for styles whose type and products live inside the scene ("directing": "scene").

The words decide what happens: a spoken list of amounts becomes a running number, a second list becomes pills that open
on each word, words for models and colours bring out the products, words for contacting bring an incoming call. The camera
keeps changing between wide and close, on words, and every layer is placed for the moment the camera rests.
"""
import re

import numpy as np

from mfs_audio import synth
from mfs_comp import placement
from mfs_footage.speech import is_arabic
from mfs_render.render import Renderer
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.draw import text_layout
from mfs_type.layout import direction, fit_size

from . import director as D

AMOUNT = re.compile(r"^\D{0,2}(\d+(?:\.\d+)?)\s*([A-Za-z]{1,3}|%)$")
PRODUCTS = {D.norm(w) for w in "الموديلات موديلات الالوان ألوان الأنواع أنواع المنتجات models colors colours products".split()}
CONTACT = [D.norm(w) for w in "تتواصل تواصل اتصل اتصلوا تتصل contact call".split()]
ABOUT = {D.norm(k): k for k in "ذاكرة رام تخزين memory storage ram".split()}


# --- what is said, and when -----------------------------------------------------------------------

def amounts(words):
    """Lists of two or more amounts said in a row: [{"items": [{"text", "n", "unit", "s", "e"}], "label"}]"""
    lists, cur, gap = [], [], 0
    for i, w in enumerate(words):
        m = AMOUNT.match(w["w"].strip(D.PUNCT))
        if m:
            if cur and (gap > 1 or w["s"] - cur[-1]["e"] > 1.2):
                lists.append(cur)
                cur = []
            n = float(m[1])
            cur.append({"text": m[1] + m[2].upper(), "n": int(n) if n == int(n) else n, "unit": m[2].upper(), "s": w["s"], "e": w["e"], "i": i})
            gap = 0
        else:
            gap += 1
    lists.append(cur)
    out = []
    for items in (x for x in lists if len(x) > 1):
        said = [words[j] for j in range(max(0, items[0]["i"] - 2), items[0]["i"])]
        label = next(((ABOUT[k], w["s"]) for w in reversed(said) for k in ABOUT if D.norm(w["w"]).endswith(k)), None)
        out.append({"items": items, "label": label})
    return out


def _find(words, phrase, after):
    """(start, end) of a phrase, or None. Its first word may carry a prefix, as Arabic writes it: بـ, و."""
    keys = [D.norm(k) for k in phrase.split()]
    hit = next((i for i, w in enumerate(words) if w["s"] >= after and D.norm(w["w"]) == keys[0]), None)
    if hit is None:
        hit = next((i for i, w in enumerate(words) if w["s"] >= after and (len(keys[0]) > 2 and keys[0] in D.norm(w["w"]) or D.norm(w["w"])[1:] == keys[0])), None)
    if hit is None:
        return None
    last = hit
    for k in keys[1:]:
        if last + 1 < len(words) and k in D.norm(words[last + 1]["w"]):
            last += 1
    return words[hit]["s"], words[last]["e"]


def _parts(line):
    thin, _, heavy = line.rpartition("|")
    return (thin.strip(), heavy.strip()) if heavy.strip() else ("", thin.strip())


def moments(words, brief, st, end):
    """Everything that will be shown, in order: [{"kind", "a", "b", ...}]. Kinds do not overlap, except type over products."""
    out, taken = [], []

    def free(a, b):
        return all(b <= x or a >= y for x, y in taken)

    def add(kind, a, b, **kw):
        a, b = round(max(0.0, a), 3), round(min(end, b), 3)
        if b - a >= 0.5 and free(a, b):
            out.append({"kind": kind, "a": a, "b": b, **kw})
            taken.append((a, b))
            return True
        return False
    lists = amounts(words)
    if lists:
        x = lists[0]
        add("steps", x["items"][0]["s"], x["items"][-1]["e"] + 0.25, **x)
    for x in lists[1:]:
        if x["label"]:
            add("title", x["label"][1], x["items"][0]["s"] - 0.12, text=x["label"][0])
        add("pills", x["items"][0]["s"] - 0.1, x["items"][-1]["e"] + 0.2, **x)
    if brief.get("call") and (hit := next((w for w in words if any(k in D.norm(w["w"]) for k in CONTACT)), None)):
        add("call", hit["s"] - 0.05, hit["s"] + 2.5, **{"call": brief["call"]})
    if brief.get("products") and (said := [w for w in words if D.norm(w["w"]) in PRODUCTS]):
        near = [w for w in said if w["s"] - said[0]["s"] < 4]
        add("products", near[0]["s"] - 0.35, near[-1]["e"] + 0.45, turns=[w["s"] for w in near[1:]])
    if brief.get("headline"):
        lines, t, rows = brief["headline"].split("\n"), 0.0, []
        nxt = min((x[0] for x in taken), default=end)
        for i, line in enumerate(lines[:2]):
            thin, heavy = _parts(line)
            for text, weight in ((thin, "thin"), (heavy, "heavy")):
                if text:
                    hit = _find(words, text, t)
                    if hit is None or hit[0] > 5:
                        hit = (t + 0.25, t + 0.7)
                    rows.append({"text": text, "weight": weight, "where": "behind" if i == 0 else "chest", "a": round(max(hit[0] - 0.06, 0.1), 3)})
                    t = max(t, hit[1] - 0.02)
        stop = min(max(t + 0.35, rows[0]["a"] + 1.6), nxt - 0.1, end)
        if stop - rows[0]["a"] > 0.7:
            rows = [r for r in rows if stop - r["a"] > 0.4]
            out.append({"kind": "headline", "a": rows[0]["a"], "b": round(stop, 3), "rows": rows})
            taken.append((0.0, stop))
    name = (brief.get("cta") or {}).get("headline", "")
    if name and "\n" not in name and (hit := _find(words, name, 0)):
        a = hit[0] - 0.12
        add("neon", a, min([hit[1] + 0.35, *(x - 0.02 for x, _ in taken if x > a)]), text=name)
    asked = brief.get("keywords") or []
    if not asked and words:
        asked = [w["w"].strip(D.PUNCT) for w in D.pick_keywords(words, st["hero"]["count"])]
    keys, t = [], 0.0
    for k in asked:
        thin, heavy = _parts(k)
        if hit := _find(words, f"{thin} {heavy}".strip(), t) or _find(words, heavy, t):
            own = _find(words, heavy, hit[0])  # each part comes in on its own word
            late = own[0] if thin and own and hit[0] < own[0] < hit[1] else hit[0]
            keys.append({"thin": thin, "heavy": heavy, "a": round(hit[0] - 0.06, 3), "late": round(late - 0.06, 3), "end": hit[1]})
            t = hit[1]
    for i, k in enumerate(keys):
        nxt = keys[i + 1]["a"] if i + 1 < len(keys) else end
        k["b"] = round(min(k["end"] + 0.45, nxt, end), 3)
        same = i + 1 < len(keys) and keys[i + 1]["thin"] == k["thin"] and nxt - k["end"] < 0.8
        k["b"] = keys[i + 1]["late"] if same else k["b"]  # stays until the next word takes its place
        over = next((m for m in out if m["kind"] == "products" and m["a"] - 0.5 < k["a"] < m["b"]), None)
        if over:  # the word stands on the chest while the products are out
            k["b"] = min(k["b"], over["b"])
            out.append({"kind": "key", "where": "chest", **k, "keep_thin": same})
        elif k["b"] - k["a"] >= 0.5 and free(k["a"], k["b"]):
            out.append({"kind": "key", "where": "behind", **k, "keep_thin": same})
            taken.append((k["a"], k["b"]))
    return sorted(out, key=lambda m: m["a"])


# --- camera ---------------------------------------------------------------------------------------

LEVEL = {"headline": 0.5, "neon": 0.8, "products": 0.12, "steps": 0.7, "title": 0.6, "pills": 0.0, "call": 0.9, "key": 0.55}


def zoom_limit(analyses, st, size):
    """How close the camera may go: not past what the footage holds, nor past a face a third of the frame wide (or what the style allows)."""
    z = st["camera"]["close"]
    for a in analyses:
        info = a["info"]
        crop = min(info["width"], info["height"] * size[0] / size[1])
        if a["faces"]:
            z = min(z, st["camera"].get("face", 0.36) * crop / float(np.median([f["box"][2] for f in a["faces"]])))
        z = min(z, 1.6 * max(1.0, crop * 1.8 / size[0]))
    return max(z, 1.12)


def plan_camera(shots, words, end, st, cuts):
    """[(time, level 0 wide .. 1 close)]: what the moments want, and changes on words in between."""
    want = [(m["a"], LEVEL[m["kind"]]) for m in shots if not (m["kind"] == "key" and m["where"] == "chest")]
    busy = [(m["a"], m["b"]) for m in shots]
    starts = sorted({*cuts, *(w["s"] for w in words)})
    every, plan = st["pace"]["change"], []
    for t, lv in want:
        plan.append((t, lv))
    for m in shots:  # a long count is worth a second framing: out again on the third amount
        if m["kind"] == "steps" and len(m["items"]) > 2:
            plan.append((m["items"][2]["s"], 0.1))
    plan.sort()
    if not plan or plan[0][0] > 0.6:
        plan.insert(0, (0.0, 0.35))
    out = []
    for (t, lv), nxt in zip(plan, [*[p[0] for p in plan[1:]], end]):
        out.append((t, lv))
        while True:
            t0, l0 = out[-1]
            opts = [s for s in starts if t0 + every * 0.6 < s < nxt - every * 0.55 and not any(a - 0.1 < s < b - 0.1 for a, b in busy)]
            if not opts:
                break
            s = min(opts, key=lambda s: (abs(s - t0 - every) - 0.4 * (s in cuts)))
            out.append((s, 1.0 if l0 < 0.7 else 0.2))
    return out


def aim(analysis, seg, f0, f1, z, top):
    """Point of view (source pixels) that puts the face `top` of the way down the frame."""
    cw, ch = seg["crop"]
    faces = [f["box"] for f in analysis["faces"] if f0 - 15 <= f["f"] <= f1 + 15] or [f["box"] for f in analysis["faces"]]
    if not faces:
        return analysis["info"]["width"] / 2, analysis["info"]["height"] / 2
    x, y, w, h = np.median(np.array(faces, float), 0)
    return round(float(x + w / 2), 1), round(float(y + h / 2 + (0.5 - top) * ch / z), 1)


def shoot(segs, analyses, plan, zmax, st, fps):
    """Write the plan into the segments as camera keys. Returns the moments the camera moves within a shot."""
    by, moves, drift, half = {a["id"]: a for a in analyses}, [], 1 + st["camera"]["drift"], st["camera"]["move"] / 2
    z_of = lambda lv: 1 + (zmax - 1) * lv
    for s in segs:
        a, b = s["start"] / fps, (s["start"] + s["out"] - s["in"]) / fps
        now = [p for p in plan if p[0] <= a + 0.3][-1:] or [plan[0]]
        inside = [p for p in plan if a + 0.3 < p[0] < b - 0.25]
        stops = [(a, now[0][1]), *inside]
        keys = []
        for i, (t, lv) in enumerate(stops):
            z = z_of(lv)
            nxt = stops[i + 1][0] - half if i + 1 < len(stops) else b
            f0 = 0 if i == 0 else round((t - a + half) * fps)
            f1 = max(f0 + 1, round((nxt - a) * fps) - (i + 1 == len(stops)))
            for f, zz, curve in ((f0, z, "in_out_cubic"), (f1, z * drift, "linear")):
                x, y = aim(by[s["source"]], s, s["in"] + f0, s["in"] + f1, zz, 0.41 - 0.02 * lv)
                keys.append({"f": f, "z": round(zz, 4), "x": x, "y": y, "curve": curve})
            if i:
                moves.append(round(t, 3))
        s["camera"] = [k for i, k in enumerate(keys) if i == 0 or k["f"] > keys[i - 1]["f"]]
        s["punch"] = 0
    return moves


# --- placing --------------------------------------------------------------------------------------

class Stage:
    """Knows what the picture looks like at a moment, to put things where there is room."""

    def __init__(self, project, tl, analyses, st, say):
        self.r = Renderer(project, tl, 270 if tl["canvas"]["w"] < tl["canvas"]["h"] else 480)
        self.p, self.tl, self.an, self.st, self.say = project, tl, analyses, st, say
        self.w, self.h, self.fps = tl["canvas"]["w"], tl["canvas"]["h"], tl["canvas"]["fps"]

    def rest(self, a, b):
        """The moment to compose for: just after the camera has arrived."""
        return round(min(a + self.st["camera"]["move"] / 2 + 0.05, (a + b) / 2), 3)

    def mattes(self, a, b):
        for s in self.tl["segments"]:
            if s["start"] < b * self.fps and s["start"] + T.length(s) > a * self.fps:
                self.r.store.ensure(s["source"], self.p.path("work", f"{s['source']}.mp4"), self.r.info(s["source"]), s["in"], s["out"], self.say)
        return D._mattes(self.r, a, b)

    def face(self, t):
        """[left, top, right, bottom] of the head at a moment, or None."""
        b = D._face_boxes(self.tl["segments"], self.an, self.fps, (self.w, self.h), t, t)
        return [float(v) for v in np.median(np.array(b), 0)] if b else None

    def behind(self, text, a, b, top=0.17, font="display", want=(0.78, 0.96)):
        m = self.mattes(self.rest(a, b), b)
        if np.mean([x.mean() for x in m]) < 0.01:
            return None
        spot = placement.place_behind(text, self.st["fonts"][font], m, self.w, self.h, want=want, top=top, bottom=0.55)
        if not spot:
            return None
        # a little smaller than fits, because the camera keeps drifting closer
        return {"size": round(spot["size"] * 0.95, 1), "x": spot["x"], "y": spot["y"], "width": spot["width"]}

    def chest(self, heavy, t, thin=None, room=0.80):
        """Spots for a heavy word below the chin, centred on the person, and a thin one on its shoulder."""
        f, w, h, F = self.face(t), self.w, self.h, self.st["fonts"]
        size = min(fit_size(heavy, F["display"], w * room, h * 0.12, 1.0), w * 0.27)
        L = {"text": heavy, "font": F["display"], "size": round(size, 1), "line_height": 1.0, "x": 0, "y": 0}
        a, b, c, d = text_layout(L).bounds
        half = (c - a) / 2
        L["x"] = round(min(max((f[0] + f[2]) / 2 if f else w / 2, 0.07 * w + half), 0.93 * w - half), 1)
        small = _above(thin, F["thin"], _bounds(L), size, w, direction(heavy) == "rtl") if thin else None
        top = _bounds({**L, "text": thin, "font": F["thin"], **small})[1] if thin else b
        chin = f[3] + 0.07 * (f[3] - f[1]) if f else h * 0.55
        L["y"] = round(min(chin - top, h * 0.80 - d), 1)
        if thin:
            small["y"] = round(small["y"] + L["y"], 1)
        return {"size": L["size"], "x": L["x"], "y": L["y"], "width": w}, small


def _bounds(L):
    b = text_layout(L).bounds
    return [L["x"] + b[0], L["y"] + b[1], L["x"] + b[2], L["y"] + b[3]]


def _above(text, font, box, heavy, width, rtl):
    """Thin type that sits on the shoulder of a heavy word of size `heavy`, on the side where reading starts.

    The two do not cross: in Arabic a dot that lands on another letter makes a different word.
    """
    size = min(heavy * (0.62 if len(text) > 3 else 0.72), fit_size(text, font, width * 0.8, 4000, 1.0))
    a, b, c, d = text_layout({"text": text, "font": font, "size": size, "line_height": 1.0}).bounds
    x = box[2] - c if rtl else box[0] - a
    return {"size": round(size, 1), "x": round(min(max(x, width * 0.06 - a), width * 0.94 - c), 1), "y": round(box[1] - d - 0.03 * size, 1), "width": width}


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, (w, h) = project.data["brief"], project.fps, size
    pal, F, u = st["palette"], st["fonts"], min(size)
    tl = T.new(*size, fps, name)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if any(a["speech"]["words"] for a in analyses) else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta = brief.get("cta")
    body = segs[-1]["start"] + T.length(segs[-1])
    if cta:
        segs[-1]["hold"] = round(2.8 * fps)
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    notes.append(f"{len(segs)} cuts, {sum(a['info']['duration'] for a in analyses):.1f}s of footage became {end:.1f}s")
    words = D.words_on_timeline(segs, analyses, fps)
    said = " ".join([brief.get("headline", ""), *(x["w"] for x in words)])
    rtl = direction(said) == "rtl" if not words else sum(is_arabic(x["w"]) for x in words) * 2 >= len(words)
    side = "right" if rtl else "left"
    shots = moments(words, brief, st, body_end)

    cuts = [s["start"] / fps for s in segs[1:]]
    plan = plan_camera(shots, words, body_end, st, cuts)
    zmax = zoom_limit(analyses, st, size)
    moves = shoot(segs, analyses, plan, zmax, st, fps)
    notes.append(f"{len(moves)} camera moves inside shots, up to {zmax:.2f}x, and {len(cuts)} cuts")

    video = {"id": "footage", "type": "video", "look": st["look"], "background_fx": None}
    person = {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0.15}
    tl["layers"] = [video, person]
    stage = Stage(project, tl, analyses, st, say)
    back, front, fx, sfx, dim, quiet = [], [], [], [], [], []
    H = {"anim_in": st["hero"]["anim_in"], "anim_out": st["hero"]["anim_out"], "stagger": st["hero"]["stagger"], "line_height": 1.0}
    tint = lambda i: st["tints"][i % len(st["tints"])]

    def type_(ident, text, weight, a, b, spot, at, n, **kw):
        L = {"id": ident, "type": "text", "text": text, "font": F["display" if weight == "heavy" else "thin"], "start": round(a, 3), "end": round(b, 3), "attach": at, **H, **spot, **kw}
        L["color"] = tint(n)["light"] if weight == "heavy" else pal["text"]
        if weight == "heavy":
            L["adaptive"] = dict(tint(n))
        else:
            L["shadow"] = {"blur": 0.14, "dy": 0.02, "color": "#000000b8"}
        return L

    kept = None
    for n, m in enumerate(shots):
        a, b, kind = m["a"], m["b"], m["kind"]
        at = stage.rest(a, b)
        if kind in ("headline", "key"):
            rows = m["rows"] if kind == "headline" else [{"text": m[k], "weight": k, "where": m["where"], "a": m["late" if k == "heavy" else "a"]} for k in ("thin", "heavy") if m[k]]
            for where in ("behind", "chest"):
                part = [r for r in rows if r["where"] == where]
                if not part:
                    continue
                heavy, thin = next((r for r in part if r["weight"] == "heavy"), None), next((r for r in part if r["weight"] == "thin"), None)
                at = stage.rest(a if where == "behind" else part[0]["a"], b)
                spot, small, group = None, None, back
                if where == "behind":
                    spot = stage.behind(heavy["text"], part[0]["a"], b, top=0.20 if thin else 0.12)
                if spot is None:
                    group = front
                    spot, small = stage.chest(heavy["text"], at, thin and thin["text"], 0.48 if any(s["kind"] == "products" and s["a"] <= at < s["b"] for s in shots) else 0.8)
                    quiet.append((part[0]["a"] - 0.02, b))
                    if where == "behind":
                        notes.append(f"'{heavy['text']}' is on the chest: no readable place behind the person")
                L = type_(f"hero-{n + 1}-{where}-heavy", heavy["text"], "heavy", heavy["a"], b, spot, at, n)
                if thin:
                    if kept and kept["text"] == thin["text"]:
                        kept["end"] = b  # the first word stays while the second is swapped
                        L.update(_below(L, kept))
                    else:
                        T_ = type_(f"hero-{n + 1}-{where}-thin", thin["text"], "thin", thin["a"], b, small or _above(thin["text"], F["thin"], _bounds(L), L["size"], w, rtl), at, n)
                        group.append(T_)
                        kept = T_ if m.get("keep_thin") else None
                group.append(L)
                sfx += [{"t": round(r["a"], 3), "name": st["sfx"]["hero"], "gain_db": -17} for r in part]
            if any(r["where"] == "behind" for r in rows):
                dim.append((a, b, 0.42))
            sfx.append({"t": a, "name": "sub" if kind == "headline" else "ding", "gain_db": -12 if kind == "headline" else -21})
        elif kind in ("neon", "title"):
            spot = stage.behind(m["text"], a, b, top=0.13, want=(0.80, 0.97))
            group = back if spot else front
            spot = spot or stage.chest(m["text"], at)[0]
            spot.pop("width")
            L = {"id": f"{kind}-{n + 1}", "type": "neon", "text": m["text"], "font": F["display"], "start": a, "end": b, "attach": at, "colors": st["neon"], "side": side, **spot}
            if kind == "title":
                L = type_(f"hero-{n + 1}-title", m["text"], "heavy", a, b, {**spot, "width": w}, at, n)
            else:
                b0 = text_layout({**L, "line_height": 1.0}).bounds
                L["y"] = round(L["y"] + (b0[1] + b0[3]) / 2, 1)
            group.append(L)
            dim.append((a, b, 0.5 if kind == "neon" else 0.4))
            sfx.append({"t": round(a + 0.16, 3), "name": "click" if kind == "neon" else "swish", "gain_db": -14})
        elif kind == "products":
            f = stage.face(at) or [w * 0.4, h * 0.4, w * 0.6, h * 0.55]
            cw = round(w * 0.31)
            back.append({"id": "products", "type": "cards", "items": brief["products"], "start": a, "end": b, "attach": at, "x": w / 2, "y": round((f[1] + f[3]) / 2 - 0.065 * h, 1),
                         "w": cw, "h": round(cw * 0.78), "rx": round(w * 0.335), "ry": round(h * 0.165), "turns": [round(t - a, 3) for t in m["turns"]]})
            dim.append((a, b, 0.45))
            sfx += [{"t": round(a + 0.1 * i, 3), "name": "pop", "gain_db": -15} for i in range(len(brief["products"]))]
            sfx += [{"t": round(t + 0.16, 3), "name": "swish", "gain_db": -15} for t in m["turns"]]
        elif kind == "steps":
            widest = max((i["text"] for i in m["items"]), key=len)
            spot = stage.behind(widest, a, b, top=0.20, want=(0.90, 0.99)) or stage.chest(widest, at)[0]
            spot.pop("width")
            b0 = text_layout({"text": widest, "font": F["display"], "size": spot["size"], "line_height": 1.0}).bounds
            items = [{"t": round(max(0, i["s"] - a - 0.05), 3), "n": i["n"], "unit": i["unit"]} for i in m["items"]]
            back.append({"id": "steps", "type": "steps", "items": items, "start": a, "end": b, "attach": at, "font": F["display"], "font2": F["thin"], "side": side,
                         "color": pal["text"], "done": st["success"], "align": "left" if (f := stage.face(b - 0.2)) and f[0] + f[2] > w else "right" if f else "center", **spot, "y": round(spot["y"] + (b0[1] + b0[3]) / 2, 1), **({"label": m["label"][0]} if m["label"] else {})})
            land = a + items[-1]["t"] + 0.36
            back.insert(0, {"id": "success-flash", "type": "transition", "kind": "flash", "start": round(land - 0.05, 3), "end": round(min(b, land + 0.19), 3), "color": "#4c9a27", "opacity": 0.8})
            dim.append((a, b, 0.42))
            for i in items:
                sfx += [{"t": round(a + i["t"] + 0.06 * j, 3), "name": "tick", "gain_db": -19} for j in range(6)]
            sfx.append({"t": round(land, 3), "name": "ding", "gain_db": -13})
        elif kind == "pills":
            f = stage.face(at) or [w * 0.4, h * 0.4, w * 0.6, h * 0.55]
            k = len(m["items"])
            free_left = (f[0] + f[2]) / 2 > w * 0.5
            s = round(min(u * 0.095, h * 0.40 / k / 1.9))
            x = round(w * (0.27 if free_left else 0.73))
            y0 = (f[1] + f[3]) / 2 - s * 2.15 * (k - 1) / 2 - 0.03 * h
            if m["label"]:
                b0 = text_layout({"text": m["label"][0], "font": F["thin"], "size": s * 1.25, "line_height": 1.0}).bounds
                back.append(type_("pills-label", m["label"][0], "thin", a, b, {"size": round(s * 1.25, 1), "x": x, "y": round(y0 - s * 1.35 - b0[3], 1), "width": w}, at, n))
            for i, it in enumerate(m["items"]):
                start = round(a + 0.12 * i, 3)
                back.append({"id": f"pill-{i + 1}", "type": "pill", "text": it["text"], "font": F["display"], "size": s, "start": start, "end": round(b - 0.05 * (k - 1 - i), 3), "attach": at,
                             "x": x, "y": round(y0 + s * 2.15 * i, 1), "open": round(max(0.2, it["s"] - start - 0.04), 3), "color": st["neon"][1], "glow": st["neon"][2]})
                sfx.append({"t": round(it["s"], 3), "name": "click", "gain_db": -11})
                sfx.append({"t": round(it["s"], 3), "name": "pop", "gain_db": -16})
            dim.append((a, b, 0.38))
        elif kind == "call":
            c = m["call"]
            front.append({"id": "call", "type": "call_bar", "title": c["title"], "subtitle": c.get("subtitle", ""), "font": F["display"], "font2": F["body"], "start": a, "end": b,
                          "x": w / 2, "y": round(h * 0.155), "w": round(u * 0.86), "side": side})
            sfx += [{"t": a, "name": "whoosh", "gain_db": -17}, *({"t": round(a + 0.32 + d, 3), "name": "ding", "gain_db": -19} for d in (0, 0.14))]

    # picture transitions, only where the cut changes the framing
    kinds, i = st["transition"]["kinds"], 0
    span = {"burn": (0.34, 0.12), "blur_zoom": (0.13, 0.13), "whip": (0.1, 0.1), "push": (0.1, 0.1)}
    level = lambda t: [lv for s, lv in plan if s <= t][-1] if plan[0][0] <= t else plan[0][1]
    last = -9.0
    for c in cuts:
        if abs(level(c - 0.1) - level(c + 0.31)) < 0.2 or c - last < 2.0:
            continue
        kind = kinds[i % len(kinds)]
        x, y = span[kind]
        if c - x < 0 or c + y > body_end:
            continue
        fx.append({"id": f"cut-{i + 1}", "type": "fx", "kind": kind, "start": round(c - x, 4), "at": round(c, 4), "end": round(c + y, 4)})
        sfx.append({"t": round(c, 3), "name": "riser" if kind == "burn" else st["sfx"]["cut"], "gain_db": -17 if kind == "burn" else -13})
        i, last = i + 1, c
    sfx += [{"t": t, "name": "whoosh", "gain_db": -20} for t in moves[::2]]

    # the background steps back while something is shown on it, and softens when the camera is close
    base = st["background_fx"].get("darken", 0)
    dark = _steps(dim, base, end)
    blur = [[0.0, _soft(level(0), zmax)]]
    for t, lv in plan:
        if t > 0.3:
            blur += [[round(max(blur[-1][0], t - 0.2), 3), blur[-1][1]], [round(t + 0.2, 3), _soft(lv, zmax)]]
    video["background_fx"] = {"darken": base, "blur": 0, "keyframes": {"darken": dark, "blur": blur}}

    cap = None
    if words:
        cap = D.captions(words, st, segs, analyses, fps, size, body_end)
        shown = {D.norm(x) for x in _texts(back + front)}
        amount = {m2["text"] for m in shots if m["kind"] in ("steps", "pills") for m2 in m["items"]}
        busy = [(m["a"], m["b"]) for m in shots]
        keep = []
        for g in cap["groups"]:
            t, word = g["s"], " ".join(x["w"] for x in g["words"])
            if any(p - 0.05 <= t < q for p, q in quiet) or AMOUNT.match(word) and any(word.upper().endswith(x) for x in amount):
                continue
            if any(p - 0.08 <= t < q for p, q in busy) and any(D.norm(word) in s.split() or s.replace(" ", "") in D.norm(word) for s in shown):
                continue
            g["e"] = min([g["e"], *(p - 0.02 for p, q in quiet if p > g["s"])])
            if f := stage.face((g["s"] + g["e"]) / 2):
                half = text_layout({**cap, "text": word}).bounds[2]
                g["x"] = round(min(max((f[0] + f[2]) / 2, 0.06 * w + half), 0.94 * w - half), 1)
                g["y"] = round(min(f[3] + 0.36 * (f[3] - f[1]) * 0.69 + cap["size"] * 0.3, h * 0.79), 1)
            keep.append(g)
        cap["groups"] = _steady(keep, w)

    g_back, g_front = D.graphics({**st, "graphics": []}, brief, {**tl, "layers": []}, end, body_end, None, rtl)
    for x in g_front:
        x["y"] = round(h * 0.74)
    layers = [video, *back, *g_back, person, *front, *([cap] if cap else []), *fx, *[x for x in g_front if x["type"] != "particles"]]
    if cta:
        layers.append({"id": "end-card", "type": "end_card", "start": round(body_end, 4), "end": end, "headline": cta.get("headline", ""), "button": cta.get("button", ""), "handle": cta.get("handle", ""),
                       "logo": "logo" if "logo" in project.data["assets"] else None, "font": F["display"], "font2": F["body"], "bg": pal["bg"], "bg2": pal["accent"] + "2e", "color": pal["text"],
                       "accent": pal["accent"], "neon": st["neon"], "handle_size": 0.06, "button_text": D.ink_on(pal["accent"], pal)})
        sfx += [{"t": round(body_end, 3), "name": "whoosh", "gain_db": -12}, {"t": round(min(end, body_end + 0.55), 3), "name": "ding", "gain_db": -16}]
    layers += [x for x in g_front if x["type"] == "particles"]
    for x in layers:
        if "end" in x:
            x["end"] = min(x["end"], end)
    tl["layers"] = layers

    if music:
        if "mood" in music:
            drop = next((c for c in cuts if 2.5 < c < 8), None)
            music = {**music, **({"drop": round(drop, 3)} if drop else {}), "gaps": [round(m["a"], 3) for m in shots if m["kind"] in ("call",)]}
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes += [f"{m['a']:5.1f}s {m['kind']}: " + (m.get("text") or m.get("heavy") or " ".join(r["text"] for r in m.get("rows", [])) or " ".join(i["text"] for i in m.get("items", [])) or "") for m in shots]
    if not shots and not words:
        notes.append("Nothing is said in this footage, so there is little for this style to show")
    return tl, notes


def _below(L, thin):
    """Move a heavy word under a thin one that is already standing."""
    box, b = _bounds(thin), _bounds(L)
    return {"x": round(L["x"] + (box[2] - b[2]), 1), "y": round(L["y"] + (box[3] + 0.03 * thin["size"] - b[1]), 1)}


def _soft(level, zmax):
    return round(9.0 * max(0.0, level) * (zmax - 1) / 0.5, 2)


def _steps(spans, base, end):
    """Keyframes that go to each span's value and back, joining spans that follow closely."""
    keys, spans = [[0.0, base]], sorted(spans)
    for i, (a, b, v) in enumerate(spans):
        if a > keys[-1][0] + 0.05:
            keys.append([round(max(a - 0.08, keys[-1][0]), 3), keys[-1][1]])
        keys.append([round(max(a + 0.2, keys[-1][0] + 0.01), 3), v])
        nxt = spans[i + 1][0] if i + 1 < len(spans) else end + 9
        if nxt - b > 0.35:
            keys += [[round(max(b - 0.05, keys[-1][0] + 0.01), 3), v], [round(max(b + 0.2, keys[-1][0] + 0.02), 3), base]]
    return keys


def _texts(layers):
    return [x["text"] for x in layers if x["type"] in ("text", "neon")]


def _steady(groups, w):
    """Neighbouring captions stand still unless the camera has really moved."""
    for p, g in zip(groups, groups[1:]):
        if "x" in p and "x" in g and abs(p["x"] - g["x"]) < 0.06 * w and abs(p["y"] - g["y"]) < 0.06 * w:
            g["x"], g["y"] = p["x"], p["y"]
    return groups


__all__ = ["direct", "amounts", "moments"]
