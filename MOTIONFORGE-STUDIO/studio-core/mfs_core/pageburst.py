"""Style 38, "the page bursts": a film about a page, set to a piece of music, without a voice.

The page of a business lies calm in its phone and lights up square by square on the beat; somebody presses, and when the music comes in the squares fly
out into space, each playing one of the works. At the end they come back as small squares and are the logo.
Drawn by the engine in the skill's pageburst/ (Node and a browser). This module writes what the engine reads: film.json (words, works, colours and the
seconds of the music, to be gone through by hand), the works as pictures, the letters as outlines.
In the brief:
  colors, name, cta {"button", "handle"}
  pageburst  {"works": [{"file": "asset or path", "at": seconds}, ..], "job", "bio", "hook", "calm", "ask", "drop", "stops", "say", "slams",
              "track": "name of a library track", "drop_at": second of the song, "sounds": true | false}
"""
import json
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from mfs_audio import beats
from mfs_type import fonts

from . import jsonio
from .errors import StudioError
from .media import ffmpeg, probe, read_audio
from .reel import HEX, PICTURES

NAME = FOLDER = "pageburst"
TRACK = "hype-beat"
FIRST, LEAD, REST, TAIL = .95, 16, 24, 1.45     # the thumbnail; beats before the burst and after it; the seconds the logo stays
STEP = (.30, .60)                               # seconds of a beat this film can keep up with: a slower song is taken twice as fast
CLIP = 2.2                                      # seconds of a work that are shown, round and round
MOVING = (".mp4", ".mov", ".webm", ".m4v", ".mkv")
WORDS = {"hook": ["لا تفتح", "هاي الصفحة!"], "calm": ["تبين هادية…", "كل مربع بيه شغل", "بس لا تضغط!"], "ask": "ضغطت؟", "drop": "هذا شغلنا",
         "stops": ["شوف هذا", "وهذا", "وهذا بعد", "ولسه…", "ما خلصنا"], "slams": ["كلها", "بصفحة", "وحدة", ""]}


# ---------- the music

def grid(found, x, sr, want=None):
    """Where this film lies in a song: {"start": second of the song at which it begins, "step", "first", "end", "drop"}.
    The burst falls on the beat after which the song is most louder than before it, or on the one nearest to `want`."""
    length, b = len(x) / sr, np.array(found["beats"])
    if len(b) < 8 or found["confidence"] < .12:
        raise StudioError("This music has no steady beat, and this style lives on it. Choose another piece, or style 23 (journey), which follows a song without one")
    step, zero = np.polyfit(np.arange(len(b)), b, 1)
    while step >= STEP[1]:
        step /= 2
    while step < STEP[0]:
        step *= 2
    lead, rest = FIRST + LEAD * step, REST * step + TAIL
    times = np.arange(zero % step, length, step)
    fits = [t for t in times if t - lead >= -.12 and t + rest <= length + .5]
    if not fits:
        raise StudioError(f"The music is too short for this style: with its beat of {60 / step:.0f} a minute it needs {lead + rest:.1f} seconds and has {length:.1f}")
    if want is not None:
        drop = min(fits, key=lambda t: abs(t - want))
    else:
        power = np.concatenate([[0], np.cumsum(x.astype(float) ** 2)])
        mean = lambda a, e: (power[min(len(x), max(1, int(e * sr)))] - power[max(0, int(a * sr))]) / max(1, (e - a) * sr)
        gain = lambda t: 10 * np.log10((mean(t, t + 4 * step) + 1e-7) / (mean(max(0, t - 4 * step), t) + 1e-7)) + 4 * np.log10((mean(t, t + 16 * step) + 1e-7) / (mean(0, length) + 1e-7))
        drop = max(fits, key=gain)
    near = [q for q in b if abs(q - drop) < step * .3]
    drop = float(near[0]) if near else float(drop)
    step, start = float(step), max(0.0, float(drop - lead))
    first = drop - start - LEAD * step          # a hair less than FIRST when the song begins a moment too late
    return {"start": round(start, 3), "drop": round(drop, 3), "first": round(float(first), 4), "step": round(float(step), 5), "end": round(float(min(float(first) + (LEAD + REST) * step + TAIL, length - start)), 2)}


