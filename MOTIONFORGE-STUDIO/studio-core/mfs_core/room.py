"""Style 32, "the documentary room": one room without a cut, a light that comes on, things that light up on their word, and a map or a dark table that comes down
from the lens over the speaker and is flown through again. Drawn by the room tool of the skill.

The speech, the pictures and the music are handed over as for styles 29 to 31 (see reel.py). With footage the speaker is handed over too: every picture as it was
filmed, and the mask, so that things can stand behind the person and no word ever touches them.
In the brief:
  colors  "#main": the colour of the country on the map
  room    {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false,
           "mask": "quick", "size": 2160}      quick: nothing stands behind the speaker, so the simple mask will do; size: for the 4K film of a recording that is that sharp
"""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import paths, reel
from .reel import PUNCT, contrast, shade

NAME = FOLDER = "room"
LAND, NIGHT = "#d97b2c", "#110c0c"
GRID, STEP = (18, 32), .2
PLACES = json.loads((paths.STYLES.parent / "places.json").read_text(encoding="utf-8"))  # Arabic names: countries as the map calls them, cities as [east, north]


def place(word):
    """The place a word names, with و ب ل or من before it or not."""
    w = word.strip(PUNCT)
    for q in (w, w[1:] if w[:1] in "وبلف" else w, w[2:] if w[:2] in ("وب", "ول") else w):
        for name in (q, "ال" + q[1:] if q[:1] == "ل" else q):
            if len(name) > 2 and (name in PLACES["lands"] or name in PLACES["cities"]):
                return name
    return None


def colour(brief):
    """The first colour of the brand, light enough to be seen at night, or this style's orange."""
    got = reel.HEX.findall(str(brief.get("colors") or ""))
    return next(c for k in range(0, 100, 4) if contrast(c := shade(got[0], k / 100), NIGHT) >= 4 or k > 90) if got else LAND


def scenes(said, plans, speaker):
    """What each line becomes: the room, a map if it names a place, the dark table. A speaker is seen in every second line at least."""
    out = []
    for i, (line, s) in enumerate(zip(said, plans)):
        d = line[-1][2] - line[0][1]
        where = next((q for w in line if (q := place(w[0]))), None)
        if i in (0, len(said) - 1) or d < 1.5:
            out.append(("room", None))
        elif where and "map" not in [k for k, _ in out[-1:]]:
            out.append(("map", where))
        elif out[-1][0] == "room" and (s["photo"] or not speaker or len(out) > 1 and out[-2][0] == "room"):
            out.append(("table", None))
        else:
            out.append(("room", None))
    return out


def _on(n, line, w):
    name = w[0].strip(PUNCT)
    nth = [q[0].strip(PUNCT) for q in line[:line.index(w)]].count(name)
    return f"w({n},{json.dumps(name, ensure_ascii=False)}" + (f",{nth})" if nth else ")")


