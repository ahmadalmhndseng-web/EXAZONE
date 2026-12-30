"""Style 34, "glass and neon": the speaker's own room in the light of the brand, a light word whose long line runs behind the head, one large word in the colour,
panes of glass from the corners, a white capsule, a list under an arch and a circle that rises with the last words. Drawn by the glass tool of the skill.

The speech, the pictures, the music and the speaker with the mask are handed over as for styles 32 and 33 (see room.py and neon.py).
In the brief:
  colors  "#main": the colour of the light, the glass and the large word
  glass   {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false, "size": 2160}
The voice of the film is the one that is cut with the pictures (<project>/glass/voice/all.wav). The recording as it was filmed never fits: every pause that was taken out would push it further behind.
"""
import json
import re

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import neon, paths, reel, room
from .reel import PUNCT

NAME = FOLDER = "glass"
LIBRARY = ("minimal-focused-pulse", 8.0)
BAD = "مشكلة مشكله خسارة خساير غلط تعب ضايع problem loss".split()
OWN_B = tuple("بطاق باق برنامج برامج بدل بيت بيوت بضاع بضائع بنات بنطل بلوز بخور بطار بنك بلد".split())
GOOD = "مجانا مجاني ضمان ربح حل مضمون free guarantee".split()


def mark(word):
    """The colour of the meaning: a loss, a gain, or none."""
    w = neon.plain(word).removeprefix("ال")
    return next((k for k, v in (("bad", BAD), ("good", GOOD)) if w in map(neon.plain, v)), None)


def pair(line):
    """Two things in one line, "كل الموديلات وكل الألوان", as (what comes before, [[label, second], [label, second]]), or None."""
    words = [w[0].strip(PUNCT) for w in line]
    k = next((i for i in range(1, len(words)) if len(words[i]) > 2 and words[i].startswith("و") and i + 1 < len(words) and words[i][1:] == words[i - 2].removeprefix("ب")), None) if len(words) > 3 else None
    if k is None:
        return None
    return line[k - 2], [[words[k - 1], line[k - 1][1]], [words[k + 1], line[k + 1][1]]]


def rows(line):
    """What a line counts up, as (index of the first, index after the last, [[label, second], ..]): sizes and prices, or three things as in style 33. None if it is no list."""
    at = [i for i, w in enumerate(line) if any(c.isdigit() for c in w[0])]
    if len(at) >= 3 and at[-1] - at[0] <= len(at) + 1:
        return at[0], at[-1] + 1, [[line[i][0].strip(PUNCT).removeprefix("و"), line[i][1]] for i in at[:4]]
    got = neon.items(line)
    if not got:
        return None
    first = next(i for i, w in enumerate(line) if abs(w[1] - got[0][1]) < .002)
    return first, len(line), [list(q) for q in got]


def bare(word):
    """The noun without the "with" written onto it: "بحجم" is "حجم"; "بطاقة" stays."""
    return word[1:] if len(word) > 3 and word[0] == "ب" and not word.startswith(OWN_B) else word


def key(line):
    """The word a piece is made of: a name or a thing, long enough to stand alone; not a word that only joins."""
    from .director import STOP_N, norm

    def weight(i):
        w = line[i][0].strip(PUNCT)
        n = norm(w)
        return -9 if n in STOP_N or len(n) < 3 else min(len(n), 8) + 3 * w.startswith("ال") - 5 * (w.startswith("و") and len(w) > 4) + .1 * i
    return max(range(len(line)), key=weight)


def opening(line):
    """How many words at the beginning are written large: the name of the thing, in one or two words."""
    return 2 if len(line) > 1 and len(line[0][0]) + len(line[1][0]) <= 9 else 1


def sides(grid, step, a, b):
    """The side of the picture with more room beside the person between two seconds."""
    cols, _ = room.GRID
    seen = grid[int(a / step):int(b / step) + 1] or grid[-1:]
    at = [i % cols for g in seen for i, v in enumerate(g) if v == "1"]
    return "l" if not at or np.percentile(at, 3) >= cols - 1 - np.percentile(at, 97) else "r"


def scenes(said, photos=None):
    """What each line becomes: [{"kind", "cut", "key", ..}, ..]. photos: the picture of each line, or None."""
    out, last, turn = [], 0, 0
    for i, line in enumerate(said):
        got, two = rows(line), pair(line)
        kind = "list" if got else "dome" if i == len(said) - 1 and i else "panes" if two else "lead" if not i else "photo" if photos and photos[i] else None
        if kind is None:
            kind, turn = ("neon", "capsule", "pane")[turn % 3], turn + 1
        cut = not i or line[0][1] - last > 1.4
        last = line[0][1] if cut else last
        out.append({"kind": kind, "cut": cut, "key": key(line), "items": got, "pair": two, "flash": False, "call": any(neon.plain(c) in neon.plain(w[0]) for w in line for c in neon.CALL)})
    turned = next((k for k in out[1:] if k["cut"] and k["kind"] == "neon"), None) or next((k for k in out[1:] if k["cut"]), None)
    if turned:
        turned["flash"] = True
    return out


