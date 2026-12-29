"""Put one of the inserts of mfs_motion/inserts.py on a spoken word: finds the moment, makes room around the person, adds the sounds."""
import copy
import re
from pathlib import Path

import numpy as np

from mfs_motion.inserts import LAYERS as INSERTS
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director, jsonio
from .errors import StudioError

LAYERS = (*INSERTS, "duo")
KINDS = {"proof": 3.0, "ring": 3.2, "prints": 2.5, "grid": 2.7, "map": 2.4, "word": 1.7}  # seconds each one lasts
PICTURES = {"proof": (1, 1), "ring": (1, 10), "prints": (1, 4), "grid": (2, 5), "map": (0, 1), "word": (0, 1)}
CLIPS = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
FONT = "cairo:900 / montserrat:900"


def analyses(p):
    return [jsonio.load(f) for s in p.data["sources"] if (f := p.path("analysis", f"{s['id']}.json")).exists()]


def moment(words, phrase, nth=1):
    """When a word or a phrase is said in the finished film, and how often. A joined و ف ب ل ك or the article may be left out."""
    want = [director.norm(w) for w in phrase.split()]
    said = [director.norm(w["w"]) for w in words]
    bare = lambda w: re.sub(r"^[وفبلك]?(ال)?", "", w) if len(w) > 4 else w
    for same in (lambda a, b: a == b, lambda a, b: bare(a) == bare(b)):
        hits = [i for i in range(len(said) - len(want) + 1) if want and all(same(a, b) for a, b in zip(said[i:], want))]
        if hits:
            if not 1 <= nth <= len(hits):
                raise StudioError(f"'{phrase}' is said {len(hits)} times, so --nth goes from 1 to {len(hits)}")
            return words[hits[nth - 1]]["s"], len(hits)
    raise StudioError(f"'{phrase}' is not said in the film. Look at the words with: mfs transcript P")


def _pictures(p, files):
    """Names of the pictures in the project; files from outside are taken in."""
    out = []
    for f in files:
        if f in p.data["assets"]:
            name = f
        else:
            src = Path(f).expanduser()
            if not src.is_file():
                raise StudioError(f"No picture '{f}': give a file, or a name that was added with mfs add P file --as name")
            name = next((k for k, a in p.data["assets"].items() if a.get("sha256") == jsonio.file_sha256(src)), None)
            if name is None:
                base = re.sub(r"[^a-z0-9]+", "-", src.stem.lower()).strip("-") or "picture"
                name = next(n for i in range(1, 999) if (n := base if i == 1 else f"{base}-{i}") not in p.data["assets"])
                p.add_asset(name, src)
        file = p.path(p.data["assets"][name]["file"])
        clip = file.suffix.lower() in CLIPS
        if not clip:
            import skia
            try:
                ok = skia.Image.open(str(file)) is not None
            except (RuntimeError, ValueError):
                ok = False
            if not ok:
                raise StudioError(f"'{f}' cannot be read as a picture. Save it as JPG or PNG first")
        out.append({"asset": name, **({"clip": True} if clip else {})})
    return out


def areas(texts):
    """[[x, y, w, h]] from "x,y,w,h", as parts of a picture."""
    out = []
    for q in texts:
        try:
            v = [float(k) for k in q.split(",")]
        except ValueError:
            v = []
        if len(v) != 4 or min(v) < 0 or max(v) > 1 or v[2] <= 0 or v[3] <= 0:
            raise StudioError(f"'{q}' is not an area: write x,y,width,height as parts of the picture, such as .08,.42,.80,.07")
        out.append(v)
    return out


def _captions(tl, t0, t1):
    """[top, bottom] of the captions during a moment."""
    out = [(g.get("y", x.get("y")), x.get("size", 60)) for x in tl["layers"] if x["type"] == "captions" and x.get("enabled", True)
           for g in x["groups"] if x["start"] + g["s"] < t1 and x["start"] + g["e"] > t0]
    out = [(y, s) for y, s in out if y is not None]
    return [min(y - 1.25 * s for y, s in out), max(y + 1.25 * s for y, s in out)] if out else None