def draft(said, brief, photos, logo=None, speaker=False):
    """A first reel.js: the opening, a layer for every line that needs one, and the last sentence with its gold word. Made to be gone through.
    logo: the colour of its own ground, or "" when it is cut out."""
    plans, N, q = reel.plan(said, brief, photos), len(said), lambda v: json.dumps(v, ensure_ascii=False)
    kinds = scenes(said, plans, speaker)
    cams, body = ["[0,0,0,1.04,0]"], []
    for i, (line, s, (kind, where)) in enumerate(zip(said, plans, kinds)):
        n, side, big = i + 1, (1, -1)[i % 2], _on(i + 1, line, s["big"])
        if kind == "map":  # it lights up when the place is said
            big = _on(n, line, next((w for w in line if place(w[0]) == where), s["big"]))
        a, b = f"L[{n}]-.45", f"L[{n + 1}]+.05" if n < N else "END"
        key = s["big"][0].strip(PUNCT)
        body += ["", f"// {n}  {' '.join(w[0] for w in line)}"]
        if n == N and N > 1:
            body.append(f"dim(L[{n}]-.8,END+2);say({n},{{key:{q(key)},out:{'END+1' if logo is None else f'lineEnd({n})+.4'}}});" + (f"thing({q(s['photo'])},{{on:{big},x:CX,y:H*.45,w:380}});" if s["photo"] and not speaker else ""))
        elif kind == "map":
            body.append(f"map({{t:{a},end:{b},on:{q(where)},cam:[[{a},{q(where)},1.5,{3 * side}],[{big}+.5,{q(where)},1,0],[{b},{q(where)},1.12,{-2 * side}]]}}).light({big}).lights({big}+.7).mark({q(where)},{big}+.35);")
        elif kind == "table":
            what = f".thing({q(s['photo'])},{{on:{big},x:CX,y:H*.4,w:640,turn:{-4 * side}}})" if s["photo"] else ""
            body.append(f"table({{t:{a},end:{b},cam:[[{a},[CX,CY],1.25,{4 * side}],[{big}+.6,[CX,CY],1,0],[{b},[CX,CY],1.06,{-1.5 * side}]]}}){what};say({n},{{key:{q(key)},y:H*{'.7' if s['photo'] else '.45'}}});")
        else:
            z = 1.04 if i % 2 else 1.22
            cams.append(f"[{'L[1]+1' if not i else a},0,0,1.04,0]" if not i else f"[{a},0,0,{cams[-1].split(',')[-2]},0]")
            cams.append(f"[{big}+.5,0,0,{z if i else 1.1},0]")
            if not speaker:
                if s["photo"]:
                    body.append(f"thing({q(s['photo'])},{{on:{big},x:CX,y:H*.74,w:470,off:{b},leave:'up'}});")
                body.append(f"say({n},{{key:{q(key)},y:H*{'.26' if s['photo'] or not i else '.42'}}});")
            elif not i:
                body.append(f"say({n},{{key:{q(key)},y:H*.17}});            // above the head, or nowhere: it looks for a place where it does not touch the person")
            elif s["photo"]:
                body.append(f"thing({q(s['photo'])},{{on:{big},x:W*.5,y:H*.36,w:420,behind:1,off:{b}}});            // behind the speaker: the mask keeps the person in front")
    out = ["// The first draft, made by the studio. Now give every layer what its line says: things, places, a line that joins them. See GUIDE.md, step 4.",
           f"const END=lineEnd({N})+{'1.5' if logo is None else '2.8'};", f"stage({{cam:[{','.join(cams)}]}});opening(0);", *body]
    if logo is not None:
        out += ["", "// the brand", f"logo(lineEnd({N})+.75,{{w:600,ground:{q(logo)}}});"]
    return "\n".join([*out, "start(END);", ""])


def _speaker(p, tl, out, say, width, quick=False):
    """Every picture of the speaker as filmed, cut and framed, with the mask, into <project>/room/speaker."""
    from mfs_render.render import Renderer
    from mfs_roto.refine import CLEAN_EDGE, FINE_EDGE
    from mfs_timeline import timeline as T
    tl = {**tl, "layers": [{"id": "footage", "type": "video", "look": "clean", "clean": p.data["brief"].get("clean") or []}, {"id": "person", "type": "subject", **({"matte": dict(CLEAN_EDGE)} if quick else {"isolation": "fine", "matte": dict(FINE_EDGE)}), "shapes": [], "shadow": 0}]}
    old, key = out / "speaker.js", hashlib.sha256(json.dumps([tl["segments"], p.data["brief"].get("clean"), width, quick], sort_keys=True).encode()).hexdigest()[:16]
    if old.exists() and key in old.read_text(encoding="utf-8") and any((out / "speaker").glob("f*.jpg")):
        return []
    (out / "speaker").mkdir(exist_ok=True)
    for f in (out / "speaker").glob("[fm]*.*"):
        f.unlink()
    r, n = Renderer(p, tl, width), tl["duration_frames"]
    r.prepare(True, say)
    every, grid, tops = max(1, round(STEP * r.fps)), [], []

    def write(f, rgb, al):
        cv2.imwrite(str(out / "speaker" / f"f{f:05d}.jpg"), rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 91])
        m = np.zeros((*al.shape, 4), np.uint8)
        m[..., 3] = al
        cv2.imwrite(str(out / "speaker" / f"m{f:05d}.png"), m, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    with ThreadPoolExecutor(3) as pool:
        jobs = []
        for f, plate, alpha in r.plates(0, n, force_matte=True):
            al = np.rint(np.clip(alpha, 0, 1) * 255).astype(np.uint8)
            if f % every == 0:
                cell = cv2.resize((al > 40).astype(np.float32), GRID, interpolation=cv2.INTER_AREA) > .04
                grid.append("".join("1" if v else "0" for v in cell.ravel()))
                ys, xs = np.nonzero(al > 128)
                if len(ys):
                    top = np.percentile(ys, .5)
                    near = xs[ys < top + al.shape[0] * .16]
                    tops.append((float(np.median(near)) / al.shape[1], float(top) / al.shape[0]))
            jobs.append(pool.submit(write, f, np.rint(np.clip(plate, 0, 1) * 255).astype(np.uint8), al))
            if len(jobs) > 24:
                jobs.pop(0).result()
            if f and f % 300 == 0:
                say(f"speaker: {f} of {n} pictures")
        for j in jobs:
            j.result()
    x, y = np.median(tops, 0) if tops else (.5, .3)
    data = {"n": n, "fps": r.fps, "step": every / r.fps, "face": [round(1080 * float(x)), round(1920 * min(.8, float(y) + .12))], "grid": grid, "key": key}
    old.write_text(f"window.SPEAKER={json.dumps(data)};\n", encoding="utf-8")
    return [f"The speaker is in {n} pictures, with the mask"]


def hand_over(p, analyses, say=lambda m: None):
    """Write the speech, the speaker, the pictures and, if there is none yet, a draft into <project>/room. Returns (folder, notes)."""
    brief = p.data["brief"]
    way = brief.get(NAME) or {}

    def before(tl, out):
        (out / "places.js").write_text("const LANDS=" + json.dumps(PLACES["lands"], ensure_ascii=False) + ",CITIES=" + json.dumps(PLACES["cities"], ensure_ascii=False) + ";\n", encoding="utf-8")
        if not (out / "settings.js").exists():
            (out / "settings.js").write_text("window.SIZE={W:1080,H:1920};\nwindow.COLORS=" + json.dumps({"land": colour(brief)}) + ";\n", encoding="utf-8")
        if p.blank:
            (out / "speaker.js").write_text("window.SPEAKER=null;\n", encoding="utf-8")
            return []
        return _speaker(p, tl, out, say, int(way.get("size", 1080)), way.get("mask") == "quick")
    out, notes = reel.hand_over(p, analyses, say, NAME, FOLDER, lambda *a: draft(*a, speaker=not p.blank), before)
    if (out / "music.wav").exists() and "music" not in p.data["assets"] and not (out / "music.json").exists():
        q = json.loads((out / "said.json").read_text(encoding="utf-8"))
        end, last = q["seconds"], q["lines"][-1][0][1]
        track = ("dark-trailer-strings", 21.33) if end < 64 else ("minimal-focused-pulse", 0)  # its first bars are nearly silent
        (out / "music.json").write_text(json.dumps({"parts": [{"file": track[0], "from": track[1], "at": 0, "to": round(end + 4, 2)}], "duck": .55, "level": -32.5,
                                                    "keys": [[0, 0], [max(.1, round(last - .6, 2)), 0], [round(last + .2, 2), -7], [round(end + 4, 2), -7]]}), encoding="utf-8")
        notes = [m for m in notes if "Synthesised" not in m] + [f"Music from the library: {track[0]}"]
    return out, notes


def picture(p, analyses, width):
    """The style's picture with this film's own first words in it."""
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
    for text, size, y, color in ((small, 84, 230, "#f2f1ef"), (big, 190, 420, "#eca84b")):
        if text:
            k = min(1.0, w * .86 / (len(text) * size * .5))
            draw_text(s.getCanvas(), {"text": text, "font": "cairo:900", "size": size * k, "x": w / 2, "y": y, "color": color, "anim_in": "none", "anim_out": "none"}, 1, 9)
    s.flushAndSubmit()
    return fit(px[..., :3], width)
