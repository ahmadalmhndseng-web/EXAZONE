"""Automatic editor for the drawn poem ("directing": "poem"): a poem, a song or a story that is told becomes the places of mfs_motion.poem.

The brief's "poem" (every field optional; without it places and words are chosen from what is said):
  scenes    the places in order: {"scene": "doors", "say": "word it begins on" or "at": second, "cue": second or "cue_say": word on which something happens in it, "cut": "mix"|"flash"|"cut"}
            and what the scene itself offers: chair "money", "cover"; cloth "cameras"; workshop "tags"; city "candles"; own "code", "pictures". The first begins at 0
  lines     words on the picture: "الجار|للجار" (| begins a new row) or {"text", "say": the same words as they are heard, "at": second or one for every word, "until": second, "look": "ink"|"neon", "place", "size"}
            [] shows no words
  sound     "whole": the recording already has its music and is left as it is; "voice": it is a bare voice and gets music. Heard by itself when not given
  hits      seconds on which cameras flash and neon beats, instead of those heard in the music
Also: colors "#ink[,#glow[,#neon[,#second]]]", cta {"headline", "handle"}, length.
"""
import numpy as np

from mfs_motion import poem as S
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from .app3d_director import hits
from .errors import StudioError
from .media import read_audio
from .scene_director import _find

SURE = .5  # a word recognised with less certainty is not written on the picture
LEAST, LONG, LEAD = 2.6, 7.5, .35  # seconds of a scene at least and at most, and how far before its words it begins
# what a word makes one see; the first that fits wins
SIGHTS = {
    "doors": "جار جيران جيرانه جارك جاري ماعون صحن neighbour neighbor", "chair": "شايب شيبه كبار كرسي جدي ابوي عصا مكان فراغ غياب old empty chair",
    "money": "فلوس دولار الدولار دينار ملايين مال رزق مصلحه money dollar", "workshop": "خشب نجار نجاره صنعه عامل شغل اسعار سعر غالي wood work price",
    "cloth": "ستر لبس ملابس ثوب عبايه فستان قماش موديل dress cloth", "city": "بغداد ليل ليالي مدينه قمر شموع مدن night city moon",
    "tablet": "سومر بابل تاريخ كتابه حرف حب قلب عشق كلمه history love heart write", "river": "دجله الفرات نهر شط ماي غروب نخل نخله سفينه river palm sunset",
    "star": "عشتار شمس ذهب حضاره نجمه سما star gold sun", "deep": "بحر روح حزن دمع دموع عمق حلم sea soul dream tears", "ziggurat": "اور زقوره ارض صحراء وطن بلد عراق العراق land country desert",
    "gate": "بوابه ادخل طريق سفر gate road", "alley_now": "هسه الان اليوم هسا حاليا now today", "alley": "قبل زمان زمن ماضي دربونه محله ايام كان before past street",
    "shadows": "جيل اجيال ولد ابن صغير طفل ادوار child generation", "home": "بيت باب رجع رجعه امي اهل home door mother",
}
FILL = "river alley star doors deep city ziggurat river_gold tablet home".split()  # when nothing said points to a place


def colours(st, brief):
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the letters, their glow, the neon and its second colour")
    return {k: asked[i] if i < len(asked) else st["palette"][k] for i, k in enumerate(S.COLOURS)}


def _root(w):
    """A word without what Arabic writes in front of it."""
    w = D.norm(w)
    for p in ("وال", "بال", "هال", "فال", "ال", "لل"):
        if w.startswith(p) and len(w) > len(p) + 1:
            return w[len(p):]
    return w


_KEYS = {k: {_root(w) for w in v.split()} for k, v in SIGHTS.items()}


ENDS = ("ه", "ها", "ي", "ك", "نا", "هم", "كم", "ين", "ات", "ان", "s")


