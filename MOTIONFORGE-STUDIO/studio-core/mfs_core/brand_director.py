"""Automatic editor for the brand motion style ("directing": "brand_motion"): speech becomes a chain of short, designed shots.

Every word on screen was spoken or stands in the brief. What is said picks the shot: a list of amounts flies in on balls, products
become a wall of posters, and words such as money, home or idea bring one of the studio's own 3D pictures. The person is always a
layer of their own; type stands beside or behind them, never across them. No way out of a shot is used twice in a row.
"""
import itertools

import numpy as np

from mfs_audio import synth
from mfs_footage.speech import is_arabic
from mfs_motion import brand_scenes as S
from mfs_motion.collage import _mix
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T
from mfs_type.layout import cached, fit_size

from . import collage_director as C
from . import director as D
from .errors import StudioError
from .scene_director import _find

# parts of words that bring a picture of the studio's
TOPICS = {"cash": "سعر اسعار فلوس مبلغ دينار دولار ارباح ربح خساره تخسر مبيعات توفير price money profit sales",
          "keys": "مفتاح مفاتيح شقه شقق سكن تمليك بيتك منزل house home keys apartment",
          "megaphone": "اعلان اعلانات تسويق حمله حملات عرض عروض خصم تخفيض marketing offer discount campaign",
          "astronaut": "فكره افكار ابداع مستقبل نجاح تصميم مميز طموح idea ideas creative future success",
          "tower": "عقار عقارات برج ابراج استثمار مجمع property tower invest", "flats": "عماره عمارات بنايه بناء مشروع مشاريع building project"}
FEEL = "يحس احساس شعور زبون زبائن زباين عملاء مشترين راضي feel customer customers clients"
SHOT_FOR = {"cash": "flat", "keys": "flat", "megaphone": "scroll", "astronaut": "jump", "tower": "arch", "flats": "ring"}


def colours(st, brief):
    """The palette of a scene: the brand's main colour and its second, warm one. White type stands on both."""
    from mfs_qc.checks import _rgb, contrast
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the brand's main colour first, then its second one")
    pal = st["palette"]
    main, hot = asked[0] if asked else pal["main"], asked[1] if len(asked) > 1 else pal["hot"] if not asked else asked[0]
    white = _rgb("#ffffff")
    while contrast(_rgb(main), white) < 5:
        main = _mix(main, "#000000", 0.08)
    if len(asked) == 1:  # one colour only: the second is a lighter step of it
        hot = _mix(main, "#ffffff", 0.28)
    while contrast(_rgb(hot), white) < 3.1:
        hot = _mix(hot, "#000000", 0.06)
    return {"main": main, "hot": hot, "deep": _mix(main, "#1450d2", 0.18) if not asked else _mix(main, "#000000", 0.10), "night": _mix(main, "#000000", 0.55), "light": pal["light"], "ink": pal["ink"]}


# --- type -----------------------------------------------------------------------------------------------

def stacks(words, brief, st):
    """What is read together: a small line, one LARGE one, a small line. [{"s", "e", "rows": [{"text", "times", "main", "key"}]}]"""
    out = []
    for b in C.beats(words, brief, st):
        rows = [dict(r) for r in b["rows"]]
        p = out[-1] if out else None
        n = sum(len(r["text"].split()) for r in rows)
        if p and p["n"] + n <= 6 and b["s"] - p["e"] < 0.30 and b["e"] - p["s"] < 2.3 and not p["rows"][-1]["text"].endswith((".", "!", "?", "؟")):
            both = p["rows"] + rows
            best = max(range(len(both)), key=lambda i: (both[i]["v"], i))
            merged = []
            for i, r in enumerate(both):
                r["main"] = i == best
                if merged and not r["main"] and not merged[-1]["main"]:
                    q = merged[-1]
                    q.update(text=f"{q['text']} {r['text']}", times=q["times"] + r["times"], key=q["key"] or r["key"])
                else:
                    merged.append(r)
            p.update(rows=merged, e=b["e"], n=p["n"] + n)
        else:
            out.append({"s": b["s"], "e": b["e"], "rows": rows, "n": n})
    return out


def series(words, brief):
    """Things of equal weight that the brief lists ("equal": ["men|women|children"]) stand below each other in one size."""
    said = [D.norm(w["w"]) for w in words]
    for q in brief.get("equal") or []:
        parts = [[D.norm(x) for x in p.split()] for p in q.split("|")]
        flat = [x for p in parts for x in p]
        i = next((i for i in range(len(said) - len(flat) + 1) if said[i:i + len(flat)] == flat), None)
        if i is not None:
            rows = []
            for p, text in zip(parts, q.split("|")):
                rows.append({"text": text, "times": [w["s"] for w in words[i:i + len(p)]], "main": True, "key": True})
                i += len(p)
            return {"s": rows[0]["times"][0], "e": words[i - 1]["e"], "rows": rows}, i - len(flat), i
    return None


