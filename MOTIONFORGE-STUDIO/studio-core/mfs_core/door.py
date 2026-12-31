"""Style 36, "two worlds": a voice alone. The trouble is told in a world of grey paper; then the letters of one word tear out, and the camera flies through them into the brand's own world, solid and full of light.
Drawn by Blender with the tool of the skill (door/). The speech, the pictures and the music are handed over as for style 29 (see reel.py).
In the brief:
  colors  "#main,#light": the colour of the other world
  brand   shown under the logo, in place of a last line that only says it
  door    {"word": "the word that opens", "objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false}
"""
import json

import cv2
import numpy as np

from . import neon, paths, reel
from .errors import StudioError
from .reel import PUNCT

NAME = FOLDER = "door"
LIBRARY = {"file": "future-house-pulse", "drop": 15.83}
VIOLET = "#7b3aec"
TURN = "هسه هسة الان اليوم بس لكن يعيش تعيش عاش يرجع ترجع رجع رجعت نرجع يصحى صحى يصير تصير صار صارت يتغير تتغير تغير تغيرت جديد جديده الحل حل ويانا معنا وياي لحد حتى افتح انفتح يفتح now but until alive back new with changed solution today open"
# what a line speaks of -> the thing that stands for it: whole words, without the article and the "and"
MEANS = {
    "phone": "فيديو الفيديوهات ريل ريلز تلفون موبايل هاتف تطبيق شاشه تيك انستا حساب حسابك صفحه صفحتك phone app video reel account",
    "camera": "كاميرا تصوير صوره صور عدسه camera photo shoot",
    "film": "مونتاج يقص قص منتاج مونتير editing edit cut",
    "clip": "خام مقطع مقاطع كلب كليبات raw clip clips footage",
    "shop": "محل محلك دكان متجر سوق مطعم فرع معرض shop store restaurant",
    "tooth": "سن سنك سني اسنان اسنانك ضرس طبيب دكتور دكتوره عياده ابتسامه tooth teeth dentist smile",
    "dish": "اكل طعام وجبه وجبات جوع جوعان عشا غدا طبخ food meal dinner hungry",
    "cup": "قهوه كوفي شاي كهوه coffee tea",
    "car": "سياره توصيل نوصل يوصل وصل طريق سواق car delivery drive",
    "bag": "شراء تشتري اشتري تسوق حقيبه منتج منتجك منتجات بضاعه product shopping bag",
    "cart": "سله طلب طلبات طلبيه اوردر مبيعات تبيع بيع order orders sales sell cart",
    "house": "بيت بيتك عقار شقه منزل سكن house home",
    "shirt": "ملابس قميص تيشيرت ازياء موديل clothes fashion shirt",
    "clock": "وقت ساعه ثانيه ثواني دقيقه انتظار تنتظر ناطر متاخر time wait second minute late",
    "calendar": "موعد مواعيد حجز احجز يوم شهر اسبوع سنه appointment booking month week",
    "coin": "فلوس سعر غالي رخيص دينار ربح خساره تكلفه ميزانيه money price cost expensive cheap",
    "chart": "نمو يكبر زياده نجاح ارباح نتائج متابعين growth results followers",
    "heart": "حب يحب تحب عشق قلب love heart",
    "chat": "رساله رسائل تعليق رد تعليقات يسال حجي كلام message comment reply talk",
    "bulb": "فكره افكار حل ابداع idea creative",
    "screen": "موقع لابتوب كمبيوتر برنامج تصميم website laptop computer design",
    "megaphone": "اعلان اعلانات تسويق ترويج دعايه ad ads marketing",
    "box": "علبه هديه صندوق شحنه مفاجاه gift box surprise",
    "lock": "امان مقفول سر محمي secure secret locked",
    "star": "افضل احسن مميز جوده الاول best quality star",
}
# what happens to it, by the word it happens on
HAPPENS = {
    "crossed": "مو مش ليس لا ماكو بدون ممنوع غلط not no never without wrong",
    "falls": "مات يموت ميت وقع يوكع طاح فشل يفشل انتهى خسر ضاع نايم وقف died dead fails failed fell lost over",
    "shrinks": "قليل يقل قلت نزل ينزل ضعيف صغير يصغر less drops small weak fewer",
    "leaves": "راح يروح يترك يهرب طار يطير مشى يطلع leaves left gone runs away",
    "shakes": "خوف تعبان مشكله زحمه ضغط صعب تعب problem hard tired stress",
}


