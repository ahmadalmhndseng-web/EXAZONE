"""Style 29, "the cinematic reel": real photographs cut out and lit, very large words, every word up when it is heard.

The film itself is drawn by the reel tool that comes with the skill (Node and a browser). The studio does what comes before it: this module hands the
tool the corrected, tidied speech in lines with the second of every word, the project's pictures, music, and a first draft of the film.
In the brief:
  colors  "#main,#second" of the brand
  reel    {"objects": [{"say": "a word", "photo": "name of a picture"}, ..], "sound": "whole" | "voice", "music": false}
"""
import json
import re

import cv2
import numpy as np
import skia

from mfs_type.draw import draw_text

from . import jsonio, paths
from .errors import StudioError
from .media import read_audio

NAME, FOLDER, SR = "reel", "reel", 48000
PUNCT = " .,،؛:!?؟…\"'«»()"
MAIN, SECOND = "#c2532d", "#f6b01e"
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
PICTURES = (".jpg", ".jpeg", ".png", ".webp")


def lines(words, pause=.42, longest=8):
    """[[text, start, end], ..] as the lines of the reel, a scene for each: a new one after a sentence, a rest, or a comma once there is enough to show."""
    out = []
    for w in words:
        q = out[-1] if out else None
        if q is None or q[-1][0][-1:] in ".!?؟:" or w[1] - q[-1][2] > pause or len(q) >= longest or q[-1][0][-1:] in ",،" and q[-1][2] - q[0][1] > .9:
            out.append([w])
        else:
            q.append(w)
    return out


def shade(color, k):
    """A colour made darker (k below 0) or lighter."""
    c = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], float)
    c = c * (1 + k) if k < 0 else c + (255 - c) * k
    return "#" + "".join(f"{int(round(v)):02x}" for v in np.clip(c, 0, 255))


def light(color):
    return float(np.dot([int(color[i:i + 2], 16) for i in (1, 3, 5)], [.299, .587, .114])) > 150


def brand(brief):
    got = HEX.findall(str(brief.get("colors") or ""))
    return (got + [MAIN, SECOND][len(got):])[:2] if got else [MAIN, SECOND]


def contrast(a, b):
    """How well a colour is read on another, 1 to 21 (WCAG)."""
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return float(np.dot([q / 12.92 if q <= .04 else ((q + .055) / 1.055) ** 2.4 for q in v], [.2126, .7152, .0722]))
    x, y = sorted((lum(a), lum(b)))
    return (y + .05) / (x + .05)


def readable(color, ground, least=3):
    """The colour itself, or as much darker or lighter as a huge word needs on this ground."""
    way = -1 if light(ground) else 1
    return next(c for k in np.arange(0, 1.01, .05) if contrast(c := shade(color, way * k), ground) >= least or k > .98)


def grounds(main):
    """Three grounds that follow each other, each one colour: (in the light, at the edge, the words, the large word)."""
    cream, dark, plain = "#fbf6ec", "#332c33", shade(main, .08)
    ink = max("#fbf4e8", "#1b1614", key=lambda c: contrast(c, plain) * (1.6 if c == "#fbf4e8" else 1))  # white on a strong colour, black on a pale one
    return [(cream, "#e9dfcc", "#1f1a18", readable(main, cream)), (plain, shade(main, -.22), ink, ink), (dark, "#151216", "#fbf4e8", readable(main, dark))]


def plan(said, brief, photos):
    """[{"before", "big", "after", "photo"}, ..], one for every line."""
    from .director import STOP_N, norm, pick_keywords
    asked = [(str(q.get("say", "")).strip(PUNCT), q.get("photo")) for q in (brief.get(brief.get("style")) or brief.get(NAME) or {}).get("objects", [])]
    if gone := [f for _, f in asked if f not in photos]:
        raise StudioError(f"objects names a picture the project does not have: {', '.join(map(str, gone))}. Add it with mfs add, or put it into the photos folder of the film")
    rest, out = [q for q in photos if q not in {f for _, f in asked}], []
    for q in said:
        clean = [w[0].strip(PUNCT) for w in q]
        named = next((f for s, f in asked if s and any(s in w for w in [*clean, " ".join(clean)])), None)
        best = pick_keywords([{"w": w[0], "s": w[1], "e": w[2]} for w in q], 1)
        last = norm(q[-1][0])
        if len(last) > 2 and last not in STOP_N:  # a line leans on its last word
            k = len(q) - 1
        else:
            k = next((i for i, w in enumerate(q) if best and w[1] == best[0]["s"]), max(range(len(q)), key=lambda i: len(clean[i])))
        out.append({"before": q[:k], "big": q[k], "after": q[k + 1:], "photo": named or (rest.pop(0) if rest and not asked else None)})
    return out