def tail(line):
    """Where the last words begin that stand on the circle: two or three of them, short enough for its rim."""
    k = len(line) - 1
    while k > 0 and len(line) - k < 3 and sum(len(w[0]) + 1 for w in line[k - 1:]) <= 15:
        k -= 1
    return k


def draft(said, brief, photos, logo=None, side=None):
    """A first reel.js: the shots, the pieces and the captions. Made to be gone through. side: per line, where there is room beside the speaker."""
    N, q = len(said), lambda v: json.dumps(v, ensure_ascii=False)
    pics = [p["photo"] for p in reel.plan(said, brief, photos)]
    kinds = scenes(said, pics)
    words = lambda ws: "[" + ",".join(f"[{q(w[0].strip(PUNCT))},{w[1]}]" for w in ws) + "]"
    out = ["// The first draft, made by the studio. Now make each scene mean its line: which word runs behind the head, what stands in glass, what stays quiet. See GUIDE.md, step 4.",
           f"const END=lineEnd({N})+{'1.2' if logo is None else '2.6'};", "ring(.06);"]
    near = False
    for i, (line, k) in enumerate(zip(said, kinds)):
        n, w0 = i + 1, line[k["key"]]
        big, on, head, rest = w0[0].strip(PUNCT), room._on(i + 1, line, w0), line[:k["key"]], line[k["key"] + 1:]
        end = f"L[{n + 1}]-.14" if n < N else "END" if logo is None else f"lineEnd({n})+.45"
        where = side[i] if side else "l"
        out += ["", f"// {n}  {' '.join(w[0] for w in line)}"]
        if k["cut"]:
            a = f"L[{n}]-.12" if i else "0"
            near = not near if i else False
            cam = "opening()" if not i else f"aside({a},{q(where)})" if k["kind"] == "list" else f"close({a})" if k["kind"] == "neon" or near and k["kind"] in ("capsule", "photo") else f"far({a})"
            near = "close" in cam
            out.append(f"shot({a},{{cam:{cam}{',flash:1' if k['flash'] else ''}}});")
        quiet = lambda ws, o="": out.append(f"caption({words(ws)}{o});") if ws else None
        m = mark(big)
        if k["kind"] == "list":
            a, b, got = k["items"]
            title = max((w[0].strip(PUNCT) for w in line[:a]), key=len, default="")
            stop = f"{line[b][1]}-.04" if b < len(line) else end
            out.append(f"list({q(bare(title))},{q(got)},{{side:{q(where)},out:{stop}}});")
            quiet(line[b:], f",{{out:{end}}}")
        elif k["kind"] == "panes":
            first, two = k["pair"]
            quiet(line[:line.index(first)], f",{{out:{first[1]}}}")
            out.append(f"lead({q(first[0].strip(PUNCT).removeprefix('ب'))},{first[1]},{{out:{end}}});")
            out += [f"pane({q(w)},{t},{{side:{q(v)},from:{q(f)},out:{end}}});" for (w, t), v, f in zip(two, (where, "r" if where == "l" else "l"), ("b", "t"))]
        elif k["kind"] == "dome":
            c = tail(line)
            quiet(line[:c], f",{{out:{line[c][1]}-.02}}")
            out.append(f"dome({words(line[c:])},{{icon:{q('chat' if k['call'] else 'star')},out:{end}}});")
        elif k["kind"] == "lead":
            c = opening(line)
            m = next((m for w in line[:c] if (m := mark(w[0]))), None)
            out.append(f"lead({q(' '.join(w[0].strip(PUNCT) for w in line[:c]))},{room._on(1, line, line[0])},{{thin:{words(line[c:])},out:{end}{f',mark:{q(m)}' if m else ''}}});")
        else:
            quiet(head, f",{{out:{on}}}")
            piece = {"neon": f"neon({q(big)},{on},{{out:{end}}});", "capsule": f"capsule({q(big)},{on},{{out:{end}}});", "pane": f"pane({q(big)},{on},{{side:{q(where)},out:{end}}});",
                     "photo": f"photo({q(pics[i])},{on},{{out:{end}}});"}[k["kind"]]
            out.append(piece)
            quiet(rest, f",{{out:{end}}}")
    if logo is not None:
        out += ["", "// the brand", f"shot(lineEnd({N})+.5,{{wall:1,cam:[[lineEnd({N})+.5,0,0,1.1],[END,0,0,1.02]]}});logo(lineEnd({N})+.6,{{ground:{q(logo)}}});"]
    return "\n".join([*out, "start(END);", ""])


def cues(said, kinds, logo):
    """The first sounds out of the library, each on its moment: [[name, second, dB], ..]."""
    out = [["whoosh", 0, -21], ["chime-up", round(said[0][0][1] + .05, 2), -24]]
    for i, (line, k) in enumerate(zip(said, kinds)):
        t = round(line[0][1] - .12, 2)
        if k["flash"]:
            out += [["riser", round(max(0, t - .85), 2), -25], ["camera-flash", t, -21], ["whoosh-hit", t, -18]]
        elif k["cut"] and i:
            out.append(["whoosh-fast", t, -20])
        out += [["pop", round(s, 2), -20] for _, s in (k["items"] or (0, 0, []))[2]] + [["swoosh-in", round(s - .1, 2), -20] for _, s in (k["pair"] or (0, []))[1] if k["kind"] == "panes"]
        if k["kind"] == "dome":
            a = line[tail(line)][1]
            out += [["whoosh-big", round(a - .1, 2), -17], ["sparkle", round(a + .45, 2), -24]]
    if logo:
        out.append(["whoosh-fast", round(said[-1][-1][2] + .5, 2), -19])
    return sorted(out, key=lambda q: q[1])


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the speaker, the pictures, music, sounds and, if there is none yet, a draft into <project>/glass. Returns (folder, notes)."""
    brief = p.data["brief"]
    way, space, made = brief.get(NAME) or {}, [], {}

    def before(tl, out):
        if not (out / "settings.js").exists():
            (out / "settings.js").write_text("window.SIZE={W:1080,H:1920};\nwindow.COLORS=" + json.dumps({"main": neon.colour(brief)}) + ";\n", encoding="utf-8")
        if p.blank:
            (out / "speaker.js").write_text("window.SPEAKER=null;\n", encoding="utf-8")
            return []
        notes = room._speaker(p, tl, out, say, int(way.get("size", 1080)), way.get("mask") == "quick")
        s = json.loads((out / "speaker.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip(" ;\n"))
        space.append((s["grid"], s["step"]))
        return notes

    def make(said, brief, photos, logo=None):
        side = [sides(*space[0], q[0][1], q[-1][2]) for q in said] if space else None
        made["kinds"], made["logo"] = scenes(said, [q["photo"] for q in reel.plan(said, brief, photos)]), logo is not None
        return draft(said, brief, photos, logo, side)
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, make, before)
    said = json.loads((out / "said.json").read_text(encoding="utf-8"))
    if made and not (out / "sounds.json").exists():
        (out / "sounds.json").write_text(json.dumps(cues(said["lines"], made["kinds"], made["logo"]), ensure_ascii=False), encoding="utf-8")
    if (out / "music.wav").exists() and "music" not in p.data["assets"] and not (out / "music.json").exists():
        track, start = LIBRARY
        (out / "music.json").write_text(json.dumps({"parts": [{"file": track, "from": start, "at": 0, "to": round(said["seconds"] + 4, 2)}], "duck": .6, "level": -31, "keys": [[0, 0]]}), encoding="utf-8")
        notes = [m for m in notes if "Synthesised" not in m] + [f"Music from the library: {track}"]
    return out, notes


def picture(p, analyses, width):
    """The style's picture, with this film's own first words in it."""
    from .menu import fit
    px = cv2.imread(str(paths.STYLES / f"{NAME}.jpg"))[..., ::-1].copy()
    h, w = px.shape[:2]
    words = [[q["w"], q["s"], q["e"]] for a in analyses for q in a["speech"]["words"]]
    head = [q.strip() for q in re.split(r"[|\n]", str(p.data["brief"].get("headline") or "")) if q.strip()]
    if head:
        big, small = head[0], " ".join(head[1:])
    elif words:
        s = reel.plan(reel.lines(words)[:1], {}, [])[0]
        big, small = s["big"][0].strip(PUNCT), " ".join(x[0] for x in [*s["before"], *s["after"]])
    else:
        return fit(px, width)
    px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    for text, size, y, font, c in ((big, 150, 200, "cairo:800", "#d9c2ff"), (small, 64, 330, "cairo:400", "#ffffff")):
        if text:
            k = min(1.0, w * .84 / (len(text) * size * .5))
            draw_text(s.getCanvas(), {"text": text, "font": font, "size": size * k, "x": w / 2, "y": y, "color": c, "anim_in": "none", "anim_out": "none"}, 1, 9)
    s.flushAndSubmit()
    return fit(px[..., :3], width)
