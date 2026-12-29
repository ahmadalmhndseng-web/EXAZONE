"""Automatic editor for the speaker and the goods (style 28), and the proof card that any film with a speaker can have.

The brief's "pictures", in the order they come (3 to 8 make a good film):
  asset    a clip or picture added with mfs add; or  big, sub  type in its place, such as a price that was given
  say      the word it comes down on. Without it the pictures are spread over the speech
  layout   split, product or inset. Without it the studio alternates: the person stays on screen for most of the film
  label    a short name or a price on it       for   seconds it stays (default: until the phrase is over)
  from     second of the clip to start at      fit   fill or whole (nothing is cut off)
  proof    true: a real screenshot of what a customer wrote; mark, hide: [[x, y, w, h], ..] as parts of the picture
"""
import re

import numpy as np

from mfs_comp import duo
from mfs_timeline import timeline as T

from . import director as D
from .errors import StudioError

CLIPS = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
EARLY, LEAST, USUAL, LONGEST, ALONE = 0.12, 1.1, 2.4, 5.0, 3.5  # seconds: before the word; a shot at least, usually, at most; the goods without the person
RESERVED = ("music", "logo", "voice")


def faces(tl, analyses, t0, t1):
    """[[t, left, top, right, bottom]] of the head, t from t0: calm within a shot, with a jump where the film cuts."""
    fps, W, H = tl["canvas"]["fps"], tl["canvas"]["w"], tl["canvas"]["h"]
    out = []
    for s in tl["segments"]:
        a, b = max(t0, s["start"] / fps), min(t1, (s["start"] + T.length(s)) / fps)
        if b - a < 1 / fps:
            continue
        def at(p, q):
            found = D._face_boxes([s], analyses, fps, (W, H), p + .2, q - .2) if q - p > .4 else D._face_boxes([s], analyses, fps, (W, H), p, q)
            return np.median(np.array(found, float), 0) if found else None
        whole = at(a, b)
        if whole is None:
            whole = np.array(out[-1][1:]) if out else None
            if whole is None:
                continue
        n = max(1, int((b - a) / .6))
        parts = [(a + (i + .5) * (b - a) / n, at(a + i * (b - a) / n, a + (i + 1) * (b - a) / n)) for i in range(n)]
        parts = [(t, q) for t, q in parts if q is not None]
        far = max((np.abs(q[:2] - whole[:2]).max() for _, q in parts), default=0)
        keys = [(a, whole), (b - 1e-3, whole)] if far < .05 * W or len(parts) < 3 else [(a, parts[0][1]), *parts[1:-1], (b - 1e-3, parts[-1][1])]
        out += [[round(t - t0, 4), *(round(float(v), 1) for v in q)] for t, q in keys]
    return out


def look(project, p, i):
    """An entry of the brief as an item of the layer."""
    if isinstance(p, str):
        p = {"asset": p}
    if p.get("big"):
        return {k: p[k] for k in ("big", "sub", "label") if p.get(k)}
    name = p.get("asset")
    if not name:
        raise StudioError(f"Picture {i + 1} of the brief has no asset (a name given with mfs add ... --as name) and no big (type)")
    if name not in project.data["assets"]:
        raise StudioError(f"The brief shows '{name}', which the project does not have. Add it with: mfs add <project> <file> --as {name}")
    file = project.path(project.data["assets"][name]["file"])
    item = {"asset": name, **{k: p[k] for k in ("label", "from", "fit", "proof", "mark", "hide") if p.get(k)}}
    if file.suffix.lower() in CLIPS:
        if p.get("proof"):
            raise StudioError(f"'{name}' is a clip; a proof is a screenshot (JPG or PNG)")
        return {**item, "clip": True}
    import skia
    px = skia.Image.open(str(file)).toarray(colorType=skia.kRGBA_8888_ColorType)
    corners = [px[y, x, 3] for y in (0, -1) for x in (0, -1)]
    return {**item, "way": 1 if i % 2 else -1, **({"cut": True} if not p.get("proof") and sum(a < 12 for a in corners) >= 3 else {})}


def _entries(project, brief, words, notes):
    asked = brief.get("pictures") or []
    if not asked:
        names = [n for n, a in project.data["assets"].items() if n not in RESERVED and str(a["file"]).lower().endswith((*CLIPS, ".jpg", ".jpeg", ".png", ".webp"))]
        asked = [{"asset": n} for n in names]
        if names:
            notes.append(f"Every picture was spread over the speech: {', '.join(names)}. Say in the brief which word each belongs to: pictures: [{{asset, say}}]")
    if not asked:
        asked = [{"big": w["w"].strip(D.PUNCT), "say": w["w"].strip(D.PUNCT)} for w in D.pick_keywords(words, 3)]
        notes.append("There is no clip and no picture of what is spoken about, so words stand in their place. This style lives from the client's own clips: ask for 3 to 8 and add them with mfs add")
    return asked


def plan(project, brief, words, end, notes):
    """[(start, stop, layout, item)] in seconds of the film, without gaps shorter than a breath."""
    from .effects import moment
    asked = [{"asset": p} if isinstance(p, str) else dict(p) for p in _entries(project, brief, words, notes)]
    first, free = .35 if brief.get("headline") else 0.9, [i for i, p in enumerate(asked) if not p.get("say") and p.get("at") is None]
    out = []
    for i, p in enumerate(asked):
        if p.get("say"):
            try:
                t = moment(words, p["say"], p.get("nth", 1))[0] - EARLY
            except StudioError as e:
                if brief.get("sample"):  # the menu shows the first seconds only
                    continue
                raise StudioError(f"Picture {i + 1}: {e}") from e
        else:
            t = p.get("at", first + (end - 1.5 - first) * (free.index(i) + .15) / max(len(free), 1) if i in free else 0)
        out.append([max(first, t), p, look(project, p, i)])
        if p.get("layout") and p["layout"] not in duo.LAYOUTS[1:]:
            raise StudioError(f"Picture {i + 1}: unknown layout '{p['layout']}'. Use {', '.join(duo.LAYOUTS[1:])}")
    if not out and asked:
        out = [[first, asked[0], look(project, asked[0], 0)]]
    out.sort(key=lambda q: q[0])
    if out and out[-1][0] > end - LEAST:  # on the very last word: a little earlier, so that it can be seen
        out[-1][0] = max(first, end - LEAST - .02)
    for a, b in zip(out, out[1:]):  # words that follow each other quickly: each picture still gets its moment
        b[0] = max(b[0], a[0] + LEAST)
    kept = [q for q in out if q[0] < end - LEAST]
    if len(kept) < len(out):
        notes.append(f"{len(out) - len(kept)} pictures came too late in the film to be seen and were left out")
    if not kept:
        return []
    shots, turn = [], 0
    for i, (t, p, item) in enumerate(kept):
        nxt = kept[i + 1][0] if i + 1 < len(kept) else end
        stop = t + (p.get("for") or USUAL)
        if not p.get("for"):  # to the end of the phrase it belongs to
            over = next((w["e"] + .12 for w, n in zip(words, [*words[1:], None]) if w["e"] > t + USUAL - .5 and (n is None or n["s"] - w["e"] > .22 or w["w"][-1:] in ".!?؟،")), t + USUAL)
            stop = min(max(over, t + USUAL - .5), t + LONGEST)
            if item.get("mark"):
                stop = max(stop, t + 1.7 + .6 * len(item["mark"]))
        if nxt - stop < 1.0:
            stop = nxt
        stop = min(stop, nxt, end)
        quiet = item.get("cut") or item.get("big") or item.get("proof")
        how = p.get("layout") or ("split" if quiet else ("split", "product", "split", "inset")[turn % 4])
        turn += not quiet and not p.get("layout")
        shots.append([t, stop, how, item, bool(p.get("layout"))])
    # the person is on screen for most of the film, and never gone for long
    for s in sorted((s for s in shots if s[2] == "product" and not s[4]), key=lambda s: s[0] - s[1]):
        if sum(q[1] - q[0] for q in shots if q[2] == "product") > .4 * end or s[1] - s[0] < 1.4:
            s[2] = "inset"
    out = []
    for t, stop, how, item, asked_for in shots:
        if how == "product" and stop - t > ALONE:
            out += [(t, t + 2.6, how, item), (t + 2.6, stop, "inset", item)]
            if asked_for:
                notes.append(f"The goods at {t:.1f}s stay for {stop - t:.1f}s, so the speaker comes back into a small card: nobody watches long without a face")
        else:
            out.append((t, stop, how, item))
    return out


