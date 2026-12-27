"""Automatic editor for the collage style ("directing": "collage"): the speech is cut into short scenes of paper cut-outs and big type.

Nothing is invented: every word on screen was spoken or stands in the brief. A spoken list of amounts becomes chips that circle
round the amount being said; words for models and colours, or products in the brief, bring the product cut-outs; the address in the
brief brings the place when it is said. All the rest alternates between the speaker, printed on paper and still talking, and pure type.
"""
import numpy as np

from mfs_audio import synth
from mfs_footage.speech import is_arabic
from mfs_isolation.matting import matte_size
from mfs_motion import collage as C
from mfs_motion import collage_scenes as S
from mfs_render.render import Renderer
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached

from . import director as D
from .errors import StudioError
from .media import FrameReader
from .scene_director import CONTACT, PRODUCTS, _find, amounts

ELECTRONIC = {"GB", "TB", "MB", "GHZ", "MHZ", "HZ", "MP", "MAH", "W", "FPS"}
LEAD = 0.10  # a scene opens this long before its first word


def colours(st, brief):
    """The style's palette, or the client's: brief colors "accent" or "accent,background"."""
    pal = st["palette"]
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the colour of the type first, then the background")
    from mfs_qc.checks import _rgb, contrast
    accent = asked[0] if asked else pal["accent"]
    lit = asked[1] if len(asked) > 1 else pal["bg"]
    ink = pal["ink"]
    while _lum(lit) > 0.13:  # white and coloured type stand on it
        lit = C._mix(lit, "#000000", 0.12)
    while contrast(_rgb(accent), _rgb(ink)) < 5:  # dark type stands on it
        accent = C._mix(accent, "#ffffff", 0.12)
    return {"accent": accent, "accent2": C._mix(accent, "#000000", 0.14) if asked else pal["accent2"], "lit": lit,
            "deep": C._mix(lit, "#000000", 0.88) if len(asked) > 1 else pal["deep"], "ink": ink, "paper": pal["paper"]}


def _lum(c):
    from mfs_qc.checks import _lum as lum
    from mfs_qc.checks import _rgb
    return lum(_rgb(c))


def mark_pauses(words, segs, analyses, fps):
    """Pauses that the cutting took out still separate phrases: each word learns how long the silence before it was."""
    by, at = {a["id"]: a["speech"]["words"] for a in analyses}, []
    for s in segs:
        ws = by[s["source"]]
        for i, w in enumerate(ws):
            if s["in"] / fps <= (w["s"] + w["e"]) / 2 < s["out"] / fps:
                at.append(w["s"] - ws[i - 1]["e"] if i else 9.0)
    return [{**w, "pause": round(p, 3)} for w, p in zip(words, at)]


def _gap(p, w):
    return max(w["s"] - p["e"], w.get("pause", 0))


# --- what is said, and in which scene --------------------------------------------------------------

def events(words, brief, end):
    """Moments that ask for a scene of their own, as ranges of words: [{"kind", "i", "j", ...}], in order and apart."""
    out, taken = [], set()

    def add(kind, i, j, **kw):
        if j > i and not taken & set(range(i, j)):
            out.append({"kind": kind, "i": i, "j": j, **kw})
            taken.update(range(i, j))
    for x in amounts(words):
        i, j = x["items"][0]["i"], x["items"][-1]["i"] + 1
        if x["label"]:  # the word that says what is being counted opens the scene
            i = next((k for k in range(i - 1, max(-1, i - 3), -1) if abs(words[k]["s"] - x["label"][1]) < 1e-6), i)
        add("list", i, j, items=x["items"], label=x["label"] and x["label"][0])
    if place := _rows(brief.get("place")):
        hits = [h for h in (_find(words, q, 0) for q in place) if h]
        if hits:
            i = next(k for k, w in enumerate(words) if w["s"] == min(h[0] for h in hits))
            j = next(k for k, w in enumerate(words) if w["e"] == max(h[1] for h in hits)) + 1
            if words[j - 1]["e"] - words[i]["s"] < 6:
                add("place", i, j)
    if brief.get("products") and (said := [k for k, w in enumerate(words) if D.norm(w["w"]) in PRODUCTS]):
        near = [k for k in said if words[k]["s"] - words[said[0]]["s"] < 4]
        i = near[0]
        while i and near[0] - i < 1 and words[i]["s"] - words[i - 1]["e"] < 0.25 and i - 1 not in taken:
            i -= 1
        add("products", i, near[-1] + 1, turns=[words[k]["s"] for k in near[1:]])
    return sorted(out, key=lambda e: e["i"])


