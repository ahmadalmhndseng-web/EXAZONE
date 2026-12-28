"""Covers and carousel for a film that is made: proposes a plan from the film itself, and draws the plan once it has been edited.

The tool only proposes. The words on a cover sell the film, so whoever edits the plan writes them; nothing may be promised there that
the film or the client does not say.
"""
import json
import re

import cv2

from mfs_core.paths import PROPS
from mfs_motion import scenes
from mfs_timeline import timeline as T

from . import jsonio
from .errors import StudioError

HELP = "Write the words yourself, then: mfs social P --load plan.json"


def palette(tl, st):
    """The film's own colours, sorted into the parts a still picture needs."""
    from mfs_qc.checks import _lum, _rgb, contrast
    from mfs_motion.collage import _mix
    L = next((x for x in tl["layers"] if scenes.of(x)), None)
    p = {**st["palette"], **(L["colors"] if L else {})}
    p = {k: v[:7] for k, v in p.items() if isinstance(v, str) and v.startswith("#") and len(v) >= 7}
    lum = lambda c: _lum(_rgb(c))
    pick = lambda names, ok: next((p[n] for n in names if n in p and ok(lum(p[n]))), None)
    main = pick(("main", "ground", "deep", "bg", "hot", "accent"), lambda v: v < 0.30) or "#14313a"
    while contrast(_rgb(main), _rgb("#ffffff")) < 4.6:
        main = _mix(main, "#000000", 0.06)
    hot = next((p[n] for n in ("hot", "accent", "spark") if n in p and p[n] != main), None) or _mix(main, "#ffffff", 0.4)
    light = pick(("light", "ground", "paper", "bg"), lambda v: v > 0.70) or _mix(main, "#ffffff", 0.93)
    ink = pick(("ink", "deep"), lambda v: v < 0.06) or _mix(main, "#000000", 0.62)
    deep = pick(("deep",), lambda v: v < 0.10) or _mix(main, "#000000", 0.55)
    soft = pick(("mint",), lambda v: v > 0.4) or (hot if contrast(_rgb(hot), _rgb(main)) >= 3 else _mix(hot, "#ffffff", 0.72))
    return {"main": main, "hot": hot, "light": light, "ink": ink, "deep": deep, "soft": soft}


def sentences(words):
    """What is said, cut where the voice rests or a sentence ends."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        rest = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 9
        if w["w"][-1] in ".!?؟،" or rest > 0.35 or len(cur) >= 9:
            out.append({"text": " ".join(x["w"] for x in cur).strip("،. "), "t": round((cur[0]["s"] + cur[-1]["e"]) / 2, 2), "end": cur[-1]["e"]})
            cur = []
    return out


def faces(p, tl, n=3):
    """Seconds of the film at which someone looks at us, large and sharp, the best first and well apart."""
    fps, got = tl["canvas"]["fps"], []
    for src in {s["source"] for s in tl["segments"]}:
        a = jsonio.load(p.path("analysis", f"{src}.json"))
        if not a["faces"]:
            continue
        cap = cv2.VideoCapture(str(p.path("work", f"{src}.mp4")))
        for f in a["faces"][::max(1, len(a["faces"]) // 60)]:
            s = next((s for s in tl["segments"] if s["source"] == src and s["in"] <= f["f"] < s["out"]), None)
            if s is None:
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, f["f"])
            ok, px = cap.read()
            if ok:
                x, y, w, h = (max(0, int(v)) for v in f["box"])
                g = cv2.cvtColor(px[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY)
                if g.size:
                    got.append((cv2.Laplacian(cv2.resize(g, (96, 96)), cv2.CV_64F).var() ** 0.5 * f["score"], (s["start"] + f["f"] - s["in"]) / fps))
        cap.release()
    out = []
    for _, t in sorted(got, reverse=True):
        if all(abs(t - o) > 1.5 for o in out):
            out.append(round(t, 2))
        if len(out) == n:
            break
    return out


def shelf(p, tl):
    """The project's pictures that can stand on a cover: {name: how a plan names it}."""
    out = {}
    turning = {m["asset"] for x in tl["layers"] if x["type"] == "dot" for m in [*x["things"], *x.get("stand", [])]}
    for name, a in p.data["assets"].items():
        if str(a["file"]).lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            out[name] = {"asset": name, **({"cell": 6} if name in turning else {})}
    return out


