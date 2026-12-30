"""Style 35, "the rope": a voice alone, one large word at a time, and one rope that holds the film together. It is tied at the beginning, opened, drawn into a sign,
ridden by a train, thrown across a "no" and tied again round the logo; between them statues and old portraits in black and white on the brand's one colour.
Drawn by the rope tool of the skill. The speech, the pictures and the music are handed over as for style 29 (see reel.py).
In the brief:
  colors  "#main": the ground of the film
  rope    {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false}
A recording with music of its own keeps it, and gets no other under it. The only effects are those of the ways from one scene into the next.
"""
import json
import re

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import neon, paths, reel
from .errors import StudioError
from .reel import PUNCT

NAME = FOLDER = "rope"
LIBRARY = ("brass-808-cinematic", 17.9)
SHORT = 1.0
# what a line speaks of, by the scene that shows it: whole words, without the article and the "and"
MEANS = {
    "no": "لا مو ماكو ممنوع خطأ غلط no never not stop",
    "crown": "ملك راعي القرار الراي راي افضل احسن الاول رقم فخر كرامه king best first leader proud",
    "house": "بيت بيتك منزل وطن سكن عقار شقه home house",
    "heart": "حب قلب قلبي عشق احبك تحب love heart",
    "up": "نجاح ارباح ربح نمو زياده مبيعات يكبر grow growth success sales profit",
    "question": "ليش لماذا شنو كيف شلون هل سؤال why what how question",
    "train": "طريق دربك درب سفر توصيل نوصل سرعه سريع امشي نمشي رحله قطار تابع التاخير go road travel fast delivery journey",
    "tunnel": "تاريخ ماضي ذكرى ذكريات تذكر زمان قديم سنين سنه سنوات بدايه بدايات history past memory memories years old",
    "wall": "كل كلكم كلهم الناس عالم شاشه جزء اعلان اعلانات فيديو everyone all world screen people part",
    "nest": "اب ابوي جد جدي اجداد اهل اهلك اهلي عائله اصل اصلنا جيل family father roots generation",
    "shadow": "ظل ليل خوف كبير اكبر اثر اثرك وقت هسه اليوم shadow fear night big bigger now today",
    "towers": "نبني بناء عدل اعدل معدل مايل نصلح تصليح شركه مشروع اساس build fix company project",
    "order": "انت روح شوف تعال ابدا اطلب احجز راسلنا تواصل اتصل جرب you go start call order try",
    "point": "محد احد واحد منكم يحتاج محتاج رايهم يقولون حجي nobody somebody anyone they",
}
DRAWN = ("crown", "house", "heart", "up", "question")
TURN = ("point", "train", "towers", "shadow", "tunnel", "crown", "wall", "nest")
IN = {"train": ("split", .3), "tunnel": ("circle", .24), "wall": ("zoom", .2), "towers": ("fall", .3), "order": ("whip", .24)}


def bare(word):
    """The word as it is looked up: without its marks, the "and" and the article."""
    w = neon.plain(word)
    return {w, w.removeprefix("ال"), w.removeprefix("و"), w.removeprefix("و").removeprefix("ال"), w.removeprefix("ب"), w.removeprefix("لل")} - {""}


KNOWN = {k: {neon.plain(q) for q in v.split()} | {neon.plain(q).removeprefix("ال") for q in v.split()} for k, v in MEANS.items()}


def means(line):
    """[(scene, index of the last word that asks for it), ..], the best one first. "no" only where the line begins with it."""
    got = []
    for k, v in KNOWN.items():
        at = [i for i, w in enumerate(line) if bare(w[0]) & v]
        if at and (k != "no" or at[0] == 0 and len(line) > 1 and len(line[0][0].strip(PUNCT)) <= 5):
            got.append((k, 0 if k == "no" else at[-1]))
    order = list(MEANS)
    return sorted(got, key=lambda q: (order.index(q[0]) if q[0] == "no" else 1, -q[1]))


def gather(said):
    """The scenes as [(line number, first word, index after the last word), ..]: a line for each; a line that is too long for one picture is halved at its longest rest."""
    out = []
    for n, line in enumerate(said, 1):
        long = line[-1][2] - line[0][1]
        if long > 4.2 and len(line) >= 4:
            k = max(range(2, len(line) - 1), key=lambda i: line[i][1] - line[i - 1][2] - abs(i - len(line) / 2) * .05)
            out += [(n, 0, k), (n, k, len(line))]
        else:
            out.append((n, 0, len(line)))
    return out


def scenes(said):
    """What each part of the speech becomes: [{"kind", "line", "a", "b", "on", "long"}, ..]. on: the index of the word on which it happens."""
    parts, out, used, turn = gather(said), [], [], 0
    for i, (n, a, b) in enumerate(parts):
        line, last = said[n - 1][a:b], i == len(parts) - 1
        until = said[parts[i + 1][0] - 1][parts[i + 1][1]][1] if not last else line[-1][2] + 1
        long = until - line[0][1]
        asks = [(k, at) for k, at in means(line) if k not in used[-3:]]
        if not i:
            kind, on = "knot", len(line) - 1
        elif last:
            kind, on = "tie", len(line) - 1
        elif asks and not (asks[0][0] in ("wall", "nest") and long < 1.8):
            kind, on = asks[0]
        else:
            free = [k for k in TURN if k not in used[-5:] and not (k in ("wall", "nest", "tunnel") and long < 1.8)] or ["crown"]
            kind, on = free[0], len(line) - 1
        if kind == "order" and len(line) == 1 or long < SHORT and kind not in ("knot", "tie", "no"):
            kind = "crown" if "crown" not in used[-1:] else "point"
        if kind == "point":  # the hands need the line to gather; its last word blows them away
            on = len(line) - 1
        used.append(kind)
        out.append({"kind": kind, "line": n, "a": a, "b": b, "on": a + on, "long": long})
    return out


