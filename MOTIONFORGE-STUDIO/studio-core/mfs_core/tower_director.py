"""Automatic editor for the tower of words ("directing": "tower"): a poem, a song, a voice-over or a speaker's words pile up on a block that turns to each of them (mfs_motion.tower).

The brief's "tower" (every field optional):
  lines     what is shown, line by line; the last word of a line slams over the picture and is best its rhyme or its point:
            "كل كلمة *تقال* بصدق تبني مدينة" or {"text", "say": the same words as they are heard, "at": second or one for every word}.
            *word* stands in colour, "عن_قيمة" are two words on one row, "غالي^" stands tall, "يرخص~" loses size and sinks.
            Without lines every word that was heard clearly is shown
  refrain   a word that beats alone while the music plays before the voice begins; "no" for none. Chosen from the text when not given
  sound     "whole": the recording already has its music and is left as it is; "voice": it is a bare voice and gets music. Heard by itself when not given
  echo      false: a slammed word is not repeated in outline while nothing is said
Also: colors "#key[,#light of the type[,#ground]]", cta {"headline", "handle"}: the headline is the last slam, the handle stands under it, length, and the asset "logo" above the headline.
"""
import re

import cv2
import numpy as np
from mfs_motion import tower as S
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from . import journey_director as J
from . import poem_director as O
from . import quran as Q
from .app3d_director import hits
from .errors import StudioError
from .media import read_audio

FEW, MANY, BEST = 3, 12, 7  # rows of a tower
SMALL, LARGE = .8, 1.3
MARKS = "*^~"
ACTS = {k: {O._root(w) for w in v.split()} for k, v in {
    "tall": "غالي غاليه كبير كبيره عالي عاليه طويل جبل برج ضخم big tall high huge expensive",
    "sink": "رخيص رخص يرخص صغير صغيره نزل ينزل قليل نقص يصغر small cheap less down shrink"}.items()}


def loudness(x, sr, n):
    """How loud the sound is, ten times a second, 0 to 1: quick to rise, slow to fall."""
    k = sr // 10
    e = np.sqrt((np.pad(x, (0, max(0, n * k - len(x))))[:n * k].reshape(n, k) ** 2).mean(1))
    top = np.percentile(e, 95) if e.any() else 0
    out, v = [], 0.
    for a in e / top if top > 1e-4 else e:
        v = max(min(1., a), v * .72 + min(1., a) * .28)
        out.append(round(float(v), 2))
    return out


def colours(st, brief):
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",") if c.strip()] if isinstance(asked, str) else list(asked)
    for c in asked:
        if not re.fullmatch("#[0-9a-fA-F]{6}", c):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the key words and the glow, the light of the type, the ground")
    return {k: asked[i] if i < len(asked) else st["palette"][k] for i, k in enumerate(("key", "ink", "ground"))}


def leans(w): return D.norm(w) in J.HANG


def split(words):
    """What is said as lines that end where the voice rests: 4 to 12 words, best about 7, never on a word that leans on the next, gladly on a rhyme."""
    n = len(words)
    gap = [words[i + 1]["s"] - words[i]["e"] if i + 1 < n else 2. for i in range(n)]
    tail = [D.norm(w["w"])[-2:] for w in words]
    many = {v for v in tail if len({D.norm(w["w"]) for w, u in zip(words, tail) if u == v and len(D.norm(w["w"])) > 3}) > 2}  # endings that come back: a rhyme
    best = [(0., 0)] + [(1e9, 0)] * n
    for b in range(1, n + 1):
        stops = words[b - 1]["w"][-1:] in ".!?؟،,؛:…"
        end = 0 if b == n else 1.6 - 2.2 * min(gap[b - 1], .7) - (.8 if stops else 0) - (1.8 if tail[b - 1] in many and b < n and words[b]["s"] - words[b - 1]["s"] > .4 else 0) + (4 if leans(words[b - 1]["w"]) else 0)
        for a in range(max(0, b - MANY - 4), b):
            k = b - a
            cost = .07 * (k - BEST) ** 2 + 2 * max(0, FEW - k) + 2 * max(0, k - MANY) + 3 * sum(min(g, 1.5) for g in gap[a:b - 1] if g > .6)
            if best[a][0] + cost + end < best[b][0]:
                best[b] = best[a][0] + cost + end, a
    cuts, b = [], n
    while b:
        cuts.append((best[b][1], b))
        b = best[b][1]
    return [words[a:b] for a, b in cuts[::-1]]