def _until(tl, A, size, t0, t1):
    """The end of the moment: earlier, if a cut puts the person somewhere else."""
    fps, W = tl["canvas"]["fps"], size[0]
    for s in tl["segments"][1:]:
        c = s["start"] / fps
        if t0 + 1.2 <= c < t1 - .1:
            a, b = (np.array(director._face_boxes(tl["segments"], A, fps, size, *q)) for q in ((max(t0, c - .8), c - .25), (c + .25, min(t1, c + 1))))
            if len(a) and len(b) and np.abs(np.median(a, 0) - np.median(b, 0)).max() > .10 * W:
                return c
    return t1


def _room(H, head, cap, low=.86):
    """The free band under the chin: over the captions or under them, whichever is higher."""
    top, end = head[3] + .012 * H, low * H
    if not cap or cap[0] > end or cap[1] < top:
        return top, end
    above, under = (top, cap[0] - 16), (max(top, cap[1] + 16), end)
    return above if above[1] - above[0] >= .6 * (under[1] - under[0]) else under


def place(kind, size, head, cap, count, whole=None):
    """Settings that say where the insert stands. head: the usual [left, top, right, bottom] of the head, whole: everywhere it goes."""
    W, H = size
    k = min(W, H) / 1080
    whole = whole or head
    hw, cx = head[2] - head[0], (head[0] + head[2]) / 2
    if kind == "ring":
        u = min(max(hw / 290, .8 * k), 1.32 * k, max(.6 * k, min(cx, W - cx) / 400))
        return {"x": round(cx, 1), "y": round(head[3] - 108 * u, 1), "u": round(u, 3)}
    if kind == "prints":
        side = min(whole[0], W - whole[2])
        w = min(max(min(1.0 * hw, 1.35 * side), .20 * W), .36 * W)
        h, y = w * 355 / 282, (head[1] + head[3]) / 2
        out = []
        for i in range(count):
            left, up = i % 2 == 0, i // 2
            x = max(whole[0] + .10 * w - w / 2, w / 2 + .025 * W) if left else min(whole[2] - .10 * w + w / 2, W - w / 2 - .025 * W)
            top = y - 1.02 * h * up + (.05 * h if not left else -.05 * h)
            if top - h / 2 < .05 * H:
                top = y + 1.06 * h + (.05 * h if not left else -.05 * h)
            free = whole[0] if left else W - whole[2]
            if free < .62 * w and whole[1] - .22 * h - h / 2 > .05 * H:  # it would hide behind the head, so it looks out over it
                top, x = whole[1] - .22 * h, (max(w / 2 + .03 * W, whole[0] - .1 * w) if left else min(W - w / 2 - .03 * W, whole[2] + .1 * w))
            out.append({"x": round(x, 1), "y": round(top, 1), "w": round(w, 1), "h": round(h, 1), "rot": (-5 if left else 5) * (1 if up == 0 else -.8), "t": round(i * 5 / 30, 3)})
        return {"items": out, "u": round(w / 282, 3)}
    if kind == "grid":
        top, end = _room(H, whole, cap)
        gap, m = .013 * W, .04 * W
        low = min(count, 3) if count != 4 else 2
        w = min(.24 * W, (W - 2 * m - (low - 1) * gap) / low, max(.13 * W, (end - top) / 1.36))
        h, x0 = w * 1.34, (W - low * w - (low - 1) * gap) / 2
        lower = [[x0 + i * (w + gap), top + (.05 * h if low == 3 and i == 1 else 0)] for i in range(low)]
        boxes = []
        sides = [whole[0] - m - gap, W - whole[2] - m - gap][:count - low]
        beside = min(sides, default=0) >= .19 * W  # both next to the head, or both in the corners above it
        for i, free in enumerate(sides):
            uw = min(.255 * W, *sides) if beside else .25 * W
            y1 = top - gap if beside else max(whole[1] - gap, .07 * H + .8 * uw)
            left = m + (free - uw) / 2 if beside else m
            x = left if i == 0 else W - left - uw if not beside else W - m - uw - (free - uw) / 2
            boxes.append([x, max(.07 * H, y1 - uw * 1.36), x + uw, y1])
        boxes += [[x, y, x + w, y + h] for x, y in lower]
        return {"boxes": [[round(q, 1) for q in b] for b in boxes], "u": round(k, 3)}
    if kind == "map":
        top = .06 * H
        w = min(max(1.62 * hw, .42 * W), .56 * W)
        h = w * 640 / 481
        if whole[1] - .315 * h < top:  # little room over the head: a smaller card, then one that looks out at the side
            h = max((whole[1] - top) / .315, .22 * H)
            w = h * 481 / 640
        y0 = max(top, whole[1] - .315 * h)
        x = cx
        if whole[1] - y0 < .28 * h:
            left = whole[0] > W - whole[2]
            x = max(w / 2 + .03 * W, whole[0] - .42 * w) if left else min(W - w / 2 - .03 * W, whole[2] + .42 * w)
        x = min(max(x, w / 2 + .03 * W), W - w / 2 - .03 * W)
        return {"x": round(x, 1), "y": round(y0 + h / 2, 1), "w": round(w, 1), "h": round(h, 1), "u": round(w / 481, 3)}
    top, end = _room(H, whole, cap)
    return {"band": [top, end], "u": round(k, 3)}


