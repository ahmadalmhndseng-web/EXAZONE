"""Automatic editor for the drawn tale ("directing": "tale"): a voice becomes a picture book in which somebody, or a thing with a face, tells it (mfs_motion.tale).

The brief's "tale" (every field optional; without it places, things and acts are chosen from what is said):
  hero      who speaks: a figure (girl, boy, woman, hijabi, man, doctor, doctor_m, uncle, grandpa, seller, boss, courier), a thing with a face (tooth, cup, burger, phone, ..)
            or {"figure", "hair", "wear", "beard", "skin", "glasses"}; null for nobody
  scenes    the places in order: {"place", "say": word it begins on or "at": second, "hero", "side", "shot", "cut", "acts": [{"act", "say" or "at"}],
            "things": [{"thing", "asset" or "who", "say" or "at", "n", "act"}]}. The first begins at 0; "acts" and "things" are found by themselves when left out
  lines     words on the picture: "أني|*كوب*" (| begins a new row, *word* in colour) or {"text", "say": the same words as they are heard, "at": second or one for every word}; [] shows none
  question  for a film that explains: stands whole on the first picture; false when the first sentence asks but is no headline
  answer    the short answer; stands in the last scene of what is said
  steps     true: the things of the tale are numbered in the order they come, from the word that begins to count (أول, first) if it is said
  sound     "whole": the recording already has its music; "voice": it is a bare voice and gets music. Heard by itself when not given
Also: colors "#main[,#accent]", pictures [{"asset", "say"}] (your own pictures as things, on their word), cta {"headline", "handle"}, length, and the asset "logo".
"""
import re

import cv2
import numpy as np
from mfs_motion import tale as S
from mfs_motion.tale_people import FIGURES
from mfs_motion.tale_places import PLACES
from mfs_motion.tale_things import THINGS
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from . import journey_director as J
from . import poem_director as O
from . import quran as Q
from .errors import StudioError
from .media import read_audio

LEAST, LONG = 2.4, 5.6  # seconds of a scene
FILL = "day street room river school office idea night".split()  # when nothing said points to a place


def _keys(d): return {k: {O._root(w) for w in v.split()} for k, v in d.items()}


PLACE_WORDS = _keys({k: v[2] for k, v in PLACES.items()})
THING_WORDS = _keys({k: v[3] for k, v in THINGS.items() if k not in ("person", "question", "cloud")})
PEOPLE = _keys({
    "doctor": "دكتوره طبيبه", "doctor_m": "دكتور طبيب doctor", "boy": "ولد ابن اطفال طفل boy child kids children", "girl": "بنت بنيه بنتي girl", "grandpa": "جدي شايب grandpa",
    "woman": "نساء نسوان بنات ستات مره امراه women woman", "hijabi": "ام امي والده mother mom", "man": "رجال شباب زلم رجل men man", "uncle": "عمو عمي ابوي شيخ uncle father dad",
    "seller": "بياع صاحب_المحل بائع طباخ شيف خباز نجار seller cook chef", "courier": "سايق دليفري مندوب courier driver", "boss": "مدير موظف مدرب محامي مهندس manager boss engineer lawyer"})
ACT_WORDS = _keys({
    "ache": "وجع يوجع اوجع توجع موجوع الم يالم تعب تعبان مريض hurt pain ache", "sad": "حزين زعلان خساره خسرت ضاع مشكله تمشكلت sad lost problem",
    "think": "ليش شلون شنو كيف لماذا فكره تفكر why how what think", "wonder": "معقول تتخيل تخيل عجيب صدمه غريب wow imagine",
    "cheer": "مجاني مجانا مبروك فرح نجح ربح افضل احسن هديه خصم عرض اسنان_بيضه free win best sale gift", "love": "حب احب نحب احلي love",
    "wave": "هلا مرحبا السلام سلام ننتظركم ننتظرك باي hello hi bye", "no": "غلط ممنوع لاتسوي wrong never", "show": "شوف شوفوا هاي هذا look this"})