# ---------- the letters, one clean outline for each and for the whole line: no seams where they join

def _flat(ops):
    subs = []
    for op, a in ops:
        if op == "moveTo":
            subs.append([a[0]])
        elif op == "lineTo":
            subs[-1].append(a[0])
        elif op == "curveTo":
            p, (q, r, s) = np.array(subs[-1][-1]), map(np.array, a)
            subs[-1] += [tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s) for t in np.linspace(0, 1, 13)[1:]]
        elif op == "qCurveTo":
            for i in range(len(a) - 1):
                p, k = np.array(subs[-1][-1]), np.array(a[i])
                e = (k + np.array(a[i + 1])) / 2 if i < len(a) - 2 else np.array(a[-1])
                subs[-1] += [tuple((1 - t) ** 2 * p + 2 * (1 - t) * t * k + t * t * e) for t in np.linspace(0, 1, 13)[1:]]
    return subs


def _mask(subs, x0, y0, w, h, k):
    """The filled area as a font means it: wherever the outline winds round at all."""
    d = np.zeros((h, w + 1), np.int16)
    for s in subs:
        p = (np.array(s, float) - [x0, y0]) * k
        for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
            if ay == by:
                continue
            way = 1
            if ay > by:
                ax, ay, bx, by, way = bx, by, ax, ay, -1
            r = np.arange(max(0, int(np.ceil(ay - .5))), min(h, int(np.ceil(by - .5))))
            np.add.at(d, (r, np.clip(np.ceil(ax + (r + .5 - ay) * (bx - ax) / (by - ay) - .5), 0, w).astype(int)), way)
    return (np.cumsum(d, 1)[:, :w] != 0).astype(np.uint8)


def _polys(m, x0, y0, k):
    found, tree = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    line = lambda c: [[round(float(x) / k + x0, 1), round(float(y) / k + y0, 1)] for x, y in cv2.approxPolyDP(c, 1.1, True)[:, 0]]
    out, place = [], {}
    for i, c in enumerate(found):
        if tree[0][i][3] < 0 and cv2.contourArea(c) > 40:
            place[i] = len(out)
            out.append({"o": line(c), "h": []})
    for i, c in enumerate(found):
        if tree[0][i][3] in place and cv2.contourArea(c) > 60:
            out[place[tree[0][i][3]]]["h"].append(line(c))
    return out


_TT = {}


