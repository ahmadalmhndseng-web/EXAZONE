"""The editable document. `timeline.json` is the single source of truth for a video.

Times: segments are in whole frames; layers and sounds are in seconds. Positions are pixels of the final frame.
Layer order is stacking order, first = bottom. Exactly one layer has type "video". The "subject" layer is the
person cut out of that same video: whatever is listed between the two appears behind the person.
"""
from copy import deepcopy

from mfs_comp import duo
from mfs_core import jsonio
from mfs_core.errors import StudioError
from mfs_motion import agency, inserts
from mfs_motion.space import NEEDS

FORMAT = "motionforge-studio-timeline/1"
TEXT_REQ = {"text": ("text", "font", "size", "x", "y"), "captions": ("groups", "font", "size", "x", "y"),
            "lower_third": ("title", "font", "size", "x", "y", "accent", "color"), "progress_bar": ("color",),
            "counter": ("to", "font", "size", "x", "y", "color"), "bars": ("items", "w", "h", "x", "y", "font", "color", "accent", "text"),
            "badge": ("text", "font", "size", "x", "y", "fill", "color"), "burst": ("color", "x", "y"), "image": ("asset", "w", "x", "y"), "clip": ("asset",),
            "waveform": ("levels", "rate", "w", "h", "x", "y", "color"), "shape": ("color", "x", "y"), "particles": ("colors",),
            "end_card": ("headline", "font", "bg", "color", "accent"), "frame": ("color",), "light_leak": ("colors",),
            "cards": ("items", "w", "rx", "ry", "x", "y"), "steps": ("items", "font", "size", "x", "y", "color"), "pill": ("text", "font", "size", "x", "y"),
            "call_bar": ("title", "font", "w", "x", "y"), "trend": ("points", "colors", "w", "h", "x", "y"), "neon": ("text", "font", "size", "x", "y", "colors"),
            "fx": ("kind",), "duo": ("shots", "colors", "font", "small"), "collage": ("kind", "colors", "font", "small", "words"), "motion": ("kind", "colors", "font", "small", "words"), "pop": ("kind", "colors", "font", "small", "words"), "world": ("kind", "colors", "font", "small", "words"), "halftone": ("kind", "colors", "font", "small", "words"), "dot": ("kind", "colors", "font", "small", "words"), "app3d": ("kind", "colors", "font", "small", "words"), "poem": ("kind", "colors", "font", "small", "words", "scenes"), "magazine": ("kind", "colors", "font", "small", "words", "pages"), "journey": ("kind", "colors", "font", "small", "words", "places"), "diorama": ("kind", "colors", "font", "small", "words", "places"), "tower": ("kind", "colors", "font", "small", "words"), "tale": ("kind", "colors", "font", "small", "words", "scenes"), "transition": (), "video": (), "subject": (), **NEEDS, **agency.NEEDS, **inserts.NEEDS}


def new(width, height, fps, style):
    return {"format": FORMAT, "canvas": {"w": width, "h": height, "fps": fps}, "style": style, "duration_frames": 0,
            "segments": [], "layers": [], "audio": {"voice": {"enabled": True, "gain_db": 0}, "music": None, "sfx": []}}


def length(seg):
    """Frames a segment lasts on the timeline. `hold` repeats its last picture, in silence."""
    return seg["out"] - seg["in"] + seg.get("hold", 0)


def content_hash(tl):
    return jsonio.digest({k: v for k, v in tl.items() if k != "notes"})


def layer(tl, ident):
    for x in tl["layers"]:
        if x["id"] == ident:
            return x
    raise StudioError(f"No layer '{ident}'. Layers: {', '.join(x['id'] for x in tl['layers'])}")


def seconds(tl):
    return tl["duration_frames"] / tl["canvas"]["fps"]


def behind(tl):
    """Ids of visible layers that sit behind the person."""
    ids = [x["id"] for x in tl["layers"]]
    kinds = [x["type"] for x in tl["layers"]]
    if "subject" not in kinds or not tl["layers"][kinds.index("subject")].get("enabled", True):
        return []
    return [i for i, x in zip(ids, tl["layers"]) if x["type"] not in ("video", "subject") and x.get("enabled", True)
            and ids.index(i) < kinds.index("subject")]