def _set(text):
    return {neon.plain(q) for q in text.split()} | {neon.plain(q).removeprefix("ال") for q in text.split()}


TURN, MEANS, HAPPENS = _set(TURN), {k: _set(v) for k, v in MEANS.items()}, {k: _set(v) for k, v in HAPPENS.items()}


def bare(word):
    w = neon.plain(word)
    got = {w, *(w.removeprefix(q) for q in ("ال", "و", "وال", "بال", "ب", "لل", "ف"))}
    return (got | {q.removesuffix("ك") for q in got if len(q) > 4}) - {""}


def find(line, table):
    """(name, index of the word) of the first thing the line speaks of, or (None, None)."""
    return next(((k, i) for i, w in enumerate(line) for k, v in table.items() if bare(w[0]) & v), (None, None))


def opens(said, word=None):
    """(line, index) of the word that is the door: the one that was asked for, else a word that says something changes, near the middle, else the last word of the line that ends there."""
    all_ = [(n, i, w) for n, q in enumerate(said) for i, w in enumerate(q)]
    if word:
        got = next(((n, i) for n, i, w in all_ if neon.plain(w[0]) == neon.plain(word)), None)
        if got is None:
            raise StudioError(f'The word "{word}" is not in the speech')
        return got
    begin, end = all_[0][2][1], all_[-1][2][2]
    fits = [(n, i, w) for n, i, w in all_ if w[1] - begin >= 1.6 and end - w[2] >= 1.2 and (n, i) != (0, 0)]
    if not fits:
        raise StudioError("This style needs a speech with two halves, a before and an after, of at least two seconds each")
    aim = begin + .55 * (end - begin)
    turn = [q for q in fits if bare(q[2][0]) & TURN and .25 < (q[2][1] - begin) / (end - begin) < .85]
    last = [q for q in fits if q[1] == len(said[q[0]]) - 1]
    n, i, _ = min(turn or last or fits, key=lambda q: abs(q[2][1] - aim))
    return n, i