def outline(text, spec="cairo:900", k=2):
    """{"w", "letters": [{"poly", "i"}], "poly"} of a line, 1000 units to the em, y up, as it is seen from left to right; i: when a letter is read."""
    faces, runs, cur = fonts.stack(spec), [], None
    for c in text:
        cur = fonts.pick(faces, c, cur)
        if runs and runs[-1][0] is cur:
            runs[-1][1] += c
        else:
            runs.append([cur, c])
    rtl, x, parts = any(fonts.is_arabic_char(c) for c in text), 0.0, []
    for f, s in reversed(runs) if rtl else runs:
        if f.path not in _TT:
            t = TTFont(f.path)
            _TT[f.path] = t, t.getGlyphSet()
        t, glyphs = _TT[f.path]
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(f.hb, buf, {})
        last = None
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            pen, name = DecomposingRecordingPen(glyphs), t.getGlyphName(i.codepoint)
            glyphs[name].draw(pen)
            ops = [(o, [(x + (p.x_offset + q[0]) * f.k, (p.y_offset + q[1]) * f.k) for q in a if q is not None]) for o, a in pen.value]
            if ops:
                if parts and last == i.cluster:
                    parts[-1] += ops
                else:
                    parts.append(ops)
                last = i.cluster
            x += p.x_advance * f.k
    flat = [_flat(q) for q in parts]
    pts = np.array([p for q in flat for s in q for p in s])
    if not len(pts):
        raise StudioError(f"Nothing can be drawn of these words: {text!r}")
    x0, y0 = np.floor(pts.min(0)) - 4
    w, h = (np.ceil(pts.max(0) - [x0, y0] + 8) * k).astype(int)
    whole, letters = np.zeros((h, w), np.uint8), []
    for j, q in enumerate(flat):
        m = _mask(q, x0, y0, w, h, k)
        whole |= m
        letters.append({"poly": _polys(m, x0, y0, k), "i": len(flat) - 1 - j if rtl else j})
    whole = cv2.morphologyEx(whole, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return {"w": round(x), "letters": letters, "poly": _polys(whole, x0, y0, k)}


def texts(film):
    """Every line that flies through the film in solid letters."""
    return [t for t in dict.fromkeys([*film["hook"], *film["calm"], film["ask"], film["drop"], *(s["text"] for s in film["stops"]), *film["say"], *(s["text"] for s in film["slams"])]) if t and t.strip()]


# ---------- the works

def draw_works(folder, width=720):
    """The works of film.json as pictures, 9:16, 30 a second. A picture, or a film of another shape, is shown whole on a soft ground of its own colours."""
    folder = Path(folder)
    film = jsonio.load(folder / "film.json")
    shutil.rmtree(folder / "clips", ignore_errors=True)
    (folder / "clips").mkdir()
    w, h, film["frames"] = width, width * 16 // 9, {}
    for q in film["works"]:
        src = (folder / q["file"]).resolve()
        if not src.is_file():
            raise StudioError(f"film.json names a work that is not there: {q['file']}")
        moving = src.suffix.lower() in MOVING
        if moving:
            i = probe(src)
            at = float(q.get("at", 0))
            if at > i["duration"] - .3:
                raise StudioError(f"{q['file']} is {i['duration']:.1f} seconds long, and film.json begins it at {at}")
            size = i["width"], i["height"]
        else:
            size = cv2.imread(str(src)).shape[1::-1]
        if abs(size[0] / size[1] - 9 / 16) < .03:
            look = f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos:in_color_matrix=auto:out_color_matrix=bt601:out_range=pc,crop={w}:{h}"
        else:
            look = (f"[0:v]scale=out_color_matrix=bt601:out_range=pc,format=yuvj444p,split[a][b];[a]scale={w // 8}:{h // 8}:force_original_aspect_ratio=increase,crop={w // 8}:{h // 8},gblur=sigma=9,"
                    f"scale={w}:{h}:flags=bicubic,eq=brightness=-.12[g];[b]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[f];[g][f]overlay=(W-w)/2:(H-h)/2")
        ffmpeg(*(["-ss", at, "-t", CLIP] if moving else []), "-i", src, "-an", "-filter_complex", look + (",fps=30" if moving else "") + ",format=yuvj420p", *([] if moving else ["-frames:v", 1]),
               "-q:v", 3, folder / "clips" / f"{q['name']}-%03d.jpg")
        film["frames"][q["name"]] = len(list((folder / "clips").glob(f"{q['name']}-*.jpg")))
    _write(folder / "film.json", film)
    return film


def _write(f, film):
    """film.json as a person reads it: one line for each thing that belongs together."""
    row = lambda v: "[\n  " + ",\n  ".join(json.dumps(q, ensure_ascii=False) for q in v) + "\n ]" if isinstance(v, list) and v and isinstance(v[0], dict) else json.dumps(v, ensure_ascii=False)
    f.write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {row(v)}" for k, v in film.items()) + "\n}\n", encoding="utf-8")


# ---------- from the project to the film

