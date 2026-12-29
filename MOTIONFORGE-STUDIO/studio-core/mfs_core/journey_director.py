"""Automatic editor for the journey of the thread ("directing": "journey"): a song, a poem, a voice or a recitation of the Quran becomes one flight through mfs_motion.journey.

The brief's "journey" (every field optional):
  places    where it goes, in order: "river" or {"place", "say": "word it begins on" or "at": second}. The first begins at 0
  lines     the words, group by group: "من بغداد|للقلب" (| begins a new row) or {"text", "say": the same words as they are heard, "at": second or one for every word, "stuff": what they are made of,
            "act": what a word plays out, "on": that word (the last one without it), "sign": what the thread draws above them; "no" for none}.
            Without it every word that was heard clearly is shown
  verses    "112", "112:1-4", "2:255": the recording is a recitation of these verses. Without it a recitation is recognised by itself; "no": it is none
  title     false: a recitation does not end with the name of its surah
  sound     "whole": the recording already has its music and is left as it is; "voice": it is a bare voice and gets music. Heard by itself when not given
  hook      false: it does not open from close by on the first word
  lively    false: no word plays out its meaning and the thread draws nothing. Without it both follow from what is said (see mfs_motion.journey_acts)
  hits      seconds on which the picture beats, instead of those heard in the music
Also: colors "#thread[,#gold[,#second[,#ink]]]", cta {"headline", "handle"}, length, and the asset "logo": the thread draws it at the end and it fills with its own colours.

The Quran is shown from the mushaf in shared-assets/quran, never from what was recognised, and gets no music, no effect, no beat, no hook, no acts and no signs.
"""
import cv2
from mfs_motion import journey as Y
from mfs_motion import journey_acts as X
from mfs_motion import journey_places as P
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from . import poem_director as O
from . import quran as Q
from .app3d_director import hits
from .errors import StudioError
from .media import read_audio

