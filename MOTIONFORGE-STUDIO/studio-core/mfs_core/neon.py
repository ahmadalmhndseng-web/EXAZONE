"""Style 33, "the neon studio": a studio in the colour of the brand with the light of a window on its wall, words that come on like a lamp, capsules of glass
and neon, glass things near the lens, and cuts that hide in a moment out of focus. Drawn by the neon tool of the skill.

The speech, the pictures, the music and the speaker with the mask are handed over as for style 32 (see room.py).
In the brief:
  colors  "#main": the colour of the studio, the glass and the glow
  neon    {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false, "size": 2160}
The speaker stays as filmed, in the room they were filmed in, with light of the colour on it; the studio is for a voice alone and for shots between.
"""
import json
import re

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import paths, reel, room
from .reel import PUNCT, contrast, shade

NAME = FOLDER = "neon"
MAIN, DARK = "#7b3aec", "#0b0712"
PROPS = ("star", "play", "plus", "ring", "heart")
ICONS = {  # what is said, and the icon it gets
    "video": "فيديو فديو مونتاج ريلز مقاطع video", "motion": "موشن كرافيك حركة animation motion", "camera": "كاميرا تصوير صور صورة photo camera",
    "megaphone": "ترويج اعلان اعلانات حملة تسويق ads marketing", "content": "محتوى سكربت كتابة نصوص content", "gift": "هدية هدايا مجانا عرض عروض gift free",
    "clock": "وقت ساعة ساعات دوام سرعة سريع time", "pin": "موقع عنوان مكان فرع map", "phone": "تطبيق موبايل تلفون هاتف app phone", "bag": "تسوق منتجات منتج ملابس shop bag",
    "truck": "توصيل شحن delivery", "heart": "حب عناية راحة care", "check": "ضمان جودة نظافة تنظيف مضمون quality", "money": "سعر اسعار خصم فلوس توفير price", "book": "كتاب كتب دورة دروس تعليم book",
    "bolt": "طاقة قوة كهرباء power", "people": "ناس فريق عملاء زبائن شركات team", "tooth": "اسنان ضرس حشو قلع تبييض tooth", "shop": "محل محلات متجر مطعم store", "chat": "رسائل تواصل دعم chat"}
CALL = ("راسل", "تواصل", "اتصل", "كلمنا", "احجز", "اطلب", "message", "call", "book now", "order")
LIBRARY = ("dark-electro-fashion", 16.0)


def plain(word):
    """Without the marks and with one form for the letters that are written in several ways."""
    w = re.sub("[\u064b-\u065f\u0640]", "", word.strip(PUNCT)).lower()
    return re.sub("[أإآ]", "ا", w).replace("ة", "ه").replace("ى", "ي")


def icon(label):
    words = [plain(q) for q in label.split()]
    words += [q[2:] for q in words if q.startswith("ال")]
    return next((k for k, v in ICONS.items() if any(plain(q) in words for q in v.split())), "star")


def colour(brief):
    """The first colour of the brand, strong enough to light a room, or this style's violet."""
    got = reel.HEX.findall(str(brief.get("colors") or ""))
    if not got:
        return MAIN
    c = next(c for k in range(0, 100, 4) if contrast(c := shade(got[0], k / 100), DARK) >= 2.6 or k > 90)
    return next(q for k in range(0, 100, 4) if contrast(q := shade(c, -k / 100), "#ffffff") >= 2.4 or k > 90)  # white words are read on it


def items(line):
    """The things a line counts up, as [(label, second)], or [] if it is no list: "بالمحتوى والتصوير والترويج", or parts between commas."""
    parts = [[]]
    for w in line:
        s = w[0].strip(PUNCT)
        if parts[-1] and (len(s) > 4 and s.startswith(("وال", "وبال")) or s == "و"):
            parts.append([])
        if s != "و":
            parts[-1].append(w)
        if w[0].rstrip()[-1:] in ",،":
            parts.append([])
    parts = [q for q in parts if q]
    if not 3 <= len(parts) <= 4 or any(len(q) > 3 for q in parts[1:]):
        return []
    parts[0] = parts[0][-1:] if len(parts[0]) > 2 or parts[0][-1][0].startswith(("ال", "بال")) else parts[0]  # the words before it are said over the list
    out = []
    for q in parts[-3:]:
        first = q[0][0].strip(PUNCT)
        first = re.sub("^و?ب?(?=ال)", "", first) if first.startswith(("وال", "وبال", "بال")) else first
        out.append((" ".join([first, *(w[0].strip(PUNCT) for w in q[1:])]), round(q[0][1], 3)))
    return out


def above(grid, step, a, b):
    """How much of the picture is free over the person between two seconds, 0 to 1."""
    cols, rows = room.GRID
    seen = grid[int(a / step):int(b / step) + 1] or grid[-1:]
    return min((next((r for r in range(rows) if "1" in g[r * cols:(r + 1) * cols]), rows) for g in seen), default=rows) / rows