def rows(line):
    """The words of a line as rows: a short word that leans on the next, or is said in the same breath, stands with it."""
    out = []
    for i, w in enumerate(line[:-1]):
        last = out[-1] if out else None
        if last and len(last) == 1 and len(last[0]["w"]) + len(w["w"]) < 11 and (leans(last[0]["w"]) and w["s"] - last[0]["s"] < .45 or w["s"] - last[0]["s"] < .2):
            last.append(w)
        else:
            out.append([w])
    return out


def set_lines(asked, words, notes):
    """The lines of the brief as [[row, ..], ..]; a row is a list of {"w", "s", "e", "key", "act"}."""
    plain, marks = [], []
    for q in asked:
        q = {"text": q} if isinstance(q, str) else dict(q)
        if not str(q.get("text") or "").strip():
            raise StudioError("A line in tower.lines has no text")
        flat = [(i, w) for i, r in enumerate(str(q["text"]).split()) for w in r.split("_") if w.strip(MARKS)]
        # *two words* may be marked together
        on, own = False, []
        for i, w in flat:
            on = on or w.startswith("*")
            own.append({"row": i, "key": on, "act": "tall" if "^" in w else "sink" if "~" in w else None})
            on = on and not w.rstrip("^~").endswith("*") if w.strip("^~") != "*" else on
        q["text"] = " ".join(w.strip(MARKS) for _, w in flat)
        plain.append({k: q[k] for k in ("text", "say", "at") if k in q})
        marks.append((q["text"].split(), own))
    out, k = [], 0
    for g in J.set_lines(plain, words, notes):
        while marks[k][0] != [w["w"] for w in g]:
            k += 1
        line = []
        for w, m in zip(g, marks[k][1]):
            if line and line[-1][0]["row"] == m["row"]:
                line[-1].append({**w, **m})
            else:
                line.append([{**w, **m}])
        out.append(line)
        k += 1
    return out


def refrain(lines, asked):
    """The word that beats before the voice: the one named, or the one said most often, or the first in colour."""
    if asked in ("no", False):
        return None
    if asked:
        return str(asked)
    say = [w for line in lines for row in line for w in row]
    count = {}
    for w in say:
        if len(D.norm(w["w"])) > 2 and not leans(w["w"]):
            count.setdefault(D.norm(w["w"]), []).append(w["w"])
    most = max(count.values(), key=len, default=[])
    if len(most) > 1:
        return most[0]
    return next((w["w"] for w in say if w.get("key")), None) or (most[0] if most else None)