LEAST, LONG = 3.0, 6.5  # seconds of a place at least and at most
# what a word makes one see; the first that fits wins
SIGHTS = {
    "heart": "قلب قلوب حب عشق غرام هوي حبيب روح حضن بوسه love heart", "sea": "بحر غرق عمق موج لولو سمك sea deep ocean", "snow": "ثلج برد شتا شتاء جليد snow cold winter",
    "space": "نجوم نجمه كون فضاء كواكب حلم احلام عشتار stars dream space", "clouds": "غيم غيوم سما سماء طير اطير جناح جنه cloud sky fly", "garden": "ورد ورده زهر حديقه ربيع بستان شجر عطر flower garden rose spring",
    "street": "مطر شارع سياره دموع دمع حزن وحده موديل دولار rain street alone tears", "city": "ليل ليالي مدينه سطح قمر اضويه سهر night city moon", "river": "دجله الفرات نهر شط ماي غروب نخل نخله سفينه وداع river sunset palm",
    "desert": "اور زقوره صحراء رمل تاريخ حضاره سومر بابل وطن ارض عراق desert history land", "room": "كتاب رساله حرف قصيده شمعه شموع بيت غرفه ذكري ذكريات صوره book letter candle home memory",
    "arches": "الله رب دعاء صلاه جامع مسجد قبه رمضان prayer mosque", "alley": "بغداد قبل زمان زمن محله دربونه جار جيران باب شناشيل شاي طفل old alley door",
}
KEYS = {k: {O._root(w) for w in v.split()} for k, v in SIGHTS.items()}
FILL = "alley river clouds garden city desert sea room space snow street arches".split()  # when nothing said points to a place
MADE = {
    "flower": "ورد ورده زهر ربيع بستان عطر حلوه جمال flower rose", "wax": "شمعه شموع نار احترق ميلاد عيد candle fire", "ice": "ثلج برد جليد دمع دموع ice cold tears", "wood": "خشب باب كرسي نجار سفينه نخله wood door",
    "stone": "تاريخ حضاره سومر بابل اور ارض وطن حجر اثار stone history", "book": "كتاب حرف قصيده رساله كلمه كلام قصه book word story letter", "glow": "نجمه نجوم ليل قمر نور ضوء حلم سما light night star dream",
    "gloss": "قلب حب عشق غرام حبيب روح دم love heart", "tile": "قبه جامع شناشيل عراق بغداد iraq baghdad", "gold": "ذهب شمس ملك غالي فلوس دولار gold sun money",
}
MADE_KEYS = {k: {O._root(w) for w in v.split()} for k, v in MADE.items()}
ACTS = {  # what a word plays out; the first that fits wins
    "snap": "صوره صور صورت تصوير يصور كاميرا photo camera picture", "rain": "مطر دمع دمعه دموع بكي يبكي بكاء rain tears cry", "bloom": "ورد ورده زهر ربيع بستان عطر ضحكه فرح flower spring joy",
    "beat": "قلب قلوب حب احب عشق غرام نبض حبيب روح love heart", "burn": "نار احترق شوق اشتاق لهيب حماس fire burn", "break": "انكسر كسر مكسور فراق وداع خيانه ضاع break broken goodbye lost",
    "heavy": "غالي ثقيل ثقل جبل كبير قوي قوه ضربه قدر heavy expensive strong power", "stop": "توقف يتوقف اوقف وكف يوكف انتظر stop wait", "run": "سرعه سريع ثانيه ثواني ثانيتين دقيقه ركض يركض fast quick second seconds run",
    "fly": "يطير طير طيور اطير سما سماء حلم احلام حريه نشر نشرت سافر fly sky dream free", "wave": "بحر موج نهر شط دجله الفرات رقص يرقص اغنيه لحن sea wave river dance song", "spin": "يدور تدور دنيا يلف ترجع يرجع ترجعلي دوره spin world return",
    "grow": "يكبر كبر زاد يزيد زياده نجاح ينجح قيمه ارباح مبيعات يبيع نتيجه نتائج grow more sales value success result", "shake": "خوف خايف برد يرجف زلزال غضب عصبي صدمه cold fear angry shock",
    "fall": "طاح يطيح وقع سقط تعب تعبان fall tired", "shine": "ذهب نور ضوء شمس نجوم نجمه قمر جمال جميل حلو حلوه تاج عراق gold light shine beautiful star",
}
ACT_KEYS = {k: {O._root(w) for w in v.split()} for k, v in ACTS.items()}
DRAWN = {  # what the thread draws
    "camera": "صوره صور صورت تصوير كاميرا photo camera picture", "scissors": "مونتاج مقص قص edit cut", "bulb": "فكره افكار ابداع idea", "play": "فيديو فيديوهات فلم مقطع ريل ريلز video film reel", "eye": "شاف يشوف شوف نشوف عين عيون نظره see eye look",
    "coin": "سعر اسعار فلوس دولار بيش رخيص مال price money dollar", "clock": "وقت ساعه ثانيه ثواني ثانيتين شوكت زمن موعد time clock hour second", "arrow": "يكبر زياده نجاح ينجح يبيع مبيعات ارباح grow sales success", "tick": "نتيجه نتائج صح اكيد تمام ضمان sure result",
    "heart": "قلب قلوب حب احب عشق غرام حبيب love heart", "moon": "ليل ليالي قمر سهر night moon", "sun": "شمس صبح نهار sun morning", "star": "نجمه نجوم حلم احلام star dream", "boat": "سفينه مركب مشحوف وداع boat ship", "wave": "بحر موج نهر شط دجله الفرات sea wave river",
    "palm": "نخل نخله عراق بغداد بصره palm iraq baghdad", "bird": "طير طيور يطير حريه سلام bird fly free peace", "house": "بيت دار اهل home house family", "door": "باب door", "crown": "ملك تاج افضل احسن king best", "rose": "ورد ورده زهر عطر ربيع rose flower",
    "cloud": "مطر غيم غيوم rain cloud", "book": "كتاب قصه حرف قصيده كلمه book story letter", "phone": "اتصل رقم تلفون راسلنا واتساب call phone", "tea": "شاي جاي كهوه tea coffee", "question": "ليش شنو شلون منو سؤال why what how question",
}
DRAWN_KEYS = {k: {O._root(w) for w in v.split()} for k, v in DRAWN.items()}
HEARD = {"burst": ("boom", -14), "heavy": ("impact", -13), "stop": ("snap", -13), "beat": ("heartbeat", -18), "grow": ("shimmer", -23), "run": ("swish", -16), "fly": ("soft_air", -18), "snap": ("click", -10), "break": ("glass", -17), "shine": ("shimmer", -23), "bloom": ("pop", -19), "spin": ("swing_in", -19)}
CALM_WAY = "arches river clouds garden space sea snow desert".split()