def _rows(text):
    return [q.strip() for q in (text or "").replace("\n", "|").split("|") if q.strip()]


def phrases(words, st):
    """Break speech into scenes at pauses and sentence ends, none too short to read or too long to hold."""
    lo, hi = st["scenes"]["shortest"], st["scenes"]["longest"]
    out, i = [], 0
    while i < len(words):
        a, best = words[i]["s"], len(words)
        if words[-1]["e"] - a > hi:
            opts = []
            for j in range(i + 1, len(words)):
                span = words[j]["s"] - a
                if span > hi and opts:
                    break
                rest = words[-1]["e"] - words[j]["s"]
                score = 4.0 * min(_gap(words[j - 1], words[j]), 0.5) + (1.2 if words[j - 1]["w"][-1] in ".!?؟" else 0.5 if words[j - 1]["w"][-1] in "،," else 0)
                score -= 1.5 * max(0, lo - span) + 0.5 * max(0, span - hi) + (1.5 if rest < lo else 0) + 0.12 * abs(span - (lo + hi) / 2)
                opts.append((score, j))
            best = max(opts)[1]
        out.append((i, best))
        i = best
    return out


def plan(words, brief, st, end, seen=lambda a, b: True):
    """[{"kind", "i", "j", "a", "b", ...}]: scenes that follow each other without a gap from 0 to `end`."""
    ev, rows, k = events(words, brief, end), [], 0
    for e in [*ev, None]:
        stop = e["i"] if e else len(words)
        if stop > k:
            run = words[k:stop]
            if run[-1]["e"] - run[0]["s"] < 1.1 and (e or rows):  # too short for a scene: belongs to its neighbour
                if e:
                    e["i"] = k
                else:
                    rows[-1]["j"] = stop
            else:
                rows += [{"kind": None, "i": k + i, "j": k + j} for i, j in phrases(run, st)]
        if e:
            rows.append(e)
            k = e["j"]
    for n, r in enumerate(rows):
        r["a"] = 0.0 if n == 0 else round(max(rows[n - 1]["a"] + 0.5, words[r["i"]]["s"] - LEAD), 4)
        if n:
            rows[n - 1]["b"] = r["a"]
    if rows:
        rows[-1]["b"] = end
    # what the plain scenes show: the speaker first and last, type and products in between
    plain = [r for r in rows if r["kind"] is None]
    shown = any(r["kind"] == "products" for r in rows)
    turn = 0
    for n, r in enumerate(plain):
        contact = any(any(c in D.norm(w["w"]) for c in CONTACT) for w in words[r["i"]:r["j"]])
        if n == 0 or n == len(plain) - 1 or contact or turn == 0:
            r["kind"], turn = "speaker", 1
        elif brief.get("products") and not shown:
            r["kind"], shown, turn = "products", True, 0
        else:
            r["kind"], turn = "word", 0
        r["contact"] = contact
    for r in rows:
        if r["kind"] == "speaker" and not seen(r["a"], r["b"]):
            r["kind"] = "photo"
    return rows


# --- type ---------------------------------------------------------------------------------------------

def _bare(w):
    n = D.norm(w)
    return n[1:] if len(n) > 2 and n[0] == "و" else n  # "and" is written onto the word