def propose(p):
    """A first plan as a dict, from what the film says and shows."""
    from .director import styles, words_on_timeline
    from .menu import best_moment
    tl, brief = T.Document(p).load(), p.data["brief"]
    st = styles()[tl["style"]]
    analyses = [jsonio.load(p.path("analysis", f"{s['id']}.json")) for s in p.data["sources"]]
    said, end = sentences(words_on_timeline(tl["segments"], analyses, tl["canvas"]["fps"])), T.seconds(tl)
    L = next((x for x in tl["layers"] if scenes.of(x)), None)
    cta = brief.get("cta") or {}
    name = brief.get("brand") or (L or {}).get("name") or cta.get("headline") or ""
    things, seen = shelf(p, tl), faces(p, tl)
    pics = [q for n, q in things.items() if n not in ("logo", "hand")]
    lines = [s["text"] for s in said] or [brief.get("headline") or name or p.data["name"]]
    hook = (brief.get("headline") or "").replace("|", " ").strip() or lines[0]
    size = "youtube" if tl["canvas"]["w"] > tl["canvas"]["h"] else "reel"
    at = round(best_moment(tl), 2)
    ways = [[{"person": t}] for t in seen] + ([pics[:3]] if pics else []) + [[{"film": at, "words": False}]]
    covers = [{"headline": h, "tone": tone, "size": size, "pictures": w} for h, tone, w in zip([hook, lines[0], lines[-1]], ("main", "light", "main"), (ways * 3)[:3])]
    slides = [{"kind": "cover", "headline": hook, "pictures": ways[0] if not seen else pics[:1] or [{"film": at, "words": False}]}]
    for i, s in enumerate(said[1:-1][:5]):
        slides.append({"kind": "picture", "headline": s["text"], "pictures": [pics[i % len(pics)]] if pics else [{"film": s["t"], "words": False}]})
    slides.append({"kind": "end", "tone": "main", "headline": lines[-1], **({"button": cta["button"]} if cta.get("button") else {}), "contact": [q.strip() for q in str(cta.get("handle") or "").split("|") if q.strip()], "pictures": pics[:5]})
    display, body = (L["font"], L["small"]) if L else (st["fonts"]["display"], st["fonts"]["body"])
    body = re.sub(r":[123]00\b", ":400", body)  # hairline type is lost on a small still
    return {"help": HELP, "said": [f"{s['t']:.1f} s: {s['text']}" for s in said], "good_faces": seen, "pictures_there_are": [*things.values()], "seconds": round(end, 2),
            "brand": name, "logo": "logo" if "logo" in things else None, "swipe": "اسحب", "colors": palette(tl, st), "fonts": {"display": display, "body": body},
            "thumbnails": covers, "carousel": slides}


def load(file):
    try:
        with open(file, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise StudioError(f"{file} is no valid JSON: line {e.lineno}, {e.msg}") from e


def draw(p, plan, only=None, say=lambda m: None):
    """Draw the plan. Returns (files, sheets to show, report)."""
    from mfs_render import social as S
    tl = T.Document(p).load()
    whole, plan = plan, {k: v for k, v in plan.items() if not only or k not in ("thumbnails", "carousel") or k == only}
    images = [n for n, a in p.data["assets"].items() if str(a["file"]).lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if bad := S.problems(plan, images, sorted(f.stem for f in PROPS.glob("*.webp")), T.seconds(tl)):
        raise StudioError("The plan is not ready:\n- " + "\n- ".join(bad))
    jsonio.save(p.path("social.json"), whole)
    return S.make(p, tl, plan, p.path("renders", "social"), say)
