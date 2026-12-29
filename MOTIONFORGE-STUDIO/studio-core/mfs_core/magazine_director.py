"""Automatic editor for the magazine style ("directing": "magazine"): what is said becomes pages of one endless magazine, and a camera slides over them.

The words alone make a film: a page for everything that is read together, thin words and one huge one, and a solid thing where a word names one
(price, phone, idea, heart, delivery ..). For a film worth sending the brief names its scenes, one page each:

  scenes [{"say": "words the page opens with", "show": .., "lines": ["thin words +bold", "*HUGE", "thin"], ..}, ..]
    show    person | player | frame | podium | picture | none, or a thing: see THINGS below
    ground  paper | night | main (the brand's colour); never the same twice in a row
    lines   a line with * is huge; a word with + is bold, with ! in the brand's colour; "" for a page without words
    cue     the word at which the thing does its act: the clapper shuts, the bulb is lit, the player goes off, the frame tips over
    strike  frame, or a thing: the word at which it is crossed out          label   frame: a small tag, such as "4K"
    items   podium: up to three {"thing" or "asset", "say": word, "text": word on the pillar}
    asset   the client's picture: for "picture", or on the screen of a phone or laptop, on a bag, a book, a chip, a truck
    scene   a drawn place of style 21 (river, city, alley ..) as the video of a player or a frame, or on the screen of a phone
    on_it   a word on a tag, a chip, a bag, a phone, a book or a truck
    ghost   the huge blurred word behind the page; "" for none              move    left | right | up | down: where the camera goes
  magazine {"title", "sub"}   the head of the paper pages; "head": false for none
  colors   the brand's main colour. A second one is used for the huge words on paper
The last page is cta {"headline", "price", "note", "handle", "icon"} with the logo. A voice without footage is enough; without a voice, give a headline and keywords.
"""
import itertools
import math
import re

import numpy as np

from mfs_audio import synth
from mfs_motion import magazine as M
from mfs_motion import props3d
from mfs_motion.collage import _mix
from mfs_roto.refine import FINE_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, direction

from . import brand_director as B
from . import collage_director as C
from . import director as D
from .errors import StudioError
from .halftone_director import Cast, _timed
from .scene_director import _find

# parts of words that bring a thing; the first that fits is taken, each thing once in a film
THINGS = {
    "tag": "سعر اسعار غالي رخيص تكلفه price cost expensive cheap", "coins": "فلوس دينار دولار ارباح ربح مبلغ مصاري money profit cash coins", "scale": "ميزان مقارنه يستاهل يسوي قيمه توازن worth value compare balance",
    "bulb": "فكره افكار ابداع idea ideas creative", "clapper": "مونتاج مشهد فيديو فيديوهات ريلز فلم video edit film reel storytelling", "camera": "كاميرا تصوير تصور نصور camera shoot filming", "lens": "عدسه عدسات lens",
    "mic": "صوت فويس تعليق مايك sound voice audio podcast", "hook": "هوك سناره تصطاد hook", "eye": "عين عيون تشوف يشوف نشوف انتباه look eye attention watch", "heart": "قلب حب تحب يحب نحب احساس شعور مشاعر love heart feel feeling",
    "magnet": "يجذب جذب تجذب مغناطيس attract magnet", "megaphone": "اعلان اعلانات تسويق ترويج حمله marketing campaign advertise ad ads", "chart": "نتيجه نتائج مبيعات نمو تكبر زياده احصائيات result results growth sales",
    "target": "هدف اهداف جمهور المستهدف target goal audience", "rocket": "انطلق نطلق اطلاق انطلاق سريع بسرعه launch fast start", "phone": "موبايل هاتف تلفون تطبيق انستغرام تيكتوك phone app mobile instagram", "laptop": "لابتوب لابتوبات حاسبه ماك macbook laptop computer",
    "chip": "ذاكره رام معالج برام memory ram chip processor", "chat": "تواصل تتواصلون راسلنا رساله رسايل واتساب استفسار تستفسرون سؤال message contact chat whatsapp", "pin": "عنوان عنواننا موقع موقعنا منطقه address location", "truck": "توصيل نوصل يوصل delivery shipping",
    "bag": "تسوق شراء تشتري منتج منتجات محل متجر shop shopping store product", "gift": "هديه هدايا عرض عروض خصم مجانا gift offer free discount", "clock": "وقت ساعه ساعات دقيقه موعد time hour minute late", "lock": "سر اسرار امان حصري ضمان secret secure exclusive guarantee",
    "star": "نجمه مميز افضل احسن تقييم best star quality", "house": "بيت بيتك شقه عقار سكن منزل home house apartment", "tooth": "اسنان سن ابتسامه tooth teeth dentist smile", "book": "كتاب كتب قصه دوره كورس book course story",
    "play": "محتوي يوتيوب قناه مشاهدات content youtube channel views"}