def halves(words, most=3):
    """The words of a picture in rows: as many as there are, up to three, of nearly the same width."""
    texts = [w[0].strip(PUNCT) for w in words]
    n = min(most, len(texts), max(1, -(-len(" ".join(texts)) // 12)))
    if n == 1:
        return [" ".join(texts)]
    best = None
    cuts = [(a,) for a in range(1, len(texts))] if n == 2 else [(a, b) for a in range(1, len(texts)) for b in range(a + 1, len(texts))]
    for c in cuts:
        rows = [" ".join(texts[a:b]) for a, b in zip((0, *c), (*c, len(texts)))]
        if best is None or max(map(len, rows)) < max(map(len, best)):
            best = rows
    return best


def parts(lines, least=.9):
    """The lines as pictures: one that is over too soon goes with its neighbour, a long one is halved at its longest rest."""
    out = []
    for q in lines:
        if out and (q[0][1] - out[-1][0][1] < least) and len(out[-1]) + len(q) <= 6:
            out[-1] = out[-1] + q
        elif len(q) > 6:
            k = max(range(2, len(q) - 1), key=lambda i: q[i][1] - q[i - 1][2] - abs(i - len(q) / 2) * .08)
            out += [q[:k], q[k:]]
        else:
            out.append(list(q))
    return out


def draft(said, brief, photos, logo=None, music=None):
    """A first film.json: the door, a thing and what happens to it for every line before, a thing for every line after, the brand. Made to be gone through."""
    way = brief.get(brief.get("style")) or brief.get(NAME) or {}
    n, i = opens(said, way.get("word"))
    asked = [(neon.plain(q["say"]), q["photo"]) for q in way.get("objects", []) if q.get("say") and q.get("photo") in photos]
    own = lambda q: next((f"photo:{f}" for s, f in asked if any(s in neon.plain(w[0]) for w in q)), None)  # noqa: E731
    before, above, after = [*said[:n]], said[n][:i], [*([said[n][i + 1:]] if said[n][i + 1:] else []), *said[n + 1:]]
    if len(above) > 5:
        before, above = [*before, above[:-3]], above[-3:]
    if not before:  # the only line before the door is the one it stands in
        before, above = [above], []
    used, paper = [], []
    order = [k for k in ("phone", "clock", "chat", "coin", "shop", "box") if k in MEANS]
    for j, q in enumerate(parts(before)):
        what, at = next((r for k, v in HAPPENS.items() if (r := find(q, {k: v}))[0]), (None, None))  # a "no" goes before all
        thing = own(q) or find(q, MEANS)[0]
        if thing == "film":
            does, on = "cut", next(w for w in q if bare(w[0]) & MEANS["film"])
        else:
            thing = thing or next((k for k in order if k not in used), "clock")
            if what is None and thing == "clip":
                what = "pile"
            does = what or ("falls" if not j else ("stands", "pile")[j % 2])
            on = q[at] if at is not None else q[-1]
        used.append(thing)
        p = {"thing": thing, "does": does, "on": on[0].strip(PUNCT), "rows": halves(q)}
        if does == "falls" and at and len(q) <= 5:  # the word on which it falls stands large by itself
            p["rows"] = [" ".join(w[0].strip(PUNCT) for w in r) for r in (q[:at], q[at:at + 1], q[at + 1:]) if r]
        paper.append(p)
    mark, name = None, str(brief.get("brand") or brief.get("name") or "").strip()
    last = after.pop() if len(after) > 1 and (logo is not None or name) else None
    after = parts(after)
    if logo is not None or name:
        q = last
        rows = halves(q, 2) if q else []
        if q and name and len(q) <= 2:
            rows = [{"text": name, "for": " ".join(w[0].strip(PUNCT) for w in q)}]
        mark = {"rows": rows}
    world = []
    for q in after:
        k = own(q) or find(q, MEANS)[0]
        k = {"film": "clapper", "clip": "clapper"}.get(k, k) or next((f"photo:{p}" for p in photos if f"photo:{p}" not in used), None) or next((u for u in used if u not in ("film", "clip", *[w["thing"] for w in world])), "star")
        used.append(k)
        world.append({"thing": k, "rows": halves(q)})
    world = world or [{"thing": next((u for u in used if u not in ("film", "clip")), "phone"), "rows": []}]
    around = [u for u in dict.fromkeys(used) if u not in ("film", "clip", world[0]["thing"])]
    around = [*around, *(k for k in ("star", "heart", "chat", "chart") if k not in around and k != world[0]["thing"])][:3]
    got = reel.HEX.findall(str(brief.get("colors") or ""))
    film = {"colors": {"main": neon.colour(brief) if got else VIOLET, **({"light": got[1]} if len(got) > 1 else {})},
            "paper": paper, "above": halves(above, 2) if above else [], "door": said[n][i][0].strip(PUNCT), "world": world, "around": around, "mark": mark, "music": music}
    one = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    rows = ",\n".join(f'  "{k}": ' + ("[\n    " + ",\n    ".join(map(one, v)) + "\n  ]" if k in ("paper", "world") else one(v)) for k, v in film.items() if v is not None)
    return "{\n" + rows + "\n}\n"


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the pictures and, if there is none yet, a draft into <project>/door. Returns (folder, notes)."""
    brief = p.data["brief"]
    if (brief.get("aspect") or "9:16") != "9:16":
        raise StudioError("Style 36 (door) is made for a tall film, 9:16. For another shape choose another style")
    out = p.path(FOLDER)

    def make(said, brief, photos, logo=None):
        library = (out / "music.wav").exists() and "music" not in p.data["assets"]
        return draft(said, brief, photos, logo, LIBRARY if library else None)
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, make, lambda tl, out: [] if p.blank else ["The speaker is heard and not seen: this style has no place for footage"], "film.json")
    if "music" not in p.data["assets"] and (out / "music.wav").exists():  # the library's instead: it opens on the word
        (out / "music.wav").unlink()
        notes = [m for m in notes if "Synthesised" not in m]
        if m := json.loads((out / "film.json").read_text(encoding="utf-8")).get("music"):
            notes.append(f"Music from the library: {m['file']}, muffled until the door opens")
    return out, notes


def picture(p, analyses, width):
    """The style's picture: the paper world on the left, the other one through the door. It stays as it is; its words are drawn by Blender."""
    from .menu import fit
    return fit(np.ascontiguousarray(cv2.imread(str(paths.STYLES / f"{NAME}.jpg"))[..., ::-1]), width)