def spoken_early(headline, words, within=5.0):
    """Is the headline what the speaker opens with? Then it is shown as it is said, not a second time."""
    said = {_bare(w["w"]) for w in words if w["s"] < within}
    want = [_bare(p) for q in headline for p in q.split()]
    return sum(any(p in s for s in said) for p in want) >= 0.75 * len(want)


def beats(words, brief, st):
    """Words that are read together: one or two lines, the one that matters large. [{"s", "rows": [{"text", "s", "main", "key"}]}]"""
    asked = {_bare(p) for k in [*(brief.get("keywords") or []), brief.get("headline") or ""] for p in k.replace("|", " ").split()} - D.STOP_N
    # words that the brief writes together stay together
    tied = {(_bare(x), _bare(y)) for k in [*(brief.get("keywords") or []), brief.get("headline") or ""] for q in _rows(k) for x, y in zip(q.split(), q.split()[1:])}
    stop = lambda w: D.norm(w["w"]) in D.STOP_N or _bare(w["w"]) in D.STOP_N
    again = {id(w) for i, w in enumerate(words) if _bare(w["w"]) in {_bare(x["w"]) for x in words[:i]}}
    weight = lambda w: (10 if _bare(w["w"]) in asked else 0) - 3 * (id(w) in again) + (0 if stop(w) else 3) + min(len(D.norm(w["w"])), 8) / 4 + (4 if any(c.isdigit() for c in w["w"]) else 0)
    runs = []
    for i, w in enumerate(words):
        if not i or _gap(words[i - 1], w) > 0.27:
            runs.append([])
        runs[-1].append(w)
    groups = [g["words"] for r in runs for g in D.group_words(r, st["captions"]["max_words"], 20, 9)]
    for g, nxt in zip(groups, groups[1:]):  # "and all" belongs to what follows it
        while len(g) > 1 and len(nxt) < 4 and _gap(g[-1], nxt[0]) < 0.27 and stop(g[-1]) and not D.norm(g[-1]["w"]).startswith("ال") and g[-1]["w"][-1] not in ".!?؟،,":
            nxt.insert(0, g.pop())
    joined = []
    for g in groups:  # a flash of a word is joined to its neighbour
        if joined and len(joined[-1]) + len(g) <= 4 and (joined[-1][-1]["e"] - joined[-1][0]["s"] < 0.5 or g[-1]["e"] - g[0]["s"] < 0.4) and _gap(joined[-1][-1], g[0]) < 0.27 and joined[-1][-1]["w"][-1] not in ".!?؟":
            joined[-1] = joined[-1] + g
        else:
            joined.append(g)
    out = []
    for g in joined:
        text = lambda q: " ".join(w["w"].strip(D.PUNCT) or w["w"] for w in q)
        if len(g) == 1 or len(g) == 2 and (_bare(g[0]["w"]), _bare(g[1]["w"])) in tied:
            parts = [g]
        else:
            cost = lambda k: 20 * ((_bare(g[k - 1]["w"]), _bare(g[k]["w"])) in tied) + abs(sum(len(w["w"]) for w in g[:k]) - 0.8 * sum(len(w["w"]) for w in g[k:]))
            parts = min(([g[:k], g[k:]] for k in range(1, len(g))), key=lambda p: cost(len(p[0])))
        v = [max(weight(w) for w in p) + 1.5 * k for k, p in enumerate(parts)]
        main = max(range(len(parts)), key=lambda k: (v[k], k))
        out.append({"s": g[0]["s"], "e": g[-1]["e"], "rows": [{"text": text(p), "s": p[0]["s"], "times": [w["s"] for w in p], "v": v[k], "main": k == main, "key": any(_bare(w["w"]) in asked for w in p)} for k, p in enumerate(parts)]})
    return out


def _fit(rows, area, F, **kw):
    rows = [{**r, "font": F["display"]} for r in rows]
    return [{"text": r["text"], "font": r["font"], **p} for r, p in zip(rows, S.lines(rows, area, **kw))]