def colours(st, brief):
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the thread, the gold of the words, a second colour and the light of the type")
    return {k: asked[i] if i < len(asked) else st["palette"][k] for i, k in enumerate(Y.COLOURS)}


def rows(texts):
    """The row of every word of a group: two or three short rows that are about as long."""
    n = [len(t) + 1 for t in texts]
    if len(texts) < 2 or (len(texts) == 2 and sum(n) < 9):
        return [0] * len(texts)
    k = 3 if len(texts) > 4 or sum(n) > 24 and len(texts) > 2 else 2
    best = None
    for a in range(1, len(n)):
        for b in range(a + 1, len(n)) if k == 3 else [len(n)]:
            v = max(sum(n[:a]), sum(n[a:b]), sum(n[b:]))
            if best is None or v < best[0]:
                best = v, a, b
    return [0 if i < best[1] else 1 if i < best[2] else 2 for i in range(len(n))]


HANG = {D.norm(w) for w in "من ما راح لان اللي ال الى الي على عن في و او حتى هذا هاي كل قبل لا لو اذا يا مو بس the a an of to in for and or with is are my your this that".split()}  # they lean on the next word


def gather(words, most=4, long=2.8, least=.9):
    """What is said in groups the camera can fly to: never across a pause, best where a sentence stops, not after a word that leans on the next."""
    out, runs = [], []
    for w in words:
        if runs and w["s"] - runs[-1][-1]["e"] < .7:
            runs[-1].append(w)
        else:
            runs.append([w])
    for r in runs:
        n = len(r)
        after = lambda k: r[k]["s"] if k < n else r[-1]["e"] + .4
        best = [(0., 0)] + [(1e9, 0)] * n
        for b in range(1, n + 1):
            for a in range(max(0, b - most - 1), b):
                g, span = r[a:b], after(b) - r[a]["s"]
                cost = .25 + max(0, len(g) - most) * 1.5 + (.5 if len(g) == 1 else 0) + max(0., least - span) * 6 + max(0., span - long)
                cost += 1.6 * sum(w["w"][-1:] in ".!?؟،,؛:…" for w in g[:-1]) + (1.2 if b < n and D.norm(g[-1]["w"]) in HANG else 0)
                if best[a][0] + cost < best[b][0]:
                    best[b] = best[a][0] + cost, a
        cuts, b = [], n
        while b:
            cuts.append((best[b][1], b)); b = best[b][1]
        out += [r[a:b] for a, b in cuts[::-1]]
    return out


def choose_places(groups, end, hs=()):
    """A place for each group that names one; the rest stays, or moves on after a while. [{"place", "start"}]"""
    out, used, long = [], set(), LONG
    for i, g in enumerate(groups):
        t = g[0]["s"]
        hit = O.sight(g, KEYS)
        kind = hit and hit[0]
        if out:
            stood = t - out[-1]["start"]
            if stood < LEAST or end - t < 2.4 or kind == out[-1]["place"] or (not kind and stood < long * .8):
                if kind and out[-1]["free"] and stood < LEAST and kind != out[-1]["place"] and (len(out) < 2 or kind != out[-2]["place"]):
                    used.discard(out[-1]["place"]); used.add(kind)
                    out[-1].update(place=kind, free=False)
                continue
        free = kind is None
        kind = kind or next((k for k in FILL if k not in used and (not out or k != out[-1]["place"])), FILL[len(out) % len(FILL)])
        used.add(kind)
        out.append({"place": kind, "start": t if out else 0., "free": free})
    return [{"place": q["place"], "start": q["start"]} for q in out] or [{"place": "alley", "start": 0.}]


def set_places(asked, words, end, notes):
    q = [{"scene": x} if isinstance(x, str) else {**x, "scene": x.get("place")} for x in asked]
    out = [{"place": x["scene"], "start": x["start"] + (O.LEAD if x["start"] and not any(isinstance(k, dict) and k.get("at") == x["start"] for k in asked) else 0)} for x in O.set_scenes(q, words, end, notes)]
    for x in out:
        if x["place"] not in P.PLACES:
            raise StudioError(f"Unknown place '{x['place']}'. Available: {', '.join(P.PLACES)}")
    return out