def _names(w, k, keys=_KEYS):
    """Whether a spoken word is one of the words of a sight, also with و, ب, ل before it or an ending of whose it is."""
    r = _root(w)
    for v in (r, r[1:] if len(r) > 3 and r[0] in "وبل" else ""):
        if v in keys[k] or any(v.endswith(e) and len(v) - len(e) > 2 and v[:-len(e)] in keys[k] for e in ENDS):
            return True
    return False


def sight(words, keys=_KEYS):
    """(scene, word) that these words point to, or None. A sight named by more words wins; the order of the sights decides between equals."""
    best = None
    for k in keys:
        got = [w for w in words if _names(w["w"], k, keys)]
        if got and (best is None or len(got) > best[2]):
            best = (k, got[0], len(got))
    return best and best[:2]


def phrases(words):
    """What is said, in breaths."""
    out = []
    for w in words:
        if out and w["s"] - out[-1][-1]["e"] < .45 and w["e"] - out[-1][0]["s"] < 5:
            out[-1].append(w)
        else:
            out.append([w])
    return out


def _as_scene(kind, word, said):
    """A sight as a scene with its settings."""
    money = next((w for w in said if _names(w["w"], "money")), None)
    if kind in ("chair", "money"):
        return {"scene": "chair", **({"money": True, "cue": round(money["s"], 3)} if money else {})}
    if kind == "workshop":
        return {"scene": kind, "tags": any(_root(w["w"]) in {"سعر", "اسعار", "غالي", "price"} for w in said)}
    if kind == "cloth":
        return {"scene": kind, "cameras": any(any(k in D.norm(w["w"]) for k in ("تصوير", "كامير", "انتباه", "شهره", "متابع", "camera", "fame")) for w in said)}
    return {"scene": kind}


def choose_scenes(words, end, hs):
    """Places for the whole film: each breath that names something gets its place, the rest stays where it is or moves on after a while."""
    picked = []  # [start, scene, its words]
    for ph in phrases(words):
        hit, a = sight(ph), max(0., ph[0]["s"] - LEAD)
        if not picked:
            picked.append([0., hit, list(ph)])
        elif hit and (picked[-1][1] is None or hit[0] != picked[-1][1][0]) and a - picked[-1][0] >= LEAST and end - a >= LEAST:
            picked.append([a, hit, list(ph)])
        elif not hit and a - picked[-1][0] >= LONG * .7 and end - a >= LEAST:
            picked.append([a, None, list(ph)])
        else:
            picked[-1][2] += ph
            picked[-1][1] = picked[-1][1] or hit
    picked = picked or [[0., None, []]]
    cuts = []
    for i, (a, hit, said) in enumerate(picked):  # nothing stands longer than it can hold
        b = picked[i + 1][0] if i + 1 < len(picked) else end
        n = max(1, round((b - a) / LONG))
        for j in range(n):
            t = a + j * (b - a) / n
            if j and hs:
                t = min((h for h, _ in hs), key=lambda h: abs(h - t), default=t) if min(abs(h - t) for h, _ in hs) < .4 else t
            cuts.append([t, hit if j == 0 else None, said if j == 0 else []])
    used, out = {h[0] for _, h, _ in cuts if h}, []
    for a, hit, said in cuts:
        kind = hit[0] if hit else next((k for k in FILL if k not in used), FILL[len(out) % len(FILL)])
        used.add(kind)
        q = _as_scene(kind, hit and hit[1], said)
        if out and out[-1]["scene"] == q["scene"]:
            q = {"scene": next((k for k in FILL if k not in used), "star")}
            used.add(q["scene"])
        out.append({**q, "start": a, **({"cut": "flash"} if q["scene"] == "alley_now" and a else {})})
    return out