def type_beats(bs, area, a, b, F, big=330, small=190):
    """Timed lines for the beats of one scene, each beat giving way to the next."""
    out = []
    for n, x in enumerate(bs):
        stop = bs[n + 1]["s"] - 0.18 if n + 1 < len(bs) else None
        for r, p in zip(x["rows"], _fit(x["rows"], area, F, big=big, small=small)):
            t = round(max(0.04, r["s"] - a - 0.05), 3)
            q = {**p, "t": t, "move": "slam" if r["main"] else "wipe", "tone": "accent" if r["main"] and (r["key"] or n % 2) else "light"}
            if stop is not None:
                q["end"] = round(max(stop - a, t + 0.2), 3)
            out.append(q)
    return out


# --- the person ------------------------------------------------------------------------------------------

class Eye:
    """Looks at the footage: is there a person in a scene, where, and how bright."""

    def __init__(self, project, tl, analyses, say):
        self.r, self.p, self.tl, self.say = Renderer(project, tl, 270), project, tl, say
        self.an = {a["id"]: a for a in analyses}
        self.fps = tl["canvas"]["fps"]

    def parts(self, a, b):
        for s in self.tl["segments"]:
            lo, hi = max(a * self.fps, s["start"]), min(b * self.fps, s["start"] + s["out"] - s["in"])
            if hi - lo > 2:
                yield s, int(s["in"] + lo - s["start"]), int(s["in"] + hi - s["start"])

    def faces(self, a, b):
        """{source: [whole head as fractions of the picture]}"""
        out = {}
        for s, f0, f1 in self.parts(a, b):
            i = self.an[s["source"]]["info"]
            out.setdefault(s["source"], []).extend([x / i["width"], (y - 0.45 * h) / i["height"], (x + w) / i["width"], (y + h) / i["height"]]
                                                   for f in self.an[s["source"]]["faces"] if f0 - 8 <= f["f"] <= f1 + 8 for x, y, w, h in [f["box"]])
        return out

    def person(self, a, b):
        got, parts = self.faces(a, b), list(self.parts(a, b))
        return bool(parts) and all(got.get(s["source"]) for s, _, _ in parts)

    def cut(self, a, b, speaker=True):
        """({source: part of the picture to cut out}, its width over its height, exposure)."""
        box, tone, faces = {}, [], self.faces(a, b)
        for s, f0, f1 in self.parts(a, b):
            src, i = s["source"], self.an[s["source"]]["info"]
            W, H = i["width"], i["height"]
            if not speaker:
                keys = S_center(s)
                h = min(1.0, W / H / 0.72)
                w = min(1.0, H * h / W * 1.25)
                x0, y0 = min(max(0, keys[0] / W - w / 2), 1 - w), min(max(0, keys[1] / H - h / 2), 1 - h)
                box[src] = [round(v, 4) for v in (x0, y0, x0 + w, y0 + h)]
                continue
            self.r.store.ensure(src, self.p.path("work", f"{src}.mp4"), self.r.info(src), s["in"], s["out"], self.say)
            step, there = max(1, (f1 - f0) // 8), []
            mw, mh = matte_size(self.r.info(src))
            see = np.zeros((mh, mw), bool)
            for n, m in enumerate(self.r.store.read(src, f0, f1, self.r.info(src))):
                if n % step == 0:
                    see |= m > 128
                    there.append((m > 128).mean() > 0.02)
            head = np.median(np.array(faces[src]), 0)
            fh = head[3] - head[1]
            ys, xs = np.where(see)
            if not len(ys) or np.mean(there) < 0.85:  # the person comes or goes: show the footage itself
                return {}, 1, tone
            y0 = max(0.0, ys.min() / mh - 0.02)
            y1 = min(1.0, ys.max() / mh + 0.01, y0 + 3.3 * fh)
            wide = see[int(y0 * mh):int(y1 * mh)].sum(1)
            full = np.where(wide > 0.72 * wide.max())[0]  # below its widest part a figure behind a desk ends in a stump
            y1 = max(min(y1, y0 + (full.max() + 1) / mh), min(y1, y0 + 1.5 * fh))
            xs = np.where(see[int(y0 * mh):max(int(y1 * mh), int(y0 * mh) + 1)].any(0))[0]
            old = box.get(src, [1, 1, 0, 0])
            q = [max(0, xs.min() / mw - 0.015), y0, min(1, xs.max() / mw + 0.015), y1]
            box[src] = [round(float(v), 4) for v in (min(q[0], old[0]), min(q[1], old[1]), max(q[2], old[2]), max(q[3], old[3]))]
            f = (f0 + f1) // 2
            rgb = next(iter(FrameReader(self.p.path("work", f"{src}.mp4"), f, f + 1, i["fps"], W, H)))
            al = next(iter(self.r.store.read(src, f, f + 1, self.r.info(src))))
            tone.append(S.exposure(rgb, al, box[src]))
        ratio = max(((q[2] - q[0]) * self.an[s]["info"]["width"] / ((q[3] - q[1]) * self.an[s]["info"]["height"]) for s, q in box.items()), default=1)
        return box, round(ratio, 3), [round(float(v), 3) for v in np.mean(tone, 0)] if tone else [0.09, 0.82]


def S_center(seg):
    return np.median(np.array([k[1:] for k in seg["frame_keys"]]), 0)


# --- the whole thing ----------------------------------------------------------------------------------------

def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F = project.data["brief"], project.fps, st["fonts"]
    spoken = any(a["speech"]["words"] for a in analyses)
    tl = T.new(*size, fps, name)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta, body = brief.get("cta"), segs[-1]["start"] + T.length(segs[-1])
    if cta:
        segs[-1]["hold"] = round(2.8 * fps)
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}]
    words = [w for w in mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body_end]
    pal, at, eye = colours(st, brief), S.stage(*size), Eye(project, tl, analyses, say)
    rtl = sum(is_arabic(w["w"]) for w in words) * 2 >= len(words) if words else True

    if words:
        rows = plan(words, brief, st, body_end, eye.person)
    else:  # silent footage: a scene for every shot or two, cut on the beat
        rows, starts = [], [0.0]
        for s in segs[1:]:
            if s["start"] / fps - starts[-1] >= 1.7 and body_end - s["start"] / fps >= 1.2:
                starts.append(s["start"] / fps)
        for a, b in zip(starts, [*starts[1:], body_end]):
            rows.append({"kind": "photo" if brief.get("products") or not eye.person(a, b) else "speaker", "i": 0, "j": 0, "a": a, "b": b})
        if brief.get("products") and len(rows) > 2:
            rows[1]["kind"] = "products"
    snap = lambda t: round(t * fps) / fps
    for r in rows:
        r["a"], r["b"] = snap(r["a"]), snap(r["b"])

    layers, sfx = [], []
    ding = lambda t, name, g: sfx.append({"t": round(min(max(t, 0), end), 3), "name": name, "gain_db": g})
    headline = _rows(brief.get("headline"))
    opening = bool(headline) and (not words or not spoken_early(headline, words))
    products = brief.get("products") or []
    asked = [k.replace("|", " ") for k in brief.get("keywords") or []]
    chat, tagged = [str(q) for q in brief.get("chat") or []][:5], False
    speakers = [n for n, r in enumerate(rows) if r["kind"] in ("speaker", "photo")]
    talk = next((n for n in speakers if rows[n].get("contact")), speakers[-1] if speakers else None)

    for n, r in enumerate(rows):
        a, b, kind = r["a"], r["b"], r["kind"]
        L = {"id": f"scene-{n + 1}", "type": "collage", "kind": kind, "start": a, "end": b, "seed": n, "font": F["display"], "small": F["body"], "colors": pal, "words": []}
        mine = words[r["i"]:r["j"]]
        area = at["type"]
        if kind in ("speaker", "photo"):
            L["box"], L["ratio"], L["tone"] = eye.cut(a, b, kind == "speaker")
            if kind == "speaker" and not L["box"]:
                L["kind"] = kind = "photo"
                L["box"], L["ratio"], L["tone"] = eye.cut(a, b, False)
            L["scale"] = round(min(1.0, 930 / (900 * L["ratio"])), 3) if kind == "speaker" else 0.88
            L["shade"] = False
            if products and n:
                L["props"] = [products[(n + k) % len(products)] for k in range(min(2, len(products)))]
        if kind == "word":
            cx, cy, cw, ch = at["centre"]
            L["strip"] = True
            for k, x in enumerate(beats(mine, brief, st)):
                main = next(q for q in x["rows"] if q["main"])
                other = [q for q in x["rows"] if not q["main"]]
                L["words"] += _strip_type(main, other, a, (cx, cy, cw), F, first=x["rows"][0] is not main)
                for q in L["words"][-len(x["rows"]):]:
                    q["beat"] = k
            _hand_over(L["words"], beats(mine, brief, st), a)
        elif kind == "list":
            before = [w for w in mine if w["s"] < r["items"][0]["s"] - 1e-6]
            label = r.get("label")
            cx, cy = at["centre"][:2]
            room = (cx, cy - 105, 600, 270)
            L["electronic"] = all(i["unit"] in ELECTRONIC for i in r["items"])
            L["items"] = [{"text": i["text"], "t": round(max(0.05, i["s"] - a - 0.05), 3)} for i in r["items"]]
            if label:
                early = [w for w in before if label not in D.norm(w["w"]) and D.norm(label) not in D.norm(w["w"])]
                t0 = next((w["s"] for w in before if D.norm(label) in D.norm(w["w"])), before[-1]["s"] if before else a)
                if early and t0 - early[0]["s"] > 0.3:
                    qs = type_beats(beats(early, brief, st), room, a, b, F, 230, 120)
                    for q in qs:
                        q["end"] = min(q.get("end", 99), round(max(q["t"] + 0.2, t0 - a - 0.1), 3))
                    L["words"] += qs
                L["words"].append({**_fit([{"text": label, "main": True}], room, F)[0], "t": round(max(0.04, t0 - a - 0.05), 3), "move": "slam", "tone": "light"})
            elif before:
                L["words"] += type_beats(beats(before, brief, st), room, a, b, F, 230, 120)
            for k, i in enumerate(L["items"]):
                q = {**_fit([{"text": i["text"], "main": True}], (cx, cy + (150 if L["words"] else 0), 600, 210), F, big=260)[0], "t": i["t"], "move": "slam", "tone": "accent"}
                if k + 1 < len(L["items"]):
                    q["end"] = round(L["items"][k + 1]["t"] - 0.06, 3)
                L["words"].append(q)
        elif kind == "place":
            L["shade"] = True
            rows_, tones = _rows(brief["place"]), ("light", "accent", "light")
            hit = [_find(words[r["i"]:], q, 0) for q in rows_]
            k = min(len(rows_), 3)
            x, y, w, h = area[0], area[1] - 0.09 * area[3], area[2], 1.2 * area[3]
            sizes = {1: [(y, 0.6 * h, 330)], 2: [(y - 0.2 * h, 0.48 * h, 330), (y + 0.28 * h, 0.36 * h, 235)], 3: [(y - 0.29 * h, 0.40 * h, 330), (y + 0.13 * h, 0.31 * h, 235), (y + 0.43 * h, 0.17 * h, 118)]}[k]
            last = 0.0
            for j, (q, (yy, hh, big)) in enumerate(zip(rows_, sizes)):
                t = max(last + 0.15, (hit[j][0] - a - 0.05) if hit[j] else last + 0.3, 0.05)
                L["words"].append({**_fit([{"text": q, "main": True}], (x, yy, w, hh), F, big=big)[0], "t": round(t, 3), "move": "slam" if j < 2 else "wipe", "tone": tones[j]})
                last = t
        else:
            if kind == "products":
                L["items"] = products
                L["turns"] = [round(max(0.8 * (k + 1), t - a), 3) for k, t in enumerate(r.get("turns", []))]
                if not L["turns"] and len(products) > 1:
                    L["turns"] = [round(0.42 + (b - a - 0.42) * (k + 1) / 3, 3) for k in range(2)]
            if n == 0 and opening:
                h = at["head"]
                qs = [{"text": q, "main": j == len(headline[:2]) - 1} for j, q in enumerate(headline[:2])] if h[3] > 200 else [{"text": " ".join(headline), "main": True}]
                L["words"] += [{**q, "t": round(0.10 + 0.32 * j, 3), "move": "slam", "tone": "accent" if j == len(qs) - 1 else "light"} for j, q in enumerate(_fit(qs, h, F, big=230, small=130))]
            elif not words and asked and n:
                q = asked.pop(0)
                L["words"] += [{**x, "t": 0.25, "move": "slam", "tone": "accent" if n % 2 else "light"} for x in _fit([{"text": q, "main": True}], area, F)]
            L["words"] += type_beats(beats(mine, brief, st), area, a, b, F)
        # what the brief adds: name, offer, chat
        if kind in ("speaker", "photo"):
            if brief.get("name") and not any(x.get("named") for x in layers) and (n or not opening):
                text = brief["name"] + (f" – {brief['role']}" if brief.get("role") else "")
                hx, hy, hw, hh = at["head"]
                L["words"].append({"text": text, "font": F["body"], "size": round(min(58, S._size(text, F["body"], 58, hw - 120)), 1), "x": hx, "y": hy + hh * 0.25, "width": hw - 120, "t": 0.35, "move": "wipe", "button": True, "tone": "light"})
                L["named"] = True
            if n == talk and chat:
                w0 = next((w["s"] for w in mine if any(c in D.norm(w["w"]) for c in CONTACT)), a + 0.2)
                L["phone"] = {"t": round(min(max(0.15, w0 - a), (b - a) * 0.4), 3), "lines": chat}
                ding(a + L["phone"]["t"], "swish", -17)
                for k in range(len(chat)):
                    ding(a + L["phone"]["t"] + 0.5 + 0.42 * k, "pop", -18)
            if brief.get("badge") and not tagged and (n or len(speakers) == 1):
                L["tag"], tagged = {"t": round(min(0.9, (b - a) * 0.35), 3), "text": brief["badge"]}, True
                ding(a + L["tag"]["t"], "swish", -17)
        for q in L["words"]:
            q.pop("beat", None)
            q["t"] = round(min(q["t"], max(0.05, b - a - 0.4)), 3)
            if q.get("end") is not None and q["end"] >= b - a:
                q.pop("end")
            if kind != "word" or q["move"] == "slam":
                ding(a + q["t"] + 0.03, "impact" if q["move"] == "slam" and q["tone"] != "light" else "pop" if q["move"] == "slam" else "tick", -17 if q["move"] == "slam" else -23)
        for i in L.get("items", []) if kind == "list" else []:
            ding(a + i["t"], "click", -17)
        layers.append(L)

    if cta:
        lines = [q for q in (cta.get("headline"), cta.get("button"), cta.get("handle")) if q]
        L = {"id": "end-card", "type": "collage", "kind": "card", "start": snap(body_end), "end": end, "seed": len(rows), "font": F["display"], "small": F["body"], "colors": pal, "words": []}
        if "logo" in project.data["assets"]:
            L["logo"] = "logo"
        elif products:
            L["items"] = products[:1]
        L["words"] = _card(cta, at, F, bool(L.get("logo") or L.get("items")), size)
        layers.append(L)
        ding(L["start"] + 0.45, "impact", -11)
        ding(L["start"] + 0.55, "ding", -17)
    kinds = st["transition"]["kinds"]
    if layers:
        layers[0]["enter"] = "open"
        ding(0.02, "impact", -13)
    turn = 0
    for p, q in zip(layers, layers[1:]):
        k = kinds[turn % len(kinds)]
        if k == "tear" and turn >= len(kinds) and p["end"] < 12:
            turn += 1
            k = kinds[turn % len(kinds)]
        if q["id"] == "end-card":
            k = "zoom"
        turn += 1
        q["enter"] = k
        if k != "tear":
            p["leave"] = k
        c = q["start"]
        ding(c, "riser", -20)
        ding(c + 0.02, "whoosh", -11)
        ding(c + 0.03, "sub" if k != "side" else "swish", -13)
        if k == "tear":
            ding(c + 0.03, "impact", -10)
            ding(c, "glitch", -16)
    tl["layers"] += layers
    if music:
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes.append(f"{sum(a['info']['duration'] for a in analyses):.1f}s of footage became {end:.1f}s in {len(layers)} scenes")
    notes += [f"{x['start']:5.1f}s {x['kind']}: " + " / ".join(q["text"] for q in x["words"]) for x in layers]
    for k, v in (("place", any(x["kind"] == "place" for x in layers)), ("badge", tagged), ("chat", any("phone" in x for x in layers))):
        if brief.get(k) and not v:
            notes.append(f"'{k}' of the brief is not shown: " + ("it is not said in the footage" if k == "place" else "there is no scene with the person for it"))
    if not products:
        notes.append("No product pictures: add them with 'mfs add P photo.png --as product1' and list them in the brief under products")
    return tl, notes