def _stuff(text, place, n, alone=True):
    """What a word is made of: from its meaning, or from the place it stands in."""
    k = O.sight([{"w": text}], MADE_KEYS)
    if k:
        return k[0]
    have = P.PLACES[place][6]
    have = have if alone and 3 < len(D.norm(text)) < 7 else [s for s in have if s != "flower"]  # flowers need a large word
    return have[n % len(have)]


def set_lines(asked, words, notes):
    """The lines of the brief as groups of {"w", "s", "row", "stuff"}."""
    out, after = [], 0.
    for q in asked:
        q = {"text": q} if isinstance(q, str) else dict(q)
        flat = [(w, i) for i, r in enumerate(r for r in str(q.get("text", "")).split("|") if r.split()) for w in r.split()]
        if not flat:
            continue
        at = q.get("at")
        if isinstance(at, list):
            ts = ([float(v) for v in at] + [None] * len(flat))[:len(flat)]
        else:
            spoken, ts, low = (q.get("say") or " ".join(w for w, _ in flat)).split(), [], after + .01 if at is None else float(at) - .01
            for w in (spoken + [None] * len(flat))[:len(flat)]:
                hit = O._find(words, w, low) if w else None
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
        for i in range(1, len(ts)):
            ts[i] = ts[i - 1] + .3 if ts[i] is None else max(ts[i], ts[i - 1] + .04)
        on = next((i for i, (w, _) in enumerate(flat) if q.get("on") and D.norm(w) == D.norm(q["on"])), len(flat) - 1)
        for k, known in (("act", X.ACTS), ("sign", X.SIGNS)):
            if q.get(k) not in (None, False, "no", *known):
                raise StudioError(f"Unknown {k} '{q[k]}' in journey.lines. Available: {', '.join(known)}, no")
        out.append([{"w": w, "s": t, "e": t + .3, "row": r, "stuff": q.get("stuff"), **{k: q[k] if i == on or q[k] in (False, "no") else None for k in ("act", "sign") if k in q}} for i, ((w, r), t) in enumerate(zip(flat, ts))])
        after = ts[-1]
    return out


def liven(groups, W, end):
    """Gives words their acts (in W) and returns the signs the thread draws: one act in a group, no sign twice, and time to see each."""
    signs, used, last, before = [], set(), -9., None
    for g, q in enumerate(groups):
        mine = [w for w in W if w["group"] == g]
        asked = [(w.get("act"), m) for w, m in zip(q, mine) if "act" in w]
        if asked:
            for a, m in asked:
                if a and a != "no":
                    m["act"] = a
        else:
            hit = O.sight([{"w": w["w"], "m": m} for w, m in zip(q, mine) if "act" not in m], ACT_KEYS)
            if hit and hit[0] != before:
                hit[1]["m"]["act"] = before = hit[0]
                if hit[0] == "heavy" and len(mine) > 1:
                    hit[1]["m"]["scale"] = 1.3
        nxt = groups[g + 1][0]["s"] if g + 1 < len(groups) else end
        asked = [(w["sign"], m) for w, m in zip(q, mine) if "sign" in w]
        if asked:
            hit = next(((k, {"m": m}) for k, m in asked if k and k != "no"), None)
        else:
            hit = O.sight([{"w": w["w"], "m": m} for w, m in zip(q, mine)], {k: v for k, v in DRAWN_KEYS.items() if k not in used}) if g and q[0]["s"] - last > 2.4 and len(q) < 5 else None
        if hit and (asked or nxt - hit[1]["m"]["t"] > .9):
            t = max(0., hit[1]["m"]["t"] - .08)
            used.add(hit[0]); last = q[0]["s"]
            signs.append({"group": g, "form": hit[0], "t": round(t, 3), "d": round(max(.45, min(1.0, (nxt - t) * .62)), 3)})
    return signs