def beats(t0, hs):
    """Seconds before t0 on which the refrain falls: on the hard sounds of the music, .55 s or more apart, the last one early enough to be read."""
    out = [.02]
    for t, v in hs:
        if t < t0 - .6 and t - out[-1] > .62 and (v > 1.6 or t - out[-1] > 1.3):
            out.append(round(t, 3))
    if len(out) < 3:  # music without hard sounds: even steps
        n = max(2, min(7, round((t0 - .1) / .8)))
        out = [round(.02 + (t0 - .72) * i / (n - 1), 3) for i in range(n)]
    return out[:7] if len(out) > 7 else out


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    way, cta = dict(brief.get("tower") or {}), brief.get("cta") or {}
    if way.get("sound") not in (None, "whole", "voice"):
        raise StudioError('tower.sound must be "whole" (the recording has its music) or "voice" (it gets music)')
    tl = T.new(*size, fps, name)
    x = read_audio(project.path(assets["voice"]["file"]), 44100, mono=True) if project.blank and "voice" in assets else None
    quiet = not any(a["speech"]["words"] for a in analyses)
    if quiet and not way.get("lines"):
        raise StudioError("Nothing said or sung was heard. Give the words with their seconds: tower.lines [{\"text\", \"at\": [..]}, ..]")
    if quiet and project.blank:
        analyses = [{**a, "speech": {**a["speech"], "words": [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses]
    whole = way["sound"] == "whole" if way.get("sound") else O.has_music(x, 44100, analyses[0]["speech"]["words"]) if x is not None else False
    segs = D.cut(analyses, st, {**({"pauses": "keep"} if project.blank else {}), **brief}, size, fps, 60 / 90 if quiet and not project.blank else None)
    if not segs:
        raise StudioError("There is nothing to make a film from")
    words = [] if quiet else D.words_on_timeline(segs, analyses, fps)
    if words and Q.verses(words):
        raise StudioError("This is a recitation of the Quran. This style plays with words, slams them and repeats them, which is not for the Quran: use style 23 (journey), which shows it from the mushaf")
    said = (T.length(segs[-1]) + segs[-1]["start"]) / fps

    if way.get("lines"):
        lines = set_lines(way["lines"], words, notes)
    else:
        near = O.unsure(words, segs, analyses, fps)
        clear = [{**w, "w": w["w"].strip()} for w in words if (w["w"], w["s"]) not in near and w["w"].strip(D.PUNCT)]
        lines = [[*rows(q), [q[-1]]] for q in split(clear)] if clear else []
        big = {(w["w"], w["s"]) for w in D.pick_keywords(clear, max(1, len(clear) // 6))}
        for line in lines:
            for row in line:
                for i, w in enumerate(row):
                    act = O.sight([w], ACTS)
                    row[i] = {**w, "key": (w["w"], w["s"]) in big and row is not line[-1], "act": act and act[0], "w": w["w"].strip(D.PUNCT.replace("؟", "").replace("?", "").replace("!", ""))}
        notes.append(f"{len(near)} of {len(words)} words were not heard clearly and are not shown. Correct the text: mfs transcript" if near else
                     "The words are as they were recognised: read them against the song or the text, and correct them with mfs transcript")
        notes.append("Lines, coloured words and what they play out were chosen by the machine. Read them for sense and rhyme, and write them yourself in the brief: tower.lines")
    lines = [line for line in lines if line]
    if not lines:
        raise StudioError("No word is left to show. Correct the text with mfs transcript, or give tower.lines with their seconds")

    first, last = lines[0][0][0]["s"], max(w["e"] for line in lines for row in line for w in row)
    touch = [q.strip() for q in str(cta.get("headline") or "").split("|") if q.strip()][:1]
    under = [q.strip() for q in (*str(cta.get("headline") or "").split("|")[1:], *str(cta.get("handle") or "").split("|")) if q.strip()][:2]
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
            mark = {"asset": "logo", "ratio": round(px.shape[1] / px.shape[0], 4)}
            if px.ndim < 3 or px.shape[2] < 4 or px[..., 3].min() > 250:
                notes.append("The logo has no clear ground, so it stands in its box. A PNG without a ground looks better")
    if under and not touch:
        touch, under = under[:1], under[1:]
    at = max(last + .35, lines[-1][-1][0]["s"] + 1.1)
    end = max(said if whole else min(said, last + .4), (at + 2.8) if touch else last + 1.6, float(brief.get("length") or 0))
    n = T.length(segs[-1]) + segs[-1]["start"]
    if round(end * fps) < n and segs[-1]["out"] - segs[-1]["in"] - (n - round(end * fps)) > 0:  # nothing is said any more
        segs[-1]["out"] -= n - round(end * fps)
    segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - (segs[-1]["out"] - segs[-1]["in"]))
    tl["segments"] = segs
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    W, line_no = [], 0
    if first > 2.0 and (word := refrain(lines, way.get("refrain"))):  # the music alone: one word beats
        ts = beats(first, hits(x[:int(first * 44100)], 44100) if x is not None else [])
        for i, t in enumerate(ts):
            W.append({"text": word.strip(D.PUNCT), "t": t, "line": 0, "size": (1.5, 1., .8, 1.25, .75, 1.35)[i % 6], **({"key": True} if i % 3 == 0 and i < len(ts) - 1 else {}), **({"slam": True} if i == len(ts) - 1 else {})})
        line_no = 1
        notes.append(f"'{W[0]['text']}' beats alone for {first:.1f} s before the voice. Another word: tower.refrain")
    for line in lines:
        for r, row in enumerate(line):
            text, lead = " ".join(w["w"] for w in row), all(leans(w["w"]) for w in row)
            key = any(w.get("key") for w in row)
            act = next((w["act"] for w in row if w.get("act")), None)
            q = {"text": text, "t": round(max(0., row[0]["s"]), 3), "line": line_no}
            if r == len(line) - 1:
                q["slam"] = True
            else:
                q["size"] = SMALL if lead else LARGE if key else 1.05
                if key:
                    q["key"] = True
                if act:
                    q["act"] = act
            W.append(q)
        line_no += 1
    if len(W) > 1 and not W[0].get("slam") and .4 < W[0]["t"] <= 2.0:  # nothing is said yet: the word stands there in the dark and lights up when it is
        W[0]["from"] = 0.
    L = {"id": "film", "type": "tower", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "colors": colours(st, brief), "words": W}
    if touch:
        W.append({"text": touch[0], "t": round(at, 3), "line": line_no, "slam": True})
        W += [{"text": q, "t": round(at + .35 + .2 * i, 3), "line": line_no, "under": True, "size": .42 if i == 0 else .34, "font": F["bold"]} for i, q in enumerate(under)]
        if mark:
            L["mark"] = {**mark, "t": round(at + .15, 3)}
    elif end - last > .8:
        L["dim"] = round(min(last + 1.0, end - .5), 3)
    if way.get("echo") is False:
        L["echo"] = False
    if x is not None:
        L["glow"] = loudness(x, 44100, int(end * 10) + 1)
    else:  # the footage's own voice: the light follows what is said
        up = [any(w["s"] - .05 <= i / 10 <= w["e"] + .05 for w in words) for i in range(int(end * 10) + 1)]
        L["glow"], v = [], .3
        for u in up:
            v = max(.85, v) if u else max(.3, v * .8)
            L["glow"].append(round(v, 2))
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
        tl["audio"]["sfx"] = heard(W, end)

    quick = [q["text"] for q, z in zip(W, W[1:]) if z["t"] - q["t"] < .2 and not q.get("under") and not z.get("under")]
    if quick:
        notes.append("These rows are followed very quickly by the next: " + ", ".join(quick) + ". Join them with the next word in tower.lines: عن_قيمة")
    for k in sorted({q["line"] for q in W}):
        ws = [q for q in W if q["line"] == k]
        notes.append(f"{ws[0]['t']:5.1f}s " + " / ".join(("*" + q["text"] + "*" if q.get("key") else q["text"]) + (f" ({q['act']})" if q.get("act") else "") for q in ws if not q.get("slam")) + "".join(f"  >> {q['text']}" for q in ws if q.get("slam")))
    if whole:
        notes.append("A song or a poem and its words belong to those who made them: ask whether there is permission to use it, and name them in the post")
    if not project.blank:
        notes.append("This style is drawn from nothing: the footage gives its voice and is not seen")
    for key in ("place", "badge", "name", "chat", "footer", "headline"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def heard(W, end):
    """The sounds under a bare voice: a hit for every slam, a soft turn for the words between."""
    out = []
    for i, q in enumerate(W):
        if q.get("slam"):
            out.append({"t": q["t"], "name": "impact", "gain_db": -13})
        elif q.get("under"):
            out.append({"t": q["t"], "name": "pop", "gain_db": -20})
        elif q.get("key") or i % 3 == 0:
            out.append({"t": round(max(0., q["t"] - .08), 3), "name": "swish", "gain_db": -21})
    return [e for e in out if e["t"] < end]