def _call(n, line, part, options):
    """One say() of the draft; words that come twice in a line are named with their number."""
    words = [w[0] for w in part]
    names = [w[0].strip(PUNCT) for w in line]
    if len(set(names)) == len(names):
        return f"say({n},{json.dumps(' '.join(words), ensure_ascii=False)},{options});"
    at = line.index(part[0])
    rows = ",".join(f"[{json.dumps(w, ensure_ascii=False)},w({n},{json.dumps(names[at + i], ensure_ascii=False)},{names[:at + i].count(names[at + i])})]" for i, w in enumerate(words))
    return f"text([{rows}],{options});"


def draft(said, brief, photos, logo=None):
    """A first reel.js: the words and objects in place, on their seconds, in three layouts. Made to be gone through and improved.
    logo: the colour of its own ground, or "" when it is cut out."""
    main, second = brand(brief)
    G, out = grounds(main), [
        "// The first draft, made by the studio: every line has a scene, a large word and an object. Now make each scene mean its line: see GUIDE.md, step 4.",
        f"const N={len(said)},cut=n=>n>N?END+1:L[n]-.2;          // a scene begins just before its first word",
        f"const END=lineEnd(N)+{'1.2' if logo is None else '2.4'};"]
    for i, (q, s) in enumerate(zip(said, plan(said, brief, photos))):
        n, (g0, g1, ink, big), way = i + 1, G[i % 3], i % 3
        name = s["big"][0].strip(PUNCT)
        nth = [w[0].strip(PUNCT) for w in q[:q.index(s["big"])]].count(name)
        on = f"w({n},{json.dumps(name, ensure_ascii=False)}" + (f",{nth})" if nth else ")")
        # where the small words, the large word, the object and what follows stand, from the top
        y0, y1, y2, y3, wide = [(380, 700, 1200, 1640, 640), (330, 640, 1160, 1640, 760), (1130, 1420, 660, 1690, 700)][way]
        end = f"cut({n + 1})-.2" if n < len(said) else ("END+1" if logo is None else "lineEnd(N)+.25")
        a = f"{0 if n == 1 else f'cut({n})'}"
        out += ["", f"// {n}. {' '.join(w[0] for w in q)}",
                f"use(scene({a},{end},{{g0:'{g0}',g1:'{g1}',cam:[[{a}-.1,0,{(50, -40, 30)[way]},1.12,{(0, .015, -.015)[way]}],[{a}+1.3,0,0,1,0],[{end},0,-12,1.04,0]]}}));" + ("" if n == 1 else f"fx('whoosh',cut({n}));")]
        if s["before"]:
            out.append(_call(n, q, s["before"], f"{{fs:84,max:900,x:540,y:{y0},col:'{ink}'}}"))
        cls = "h" if way == 1 else "i"
        out.append(_call(n, q, [s["big"]], f"{{cls:'{cls}',fs:{300 if cls == 'h' else 340},max:900,x:540,y:{y1},col:'{big}',d:.7,ord:4,z:-.2}}") + f"fx('click',{on});")
        if s["after"]:
            out.append(_call(n, q, s["after"], f"{{fs:84,max:900,x:540,y:{y3},col:'{ink}'}}"))
        if s["photo"]:
            move = f"t:T{n},d:.01,pop:1,drift:0,fn:(t,o)=>{{o.y+=drop(t,T{n})}}" if way == 0 else f"t:{a}+.05,pop:.6,r0:{(.2, .12, -.15)[way]}"
            sound = f"fx('click',T{n}+.38,1.4);" if way == 0 else f"fx('pop',{a}+.1);"
            if way == 0:
                out.append(f"const T{n}=Math.min({on}-.38,{a}+.15);                 // it falls for .38 s: on its word, or early in a long line")
            out.append(f"img('{s['photo']}',{{x:540,y:{y2},w:{wide},mh:740,{move},ord:10,z:.1}});" + sound)
        else:
            c0, c1 = shade(second, .5), shade(second, -.1)
            out.append(f"disc('{c0}','{c1}',{{x:540,y:{y2},w:{wide * .7:.0f},t:{a}+.05,ord:3,z:-.1,sh:.35,box:0}});  // no photo yet: put an object here")
    if logo is not None:
        g0, g1, *_ = [logo] * 2 if logo else G[1 if len(said) % 3 != 1 else 2]
        out += ["", "// the brand", f"use(scene(lineEnd(N)+.4,END+1,{{g0:'{g0}',g1:'{g1}',cam:[[lineEnd(N)+.3,0,0,1.1,0],[lineEnd(N)+1.6,0,0,1,0],[END,0,0,1.03,0]]}}));fx('whoosh',lineEnd(N)+.4);",
                "img('logo',{x:540,y:900,w:620,t:lineEnd(N)+.5,flat:1,sh:0,drift:0,ord:20});fx('pop',lineEnd(N)+.6);"]
    return "\n".join([*out, "start(END);", ""])