def _strip_type(main, other, a, place, F, first):
    """A word in ink on the strip, and the small line above it if it is said first, below it if last."""
    x, y, w = place
    out = []
    for q in sorted([main, *other], key=lambda q: q["s"]):
        if q is main:
            p = _fit([{**q, "main": True}], (x, y, w, 300), F, big=430)[0]
            out.append({**p, "t": round(max(0.04, q["s"] - a - 0.05), 3), "move": "slam", "tone": "ink"})
        else:
            p = _fit([{**q, "main": True}], (x, y + (-345 if first else 345), w, 150), F, big=200)[0]
            out.append({**p, "t": round(max(0.04, q["s"] - a - 0.05), 3), "move": "wipe", "tone": "light"})
    return out


def _hand_over(qs, bs, a):
    for q in qs:
        k = q["beat"]
        if k + 1 < len(bs):
            q["end"] = round(max(q["t"] + 0.2, bs[k + 1]["s"] - 0.18 - a), 3)


def _card(cta, at, F, picture, size):
    wide = size[0] > size[1]
    x, y, w, h = at["type"] if picture else at["centre"]
    if picture and not wide:
        y, h = y - 60, h + 160
    rows = [(k, cta[k]) for k in ("headline", "button", "handle") if cta.get(k)]
    share = {"headline": 0.46, "button": 0.26, "handle": 0.14}
    total = sum(share[k] for k, _ in rows) + 0.07 * (len(rows) - 1)
    h = min(h, 640)
    top, out = y - total * h / 2, []
    for n, (k, text) in enumerate(rows):
        hh = share[k] * h
        yy = top + hh / 2
        top += hh + 0.07 * h
        t = round(0.42 + 0.30 * n, 3)
        if k == "headline":
            out.append({**_fit([{"text": text, "main": True}], (x, yy, w, hh), F, big=300)[0], "t": t, "move": "slam", "tone": "light"})
        elif k == "button":
            s = round(min(hh / 2.0, S._size(text, F["body"], hh / 2, w - 1.6 * hh / 2)), 1)
            out.append({"text": text, "font": F["body"], "size": s, "x": x, "y": yy, "width": round(w - 1.6 * s), "t": t, "move": "wipe", "tone": "light", "button": True})
        else:
            s = round(S._size(text, F["body"], min(78, hh * 0.9), w), 1)
            out.append({"text": text, "font": F["body"], "size": s, "x": x, "y": yy, "width": w, "t": t, "move": "wipe", "tone": "light"})
    return out


__all__ = ["direct", "plan", "beats", "events", "colours"]
