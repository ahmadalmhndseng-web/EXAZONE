"""One picture that shows every editing style on the client's own footage, so a person can choose before the work starts."""
import copy
import math

import cv2
import numpy as np
import skia

from mfs_isolation.matting import MatteStore
from mfs_motion import app3d
from mfs_project.project import Project
from mfs_render.render import Renderer
from mfs_type.draw import draw_text

from . import clippings, depth, door, glass, jsonio, neon, oldbook, pageburst, paths, reel, room, rope, screen
from .director import direct, styles
from .errors import StudioError

ORDER = "scene viral product_ad neon_tech luxury cinematic minimal corporate podcast educational documentary retro collage brand_motion app_pop space agency world halftone app3d poem magazine journey diorama tower screen tale duo reel clippings depth room neon glass rope door oldbook pageburst".split()
SECONDS = 6  # of the edit: enough for the headline, and quick to cut out
SOURCE = 9  # seconds of a spoken recording that such an edit is made from
GAP, BAND, INK, PAPER = 24, 92, "#ffffff", (20, 26, 34)


def numbered():
    """[(number, style name, style)]. New styles go last, so a number keeps its meaning."""
    known = styles()
    names = [n for n in ORDER if n in known] + sorted(set(known) - set(ORDER))
    return [(i, n, known[n]) for i, n in enumerate(names, 1)]


def pick(which):
    """Turn '1,4,viral' into numbered styles."""
    rows = numbered()
    if not which:
        return rows
    out = []
    for w in (w.strip() for w in which.split(",")):
        hit = next((r for r in rows if w in (str(r[0]), r[1])), None)
        if not hit:
            raise StudioError(f"Unknown style '{w}'. Use a number from 1 to {len(rows)} or a name: {', '.join(r[1] for r in rows)}")
        out.append(hit)
    return out


def best_moment(tl):
    """The second at which most of the big type is on screen; the first of them if there are several."""
    end = tl["duration_frames"] / tl["canvas"]["fps"]
    paper = [x for x in tl["layers"] if x.get("type") in ("collage", "motion", "pop", "world", "halftone", "dot", "app3d", "poem", "magazine", "journey", "diorama", "tower", "tale")]
    if paper and paper[-1]["type"] == "diorama":  # the sentence it opens with
        L = paper[-1]
        return L["start"] + max(q["t"] for q in L["words"] if (q["place"], q["group"]) == min((v["place"], v["group"]) for v in L["words"])) + .3
    if paper:  # the scene with the most words up at once, once they have landed
        up = lambda x, t: sum(q["t"] + 0.45 <= t <= q.get("end", 99) for q in x["words"]) + 0.5 * (x["kind"] in ("speaker", "reveal", "arch", "turn", "window") or x.get("figure") == "person")
        stand = lambda x: [app3d.at_rest(x, q) for q in x["words"]] if x["type"] == "app3d" else np.linspace(0.5, max(0.6, x["end"] - x["start"] - 0.35), 16)  # its camera flies on between two words
        return max((x["start"] + t for x in paper for t in stand(x)), key=lambda t: (max(up(x, t - x["start"]) for x in paper if x["start"] <= t < x["end"]), -t))
    if aside := next((x for x in tl["layers"] if x.get("type") == "duo"), None):  # the speaker beside the goods
        at = next((q["t"] for q in aside["shots"] if q["layout"] == "split"), aside["shots"][0]["t"])
        return min(aside["start"] + at + 1.05, aside["end"] - .45)
    big = [x for x in tl["layers"] if x["id"].startswith("hero")]
    times = [max(x["start"], x["end"] - 0.4) for x in big]
    if not times:
        return end * 0.4
    return max(times, key=lambda t: (sum(x["start"] + 0.35 <= t <= x["end"] - 0.3 for x in big), -t))


def blender_here():
    from mfs_motion import diorama
    try:
        return bool(diorama.blender())
    except StudioError:
        return False


def sample(name, width):
    """The picture of a style that comes with the studio, as a frame of 9:16 or 16:9."""
    return fit(cv2.imread(str(paths.STYLES / f"{name}.jpg"))[..., ::-1], width)


def fit(px, width):
    """The middle of a picture as a frame of 9:16 or 16:9."""
    h = round(width * 9 / 16) if width > 500 else round(width * 16 / 9)
    k = max(width / px.shape[1], h / px.shape[0])
    px = cv2.resize(px, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    y, x = (px.shape[0] - h) // 2, (px.shape[1] - width) // 2
    return px[y:y + h, x:x + width].copy()


def still(root, analyses, name, width):
    if name == "diorama" and not blender_here():  # drawn by a program that is not installed: a picture of what it looks like
        return sample(name, width)
    p = Project(root)  # its own copy: the project on disk is never changed
    if name == screen.NAME:  # made by the screen tool: its picture, with this footage on the screen
        return screen.picture(p, analyses, width, MatteStore(p.path("work", "mattes"), p.config["matting"]))
    for tool in (reel, clippings, depth, room, neon, glass, rope, door, oldbook, pageburst):  # made by a tool of its own: its picture, with this film's own words
        if name == tool.NAME:
            return tool.picture(p, analyses, width)
    brief = copy.deepcopy(p.data["brief"])
    brief.pop("cta", None)
    if brief.get("pictures") and name != "duo":  # its entries may be type alone
        brief["pictures"] = [q for q in brief["pictures"] if not isinstance(q, dict) or q.get("asset")]
    p.data["brief"] = {**brief, "style": name, "sample": True, "max_duration": min(brief.get("max_duration") or SECONDS, SECONDS)}
    tl, _ = direct(p, analyses)
    if titles := brief.get("clean"):  # titles burned into the footage are off here as well
        tl["layers"][0]["clean"] = titles
    tl["layers"] = [x for x in tl["layers"] if x["type"] not in ("light_leak", "transition", "fx")]  # they pass; a still would catch one half-way
    r = Renderer(p, tl, width)
    f = min(int(best_moment(tl) * r.fps), tl["duration_frames"] - 1)
    for s in tl["segments"]:
        if s["start"] <= f < s["start"] + s["out"] - s["in"] and r.needs_matte(s):
            r.store.ensure(s["source"], p.path("work", f"{s['source']}.mp4"), r.info(s["source"]), s["in"], s["out"])
    return r.still(f).copy()


def make(p, out, which=None, say=lambda m: None):
    """Write the picture to `out`. Returns the numbered styles in it."""
    rows = pick(which)
    analyses = [jsonio.load(p.path("analysis", f"{s['id']}.json")) for s in p.data["sources"]]
    wide = p.data["brief"].get("aspect", "9:16") == "16:9"
    width, cols = (560, 3) if wide else (360, 6 if len(rows) > 25 else 5 if len(rows) > 16 else 4)
    talk = next((a for a in analyses if a["speech"]["words"] and a["faces"]), None)
    if talk:  # once for all styles, instead of again for each one's own cuts
        i, video = talk["info"], p.path("work", f"{talk['id']}.mp4")
        r = MatteStore(p.path("work", "mattes"), p.config["matting"])
        face = float(np.median([f["box"][2] for f in talk["faces"]]))
        r.ensure(talk["id"], video, {**i, "face": face}, 0, min(round(SOURCE * i["fps"]), int(i["duration"] * i["fps"])), say)
    pics = []
    for i, name, _ in rows:
        say(f"{i}. {name}")
        pics.append(still(p.root, analyses, name, width))
    cols = min(cols, len(pics))
    h, w = pics[0].shape[:2]
    H, W = math.ceil(len(pics) / cols) * (h + BAND + GAP) + GAP, cols * (w + GAP) + GAP
    px = np.zeros((H, W, 4), np.uint8)
    px[...] = (*PAPER, 255)
    spots = [(W - (k % cols + 1) * (w + GAP), GAP + k // cols * (h + BAND + GAP)) for k in range(len(pics))]  # right to left
    for (x, y), pic in zip(spots, pics):
        px[y:y + h, x:x + w, :3] = pic
    surface = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, W * 4)
    for (x, y), (i, _, st) in zip(spots, rows):
        draw_text(surface.getCanvas(), {"text": f"{i}. {st['label_ar']}", "font": "ibm-plex-sans-arabic:700", "size": 38, "x": x + w / 2,
                                        "y": y + h + BAND / 2, "color": INK, "anim_in": "none", "anim_out": "none", "dir": "rtl"}, 1, 9)
    surface.flushAndSubmit()
    out.parent.mkdir(parents=True, exist_ok=True)  # imwrite says nothing when there is no folder
    if not cv2.imwrite(str(out), px[..., 2::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]):
        raise StudioError(f"The picture could not be written to {out}")
    return rows