def layers(tl, analyses, shots, look_of, body_end, fps, name="aside"):
    """The shots as duo layers: those that follow each other share one, so the film below comes back only in a rest."""
    snap = lambda t: round(round(t * fps) / fps, 4)
    runs = []
    for s in shots:
        s = (snap(s[0]), snap(s[1]), *s[2:])
        if runs and s[0] - runs[-1][-1][1] < 1.5 / fps:
            runs[-1].append(s)
        else:
            runs.append([s])
    out = []
    for i, run in enumerate(runs):
        a, b = run[0][0], run[-1][1]
        stay = b > body_end - .7
        b = snap(body_end) if stay else min(b + duo.CLOSE, body_end)
        out.append({"id": f"{name}-{i + 1}", "type": "duo", "start": a, "end": round(min(b, body_end), 4), **look_of, **({"stay": True} if stay else {}),
                    "face": faces(tl, analyses, a, b), "shots": [{"t": round(s[0] - a, 4), "layout": s[2], "item": s[3]} for s in run]})
    return out


def changes(made):
    """Seconds of the film at which the place of the captions changes."""
    return sorted({round(L["start"] + s["t"], 4) for L in made for s in L["shots"]} | {round(L["end"] - (0 if L.get("stay") else duo.CLOSE), 4) for L in made})


def regroup(cap, times, most, only=None):
    """Captions are written anew between two changes of the layout, so that none stands through one, and no word is left alone. only: just those of a moment."""
    here = [g for g in cap["groups"] if not only or cap["start"] + g["s"] < only[1] and cap["start"] + g["e"] > only[0]]
    words = [w for g in here for w in g["words"]]
    times, out = [t - cap["start"] for t in times], []
    span = lambda w: sum(w["s"] >= t - .25 for t in times)
    for k in sorted({span(w) for w in words}):
        part = [w for w in words if span(w) == k]
        groups = D.group_words(part, most)
        last = times[k] if k < len(times) else cap["end"] - cap["start"]
        for a, b in zip(groups, groups[1:]):  # "best | price" reads better as one, or as two and two
            if len(b["words"]) == 1 and len(a["words"]) > 2 and b["s"] - a["words"][-1]["e"] < .25:
                b["words"].insert(0, a["words"].pop())
                b["s"] = b["words"][0]["s"]
                a["e"] = min(a["e"], b["s"])
        for g in groups:
            g["s"], g["e"] = round(max(g["s"], times[k - 1] if k else 0), 3), round(min(g["e"], last), 3)
        out += [g for g in groups if g["e"] - g["s"] > .05]
    cap["groups"] = sorted([*(g for g in cap["groups"] if g not in here), *out], key=lambda g: g["s"])


def lift_captions(cap, L, size, mark=None):
    """The captions of a moment stand on the goods, never on the person. One that only repeats the type on the goods is left out."""
    ends = [s["t"] for s in L["shots"][1:]] + [L["end"] - L["start"] - (0 if L.get("stay") else duo.CLOSE)]
    kept = []
    for g in cap["groups"]:
        mid = cap["start"] + (g["s"] + g["e"]) / 2 - L["start"]
        shot = next((s for s, e in zip(L["shots"], ends) if s["t"] <= mid < e), None)
        if shot:
            big = {D.norm(w) for k in ("big", "sub") for w in str(shot["item"].get(k, "")).split()}
            rest = [w for w in g["words"] if not {D.norm(w["w"]), re.sub("^[وبل]", "", D.norm(w["w"]))} & big]
            if len(rest) < min(2, len(g["words"])):
                continue
            x, y = duo.captions_at(L, shot["layout"], size, cap["size"])
            g.update({"x": round(x, 1), "y": round(y, 1), **({"for": mark} if mark else {})})
            g["s"] = round(min(max(g["s"], L["start"] + shot["t"] + .14 - cap["start"]), g["e"] - .2), 3)  # the goods are there first
        kept.append(g)
    cap["groups"] = kept


def add(project, tl, analyses, st, brief, words, body_end, notes):
    """Puts the goods into a finished timeline of the usual kind."""
    size, fps = (tl["canvas"]["w"], tl["canvas"]["h"]), tl["canvas"]["fps"]
    cols = [c.strip() for c in (brief["colors"].split(",") if isinstance(brief.get("colors"), str) else brief.get("colors") or []) if str(c).strip()]
    if bad := [c for c in cols if not re.fullmatch(r"#[0-9a-fA-F]{6}", c)]:
        raise StudioError(f"colors are written like #1b2a4a,#ffd21f, not {bad[0]}")
    main, accent = (cols + [None, None])[:2]
    accent = accent or ("#ffffff" if main else st["palette"]["accent"])
    rtl = sum(D.is_arabic(w["w"]) for w in words) * 2 >= max(1, len(words)) if words else brief.get("language") == "ar"
    look_of = {"colors": {"main": main or st["palette"]["main"], "accent": accent}, "font": st["fonts"]["display"], "small": st["fonts"]["body"], "rtl": bool(rtl)}
    shots = plan(project, brief, words, body_end, notes)
    made = layers(tl, analyses, shots, look_of, body_end, fps)
    if not made:
        return
    if any(not L["face"] for L in made):
        notes.append("Nobody was found in part of the footage; there the middle of the picture stands beside the goods")
    head = brief.get("headline")
    if head and made[0]["start"] < 2.2:  # the goods are named at once, so the headline stands on them
        made[0]["title"] = {"text": head, "end": round(min(2.7, made[0]["end"] - .6) - made[0]["start"], 3)}
        notes[:] = [n for n in notes if not n.startswith(f"'{head}' ")] + [f"'{head}' stands on the first goods, where it can be read without sound"]
    kept = []
    for x in tl["layers"]:  # type behind the person makes room for the goods
        if x["id"].startswith("hero") and x.get("text") == head and made[0].get("title"):
            continue
        hit = min((L["start"] for L in made if x["id"].startswith("hero") and x["start"] < L["end"] and x["end"] > L["start"]), default=None)
        if hit is not None:
            if hit - x["start"] < .7:
                notes.append(f"'{x['text']}' was left out: the goods come at that moment")
                continue
            x = {**x, "end": hit}
        kept.append(x)
    i = next((i for i, x in enumerate(kept) if x["type"] in ("captions", "end_card")), len(kept))
    tl["layers"] = [*kept[:i], *made, *kept[i:]]
    cap = next((x for x in tl["layers"] if x["type"] == "captions"), None)
    if cap:
        if cols:
            cap["highlight"] = {**(cap.get("highlight") or {}), "color": accent if duo.ink_on(accent) != "#ffffff" else st["palette"]["accent"]}
        regroup(cap, changes(made), st["captions"]["max_words"])
        for L in made:
            lift_captions(cap, L, size)
    if cols and (card := next((x for x in tl["layers"] if x["type"] == "end_card"), None)):
        card.update({"bg": main, "bg2": accent + "30", "color": duo.ink_on(main), "accent": accent, "button_text": duo.ink_on(accent)})
    alone = sum(b - a for a, b, how, _ in shots if how == "product")
    notes.append(f"The speaker is on screen for {1 - alone / max(body_end, .1):.0%} of the speech")
    for a, b, how, item in shots:
        notes.append(f"  {a:5.1f}s to {b:.1f}s {how}: {item.get('asset') or item['big']}" + (f" | {item['label']}" if item.get("label") else ""))
    if shots[0][0] > 4:
        notes.append(f"The first picture comes at {shots[0][0]:.1f}s. Give the opening one as well: people decide in the first three seconds")
    return made


def sounds(made):
    fx = []
    for L in made:
        for i, s in enumerate(L["shots"]):
            t = L["start"] + s["t"]
            fx.append({"t": round(t, 3), "name": "swing_in" if i == 0 else "soft_air", "gain_db": -13 if i == 0 else -14})
            if s["item"].get("cut") or s["item"].get("big") or s["item"].get("label"):
                fx.append({"t": round(t + .32, 3), "name": "pop", "gain_db": -15})
            fx += [{"t": round(t + .75 + .6 * j, 3), "name": "swish", "gain_db": -18} for j in range(len(s["item"].get("mark", [])))]
        if not L.get("stay"):
            fx.append({"t": round(L["end"] - duo.CLOSE, 3), "name": "soft_air", "gain_db": -15})
    return fx