def choose_lines(words, scenes, end, unsure=frozenset()):
    """One or two short phrases for every scene: words that mean something, that stand next to each other. A word heard badly is never shown:
    a wrong word in somebody's poem is worse than none."""
    out = []
    for i, q in enumerate(scenes):
        a, b = q["start"] + .25, scenes[i + 1]["start"] if i + 1 < len(scenes) else end
        said = [w for w in words if a <= w["s"] and w["s"] < b - 1.3]
        plain = lambda w: D.norm(w["w"]) in D.STOP_N or len(D.norm(w["w"])) < 2
        for part in ([said] if b - a < 5.2 else [[w for w in said if w["s"] < (a + b) / 2 - .6], [w for w in said if w["s"] >= (a + b) / 2]]):
            best = None
            for j in range(len(part)):
                for n in (3, 2, 1):
                    g = part[j:j + n]
                    if len(g) < n or plain(g[-1]) or any((w["w"], w["s"]) in unsure for w in g) or any(y["s"] - x["e"] > .7 for x, y in zip(g, g[1:])):
                        continue
                    score = sum(-.4 if plain(w) else min(len(D.norm(w["w"])), 7) / 7 for w in g) + (.8 if sight(g) else 0) - .02 * j
                    if best is None or score > best[0]:
                        best = score, g
            if best:
                g = best[1]
                text = [w["w"].strip(D.PUNCT) for w in g]
                out.append({"text": " ".join(text[:-1]) + ("|" if len(g) > 1 else "") + text[-1], "at": [w["s"] for w in g]})
    return out


def _at(q, words, after, what, notes):
    """Second a thing of the brief belongs to: named itself, or heard."""
    if isinstance(q.get("at"), (int, float)):
        return float(q["at"])
    if q.get("say"):
        if hit := _find(words, q["say"], after):
            return hit[0]
        notes.append(f"'{q['say']}' was not heard after {after:.1f}s, so {what} is placed by order. Give \"at\" with its second")
    return None


def set_scenes(asked, words, end, notes):
    out, after = [], 0.
    for i, q in enumerate(asked):
        q = {"scene": q} if isinstance(q, str) else dict(q)
        t = 0. if i == 0 else _at(q, words, after + .01, f"scene {i + 1} ({q.get('scene')})", notes)
        heard = i and t is not None and "at" not in q
        out.append({**{k: v for k, v in q.items() if k not in ("say", "at", "cue_say")}, "start": None if t is None else max(0., t - (LEAD if heard else 0))})
        after = t if t is not None else after
        if q.get("cue_say"):
            hit = _find(words, q["cue_say"], after)
            if hit:
                out[-1]["cue"] = round(hit[0], 3)
            else:
                notes.append(f"'{q['cue_say']}' was not heard in scene {i + 1}. Give \"cue\" with its second")
    known = [i for i, q in enumerate(out) if q["start"] is not None] + [len(out)]
    for i, q in enumerate(out):
        if q["start"] is None:
            a, b = max(k for k in known if k < i), min(k for k in known if k > i)
            hi = end if b == len(out) else out[b]["start"]
            q["start"] = out[a]["start"] + (hi - out[a]["start"]) * (i - a) / (b - a)
    return out


