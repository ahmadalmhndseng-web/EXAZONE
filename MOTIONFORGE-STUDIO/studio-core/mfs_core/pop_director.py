"""Automatic editor for the app pop style ("directing": "app_pop"): what is said becomes a chain of scenes in the brand's colour and white.

The brief can name every scene ("scenes"); without that the words pick them. One scene of the brief:
  say     the word or words it opens with               kind    one of pop_scenes.KINDS, "type" if left out
  lines   ["small line", "*LARGE LINE"]; left out, the words that are said are set
  figure  asset that stands in the scene, or "person"   act     "hop"          figure_x  where it stands
  thing   asset that pops up, thing_say the word for it, thing_at [x, y, width]
  items   ring: assets; pills: [["text", asset], ..]    big     halo: asset or "doughnut"
  screen  phone: asset (else the project's asset "screen")      note    phone: {"title", "text"}
  amount, lead, zero   offer: "50%", "up to", "doughnut" in place of the nought
  ground  "light" | "main" | "deep" | "tint"            leave   one of pop_scenes.LEAVE
The end card is cta {"headline", "button", "cast": [assets]}, with brand and the asset "logo".
"""
import itertools

from mfs_motion import pop_scenes as S
from mfs_motion.collage import _mix
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import fit_size

from . import brand_director as B
from . import collage_director as C
from . import director as D
from .errors import StudioError
from .scene_director import _find

EARLY = 0.10  # a scene opens this long before its first word
# where type stands: middle and height as parts of half the frame's height, width in units, the largest size, how it comes
AREAS = {"ring": (-0.605, 0.38, 820, 250, "slide"), "capsule": (-0.60, 0.36, 700, 230, "pop"), "window": (-0.665, 0.32, 940, 250, "slide"),
         "halo": (-0.62, 0.36, 940, 270, "pop"), "phone": (-0.60, 0.42, 960, 330, "rise"), "pills": (-0.54, 0.40, 860, 260, "slide"),
         "offer": (-0.42, 0.20, 700, 120, "pop"), "ride": (-0.44, 0.62, 960, 370, "fall"), "map": (-0.52, 0.20, 800, 190, "still"), "type": (0.0, 0.62, 940, 330, "pop")}
GROUND = {"ring": "light", "capsule": "light", "window": "light", "halo": "light", "pills": "light", "map": "light", "phone": "main", "offer": "main", "ride": "deep"}
OPENS = ("افتح", "تطبيق", "ابلكيشن", "app", "open")


def colours(st, brief):
    """The palette of a scene. The brand's colour stays as it is as long as large white type can be read on it."""
    from mfs_qc.checks import _rgb, contrast
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb, the brand's main colour first")
    pal, white = st["palette"], _rgb("#ffffff")
    main = asked[0] if asked else pal["main"]
    while contrast(_rgb(main), white) < 3.1:
        main = _mix(main, "#000000", 0.05)
    return {"main": main, "deep": asked[1] if len(asked) > 1 else _mix(main, "#000000", 0.24), "light": pal["light"], "ink": pal["ink"]}


def _asset(q): return {"asset": q} if isinstance(q, str) else q


def _area(kind, at):
    y, h, w, big, move = AREAS[kind]
    z = min(1.0, at["hh"] / 960 * 1.12)
    return (0, y * at["hh"], min(w, 1.8 * at["hw"]) if not at["wide"] else 1.5 * w, h * at["hh"]), big * z, move


def _rows(lines, words, a, b):
    """The lines of the brief with the time each word is said: words follow each other as they are spoken."""
    ts, out, i = [w["s"] for w in words], [], 0
    n = sum(len(q.lstrip("*").split()) for q in lines)
    if len(ts) < n:
        ts += [min(b - 0.4, (ts[-1] if ts else a + 0.1) + 0.14 * (k + 1)) for k in range(n - len(ts))]
    for q in lines:
        k = len(q.lstrip("*").split())
        out.append({"text": q.lstrip("*"), "main": q.startswith("*") or len(lines) == 1, "times": ts[i:i + k]})
        i += k
    return out


def scripted(words, brief, end, snap):
    """The scenes that the brief names, each from its words to those of the next."""
    rows, k = [], 0
    for n, q in enumerate(brief["scenes"]):
        if n:
            hit = _find(words[k + 1:], q.get("say") or "", 0) if q.get("say") else None
            if not hit:
                raise StudioError(f"Scene {n + 1} of the brief opens with '{q.get('say', '')}', which is not said after scene {n}. Said: {' '.join(w['w'] for w in words[k:])}")
            rows[-1]["j"] = k = next(i for i, w in enumerate(words) if w["s"] == hit[0])
        rows.append({"i": k, "j": len(words), "ask": q, "shot": q.get("kind", "type"), "a": snap(max(0, words[k]["s"] - q.get("early", EARLY))) if n else 0.0})
        if rows[-1]["shot"] not in S.KINDS or rows[-1]["shot"] == "end":
            raise StudioError(f"Unknown kind of scene '{q['kind']}' in the brief. Use: {', '.join(k for k in S.KINDS if k != 'end')}")
    for p, q in zip(rows, [*rows[1:], None]):
        p["b"] = q["a"] if q else end
    return rows


def choose(rows, words, brief, blank, screen):
    """Which scene for which words, when the brief does not say."""
    turn, seen = itertools.cycle(("capsule", "halo")), set()
    for n, r in enumerate(rows):
        mine = words[r["i"]:r["j"]]
        said = [D.norm(w["w"]) for w in mine]
        ask = r["ask"] = {}
        number = next((w for w in mine if any(c.isdigit() for c in w["w"]) and any(c in w["w"] for c in "%٪")), None)
        if r["kind"] == "list" and len(r["items"]) <= 4:
            r["shot"], ask["items"] = "pills", [[i["text"], None, i["s"]] for i in r["items"]]
            ask["lines"] = [" ".join(w["w"].strip(D.PUNCT) for w in mine if w["s"] < r["items"][0]["s"] - 1e-6)]
        elif number is not None and "offer" not in seen:
            r["shot"], ask["amount"] = "offer", number["w"].strip(D.PUNCT.replace("%", ""))
            ask["lead"] = " ".join(w["w"].strip(D.PUNCT) for w in mine if w["s"] < number["s"])
        elif screen and "phone" not in seen and any(k in w for k in OPENS for w in said):
            r["shot"] = "phone"
        elif not blank and r["kind"] == "speaker":
            r["shot"], ask["figure"] = next(turn), "person"
        elif not blank and r["kind"] in ("photo", "products", "place"):
            r["shot"] = "window"
        else:
            r["shot"] = "type"
        seen.add(r["shot"])


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    tl = T.new(*size, fps, name)
    spoken = any(a["speech"]["words"] for a in analyses)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / 90)
    cta, body = brief.get("cta"), segs[-1]["start"] + T.length(segs[-1])
    words = [w for w in C.mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body / fps]
    whole, snap = body, lambda t: round(t * fps) / fps
    if cta:
        last = _find(words, brief["end_on"], 0) if brief.get("end_on") and words else None
        if last:
            body = round(max(0, last[0] - EARLY) * fps)
            words = [w for w in words if w["s"] < last[0] - 1e-6]
        elif words:
            body = min(body, round((words[-1]["e"] + 0.06) * fps))
        segs[-1]["hold"] = max(round(2.6 * fps) - (whole - body), 0)
        if brief.get("length"):
            segs[-1]["hold"] = max(segs[-1]["hold"] if not spoken else 0, round(float(brief["length"]) * fps) - whole)
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}]
    pal, at, eye = colours(st, brief), S.stage(*size), C.Eye(project, tl, analyses, say)
    screen = "screen" in assets

    if words and brief.get("scenes"):
        rows = scripted(words, brief, body_end, snap)
    elif words:
        rows = C.plan(words, brief, st, body_end, eye.person)
        choose(rows, words, brief, project.blank, screen)
    else:
        rows, starts = [], [0.0]
        for s in segs[1:]:
            if s["start"] / fps - starts[-1] >= 1.4 and body_end - s["start"] / fps >= 1.2:
                starts.append(s["start"] / fps)
        texts = [q.replace("|", " ") for q in [brief.get("headline"), *(brief.get("keywords") or [])] if q]
        for a, b in zip(starts, [*starts[1:], body_end]):
            rows.append({"i": 0, "j": 0, "a": a, "b": b, "shot": "window", "ask": {"lines": [f"*{texts.pop(0)}"] if texts else []}})
    if project.blank and any(r["shot"] == "window" or r["ask"].get("figure") == "person" for r in rows):
        raise StudioError("This film has a voice and no footage: a scene cannot show the footage or its speaker")
    if words and brief.get("headline") and not C.spoken_early(C._rows(brief["headline"]), words):
        notes.append("The headline is not said, so it is not shown: this style writes what is heard. Give the first of the brief's scenes lines to show it")

    layers, sfx, before = [], [], None
    ding = lambda t, what, g: sfx.append({"t": round(min(max(t, 0), end), 3), "name": what, "gain_db": g})
    for n, r in enumerate(rows):
        a, b, shot, ask, mine = snap(r["a"]), snap(r["b"]), r["shot"], r["ask"], words[r["i"]:r["j"]]
        ground = ask.get("ground") or GROUND.get(shot) or ("main" if before == "light" or before is None and n % 2 else "light")
        L = {"id": f"scene-{n + 1}", "type": "pop", "kind": shot, "start": a, "end": b, "font": F["display"], "small": F["body"], "colors": pal, "ground": ground, "words": []}
        if n == 0:
            L["ahead"] = 0.40 if shot in ("ring", "capsule", "halo", "window", "type") else 0.0  # the first picture is what people see before the film plays
        if shot == "window" or ask.get("figure") == "person":
            if shot != "window":
                L["box"], L["ratio"], _ = eye.cut(a, b)
                L["figure"] = "person"
            if shot == "window" or not L["box"]:
                L["kind"] = shot = "window"
                L.pop("figure", None)
                L["box"] = B.footage(eye, a, b, size)[0]
        elif ask.get("figure"):
            L["figure"] = _asset(ask["figure"])
        L.update({k: ask[k] for k in ("act", "figure_x", "top", "zero", "leave", "h", "y") if k in ask})
        if "top" in L and at["hh"] < 960:
            L["top"] = round(L["top"] * at["hh"] / 960, 1)
        area, big, move = _area(shot, at)
        tone = "white" if shot == "capsule" else "ground"
        when = lambda q, default: next((h[0] - a - 0.04 for h in [_find(mine, q, 0)] if h), default) if q else default

        if shot == "ring":
            L["items"] = [_asset(q) for q in ask.get("items") or [q for q in (ask.get("thing"),) if q]]
        if ask.get("thing"):
            low = min(1.0, at["hh"] / 960)  # the brief measures on a vertical picture; a lower one has less room under the type
            x, y, w = ask.get("thing_at") or (0, -192, 430)
            y, w = (y, w) if low == 1 else (round(y * low, 1), round(w * min(1, 1.07 * low), 1))
            L["thing"] = {**_asset(ask["thing"]), "x": x, "y": y, "w": w, "tilt": ask.get("tilt", 0), "t": round(max(0.05, when(ask.get("thing_say"), 0.4)), 3)}
            ding(a + L["thing"]["t"] + 0.03, "pop", -9)
        if shot == "halo" and ask.get("big"):
            L["big"] = {"prop": "doughnut"} if ask["big"] == "doughnut" else _asset(ask["big"])
        if shot == "phone":
            if ask.get("screen") or screen:
                L["screen"] = _asset(ask.get("screen") or "screen")
            if ask.get("note"):
                L["note"] = {"t": 0.55, **ask["note"], **({"asset": "logo"} if "logo" in assets else {})}
                ding(a + L["note"]["t"] + 0.03, "ding", -17)
        lines = ask.get("lines")
        if shot == "offer":
            amount = str(ask.get("amount") or "")
            if not amount:
                raise StudioError("A scene of the kind 'offer' needs amount, such as \"50%\"")
            lead, k = ask.get("lead") or "", len((ask.get("lead") or "").split())
            t = ask.get("amount_say") and when(ask["amount_say"], None) or max(0.15, (mine[min(k, len(mine) - 1)]["s"] - a - 0.05) if mine else 0.4)
            z = min(1.0, at["hh"] / 960 * 1.12)
            L["words"].append({"text": amount, "font": F["display"], "size": round(min(620 * z, fit_size(amount, F["display"], 900, 900, 1.0, wrap=False)), 1), "x": 0, "y": round(0.10 * at["hh"], 1), "width": 900, "t": round(t, 3), "move": "pop", "tone": "white", "main": True, "part": "amount"})
            if lead:
                L["words"] += [{**q, "part": "lead", "y": round(-0.42 * at["hh"], 1)} for q in B._lines([{"s": a, "e": b, "rows": [{**_rows([lead], mine, a, b)[0], "main": True}]}], a, area, F, "white", big=big)]
                for q in L["words"]:
                    q["move"] = move
            ding(a + t + 0.03, "impact", -8)
            ding(a + t + 0.10, "swish", -15)
            ding(a + t + 0.46, "swish", -16)
            lines = []
        elif shot == "pills":
            its = ask.get("items") or []
            ts = [q[2] - a - 0.05 if len(q) > 2 else None for q in its]
            free = [w["s"] - a for w in mine]
            for i in range(len(its)):
                if ts[i] is None:
                    ts[i] = free[i] if i < len(free) and len(free) <= len(its) + 1 else 0.10 + i * min(0.42, max(0.2, (b - a - 1.0) / max(1, len(its))))
            h = min(216, 0.90 * at["hh"] / max(1, len(its)))
            L["h"], L["y"] = ask.get("h", round(h, 1)), ask.get("y", round(-0.03 * at["hh"], 1))
            L["items"] = [{"t": round(max(0.05, t), 3), **(_asset(q[1]) if q[1] else {})} for q, t in zip(its, ts)]
            for i, q in enumerate(its):
                L["words"].append({"text": q[0], "font": F["display"], "size": round(min(0.52 * h, fit_size(q[0], F["display"], 460, 200, 1.0, wrap=False)), 1), "x": -70 if q[1] else 0, "y": round(L["y"] + i * (L["h"] + 40), 1), "width": 470, "t": round(L["items"][i]["t"] + 0.14, 3), "move": "slide", "tone": "white", "part": i})
                ding(a + L["items"][i]["t"] + 0.04, "pop", -10)
        if lines is None:
            stacks = B.stacks(mine, brief, st)
        else:
            stacks = [{"s": a, "e": b, "rows": _rows([q for q in lines if q.strip("* ")], mine, a, b)}] if any(q.strip("* ") for q in lines) else []
        for q in B._lines(stacks, a, area, F, tone, big=big, small=0.46 * big):
            q["move"] = move
            if q["font"] == F["body"]:
                q["font"] = F["display"]
            if q.get("main") and shot in ("ring", "halo", "type") and (shot == "type" or at["hh"] > 700):  # no room for a line under it in a low picture
                q["sweep" if ground != "light" else "under"] = "#ffffff" if ground != "light" else True
            L["words"].append(q)
            ding(a + q["t"] + 0.03, "pop" if q.get("main") else "tick", -15 if q.get("main") else -19)
        for q in L["words"]:
            if shot == "capsule" and n:  # not before there is a capsule to stand on
                q["times"] = [max(t, 0.24) for t in q.get("times") or [q["t"]]]
                q["t"] = max(q["t"], 0.24)
            q["t"] = round(min(q["t"], max(0.0, b - a - 0.45)), 3)
            if q.get("end", 0) >= b - a:
                q.pop("end")
        if shot == "ride":
            if "figure" not in L:
                raise StudioError("A scene of the kind 'ride' needs figure: the asset that drives past")
            ding(a + 0.12, "whoosh", -7)
        if shot == "map":
            L["from"] = before or "main"
            L["pin"] = round(max(0.25, when(ask.get("say"), 0.3)), 3)
            ding(a + L["pin"] + 0.04, "pop", -8)
        if shot in ("phone", "capsule"):
            ding(a + 0.14, "swish", -11)
        layers.append(L)
        before = ground

    for p, q in zip(layers, [*layers[1:], None]):  # how each scene turns into the next
        p["onto"] = q["ground"] if q else "light"
        if "leave" not in p:
            nxt = q["kind"] if q else "end" if cta else None
            p["leave"] = "cut" if nxt is None or p["kind"] == "map" else "close" if nxt == "map" else "hole" if p.get("big", {}).get("prop") else {"ring": "gather", "phone": "drop", "pills": "drop", "offer": "shrink", "capsule": "shrink", "halo": "drop", "ride": "close"}.get(p["kind"], "gather")
        said = max([w for x in p["words"] for w in x.get("times") or [x["t"]]], default=0)
        if p["leave"] != "cut" and p["end"] - p["start"] - said < S.LEAVE[p["leave"]] + 0.12:
            p["leave"] = "cut"
        if p["leave"] != "cut":
            ding(p["end"] - 0.06, "whoosh", {"hole": -6, "close": -7}.get(p["leave"], -11))
        elif q and q["ground"] != p["ground"]:
            q["came"] = p["ground"]
        if q and q["ground"] != "light" and p["ground"] == "light":
            ding(q["start"] + 0.02, "sub", -8)
    if cta:
        L = end_card(cta, brief, F, pal, at, body_end, end, "logo" in assets)
        layers.append(L)
        a = body_end
        ding(a + 0.05, "impact", -10)
        ding(a + 0.50, "swish", -14)
        for q in L["words"]:
            ding(a + q["t"] + 0.03, "ding" if q.get("part") == "button" else "pop", -13)
    tl["layers"] += layers
    if music:
        first = next((x for x in layers if x["ground"] != "light" and x["start"] > 0.8), None)
        if "mood" in music and first:  # voice and chords alone until the brand's colour fills the frame: there the beat comes in
            music = {**music, "drop": round(first["start"], 3), "gaps": [round(x["start"] - 60 / 90, 3) for x in layers if x["kind"] in ("offer", "end")]}
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes.append(f"{sum(a['info']['duration'] for a in analyses):.1f}s of {'voice' if project.blank else 'footage'} became {end:.1f}s in {len(layers)} scenes")
    notes += [f"{x['start']:5.1f}s {x['kind']}: " + " / ".join(q["text"] for q in x["words"]) for x in layers]
    for key in ("place", "badge", "name", "chat", "footer"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def end_card(cta, brief, F, pal, at, a, b, logo):
    """The icon opens into the name; below it what to do, and everybody of the film at the foot."""
    title = (brief.get("brand") or cta.get("headline") or "").replace("|", " ").strip()
    line = cta.get("headline", "").replace("|", " ").strip() if brief.get("brand") else ""
    line = "" if line == title else line
    hh, cast = at["hh"], [_asset(q) for q in cta.get("cast") or []] if at["hh"] > 700 else []
    y = (-0.56 if cast else -0.24) * hh
    L = {"id": "end-card", "type": "pop", "kind": "end", "start": a, "end": b, "font": F["display"], "small": F["body"], "colors": pal, "ground": "light", "words": [], "icon_y": round(y, 1)}
    if logo:
        L["logo"], L["icon_x"] = "logo", 310
    if cast:
        L["cast"] = cast
    x, w = (-165, 560) if logo else (0, 900)

    def put(text, font, size, y_, t, part, width, x_=0):
        size = min(size, fit_size(text, font, width, 400, 1.0, wrap=False))
        L["words"].append({"text": text, "font": font, "size": round(size, 1), "x": x_, "y": round(y_, 1), "width": width, "t": t, "move": "slide" if part != "name" else "still", "tone": "ground", "part": part, "main": part == "name"})
    if title:
        put(title, F["display"], 190, y - (55 if line else 0), 0.50, "name", w, x)
    if line:
        put(line, F["body"], 66, y + 88, 0.58, "name", w, x)
        L["words"][-1]["tone"] = "ink"
    touch = [q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()][:2]
    under = max(0.37 * hh, 262)  # clear of the line under the name
    if cta.get("button"):
        put(cta["button"], F["display"], 84, y + under, 0.78, "button", 620)
    for i, q in enumerate(touch):
        put(q, F["body"], 58, y + under + max(0.15 * hh, 135) + i * max(0.08 * hh, 76), round(0.95 + 0.12 * i, 2), "contact", 860)
        L["words"][-1].pop("part")
    return L