def _w(n, line, i):
    word = line[i][0].strip(PUNCT)
    nth = [neon.plain(q[0]) for q in line[:i]].count(neon.plain(word))
    return f"w({n},{json.dumps(word, ensure_ascii=False)}" + (f",{nth})" if nth else ")")


def draft(said, brief, photos, logo=None):
    """A first reel.js: a scene for every line, its event on a word. Made to be gone through. logo: the colour of its own ground, "" when it is cut out."""
    q = lambda v: json.dumps(v, ensure_ascii=False)
    pics = {p["photo"]: n for n, p in enumerate(reel.plan(said, brief, photos), 1) if p["photo"]}
    N, got = len(said), scenes(said)
    out = ["// The first draft, made by the studio. Now make each scene mean its line: what happens, and on which word. See GUIDE.md, step 2.",
           f"const END=lineEnd({N})+{'1.6' if logo is None else '3.4'};"]
    for i, s in enumerate(got):
        n, a, b, line, kind = s["line"], s["a"], s["b"], said[s["line"] - 1], s["kind"]
        words = f"say({n})" if (a, b) == (0, len(line)) else f"say({n},{a},{b})"
        begins, on = f"L[{n}]" if not a else _w(n, line, a), _w(n, line, s["on"])
        by, lead = IN.get(kind, ("cut", .12))
        t = f"{begins}-{lead}" if i else "0"
        o = [f"by:{q(by)}"] if i and by != "cut" else []
        call = kind
        if kind == "no":
            o += [f"big:{q(line[a][0].strip(PUNCT))}", f"bigAt:{_w(n, line, a)}", f"words:say({n},{a + 1},{b})", f"on:{_w(n, line, b - 1)}+.3"]
        elif kind == "order" and s["b"] - a > 1:
            o += [f"words:say({n},{a},{b - 1})", f"echo:{q(line[b - 1][0].strip(PUNCT))}", f"on:{_w(n, line, b - 1)}"]
        elif kind in DRAWN:
            call = "draw"
            o += [f"shape:{q(kind)}", f"words:{words}", f"on:{on}"]
        else:
            o += [f"words:{words}", f"on:{on}"]
            if kind in ("wall", "tunnel") and pics:
                o.append(f"photos:{q(list(pics))}")
            if kind == "tie":
                o.append(f"echo:{q(' '.join(w[0].strip(PUNCT) for w in line[a:b][-3:]))}")
        out += ["", f"// {n}  {' '.join(w[0] for w in line[a:b])}", f"{call}({t},{{{','.join(o)}}});"]
    if logo is not None:
        out += ["", "// the rope closes round the brand", f"logo(lineEnd({N})+.55,{{ground:{q(logo)}}});"]
    return "\n".join([*out, "start(END);", ""])


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the pictures, music and, if there is none yet, a draft into <project>/rope. Returns (folder, notes)."""
    brief = p.data["brief"]
    if (brief.get("aspect") or "9:16") != "9:16":
        raise StudioError("Style 35 (rope) is made for a tall film, 9:16. For another shape choose another style")

    def before(tl, out):
        if not (out / "settings.js").exists():
            (out / "settings.js").write_text("window.SIZE={W:1080,H:1920};\nwindow.COLORS=" + json.dumps({"main": neon.colour(brief)}) + ";\n", encoding="utf-8")
        return [] if p.blank else ["The speaker is heard and not seen: this style has no place for footage"]
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, draft, before)
    if (out / "music.wav").exists() and "music" not in p.data["assets"] and not (out / "music.json").exists():
        said, (track, start) = json.loads((out / "said.json").read_text(encoding="utf-8")), LIBRARY
        (out / "music.json").write_text(json.dumps({"parts": [{"file": track, "from": start, "at": 0, "to": round(said["seconds"] + 5, 2)}], "duck": .5, "level": -28, "keys": [[0, 0]]}), encoding="utf-8")
        notes = [m for m in notes if "Synthesised" not in m] + [f"Music from the library: {track}"]
    return out, notes


def picture(p, analyses, width):
    """The style's picture, with this film's own first words in it."""
    from .menu import fit
    px = cv2.imread(str(paths.STYLES / f"{NAME}.jpg"))[..., ::-1].copy()
    h, w = px.shape[:2]
    head = [q.strip() for q in re.split(r"[|\n]", str(p.data["brief"].get("headline") or "")) if q.strip()]
    words = head or [q["w"].strip(PUNCT) for a in analyses for q in a["speech"]["words"]][:2]
    if not words:
        return fit(px, width)
    text = head[0] if head else " ".join(words)
    px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    draw_text(s.getCanvas(), {"text": text, "font": "cairo:900", "size": min(230, w * .84 / (len(text) * .5)), "x": w / 2, "y": 330, "color": "#ffffff", "anim_in": "none", "anim_out": "none"}, 1, 9)
    s.flushAndSubmit()
    return fit(px[..., :3], width)