RED = ("heart", "hook", "tag", "pin", "play", "star", "gift", "bag", "magnet", "megaphone", "target", "lock", "bulb", "book", "chat", "rocket", "truck", "house", "coins", "chart")  # almost all in the brand's colour: never on a page of that colour
PREFIX = ("[وف]", "[بلك]", "[وف]?[بك]?ال", "[وف]?لل", "[وف][بلك]")  # what Arabic writes on to the front of a word
ASK = "ليش لماذا شلون كيف شنو ماذا وين منو why how what where who".split()
NOT = "مو مش ليس بدون غلط خطا not never wrong without".split()
WAY = "left down left left down left down left up left left down left down left".split()  # as in the film this style was learnt from
GROUND = "paper night paper night paper main".split()
TURN = {"main": "night", "night": "paper", "paper": "night"}
EARLY = 0.11  # a word starts to come this long before it is said: it is sharp when it is heard
OPEN = 0.20  # the camera leaves for a page this long before its first word


def colours(st, brief):
    """The brand's colour for whole pages, a shade of it that is read on paper, and the type that is read on it."""
    from mfs_qc.checks import _rgb, contrast
    read_ = lambda a, b: contrast(_rgb(a), _rgb(b))
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",") if c.strip()] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the colour of the pages first, then that of the huge words")
    pal, look = dict(st["palette"]), brief.get("magazine") or {}
    for k in ("paper", "night", "ink"):
        c = look.get(k)
        if c and (len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:])):
            raise StudioError(f"'{c}' is not a colour. Write magazine.{k} as #rrggbb")
        pal[k] = c or pal[k]
    if read_(pal["ink"], pal["paper"]) < 7 or read_("#ffffff", pal["night"]) < 7:
        raise StudioError("Type cannot be read on these pages: magazine.paper has to be light, magazine.night and magazine.ink dark")
    main = asked[0] if asked else pal["main"]
    read = read_
    on = "#ffffff" if read("#ffffff", main) >= 3.0 else pal["ink"]
    if on == "#ffffff":
        while read(main, "#ffffff") < 4.6:
            main = _mix(main, "#000000", 0.05)
    hot = asked[1] if len(asked) > 1 else main
    spark = hot
    while read(hot, pal["paper"]) < 3.6:
        hot = _mix(hot, "#000000", 0.06)
    while read(spark, pal["night"]) < 4.6:
        spark = _mix(spark, "#ffffff", 0.06)
    return {"paper": pal["paper"], "night": _mix(pal["night"], main, 0.03), "main": main, "hot": hot, "spark": spark, "ink": pal["ink"], "on": on}


# --- what is on a page ----------------------------------------------------------------------------------------

def thing_for(words, used=()):
    """(thing, index of the word that names it), or None."""
    for i, w in enumerate(words):
        n = D.norm(w["w"])
        bare = {n} | {n[m.end():] for p in PREFIX if (m := re.match(p, n)) and len(n) - m.end() > 2}
        for name, keys in THINGS.items():
            if name not in used and any(b == k or len(k) > 3 and b.startswith(k) and len(b) - len(k) < 4 for k in keys.split() for b in bare):
                return name, i
    return None


def _marked(row):
    """A line of the brief as [(word, tone)]."""
    big = row.startswith("*")
    out = []
    for w in row.lstrip("*").split():
        tone = "big" if big else {"+": "bold", "!": "hot"}.get(w[0], "thin")
        out.append((w.lstrip("+!*"), tone))
    return [(w, t) for w, t in out if w]


def _auto(rows):
    """Rows of brand_director.stacks as [[(word, tone)], ..]: thin words, one of them bold, and one huge line."""
    out = []
    for r in rows:
        ws = r["text"].split()
        if r["main"]:
            out.append([(w, "big") for w in ws])
            continue
        best = max(range(len(ws)), key=lambda i: (D.norm(ws[i]) not in D.STOP_N, len(ws[i])))
        out.append([(w, "bold" if len(ws) > 1 and i == best and D.norm(w) not in D.STOP_N else "thin") for i, w in enumerate(ws)])
    return out


def reading(row, rtl):
    """The words of a line in the order in which they stand from its beginning: Latin words between Arabic ones keep their own direction."""
    order, k = list(range(len(row))), 0
    latin = [bool(re.search(r"[A-Za-z]", w)) for w, _ in row]
    while rtl and k < len(row):
        n = k
        while n < len(row) and latin[n]:
            n += 1
        order[k:n] = reversed(order[k:n])
        k = max(n, k + 1)
    return order


def set_type(rows, times, F, S, ground, alone, n, foot=None):
    """Words of page n in their places. rows: [[(word, tone)], ..]; times: one second for each word."""
    x, top, wide, bottom = M.spots(S)["type"]
    if alone:  # nothing else on the page: type has all of it
        x, top, wide, bottom = (0, -0.62 * S["hh"], min(900, 1.7 * S["hw"]) if not S["wide"] else 1.6 * S["hw"], 0.55 * S["hh"])
    elif ground != "paper" and S["hh"] > 700:
        top += 0.055 * S["hh"]
    elif rows[0][0][1] == "big" and not S["wide"]:  # a huge first line keeps clear of the line over it
        top += 0.035 * S["hh"]
    font = lambda tone: F["display"] if tone in ("big", "bold", "hot") else F["body"]
    rtl = any(direction(w) == "rtl" for r in rows for w, _ in r)

    def measure(row, size):
        """[(width, middle of the ink over the baseline)], and the row's ink above and below its baseline."""
        got = []
        for w, tone in row:
            L = cached(w, font(tone), size, None, "center")
            b, base = L.bounds, L.units[0].y
            got.append((b[2] - b[0], (b[1] + b[3]) / 2 - base, b[1] - base, b[3] - base))
        return got
    small, large = (118, 300) if not S["wide"] else (104, 290)
    if alone:
        small, large = small * 1.12, large * 1.12
    sizes = []
    for row in rows:
        big = row[0][1] == "big"
        size = large if big else small
        m = measure(row, 100)
        full = sum(q[0] for q in m) + 25 * (len(row) - 1)
        sizes.append(min(size, 100 * wide / full))
    thin = [s for s, r in zip(sizes, rows) if r[0][1] != "big"]
    if thin:  # thin lines of one page have one size
        sizes = [s if r[0][1] == "big" else max(min(thin), 0.82 * s) for s, r in zip(sizes, rows)]
    for _ in range(12):
        got = [measure(r, s) for r, s in zip(rows, sizes)]
        gaps = [0.20 * min(a, b) + 14 for a, b in zip(sizes, sizes[1:])]
        high = sum(max(q[3] for q in m) - min(q[2] for q in m) for m in got) + sum(gaps)
        if high <= bottom - top:
            break
        sizes = [0.95 * s for s in sizes]
    y = (top + bottom - high) / 2 if alone or S["wide"] else top
    out, k = [], 0
    for r, (row, size, m) in enumerate(zip(rows, sizes, got)):
        up, down = min(q[2] for q in m), max(q[3] for q in m)
        base = y - up
        full = sum(q[0] for q in m) + 0.25 * size * (len(row) - 1)
        at = x + full / 2 if rtl else x - full / 2
        for i in reading(row, rtl):
            (w, tone), q = row[i], m[i]
            mid = at - q[0] / 2 if rtl else at + q[0] / 2
            out.append({"text": w, "page": n, "font": font(tone), "size": round(size, 1), "x": round(mid, 1), "y": round(base + q[1], 1), "t": round(times[k + i], 3), "tone": tone})
            at += (-1 if rtl else 1) * (q[0] + 0.25 * size)
        k += len(row)
        y = base + down + (gaps[r] if r < len(gaps) else 0)
    return out


def _said(words, phrase):
    """(start, end) of a phrase: where all of it is said, else where it begins."""
    keys = [D.norm(k) for k in phrase.split()]
    ws = [D.norm(w["w"]) for w in words]
    for same in (lambda k, w: k == w, lambda k, w: len(k) > 2 and k in w):
        for i in range(len(ws) - len(keys) + 1):
            if keys and all(same(k, w) for k, w in zip(keys, ws[i:])):
                return words[i]["s"], words[i + len(keys) - 1]["e"]
    return _find(words, phrase, 0)


def scripted(words, brief, end):
    """The pages of the brief with the time each opens."""
    rows, k = [], 0
    for n, q in enumerate(brief["scenes"]):
        show = q.get("show") or q.get("kind") or "none"
        if show not in M.SHOWS[:5] + ("none",) and show not in props3d.THINGS or show == "pillars":
            raise StudioError(f"Page {n + 1} of the brief: unknown show '{show}'. Use person, player, frame, podium, picture, none, or one of: {', '.join(t for t in props3d.THINGS if t != 'pillars')}")
        if q.get("ground") and q["ground"] not in M.GROUNDS:
            raise StudioError(f"Page {n + 1} of the brief: ground must be {', '.join(M.GROUNDS)}")
        if q.get("move") and q["move"] not in M.MOVES:
            raise StudioError(f"Page {n + 1} of the brief: move must be {', '.join(M.MOVES)}")
        if q.get("scene") and (q["scene"] == "own" or q["scene"] not in M.poem.SCENES_):
            raise StudioError(f"Page {n + 1} of the brief: unknown scene '{q['scene']}'. Use one of: {', '.join(s for s in M.poem.SCENES_ if s != 'own')}")
        if show == "picture" and not q.get("asset"):
            raise StudioError(f"Page {n + 1} of the brief (picture) needs 'asset'")
        if show == "podium" and not q.get("items"):
            raise StudioError(f"Page {n + 1} of the brief (podium) needs 'items'")
        a = 0.0
        if n:
            if isinstance(q.get("start"), (int, float)):
                a = float(q["start"])
                k = next((i for i, w in enumerate(words) if w["s"] >= a), len(words))
            else:
                hit = _said(words[k + 1:], q.get("say") or "") if q.get("say") else None
                if not hit:
                    raise StudioError(f"Page {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after page {n}. Said: {' '.join(w['w'] for w in words[k:])}")
                k = next(i for i, w in enumerate(words) if w["s"] == hit[0])
                a = words[k]["s"] - OPEN
            rows[-1]["j"] = k
        rows.append({**q, "show": show, "i": k, "j": len(words), "a": max(a, rows[-1]["a"] + 0.6) if n else 0.0})
    for p, q in zip(rows, [*rows[1:], None]):
        p["b"] = q["a"] if q else end
        mine = words[p["i"]:p["j"]]
        if p.get("lines") is None and mine:
            ws = [w["w"].strip(D.PUNCT) for w in mine]
            big = max(range(len(ws)), key=lambda i: (D.norm(ws[i]) not in D.STOP_N, len(ws[i])))
            p["lines"] = [q_ for q_ in (" ".join(ws[:big]), "*" + ws[big], " ".join(ws[big + 1:])) if q_.strip("* ")]
        lines = [x for x in p.get("lines") or [] if x.strip("*+! ")]
        p["type"] = [_marked(x) for x in lines]
        said = _timed([" ".join(w for w, _ in r) for r in p["type"]], mine, p["a"] + 0.05, p["b"])
        p["times"] = [t for r in said for t in r["times"]]
        for key in ("cue", "strike"):
            if isinstance(p.get(key), str):
                hit = _said(mine, p[key])
                if not hit:
                    raise StudioError(f"'{p[key]}' ({key}) is not said on the page that opens with '{q_ if (q_ := p.get('say')) else 'the first words'}'. Said there: {' '.join(w['w'] for w in mine)}")
                p[key] = hit[0]
        items = []
        for m, x in enumerate(p.get("items") or []):
            hit = _said(mine, x["say"]) if x.get("say") else None
            if "asset" not in x and x.get("thing") not in props3d.THINGS:
                raise StudioError(f"A thing on the podium is one of: {', '.join(t for t in props3d.THINGS if t != 'pillars')}; or an asset")
            items.append({**{k_: v for k_, v in x.items() if k_ != "say"}, "t": round((hit[0] - 0.28) if hit else p["a"] + 0.55 + 0.28 * m, 3)})
        p["items"] = items
    return rows


def choose(words, brief, st, end, here, blank):
    """Pages from the words alone."""
    bs = B.stacks(words, brief, st)
    pages = []
    for b in bs:  # what is said in a moment is not a page of its own
        p = pages[-1] if pages else None
        n = sum(len(r["text"].split()) for r in b["rows"])
        if p and (b["e"] - b["s"] < 0.55 or p["e"] - p["s"] < 0.55) and p["n"] + n <= 6 and b["s"] - p["e"] < 0.5:
            both = p["rows"] + b["rows"]
            best = max((i for i, r in enumerate(both) if r["main"]), key=lambda i: both[i]["v"])
            merged = []
            for i, r in enumerate(both):
                r = {**r, "main": i == best}
                if merged and not r["main"] and not merged[-1]["main"]:
                    merged[-1].update(text=f"{merged[-1]['text']} {r['text']}", times=merged[-1]["times"] + r["times"])
                else:
                    merged.append(r)
            p.update(rows=merged, e=b["e"], n=p["n"] + n)
        else:
            pages.append({"s": b["s"], "e": b["e"], "rows": b["rows"], "n": n})
    used, pics, out, turn = set(), set(), [], itertools.cycle(("person", "player", "person", "frame") if here else ("none",))
    if here:
        next(turn)
    once = set()
    for n, p in enumerate(pages):
        a = 0.0 if n == 0 else max(out[-1]["a"] + 0.6, p["s"] - OPEN)
        mine = [w for w in words if p["s"] - 1e-6 <= w["s"] <= p["e"]]
        main = next((r for r in p["rows"] if r["main"]), p["rows"][-1])
        r = {"a": a, "type": _auto(p["rows"]), "times": [t for q in p["rows"] for t in q["times"]], "items": [], "cue": main["times"][0], "say": mine[0]["w"] if mine else ""}
        pic, hit = B.pictured(mine, brief.get("pictures") or [], pics), thing_for(mine, used)
        ask = any(D.norm(w["w"]) in ASK for w in mine[:2]) or any(w["w"].rstrip().endswith(("?", "؟")) for w in mine)
        if pic:
            pics.add(pic["asset"])
            r.update(show="picture", asset=pic["asset"])
        elif n == 0 and here:
            r["show"] = "person"
        elif hit and not (here and n == len(pages) - 1 and not blank):
            used.add(hit[0])
            r.update(show=hit[0], cue=mine[hit[1]]["s"])
        else:
            show = next(turn)
            while show in once:
                show = next(turn)
            if show in ("player", "frame"):
                once.add(show)
            r["show"] = show
            r["cue"] = None if show == "player" else r["cue"]
            if show == "frame" and any(D.norm(w["w"]) in NOT for w in mine):
                r["strike"] = r["cue"] + 0.45
        if ask:
            r["ground"] = "main"
        out.append(r)
    for p, q in zip(out, [*out[1:], None]):
        p["b"] = q["a"] if q else end
    return out


# --- the whole thing -------------------------------------------------------------------------------------------------

def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, files = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    tl = T.new(*size, fps, name)
    spoken = any(a["speech"]["words"] for a in analyses)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta, body = brief.get("cta") or {}, segs[-1]["start"] + T.length(segs[-1])
    words = [w for w in C.mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body / fps]
    whole = body
    if cta:
        last = _find(words, brief["end_on"], 0) if brief.get("end_on") and words else None
        if last:
            body = round(max(0, last[0] - OPEN) * fps)
            words = [w for w in words if w["s"] < last[0] - 1e-6]
        elif words:
            body = min(body, round((words[-1]["e"] + 0.35) * fps))
        segs[-1]["hold"] = max(round((3.0 + 0.5 * bool(cta.get("price"))) * fps) - (whole - body), 0)
    if brief.get("length"):
        segs[-1]["hold"] = max(segs[-1].get("hold", 0), min(round(float(brief["length"]) * fps) - whole, segs[-1].get("hold", 0) + 2 * fps))
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = math.floor(T.seconds(tl) * 1e4) / 1e4, body / fps
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "isolation": "fine", "matte": dict(FINE_EDGE), "shapes": [], "shadow": 0}]
    pal, S, blank = colours(st, brief), M.stage(*size), project.blank
    eye = C.Eye(project, tl, analyses, say)
    asked = {q.get("show") or q.get("kind") for q in brief.get("scenes") or []}
    cast = None if blank or asked and "person" not in asked else Cast(eye, segs, {**brief, "person": "bust"}, size, body_end)
    here = bool(cast and cast.here)
    if not blank and "person" in asked and not here:
        notes.append("Nobody was found in this footage, so the pages of the speaker have only their words")
    seen = not blank and (here or bool(asked & {"player", "frame"}))

    if words and brief.get("scenes"):
        rows = scripted(words, brief, body_end)
    elif words:
        rows = choose(words, brief, st, body_end, here, blank)
    else:
        texts = [q for q in [brief.get("headline"), *(brief.get("keywords") or [])] if q]
        if brief.get("scenes") and all("start" in q for q in brief["scenes"][1:]):
            rows = scripted(words, brief, body_end)
        elif texts:
            step, rows, used = body_end / len(texts), [], set()
            for n, q in enumerate(texts):
                ls = C._rows(q)
                ty = [[(w, "big" if k == len(ls) - 1 else "thin") for w in x.split()] for k, x in enumerate(ls)]
                hit = thing_for([{"w": w} for r in ty for w, _ in r], used)
                used |= {hit[0]} if hit else set()
                rows.append({"a": n * step, "b": (n + 1) * step, "type": ty, "times": [n * step + 0.28 + 0.15 * i for i in range(sum(map(len, ty)))], "items": [], "cue": n * step + 0.7,
                             "show": hit[0] if hit else "person" if here else "none"})
        else:
            raise StudioError("Nothing is said here and the brief has no words. This style is made of words: give the brief a headline and keywords, or scenes with a \"start\"")

    snap = lambda t: round(round(t * fps) / fps, 4)
    rtl = direction(" ".join(w["w"] for w in words) or brief.get("headline") or cta.get("headline") or "م") == "rtl"
    L = {"id": "film", "type": "magazine", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "colors": pal, "rtl": rtl, "pages": [], "words": []}
    head = brief.get("magazine") or {}
    title = head.get("title") or (brief.get("brand") or "").replace("|", " ").strip() or None
    if title and head.get("head", True):
        L["header"] = {"title": title, **({"sub": head["sub"]} if head.get("sub") else {})}
    if here:
        faces = {src: [round((np.median(np.array(q), 0)[0] + np.median(np.array(q), 0)[2]) / 2, 4), round(float(np.percentile(np.array(q)[:, 1], 20)), 4)] for src, q in eye.faces(0, body_end).items() if src in cast.box and q}
        at = lambda src, u, v: [round(cast.rect[src][0] + (u - cast.box[src][0]) / (cast.box[src][2] - cast.box[src][0]) * (cast.rect[src][2] - cast.rect[src][0]), 1),
                                round(cast.rect[src][1] + (v - cast.box[src][1]) / (cast.box[src][3] - cast.box[src][1]) * (cast.rect[src][3] - cast.rect[src][1]), 1)]
        L["who"] = {"rect": cast.rect, "full": False, "fine": True, "face": {src: at(src, *q) for src, q in faces.items()}}
        L["box"] = cast.box
        L["tone"] = eye.cut(0, body_end)[2] or [0.08, 0.85]
        if any(all(v) for v in cast.cuts.values()):
            notes.append("Both arms are cut off by the edge of the footage: the speaker fills the page from side to side. Filmed from further away, more of the circle and the page is seen")
    if seen:
        L["view"] = views(eye, body_end)

    sfx, way, tone, used = [], itertools.cycle(WAY), itertools.cycle(GROUND), None
    ding = lambda t, n, g: sfx.append({"t": round(max(0.0, t), 3), "name": n, "gain_db": g})
    for n, r in enumerate(rows):
        a, b, show = snap(r["a"]) if n else 0.0, r["b"], r["show"]
        g = r.get("ground")
        if not g:
            g = next(tone)
            for _ in range(6):
                later = rows[n + 1].get("ground") if n + 1 < len(rows) else None
                if g != used and g != later and not (g == "main" and show in RED):
                    break
                g = next(tone)
            if g == used or g == "main" and show in RED:
                g = next(x for x in ("night", "paper") if x != used)
        elif g == used:
            notes.append(f"Two pages in a row stand on '{g}' (page {n + 1}): the camera's move is hardly seen there")
        used = g
        m = r.get("move") or next(way)
        if not r.get("move") and not rtl:
            m = {"left": "right"}.get(m, m)
        p = {"t": a, "ground": g, "show": show}
        if n:
            p["move"] = m
        if show == "person":
            p["circle"] = True
        if show == "podium":
            p["items"] = r["items"]
        if blank and show in ("player", "frame") and not r.get("scene"):
            r["scene"] = "river"  # no footage: something worth filming plays there
        for key in ("asset", "label", "on_it", "scene"):
            if r.get(key):
                p[key] = r[key]
        cue = r.get("cue")
        if cue is None and show not in ("person", "player", "none", "picture", "podium"):
            big = [t for t, tone_ in zip(r["times"], [x[1] for q in r["type"] for x in q]) if tone_ == "big"]
            cue = big[0] if big else a + 0.5
        if cue is not None and show not in ("person", "none", "picture", "podium"):
            p["cue"] = round(max(cue, a + (0.45 if n else 0.25)), 3)
        if show in ("frame", *props3d.THINGS) and r.get("strike") is not None:
            p["strike"] = round(r["strike"], 3)
        if r["type"]:
            ts = [min(max(t - EARLY, a + (0.16 if n else 0.0)), b - 0.25) for t in r["times"]]
            if n == 0:
                ts[0] = -0.3  # the first picture already has a word
            for i in range(1, len(ts)):  # never two words at once: the eye follows them one by one
                ts[i] = max(ts[i], min(ts[i - 1] + 0.05, b - 0.2))
            made = set_type(r["type"], ts, F, S, g, show == "none", n)
            L["words"] += made
            key = max((q for q in made if q["tone"] in ("big", "hot")), key=lambda q: q["size"], default=made[0])["text"]
            ghost = r.get("ghost", key if n else "")
        else:
            ghost = r.get("ghost", "")
        if ghost:
            p["ghost"], p["ghost_at"] = ghost.strip(D.PUNCT) or ghost, "top" if n % 3 == 1 else "low"
        if show == "podium":
            _pillars(L, r, n, S, F, b)
        L["pages"].append(p)
        if n:
            ding(a + 0.24, "soft_air", -17)
        for q in _sounds(show, p, a, b, g):
            ding(*q)

    if cta:
        a = snap(body_end)
        g, sign = "main" if used != "main" and not files.get("logo") else TURN[used], "disc" if files.get("logo") else None
        if sign and (own := M.own_ground(project.path(files["logo"]["file"]))):  # a sign that fills its picture: on a page of its own colour it stands free, elsewhere it is a tile
            bare = used != "main" and max(abs(int(own[k:k + 2], 16) - int(pal["main"][k:k + 2], 16)) for k in (1, 3, 5)) < 26
            g, sign = ("main", "bare") if bare else (g, "tile")
        L["pages"].append(offer(cta, brief, F, S, a, end, g, sign, rtl, len(L["pages"]), L["words"], ding))
        L["pages"][-1]["move"] = "left" if rtl else "right"
        ding(a + 0.24, "soft_air", -15)
        ding(a + 0.30, "boom", -13)
    tl["layers"].append(L)
    if music:
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    for p, q in zip(L["pages"], [*L["pages"][1:], None]):
        n = L["pages"].index(p)
        notes.append(f"{p['t']:5.1f}s {p['ground']} / {p['show']}: " + (" ".join(w["text"] for w in L["words"] if w["page"] == n) or "no words"))
    short = [i + 1 for i, (p, q) in enumerate(zip(L["pages"], L["pages"][1:])) if q["t"] - p["t"] < 0.95]
    if short:
        notes.append(f"Seen for less than a second: page {', '.join(map(str, short))}. Two short pages read better as one")
    if not brief.get("scenes") and words:
        notes.append("The pages were chosen from the words alone. For a film to send, name them in the brief: scenes, with what each page shows")
    for key in ("place", "badge", "name", "chat", "footer", "products"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: give it a page in scenes")
    return tl, notes


def views(eye, end):
    """{source: the square of the footage that the player and the frame show}, with the face a little over its middle."""
    out, heads = {}, eye.faces(0, end)
    for s, _, _ in eye.parts(0, end):
        src, i = s["source"], eye.an[s["source"]]["info"]
        if src in out:
            continue
        W, H = i["width"], i["height"]
        hd = np.median(np.array(heads[src]), 0) if heads.get(src) else None
        n = min(W, H) if hd is None else min(W, H, max(0.55 * min(W, H), 2.9 * (hd[3] - hd[1]) * H))
        cx, cy = ((hd[0] + hd[2]) / 2 * W, (hd[1] + hd[3]) / 2 * H + 0.12 * n) if hd is not None else (W / 2, H / 2)
        x, y = min(max(0, cx - n / 2), W - n), min(max(0, cy - n / 2), H - n)
        out[src] = [round(float(v), 4) for v in (x / W, y / H, (x + n) / W, (y + n) / H)]
    return out


def _pillars(L, r, n, S, F, b):
    """The words on the pillars."""
    items = r["items"][:3]
    x, _, m = M.spots(S)["stand"]
    m = min(2 * S["hw"], 1.25 * m) if not S["wide"] else m * 1.05
    for i, q in enumerate(items):
        if not q.get("text"):
            continue
        slot = M.slot(i, len(items), L["rtl"])
        c = cached(q["text"], F["display"], 100, None, "center").bounds
        size = min(64.0, 100 * 0.225 * m / (c[2] - c[0]))
        tone = "white" if slot == 1 and L["colors"]["on"] == "#ffffff" and r.get("ground") != "main" else "steel"
        L["words"].append({"text": q["text"], "page": n, "font": F["display"], "size": round(size, 1), "x": round(x + 0.84 * (slot - 1) / props3d.HALF * m / 2 * (0.97 if slot != 1 else 1), 1),
                           "y": round(S["hh"] - (0.262 if slot != 1 else 0.30) * m, 1), "t": round(min(max(q["t"] + 0.32, r["a"] + 0.7), b - 0.3), 3), "tone": tone})


def _sounds(show, p, a, b, g):
    """[(second, sound, dB)] of what happens on a page."""
    cue = p.get("cue")
    out = {"player": [(cue, "tv_off", -10)], "frame": [(cue, "swing_in", -14)], "clapper": [(cue and cue + 0.16, "clack", -8)], "heart": [(cue, "heartbeat", -6)], "bulb": [(cue, "mouse", -10), (cue and cue + 0.1, "shimmer", -21)],
           "scale": [(cue and cue + 0.1, "chain", -17)], "tag": [(cue and cue + 0.3, "swish", -14)], "hook": [(cue, "ping", -16)], "eye": [(cue, "swish", -17)], "coins": [(cue and cue + 0.3, "ding", -16)], "lock": [(cue, "snap", -12)],
           "target": [(cue and cue + 0.13, "impact", -13)], "rocket": [(cue, "fly_through", -12)], "pin": [(a + 0.55, "ball", -11)], "chat": [(cue, "pop", -11)], "star": [(cue, "shimmer", -19)], "chart": [(cue and cue + 0.1, "letters", -17)],
           "lens": [(a + 0.35, "focus", -13)], "camera": [(a + 0.35, "focus", -14)], "gift": [(cue, "pop", -12)], "magnet": [(cue, "snap", -14)], "megaphone": [(cue, "ping", -16)], "laptop": [(a + 0.2, "swing_in", -18)],
           "phone": [(cue, "ping", -16)], "bag": [(cue, "pop", -14)], "play": [(cue, "mouse", -9)], "clock": [(cue, "tick", -12), (cue and cue + 0.5, "tick", -12)], "mic": [(cue, "pop", -16)]}.get(show, [])
    if p.get("strike") is not None:
        out = [*out, (p["strike"] + 0.1, "draw_line", -12)]
    if show == "podium":
        out = [(a + 0.45, "boom", -14), *((q["t"] + 0.30, "ball", -11) for q in p.get("items", []))]
    if show == "person" and g == "main" and a:
        out = [(a + 0.3, "boom", -15)]
    return [q for q in out if q[0] is not None and q[0] < b + 0.2]


def offer(cta, brief, F, S, a, end, ground, logo, rtl, n, words, ding):
    """The last page: whose film this is, what to do and how to reach them."""
    hh, wide = S["hh"], S["wide"]
    title = (cta.get("headline") or brief.get("brand") or "").replace("|", "\n").strip()
    rows = [[(w, "big") for w in q.split()] for q in title.split("\n") if q.strip()]
    if cta.get("price"):
        rows.append([(w, "big") for w in str(cta["price"]).split()])
    if cta.get("note"):
        rows.append([(w, "thin") for w in cta["note"].replace("|", " ").split()])
    p = {"t": a, "ground": ground, "show": "end"}
    R = {"disc": 150, "tile": 170, "bare": 225}[logo] * (1 if not wide else 0.83) if logo else 0
    pill = 150 if cta.get("handle") else 0
    F2 = {**S, "hh": S["hh"]}
    times = [a + 0.50 + 0.10 * i for i in range(sum(map(len, rows)))]
    made = set_type(rows, times, F, F2, ground, True, n) if rows else []
    if made:
        boxes = [M.word_box(q) for q in made]
        top, foot = min(q[1] for q in boxes), max(q[3] for q in boxes)
        room = 1.62 * hh - (2 * R + 60 if R else 0) - (pill + 80 if pill else 0)
        k = min(1.0, room / (foot - top))
        mid = (top + foot) / 2
        for q in made:
            q.update(size=round(q["size"] * k, 1), x=round(q["x"] * k, 1), y=round((q["y"] - mid) * k, 1))
        tall = (foot - top) * k
    else:
        tall = 0
    total = tall + (2 * R + 60 if R else 0) + (pill + 80 if pill else 0)
    y = -total / 2 - 0.03 * hh
    if R:
        p["mark"] = {"asset": "logo", "as": logo, "x": 0, "y": round(y + R, 1), "r": R, "t": round(a + 0.30, 3)}
        ding(a + 0.36, "pop", -13)
        y += 2 * R + 60
    for q in made:
        q["y"] = round(q["y"] + y + tall / 2, 1)
    y += tall + 80
    if pill:
        text = cta["handle"].replace("|", " ").strip()
        c = cached(text, F["display"], 100, None, "center").bounds
        size = min(56.0, 100 * (min(900, 1.7 * S["hw"]) - 230) / (c[2] - c[0]))
        w = (c[2] - c[0]) * size / 100
        whole, side = w + 220, 1 if rtl else -1
        t = round(min(a + 1.05, end - 1.0), 3)
        p["pill"] = {"t": t, "x": 0, "y": round(y + pill / 2, 1), "w": round(whole, 1), "h": pill, "icon": cta.get("icon", "chat"), "icon_x": round(side * (whole / 2 - 82), 1)}
        made.append({"text": text, "page": n, "font": F["display"], "size": round(size, 1), "x": round(-side * 46, 1), "y": round(y + pill / 2, 1), "t": round(t + 0.15, 3), "tone": "pill"})
        ding(t + 0.1, "pop", -12)
    late = max((q["t"] for q in made), default=a) - (end - 1.0)
    if late > 0:
        k = max(0.2, (end - 1.0 - a) / max(0.1, late + end - 1.0 - a))
        for q in [*made, *(p[x] for x in ("mark", "pill") if x in p)]:
            q["t"] = round(a + (q["t"] - a) * k, 3)
    words += made
    return p