def validate(tl, sources=None, assets=None):
    """Raise with every problem found. sources: {id: frame count}."""
    bad = []
    if tl.get("format") != FORMAT:
        raise StudioError(f"Not a timeline of format {FORMAT}")
    c = tl["canvas"]
    if c["w"] % 2 or c["h"] % 2 or c["w"] < 64 or c["h"] < 64:
        bad.append(f"canvas {c['w']}x{c['h']} must be even and at least 64")
    at = 0
    for i, s in enumerate(tl["segments"]):
        if s["start"] != at:
            bad.append(f"segment {i} starts at frame {s['start']}, expected {at} (segments must be back to back)")
        if s["out"] <= s["in"] or s["in"] < 0:
            bad.append(f"segment {i} has no length")
        if sources is not None:
            if s["source"] not in sources:
                bad.append(f"segment {i} uses unknown source {s['source']}")
            elif s["out"] > sources[s["source"]]:
                bad.append(f"segment {i} runs past the end of {s['source']}")
        at = s["start"] + length(s)
    if at != tl["duration_frames"] or not at:
        bad.append(f"duration is {tl['duration_frames']} frames but segments add up to {at}")
    for i, s in enumerate(tl["segments"]):
        if "crop" not in s or "frame_keys" not in s:
            bad.append(f"segment {i} has no framing (crop, frame_keys)")
    ids, kinds = [x.get("id") for x in tl["layers"]], [x.get("type") for x in tl["layers"]]
    if len(set(ids)) != len(ids) or None in ids:
        bad.append("layer ids must be present and unique")
    if kinds.count("video") != 1 or kinds.count("subject") > 1 or kinds[:1] != ["video"]:
        bad.append("the first layer must be the only 'video' layer, with at most one 'subject' layer above it")
    if "subject" in kinds and {"fx", "duo"} & set(kinds[:kinds.index("subject")]):
        bad.append("an 'fx' or 'duo' layer works on the whole picture, so it belongs above the 'subject' layer")
    end = at / c["fps"]
    for x in tl["layers"]:
        k = x.get("type")
        if k not in TEXT_REQ:
            bad.append(f"layer {x.get('id')}: unknown type '{k}'")
            continue
        if miss := [r for r in TEXT_REQ[k] if r not in x and r not in x.get("keyframes", {})]:
            bad.append(f"layer {x['id']}: missing {', '.join(miss)}")
        if k not in ("video", "subject") and not (0 <= x.get("start", -1) < x.get("end", -1) <= end + 6e-4):  # times are stored to the millisecond, frames are not
            bad.append(f"layer {x['id']}: time {x.get('start')}-{x.get('end')} is outside 0-{end:.2f}")
        S = None
        if k in ("collage", "motion", "pop", "world", "halftone", "dot", "app3d", "poem", "magazine", "journey", "diorama", "tower", "tale") and not miss:
            from mfs_motion import scenes
            S = scenes.of(x)
            bad += [f"layer {x['id']}: {m}" for m in S.problems(x)]
        if k in inserts.LAYERS and not miss:
            bad += [f"layer {x['id']}: {m}" for m in inserts.problems(x)]
        if k == "duo" and not miss:
            bad += [f"layer {x['id']}: {m}" for m in duo.problems(x)]
        used = duo.assets(x) if k == "duo" and not miss else S.assets(x) if S else inserts.assets(x) if k in inserts.LAYERS else agency.assets(x) if k in agency.LAYERS else [x["asset"]] if k in ("image", "clip") and "asset" in x else [i["asset"] for i in x.get("items", x.get("cards", [])) if "asset" in i] if k in ("cards", "space_wall") else []
        for name in used if assets is not None else []:
            if name not in assets:
                bad.append(f"layer {x['id']}: unknown asset '{name}'")
    for e in tl["audio"].get("sfx", []):
        if assets is not None and "asset" in e and e["asset"] not in assets:
            bad.append(f"sound at {e['t']}s: unknown asset '{e['asset']}'")
        if not 0 <= e["t"] <= end:
            bad.append(f"sound {e.get('asset') or e['name']} at {e['t']}s is outside the video")
    if bad:
        raise StudioError("Timeline is not valid:\n- " + "\n- ".join(bad))
    return tl