def _early(b, limit):
    """The word that flies in needs time to land. If the main one is said later than `limit`, the opening words take its place."""
    main = next((r for r in b["rows"] if r["main"]), None)
    if main is None or main["times"][0] <= limit:
        return
    ws = [(w, t) for r in b["rows"] for w, t in zip(r["text"].split(), r["times"])]
    n = 2 if len(ws) > 2 and len(ws[0][0] + ws[1][0]) <= 9 else 1
    row = lambda q, main: {"text": " ".join(w for w, _ in q), "times": [t for _, t in q], "main": main, "key": main, "v": 0}
    b["rows"] = [row(ws[:n], True), row(ws[n:], False)] if len(ws) > n else [row(ws, True)]


def _ink(text, font, size):
    b = cached(text, font, size, None, "center").bounds
    return b[2] - b[0], b[3] - b[1]


def block(rows, area, F, big=340, small=92):
    """Place the lines of one stack in an area (middle x, middle y, width, height). Returns lines with size and place."""
    x, y, w, h = area
    fonts = [F["display"] if r.get("main") or r.get("key") else F["body"] for r in rows]
    sizes = [min(big if r.get("main") else small, fit_size(r["text"], f, w, h, 1.0, wrap=False)) for r, f in zip(rows, fonts)]
    even = len(rows) > 1 and all(r.get("main") for r in rows)
    if even:
        sizes = [min(sizes)] * len(rows)
    top = max((s for s, r in zip(sizes, rows) if r.get("main")), default=None)
    if top:  # a small line stays clearly smaller than the large one
        sizes = [s if r.get("main") else min(s, 0.62 * top) for s, r in zip(sizes, rows)]
    for _ in range(24):
        high = [_ink(r["text"], f, s)[1] for r, f, s in zip(rows, fonts, sizes)]
        gap = 0.13 * min(sizes) + 12 if even else 0.30 * min(sizes) + 14
        if sum(high) + gap * (len(rows) - 1) <= h:
            break
        sizes = [s * (0.95 if even else 0.92) for s in sizes]
    at, out = y - (sum(high) + gap * (len(rows) - 1)) / 2, []
    for r, f, s, k in zip(rows, fonts, sizes, high):
        out.append({"text": r["text"], "font": f, "size": round(s, 1), "x": x, "y": round(at + k / 2, 1), "width": w})
        at += k + gap
    return out


def _lines(bs, a, area, F, tone, **kw):
    """Timed lines for the stacks of one scene, each giving way to the next."""
    out = []
    for n, b in enumerate(bs):
        stop = round(bs[n + 1]["s"] - 0.16 - a, 3) if n + 1 < len(bs) else None
        for r, p in zip(b["rows"], block(b["rows"], area, F, **kw)):
            ts = [round(max(0.0, t - a - 0.10), 3) for t in r["times"]]
            q = {**p, "t": ts[0], "times": ts, "move": "rise", "tone": tone}
            if r.get("main"):
                q["main"] = True
            if stop is not None:
                q["end"] = max(stop, round(ts[-1] + 0.2, 3))
            out.append(q)
    return out


def _keep_together(rows, words, brief):
    """Words that the brief writes together ("more|details") are not torn apart by a cut."""
    tied = {(C._bare(x), C._bare(y)) for k in brief.get("keywords") or [] for q in [k.replace("|", " ").split()] for x, y in zip(q, q[1:])}
    for p, q in zip(rows, rows[1:]):
        while q["j"] - q["i"] > 1 and p["kind"] != "list" and "items" not in q and (C._bare(words[p["j"] - 1]["w"]), C._bare(words[p["j"]]["w"])) in tied:
            p["j"] += 1
            q["i"] += 1
            p["b"] = q["a"] = round(max(p["a"] + 0.5, words[q["i"]]["s"] - C.LEAD), 4)


# --- which shot for which words ---------------------------------------------------------------------------

def topic(words, used=()):
    """The studio's picture that belongs to what is said, if there is one."""
    said = [D.norm(w["w"]) for w in words]
    for name, keys in TOPICS.items():
        if name not in used and any(k in w and len(w) - len(k) < 5 for k in keys.split() for w in said):
            return name
    return None


def pictured(words, pictures, used):
    """The client's picture that the brief ties to a word said here: {"asset": name, "say": word}."""
    said = [D.norm(w["w"]) for w in words]
    for q in pictures:
        if q["asset"] not in used and all(any(D.norm(k) in w for w in said) for k in q["say"].replace("|", " ").split()):
            return {k: v for k, v in q.items() if k != "say"}
    return None