ASKS = {D.norm(w) for w in "ليش شلون شنو شكد شوكت وين منو هل كيف لماذا ماذا متى كم why how what when where who which".split()}


ORDINAL = {O._root(w) for w in "اول اولا واحد first one".split()}
HOSTS = {"clinic": "doctor", "shop": "seller", "kitchen": "seller", "office": "boss", "school": "girl"}


def colours(st, brief):
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",") if c.strip()] if isinstance(asked, str) else list(asked)
    for c in asked:
        if not re.fullmatch("#[0-9a-fA-F]{6}", c):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the main colour, the second one")
    return {k: asked[i] if i < min(2, len(asked)) else st["palette"][k] for i, k in enumerate(S.COLOURS)}


def loudness(x, sr, end):
    """How loud the voice is, twenty times a second, 0 to 1."""
    k, n = sr // 20, int(end * 20) + 1
    e = np.sqrt((np.pad(x, (0, max(0, n * k - len(x))))[:n * k].reshape(n, k) ** 2).mean(1))
    top = np.percentile(e, 92) if e.any() else 0
    return [round(float(min(1., v)), 2) for v in (e / top if top > 1e-4 else e)]


def second(q, words, after, what):
    """The second a part of the brief names, by "at" or by a word that is said."""
    if q.get("at") is not None:
        return float(q["at"])
    if q.get("say"):
        hit = O._find(words, str(q["say"]), after)
        if hit is None:
            raise StudioError(f"'{q['say']}' ({what}) is not said after second {after:.1f}. Write it as in the transcript, or give \"at\" with its second")
        return hit[0]
    return None


# --- what is said, as groups of words that stand together --------------------------------------------------------------------

def layout(group):
    """The rows of a group: the key word alone and larger, the others around it."""
    if any("row" in w for w in group):
        return group
    n = len(group)
    key = next((i for i, w in enumerate(group) if w.get("key")), None)
    if n == 1:
        rows = [0]
    elif key is None:
        long = sum(len(w["w"]) for w in group) > 13
        half = min(range(1, n), key=lambda i: abs(sum(len(w["w"]) for w in group[:i]) - sum(len(w["w"]) for w in group[i:]))) if long else n
        rows = [int(i >= half) for i in range(n)]
    elif sum(len(w["w"]) for w in group) < 10:
        rows = [0] * n
    else:
        rows = [0 if i < key else 1 if i == key else 2 for i in range(n)]
        if key == 0:
            rows = [r - 1 for r in rows]
        if n > key + 1 and len(group[key]["w"]) + sum(len(w["w"]) for w in group[key + 1:]) < 9:
            rows = [min(r, rows[key]) for r in rows]
    return [{**w, "row": r} for w, r in zip(group, rows)]


def lines_of(asked, words, notes):
    """The lines of the brief as groups, with their rows and coloured words."""
    plain, marks = [], []
    for q in asked:
        q = {"text": q} if isinstance(q, str) else dict(q)
        flat = [(r, w) for r, row in enumerate(str(q.get("text") or "").split("|")) for w in row.split() if w.strip("*")]
        if not flat:
            raise StudioError("A line in tale.lines has no text")
        on, own = False, []
        for r, w in flat:
            on = on or w.startswith("*")
            own.append({"row": r, "key": on})
            on = on and not w.endswith("*")
        q["text"] = " ".join(w.strip("*") for _, w in flat)
        plain.append({k: q[k] for k in ("text", "say", "at") if k in q})
        marks.append((q["text"].split(), own))
    out, k = [], 0
    for g in J.set_lines(plain, words, notes):
        while marks[k][0] != [w["w"] for w in g]:
            k += 1
        out.append([{"w": w["w"], "s": w["s"], "e": w["e"], **m} for w, m in zip(g, marks[k][1])])
        k += 1
    return out