# --- edits: every function returns a new timeline -------------------------------------------------

def _walk(obj, path):
    keys = path.split(".")
    for k in keys[:-1]:
        obj = obj[int(k)] if isinstance(obj, list) else obj.setdefault(k, {})
        if not isinstance(obj, (dict, list)):
            raise StudioError(f"'{path}' does not lead to a setting")
    return obj, int(keys[-1]) if isinstance(obj, list) else keys[-1]


def set_value(tl, target, path, val):
    """target: a layer id, 'audio' or 'segments'. path: dotted, e.g. 'stroke.color' or 'groups.2.words.0.w'."""
    tl = deepcopy(tl)
    root = tl[target] if target in ("audio", "segments", "canvas") else layer(tl, target)
    if path in ("id", "type") and target not in ("audio", "segments"):
        raise StudioError("A layer's id and type cannot be changed")
    try:
        obj, k = _walk(root, path)
        if val is None and isinstance(obj, dict):
            obj.pop(k, None)
        else:
            obj[k] = val
    except (IndexError, ValueError, KeyError) as e:
        raise StudioError(f"No such setting: {target} {path}") from e
    return tl


def reorder(tl, ident, where, other=None):
    """where: 'front', 'behind-subject', 'above', 'below' (the last two need `other`)."""
    tl = deepcopy(tl)
    x = layer(tl, ident)
    if x["type"] in ("video", "subject"):
        raise StudioError("Move the other layer instead: footage and subject stay where they are")
    L = tl["layers"]
    L.remove(x)
    kinds = [y["type"] for y in L]
    if where == "front":
        L.append(x)
    elif where == "behind-subject":
        if "subject" not in kinds:
            raise StudioError("This timeline has no subject layer")
        L.insert(kinds.index("subject"), x)
    elif where in ("above", "below"):
        i = L.index(layer(tl, other))
        L.insert(max(1, i + (where == "above")), x)
    else:
        raise StudioError(f"Unknown position '{where}'")
    return tl


def add_layer(tl, new_layer, behind_subject=False):
    tl = deepcopy(tl)
    tl["layers"].append(deepcopy(new_layer))
    return reorder(tl, new_layer["id"], "behind-subject") if behind_subject else tl


def remove_layer(tl, ident):
    tl = deepcopy(tl)
    x = layer(tl, ident)
    if x["type"] == "video":
        raise StudioError("The footage layer cannot be removed")
    tl["layers"].remove(x)
    return tl


class Document:
    """timeline.json on disk, with undo history. Never overwrites a version without keeping it."""

    def __init__(self, project):
        self.project = project
        self.path = project.path("timeline.json")
        self.hist = project.path("work", "history")

    def load(self):
        if not self.path.exists():
            raise StudioError("This project has no timeline yet. Run: mfs edit <project>")
        return jsonio.load(self.path)

    def _limits(self):
        frames = {}
        for s in self.project.data["sources"]:
            p = self.project.path("analysis", f"{s['id']}.json")
            if p.exists():
                frames[s["id"]] = jsonio.load(p)["info"]["frames"]
        return frames, set(self.project.data["assets"])

    def save(self, tl, note=""):
        validate(tl, *self._limits())
        if self.path.exists():
            old = jsonio.load(self.path)
            if content_hash(old) == content_hash(tl):
                return False
            self.hist.mkdir(parents=True, exist_ok=True)
            n = len(list(self.hist.glob("*.json"))) + 1
            jsonio.save(self.hist / f"{n:04d}.json", {"note": note, "timeline": old})
        jsonio.save(self.path, tl)
        return True

    def undo(self):
        past = sorted(self.hist.glob("*.json")) if self.hist.exists() else []
        if not past:
            raise StudioError("Nothing to undo")
        jsonio.save(self.path, jsonio.load(past[-1])["timeline"])
        past[-1].unlink()
        return len(past) - 1
