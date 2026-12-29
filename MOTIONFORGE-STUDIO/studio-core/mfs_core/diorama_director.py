"""Automatic editor for the miniature sets ("directing": "diorama"): a voice becomes one flight through mfs_motion.diorama, shot by Blender.

The brief's "diorama" (every field optional):
  places    where it goes, in order: "shop", "street", "gift", "studio", "screen", or {"place", "say": "word it begins on" or "at": second}. It begins in the shop, and there are only these ways:
            shop > street, screen or studio; street > gift or studio; gift > studio; studio > screen; screen > shop. Without it the places are chosen by the length of what is said
  lines     the words, group by group: "ليش الزبون|يقول|غالي؟" (| begins a new row) or {"text", "say": the same words as they are heard, "at": second or one for every word,
            "stuff": letters, main, second, gold or glow, "act": bounce, fall, leave or shiver, "on": the word that does it (the last one without it)}. Without it every word that was heard clearly is shown
  loop      false: it does not end on its first picture. Without it a film without a cta does, so that it can be watched again and again
  bag       false: without the small shopping bag, the customer who comes along
  quick     true: the final is shot 720 wide and enlarged, in less than half the time
Also: colors "#letters[,#main[,#second[,#gold]]]", cta {"headline", "handle"}, length, the asset "logo" (on the sign over the shop) and the asset "product" (it takes the place of the coin that wanes:
another thing in every place, itself at the start and at the end; best a PNG without background).
"""
from mfs_motion import diorama as S
from mfs_roto.refine import CLEAN_EDGE
from mfs_timeline import timeline as T

from . import director as D
from . import journey_director as J
from . import poem_director as O
from .errors import StudioError

WAYS = {  # the places of a round by their number; the shop comes again after each
    1: ("shop",), 2: ("shop", "screen"), 3: ("shop", "studio", "screen"), 4: ("shop", "street", "studio", "screen"), 5: ("shop", "street", "gift", "studio", "screen")}
AWAY = .5  # seconds of the way back to the first picture
FALL = {O._root(w) for w in "غالي ثقيل طاح يطيح وقع سقط فشل خساره صعب مشكله fall heavy expensive hard problem".split()}
COLD = {O._root(w) for w in "برد خوف خايف ثلج يرجف cold fear".split()}
LEAVE = {O._root(w) for w in "راح يروح طلع يطلع مشي وداع هرب leave left go gone bye".split()}


def colours(st, brief):
    asked = brief.get("colors") or []
    asked = [c.strip() for c in asked.split(",")] if isinstance(asked, str) else list(asked)
    for c in asked:
        if len(c) != 7 or c[0] != "#" or any(x not in "0123456789abcdefABCDEF" for x in c[1:]):
            raise StudioError(f"'{c}' is not a colour. Write colors as #rrggbb: the letters, their sides and the main colour, a second colour, the gold")
    return {k: asked[i] if i < len(asked) else st["palette"][k] for i, k in enumerate(S.COLOURS)}


def rounds(n):
    """The way through n places (the last shop is not counted)."""
    if n <= 5:
        return list(WAYS[max(1, n)])
    k = -(-n // 5)
    size = [n // k + (i < n % k) for i in range(k)]
    return [p for m in size for p in WAYS[m]]


def split(groups, n, end):
    """n runs of groups that follow each other, as even in time as they can be: [first group of each]."""
    t = [g[0]["s"] for g in groups] + [end]
    N = len(groups)
    want = end / n
    best = [[(1e9, 0)] * (N + 1) for _ in range(n + 1)]
    best[0][0] = (0., 0)
    for k in range(1, n + 1):
        for b in range(k, N + 1):
            for a in range(k - 1, b):
                span = t[b] - (0. if a == 0 else t[a])
                c = best[k - 1][a][0] + (span - want) ** 2 + (40 if span < 1.35 else 0)
                if c < best[k][b][0]:
                    best[k][b] = c, a
    out, b = [], N
    for k in range(n, 0, -1):
        b = best[k][b][1]
        out.append(b)
    return out[::-1]


def fold(g, most):
    """The rows of a group so that a place has room for them."""
    r = sorted({w["row"] for w in g})
    if len(r) > most:
        k = J.rows([w["w"] for w in g]) if most > 1 else [0] * len(g)
        k = [min(v, most - 1) for v in k]
        return [{**w, "row": v} for w, v in zip(g, k)]
    return [{**w, "row": r.index(w["row"])} for w in g]


def spread(g, most):
    """One row for every word where there is room: words that stand alone are large."""
    if len(g) <= most:
        return [{**w, "row": i} for i, w in enumerate(g)]
    k, n = J.rows([w["w"] for w in g]), len(g)
    if most < 3:
        cut = min(range(1, n), key=lambda c: abs(sum(len(w["w"]) + 1 for w in g[:c]) - sum(len(w["w"]) + 1 for w in g[c:])))
        k = [0 if i < cut else 1 for i in range(n)] if most == 2 else [0] * n
    return [{**w, "row": min(v, most - 1)} for w, v in zip(g, k)]


def plan(groups, end, asked=None):
    """[(place, [groups])] for the places in order."""
    if asked:
        way = asked
        if len(way) > len(groups):
            raise StudioError(f"There are {len(way)} places and only {len(groups)} groups of words. Name fewer places in diorama.places, or give diorama.lines")
        return way, split(groups, len(way), end)
    best = None
    lo = min(len(groups), max(1, int(end / 4.5)))
    for n in range(lo, min(len(groups), max(lo, int(end / 1.4) + 1)) + 1):
        way = rounds(n)
        at = split(groups, n, end)
        t = [0. if i == 0 else groups[a][0]["s"] for i, a in enumerate(at)] + [end]
        spans = [b - a for a, b in zip(t, t[1:])]
        need = [S.SPAN[p] for p in way]
        cost = sum(8 * max(0., m - s) ** 2 + .4 * max(0., s - 2.6) ** 2 for s, m in zip(spans, need)) + (0 if n > 1 or end < 3 else 9)
        for i, p in enumerate(way):  # a present holds one group
            many = (at[i + 1] if i + 1 < n else len(groups)) - at[i]
            cost += 3 * max(0, many - 1) if p == "gift" else 0
        if best is None or cost < best[0] - 1e-9:
            best = cost, way, at
    return best[1], best[2]


def direct(project, analyses, st, name, size, music, notes, say):
    """Returns (timeline, notes)."""
    brief, fps, F, assets = project.data["brief"], project.fps, st["fonts"], project.data["assets"]
    way, cta = dict(brief.get("diorama") or {}), brief.get("cta") or {}
    tl = T.new(*size, fps, name)
    quiet = not any(a["speech"]["words"] for a in analyses)
    if quiet and not way.get("lines"):
        raise StudioError("Nothing said was heard. Give the words with their seconds: diorama.lines [{\"text\", \"at\": [..]}, ..]")
    if quiet and project.blank:
        analyses = [{**a, "speech": {**a["speech"], "words": [{"w": "-", "s": 0.0, "e": 0.1}]}} for a in analyses]
    segs = D.cut(analyses, st, brief, size, fps, 60 / 90 if quiet and not project.blank else None)
    if not segs:
        raise StudioError("There is nothing to make a film from")
    words = [] if quiet else D.words_on_timeline(segs, analyses, fps)
    said = (T.length(segs[-1]) + segs[-1]["start"]) / fps
    touch = [q.strip() for v in (cta.get("headline"), cta.get("handle")) for q in str(v or "").split("|") if q.strip()][:3]
    loop = way.get("loop", not touch)
    if loop and touch:
        raise StudioError("A film that ends on its first picture has no place for a cta. Leave out diorama.loop or the cta")

    if way.get("lines"):
        for q in way["lines"]:
            if isinstance(q, dict) and q.get("act") not in (None, False, "no", *S.ACTS):
                raise StudioError(f"Unknown act '{q['act']}' in diorama.lines. Available: {', '.join(S.ACTS)}, no")
            if isinstance(q, dict) and q.get("stuff") not in (None, *S.STUFF):
                raise StudioError(f"Unknown stuff '{q['stuff']}' in diorama.lines. Available: {', '.join(S.STUFF)}")
        plain = [{k: v for k, v in q.items() if k not in ("act", "sign")} if isinstance(q, dict) else q for q in way["lines"]]
        groups = J.set_lines(plain, words, notes)
        for g in groups:  # what set_lines does not know: the acts of this style
            q = next(q for q in way["lines"] if [w for r in str(q["text"] if isinstance(q, dict) else q).split("|") for w in r.split()] == [w["w"] for w in g])
            if isinstance(q, dict) and "act" in q:
                on = next((i for i, w in enumerate(g) if q.get("on") and D.norm(w["w"]) == D.norm(q["on"])), len(g) - 1)
                g[on]["act"] = q["act"] or "no"
        own = True
    else:
        near = O.unsure(words, segs, analyses, fps)
        groups = J.gather([w for w in words if (w["w"], w["s"]) not in near], long=2.4)
        groups = [[{**w, "w": w["w"].strip(D.PUNCT.replace("؟", "").replace("?", "")), "row": 0} for w in g] for g in groups]
        groups = [g for g in ([w for w in g if w["w"].strip(D.PUNCT)] for g in groups) if g]
        own = False
        notes.append(f"{len(near)} of {len(words)} words were not heard clearly and are not shown. Correct the text: mfs transcript" if near else
                     "The words are as they were recognised: read them against the script, and correct them with mfs transcript")
    if not groups:
        raise StudioError("No word is left to show. Correct the text with mfs transcript, or give diorama.lines with their seconds")

    # the way and its times
    last = max(w["e"] for g in groups for w in g)
    talk = max(min(said, last + .25), groups[-1][0]["s"] + 1.2)
    named = way.get("places")
    if named:
        named = [{"place": q} if isinstance(q, str) else dict(q) for q in named]
        for i, q in enumerate(named):
            if q.get("place") not in S.PLACES:
                raise StudioError(f"Unknown place '{q.get('place')}'. Available: {', '.join(S.PLACES)}")
            if i == 0 and q["place"] != "shop":
                raise StudioError("A film begins in the shop, where it comes back to")
            if i and q["place"] not in S.NEXT[named[i - 1]["place"]]:
                raise StudioError(f"There is no way from {named[i - 1]['place']} to {q['place']}. From there one gets to {' or '.join(S.NEXT[named[i - 1]['place']])}")
        if len(named) > 1 and named[-1]["place"] == "shop" and (loop or touch):
            named = named[:-1]  # the way back is made by itself
    if named and any(k in q for q in named for k in ("say", "at")):
        cuts, low = [0], 0.
        for q in named[1:]:
            t = float(q["at"]) if "at" in q else (O._find(words, q.get("say"), low + .01) or [None])[0] if q.get("say") else None
            if t is None:
                raise StudioError(f"'{q.get('say')}' was not heard after {low:.1f}s, so {q['place']} has no beginning. Give \"at\" with its second")
            cuts.append(max(cuts[-1] + 1, min(range(len(groups)), key=lambda i: abs(groups[i][0]["s"] - t))))
            low = t
        if cuts[-1] >= len(groups):
            raise StudioError("Two places begin on the same words. Give each its own group in diorama.lines")
        ring = [q["place"] for q in named]
    else:
        ring, cuts = plan(groups, talk, [q["place"] for q in named] if named else None)
    back = ring[-1] == "screen" and (loop or touch)
    if (loop or touch) and not back and len(ring) > 1:
        raise StudioError(f"The way back to the shop leads out of the screen, but the last place is {ring[-1]}. End diorama.places with screen, or set loop to false and leave out the cta")
    P = [{"place": p, "start": 0. if i == 0 else round(groups[c][0]["s"], 3)} for i, (p, c) in enumerate(zip(ring, cuts))]
    if loop:  # the end is where the first word falls again
        end = max(talk, P[-1]["start"] + 1.5) + (.05 if back else 0.)
        end = max(end, float(brief.get("length") or 0))
        if back:
            P.append({"place": "shop", "start": round(end - AWAY, 3), "again": True})
    elif touch:
        at = max(talk + .3, P[-1]["start"] + 1.6) if back else 0.
        end = max(at + 2.4, talk + 2.4, float(brief.get("length") or 0))
        if back:
            P.append({"place": "shop", "start": round(at, 3)})
    else:
        end = max(talk + .8, float(brief.get("length") or 0))
    n = T.length(segs[-1]) + segs[-1]["start"]
    if round(end * fps) < n:  # nothing is said any more
        segs[-1]["out"] -= n - round(end * fps)
        if segs[-1]["out"] - segs[-1]["in"] < 1:
            raise StudioError("The last piece of the recording is too short to end on")
    segs[-1]["hold"] = max(0, round(end * fps) - segs[-1]["start"] - (segs[-1]["out"] - segs[-1]["in"]))
    tl["segments"] = segs
    tl["duration_frames"] = segs[-1]["start"] + T.length(segs[-1])
    end = T.seconds(tl)

    W = []
    for i, c in enumerate(cuts):
        mine = groups[c:cuts[i + 1] if i + 1 < len(cuts) else len(groups)]
        if not own:  # what is short stands together
            for k in range(len(mine) - 1, 0, -1):
                if len(mine[k - 1]) + len(mine[k]) <= S.MOST[ring[i]] and mine[k][0]["s"] - mine[k - 1][-1]["e"] < 1.:
                    mine[k - 1:k + 1] = [mine[k - 1] + mine[k]]
        for g, q in enumerate(mine):
            most = S.MOST[ring[i]]
            if ring[i] == "gift" and g:  # it opens once: what is said after that waits for the next place
                notes.append(f"'{' '.join(w['w'] for w in q)}' is said while the present is open and is not shown")
                continue
            if ring[i] == "gift" and not own and len(q) > 1:  # the last word alone lies in the present
                q = spread(q[:-1], most - 1)
                q.append({**mine[g][-1], "row": q[-1]["row"] + 1})
            else:
                q = fold(q, most) if own else spread(q, most)
            for w in q:
                act = w.get("act")
                r = O._root(w["w"].strip(D.PUNCT))
                if act is None and not own and not (i == 0 and g == 0):
                    act = "fall" if r in FALL else "shiver" if r in COLD else None
                W.append({"text": w["w"], "t": round(max(0., w["s"]), 3), "place": i, "group": g, "row": w["row"], **({"stuff": w["stuff"]} if w.get("stuff") else {}), **({"act": act} if act and act != "no" else {})})
    if touch:
        k, t = len(P) - 1, P[-1]["start"] + .25 if back else talk + .1
        g = max([w["group"] for w in W if w["place"] == k], default=-1) + 1
        W += [{"text": v, "t": round(t + .22 * i, 3), "place": k, "group": g, "row": i, "stuff": "letters" if i < len(touch) - 1 or len(touch) == 1 else "main"} for i, v in enumerate(touch)]
    L = {"id": "film", "type": "diorama", "kind": "film", "start": 0.0, "end": end, "font": F["display"], "small": F["body"], "colors": colours(st, brief), "words": W, "places": P,
         **({"mark": "logo"} if "logo" in assets else {}), **({"product": "product"} if "product" in assets else {}), **({"bag": False} if way.get("bag") is False else {}), **({"quick": True} if way.get("quick") else {})}
    if bad := S.problems(L):
        raise StudioError("The film cannot be made like this:\n- " + "\n- ".join(bad) + "\nGive fewer places in diorama.places, or shorter groups in diorama.lines")
    if short := [w["text"] for k, w in enumerate(W) if S.seen(L, k, size, fps) < .3]:
        notes.append("These words are hardly seen, because the camera is on its way: " + ", ".join(short) + ". Give them more time with fewer places (diorama.places) or other groups (diorama.lines)")
    tl["layers"] = [{"id": "footage", "type": "video", "look": st["look"], "background_fx": None}, {"id": "person", "type": "subject", "matte": dict(CLEAN_EDGE), "shapes": [], "shadow": 0}, L]
    tl["audio"]["music"] = {**music, "fade_out": .08} if music and loop else music
    tl["audio"]["sfx"] = heard(L)

    for i, q in enumerate(P):
        z = [" ".join(w["text"] for w in W if w["place"] == i and w["group"] == g) for g in sorted({w["group"] for w in W if w["place"] == i})]
        notes.append(f"{q['start']:5.1f}s {q['place']} ({S.PLACES[q['place']]}): " + (" / ".join(z) or "the first picture again"))
    if loop and back:
        notes.append("The last picture is the first one again: the film can run round and round")
    if "logo" in assets and "street" not in ring:
        notes.append("The logo is on the sign over the shop, which this way does not pass. Name street in diorama.places, or put the name in the cta")
    n = tl["duration_frames"]
    notes.append(f"Blender makes {n} pictures. On 4 processors without a graphics card that is about {n * 13 / 60:.0f} minutes for the preview and {n * 52 / 3600:.1f} hours for the final at 1080 ({n * 24 / 3600:.1f} with diorama.quick)")
    if not project.blank:
        notes.append("This style is built from nothing: the footage gives its voice and is not seen")
    for key in ("place", "badge", "name", "chat", "footer", "headline"):
        if brief.get(key):
            notes.append(f"'{key}' of the brief is not shown: this style has no place for it")
    return tl, notes


def heard(L):
    """The sounds of what happens: a way from place to place, words that land, the present, the shutter, the clock."""
    out, P, W = [], L["places"], L["words"]
    end = L["end"]
    add = lambda t, name, gain: out.append({"t": round(min(max(0., t), end - .02), 3), "name": name, "gain_db": gain})
    for i, q in enumerate(P):
        t = q["start"]
        if q["place"] == "studio":
            add(t - .06, "click", -9); add(t - .05, "white_flash", -17)
        elif i:
            add(t - (.55 if q["place"] == "shop" else .45), "whoosh", -15)
        if q["place"] == "gift":
            add(S.opens(L, i), "shimmer", -17); add(S.opens(L, i), "pop", -12)
        if q["place"] == "studio" and i + 1 < len(P):
            add(S._pan(L, i), "swish", -16)
        if q["place"] == "screen":
            b = P[i + 1]["start"] - .6 if i + 1 < len(P) else end - .2
            k = t + .1
            while k < b:
                add(k, "tick", -20); k += .25
    seen = set()
    for w in W:
        g = w["place"], w["group"], w["row"]
        if g not in seen:
            seen.add(g)
            add(w["t"], "boom" if w is W[0] else "pop" if w["place"] else "clack", -12 if w is W[0] else -19)
        if w.get("act") == "fall":
            add(w["t"] + .66, "impact", -14)
    return sorted(out, key=lambda e: e["t"])