def plan(brief, works, time, logo=None):
    """A first film.json. What nobody gave is left out: no job, no services and no button are made up."""
    way, cta = brief.get(NAME) or {}, brief.get("cta") or {}
    handle = str(cta.get("handle") or "").strip()
    name = str(brief.get("name") or brief.get("brand") or handle.lstrip("@")).strip()
    if not handle or not name:
        raise StudioError("This film is about a page: give its name and its handle, with --name \"…\" and --cta-handle \"@…\"")
    if not works:
        raise StudioError("There are no works yet. Add the videos and pictures of the page: mfs add P video.mp4 --as work1, mfs add P picture.jpg --as work2, …")
    get = lambda k: way.get(k, WORDS[k])
    pair = lambda lines, first, n: [{"work": works[(first + i) % len(works)]["name"], "text": str(t)} for i, t in enumerate(list(lines)[:n])]
    colours = HEX.findall(str(brief.get("colors") or ""))
    hook = way.get("hook") or ([q.strip() for q in str(brief["headline"]).replace("\n", "|").split("|") if q.strip()] if brief.get("headline") else WORDS["hook"])
    if len(hook) == 1 and len(hook[0]) > 13 and " " in hook[0]:  # one long line would stand small: two that fill the width
        q = hook[0].split()
        k = min(range(1, len(q)), key=lambda i: abs(len(" ".join(q[:i])) - len(" ".join(q[i:]))))
        hook = [" ".join(q[:k]), " ".join(q[k:])]
    calm = [*get("calm"), "", "", ""][:3]
    film = {"name": name, "handle": handle, "job": way.get("job") or str(brief.get("role") or ""), "bio": way.get("bio", ""), "follow": "متابعة", "message": "مراسلة", "cta": cta.get("button", ""),
            "colors": {"main": (colours or ["#7b3aec"])[0], **({"light": colours[1]} if len(colours) > 1 else {})}, "logo": logo,
            "hook": [*hook, ""][:2], "calm": calm, "ask": get("ask"), "drop": get("drop"),
            "stops": pair([*get("stops"), *[""] * 5][:5], 0, 5), "say": [str(s) for s in way.get("say") or [name]][:4], "slams": pair([*get("slams"), *[""] * 4][:4], 5, 4),
            "works": works, "sounds": False, "time": time, "frames": {}}
    return film


def _logo(src, out):
    """Write the logo and say what it is: cut out, or on a ground of its own; its main colour."""
    px = cv2.imread(str(src), cv2.IMREAD_UNCHANGED)
    if px is None:
        raise StudioError("The logo must be a PNG, JPG or WEBP picture")
    if px.ndim == 2:
        px = cv2.cvtColor(px, cv2.COLOR_GRAY2BGR)
    clear = px.shape[2] == 4 and px[..., 3].min() < 128
    hexa = lambda c: "#%02x%02x%02x" % tuple(int(round(float(v))) for v in c[::-1])
    if clear:
        ys, xs = np.where(px[..., 3] > 8)
        px = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cv2.imwrite(str(out), px)
    seen = px[px[..., 3] > 128][:, :3] if clear else px.reshape(-1, px.shape[2])[:, :3]
    return {"opaque": not clear, "color": hexa(seen.mean(0)), "ground": hexa(px[2, 2, :3])}


def works_of(p, way):
    """[{"name", "file", "at"}]: those the brief names, or every picture and film of the project in the order they were added."""
    assets, out = p.data["assets"], []
    asked = way.get("works") or [{"file": k} for k, v in assets.items() if k not in ("logo", "music", "voice") and str(v["file"]).lower().endswith(MOVING + PICTURES)] + [{"file": s["file"]} for s in p.data["sources"]]
    for n, q in enumerate(asked[:12]):
        q = {"file": q} if isinstance(q, str) else q
        f = p.path(assets[q["file"]]["file"]) if q["file"] in assets else p.path(q["file"])
        if not f.is_file():
            raise StudioError(f"The project has no work called {q['file']}. Add it with: mfs add P file --as {Path(q['file']).stem}")
        name = re.sub(r"[^\w-]+", "-", Path(q["file"]).stem, flags=re.A).strip("-") or "work"
        if any(w["name"] == name for w in out):
            name += f"-{n + 1}"
        row = {"name": name, "file": "../" + f.relative_to(p.root).as_posix()}
        if f.suffix.lower() in MOVING:
            row["at"] = q["at"] if "at" in q else round(max(0.0, min(probe(f)["duration"] * .3, probe(f)["duration"] - CLIP)), 2)
        out.append(row)
    return out


def hand_over(p, _analyses=None, say=lambda m: None, library=None):
    """Write everything the engine reads into <project>/pageburst. film.json is made once and then belongs to the person; the rest follows it. Returns (folder, notes)."""
    brief, notes = p.data["brief"], []
    way, out = brief.get(NAME) or {}, p.path(FOLDER)
    if brief.get("aspect") == "16:9":
        raise StudioError("Style 38 is a page in a telephone, drawn upright: 1080 x 1920")
    for d in ("img", "fonts", "out"):
        (out / d).mkdir(parents=True, exist_ok=True)
    own = "music" in p.data["assets"]
    f = out / "film.json"
    if f.exists():
        film = jsonio.load(f)
    else:
        if own:
            song = p.path(p.data["assets"]["music"]["file"])
        else:
            track = way.get("track") or TRACK
            song = next((q for q in [Path(library or "") / f"{track}.mp3"] if library and q.is_file()), None)
            if song is None:
                raise StudioError(f"No music. Add the song with mfs add P song.mp3 --as music, or run scripts/pageburst.sh of the skill, which takes '{track}' out of the library")
        for old in out.glob("music.*"):
            old.unlink()
        x = read_audio(song, 44100, mono=True)
        time = grid(beats.detect(x, 44100), x, 44100, way.get("drop_at"))
        logo = _logo(p.path(p.data["assets"]["logo"]["file"]), out / "img" / "logo.png") if "logo" in p.data["assets"] else None
        film = plan(brief, works_of(p, way), time, logo)
        film["sounds"] = bool(way.get("sounds", not own))
        shutil.copy(song, out / f"music{Path(song).suffix.lower()}")
        jsonio.save(out / "music.json", {"start": time["start"], "level": -15})
        _write(f, film)
        notes += [f"Music: {'their own song, no sounds over it' if own else song.stem + ' from the library, with its sounds'}. {60 / time['step']:.0f} beats a minute; the film begins at {time['start']:.2f} s of it, the burst falls on {time['drop']:.2f} s. Not the right place? \"drop_at\" in the brief, then delete film.json",
                  f"{len(film['works'])} works" + ("" if len(film["works"]) >= 9 else ": with fewer than 9 some squares show the same one twice"),
                  "film.json is a first draft: write stops, say and slams for this page, choose \"at\" for each work, then run this again"]
        if not way.get("say"):
            notes.append("say holds only the name: put up to four services there, those the person named")
    say("letters")
    lines = texts(film)
    drawn = jsonio.load(out / "glyphs.json") if (out / "glyphs.json").exists() else {}
    jsonio.save(out / "glyphs.json", {t: drawn.get(t) or outline(t) for t in lines})
    for w in (700, 900):
        for script, short in (("arabic", "ca"), ("latin", "cl")):
            shutil.copy(fonts.face("cairo", script, w).path, out / "fonts" / f"{short}{w // 100}.ttf")
    say("works")
    film = draw_works(out)
    known = {q["name"] for q in film["works"]}
    if lost := [s["work"] for s in film["stops"] + film["slams"] if s["work"] not in known]:
        raise StudioError(f"stops or slams name a work that is not in works: {', '.join(lost)}")
    jsonio.save(out / "said.json", {"lines": [], "seconds": film["time"]["end"]})
    return out, notes


def picture(p, analyses, width):
    from .menu import sample
    return sample(NAME, width)


if __name__ == "__main__":  # python -m mfs_core.pageburst <folder> 1440: the works larger, for the final
    draw_works(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 720)
