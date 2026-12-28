"""Automatic editor for the 3D app film ("directing": "app3d"): a voice, or a piece of music alone, becomes the five scenes of mfs_motion.app3d.

The brief's "app" (every field optional):
  items     up to three things on the phone, the camera flies to each when it is said: {"name", "asset", "color": "#rrggbb" or [light, dark], "say"}
  circles   up to three round pictures (people, branches, categories): {"name", "asset", "box": [middle x, top, width] of the face in parts of the picture, "say"}
  glass     1-3 words round the glass icon        wall   [title, word in the box, "the big claim"]        neon   1-3 lit words, the last one golden
            a word is a text, or {"text": "50%", "say": "خمسين"} when it is said differently
  tag       the line under the logo at the end     brand_say   the word on which the camera circles the logo (the brand's name)
  hello     [small line, large line]    note   [title, line]    buttons   [main, second]    sections   [[name, line], ..]    tiles   [assets]    outline   up to three words
            texts of the app itself. Nothing in them is invented: what the brief does not give stays empty
  sound     "music": the recording of the project is music and nobody speaks: the scenes change on its hits
Also: colors "#main[,#second]", brand, cta {"headline", "handle"}, length, and the asset "logo".
"""
import itertools

import numpy as np

from mfs_audio import beats
from mfs_footage.speech import is_arabic
from mfs_motion import app3d as S
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from .errors import StudioError
from .media import read_audio
from .scene_director import _find

LENGTH = 15.5
LEAST = (3.2, 1.0, 1.4, 1.5, 2.2)  # seconds each scene needs
SHARE = (4.33 / 15.5, 6.45 / 15.5, 9.27 / 15.5, 13.03 / 15.5)  # where the scenes change in a film to music
# the words of a scene in a film to music, as parts of it
INSIDE = {"glass": (.05, .28, .55), "wall": (.03, .18, .32), "neon": (.0, .15, .475)}
# effects on the film's own clock (from the way round the logo on): second, name, dB
EFFECTS = """5.56 fly_through -6|5.76 click -9|5.98 tumble -10|6.11 impact -12|6.14 shimmer -16|6.20 tick -13|6.27 tick -13|6.34 tick -13|6.41 tick -14
6.84 reverse -12|6.86 boom -7|6.86 glass -19|7.06 letters -15|7.20 tumble -13|7.47 swing_in -12|8.05 swing_in -12|8.50 whoosh -11
8.62 white_flash -14|8.68 letters -12|9.10 draw_line -11|9.24 snap -11|9.72 fly_through -6|9.86 impact -11|10.32 light_sweep -10|10.40 impact -9|10.42 focus -14|10.76 whip_in -7
10.95 tube -9|10.96 impact -10|11.54 whip_in -10|11.66 snap -12|12.18 fly_through -10|12.24 letters -14|12.50 impact -13|12.56 click -9|12.62 impact -14|12.70 chain -11
12.98 reverse -13|13.04 light_sweep -10|13.08 boom -10|13.40 shimmer -14|13.46 ding -17"""


def colours(st, brief):
    """The palette: the brand's colour as it is, and a second one for the last word."""
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb, the brand's main colour first")
    return {"main": asked[0] if asked else st["palette"]["main"], "second": asked[1] if len(asked) > 1 else st["palette"]["second"]}


def _list(v):
    v = v or []
    return [q for q in (v.split("|") if isinstance(v, str) else v) if q]


def _word(q):
    return {"text": q, "say": q} if isinstance(q, str) else {"say": q["text"], **q}


def _thing(q):
    return {"name": q} if isinstance(q, str) else dict(q)


def choose(words, taken):
    """Words for the three scenes of type when the brief names none: three stretches of what is said, a number for the wall."""
    said = [w for w in words if w["s"] >= taken and len(D.norm(w["w"])) > 1]
    text = lambda w: w["w"].strip(D.PUNCT.replace("%", ""))
    if len(said) < 3:
        return {}
    parts = [list(q) for q in np.array_split(np.array(said, dtype=object), 3)]
    strong = lambda ws, n: [w for w in ws if D.norm(w["w"]) not in D.STOP][:n] or ws[:n]
    out = {"glass": strong(parts[0], 3), "wall": strong(parts[1], 3), "neon": strong(parts[2], 3)}
    number = next((i for i, w in enumerate(parts[1]) if any(c.isdigit() for c in w["w"])), None)
    if number:
        out["wall"] = parts[1][max(0, number - 2):number + 1]
    return {k: [{"text": text(w), "say": text(w), "at": w["s"]} for w in v] for k, v in out.items()}


def hits(x, sr):
    """[(second, strength)] of the sudden sounds of a piece of music."""
    e, r = beats.envelope(x, sr)
    k = max(1, int(.10 * r))
    return [(i / r, float(e[i])) for i in range(1, len(e) - 1) if e[i] > 1.2 and e[i] == e[max(0, i - k):i + k + 1].max()]


def snap(t, hs, reach):
    """The best hit near t, or t itself."""
    near = [(v - 6 * abs(h - t) / reach, h) for h, v in hs if abs(h - t) <= reach]
    return max(near)[1] if near else t


def to_music(length, hs, names, words):
    """Seconds of a film without a voice: (cuts, {part: second}, second of the last strike)."""
    cuts = []
    for share, low in zip(SHARE, itertools.accumulate(LEAST)):
        cuts.append(max(snap(share * length, hs, .35), low, (cuts[-1] + LEAST[len(cuts)]) if cuts else 0))
    if length - cuts[-1] < LEAST[4] - .2:
        raise StudioError(f"The music is too short for this film: it needs {sum(LEAST):.0f} seconds")
    orbit, at = cuts[0] - 1.41, {}
    room = max(1, int((orbit - 1.0) / .85))
    for i, p in enumerate(names[:room]):
        at[p] = snap(1.34 + i * (orbit - 1.34) / min(room, len(names)), hs, .12) if i else 1.34
    for k, shares in INSIDE.items():
        i = ("glass", "wall", "neon").index(k)
        a, n = cuts[i], cuts[i + 1] - cuts[i]
        for j in range(len(words.get(k, []))):
            t = a + max(.04, shares[j] * n)
            at[f"{k}{j}"] = snap(t, [h for h in hs if h[0] > a + .3], .2) if j else t
    return cuts, at, snap(cuts[2] + .785 * (cuts[3] - cuts[2]), hs, .3)


def to_voice(ws, things, words, brand, notes):
    """Seconds of a film with a voice: (cuts, {part: second}, second at which the camera goes round the logo or None)."""
    at, last = {}, 0.0
    for p, q in things:
        if hit := _find(ws, q.get("say") or q.get("name") or "", 0) if (q.get("say") or q.get("name")) else None:
            at[p] = hit[0]
    first = next((q for k in ("glass", "wall", "neon") for q in words.get(k, [])), None)
    limit = None
    if first:
        limit = first.get("at") or next((h[0] for h in [_find(ws, first["say"], max(at.values(), default=0) + .01)] if h), None)
    if limit is not None:
        at = {p: t for p, t in at.items() if t < limit - .5}
    last = max(at.values(), default=0.0)
    logo = _find(ws, brand, last + .01) if brand else None
    rows = [(f"{k}{i}", q) for k in ("glass", "wall", "neon") for i, q in enumerate(words.get(k, []))]
    seconds, missing = [], []
    for p, q in rows:
        hit = q.get("at") or next((h[0] for h in [_find(ws, q["say"], last + .01)] if h), None)
        if hit is None:
            missing.append(q["text"])
        else:
            last = hit
        seconds.append(hit)
    if missing:
        notes.append(f"Not heard in the voice, so shown between their neighbours: {', '.join(missing)}. Give \"say\" with the word as it is spoken")
    end = ws[-1]["e"] if ws else 0.0
    known = [i for i, t in enumerate(seconds) if t is not None]
    if not known:
        seconds = [max(LEAST[0] + .12, end * .45) + .5 * i for i in range(len(rows))]
    else:
        idx = np.arange(len(rows))
        seconds = [seconds[i] if seconds[i] is not None else float(np.interp(i, known, [seconds[k] for k in known]) + .45 * ((i - known[-1]) if i > known[-1] else (i - known[0]) if i < known[0] else 0)) for i in idx]
    t = dict(zip([p for p, _ in rows], seconds))
    c0 = max(t.get("glass0", end * .4) - .12, LEAST[0])
    c1 = max(t.get("wall0", c0 + 1.8) - .04, c0 + LEAST[1])
    c2 = max(t.get("neon0", c1 + 2.4) - .04, c1 + LEAST[2])
    c3 = max(end + .30, max([v for p, v in t.items() if p.startswith("neon")], default=c2) + .85, c2 + LEAST[3])
    cuts = [c0, c1, c2, c3]
    if max(c0 - t.get("glass0", c0), c1 - t.get("wall0", c1), c2 - t.get("neon0", c2)) > .4:
        notes.append("The voice is faster than the scenes can change: some words are shown after they are said. A script of 13 to 14 seconds suits this film")
    for k, a, b in zip(("glass", "wall", "neon"), cuts, cuts[1:]):
        for i in range(3):
            if (p := f"{k}{i}") in t:
                least = a + (.04, .30, .55)[i] if k != "wall" else a + (.04, .45, .75)[i]
                t[p] = min(max(t[p], least), b - (.50 if k == "wall" else .35))
    orbit = max(.0, logo[0] - .32) if logo and logo[0] < c0 else c0 - 1.41
    stop = max((v for v in at.values() if v < c0), default=1.0)
    orbit = min(max(orbit, stop + .35, 1.6), c0 - .9)
    return cuts, {**at, **t}, orbit


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    app, cta = dict(brief.get("app") or {}), brief.get("cta") or {}
    tl = T.new(*size, fps, name)
    tune = app.get("sound") == "music"
    if tune and "voice" not in assets:
        raise StudioError('"sound": "music" is for a project made from the music itself: mfs new P --voice song.mp3')
    on_grid = lambda t: round(t * fps) / fps
    brand = (brief.get("brand") or cta.get("headline") or project.data["name"]).replace("|", " ").strip()
    ar = is_arabic(brand + " " + str(brief.get("headline") or "") + " ".join(str(v) for v in app.values())) or not tune and any(is_arabic(w["w"]) for a in analyses for w in a["speech"]["words"][:5])

    if tune:
        x = read_audio(project.path(assets["voice"]["file"]), 44100, mono=True)
        length = min(float(brief.get("length") or LENGTH), len(x) / 44100)
        src = analyses[0]
        cut = {**brief, "pauses": "keep", "order": None, "parts": None, "max_duration": None}
        quiet = [{**a, "speech": {**a["speech"], "words": a["speech"]["words"] or [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses[:1]]
        segs = D.cut(quiet, st, cut, size, fps, None)[:1]
        n = round(length * fps)
        segs[0]["out"] = min(segs[0]["in"] + n, src["info"]["frames"])
        segs[0]["hold"] = max(0, n - (segs[0]["out"] - segs[0]["in"]))
        words = []
    else:
        spoken = any(a["speech"]["words"] for a in analyses)
        segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / 90)
        words = D.words_on_timeline(segs, analyses, fps)
    tl["segments"] = segs

    items, circles = [_thing(q) for q in _list(app.get("items"))][:3], [_thing(q) for q in _list(app.get("circles"))][:3]
    if not items:
        items = [{"name": k.replace("|", " ")} for k in (brief.get("keywords") or [])[:3]]
    things = [(f"{k}{i}", q) for k, v in (("item", items), ("circle", circles)) for i, q in enumerate(v)]
    for _, q in things:
        if q.get("asset") and q["asset"] not in assets:
            raise StudioError(f"The project has no asset '{q['asset']}' for '{q.get('name', '')}'. Add it with mfs asset")
    type_ = {k: [_word(q) for q in _list(app.get(k))][:3] for k in ("glass", "wall", "neon") if app.get(k)}
    if not type_:
        type_ = choose(words, 0.0 if not things else max([h[0] for _, q in things for h in [_find(words, q.get("say") or q.get("name") or "-", 0)] if h] or [0.0]) + .01) if words else {}
        if type_:
            notes.append("The words of the scenes were chosen from what is said. Name them in the brief: app.glass, app.wall and app.neon")
        else:
            rest = [k for k in ([*_list(brief.get("headline")), *(brief.get("keywords") or [])]) if k][:3] or [brand]
            type_ = {"glass": [_word(brand)], "wall": [_word(q) for q in rest[-1:]], "neon": [_word(q) for q in rest[:3]]}

    orbit = strike = None
    if tune:
        order = [p for pair in itertools.zip_longest([f"item{i}" for i in range(len(items))], [f"circle{i}" for i in range(len(circles))]) for p in pair if p]
        order = _list(app.get("stops")) or order
        hs = hits(x[:int(length * 44100)], 44100)
        cuts, at, strike = to_music(length, hs, order, type_)
        end = length
        notes[:] = [n for n in notes if not n.startswith("Synthesised")]
        notes.append(f"Your music leads: {len(hs)} hits heard, the scenes change at {', '.join(f'{c:.2f}' for c in cuts)}s")
    else:
        cuts, at, orbit = to_voice(words, things, type_, app.get("brand_say") or brand, notes)
        end = max(cuts[3] + LEAST[4], float(brief.get("length") or 0), T.length(segs[-1]) / fps + segs[-1]["start"] / fps)
        segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - T.length(segs[-1]))
    cuts = [on_grid(c) for c in cuts]
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    tag = app.get("tag") or (cta.get("headline") if (cta.get("headline") or "").replace("|", " ").strip() != brand else "") or ""
    layer_words = []
    for p, q in things:
        if q.get("name"):
            layer_words.append({"text": q["name"], "t": round(at.get(p, .5), 3), "part": p, **({} if p in at else {"stop": False})})
    for k, rows in type_.items():
        a, b = dict(glass=(cuts[0], cuts[1]), wall=(cuts[1], cuts[2]), neon=(cuts[2], cuts[3]))[k]
        for i, q in enumerate(rows):
            until = at.get("neon2", b) + .1 if k == "neon" and i < 2 else b
            layer_words.append({"text": q["text"], "t": round(max(at[f"{k}{i}"], a), 3), "end": round(until, 3), "part": f"{k}{i}"})
    if tag:
        layer_words.append({"text": tag.replace("|", " "), "t": round(cuts[3] + .4, 3), "part": "tag"})
    if touch := " | ".join(q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()):
        layer_words.append({"text": touch, "t": round(cuts[3] + .6, 3), "part": "touch"})
    names = [q["name"] for q in items if q.get("name")]
    button = cta.get("button") or ""
    pair = lambda v, d: ([*map(str, _list(v)), "", ""] if v else d)[:2]
    L = {"id": "film", "type": "app3d", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "ui": F["bold"], "colors": colours(st, brief), "words": layer_words,
         "brand": brand, "cuts": cuts,
         "items": [{k: q[k] for k in ("asset", "color") if q.get(k)} for q in items], "circles": [{k: q[k] for k in ("asset", "box") if q.get(k)} for q in circles],
         "tiles": [{"asset": q} if isinstance(q, str) else q for q in _list(app.get("tiles"))],
         "sections": [[q] if isinstance(q, str) else q for q in _list(app.get("sections"))][:3] or [[q] for q in names],
         "hello": pair(app.get("hello"), ["", tag]), "note": pair(app.get("note"), [(brief.get("headline") or tag or brand).replace("|", " "), ""]),
         "buttons": pair(app.get("buttons"), [button or ("اطلب" if ar else "Order"), "المزيد" if ar else "More"]), "more": "المزيد" if ar else "More",
         "outline": _list(app.get("outline"))[:3] or names or [q["text"] for q in type_["glass"]]}
    if "logo" in assets:
        L["logo"] = "logo"
    if orbit is not None:
        L["orbit"] = round(orbit, 3)
    if strike and "neon2" in at and at["neon2"] + .8 < strike < cuts[3] - .3:
        L["strike"] = round(strike, 3)
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None}, {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}, L]

    stops, orbit = S.stops(L)
    if tune:  # the music is the whole sound: no voice to make room for, and its own effects
        tl["audio"]["voice"] = {"enabled": False}
        tl["audio"]["music"] = {"asset": "voice", "gain_db": 0, "duck_db": 0, "offset": 0, "fade_out": 0.15}
    else:
        if music and music.get("mood") == "trap":
            music = {**music, "cuts": cuts, "stops": [round(a, 3) for _, a, _ in stops]}
        elif music:
            music = {**music, "offset": 0}
        tl["audio"]["music"] = music
        tl["audio"]["sfx"] = effects(L, stops, type_, end)
    if not project.blank:
        notes.append("This style is made of the phone and type: the footage gives its sound and is not seen")
    notes.append("On the phone the camera goes to " + (", ".join(next(q["text"] for q in layer_words if q["part"] == p) for p, _, _ in stops) or "nothing by name") + f"; round the logo at {orbit:.1f}s")
    notes += [f"{a:5.1f}s {k}: " + " / ".join(q["text"] for q in type_.get(k, [])) for k, a in zip(("glass", "wall", "neon"), cuts)]
    notes.append(f"{cuts[3]:5.1f}s logo: {tag}")
    if "logo" not in assets:
        notes.append("No logo was given, so the name stands in its place: mfs asset P logo logo.png")
    for key in ("place", "badge", "name", "chat", "footer"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def effects(L, stops, type_, end):
    """The sounds of the film, each on the moment it belongs to."""
    out = [(.10, "swing_in", -13), (.42, "whoosh", -15), (1.00, "impact", -10), (1.02, "open_beam", -15), (1.22, "pop", -13), (1.30, "pop", -15), (1.38, "pop", -16)]
    for i, (_, a, _) in enumerate(stops[1:]):
        out += [(a - .17, "whip_in" if i % 2 else "fly_through", -8), (a + .05, "pop" if i % 2 else "snap", -13)]
    t = np.linspace(0, end, 4000)
    own = S.clock(L)(t)
    gone = [(a, b) for k, i, a, b in (("glass", 1, 7.44, 7.5), ("glass", 2, 8.0, 8.1), ("wall", 1, 9.0, 9.3), ("wall", 2, 9.7, 9.9), ("neon", 1, 11.5, 11.7), ("neon", 2, 12.1, 12.8)) if len(type_.get(k, [])) <= i]
    for a, n, g in (x.split() for x in EFFECTS.replace("\n", "|").split("|")):
        if not any(p <= float(a) < q for p, q in gone):
            out.append((float(t[np.searchsorted(own, float(a))]) if float(a) < own[-1] else end, n, float(g)))
    return sorted(({"t": round(float(min(max(a, 0), end)), 3), "name": n, "gain_db": g} for a, n, g in out), key=lambda e: e["t"])