def hand_over(p, analyses, say=lambda m: None, name=NAME, folder=FOLDER, make=draft, before=None, plan_file="reel.js"):
    """Write the speech, the pictures and, if there is none yet, a draft into <project>/reel. Returns (folder, notes).
    name, folder and make are given by styles 30 to 37, which are handed over in the same way; before(timeline, folder) runs ahead of the draft and returns notes; plan_file is what the draft is called."""
    from mfs_audio import mix, synth
    from mfs_timeline import timeline as T

    from . import poem_director, quran
    from .director import cut, styles, words_on_timeline
    if not any(a["speech"]["words"] for a in analyses):
        raise StudioError("This style puts every word up when it is heard: it needs a voice, from footage or alone (mfs new P --voice voice.mp3)")
    brief, fps, assets = p.data["brief"], p.fps, p.data["assets"]
    way = brief.get(name) or {}
    segs = cut(analyses, styles()[name], {**({"pauses": "keep"} if p.blank and not brief.get("order") else {}), **brief}, (1080, 1920), fps, None)
    heard = words_on_timeline(segs, analyses, fps)
    if not heard:
        raise StudioError("Nothing is left of the speech. Look at the plan of mfs tidy")
    if quran.verses(heard):
        raise StudioError("This is a recitation of the Quran. This style enlarges words and lets objects fall on them, which is not for the Quran: use style 23 (journey), which shows it from the mushaf")
    words = [[w["w"].strip(), round(w["s"], 3), round(w["e"], 3)] for w in heard if w["w"].strip(PUNCT)]
    said = lines(words)
    out = p.path(folder)
    for d in ("photos", "voice", "img", "out"):
        (out / d).mkdir(parents=True, exist_ok=True)

    tl = T.new(1080, 1920, fps, name)
    tl.update(segments=segs, duration_frames=segs[-1]["start"] + T.length(segs[-1]))
    sounds = {}

    def load(source):
        if source not in sounds:
            sounds[source] = read_audio(p.path("work", f"{source}.wav"), SR)
        return sounds[source]
    end = T.seconds(tl)
    x = mix.voice_stem(tl, load, round(end * SR))
    mix.sf.write(out / "voice" / "all.wav", x, SR, subtype="PCM_16")
    whole = way["sound"] == "whole" if way.get("sound") else poem_director.has_music(x.mean(1), SR, heard)

    notes = [f"{n}. {q[0][1]:5.2f}s  {' '.join(w[0] for w in q)}" for n, q in enumerate(said, 1)]
    notes += before(tl, out) if before else []
    logo, own = None, {k: v for k, v in assets.items() if str(v["file"]).lower().endswith(PICTURES)}
    for k, v in own.items():
        pic = cv2.imread(str(p.path(v["file"])), cv2.IMREAD_UNCHANGED)
        if pic is not None:
            if k == "logo":  # one with a ground of its own stands on that ground
                logo = "" if pic.ndim == 3 and pic.shape[2] == 4 and pic[..., 3].min() < 128 else "#%02x%02x%02x" % tuple(int(v) for v in (pic[2, 2, 2::-1] if pic.ndim == 3 else [pic[2, 2]] * 3))
            cv2.imwrite(str(out / ("img" if k == "logo" else "photos") / f"{k}.png"), pic)
    for f in (out / "music.wav", out / "music.mp3"):
        f.unlink(missing_ok=True)
    if whole:
        notes.append("The recording has its own music: no other is put under it")
    elif way.get("music", brief.get("music", "auto")) not in (False, "none"):
        if "music" in assets:
            mix.sf.write(out / "music.wav", read_audio(p.path(assets["music"]["file"]), SR), SR, subtype="PCM_16")
        else:
            mood = styles()[name]["music"]["mood"]
            mix.sf.write(out / "music.wav", synth.music(mood, end + 4)[0], synth.SR, subtype="PCM_16")
            notes.append(f"Synthesised {mood} music bed")

    data = {str(n): {"at": q[0][1], "d": round(q[-1][2] - q[0][1], 3), "w": [[w[0].strip(PUNCT), round(w[1] - q[0][1], 3)] for w in q]} for n, q in enumerate(said, 1)}
    old = (out / "words.js").read_text(encoding="utf-8") if (out / "words.js").exists() else None
    new = "window.WORDS=" + json.dumps(data, ensure_ascii=False) + ";\n"
    (out / "words.js").write_text(new, encoding="utf-8")
    (out / "script.txt").write_text("\n".join(" ".join(w[0] for w in q) for q in said) + "\n", encoding="utf-8")
    wide = brief.get("aspect") == "16:9"
    if not (out / "settings.js").exists():
        (out / "settings.js").write_text("window.SIZE={W:1920,H:1080};\n" if wide else "window.SIZE={W:1080,H:1920};\n", encoding="utf-8")
    photos = sorted({f.stem for f in (out / "photos").iterdir() if f.suffix.lower() in PICTURES and not f.name.startswith("_")})
    if not (out / plan_file).exists():
        (out / plan_file).write_text(make(said, {**brief, "style": name}, photos, logo), encoding="utf-8")
        notes.append(f"{plan_file} is a first draft with {len(photos)} photos. Photos: scripts/photos.py, cut out with scripts/cutout.py; then give every scene its own picture of what is meant")
        if wide:
            notes.append("The draft is laid out for a tall film. For 16:9 set the places in reel.js anew: the screen is 1920 x 1080")
    elif old and old != new:
        notes.append(f"The words changed since {plan_file} was written. Go through its scenes: line numbers and words may be others now")
    jsonio.save(out / "said.json", {"lines": said, "seconds": round(end, 3)})
    return out, notes


# --- the picture of the style --------------------------------------------------------------------------------------------------

def picture(p, analyses, width, name=NAME, strips=None):
    """The style's picture with this film's own first words, or, for style 30, on strips of (colour, ink)."""
    from .menu import fit
    px = cv2.imread(str(paths.STYLES / f"{name}.jpg"))[..., ::-1].copy()
    h, w = px.shape[:2]
    words = [[q["w"], q["s"], q["e"]] for a in analyses for q in a["speech"]["words"]]
    head = [q.strip() for q in str(p.data["brief"].get("headline") or "").replace("|", "\n").split("\n") if q.strip()]
    if len(head) > 1:
        small, big = " ".join(head[:-1]), head[-1]
    elif head or words:
        q = plan(lines(words)[:1], {}, [])[0] if not head else None
        small, big = (" ".join(x[0] for x in q["before"]), q["big"][0].strip(PUNCT)) if q else ("", head[0])
    else:
        return fit(px, width)
    px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    rows = [(small, 78, 215, "tajawal:700", "#fbf4e8", None), (big, 280, 455, "aref-ruqaa:700", "#fbf4e8", None)]
    if strips:
        a, b = strips
        rows = [(small, 150, 260, "amiri:700", a, b), (big, 220, 1610 if small else 250, "aref-ruqaa:700", b, a)]
    for text, size, y, font, color, strip in rows:
        if text:
            k = min(1.0, w * .84 / (len(text) * size * .42))
            box = {"box": {"color": strip, "pad": .25, "radius": 0}} if strip else {}
            draw_text(s.getCanvas(), {"text": text, "font": font, "size": size * k, "x": w / 2, "y": y, "color": color, "anim_in": "none", "anim_out": "none", **box}, 1, 9)
    s.flushAndSubmit()
    return fit(px[..., :3], width)