def levels(project, segs, fps, end):
    """How loud the voice is on the timeline, 30 values a second from 0 to 1: a drawn character opens its mouth to it."""
    from mfs_core.media import read_audio
    out, wav = np.zeros(int(end * 30) + 2), {}
    for s in segs:
        if s["source"] not in wav:
            x = read_audio(project.path("work", f"{s['source']}.wav"), 16000, mono=True)
            x = x[:len(x) // 160 * 160].reshape(-1, 160)
            wav[s["source"]] = np.sqrt((x.astype(np.float64) ** 2).mean(1))
        e = wav[s["source"]]
        for f in range(int(s["start"] / fps * 30), int((s["start"] + s["out"] - s["in"]) / fps * 30)):
            i = int(((f + 0.5) / 30 + (s["in"] - s["start"]) / fps) * 100)
            if f < len(out) and 0 <= i < len(e):
                out[f] = e[max(0, i - 2):i + 3].mean()
    top = np.percentile(out[out > 0.1 * out.max()], 92) if out.max() > 0 else 1
    return np.clip(out / top, 0, 1) ** 0.8


def feels(words): return any(k in D.norm(w["w"]) for k in FEEL.split() for w in words)


def choose(rows, words, brief, tall, blank=False):
    """Give every scene its shot: r["shot"], and what stands in it: r["figure"]. blank: there is no footage to show."""
    used, things = set(), str(brief.get("things", "yes")).lower() not in ("no", "none", "false")
    turn = plain = shown = 0
    products, pictures = brief.get("products") or [], brief.get("pictures") or []
    order = ["flat", "arch", "card", "jump", *(["ring"] if tall else [])]
    for n, r in enumerate(rows):
        mine, long, last = words[r["i"]:r["j"]], r["b"] - r["a"], rows[n - 1]["shot"] if n else None
        r["figure"] = None
        mine_ = pictured(mine, pictures, used)
        name = topic(mine, used) if things and not mine_ else None
        if r["kind"] == "list":
            r["shot"] = "dots"
        elif r["kind"] == "products":
            r["shot"], r["figure"] = ("wall", None) if len(products) > 1 else ("arch" if last != "arch" else "jump", products[0])
        elif r["kind"] == "place":
            r["shot"], r["figure"] = ("ring" if tall and last != "ring" else "arch" if last != "arch" else "jump", {"prop": "flats"}) if things else ("word", None)
        elif mine_ and (n or blank) or blank and not name and products and (n == 0 or not rows[n - 1]["figure"] and last != "wall"):
            r["figure"] = mine_ or products[shown % len(products)]
            if mine_:
                used.add(mine_["asset"])
                wish = r["figure"].pop("shot", None)
            else:
                shown += 1
            for _ in range(4):
                r["shot"] = ("arch", "jump", "turn", "ring" if tall else "arch")[turn % 4]
                turn += 1
                if r["shot"] != last and (long >= 1.5 or r["shot"] == "jump"):
                    break
            if mine_ and wish:
                r["shot"] = wish
        elif n == 0 and not blank:
            r["shot"] = "reveal"
        elif r["kind"] == "photo" and not blank:  # nobody in the picture: the footage itself, or type
            r["shot"] = "card" if last != "card" else "word"
        elif r["kind"] == "speaker":
            if last == "arch":
                shot = "turn"
            else:
                for _ in order:
                    shot = order[turn % len(order)]
                    turn += 1
                    if shot != last and (long >= 1.5 or shot in ("flat", "jump")):
                        break
            r["shot"] = shot
            r["figure"] = None if shot == "card" else "person"
        elif name:
            used.add(name)
            shot = SHOT_FOR[name]
            if shot == "ring" and not tall or shot == "ring" and last == "ring":
                shot = "arch"
            r["shot"], r["figure"] = shot if shot != last else "jump" if last != "jump" else "turn", {"prop": name}
        else:
            r["shot"] = "word"
            plain += 1
            if plain % 2 == 0 and long >= 1.4 and last != "scroll":
                r["shot"] = "scroll"
    return rows


# --- the footage ------------------------------------------------------------------------------------------------

def _window(info, seg, head, size):
    """The part of the picture that fills the frame, with the person in it: fractions of the picture."""
    W, H, A = info["width"], info["height"], size[0] / size[1]
    w, h = min(1.0, H * A / W), min(1.0, W / A / H)
    if head is not None:
        cx, y0 = (head[0] + head[2]) / 2, (head[1] + head[3]) / 2 - 0.36 * h
    else:
        c = C.S_center(seg)
        cx, y0 = c[0] / W, c[1] / H - 0.45 * h
    x0, y0 = min(max(0, cx - w / 2), 1 - w), min(max(0, y0), 1 - h)
    return [round(float(v), 4) for v in (x0, y0, x0 + w, y0 + h)]


def footage(eye, a, b, size):
    """({source: window}, middle of the face, top of the head) in the units of a scene that shows the footage."""
    P, heads, box, face, top = S.stage(*size), eye.faces(a, b), {}, None, None
    for s, _, _ in eye.parts(a, b):
        src, h = s["source"], heads.get(s["source"])
        if src in box:
            continue
        hd = np.median(np.array(h), 0) if h else None
        box[src] = q = _window(eye.an[src]["info"], s, hd, size)
        if h:
            up = float(np.percentile(np.array(h)[:, 1], 5))
            at = lambda u, v: ((u - q[0]) / (q[2] - q[0]) * 2 * P["hw"] - P["hw"], (v - q[1]) / (q[3] - q[1]) * 2 * P["hh"] - P["hh"])
            y = at(0, up)[1]
            top = y if top is None else min(top, y)
            face = face or [round(float(v), 1) for v in at((hd[0] + hd[2]) / 2, (hd[1] + 2 * hd[3]) / 3)]
    return box, face, top


# --- the whole thing -----------------------------------------------------------------------------------------------

TONE = {"reveal": "white", "card": "white", "flat": "white", "arch": "white", "wall": "white", "ring": "white"}


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F = project.data["brief"], project.fps, st["fonts"]
    spoken = any(a["speech"]["words"] for a in analyses)
    tl = T.new(*size, fps, name)
    tl["segments"] = segs = D.cut(analyses, st, brief, size, fps, None if spoken else 60 / synth.MOODS[st["music"]["mood"]][0])
    cta, body = brief.get("cta"), segs[-1]["start"] + T.length(segs[-1])
    words = [w for w in C.mark_pauses(D.words_on_timeline(segs, analyses, fps), segs, analyses, fps) if w["s"] < body / fps]
    if cta:  # the last words can be said over the end card: it starts with them
        last = _find(words, brief["end_on"], 0) if brief.get("end_on") and words else None
        whole = body
        if last:
            body = round(max(0, last[0] - 0.12) * fps)
            words = [w for w in words if w["s"] < last[0] - 1e-6]
        segs[-1]["hold"] = max(round(3.1 * fps) - (whole - body), round(0.6 * fps))
        if brief.get("length"):  # a film sold as 15 seconds is 15 seconds: the end card stays that much longer, up to two
            more = round(float(brief["length"]) * fps) - segs[-1]["start"] - T.length(segs[-1])
            segs[-1]["hold"] += max(0, min(more, 2 * fps))
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end, body_end = T.seconds(tl), body / fps
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None},
                    {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}]
    pal, at, eye = colours(st, brief), S.stage(*size), C.Eye(project, tl, analyses, say)
    tall, hh, hw = size[1] > 1.5 * size[0], at["hh"], at["hw"]
    products, asked = brief.get("products") or [], [k.replace("|", " ") for k in brief.get("keywords") or []]

    if words:
        rows = C.plan(words, brief, st, body_end, eye.person)
    else:  # silent footage: a scene for every shot or two, cut on the beat
        rows, starts = [], [0.0]
        for s in segs[1:]:
            if s["start"] / fps - starts[-1] >= 1.5 and body_end - s["start"] / fps >= 1.2:
                starts.append(s["start"] / fps)
        for n, (a, b) in enumerate(zip(starts, [*starts[1:], body_end])):
            rows.append({"kind": "products" if products and n == 1 else "speaker" if eye.person(a, b) else "photo", "i": 0, "j": 0, "a": a, "b": b})
    if project.blank and len(rows) > 1 and rows[1]["b"] - rows[0]["a"] <= 3.6 and rows[0]["b"] - rows[0]["a"] < 1.5 and pictured(words[rows[1]["i"]:rows[1]["j"]], brief.get("pictures") or [], ()):
        rows[1].update(i=rows[0]["i"], a=rows[0]["a"])  # the picture is there from the first word
        rows.pop(0)
    _keep_together(rows, words, brief)
    snap = lambda t: round(t * fps) / fps
    for r in rows:
        r["a"], r["b"] = snap(r["a"]), snap(r["b"])
    headline = C._rows(brief.get("headline"))
    opening = bool(headline) and (not words or not C.spoken_early(headline, words))
    choose(rows, words, brief, tall, project.blank)

    signs = {"logo": "logo"} if "logo" in project.data["assets"] else {"brand": brief["brand"].replace("|", " ")} if brief.get("brand") else {}
    if brief.get("footer"):
        signs["footer"] = brief["footer"]
    wall_sign = (brief.get("brand") or (cta or {}).get("headline") or "").replace("|", " ").strip()
    layers, sfx, left = [], [], {"badge": brief.get("badge"), "name": brief.get("name")}
    ding = lambda t, what, g: sfx.append({"t": round(min(max(t, 0), end), 3), "name": what, "gain_db": g})

    dark = itertools.cycle(("main", "hot"))

    def ground(L):
        """Without footage many scenes of type follow each other: white and a brand colour take turns. Returns the tone of the type."""
        before = layers[-1] if layers else {"kind": "arch"}
        white = before.get("ground", "main" if before["kind"] in ("flat", "arch", "wall") else "light") != "light"
        L["ground"] = "light" if white else next(dark)
        return "main" if white else "white"

    for n, r in enumerate(rows):
        a, b, shot = r["a"], r["b"], r["shot"]
        mine, long = words[r["i"]:r["j"]], b - a
        bs, even = stacks(mine, brief, st), series(mine, brief)
        if even:
            bs = [*stacks(mine[:even[1]], brief, st), even[0], *stacks(mine[even[2]:], brief, st)]
        extra = asked.pop(0) if not words and asked and n else None
        if extra:
            ws = extra.split()
            bs = [{"s": a + 0.25, "e": b, "rows": [{"text": extra, "times": [a + 0.25 + 0.12 * i for i in range(len(ws))], "main": True, "key": True}]}]
        L = {"id": f"scene-{n + 1}", "type": "motion", "kind": shot, "start": a, "end": b, "font": F["display"], "small": F["body"], "colors": pal, "words": [], "figure": r["figure"], **signs}
        if n == 0 and project.blank and shot != "word":
            L["ahead"] = 0.45  # the first picture is what people see before the film plays
        if shot in S.FOOTAGE:
            L["box"], face, top = footage(eye, a, b, size)
            if face:
                L["eye"] = face
            room = None  # type goes above the head, behind the person, if there is a place for it
            roof = -hh + (210 if hh > 700 else 130)
            if top is not None and top - 24 - roof >= 300:
                room = (0, (top - 24 + roof) / 2, 960, top - 24 - roof)
            if n == 0 and opening and shot == "reveal" and room is None and r["kind"] == "speaker":  # no place for a headline over this picture
                L["kind"] = shot = r["shot"] = "arch" if len(rows) > 1 and rows[1]["shot"] == "flat" else "flat"
                L["figure"] = r["figure"] = "person"
                L.pop("eye", None)
        if L["figure"] == "person":
            L["box"], L["ratio"], L["tone"] = eye.cut(a, b)
            b_ = list(L["box"].values())
            if not b_ or at["wide"] and min(q[0] for q in b_) < 0.012 and max(q[2] for q in b_) > 0.988:  # the person comes or goes, or both arms are cut off: show the footage itself
                L["kind"], L["figure"] = "card", None
                shot = r["shot"] = "card"
                L["box"], face, top = footage(eye, a, b, size)
                room = None
            else:
                x = list(L["box"].values())
                L["edges"] = [min(q[0] for q in x) < 0.012, max(q[2] for q in x) > 0.988]
                if at["wide"] and L["edges"] == [False, True]:  # the arm that the footage cut off leaves through the edge of the frame
                    L["flip"] = True
        tone = TONE.get(shot, "main")
        area = at["type"] if not L.get("flip") else (-at["type"][0], *at["type"][1:])
        head = [{"text": q, "main": j == len(headline[:2]) - 1, "times": [a + 0.12 + 0.30 * j + 0.10 * i for i in range(len(q.split()))]} for j, q in enumerate(headline[:2])]
        first = n == 0 and opening
        if shot in S.FOOTAGE:
            low = at["low"]
            if left["name"] and tall:
                low = (low[0], low[1] - 55, low[2], low[3] - 90)
            elif left["name"]:
                low = (low[0], 0.42 * hh, low[2], 0.44 * hh)
            sign = shot == "card" and wall_sign and room
            if shot == "reveal" and not first and bs:
                _early(bs[0], a + max(0.5, long - 0.95))
            if first:
                bs0 = [{"s": a + 0.12, "e": b, "rows": head}]
                for q in _lines(bs0, a - 0.10, room or low, F, tone, big=380):
                    L["words"].append({**q, "behind": bool(room), "shade": True})
                if room:
                    L["words"] += [{**q, "shade": True} for q in _lines(bs, a, low, F, tone, big=230)]
                elif bs:
                    notes.append("the first words are not repeated on screen: the headline takes their place")
            elif room and not sign and shot == "reveal":
                L["words"] += [{**q, "behind": True, "shade": True} for q in _lines(bs, a, room, F, tone, big=380)]
            else:
                L["words"] += [{**q, "shade": True} for q in _lines(bs, a, low, F, tone, big=260)]
            if sign:
                p = block([{"text": wall_sign, "main": True}], (0, room[1], 860, min(room[3], 230)), F, big=230)[0]
                L["words"].append({**p, "t": 0.0, "move": "sign", "tone": "white", "behind": True, "shade": True})
            if shot == "reveal":
                for q in L["words"]:
                    if q.get("main"):  # the one that comes from behind the camera
                        q["move"], q["t"] = "fly", max(q["t"], 0.32)
                        q.pop("times", None)
                        break
            if left["name"]:
                text = brief["name"] + (f" – {brief['role']}" if brief.get("role") else "")
                y = (0.695 if tall else 0.77) * hh
                L["words"].append({"text": text, "font": F["body"], "size": round(min(50 if tall else 40, fit_size(text, F["body"], 860, 90, 1.0, wrap=False)), 1), "x": 0, "y": round(y, 1), "width": 860, "t": 0.5, "move": "rise", "tone": "white", "shade": True})
                left["name"] = None
        elif shot == "scroll":
            # the last large word runs through; the other words stand above it
            flat = [(k, q) for k, x in enumerate(bs) for q in x["rows"]]
            k = max(range(len(flat)), key=lambda i: (flat[i][1].get("main", False), flat[i][0])) if flat else None
            big = flat[k][1] if flat else None
            ok = big and k == len(flat) - 1 and not at["wide"] and b - (big["times"][0] - 0.1) >= 0.9 and len(big["text"].split()) <= 2 and sum(len(q["times"]) for _, q in flat) - len(big["times"]) <= 6
            if not ok:
                L["kind"] = shot = r["shot"] = "turn" if r["figure"] else "word"
                L["words"] += _lines(bs, a, area if r["figure"] else at["centre"], F, ground(L) if project.blank and shot == "word" else "main")
            else:
                small = [q for i, (_, q) in enumerate(flat) if i != k]
                x, y, w, h = area if r["figure"] else (0, at["centre"][1] - 0.10 * hh, area[2], area[3])
                foot = y - 0.40 * h  # where the line above ends
                if small:
                    one = {"text": " ".join(q["text"] for q in small), "times": sum((q["times"] for q in small), []), "main": False}
                    L["words"] += _lines([{"s": one["times"][0], "e": b, "rows": [one]}], a, (0, y - 0.36 * h, w, 0.24 * h), F, "main", small=100)
                    foot = max(q["y"] + _ink(q["text"], q["font"], q["size"])[1] / 2 for q in L["words"]) + 0.06 * h
                s = 100 * 1.55 * 2 * hw / _ink(big["text"], F["display"], 100)[0]
                s = min(s, 100 * (y + 0.50 * h - foot) / _ink(big["text"], F["display"], 100)[1])
                if _ink(big["text"], F["display"], s)[0] < 1.9 * hw:  # it would simply stand there: set it as an ordinary line
                    L["kind"] = shot = r["shot"] = "turn" if r["figure"] else "word"
                    L["words"] = _lines(bs, a, area if r["figure"] else at["centre"], F, ground(L) if project.blank and shot == "word" else "main")
                else:
                    L["words"].append({"text": big["text"], "font": F["display"], "size": round(s, 1), "x": 0, "y": round(foot + _ink(big["text"], F["display"], s)[1] / 2, 1), "t": round(max(0, big["times"][0] - a - 0.12), 3), "move": "wide", "tone": "main", "main": True})
        elif shot == "dots":
            L["items"] = [{"text": i["text"], "t": round(max(0.10, i["s"] - a - 0.05), 3)} for i in r["items"]]
            L["r"] = R = 330 if tall else 0.42 * hh
            cx, cy = at["centre"][0], at["centre"][1] + 0.12 * hh
            before = [w for w in mine if w["s"] < r["items"][0]["s"] - 1e-6]
            if before:
                top_ = -hh + (200 if tall else 130)
                L["words"] += _lines(stacks(before, brief, st), a, (cx, (top_ + cy - R - 30) / 2, 1.72 * hw, cy - R - 30 - top_ - 20), F, "main", big=190)
            for k, i in enumerate(L["items"]):
                p = block([{"text": i["text"], "main": True}], (cx, cy, 1.45 * R, R), F, big=230)[0]
                q = {**p, "t": i["t"], "move": "still", "tone": "white", "item": k}
                if k + 1 < len(L["items"]):
                    q["end"] = round(L["items"][k + 1]["t"] - 0.05, 3)
                L["words"].append(q)
        else:
            if shot == "wall":
                L["items"] = products
            if shot == "word":
                L["faces"] = feels(mine)
                area = at["centre"]
                if project.blank and not L["faces"]:
                    tone = ground(L)
            elif shot == "ring" and tall:
                area = (-10, -425, 800, 400)
            elif shot == "jump" and not at["wide"]:
                area = (area[0], area[1] + 0.10 * area[3], 0.95 * area[2], 0.80 * area[3])
            if r["kind"] == "place":
                said = C._rows(brief["place"])
                hit = [_find(mine, q, 0) for q in said]
                t, rows_ = a + 0.1, []
                for q, h in zip(said, hit):
                    t = max(t + 0.15, h[0] if h else t + 0.3)
                    rows_.append({"text": q, "times": [t + 0.08 * i for i in range(len(q.split()))], "main": len(rows_) == min(1, len(said) - 1)})
                bs = [{"s": a, "e": b, "rows": rows_}]
            if first:
                x, y, w, h = area
                L["words"] += _lines([{"s": a, "e": b, "rows": head}], a - 0.10, (x, y - 0.22 * h, w, 0.52 * h) if bs else area, F, tone)
                area = (x, y + 0.32 * h, w, 0.34 * h)
                bs = [{**q, "rows": [{"text": " ".join(z["text"] for z in q["rows"]), "times": sum((z["times"] for z in q["rows"]), []), "main": False}]} for q in bs]
            L["words"] += _lines(bs, a, area, F, tone)
        if left["badge"] and L["figure"] == "person":
            L["badge"], left["badge"] = {"t": round(min(0.8, 0.35 * long), 3), "text": left["badge"]}, None
            ding(a + L["badge"]["t"], "pop", -14)
        for q in L["words"]:
            q["t"] = round(min(q["t"], max(0.0, long - 0.45)), 3)
            if q.get("end", 0) >= long:
                q.pop("end")
            if q["move"] == "fly":
                ding(a + q["t"] - 0.05, "whoosh", -10)
                ding(a + q["t"] + 0.05, "impact", -12)
            elif q["move"] == "wide":
                ding(a + q["t"], "swish", -15)
            elif q.get("main") and shot != "dots":
                ding(a + q["t"] + 0.03, "pop", -20)
        for i in L.get("items", []) if shot == "dots" else []:
            ding(a + i["t"], "swish", -14)
            ding(a + i["t"] + 0.08, "pop", -15)
        layers.append(L)

    _transitions(layers, ding)
    if cta:
        L = end_card(cta, brief, F, pal, at, snap(body_end), end, "logo" in project.data["assets"], headline)
        layers.append(L)
        a = L["start"]
        for t, what, g in ((0.10, "swish", -18), (0.55, "swish", -17), (1.45, "whoosh", -16), (1.72, "ding", -12)):
            if what in ("swish",) or L.get("logo") or what == "ding":
                ding(a + t, what, g)
        for i in range(7):
            ding(a + 0.50 + 0.10 * i, "click", -20)
        for q in L["words"]:
            if q.get("part") == "contact":
                ding(a + q["t"], "pop", -20)
    if any(isinstance(x.get("figure"), dict) and (x["figure"].get("frames") or x["figure"].get("act") == "talk") for x in layers):
        loud = levels(project, segs, fps, end)
        for x in layers:
            if isinstance(x.get("figure"), dict) and x["figure"].get("frames"):
                x["level"] = [round(float(v), 2) for v in loud[round(x["start"] * 30):round(x["end"] * 30) + 1]]
    tl["layers"] += layers
    if music:
        tl["audio"]["music"] = music
    tl["audio"]["sfx"] = sorted((e for e in sfx if 0 <= e["t"] <= end), key=lambda e: e["t"])
    notes.append(f"{sum(a['info']['duration'] for a in analyses):.1f}s of {'voice' if project.blank else 'footage'} became {end:.1f}s in {len(layers)} scenes")
    notes += [f"{x['start']:5.1f}s {x['kind']}: " + " / ".join(q["text"] for q in x["words"]) for x in layers]
    for key, gone in (("place", not any(r["kind"] == "place" for r in rows)), ("badge", left["badge"]), ("name", left["name"]), ("chat", True)):
        if brief.get(key) and gone:
            notes.append(f"'{key}' of the brief is not shown: " + ({"place": "it is not said in the footage", "chat": "this style has no phone"}.get(key) or "there is no scene for it"))
    if things := sorted({x["figure"]["prop"] for x in layers if isinstance(x.get("figure"), dict) and "prop" in x["figure"]}):
        notes.append(f"3D pictures of the studio's own are shown ({', '.join(things)}): they are drawings, not the client's things. \"things\": \"no\" in the brief leaves them out")
    return tl, notes