def asked_first(words):
    """The words of the first sentence if it is a question."""
    for i, w in enumerate(words[:14]):
        if w["w"][-1:] in "؟?":
            return words[:i + 1]
        if w["w"][-1:] in ".!":
            break
    if words and D.norm(words[0]["w"]) in ASKS:
        n = next((i + 1 for i, (a, b) in enumerate(zip(words, words[1:])) if b["s"] - a["e"] > .3), len(words))
        return words[:n] if n <= 10 else None
    return None


# --- scenes from what is said ---------------------------------------------------------------------------------------------------

def _all(words, keys):
    """[(name, second)] of everything these words name, each once, in the order it is said."""
    out = {}
    for w in words:
        hit = O.sight([w], keys)
        if hit and hit[0] not in out:
            out[hit[0]] = round(w["s"], 3)
    return list(out.items())


def who_speaks(words):
    """A thing that says "I am .." tells the tale itself; else the person one would meet in the place that is named."""
    for a, b in zip(words[:12], words[1:13]):
        if D.norm(a["w"]) in ("اني", "انا", "آني") and (hit := O.sight([b], THING_WORDS)):
            return hit[0]
    place = O.sight(words, PLACE_WORDS)
    return HOSTS.get(place and place[0], "man")


def choose(words, groups, hero, end):
    """Scenes for the whole film: a new page where another place is named or a sentence ends, never in the middle of a group of words."""
    out = []  # [begins, place or None, its words]
    for g in groups:
        a, b = g[0]["s"], g[-1]["e"]
        said = [w for w in words if a - .01 <= w["s"] <= b]
        hit, crowd = O.sight(said, PLACE_WORDS), len(_all(said, PEOPLE)) > 1
        last = out[-1] if out else None
        rest = a - max((w["e"] for w in last[2]), default=a) if last else 0
        sentence = bool(last and last[2]) and last[2][-1]["w"][-1:] in ".!?؟"
        long = a - last[0] if last else 0
        new = last and (long >= LEAST and (hit and hit[0] != last[1] and last[1] or rest > .25 or sentence or crowd) or long >= LONG or long > 1.2 and last[3] != crowd and (crowd or sentence))
        if last is None or new and end - a > 1.2:
            out.append([0. if last is None else max(last[0] + 1., a - .08), hit and hit[0], said, crowd])
        else:
            last[1], last[2] = last[1] or (hit and hit[0]), last[2] + said
            last[3] = last[3] or crowd
    out = out or [[0., None, [], False]]
    scenes, free, now = [], [p for p in FILL if p not in {q[1] for q in out}], None
    for i, (a, place, said, crowd) in enumerate(out):
        here = place or (now if now and i % 2 else free.pop(0) if free else FILL[i % len(FILL)])
        q = {"t": round(a, 3), "place": here, "hero": hero, "side": 1 if not scenes else scenes[-1]["side"] * (1 if here == now else -1), "_said": said}
        if crowd:
            q["hero"] = None
        elif here == now:
            q["shot"] = "close" if scenes[-1].get("shot") != "close" else "full"
        now = here
        scenes.append(q)
    return scenes


def fill(q, end, pictures, used):
    """Things and acts of a scene, from the words said in it."""
    said, hero = q.pop("_said"), q.get("hero")
    main = hero if isinstance(hero, str) else (hero or {}).get("figure")
    if "things" not in q:
        folk = [(n, t) for n, t in _all(said, PEOPLE) if n != main and (main not in FIGURES or hero is None or n not in used)]
        own = [{"asset": p["asset"], "t": p["t"]} for p in pictures if q["t"] - .05 <= p["t"] < end]
        if hero is None:
            q["things"] = [{"who": n, "t": t, "act": "cheer", "stay": True} for n, t in folk[:S.MOST]]
        elif own:
            q["things"] = own[:S.MOST]
        else:
            things = [{"thing": n, "t": t} for n, t in _all(said, THING_WORDS) if n != main and n not in used]
            q["things"] = things[:S.MOST] or [{"who": n, "t": t} for n, t in folk[:1]]
    used |= {v.get("thing") or v.get("who") if not isinstance(v.get("who"), dict) else "" for v in q["things"]}
    if q["things"] and q.get("shot") == "close" and hero:
        q["shot"] = "full"
    if "acts" not in q and hero:
        acts = [{"t": q["t"], "act": "talk"}]
        for v in q["things"][:S.MOST]:
            if v.get("who"):
                continue
            acts.append({"t": round(max(q["t"], v["t"] - .12), 3), "act": "point" if v is q["things"][0] or len(q["things"]) > 1 else "show"})
        for n, t in _all(said, ACT_WORDS):
            if not any(abs(t - v["t"]) < .7 for v in q["things"]):
                acts.append({"t": round(max(q["t"], t - .2), 3), "act": n})
        acts.sort(key=lambda v: v["t"])
        out = []
        for v in acts:  # nobody stands in one gesture for long, or changes it in the middle of the move
            if out and v["t"] - out[-1]["t"] < .55 and out[-1]["act"] != "talk":
                continue
            if out and v["t"] - out[-1]["t"] < .55:
                out[-1] = {"t": out[-1]["t"], "act": v["act"]}
                continue
            if out and out[-1]["act"] not in ("talk", "idle", "ache", "sad") and v["t"] - out[-1]["t"] > 2.6:
                out.append({"t": round(out[-1]["t"] + 1.7, 3), "act": "talk"})
            out.append(v)
        if out[-1]["act"] not in ("talk", "idle", "ache", "sad") and end - out[-1]["t"] > 2.6:
            out.append({"t": round(out[-1]["t"] + 1.7, 3), "act": "talk"})
        q["acts"] = [v for i, v in enumerate(out) if not i or v["act"] != out[i - 1]["act"]]
    return q


def given(asked, words, hero, end):
    """The scenes of the brief with their seconds."""
    out, after = [], 0.
    for i, q in enumerate(asked):
        q = dict(q)
        t = 0. if i == 0 else second(q, words, after + .05, f"scene {i + 1}")
        if t is None:
            raise StudioError(f"Scene {i + 1} of tale.scenes needs \"say\" (the word it begins on) or \"at\" (its second)")
        t = 0. if i == 0 else round(max(0., t - (.08 if q.get("say") else 0)), 3)
        s = {"t": t, "place": q.get("place") or (out[-1]["place"] if out else "room"), "hero": q["hero"] if "hero" in q else hero}
        s["side"] = q.get("side") or (1 if not out else out[-1]["side"] * (1 if s["place"] == out[-1]["place"] else -1))
        s |= {k: q[k] for k in ("shot", "cut") if k in q}
        for k in ("acts", "things"):
            if k in q:
                s[k] = []
                for v in q[k]:
                    v = dict(v)
                    u = second(v, words, max(0., t - .05), f"scene {i + 1}")
                    s[k].append({"t": round(max(t, t if u is None else u - (.15 if k == "acts" and v.get("say") else 0)), 3), **{n: w for n, w in v.items() if n not in ("say", "at", "t")}})
                s[k].sort(key=lambda v: v["t"])
        out.append(s)
        after = t
    for a, b in zip(out, [*[q["t"] for q in out[1:]], end]):
        a["_said"] = [w for w in words if a["t"] - .05 <= w["s"] < b - .02]
    return out


# --- the film ---------------------------------------------------------------------------------------------------------------------