def verse_groups(said, most=5):
    """The recited words in the pieces they are read in: a verse, or its parts where the mushaf lets one stop or the reciter breathes."""
    out, now = [], []
    for i, w in enumerate(said):
        now.append(w)
        nxt = said[i + 1] if i + 1 < len(said) else None
        left = next((k for k, x in enumerate(said[i + 1:], 1) if x["last"] or k == len(said) - i - 1), 0)  # words to the end of the verse
        ends = nxt is None or w["last"] or nxt["lead"] != w["lead"] or w["text"][-1] in Q.STOPS
        breath = nxt is not None and nxt["s"] - w["e"] > .55 and len(now) > 1
        full = len(now) >= most or (len(now) >= 3 and left and len(now) + left > most and len(now) >= (len(now) + left) / -(-(len(now) + left) // most))
        if (ends and not (w["text"][-1] in Q.STOPS and not w["last"] and len(now) + left <= 3)) or breath or full:
            out.append(now); now = []
    return out


def quran_words(said, title):
    """(groups of words for the layer, name of what is recited)."""
    out = []
    for g in verse_groups(said):
        q = [{"w": w["text"], "s": w["s"], "e": w["e"], "stuff": "gold"} for w in g]
        r = rows([Q.plain(w["i"]) for w in g])
        q = [{**x, "row": k} for x, k in zip(q, r)]
        if g[-1]["last"]:
            q.append({"w": "۝" + Q.number(g[-1]["last"]), "s": g[-1]["s"] + min(.5, (g[-1]["e"] - g[-1]["s"]) * .6), "e": g[-1]["e"], "stuff": "glow", "row": r[-1], "scale": .8})
        out.append(q)
    own = [w for w in said if not w["lead"]]
    a, b = Q.place(own[0]["i"]), Q.place(own[-1]["i"])
    name = f"سورة {Q.name(a[0])}" + (f" - {Q.name(b[0])}" if a[0] != b[0] else "")
    return out, name, a, b


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    way, cta = dict(brief.get("journey") or {}), brief.get("cta") or {}
    if way.get("sound") not in (None, "whole", "voice"):
        raise StudioError('journey.sound must be "whole" (the recording has its music) or "voice" (it gets music)')
    tl = T.new(*size, fps, name)
    x = read_audio(project.path(assets["voice"]["file"]), 44100, mono=True) if project.blank and "voice" in assets else None
    if not any(a["speech"]["words"] for a in analyses) and not way.get("lines"):
        raise StudioError("Nothing said or sung was heard. Give the words with their seconds: journey.lines [{\"text\", \"at\": [..]}, ..]")
    quiet = not any(a["speech"]["words"] for a in analyses)
    if quiet and project.blank:
        analyses = [{**a, "speech": {**a["speech"], "words": [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses]
    segs = D.cut(analyses, st, {"pauses": "keep", **brief}, size, fps, 60 / 90 if quiet and not project.blank else None)
    if not segs:
        raise StudioError("There is nothing to make a film from")
    words = [] if quiet else D.words_on_timeline(segs, analyses, fps)
    ref = way.get("verses")
    found = None
    if ref not in ("no", False) and words:
        found = Q.verses(words, str(ref) if ref else None)
    holy = bool(found)
    said = T.length(segs[-1]) / fps + segs[-1]["start"] / fps
    whole = True if holy else way["sound"] == "whole" if way.get("sound") else O.has_music(x, 44100, analyses[0]["speech"]["words"]) if x is not None else False
    touch = [q.strip() for v in (cta.get("headline"), cta.get("handle")) for q in str(v or "").split("|") if q.strip()][:3]
    title = holy and way.get("title") is not False
    mark = None
    if "logo" in assets and not holy:
        px = cv2.imread(str(project.path(assets["logo"]["file"])), cv2.IMREAD_UNCHANGED)
        mark = None if px is None else X.read_mark(cv2.cvtColor(px, cv2.COLOR_BGRA2RGBA if px.ndim == 3 and px.shape[2] == 4 else cv2.COLOR_BGR2RGBA if px.ndim == 3 else cv2.COLOR_GRAY2RGBA))
        touch = touch or [q for q in [str(brief.get("brand") or "").strip()] if q]
        if mark is None:
            notes.append("The logo is a photograph or cannot be read, so the thread does not draw it. Give a PNG of the sign itself")
        elif not touch:
            mark = None
            notes.append('The logo needs the name under it: give cta {"headline"}')
    end = max(said + (0. if whole and not holy else 1.0 if holy or touch else 2.0) + (3.4 if mark else 2.2 if touch else 0) + (2.6 if title else 0), float(brief.get("length") or 0))
    segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - T.length(segs[-1]))
    tl["segments"] = segs
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    hs = hits(x[:int(end * 44100)], 44100) if x is not None and whole and not holy else []
    if holy:
        groups, surah, a, b = quran_words(found[0], title)
        here = f"{surah}، الآيات {Q.number(a[1])} إلى {Q.number(b[1])}" if a[1] != b[1] or a[0] != b[0] else f"{surah}، الآية {Q.number(a[1])}"
        notes.append(f"Quran: {here}. The text is the mushaf's own (King Fahd complex, Hafs), not what was recognised; {found[1]:.0%} of what was heard agrees with it")
        notes.append("SOMEBODY WHO KNOWS THE QURAN MUST READ EVERY VERSE ON THE PICTURE AGAINST THE MUSHAF AND THE RECITATION BEFORE THIS IS APPROVED")
        if not all(w["heard"] for w in found[0]):
            notes.append(f"{sum(not w['heard'] for w in found[0])} words of the verses were not recognised and stand between their neighbours: check their seconds")
        if not Q.place(found[0][-1]["i"])[2]:
            notes.append("The recording stops inside a verse, so the verse is shown as far as it is recited")
        if len([w for w in words]) > len(found[0]) * 1.25 + 5:
            notes.append("More was heard than the verses hold: the reciter may repeat phrases. Check the seconds of the words there")
    elif way.get("lines"):
        groups = set_lines(way["lines"], words, notes)
    else:
        near = O.unsure(words, segs, analyses, fps)
        groups = gather([w for w in words if (w["w"], w["s"]) not in near])
        groups = [[{**w, "w": w["w"].strip(D.PUNCT), "row": r, "stuff": None} for w, r in zip(g, rows([w["w"] for w in g]))] for g in groups]
        groups = [[w for w in g if w["w"]] for g in groups if any(w["w"] for w in g)]
        notes.append(f"{len(near)} of {len(words)} words were not heard clearly and are not shown. Correct the text: mfs transcript" if near else
                     "The words are as they were recognised: read them against the song or the text, and correct them with mfs transcript")
    if not groups:
        raise StudioError("No word is left to show. Correct the text with mfs transcript, or give journey.lines with their seconds")

    if way.get("places"):
        places = set_places(way["places"], words, end, notes)
    elif holy:
        places, t0 = [], -99.
        for g in groups:
            fresh = any(w["last"] == 1 or w["lead"] for w in found[0] if abs(w["s"] - g[0]["s"]) < .02)
            if not places or (g[0]["s"] - t0 > 14 or fresh and g[0]["s"] - t0 > 9) and end - g[0]["s"] > 5:
                places.append({"place": CALM_WAY[len(places) % len(CALM_WAY)], "start": g[0]["s"] if places else 0.})
                t0 = g[0]["s"]
    else:
        places = choose_places(groups, end, hs)
        notes.append("The places were chosen from what is said. Read it yourself and name them in the brief: journey.places, with the word each begins on")
    if holy and (bad := [q["place"] for q in places if q["place"] not in P.CALM]):
        raise StudioError(f"With the Quran only nature and arches are shown, not '{bad[0]}'. Use {', '.join(P.CALM)}")
    for q in places:
        q["start"] = round(q["start"], 3)

    W = []
    for g, q in enumerate(groups):
        k = max(i for i, p in enumerate(places) if p["start"] <= q[0]["s"] + .05)
        for j, w in enumerate(q):
            W.append({"text": w["w"], "t": round(max(0., w["s"]), 3), "group": g, "row": w.get("row", 0), "stuff": w.get("stuff") or _stuff(w["w"], places[k]["place"], g + w.get("row", 0), sum(x.get("row", 0) == w.get("row", 0) for x in q) == 1),
                      **({"scale": w["scale"]} if w.get("scale") else {}), **({"font": Q.FONT} if holy else {})})
    t, g = W[-1]["t"], len(groups)
    if title:
        t = max(t + 1.6, said + .5)
        span = f"{Q.number(a[1])} - {Q.number(b[1])}" if (a[1] != b[1]) and a[0] == b[0] else Q.number(b[1])
        for i, (w, r) in enumerate([*((v, 0) for v in surah.split()), (span, 1)]):
            W.append({"text": w, "t": round(t + .12 * i, 3), "group": g, "row": r, "stuff": "gold", "scale": .55 if r else 1, "font": "amiri:700"})
        g += 1
    if touch:
        t = max(t + 1.5, end - (2.4 if mark else 2.1))
        for i, q in enumerate(touch):
            W.append({"text": q, "t": round(t + .2 * i, 3), "group": g, "row": i, "stuff": "glow" if i == 0 else "gold", "scale": 1 if i == 0 else .5, **({"font": F["bold"]} if i else {})})
    signs = []
    if not holy:
        if way.get("hook") is not False and W[0]["t"] < 4 and W[0]["t"] == min(w["t"] for w in W):
            W[0]["act"] = "burst"
            if W[0]["t"] > .2:  # nothing is said yet: the word stands there from the first picture and lights up when it is
                W[0]["from"] = 0.
        if way.get("lively") is not False:
            signs = liven(groups, W, W[-len(touch)]["t"] if touch else end)
        if mark:
            signs.append({"group": W[-1]["group"], "form": "mark", "asset": "logo", "ratio": round(mark["ratio"], 4), "tall": 2.5, "t": round(max(W[-len(touch) - 1]["t"] + .5, W[-len(touch)]["t"] - 1.0), 3), "d": 1.0})
    for q in W:
        q["end"] = round(end, 3)
    L = {"id": "film", "type": "journey", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "colors": colours(st, brief), "words": W, "places": places, "fade": .8 if holy else .5}
    if holy:
        L["calm"] = True
    else:
        L |= {"hook": W[0].get("act") == "burst", **({"signs": signs} if signs else {})}
    beat = [float(v) for v in way["hits"]] if way.get("hits") and not holy else []
    if not beat:
        for t, v in hs:
            if v > 1.6 and (not beat or t - beat[-1] > .17):
                beat.append(round(t, 3))
    if beat:
        L["hits"] = beat
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None}, {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}, L]

    if holy and not project.blank:
        tl["audio"]["music"] = None
    elif whole:
        tl["audio"]["voice"] = {"enabled": False}
        tl["audio"]["music"] = {"asset": "voice", "gain_db": 0, "duck_db": 0, "offset": 0, "fade_out": .05 if holy else .4}
        notes[:] = [n for n in notes if not n.startswith("Synthesised")]
        notes.append("The recitation is the whole sound: no music, no effect" if holy else "The recording has its own music, so it is the whole sound, untouched")
    else:
        tl["audio"]["music"] = music
        tl["audio"]["sfx"] = [{"t": round(max(0., q["start"] - .55), 3), "name": "whoosh", "gain_db": -18} for q in places[1:]]
        tl["audio"]["sfx"] += [{"t": q.get("from", q["t"]), "name": HEARD[q["act"]][0], "gain_db": HEARD[q["act"]][1]} for q in W if q.get("act") in HEARD]
        tl["audio"]["sfx"] += [{"t": q["t"], "name": "draw_line", "gain_db": -20 if q["form"] != "mark" else -16} for q in signs]
        tl["audio"]["sfx"] += [{"t": round(q["t"] + q["d"], 3), "name": "ding", "gain_db": -15} for q in signs if q["form"] == "mark"]
        tl["audio"]["sfx"].sort(key=lambda q: q["t"])
    if holy:
        tl["audio"]["sfx"] = []
        notes[:] = [n for n in notes if not n.startswith(("Synthesised", "Your music"))]
    if not project.blank:
        notes.append("This style is drawn from nothing: the footage gives its sound and is not seen")
    for i, q in enumerate(places):
        z = places[i + 1]["start"] if i + 1 < len(places) else end + 1
        notes.append(f"{q['start']:5.1f}s {q['place']} ({P.PLACES[q['place']][7]}): " + " / ".join(" ".join(w["text"] for w in W if w["group"] == k) for k in sorted({w["group"] for w in W}) if q["start"] - .05 <= next(w["t"] for w in W if w["group"] == k) < z - .05))
    if acts := [f"{w['text']} ({w['act']})" for w in W if w.get("act")]:
        notes.append("Words that play out their meaning: " + ", ".join(acts))
    if signs:
        notes.append("The thread draws: " + ", ".join(f"{q['t']:.1f}s {q['form']}" for q in signs))
    if not holy:
        notes.append("A song and its words belong to those who made them: ask whether there is permission to use it, and name them in the post")
    else:
        notes.append("Ask whose recitation it is and whether it may be used, and name the reciter in the post")
    for key in ("place", "badge", "name", "chat", "footer", "headline"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes
