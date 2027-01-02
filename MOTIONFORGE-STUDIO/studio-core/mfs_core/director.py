"""The automatic editor: analysis + style + brief -> a complete, valid, editable timeline.

brief (every field optional):
  aspect "9:16" | "4:5" | "1:1" | "16:9"      style   a name from shared-assets/styles
  headline  shown first, behind the person     keywords  [..] shown behind the person when they are said
  name, role   name bar                        cta {"headline", "button", "handle"}   end card
  badge     offer text such as "خصم 50%"       max_duration  seconds
  behind    "overlap" (the person covers part of the type) | "clear" (on the layer behind, but never touched by the person)
  products  what is for sale, for the styles that show it: [{"asset": "photo1"}, ..] or [{"body": "#c0c4cc", "screen": ["#..", "#.."]}, ..]
  call      text of the incoming call: {"title", "subtitle"}
  In the "scene" style, headline and keywords may be written "thin words|HEAVY WORDS".
  In the "collage" style also: place "area|building" shown when it is said, colors "#type,#background" of the brand,
            chat ["..", ".."] lines on the phone when the speaker asks people to get in touch.
  In the "brand_motion" style also: colors "#main,#second" of the brand, place, brand (the name shown when there is no logo asset),
            footer (one line at the foot of every scene, such as the account), things "no" to leave out the studio's 3D pictures.
  In the "app_pop" style also: colors "#main" of the brand, scenes [{"say": "words the scene opens with", "kind": ..}, ..] (see pop_director).
  In the "space" style also: scenes [{"say": "words the scene opens with", "kind": ..}, ..] (see space_director).
  In the "agency" style also: colors "#main" of the brand, scenes [{"say": "words the scene opens with", "kind": ..}, ..] (see agency_director).
  In the "halftone" style also: colors, brand, person "bust" | "full", scenes [{"say", "kind", "lines", ..}, ..], cta with note, items, price, unit (see halftone_director).
  In the "world" style also: colors, brand, scenes [{"say": "words the scene opens with", "kind": ..}, ..] (see world_director).
  In the "app3d" style also: colors, brand, app {"items", "circles", "glass", "wall", "neon", "tag", "sound": "music", ..} (see app3d_director).
  In the "magazine" style also: colors, brand, magazine {"title", "sub"}, scenes [{"say", "show", "lines", ..}, ..] (see magazine_director).
  In the "poem" style also: colors, poem {"scenes", "lines", "sound", "hits"} (see poem_director).
  In the "journey" style also: colors, journey {"places", "lines", "verses", "sound", "hits"} (see journey_director).
  In the "tower" style also: colors, tower {"lines", "refrain", "sound", "echo"} (see tower_director).
  In the "duo" style also: colors, pictures [{"asset" or "big", "say", "layout", "label", "for", "from", "fit", "proof", "mark", "hide"}, ..] (see duo_director).
  In the "tale" style also: colors, pictures, tale {"hero", "scenes", "lines", "question", "answer", "steps", "sound"} (see tale_director).
  In the "reel" style also: colors, reel {"objects": [{"say", "photo"}, ..], "sound", "music"} (see reel); in "clippings" and "depth" the same as clippings {..} and depth {..}; in "room": colors, room {"objects", "sound", "music", "size"} (see room); in "neon" and "glass": colors, neon {..} or glass {"objects", "sound", "music", "size"} (see neon, glass); in "rope": colors, rope {"objects", "sound", "music"} (see rope); in "door": colors, door {"word", "objects", "sound", "music"} (see door); in "oldbook": colors, oldbook {"objects", "sound", "music", "panel"} (see oldbook); in "pageburst": colors, name, cta, pageburst {"works", "say", "stops", ..} (see pageburst).
  parts     [[from, to], ..] seconds of the footage to use, for a short version of a long recording
  order     [["s1", from, to], ..] what is said, in the order of the film; written by mfs tidy (see speech_cut)
  clean     [{"source": "s1", "box": [left, top, right, bottom], "edge": [[x, y], ..]}, ..] takes a burned-in title off footage
            from a camera that stands still; pixels of the footage, edge = a line under it such as the front of a shelf
  music     "auto" (synthesised) | "none"      or add a music file as the project asset "music"
"""
import re

import numpy as np

from mfs_audio import beats, synth
from mfs_comp import placement
from mfs_footage import editing
from mfs_footage.speech import is_arabic
from mfs_render.render import Renderer
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.animate import CONTAINED
from mfs_type.layout import direction, fit_size

from . import jsonio, paths
from .errors import StudioError
from .media import read_audio

PAUSE = 0.4  # the longest silence left in a film whose speech was put in order; a longer one is cut down to 0.3
ASPECT = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
STOP = set("""و في من على عن الى إلى هذا هذه هذي ذلك التي الذي اللي هو هي هم انا أنا انت أنت نحن احنا كان كانت يكون مع او أو ثم لكن بس لان لأن اذا إذا كل بعد قبل
الاول الأول الاولى الثاني الثانية الثالث الثالثة الرابع الخامس الاخير الأخير اول أول ثاني ثالث اغلب أغلب بعض حتى واحد اثنين ثلاثة راح رح مو ما لا لم لن قد يا اي أي شي شيء هاي هناك هنا اليوم جدا جداً كلش بكم لكم عليكم اهلا أهلا وسهلا مرحبا السلام
the a an and or but so of to in on at for with from by is are was were be been it this that these those i you he she we they my your his her our their
not no do does did have has had will would can could should just very here there what when how why who if then than as about into out up down all most
one two three first second third last next every some many much hello hi welcome today now going get make tell""".split())
PUNCT = "،؛؟.,!?:;…\"'«»()[]"


def styles():
    return {p.stem: jsonio.load(p) for p in sorted(paths.STYLES.glob("*.json"))}


def norm(w):
    w = re.sub(r"[\u064b-\u0652\u0640]", "", w.strip(PUNCT).lower())
    return re.sub("[أإآ]", "ا", w).replace("ى", "ي").replace("ة", "ه")


STOP_N = {norm(w) for w in STOP}


def choose_style(analyses, brief):
    """A sensible default when no style was asked for."""
    if brief.get("badge"):
        return "product_ad"
    words = sum(len(a["speech"]["words"]) for a in analyses)
    dur = sum(a["info"]["duration"] for a in analyses)
    if not words:
        return "cinematic"
    if dur > 90:
        return "podcast"
    return "viral" if words / max(dur, 1) > 1.2 else "minimal"


# --- cutting ------------------------------------------------------------------------------------

def _split(a, b, words, limit):
    """Split a long take at word starts, so the framing can change."""
    out, at = [], a
    while b - at > limit * 1.35:
        opts = [w["s"] - 0.03 for w in words if at + limit * 0.6 < w["s"] - 0.03 < min(at + limit * 1.3, b - 0.7)]
        if not opts:
            break
        cut = min(opts, key=lambda s: abs(s - at - limit))
        out.append([at, cut])
        at = cut
    return [*out, [at, b]]


def cut(analyses, st, brief, size, fps, beat):
    pace, segs, total = st["pace"], [], 0
    limit = brief.get("max_duration")
    spoken = any(a["speech"]["words"] for a in analyses)
    order = brief.get("order") if spoken else None
    by, tight = {a["id"]: a for a in analyses}, min(pace["max_pause"], PAUSE) if order else pace["max_pause"]
    if order and (gone := {q[0] for q in order} - set(by)):
        raise StudioError(f"The order of the speech names footage the project does not have: {', '.join(sorted(gone))}. Make it again with mfs tidy")
    for a, only in [(by[q[0]], [q[1:]]) for q in order] if order else [(a, None) for a in analyses]:
        info, sp = a["info"], a["speech"]
        if spoken:
            keep = [(0, info["duration"])] if brief.get("pauses") == "keep" else editing.keep_ranges(sp, info["duration"], tight)
            if not keep:
                continue
            if parts := only or brief.get("parts"):  # only these seconds of the footage
                keep = [(max(s, p), min(e, q)) for p, q in parts for s, e in keep if min(e, q) - max(s, p) > 0.15]
            if only:  # a rest without a word in it, beside something that was left out
                keep = [(s, e) for s, e in keep if any(s <= (w["s"] + w["e"]) / 2 < e for w in sp["words"])]
            keep = [r for s, e in keep for r in _split(s, e, sp["words"], pace["max_shot"])]
        else:
            shot = pace["shot"]
            if beat:  # whole number of beats per shot, so every cut lands on one
                shot = max(1, round(shot / beat)) * beat
            want = (limit or min(30, info["duration"] * 0.7 * len(analyses))) / len(analyses)
            keep = editing.silent_ranges(a["scan"], info["duration"], fps, want, shot)
        for s, e in keep:
            f0, f1 = round(s * fps), min(round(e * fps), info["frames"])
            if beat and not spoken:
                f1 = min(info["frames"], f0 + round((round((total + f1 - f0) / fps / beat) * beat) * fps) - total)
            if f1 - f0 < 4:
                continue
            if limit and total + f1 - f0 > limit * fps:
                if segs and spoken:
                    return segs
                f1 = f0 + int(limit * fps) - total
                fits = [w["e"] for w in sp["words"] if s <= w["s"] and round((w["e"] + 0.1) * fps) <= f1]
                if fits:  # end after a whole word
                    f1 = round((fits[-1] + 0.1) * fps)
                if f1 - f0 < 4:
                    return segs
            i = len(segs)
            joined = bool(segs) and segs[-1]["source"] == a["id"] and segs[-1]["out"] == f0
            keys, crop = editing.framing(a["faces"], f0, f1, info["width"], info["height"], *size, fps)
            z = pace["alt_zoom"] if i % 2 else 1.0
            segs.append({"source": a["id"], "in": f0, "out": f1, "start": total, "frame_keys": keys, "crop": [round(c, 2) for c in crop],
                         "zoom": [z, round(z + pace["push"], 3)], "punch": pace["punch"] if i and not joined else 0})
            total += f1 - f0
    if not segs:
        raise StudioError("Nothing usable was found in the footage: no speech and no shot long enough")
    return segs


def words_on_timeline(segs, analyses, fps):
    """Every kept word with its time in the finished video."""
    by = {a["id"]: a for a in analyses}
    out = []
    for s in segs:
        a, b, off = s["in"] / fps, s["out"] / fps, s["start"] / fps - s["in"] / fps
        for w in by[s["source"]]["speech"]["words"]:
            if a <= (w["s"] + w["e"]) / 2 < b:
                out.append({"w": w["w"], "s": round(max(w["s"], a) + off, 3), "e": round(min(w["e"], b) + off, 3)})
    return out


# --- captions -----------------------------------------------------------------------------------

def group_words(words, max_words, max_chars=26, gap=0.25):
    """Break at pauses and sentence ends, so a caption does not run from one sentence into the next."""
    groups, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= max_words or w["s"] - cur[-1]["e"] > gap or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > max_chars
                    or cur[-1]["w"][-1] in ".!?؟"):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        nxt = groups[i + 1][0]["s"] if i + 1 < len(groups) else g[-1]["e"] + 0.6
        out.append({"s": g[0]["s"], "e": round(min(nxt, max(g[-1]["e"] + 0.35, g[0]["s"] + 0.5)), 3),
                    "words": [{**w, "w": w["w"].strip("،؛.,;:…\"")} for w in g]})
    return out


def _face_boxes(segs, analyses, fps, size, t0=0.0, t1=1e9):
    """Whole heads ([left, top, right, bottom], hair included) in output pixels between two moments."""
    from mfs_comp.stack import crop_matrix
    by, out = {a["id"]: a for a in analyses}, []
    for s in segs:
        info = by[s["source"]]["info"]
        for f in by[s["source"]]["faces"]:
            if s["in"] <= f["f"] < s["out"] and t0 - 0.2 <= (s["start"] + f["f"] - s["in"]) / fps <= t1 + 0.2:
                m, _ = crop_matrix(s, f["f"] - s["in"], info["width"], info["height"], *size)
                x, y, w, h = f["box"]
                y, h = y - 0.45 * h, 1.45 * h  # the detector's box starts at the eyebrows
                out.append([x * m[0, 0] + m[0, 2], y * m[1, 1] + m[1, 2], (x + w) * m[0, 0] + m[0, 2], (y + h) * m[1, 1] + m[1, 2]])
    return out


def captions(words, st, segs, analyses, fps, size, end):
    c, (w, h) = st["captions"], size
    u = min(w, h)
    groups = [g for g in group_words(words, c["max_words"]) if g["s"] < end]
    for g in groups:
        g["e"] = min(g["e"], end)
    fs = c["size"] * u
    heads = _face_boxes(segs, analyses, fps, size)
    low = float(np.percentile([b[3] for b in heads], 90)) / h if heads else 0.0
    y = min(max(0.70, low + 0.02 + 1.1 * fs / h), 1 - placement.SAFE["bottom"] - 1.1 * fs / h)
    # One direction for the whole video: a group of only "16GB 24GB" still follows the Arabic around it.
    base = "rtl" if sum(is_arabic(w["w"]) for w in words) * 2 >= len(words) else "ltr"
    return {"id": "captions", "type": "captions", "start": 0.0, "end": end, "groups": groups, "dir": base, "font": st["fonts"]["body"], "size": round(fs, 1),
            "x": w / 2, "y": round(y * h, 1), "width": round(w * 0.84), "color": st["palette"]["text"], "line_height": 1.25,
            "word_space": 0.26 + 0.9 * c["style"].get("stroke", {}).get("width", 0), "anim_in": c["anim_in"], "reveal": c["reveal"], "highlight": c["highlight"], **c["style"]}


# --- headline moments ---------------------------------------------------------------------------

def pick_keywords(words, count):
    """Content words worth showing big: long, not everyday words, spread over the video."""
    seen, score = {}, []
    for i, w in enumerate(words):
        n = norm(w["w"])
        seen[n] = seen.get(n, 0) + 1
        if len(n) < 4 or n in STOP_N or not any(c.isalpha() for c in n):
            continue
        v = min(len(n), 9) + (2 if i and norm(words[i - 1]["w"]) in ("the", "السر", "سر", "اهم", "افضل", "best") else 0) + (1.5 if w["w"][-1] in ".!؟?" else 0)
        score.append([v, i])
    out = []
    for v, i in sorted(score, key=lambda x: -x[0]):
        if len(out) == count:
            break
        w = words[i]
        if all(abs(w["s"] - o["s"]) > 2.2 for o in out) and norm(w["w"]) not in {norm(o["w"]) for o in out}:
            out.append(w)
    return sorted(out, key=lambda w: w["s"])


def hero_moments(words, brief, st, end):
    """[(text, start, end)] without overlaps."""
    out, busy = [], 0.0
    if brief.get("headline"):
        t1 = min(end, 2.6)
        out.append((brief["headline"], 0.15, t1))
        busy = t1 + 0.2
    asked = brief.get("keywords") or []
    moments = []
    for k in asked:
        first = norm(k.split()[0])
        hit = next((w for w in words if norm(w["w"]) == first and w["s"] >= busy), None) or \
            next((w for w in words if first in norm(w["w"]) and w["s"] >= busy), None)
        if hit:
            moments.append((k, hit["s"]))
    if asked and len(moments) < len(asked):  # not said aloud: spread the rest evenly
        rest = [k for k in asked if k not in {m[0] for m in moments}]
        moments += [(k, busy + (end - busy) * (i + 0.3) / len(rest)) for i, k in enumerate(rest)]
    if not asked:
        moments = [(w["w"].strip(PUNCT), w["s"]) for w in pick_keywords(words, st["hero"]["count"])]
    moments.sort(key=lambda m: m[1])
    for i, (k, t) in enumerate(moments):
        stop = min(end, t + 1.9, moments[i + 1][1] - 0.1 if i + 1 < len(moments) else end)
        if t >= busy and stop - t >= 0.7:
            out.append((k, round(t, 3), round(stop, 3)))
            busy = stop
    return out


def _mattes(r, t0, t1, n=6):
    """Mattes as they appear in the output picture during a moment. n=None: every frame."""
    if n is None:
        return [al for _, _, al in r.plates(int(t0 * r.fps), min(int(np.ceil(t1 * r.fps)) + 1, r.tl["duration_frames"]), force_matte=True)]
    out = []
    for t in np.linspace(t0, max(t0, t1 - 0.05), n):
        f = min(int(t * r.fps), r.tl["duration_frames"] - 1)
        out.append(next(iter(r.plates(f, f + 1, force_matte=True)))[2])
    return out


def add_heroes(project, tl, moments, st, analyses, cap, optional, say):
    """Place each moment behind the person where it can be read, otherwise in front but clear of face and captions.

    optional: moments the studio picked itself. Those are dropped when there is no good place for them.
    """
    w, h = tl["canvas"]["w"], tl["canvas"]["h"]
    H, fps = st["hero"], tl["canvas"]["fps"]
    r = Renderer(project, tl, 270 if w < h else 480)
    clear = project.data["brief"].get("behind", st.get("behind", "overlap")) == "clear"
    back, front, notes = [], [], []
    for i, (text, a, b) in enumerate(moments):
        for s in tl["segments"]:  # matte only what the moment shows
            if s["start"] < b * fps and s["start"] + T.length(s) > a * fps:
                r.store.ensure(s["source"], project.path("work", f"{s['source']}.mp4"), r.info(s["source"]), s["in"], s["out"], say)
        if direction(text) == "ltr" and st["fonts"]["display"].split("/")[-1].strip().split(":")[0] in ("anton", "bebas-neue"):
            text = text.upper()
        base = {"id": f"hero-{i + 1}", "type": "text", "text": text, "font": st["fonts"]["display"], "start": a, "end": b, "line_height": 1.0,
                "anim_in": H["anim_in"], "anim_out": H["anim_out"], "stagger": H["stagger"], **H["style"]}
        if clear:
            base.update({k: CONTAINED.get(base[k], base[k]) for k in ("anim_in", "anim_out")})
        mattes = _mattes(r, a, b, None if clear else 6)
        person = float(np.mean([m.mean() for m in mattes]))
        if clear and person > 0.01 and (spot := placement.place_clear(text, base["font"], mattes, w, h, stroke=H["style"].get("stroke", {}).get("width", 0))):
            back.append({**base, **spot, "clear": True})
            notes.append(f"'{text}' is on the layer behind the person and never touches them")
            continue
        spot = None if clear else placement.place_behind(text, base["font"], mattes, w, h) if person > 0.01 else None
        if spot:
            vis = {k: spot.pop(k) for k in ("visible", "worst_word")}
            back.append({**base, **spot})
            notes.append(f"'{text}' is behind the person, {vis['visible']:.0%} visible")
            continue
        avoid = _face_boxes(tl["segments"], analyses, fps, (w, h), a, b)
        if cap:
            avoid.append([0, cap["y"] - 1.45 * cap["size"], w, h])
        why = "there is no person in the picture" if person <= 0.01 else "there is no free room behind the person" if clear else "it could not be read behind the person"
        if spot := placement.place_front(text, base["font"], w, h, avoid):
            front.append({**base, **spot})
            notes.append(f"'{text}' is in front, clear of the face: {why}")
        elif (text, a) in optional:
            notes.append(f"'{text}' was left out: no free place that keeps the face clear")
        else:
            size = fit_size(text, base["font"], w * 0.84, h * 0.09, 1.0)
            front.append({**base, "size": round(size, 1), "x": w / 2, "y": round(h * 0.15, 1), "width": round(w * 0.86)})
            notes.append(f"'{text}' was asked for but has no free place; it may touch the face. Check it in the preview")
    return back, front, notes


def ink_on(fill, pal):
    """The palette's light or dark colour, whichever reads better on a fill."""
    from mfs_qc.checks import _rgb, contrast
    return max((pal["text"], pal["bg"]), key=lambda c: contrast(_rgb(c), _rgb(fill)))


# --- graphics -----------------------------------------------------------------------------------

def graphics(st, brief, tl, end, body_end, levels, rtl):
    """Returns (behind, front) graphic layers."""
    w, h = tl["canvas"]["w"], tl["canvas"]["h"]
    u, pal, F = min(w, h), st["palette"], st["fonts"]
    back, front = [], []
    want = list(st["graphics"])
    if brief.get("badge") and "badge" not in want:
        want.append("badge")
    if brief.get("name") and "lower_third" not in want:
        want.append("lower_third")
    for g in want:
        L = {"id": g.replace("_", "-"), "start": 0.0, "end": end}
        if g == "progress_bar":
            front.append({**L, "type": g, "x": 0, "y": 0, "h": round(u * 0.011), "color": pal["accent"], "track": "#ffffff30", "side": "right" if rtl else "left"})
        elif g == "burst":
            for x in [x for x in tl["layers"] if x["id"].startswith("hero")]:
                back.append({**L, "id": f"burst-{x['id']}", "type": g, "start": x["start"], "end": min(end, x["start"] + 0.6), "x": x["x"], "y": x["y"],
                             "r": round(u * 0.52), "count": 16, "color": pal["accent"]})
        elif g in ("dust", "sparks", "confetti"):
            lay = {**L, "type": "particles", "kind": g, "seed": 7, "colors": [pal["accent"], pal["text"], pal["accent2"]]}
            if g == "dust":
                back.append({**lay, "count": 55, "opacity": 0.7})
            elif g == "sparks":
                for x in [x for x in tl["layers"] if x["id"].startswith("hero")]:
                    back.append({**lay, "id": f"sparks-{x['id']}", "start": x["start"], "end": min(end, x["start"] + 1.0), "count": 46, "x": x["x"], "y": x["y"]})
            elif brief.get("badge") or brief.get("cta"):
                t = body_end if brief.get("cta") else max(0, end - 2.5)
                front.append({**lay, "count": 90, "start": t, "end": end})
        elif g == "light_leak":
            for i, t in enumerate(np.arange(1.5, max(1.6, end - 1.5), 6.0)):
                front.append({**L, "id": f"light-leak-{i + 1}", "type": g, "start": float(t), "end": float(min(end, t + 1.6)), "opacity": 0.35, "colors": [pal["accent"], pal["accent2"]]})
        elif g in ("border", "corners"):
            front.append({**L, "type": "frame", "kind": g, "color": pal["accent"], "margin": round(u * 0.045), "stroke": round(u * 0.004) + 1, "len": round(u * 0.08), "opacity": 0.85})
        elif g == "waveform" and levels:
            front.append({**L, "type": g, "end": body_end, "levels": levels, "rate": tl["canvas"]["fps"], "w": round(u * 0.36), "h": round(u * 0.09), "x": w / 2, "y": round(h * 0.815), "color": pal["accent"]})
        elif g == "lower_third" and brief.get("name"):
            a = min(1.0, end * 0.1) if not brief.get("headline") else min(2.8, end * 0.4)
            m = round(u * 0.06)
            front.append({**L, "type": g, "start": a, "end": min(body_end, a + 3.5), "x": w - m if rtl else m, "y": round(h * 0.60), "side": "right" if rtl else "left",
                          "title": brief["name"], "subtitle": brief.get("role", ""), "font": F["display"], "font2": F["body"], "size": round(u * 0.05), "accent": pal["accent"], "color": pal["text"], "panel": pal["bg"] + "e0"})
        elif g == "badge" and brief.get("badge"):
            a = min(1.2, end * 0.2)
            front.append({**L, "type": g, "start": a, "end": body_end, "x": round(w * (0.26 if rtl else 0.74)), "y": round(h * 0.60), "text": brief["badge"], "font": F["display"], "size": round(u * 0.062), "fill": pal["accent"], "color": ink_on(pal["accent"], pal), "tilt": -7})
    return back, front


# --- the whole thing ----------------------------------------------------------------------------

def direct(project, analyses, say=lambda m: None):
    """Returns (timeline, notes explaining the choices)."""
    brief, notes = project.data["brief"], []
    known = styles()
    name = brief.get("style") or ("brand_motion" if project.blank else choose_style(analyses, brief))
    if name not in known:
        raise StudioError(f"Unknown style '{name}'. Available: {', '.join(known)}")
    if known[name].get("directing") == "reel":
        raise StudioError("Style 29 (reel) is made by the reel tool, which comes with the skill. Hand it the voice with: mfs reel <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "clippings":
        raise StudioError("Style 30 (clippings) is made by the clippings tool, which comes with the skill. Hand it the voice with: mfs clippings <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "depth":
        raise StudioError("Style 31 (depth) is made by the depth tool, which comes with the skill. Hand it the voice with: mfs depth <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "room":
        raise StudioError("Style 32 (room) is made by the room tool, which comes with the skill. Hand it the film with: mfs room <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "pageburst":
        raise StudioError("Style 38 (pageburst) shows a page on the beats of its music and is drawn by the engine that comes with the skill. Hand it the film with: mfs pageburst <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "oldbook":
        raise StudioError("Style 37 (oldbook) is made by the paper collage kit, which comes with the skill. Hand it the film with: mfs oldbook <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "door":
        raise StudioError("Style 36 (door) is made by the tool of the two worlds, which comes with the skill. Hand it the film with: mfs door <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "rope":
        raise StudioError("Style 35 (rope) is made by the rope tool, which comes with the skill. Hand it the film with: mfs rope <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "glass":
        raise StudioError("Style 34 (glass) is made by the glass tool, which comes with the skill. Hand it the film with: mfs glass <project>. For another style: mfs edit <project> --style <number>")
    if known[name].get("directing") == "neon":
        raise StudioError("Style 33 (neon) is made by the neon tool, which comes with the skill. Hand it the film with: mfs neon <project>. For another style: mfs edit <project> --style <number>")
    if project.blank and known[name].get("directing") not in ("brand_motion", "app_pop", "world", "app3d", "poem", "magazine", "journey", "diorama", "tower", "tale"):
        raise StudioError(f"Style '{name}' needs footage. A film from a voice alone is made in style 14 (brand_motion), 15 (app_pop), 18 (world), 20 (app3d), 21 (poem), 22 (magazine), 23 (journey), 24 (diorama), 25 (tower), 27 (tale) or, with mfs reel, mfs clippings, mfs depth, mfs room, mfs neon, mfs glass, mfs rope, mfs door and mfs oldbook, 29 (reel), 30 (clippings), 31 (depth), 32 (room), 33 (neon), 34 (glass), 35 (rope), 36 (door) and 37 (oldbook)")
    if known[name].get("directing") == "screen":
        raise StudioError("Style 26 (screen) is made by the screen tool, which comes with the skill. Hand it the speech with: mfs screen <project>. For another style: mfs edit <project> --style <number>")
    if brief.get("behind", "overlap") not in ("overlap", "clear"):
        raise StudioError("behind must be overlap or clear")
    if brief.get("aspect", "9:16") not in ASPECT:
        raise StudioError(f"Unknown aspect '{brief['aspect']}'. Available: {', '.join(ASPECT)}")
    st, size, fps = known[name], ASPECT[brief.get("aspect", "9:16")], project.fps
    notes.append(f"Style: {name}" + ("" if brief.get("style") else " (chosen automatically)"))

    # music first, because cuts and entrances can follow it
    choice, m, beat_times, beat = brief.get("music", "auto"), None, [], None
    if "music" in project.data["assets"]:
        b = beats.detect(read_audio(project.path(project.data["assets"]["music"]["file"]), 44100, mono=True), 44100)
        m = {"asset": "music", "gain_db": st["music"]["gain_db"], "offset": 0}
        if b["confidence"] > 0.15:
            m["offset"], beat, beat_times = b["beats"][0], 60 / b["bpm"], [t - b["beats"][0] for t in b["beats"]]
            notes.append(f"Your music: {b['bpm']:.0f} BPM, synced")
        else:
            notes.append("Your music has no steady beat, so nothing was synced to it")
    elif choice == "auto":
        m = {**st["music"]}
        beat = 60 / synth.MOODS[m["mood"]][0]
        beat_times = [i * beat for i in range(2000)]
        notes.append(f"Synthesised {m['mood']} music bed")

    if st.get("directing") == "scene":
        from . import scene_director
        return scene_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "collage":
        from . import collage_director
        return collage_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "brand_motion":
        from . import brand_director
        return brand_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "app_pop":
        from . import pop_director
        return pop_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "space":
        from . import space_director
        return space_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "agency":
        from . import agency_director
        return agency_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "halftone":
        from . import halftone_director
        return halftone_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "app3d":
        from . import app3d_director
        return app3d_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "poem":
        from . import poem_director
        return poem_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "journey":
        from . import journey_director
        return journey_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "diorama":
        from . import diorama_director
        return diorama_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "tower":
        from . import tower_director
        return tower_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "tale":
        from . import tale_director
        return tale_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "magazine":
        from . import magazine_director
        return magazine_director.direct(project, analyses, st, name, size, m, notes, say)
    if st.get("directing") == "world":
        from . import world_director
        return world_director.direct(project, analyses, st, name, size, m, notes, say)
    # "thin|HEAVY" is the scene style's way of writing; here it is one phrase
    brief = {**brief, **{k: brief[k].replace("|", " ") for k in ("headline",) if brief.get(k)},
             "keywords": [k.replace("|", " ") for k in brief.get("keywords") or []]}
    tl = T.new(*size, fps, name)
    tl["segments"] = segs = cut(analyses, st, brief, size, fps, beat)
    cta = brief.get("cta")
    body = T.length(segs[-1]) + segs[-1]["start"]
    if cta:
        segs[-1]["hold"] = round(2.8 * fps)
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    source = sum(a["info"]["duration"] for a in analyses)
    notes.append(f"{len(segs)} cuts, {source:.1f}s of footage became {end:.1f}s")
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": st["background_fx"]},
                    {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0.15, **st.get("subject", {})}]
    tl["audio"]["music"] = m

    words = words_on_timeline(segs, analyses, fps)
    text = " ".join([brief.get("headline", ""), *(w["w"] for w in words)])
    rtl = direction(text) == "rtl"

    def snap(t):
        near = min(beat_times, key=lambda b: abs(b - t), default=t)
        return round(near, 3) if abs(near - t) <= 0.09 and near >= 0 else t
    moments = [(k, snap(a), b) for k, a, b in hero_moments(words, brief, st, body_end)]
    cap = captions(words, st, segs, analyses, fps, size, body_end) if words else None
    asked = {brief.get("headline"), *(brief.get("keywords") or [])}
    optional = {(k, a) for k, a, _ in moments if k not in asked}
    back, front, why = add_heroes(project, tl, moments, st, analyses, cap, optional, say)
    notes += why
    tl["layers"] += back + front  # visible to graphics() for alignment, re-stacked below
    lv = None
    if "waveform" in st["graphics"] and words:
        n = int(body_end * 48000)
        from mfs_audio.mix import voice_stem
        lv = beats.levels(voice_stem(tl, lambda s: read_audio(project.path("work", f"{s}.wav"), 48000), n).mean(1), 48000, fps)
    g_back, g_front = graphics(st, brief, tl, end, body_end, lv, rtl)
    video, person = tl["layers"][:2]
    layers = [video, *g_back, *back, person, *[x for x in g_front if x["type"] in ("light_leak", "frame")]]
    tr = st["transition"]
    cuts = [s["start"] / fps for s in segs[1:]]
    if tr:
        for i, c in enumerate(cuts[tr["every"] - 1::tr["every"]]):
            a, b = c - tr["time"] / 2, c + tr["time"] / 2
            if a > 0 and b < body_end:
                layers.append({"id": f"transition-{i + 1}", "type": "transition", "kind": tr["kind"], "start": round(a, 4), "end": round(b, 4), "color": tr.get("color", "#ffffff")})
    layers += [x for x in g_front if x["type"] not in ("light_leak", "frame", "particles")] + front
    if cap:
        layers.append(cap)
    if cta:
        layers.append({"id": "end-card", "type": "end_card", "start": round(body_end, 4), "end": end, "headline": cta.get("headline", ""), "button": cta.get("button", ""),
                       "handle": cta.get("handle", ""), "logo": "logo" if "logo" in project.data["assets"] else None, "font": st["fonts"]["display"], "font2": st["fonts"]["body"],
                       "bg": st["palette"]["bg"], "bg2": st["palette"]["accent"] + "26", "color": st["palette"]["text"], "accent": st["palette"]["accent"],
                       "button_text": ink_on(st["palette"]["accent"], st["palette"])})
    layers += [x for x in g_front if x["type"] == "particles"]
    tl["layers"], aside = layers, None
    if st.get("directing") == "duo":
        from . import duo_director
        aside = duo_director.add(project, tl, analyses, st, brief, words, body_end, notes)
        layers = tl["layers"]

    fx, s = duo_director.sounds(aside) if aside else [], st["sfx"]
    if s["hero"]:
        fx += [{"t": x["start"], "name": s["hero"], "gain_db": -9} for x in layers if x["id"].startswith("hero-")]
    if s["cut"]:
        on = [(x["start"] + x["end"]) / 2 for x in layers if x["type"] == "transition"]
        fx += [{"t": round(t, 3), "name": s["cut"], "gain_db": -14} for t in on]
    if cta:
        fx.append({"t": round(body_end, 3), "name": "whoosh", "gain_db": -10})
        fx.append({"t": round(min(end, body_end + 0.55), 3), "name": "ding", "gain_db": -14})
    tl["audio"]["sfx"] = sorted(fx, key=lambda e: e["t"])
    return tl, notes