def scenes(said, plans, space=None):
    """What each line becomes: [{"kind", "cut", "wall"}, ..]. space: how much is free over the speaker in each line, None without one."""
    out, last = [], 0
    for i, (line, s) in enumerate(zip(said, plans)):
        got = items(line)
        kind = "neon" if got else "glass" if not i else "say"
        need = .1 + ((len(got) * 176) / 1920 if got else .17)
        wall = space is None or space[i] < need and bool(i) and not (out and out[-1]["wall"])  # never two lines in a row without the speaker
        cut = not i or wall != out[-1]["wall"] or line[0][1] - last > (1.2 if i == len(said) - 1 else 2.2)
        last = line[0][1] if cut else last
        out.append({"kind": kind, "cut": cut, "wall": wall, "items": got, "call": next((c for w in line for c in CALL if plain(c) in plain(w[0])), None)})
    return out


def draft(said, brief, photos, logo=None, space=None):
    """A first reel.js: the shots, the words, the lists and the last call. Made to be gone through.
    logo: the colour of its own ground, or "" when it is cut out."""
    plans, N, q = reel.plan(said, brief, photos), len(said), lambda v: json.dumps(v, ensure_ascii=False)
    kinds, speaker = scenes(said, plans, space), space is not None
    out = ["// The first draft, made by the studio. Now make each scene mean its line: which word is lit, which three things hang as neon, what stands on the wall. See GUIDE.md, step 4.",
           f"const END=lineEnd({N})+{'1.3' if logo is None else '2.6'};"]
    n_shot = 0
    for i, (line, s, k) in enumerate(zip(said, plans, kinds)):
        n, key, side = i + 1, s["big"][0].strip(PUNCT), (1, -1)[i % 2]
        a, on = 0 if not i else f"L[{n}]-.12", room._on(n, line, s["big"])
        end = next((f"L[{j + 1}]-.12" for j in range(i + 1, N) if kinds[j]["cut"]), "END")
        out += ["", f"// {n}  {' '.join(w[0] for w in line)}"]
        if k["cut"]:
            near = n_shot % 2
            cam = f"[[{a},0,{-30 if k['wall'] else 0},{1.16 if near else 1.12}],[{a}+1.4,0,0,{1.2 if near and not k['wall'] else 1.02}]]"
            out.append(f"shot({a},{{cam:{cam}{',wall:1' if speaker and k['wall'] else ''}{',leak:1' if n_shot == 1 else ''}}});")
            kind = PROPS[(n_shot * 2) % 3]
            out.append(f"prop({q(kind)},{{t:{a if n_shot else '.9'},x:W*{.9 if side > 0 else .1},y:H*{.36 if not k['wall'] else .2},w:300}});prop({q(PROPS[(n_shot * 2 + 1) % 3])},{{t:{a if n_shot else '.9'},x:W*{.06 if side > 0 else .94},y:H*{.9 if k['wall'] else .03},w:{540 if k['wall'] else 400},front:1,turn:-1}});")  # never low over a speaker: the hands are there
            n_shot += 1
        photo = k["wall"] and s["photo"]
        until = f",out:{end}" if n < N and kinds[i + 1]["cut"] else ""
        if photo:
            out.append(f"prop({q(photo)},{{t:{on}-.1,off:{end},x:CX,y:H*.6,w:640}});")
        y = f"H*{.24 if photo or not k['wall'] else .42}"
        if k["kind"] == "neon":
            lead = [w for w in line if w[1] < k["items"][0][1] - .01]
            if lead:
                out.append(f"say([{','.join(f'[{q(w[0].strip(PUNCT))},{w[1]}]' for w in lead)}],{{y:{y}-{88 * len(k['items']) + 60}{until or f',out:lineEnd({n})+.5'}}});")
            out.append(f"neon([{','.join(f'[{q(w)},{t},{q(icon(w))}]' for w, t in k['items'])}],{{y:{y}{until or f',out:lineEnd({n})+.5'}}});")
        elif k["kind"] == "glass" and len(line) > 1 and s["big"] is line[0]:
            rest = ",".join(f"[{q(w[0].strip(PUNCT))},{w[1]}]" for w in line[1:])
            out.append(f"glass({q(key)},{on},{{y:{y}-90,out:lineEnd({n})+.3}});say([{rest}],{{y:{y}+60,out:lineEnd({n})+.3}});")
        elif n == N and N > 1:
            out.append(f"say({n},{{key:{q(key)},y:{y},big:128,out:{'END+1' if logo is None else f'lineEnd({n})+.45'}}});" + (f"icon({q('chat')},{on}+.2,{{y:{y}+230,out:{'END+1' if logo is None else f'lineEnd({n})+.45'}}});" if k["call"] else ""))
        else:
            out.append(f"say({n},{{key:{q(key)},y:{y}{until}}});")
    if logo is not None:
        out += ["", "// the brand", f"shot(lineEnd({N})+.45,{{wall:1,cam:[[lineEnd({N})+.45,0,0,1.12],[END,0,0,1.02]]}});logo(lineEnd({N})+.55,{{ground:{q(logo)}}});"]
    return "\n".join([*out, "start(END);", ""])


def cues(said, kinds, logo):
    """The first sounds out of the library, each on its moment: [[name, second, dB], ..]."""
    out, cuts = [["chime-up", round(said[0][0][1] + .1, 2), -21]], 0
    for i, (line, k) in enumerate(zip(said, kinds)):
        t = line[0][1] - .12
        if k["cut"] and i:
            cuts += 1
            out += [["whoosh-hit" if cuts == 1 else "whoosh-fast", round(t, 2), -17 if cuts == 1 else -19]] + ([["riser", round(t - .05, 2), -25]] if cuts == 1 and t > 1.6 else [])
        out += [["pop-up", round(s + .06, 2), -20] for _, s in k["items"]]
    end = said[-1][-1]
    out.append(["hit", round(end[1] + .1, 2), -17])
    if kinds[-1]["call"]:
        out.append(["ding", round(end[1] + .3, 2), -22])
    if logo:
        out.append(["whoosh-fast", round(end[2] + .45, 2), -19])
    return out


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the speaker, the pictures, music, sounds and, if there is none yet, a draft into <project>/neon. Returns (folder, notes)."""
    brief = p.data["brief"]
    way, space, made = brief.get(NAME) or {}, [], {}

    def before(tl, out):
        if not (out / "settings.js").exists():
            (out / "settings.js").write_text("window.SIZE={W:1080,H:1920};\nwindow.COLORS=" + json.dumps({"main": colour(brief)}) + ";\n", encoding="utf-8")
        if p.blank:
            (out / "speaker.js").write_text("window.SPEAKER=null;\n", encoding="utf-8")
            return []
        notes = room._speaker(p, tl, out, say, int(way.get("size", 1080)), way.get("mask") == "quick")
        s = json.loads((out / "speaker.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip(" ;\n"))
        space.append((s["grid"], s["step"]))
        return notes

    def make(said, brief, photos, logo=None):
        free = [above(*space[0], q[0][1], q[-1][2]) for q in said] if space else None
        made["kinds"], made["logo"] = scenes(said, reel.plan(said, brief, photos), free), logo is not None
        return draft(said, brief, photos, logo, free)
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, make, before)
    said = json.loads((out / "said.json").read_text(encoding="utf-8"))
    if made and not (out / "sounds.json").exists():
        (out / "sounds.json").write_text(json.dumps(cues(said["lines"], made["kinds"], made["logo"]), ensure_ascii=False), encoding="utf-8")
    if (out / "music.wav").exists() and "music" not in p.data["assets"] and not (out / "music.json").exists():
        end, (track, start) = said["seconds"], LIBRARY
        keys = [[0, 0]]
        if len(said["lines"]) > 3:  # it steps back for the promise, the sentence before the last
            a, b = said["lines"][-2][0][1], said["lines"][-1][0][1]
            keys += [[round(a - .15, 2), 0], [round(a + .15, 2), -9], [round(b - .15, 2), -9], [round(b + .1, 2), 0]]
        if end > 40:
            track, start = "minimal-focused-pulse", 0
        (out / "music.json").write_text(json.dumps({"parts": [{"file": track, "from": start, "at": 0, "to": round(end + 4, 2)}], "duck": .6, "level": -31, "keys": keys}), encoding="utf-8")
        notes = [m for m in notes if "Synthesised" not in m] + [f"Music from the library: {track}"]
    return out, notes


def picture(p, analyses, width):
    """The style's picture in the brand's colour, with this film's own first words in it."""
    from .menu import fit
    px = cv2.imread(str(paths.STYLES / f"{NAME}.jpg"))[..., ::-1].copy()
    h, w = px.shape[:2]
    words = [[q["w"], q["s"], q["e"]] for a in analyses for q in a["speech"]["words"]]
    head = [q.strip() for q in re.split(r"[|\n]", str(p.data["brief"].get("headline") or "")) if q.strip()]
    if head:
        small, big = " ".join(head[:-1]), head[-1]
    elif words:
        s = reel.plan(reel.lines(words)[:1], {}, [])[0]
        small, big = " ".join(x[0] for x in s["before"]), s["big"][0].strip(PUNCT)
    else:
        return fit(px, width)
    px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    for text, size, y, font in ((small, 74, 250, "cairo:700"), (big, 170, 400, "cairo:900")):
        if text:
            k = min(1.0, w * .84 / (len(text) * size * .5))
            draw_text(s.getCanvas(), {"text": text, "font": font, "size": size * k, "x": w / 2, "y": y, "color": "#ffffff", "anim_in": "none", "anim_out": "none"}, 1, 9)
    s.flushAndSubmit()
    return fit(px[..., :3], width)