def _busy(tl, t0, t1, notes):
    """Stops when another insert is on screen, and tells what else is."""
    others = [x for x in tl["layers"] if x.get("enabled", True) and x["type"] not in ("video", "subject", "captions", "fx", "progress_bar", "light_leak", "particles", "frame", "transition") and x["start"] < t1 - .05 and x["end"] > t0 + .05]
    if busy := [x["id"] for x in others if x["type"] in LAYERS]:
        raise StudioError(f"{busy[0]} is on screen at that moment. One insert at a time: choose another word, or take it away with: mfs effect P remove --id {busy[0]}")
    if others:
        notes.append(f"On screen at the same time: {', '.join(x['id'] for x in others[:4])}. Look at the preview, and take one of them away where they get in each other's way")


def _proof(p, tl, A, size, t0, end, seconds, pictures, labels, mark, hide, colours, sound, notes):
    """A real screenshot over the speaker, who moves down for it; a highlighter runs over the lines that count."""
    from mfs_comp import duo

    from . import duo_director
    item = {**_pictures(p, pictures)[0], "proof": True, **({"mark": list(mark)} if mark else {}), **({"hide": list(hide)} if hide else {}), **({"label": labels[0]} if labels else {})}
    if item.get("clip"):
        raise StudioError("A proof is a screenshot (JPG or PNG), not a clip")
    fps, st = tl["canvas"]["fps"], director.styles().get(str(tl.get("style")), {})
    card = next((x["start"] for x in tl["layers"] if x["type"] == "end_card" and x.get("enabled", True)), end)
    t1 = min(card, t0 + (seconds or max(KINDS["proof"], 1.8 + .6 * len(mark))))
    if t1 - t0 < 1.5:
        raise StudioError(f"Only {t1 - t0:.1f}s are left there; a proof needs at least 1.5s to be read")
    _busy(tl, t0, t1, notes)
    drawn = [x for x in tl["layers"] if x["type"] in ("collage", "motion", "pop", "world", "halftone", "dot", "app3d", "poem", "magazine", "journey", "diorama", "tower", "tale") and x["start"] < t1 and x["end"] > t0]
    faces = [] if drawn else duo_director.faces(tl, A, t0, t1)
    pal, cols = st.get("palette", {}), [c.strip() for c in str(p.data["brief"].get("colors") or "").split(",") if re.fullmatch(r"#[0-9a-fA-F]{6}", c.strip())]
    main, accent = (list(colours or cols) + [None, None])[:2]
    said = director.words_on_timeline(tl["segments"], A, fps)
    look = {"colors": {"main": main or pal.get("main") or "#1b2a4a", "accent": accent or pal.get("accent", "#ffd21f")}, "font": st.get("fonts", {}).get("display", FONT), "small": st.get("fonts", {}).get("body", FONT),
            "rtl": sum(director.is_arabic(w["w"]) for w in said) * 2 >= len(said)}
    ident = next(n for i in range(1, 999) if not any(x["id"] == (n := f"proof-{i}") for x in tl["layers"]))
    L = duo_director.layers(tl, A, [(t0, t1, "split" if faces else "product", item)], look, card, fps)[0]
    L = {**L, "id": ident, "face": faces}
    if not faces:
        notes.append("Nobody is in the picture there, so the card fills it for a moment")
    if not mark:
        notes.append("Nothing is marked. Look at the picture and give the line that counts: --mark x,y,w,h as parts of it, such as .08,.42,.80,.07")

    def change(t):
        t = copy.deepcopy(t)
        lay = t["layers"]
        i = next((i for i, x in enumerate(lay) if x["type"] in ("captions", "end_card")), len(lay))
        lay.insert(i, L)
        for cap in [x for x in lay if x["type"] == "captions" and x.get("groups")]:
            most = max(len(g["words"]) for g in cap["groups"])
            duo_director.regroup(cap, duo_director.changes([x for x in lay if x["type"] == "duo"]), most, only=(t0, L["end"]))
            duo_director.lift_captions(cap, L, size, ident)
        if sound:
            t["audio"]["sfx"] = sorted([*t["audio"].get("sfx", []), *({**e, "for": ident} for e in duo_director.sounds([L]))], key=lambda e: e["t"])
        return t
    notes.insert(0, f"{ident}: {t0:.2f}s to {t1:.2f}s")
    return change, ident, notes