def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    way, cta = dict(brief.get("tale") or {}), brief.get("cta") or {}
    if way.get("sound") not in (None, "whole", "voice"):
        raise StudioError('tale.sound must be "whole" (the recording has its music) or "voice" (it gets music)')
    if bad := S.hero_problems(way.get("hero")):
        raise StudioError("tale.hero: " + "; ".join(bad))
    tl = T.new(*size, fps, name)
    x = read_audio(project.path(assets["voice"]["file"]), 44100, mono=True) if project.blank and "voice" in assets else None
    quiet = not any(a["speech"]["words"] for a in analyses)
    if quiet and not way.get("lines"):
        raise StudioError('Nothing said was heard. Give the words with their seconds: tale.lines [{"text", "at": [..]}, ..]')
    if quiet and project.blank:
        analyses = [{**a, "speech": {**a["speech"], "words": [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses]
    whole = way["sound"] == "whole" if way.get("sound") else O.has_music(x, 44100, analyses[0]["speech"]["words"]) if x is not None else False
    segs = D.cut(analyses, st, {**({"pauses": "keep"} if project.blank else {}), **brief}, size, fps, 60 / 90 if quiet and not project.blank else None)
    if not segs:
        raise StudioError("There is nothing to make a film from")
    words = [] if quiet else [{**w, "w": w["w"].strip()} for w in D.words_on_timeline(segs, analyses, fps)]
    if words and Q.verses(words):
        raise StudioError("This is a recitation of the Quran. This style draws figures that speak, which is not for the Quran: use style 23 (journey), which shows it from the mushaf without anyone")
    said = (T.length(segs[-1]) + segs[-1]["start"]) / fps

    # the words on the picture
    near = O.unsure(words, segs, analyses, fps)
    clear = [w for w in words if (w["w"], w["s"]) not in near and w["w"].strip(D.PUNCT)]
    ask = None if way.get("question") is False else asked_first(clear)
    if way.get("lines") is not None:
        groups = lines_of(way["lines"], words, notes)
        if quiet:
            words = [w for g in groups for w in g]
        rest = J.gather([{**w} for w in clear]) if clear else groups
    else:
        big = {(w["w"], w["s"]) for w in D.pick_keywords(clear, max(1, len(clear) // 5))}
        groups = [layout([{**w, "key": (w["w"], w["s"]) in big} for w in g]) for g in J.gather(clear)] if clear else []
        for g in groups:  # one word in colour is enough
            keys = [w for w in g if w["key"]]
            for w in keys[:-1]:
                w["key"] = False
        rest = groups
        notes.append(f"{len(near)} of {len(words)} words were not heard clearly and are not shown. Correct the text: mfs transcript" if near else
                     "The words are as they were recognised: read them against the text, and correct them with mfs transcript")
    if not words and not groups:
        raise StudioError("No word is left to show. Correct the text with mfs transcript, or give tale.lines with their seconds")
    first = words[0]["s"] if words else groups[0][0]["s"]
    last = max([w["e"] for w in words] or [w["e"] for g in groups for w in g])

    question = str(way["question"]) if way.get("question") else " ".join(w["w"] for w in ask) if ask else None
    if question and way.get("lines") is None:  # it stands there at once: whoever scrolls by reads it before it is said
        spoken = [w for w in ask or [] if w["w"]]
        stop = max((w["e"] for w in spoken), default=first)
        if way.get("question") and not ask:
            stop = max(stop, min(2.2, last))
        flat = question.split()
        keys = {w["w"] for w in D.pick_keywords([{"w": w, "s": i, "e": i + 1} for i, w in enumerate(flat)], 1)}
        rows = layout([{"w": w, "s": round(.05 * i, 2), "e": stop, "key": w in keys} for i, w in enumerate(flat)])
        if len(flat) > 5:  # a long one in rows of three or so
            n = 3 if len(flat) < 10 else 4
            rows = [{**w, "row": i // n} for i, w in enumerate(rows)]
        groups = [rows] + [g for g in groups if g[0]["s"] >= stop - .15]
    if way.get("answer"):
        keep = lines_of([{"text": str(way["answer"])}], words, []) if O._find(words, str(way["answer"]).replace("|", " ").replace("*", "").split()[0], last * .4) else None
        ph = O.phrases(words)[-1] if words else None
        at = keep[0][0]["s"] if keep else ph[0]["s"] if ph else last
        got = keep[0] if keep and keep[0][0]["s"] > last * .4 else [{**w, "s": round(at + .12 * i, 2)} for i, w in enumerate(lines_of([{"text": str(way["answer"]), "at": 0}], [], [])[0])]
        at = got[0]["s"]
        if not any(w["key"] for w in got):
            got = layout([{k: v for k, v in w.items() if k != "row"} | {"key": i == len(got) - 1} for i, w in enumerate(got)])
        groups = [g for g in ([w for w in g if w["s"] < at - .05] for g in groups) if g] + [got]
        notes.append(f"The answer stands from {at:.1f}s")

    # the end
    touch = [q.strip() for q in str(cta.get("headline") or "").split("|") if q.strip()][:2]
    under = [q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()][:2]
    mark = None
    if "logo" in assets:
        px = cv2.imread(str(project.path(assets["logo"]["file"])), cv2.IMREAD_UNCHANGED)
        if not touch and brief.get("brand"):
            touch = [str(brief["brand"]).strip()]
        if px is None:
            notes.append("The logo cannot be read and is not shown")
        elif not touch:
            notes.append('The logo needs the name under it: give cta {"headline"} or brand')
        else:
            clear_ground = px.ndim == 3 and px.shape[2] == 4 and px[..., 3].min() < 250
            mark = {"asset": "logo", "ratio": round(px.shape[1] / px.shape[0], 4)}
            if not clear_ground:
                notes.append("The logo has no clear ground, so it stands in its box. A PNG without a ground looks better")
    if under and not touch:
        touch, under = under[:1], under[1:]
    at = round(last + .3, 3)
    end = max(said if whole else min(said, last + .5), (at + 3.0) if touch else last + 1.0, float(brief.get("length") or 0))
    n = T.length(segs[-1]) + segs[-1]["start"]
    if round(end * fps) < n and segs[-1]["out"] - segs[-1]["in"] - (n - round(end * fps)) > 0:
        segs[-1]["out"] -= n - round(end * fps)
    segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - (segs[-1]["out"] - segs[-1]["in"]))
    tl["segments"] = segs
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    # the pages
    hero = way["hero"] if "hero" in way else who_speaks(words)
    pictures = []
    for p in brief.get("pictures") or []:
        if p.get("asset") not in assets:
            raise StudioError(f"There is no picture '{p.get('asset')}'. Add it: mfs add <project> picture.png --as {p.get('asset')}")
        t = second(p, words, 0., "pictures")
        pictures.append({"asset": p["asset"], "t": round(first if t is None else t, 3)})
    stop = at if touch else end
    scenes = given(way["scenes"], words, hero, stop) if way.get("scenes") else choose(words, rest, hero, stop)
    if question and not way.get("scenes") and hero is not None:
        scenes[0] |= {"place": "idea" if not O.sight(scenes[0]["_said"], PLACE_WORDS) else scenes[0]["place"], "things": [{"thing": "question", "t": .0}], "acts": [{"t": 0., "act": "think"}]}
    used = set()
    for q, b in zip(scenes, [*[q["t"] for q in scenes[1:]], stop]):
        fill(q, b, pictures, used)
    if way.get("answer") and not way.get("scenes") and scenes[-1].get("hero") and not scenes[-1]["things"]:
        scenes[-1]["things"] = [{"thing": "check", "t": round(max(scenes[-1]["t"], groups[-1][0]["s"]), 3)}]
    if way.get("steps"):
        k, begin = 0, next((w["s"] for w in words if O._root(w["w"]) in ORDINAL), 0.)
        for q in scenes:
            for v in q["things"]:
                if v["t"] >= begin - .1 and not v.get("who") and v.get("thing") not in ("question", "check"):
                    k += 1
                    v.setdefault("n", k)
    if touch:
        place = "idea" if scenes[-1]["place"] != "idea" else "day"
        scenes.append({"t": at, "place": place, "hero": hero, "side": 1, "shot": "small", "acts": [{"t": at, "act": "wave"}, {"t": round(at + 1.7, 2), "act": "cheer"}], "things": []})
        rows = [{"w": w, "s": round(at + .22 + .1 * i, 3), "key": r == len(touch) - 1, "row": r} for r, line in enumerate(touch) for i, w in enumerate(line.split())]
        rows += [{"w": q, "s": round(at + .75 + .2 * i, 3), "row": len(touch) + i, "under": True} for i, q in enumerate(under)]
        groups = [g for g in groups if g[0]["s"] < at] + [rows]

    W = []
    for g, ws in enumerate(groups):
        t0 = -1.
        for w in layout(ws):
            t0 = round(max(t0, w["s"], 0.), 3)
            text = w["w"] if w.get("under") else w["w"].strip(D.PUNCT.replace("؟", "").replace("?", "").replace("!", "")) or w["w"]
            W.append({"text": text, "t": t0, "group": g, "row": w["row"], "size": (.5 if len(text) < 22 else .4) if w.get("under") else 1.22 if w.get("key") else 1., **({"key": True} if w.get("key") else {}), **({"under": True} if w.get("under") else {})})
    L = {"id": "film", "type": "tale", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "colors": colours(st, brief), "scenes": scenes, "words": W,
         "say": [[w["w"].strip(D.PUNCT), round(w["s"], 3), round(w["e"], 3)] for w in words if w["w"].strip(D.PUNCT)]}
    if x is not None and not whole:
        L["loud"] = loudness(x, 44100, end)
    if mark:
        L["mark"] = {**mark, "t": round(at + .15, 3)}
    for w in W:  # until when it can be read
        w["end"] = round(min(S.leaves(L, w["group"]), end), 3)
    if bad := S.problems(L):
        raise StudioError("The film cannot be made like this:\n- " + "\n- ".join(bad))
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None}, {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}, L]
    if whole:
        tl["audio"]["voice"] = {"enabled": False}
        tl["audio"]["music"] = {"asset": "voice", "gain_db": 0, "duck_db": 0, "offset": 0, "fade_out": .4}
        notes[:] = [n for n in notes if not n.startswith("Synthesised")]
        notes.append("The recording has its own music, so it is the whole sound, untouched")
    else:
        tl["audio"]["music"] = music
        tl["audio"]["sfx"] = heard(L)
    if not way.get("scenes"):
        notes.append("Places, things and gestures were chosen by the machine from single words. Look whether each page shows what the sentence means, and set them yourself in the brief: tale.scenes")
    if question:
        notes.append(f"The film opens with the question '{question}'" + ("" if way.get("answer") else '. Give its short answer in tale.answer: it stands at the end'))
    for i, q in enumerate(scenes):
        things = ", ".join(str(v.get("thing") or v.get("asset") or (v["who"] if isinstance(v["who"], str) else v["who"].get("figure", "somebody"))) + f" {v['t']:.1f}" for v in q["things"])
        notes.append(f"{q['t']:5.1f}s {q['place']}" + (f", {q['shot']}" if q.get("shot") else "") + (f": {things}" if things else "") + " | " + " ".join(w["text"] for w in W if q["t"] - .1 <= w["t"] < S.ends(L, i) - .1))
    if not project.blank:
        notes.append("This style is drawn from nothing: the footage gives its voice and is not seen")
    for key in ("place", "badge", "name", "chat", "footer", "headline"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def heard(L):
    """The sounds of the pages under a bare voice: the brush, a pop for what appears, a soft tick for a word in colour."""
    out = []
    for i, q in enumerate(L["scenes"]):
        if i and S.swept(L, i):
            out.append({"t": round(max(0., q["t"] - S.SWEEP[0]), 3), "name": "whoosh", "gain_db": -17})
        out += [{"t": round(v["t"], 3), "name": "pop", "gain_db": -13} for v in q.get("things") or () if v["t"] > .1]
    taken = [e["t"] for e in out]
    out += [{"t": round(w["t"], 3), "name": "tick", "gain_db": -20} for w in L["words"] if w.get("key") and w["t"] > .1 and all(abs(w["t"] - t) > .25 for t in taken)]
    return sorted((e for e in out if e["t"] < L["end"]), key=lambda e: e["t"])