def _transitions(layers, ding):
    """How each scene goes and the next one comes."""
    last = None
    for p, q in zip(layers, [*layers[1:], None]):
        long, kind, c = p["end"] - p["start"], p["kind"], p["end"]
        said = max((max(w.get("times", [w["t"]])) for w in p["words"] if w["move"] != "sign"), default=0)
        spare = long - said - 0.30  # time after the last word has come up
        how = "cut"
        if kind in ("reveal", "flat", "jump") and spare > S.LAST["whip"]:
            how = "whip"
        if kind in ("turn", "ring", "wall", "dots") and spare > S.LAST["zoom"]:
            how = "zoom"
        if kind == "word" and spare > (0.95 if "ground" in p else 0.45) and any(w.get("main") and "end" not in w for w in p["words"]):
            how = "dive" if last != "dive" or "ground" not in p else "whip"
        elif "ground" in p and spare > S.LAST["zoom"]:
            how = "zoom"
        if kind == "card" and spare > S.LAST["shrink"]:
            how = "shrink"
        if q is not None and how == "dive" and p.get("ground", "light") == "light":
            q["enter"] = "iris"
        if q is not None and kind == "arch" and spare > 0.25 and q["kind"] in ("turn", "word", "jump", "scroll", "ring", "dots") and q["end"] - q["start"] > 1.2:
            how, q["enter"] = "spin", "spin"
        elif q is not None and kind == "scroll" and q["kind"] != "reveal":
            q["enter"] = "doors"
        elif q is not None and (kind == "card" and last == "shrink" or how == "cut" and kind in ("flat", "jump")):
            how, q["enter"] = "cut", "peel"
        if how == last == "whip":
            how = "cut"
        p["leave"], last = how, how
        if q is None:
            break
        ding(c - (0.25 if how == "dive" else 0.02), "whoosh", -9 if how in ("dive", "spin", "whip") else -12)
        if how in ("dive", "spin"):
            ding(c, "riser", -18)
            ding(c + 0.02, "sub", -10)
        elif q.get("enter") == "doors":
            ding(c, "click", -10)
            ding(c + 0.05, "sub", -13)
        elif q["kind"] in ("flat", "wall", "arch"):
            ding(c + 0.03, "impact", -14)


def end_card(cta, brief, F, pal, at, a, b, logo, headline):
    """The last scene: logo, name, a promise, a button and up to three ways to get in touch, one below the other."""
    brand = (brief.get("brand") or "").replace("|", " ").strip()
    title = brand or (cta.get("headline") or "").strip()
    promise = [q.strip() for q in cta["headline"].split("|") if q.strip()][:2] if brand and cta.get("headline") and cta["headline"] != brand else [q for q in headline[:2] if q.strip() != title]
    touch = [q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()][:3]
    parts = [*([("logo", 200)] if logo else []), *([("name", 170)] if title else []), *([("note", 130 + 95 * len(promise))] if promise else []),
             *([("button", 136)] if cta.get("button") else []), *([("contact", 118 + 130 * len(touch))] if touch else [])]
    gap = 62
    tall = sum(h for _, h in parts) + gap * (len(parts) - 1)
    foot = 0.36 if cta.get("figure") and at["hh"] > 700 else 0  # part of the height that belongs to a character
    s = min(1.12, (1.52 if at["hh"] > 700 else 1.78) * at["hh"] * (1 - foot) / tall)
    y = -tall * s / 2 - (40 if at["hh"] > 700 else 0) - foot * at["hh"] * 0.88
    L = {"id": "end-card", "type": "motion", "kind": "end", "start": a, "end": b, "font": F["display"], "small": F["body"], "colors": pal, "words": [], "scale": round(s, 3)}
    if foot:
        L["figure"], L["foot"] = cta["figure"], foot

    def put(text, font, size, w, y_, t, **kw):
        size = min(size, fit_size(text, font, w, 400, 1.0, wrap=False))
        n = len(text.split())
        L["words"].append({"text": text, "font": font, "size": round(size * s, 1), "x": 0, "y": round(y_, 1), "width": round(w * s, 1), "t": t, "times": [round(t + 0.07 * i, 3) for i in range(n)], "move": "rise", "tone": "white", **kw})
    for what, h in parts:
        mid = y + h * s / 2
        if what == "logo":
            L["logo"], L["logo_at"] = "logo", [0, round(mid, 1), round(620 * s, 1), round(h * s, 1)]
        elif what == "name":
            put(title, F["display"], 150, 860, mid, 0.47, move="type", tone="main", main=True)
        elif what == "note":
            for i, q in enumerate(promise):
                put(q, F["display"] if i == len(promise) - 1 else F["body"], 74 if i == len(promise) - 1 else 64, 660, mid + (i - (len(promise) - 1) / 2) * 95 * s, round(0.55 + 0.12 * i, 3), part="note")
        elif what == "button":
            put(cta["button"], F["display"], 66, 560, mid, 0.55, part="button")
        else:
            for i, q in enumerate(touch):
                put(q, F["body"], (76 if len(touch) == 1 else 58) if i == 0 else 46, 640 if len(touch) == 1 else 580, mid + (i - (len(touch) - 1) / 2) * 130 * s, round(0.68 + 0.22 * i, 3), part="contact")
        y += (h + gap) * s
    return L