def add(p, kind, word=None, at=None, nth=1, seconds=None, pictures=(), text=None, sub=None, labels=(), water=None, look=None, colours=None, sound=True, mark=(), hide=()):
    """Returns (function that changes the timeline, id, notes)."""
    tl = T.Document(p).load()
    fps, size, end = tl["canvas"]["fps"], (tl["canvas"]["w"], tl["canvas"]["h"]), T.seconds(tl)
    W, H = size
    A, notes = analyses(p), []
    if (word is None) == (at is None):
        raise StudioError("Say when: --word with a word that is said, or --at with a second of the film")
    if word is not None:
        at, often = moment(director.words_on_timeline(tl["segments"], A, fps), word, nth)
        if often > 1:
            notes.append(f"'{word}' is said {often} times; this is number {nth} (--nth picks another)")
    t0 = float(np.ceil(at * fps - 1e-3)) / fps  # on the word or a moment after it, never before
    lo, hi = PICTURES[kind]
    if not lo <= len(pictures) <= hi:
        raise StudioError(f"'{kind}' takes {lo} to {hi} pictures or clips, not {len(pictures)}" if lo else f"'{kind}' takes at most one picture")
    if (mark or hide) and kind != "proof":
        raise StudioError("--mark and --hide belong to a proof")
    if kind == "proof":
        return _proof(p, tl, A, size, t0, end, seconds, pictures, labels, mark, hide, colours, sound, notes)
    faces = director._face_boxes(tl["segments"], A, fps, size, t0, min(end, t0 + (seconds or KINDS[kind])))
    t1 = min(end, t0 + (seconds or KINDS[kind]))
    if faces and not seconds and (c := _until(tl, A, size, t0, t1)) < t1:
        notes.append(f"It ends at the cut at {c:.2f}s, where the person stands elsewhere")
        t1, faces = c, director._face_boxes(tl["segments"], A, fps, size, t0 + .2, c - .23)
    if t1 - t0 < .8:
        raise StudioError(f"Only {t1 - t0:.1f}s are left there; an insert needs at least 0.8s")
    items = _pictures(p, pictures)
    st = director.styles().get(str(tl.get("style")), {})
    font = st.get("fonts", {}).get("display", FONT)
    if faces:
        f = np.array(faces, float)
        head, whole = np.median(f, 0).tolist(), [*np.percentile(f[:, :2], 8, 0).tolist(), *np.percentile(f[:, 2:], 92, 0).tolist()]
    else:
        head = whole = [.37 * W, .24 * H, .63 * W, .47 * H]  # nobody in the picture: the middle of it
    cap = _captions(tl, t0, t1)
    spot = place(kind, size, head, cap, len(items), whole)
    ident = next(n for i in range(1, 999) if not any(x["id"].startswith(n := f"{kind}-{i}") for x in tl["layers"]))
    base = {"id": ident, "start": round(t0, 3), "end": round(t1, 3)}
    n, back, front, hits = t1 - t0, [], [], []
    if kind == "ring":
        one = {**base, "type": "photo_ring", "items": items, **spot}
        back, front = [{**one, "id": f"{ident}-back", "half": "back"}], [{**one, "id": f"{ident}-front", "half": "front"}]
        hits = [("swing_in", .1, -13), ("soft_air", n - .3, -15)]
    elif kind == "prints":
        back = [{**base, "type": "photo_prints", "u": spot["u"], "items": [{**a, **b} for a, b in zip(items, spot["items"])]}]
        hits = [("click", i["t"], -9) for i in spot["items"]] + [("pop", i["t"], -14) for i in spot["items"]]
    elif kind == "grid":
        its = [{**a, "box": b, "t": round(.1 * i + (.07 if i == 4 else 0), 3)} for i, (a, b) in enumerate(zip(items, spot["boxes"]))]
        for it, q in zip(its, labels):
            if q.strip():
                it["label"] = q.strip()
        front = [{**base, "type": "photo_grid", "u": spot["u"], "font": font, "items": its}]
        hits = [("pop", i["t"], -13) for i in its]
    elif kind == "map":
        name = text or word
        if not name:
            raise StudioError("A map needs the name of the place: --text")
        back = [{**base, "type": "map_card", "text": name.strip(director.PUNCT), "font": font, **spot, "water": water or "none", "look": look or "night", "seed": sum(map(ord, name)) % 997,
                 **({"sub": sub} if sub else {}), **({"accent": colours[0]} if colours else {}), **({"asset": items[0]["asset"]} if items else {})}]
        hits = [("click", 0, -9), ("click", .09, -11), ("soft_air", .12, -14), ("pop", .3, -14)]
    else:
        from mfs_type.layout import cached, fit_size
        name, (a, b) = (text or word or "").strip(director.PUNCT), spot.pop("band")
        if not name:
            raise StudioError("Which word? Give --word or --text")
        s = min(fit_size(name, font, W * .86, max(.05 * H, min(.15 * H, b - a)), wrap=False), .24 * W)
        x0, y0, x1, y1 = cached(name, font, round(s, 1), None, "center").bounds
        accent = st.get("palette", {}).get("accent", "#7b3cff")
        from mfs_motion.graphics import _blend
        front = [{**base, "type": "photo_word", "text": name, "font": font, "size": round(s, 1), "x": W / 2, "y": round(min(a + (y1 - y0) / 2 + .02 * H, b - (y1 - y0) / 2), 1), **spot,
                  **(items[0] if items else {"colors": colours or [accent, "#ffffff", _blend(accent, "#000000", .6)]})}]
        hits = [("snap", 0, -13)]
    _busy(tl, t0, t1, notes)
    if back and not faces:
        notes.append("Nobody was found in the picture there, so it stands in the middle, in front")

    def change(t):
        t = {**t, "layers": list(t["layers"]), "audio": {**t["audio"], "sfx": list(t["audio"].get("sfx", []))}}
        L = t["layers"]
        kinds = [x["type"] for x in L]
        if faces and back and "subject" not in kinds:  # right on the footage, so that nothing else changes its place
            L.insert(1, {"id": "person", "type": "subject", "matte": {**CLEAN_EDGE}, "shapes": [], "shadow": .2})
        kinds = [x["type"] for x in L]
        if faces:
            i = kinds.index("subject") if "subject" in kinds else 0
            L[i + 1:i + 1] = front
            L[i:i] = back if back else []
        else:
            i = kinds.index("captions") if "captions" in kinds else len(L)
            L[i:i] = back + front
        if sound:
            t["audio"]["sfx"] += [{"t": round(min(end - .05, max(0, t0 + q)), 3), "name": name, "gain_db": g, "for": ident} for name, q, g in hits]
            t["audio"]["sfx"].sort(key=lambda e: e["t"])
        return t
    notes.insert(0, f"{ident}: {t0:.2f}s to {t1:.2f}s")
    return change, ident, notes


def remove(ident):
    """An insert goes with both its halves and its sounds."""
    ident = re.sub(r"-(back|front)$", "", ident)

    def change(t):
        gone = [x for x in t["layers"] if x["type"] in LAYERS and re.sub(r"-(back|front)$", "", x["id"]) == ident]
        if not gone:
            have = sorted({re.sub(r'-(back|front)$', '', x['id']) for x in t['layers'] if x['type'] in LAYERS})
            raise StudioError(f"No insert '{ident}'. There are: {', '.join(have) or 'none'}")
        layers = [x if x["type"] != "captions" else {**x, "groups": [{k: v for k, v in g.items() if k not in ("x", "y", "for")} if g.get("for") == ident else g for g in x["groups"]]} for x in t["layers"] if x not in gone]
        return {**t, "layers": layers, "audio": {**t["audio"], "sfx": [e for e in t["audio"].get("sfx", []) if e.get("for") != ident]}}
    return change