def set_lines(asked, words, scenes, end, notes):
    """The lines as words of the layer."""
    out, after, lines = [], 0., []
    for q in asked:
        q = {"text": q} if isinstance(q, str) else dict(q)
        rows = [r.split() for r in str(q.get("text", "")).split("|") if r.split()]
        flat = [(w, i) for i, r in enumerate(rows) for w in r]
        if not flat:
            continue
        at = q.get("at")
        if isinstance(at, list):
            ts = [float(v) for v in at] + [None] * len(flat)
        else:
            spoken = (q.get("say") or " ".join(w for w, _ in flat)).split()
            ts, low = [], after + .01 if at is None else float(at) - .01
            for w in (spoken + [None] * len(flat))[:len(flat)]:
                hit = _find(words, w, low) if w else None
                if hit and ts and ts[-1] is not None and hit[0] - ts[-1] > 4:
                    hit = None
                ts.append(hit[0] if hit else None)
                low = hit[0] + .01 if hit else low
            if at is not None:
                ts[0] = float(at)
            if ts[0] is None:
                first = next((v for v in ts if v is not None), None)
                if first is None:
                    notes.append(f"'{' '.join(w for w, _ in flat)}' was not heard, so it is left out. Give \"at\" with its second")
                    continue
                ts[0] = max(after, first - .3)
        for i in range(len(flat)):
            if ts[i] is None:
                ts[i] = ts[i - 1] + .4
            if i:
                ts[i] = max(ts[i], ts[i - 1])
        lines.append((q, flat, ts[:len(flat)]))
        after = ts[len(flat) - 1]
    for g, (q, flat, ts) in enumerate(lines):
        here = scenes[max((i for i, s in enumerate(scenes) if s["start"] <= ts[0] + .3), default=0)]
        leave = min([s["start"] for s in scenes if s["start"] > ts[0] + .3] + [end - .35])
        until = float(q["until"]) if "until" in q else min(leave + .1 if leave < end - .4 else leave, ts[-1] + 3.2, lines[g + 1][2][0] - .05 if g + 1 < len(lines) else 1e9)
        if until - ts[-1] < 1.0:
            notes.append(f"'{' '.join(w for w, _ in flat)}' stands only {max(0, until - ts[-1]):.1f}s after its last word; its scene changes at {leave:.2f}s")
        look = q.get("look") or S.SCENES_[here["scene"]][4]
        until = max(until, ts[-1] + .5)
        for (w, row), t in zip(flat[:S.MOST], ts):
            out.append({"text": w, "t": round(t, 3), "end": round(min(until, end), 3), "group": g, "row": row, "place": q.get("place") or S.SCENES_[here["scene"]][3], "look": look, "size": q.get("size") or (230 if look == "neon" else 215)})
    return out


def has_music(x, sr, words):
    """Whether something sounds on where nobody speaks."""
    n = int(sr * .05)
    if len(x) < n * 20:
        return False
    e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9
    t = (np.arange(len(e)) + .5) * .05
    talk = np.zeros(len(e), bool)
    for w in words:
        talk |= (t > w["s"] - .15) & (t < w["e"] + .25)
    if not talk.any():
        return True
    rest = e[~talk]
    loud = np.median(e[talk])
    return bool(len(rest) >= 8 and 20 * np.log10(np.percentile(rest, 40) / loud) > -24)


def unsure(words, segs, analyses, fps):
    """{(word, second)} of the words that were not heard clearly. A text that a person corrected is sure from end to end."""
    doubt = {(a["id"], w["w"], round(w["s"], 1)) for a in analyses if not a["speech"].get("corrected") for w in a["speech"]["words"] if w.get("p", 1) < SURE}
    out = set()
    for w in words:
        s = next((s for s in reversed(segs) if s["start"] / fps <= w["s"] + 1e-3), segs[0])
        if (s["source"], w["w"], round(w["s"] - s["start"] / fps + s["in"] / fps, 1)) in doubt:
            out.add((w["w"], w["s"]))
    return out


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    poem, cta = dict(brief.get("poem") or {}), brief.get("cta") or {}
    if poem.get("sound") not in (None, "whole", "voice"):
        raise StudioError('poem.sound must be "whole" (the recording has its music) or "voice" (it gets music)')
    tl = T.new(*size, fps, name)
    x = read_audio(project.path(assets["voice"]["file"]), 44100, mono=True) if project.blank and "voice" in assets else None
    quiet = not any(a["speech"]["words"] for a in analyses)
    if quiet and project.blank:
        analyses = [{**a, "speech": {**a["speech"], "words": [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses]
    segs = D.cut(analyses, st, {"pauses": "keep", **brief}, size, fps, 60 / 90 if quiet and not project.blank else None)
    if not segs:
        raise StudioError("There is nothing to make a film from")
    words = [] if quiet else D.words_on_timeline(segs, analyses, fps)
    said = T.length(segs[-1]) / fps + segs[-1]["start"] / fps
    whole = poem["sound"] == "whole" if poem.get("sound") else has_music(x, 44100, analyses[0]["speech"]["words"]) if x is not None else False
    touch = [q.strip() for v in (cta.get("headline"), cta.get("handle")) for q in str(v or "").split("|") if q.strip()]
    end = max(said + (0 if whole else .7) + (2.0 if touch else 0), float(brief.get("length") or 0))
    segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - T.length(segs[-1]))
    tl["segments"] = segs
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    hs = hits(x[:int(end * 44100)], 44100) if x is not None and whole else []
    if poem.get("scenes"):
        scenes = set_scenes(poem["scenes"], words, end, notes)
    else:
        scenes = choose_scenes(words, end, hs)
        notes.append("The places were chosen from what is said. Read the poem yourself and name them in the brief: poem.scenes, with the word each begins on")
    for q in scenes:
        q["start"] = round(round(q["start"] * fps) / fps, 4)
        if q.get("scene") not in S.SCENES_:
            raise StudioError(f"Unknown scene '{q.get('scene')}'. Available: {', '.join(S.SCENES_)}")
    lines = poem.get("lines")
    if lines is None:
        near = unsure(words, segs, analyses, fps)
        lines = choose_lines(words, scenes, end, near)
        notes.append(f"{len(near)} of {len(words)} words were not heard clearly and are not shown. Correct the text (mfs transcript), or name the lines in poem.lines" if near else
                     "The words on the picture are as they were recognised: check them against the poem, and name them in poem.lines")
    layer_words = set_lines(lines, words, scenes, end - (2.2 if touch else 0), notes)
    if touch:
        g = max((q["group"] for q in layer_words), default=-1) + 1
        for i, q in enumerate(touch[:3]):
            layer_words.append({"text": q, "t": round(end - 2.1 + .2 * i, 3), "end": end, "group": g, "row": i, "place": "top", "look": "ink", "size": 170, "scale": 1 if i == 0 else .5, "thin": i > 0, "in": .4})
    L = {"id": "film", "type": "poem", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "bold": F["bold"], "small": F["body"], "colors": colours(st, brief), "words": layer_words, "scenes": scenes}
    beat = [float(v) for v in poem["hits"]] if poem.get("hits") else []
    if not beat:
        for t, v in hs:
            if v > 1.6 and (not beat or t - beat[-1] > .17):
                beat.append(round(t, 3))
    if beat:
        L["hits"] = beat
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None}, {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}, L]

    if whole:
        tl["audio"]["voice"] = {"enabled": False}
        tl["audio"]["music"] = {"asset": "voice", "gain_db": 0, "duck_db": 0, "offset": 0, "fade_out": .4}
        notes[:] = [n for n in notes if not n.startswith("Synthesised")]
        notes.append("The recording has its own music, so it is the whole sound, untouched")
    else:
        tl["audio"]["music"] = music
        fx = []
        for a, b in zip(scenes[1:], scenes[2:] + [{"start": end}]):
            fx += [(a["start"] - .9, "reverse", -17), (a["start"], "boom", -11)] if a.get("cut") == "flash" else [(a["start"] - .1, "whoosh", -21)]
        tl["audio"]["sfx"] = [{"t": round(max(0., t), 3), "name": n, "gain_db": g} for t, n, g in sorted(fx)]
    if not project.blank:
        notes.append("This style is drawn from nothing: the footage gives its sound and is not seen")
    by = {g: " ".join(q["text"] for q in layer_words if q["group"] == g) for g in {q["group"] for q in layer_words}}
    first = {g: next(q["t"] for q in layer_words if q["group"] == g) for g in by}
    for i, q in enumerate(scenes):
        b = scenes[i + 1]["start"] if i + 1 < len(scenes) else end
        notes.append(f"{q['start']:5.1f}s {q['scene']} ({S.SCENES_[q['scene']][6]}): " + (" / ".join(by[g] for g in sorted(by) if q["start"] <= first[g] + .3 < b) or "no words"))
    notes.append("A poem and its recital belong to the poet: ask whether there is permission, and name the poet in the post")
    for key in ("place", "badge", "name", "chat", "footer", "headline"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes
