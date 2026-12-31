"""Automatic checks. A 'fail' blocks approval and export; a 'warn' is shown to the reviewer.

Every check reads the real thing: the rendered file, or the same renderer that makes it.
"""
import re
import subprocess

import numpy as np

from mfs_comp import duo, effects, placement
from mfs_comp.stack import crop_matrix, fx_at, lit
from mfs_core import jsonio
from mfs_core.errors import SourceTampered
from mfs_core.media import ffmpeg_log, probe
from mfs_motion import agency, inserts, scenes, space
from mfs_render.render import Renderer
from mfs_roto.refine import matte_report
from mfs_timeline import timeline as T
from mfs_type.draw import text_layout


def item(check, level, message):
    return {"check": check, "level": level, "message": message}


def sources(project):
    try:
        r = project.verify_sources()
        gone = sum(x["original"] != "unchanged" for x in r)
        return [item("source footage", "pass", f"{len(r)} files match their import checksum" + (f"; {gone} originals are no longer at their old path" if gone else ""))]
    except SourceTampered as e:
        return [item("source footage", "fail", str(e))]


def _rgb(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def _lum(rgb):
    x = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(x @ [0.2126, 0.7152, 0.0722])


def contrast(a, b):
    x, y = sorted((_lum(np.asarray(a, float)), _lum(np.asarray(b, float))))
    return (y + 0.05) / (x + 0.05)


def _place(x, text=None, y=None):
    b = text_layout({**x, "text": text or x["text"]}).bounds
    return [x["x"] + b[0], (y or x["y"]) + b[1], x["x"] + b[2], (y or x["y"]) + b[3]]


def _seen(r, x, a, b, box):
    """Boxes of a text while it is up: where it stands, and for type that moves with the scene, where the camera takes it."""
    if x.get("attach") is None:
        return [box]
    out, rest = [], min(0.25, (b - a) / 3)
    for t in np.linspace(a + rest, b - rest, 5):
        m = r.view(int(t * r.fps)).matrix(x["attach"])
        s, dx, dy = m.getScaleX(), m.getTranslateX(), m.getTranslateY()
        out.append([box[0] * s + dx, box[1] * s + dy, box[2] * s + dx, box[3] * s + dy])
    return out


def _scenes(project, tl, r):
    """The same questions for the words of layers that are whole scenes, which draw their words themselves."""
    out, W, H, fps = [], tl["canvas"]["w"], tl["canvas"]["h"], tl["canvas"]["fps"]
    hit = lambda p, q: max(0, min(p[2], q[2]) - max(p[0], q[0])) * max(0, min(p[3], q[3]) - max(p[1], q[1]))
    count = heads = 0
    for x in r.scenes:
        ws, ground, S = [], [], scenes.of(x)
        for q in x["words"]:
            if S.moving(q):  # it runs through the frame on purpose
                continue
            a, b = q["t"], min(q.get("end", 1e9), x["end"] - x["start"])
            box, flat = S.on_screen(x, q, (W, H)) if hasattr(S, "on_screen") else (S.to_frame(S.word_box(q), (W, H)),) * 2  # flat: where nothing but the words move it
            ws.append((q, a, b, box))
            ground.append(flat)
            count += 1
            name = f"'{q['text']}' in {x['id']}"
            if box[0] < 0 or box[1] < 0 or box[2] > W or box[3] > H:
                out.append(item("text in frame", "fail", f"{name} runs out of the picture"))
            elif box[0] < 0.02 * W or box[2] > 0.98 * W or (H > 1.5 * W and (box[1] < 0.04 * H or box[3] > 0.87 * H)) or box[1] < 0.02 * H or box[3] > 0.98 * H:
                out.append(item("safe area", "warn", f"{name} is close to the edge, where apps draw their buttons"))
            if b - a < 0.25 or (len(q["text"]) / (b - a) > 27 and b - a < 1.5):
                out.append(item("reading speed", "warn", f"{name} is on screen for only {max(b - a, 0):.2f}s"))
        for i, (q, a, b, box) in enumerate(ws):
            box = ground[i]
            for (q2, a2, b2, _), box2 in zip(ws[i + 1:], ground[i + 1:]):
                small = min((k[2] - k[0]) * (k[3] - k[1]) for k in (box, box2))
                if max(a, a2) + 0.05 < min(b, b2) and hit(box, box2) > 0.15 * small:
                    out.append(item("overlap", "warn", f"'{q['text']}' and '{q2['text']}' overlap in {x['id']}"))
        # what the words do to the picture, on the picture itself
        dur = x["end"] - x["start"]
        rest = getattr(S, "at_rest", None)  # with a camera that travels a word is read while it stands still
        for t in sorted({round(rest(x, q) if rest else min(b - 0.1, max(a + 0.4, (a + b) / 2), dur - 0.32), 2) for q, a, b, _ in ws if b - a > 0.45}):
            f = int(round((x["start"] + t) * fps))
            if f >= tl["duration_frames"] or t <= 0:
                continue
            next(iter(r.plates(f, f + 1)))
            full, clean = r.scene(x, f), r.scene(x, f, words=False)
            for q, a, b, _ in ws:
                if not a + 0.35 <= t <= b - 0.02 or rest and abs(t - rest(x, q)) > 0.02:
                    continue
                z = r.w / W * S.stage(W, H)["zoom"]
                lift = S.stage(W, H)["lift"]
                u = S.word_at(x, q, t, (W, H))
                x0, x1 = (int(np.clip(r.w / 2 + v * z, 0, r.w)) for v in (u[0], u[2]))
                y0, y1 = (int(np.clip(r.h / 2 + (v - lift) * z, 0, r.h)) for v in (u[1], u[3]))
                p, c = full[y0:y1, x0:x1].reshape(-1, 3), clean[y0:y1, x0:x1].reshape(-1, 3)
                d = np.abs(p - c).max(1) if len(p) else np.zeros(1)
                ink = d > max(0.2, 0.6 * float(np.percentile(d, 98)))
                if ink.mean() < 0.03:
                    out.append(item("contrast", "warn", f"'{q['text']}' in {x['id']} can hardly be seen"))
                    continue
                v = contrast(np.median(p[ink], 0), np.median(c[ink], 0))
                lum = lambda z: np.where(z <= 0.04045, z / 12.92, ((z + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722] + 0.05
                e, g = lum(p[ink]), lum(c[ink])
                lost = float((np.maximum(e, g) / np.minimum(e, g) < 1.8).mean())  # part of the letters that melts into what is behind
                if v >= 2.5 and lost > 0.2:
                    out.append(item("contrast", "warn", f"{lost:.0%} of '{q['text']}' in {x['id']} is on something as light as itself"))
                if v < 2.5:
                    out.append(item("contrast", "warn", f"'{q['text']}' in {x['id']} is hard to read on its background (contrast {v:.1f}:1)"))
        if ((P := S.person_box(x, (W, H))) or hasattr(S, "person_at")) and x.get("box"):
            for s in tl["segments"]:
                a = jsonio.load(project.path("analysis", f"{s['source']}.json"))
                if s["source"] not in x["box"] or not s["start"] < x["end"] * fps or not s["start"] + T.length(s) > x["start"] * fps:
                    continue
                bx, i = x["box"][s["source"]], a["info"]
                at = lambda u, v: (P[0] + (u / i["width"] - bx[0]) / (bx[2] - bx[0]) * (P[2] - P[0]), P[1] + (v / i["height"] - bx[1]) / (bx[3] - bx[1]) * (P[3] - P[1]))
                for face in a["faces"]:
                    t = (s["start"] + face["f"] - s["in"]) / fps - x["start"]
                    if s["in"] <= face["f"] < s["out"] and 0 <= t < dur:
                        if hasattr(S, "person_at") and not (P := S.person_at(x, (W, H), t, s["source"])):  # someone who moves, or has left
                            continue
                        fx, fy, fw, fh = face["box"]
                        q0 = S.to_frame([*at(fx, fy), *at(fx + fw, fy + fh)], (W, H))
                        heads += 1
                        for q, wa, wb, box in ws:
                            if not q.get("behind") and wa <= t < wb and hit(box, q0) > 0.12 * (q0[2] - q0[0]) * (q0[3] - q0[1]):
                                out.append(item("face covered", "warn", f"'{q['text']}' covers the face in {x['id']}"))
    if count and not any(i["check"] == "contrast" for i in out):
        out.append(item("contrast", "pass", "the words of every scene stand out from it"))
    if heads and not any(i["check"] == "face covered" for i in out):
        out.append(item("face covered", "pass", "no text covers the face"))
    if count and not any(i["check"] == "text in frame" for i in out):
        out.append(item("text in frame", "pass", f"{count} lines of type in {len(r.scenes)} scenes are inside the picture"))
    return list({(i["check"], i["message"]): i for i in out}.values())


def behind_box(r, tl, f, box, k, plate, alpha):
    """The part of the picture behind a box, with the light and the print that lie on it."""
    fps = tl["canvas"]["fps"]
    fx = fx_at(r.video.get("background_fx"), f / fps) or {}
    if "light_x" in fx:
        plate = lit(plate, alpha, fx, r.scale)
    for x in tl["layers"]:
        if x.get("kind") == "print" and x["type"] == "fx" and x["start"] + 0.2 < f / fps < x["end"]:
            plate = effects.apply(plate, x, f / fps, fps)
    x0, y0, x1, y1 = (int(max(0, v * k)) for v in box)
    return plate[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)]


def layout(project, tl):
    """Text inside the frame and safe area, readable speed, contrast, visible behind the person, clear of the face."""
    out, W, H = [], tl["canvas"]["w"], tl["canvas"]["h"]
    fps, n = tl["canvas"]["fps"], tl["duration_frames"]
    r = Renderer(project, tl, 270 if W < H else 480)
    r.prepare()
    behind, k = set(T.behind(tl)), r.w / W
    texts = [x for x in tl["layers"] if x["type"] in ("text", "captions") and x.get("enabled", True)]
    boxes = []
    for x in texts:
        if x["type"] == "text":
            moments = [(x["start"], x["end"], _place(x), x["text"])]
        else:
            moments = [(x["start"] + g["s"], x["start"] + g["e"], _place(x, " ".join(w["w"] for w in g["words"]), g.get("y")), " ".join(w["w"] for w in g["words"])) for g in x["groups"]]
        for a, b, box, words in moments:
            if x.get("scale", 1) == 1 and not x.get("keyframes"):
                boxes.append((x, a, b, box, words))
    for x in tl["layers"]:  # type that draws itself, each piece as a layer of its own
        if x["type"] in space.LAYERS and x.get("enabled", True):
            texts.append(x)
            for text, box, p, q, tint in space.words(x, (W, H)):
                boxes.append(({**x, "text": text, "color": tint, "box": {"color": x["colors"][0]} if x["type"] in ("space_wall", "space_star") else {"color": "#000000"} if x["type"] == "space_sign" else None},
                              x["start"] + p, x["start"] + q, box, text))
        if x["type"] in agency.LAYERS and x.get("enabled", True):
            texts.append(x)
            for text, box, p, q, tint, ground in agency.words(x, (W, H)):
                boxes.append(({**x, "text": text, "color": tint, "box": {"color": ground} if ground else None}, x["start"] + p, x["start"] + q, box, text))
        if x["type"] in inserts.LAYERS and x.get("enabled", True):
            for text, box, p, q, tint, ground in inserts.words(x, (W, H)):
                boxes.append(({**x, "text": text, "color": tint, "shadow": True, "box": {"color": ground} if ground else None}, x["start"] + p, x["start"] + q, box, text))
        if x["type"] == "duo" and x.get("enabled", True):
            for text, box, p, q, tint, ground in duo.words(x, (W, H)):
                boxes.append(({**x, "text": text, "color": tint, "box": {"color": ground}}, x["start"] + p, x["start"] + q, box, text))
    out += _scenes(project, tl, r)
    for x, a, b, box, words in boxes:
        name, seen = f"'{words}'", _seen(r, x, a, b, box)
        if any(q[0] < 0 or q[1] < 0 or q[2] > W or q[3] > H for q in seen):
            out.append(item("text in frame", "fail", f"{name} runs out of the picture"))
        elif box[0] < 0.03 * W or box[2] > 0.97 * W or (H > W and (box[1] < 0.05 * H or box[3] > 0.86 * H)):
            out.append(item("safe area", "warn", f"{name} is close to the edge, where apps draw their buttons"))
        if len(words) / max(b - a, 0.01) > 27 and b - a < 1.5:
            out.append(item("reading speed", "warn", f"{name} is on screen for only {b - a:.2f}s"))
    if boxes and not any(i["check"] == "text in frame" and i["level"] == "fail" for i in out):
        out.append(item("text in frame", "pass", f"{len(boxes)} text moments are inside the picture"))
    for x, a, b, box, words in boxes:  # overlaps between different layers in front
        for x2, a2, b2, box2, words2 in boxes:
            if x["id"] < x2["id"] and max(a, a2) + 0.05 < min(b, b2) and not {x["id"], x2["id"]} & behind:
                if min(box[2], box2[2]) > max(box[0], box2[0]) and min(box[3], box2[3]) > max(box[1], box2[1]):
                    out.append(item("overlap", "warn", f"'{words}' and '{words2}' overlap around {max(a, a2):.1f}s"))
    # contrast and visibility, from real frames
    analyses = {s["id"]: jsonio.load(project.path("analysis", f"{s['id']}.json")) for s in project.data["sources"]}
    seen_faces = 0
    sample = [q for q in boxes if q[0]["type"] != "captions"] + [q for q in boxes if q[0]["type"] == "captions"][::3]
    for x, a, b, box, words in sample:
        f = min(n - 1, int((x["attach"] if x.get("attach") is not None else (a + b) / 2) * fps))
        _, plate, alpha = next(iter(r.plates(f, f + 1, force_matte=x["id"] in behind)))
        fx = fx_at(r.video.get("background_fx"), f / fps) or {}
        zone = behind_box(r, tl, f, box, k, plate, alpha)
        if x["id"] in behind and alpha is not None:
            vis, worst = placement.visibility(x, [alpha], W, H) if x["type"] in ("text", "space_big") else (1, 1)
            if x["type"] == "map_card":  # its name is above the head, the rest of the card may be behind it
                vis = worst = 1 - float(np.mean(alpha[max(0, int(box[1] * k)):int(box[3] * k) + 1, max(0, int(box[0] * k)):int(box[2] * k) + 1]))
            if x.get("clear"):  # every frame, entrance and exit included
                b = x["end"] if any(q.get("fly") for q in x.get("rows", [])) else b  # out of the picture too
                hit = [g for g, _, al in r.plates(int(np.ceil(a * fps)), min(n, int(b * fps)), force_matte=True)
                       if (px := r.canvas_back.draw([{**x, "shadow": None, "glow": None}], (g + 1e-4) / fps, r.ctx, r.view(g) if x.get("attach") is not None else None)) is not None and placement.touching(px[..., 3] / 255, al) > 0.002]
                out.append(item("text apart from person", "fail" if hit else "pass",
                                f"'{words}' touches the person at {hit[0] / fps:.1f}s" if hit else f"'{words}' is behind and never touches the person ({int(b * fps) - int(np.ceil(a * fps))} frames checked)"))
            elif vis < 0.45 or worst < 0.25:
                out.append(item("text behind person", "fail", f"'{words}' is only {vis:.0%} visible behind the person"))
            else:
                out.append(item("text behind person", "pass", f"'{words}' is {vis:.0%} visible behind the person"))
        bg = _rgb(x["box"]["color"]) if x.get("box") else zone.reshape(-1, 3).mean(0) if zone.size else np.zeros(3)
        ink = _rgb((x.get("gradient") or [x.get("color", "#ffffff")])[0])
        if x["id"] in behind and (x["type"] in space.LAYERS or x["type"] in agency.LAYERS):  # what is behind such type is darkened for it
            bg = bg * (1 - (0 if "light_x" in fx else fx.get("darken", 0)))
        if x.get("shadow") and not x.get("box"):
            bg = bg * 0.72
        c = contrast(ink, bg)
        if x.get("stroke"):
            c = max(c, min(contrast(ink, _rgb(x["stroke"]["color"])), 21))
        if x.get("glow"):
            c *= 1.2
        if c < 2.0:
            out.append(item("contrast", "warn", f"'{words}' is hard to read on its background (contrast {c:.1f}:1)"))
        if x["id"] not in behind and x["type"] != "space_sign" and x["type"] not in agency.FLAT:  # which covers the whole picture on purpose
            seg = next(s for s in tl["segments"] if s["start"] <= f < s["start"] + T.length(s))
            src = seg["in"] + min(f - seg["start"], seg["out"] - seg["in"] - 1)
            face = min((q for q in analyses[seg["source"]]["faces"] if abs(q["f"] - src) < fps), key=lambda q: abs(q["f"] - src), default=None)
            if face:
                seen_faces += 1
                info = analyses[seg["source"]]["info"]
                m, _ = crop_matrix(seg, src - seg["in"], info["width"], info["height"], W, H)
                fx, fy, fw, fh = face["box"]
                q = [fx * m[0, 0] + m[0, 2], fy * m[1, 1] + m[1, 2], (fx + fw) * m[0, 0] + m[0, 2], (fy + fh) * m[1, 1] + m[1, 2]]
                if aside := next((v for v in tl["layers"] if v["type"] == "duo" and v.get("enabled", True) and v["start"] <= f / fps < v["end"]), None):
                    q = duo.seen(aside, f / fps - aside["start"], (W, H), q)  # the speaker has moved aside, or is only heard
                    if q is None:
                        continue
                ov = max(0, min(box[2], q[2]) - max(box[0], q[0])) * max(0, min(box[3], q[3]) - max(box[1], q[1]))
                if ov > 0.12 * (q[2] - q[0]) * (q[3] - q[1]):
                    out.append(item("face covered", "warn", f"'{words}' covers the face at {f / fps:.1f}s"))
    if not any(i["check"] == "contrast" for i in out) and sample:
        out.append(item("contrast", "pass", "text stands out from its background"))
    if seen_faces and not any(i["check"] == "face covered" for i in out):
        out.append(item("face covered", "pass", "no text covers the face"))
    for s in tl["segments"]:  # matte stability
        if r.needs_matte(s):
            m = min(T.length(s), 45)
            rep = matte_report(al for _, _, al in r.plates(s["start"], s["start"] + m))
            if rep["coverage"] < 0.01 and any(x["id"] in behind for x in texts if x["start"] * fps < s["start"] + m and x["end"] * fps > s["start"]):
                out.append(item("person cut-out", "warn", f"no person was found at {s['start'] / fps:.1f}s"))
            elif rep["flicker"] > 0.02:
                out.append(item("person cut-out", "warn", f"the cut-out flickers around {s['start'] / fps:.1f}s"))
    if r.subject and any(r.needs_matte(s) for s in tl["segments"]) and not any(i["check"] == "person cut-out" for i in out):
        out.append(item("person cut-out", "pass", "steady"))
    return out


STILL, LONG_STILL = 0.25, 4.0  # grey levels of 255 that change in half a second; seconds without more than that


def still(path):
    """[(from, to)] in seconds where the picture hardly changes for four seconds or more, though it may not be frozen to the last pixel: two small
    grey pictures a second, without the lowest fifth, where captions would hide it. After the liveliness check of video-explainer (Peter Yang, MIT)."""
    w, h = 80, 80
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps=2,crop=iw:ih*0.8:0:0,scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.uint8)[:len(raw) // (w * h) * w * h].reshape(-1, h, w).astype(np.float32)
    quiet = [*(np.abs(np.diff(x, axis=0)).mean((1, 2)) < STILL), False] if len(x) > 1 else [False]
    out, a = [], None
    for i, q in enumerate(quiet):
        if q and a is None:
            a = i
        if not q and a is not None:
            if (i - a) / 2 >= LONG_STILL:
                out.append((a / 2, i / 2))
            a = None
    return out


def file(project, tl, path, final=False, width=None):
    """Checks on the rendered MP4."""
    out, cfg, c, n = [], project.config["audio"], tl["canvas"], tl["duration_frames"]
    i, dur = probe(path), T.seconds(tl)
    bad = []
    w = width or c["w"]
    if final and (i["width"], i["height"]) != (w, round(c["h"] * w / c["w"] / 2) * 2):
        bad.append(f"size is {i['width']}x{i['height']}")
    if i["frames"] != n:
        bad.append(f"{i['frames']} frames instead of {n}")
    if abs(i["fps"] - c["fps"]) > 0.01 or i["variable_fps"]:
        bad.append(f"frame rate is {i['fps']:.3f}")
    if (i["codec"], i["pix_fmt"], i["transfer"]) != ("h264", "yuv420p", "bt709"):
        bad.append(f"format is {i['codec']} {i['pix_fmt']} {i['transfer']}")
    if not i["has_audio"]:
        bad.append("no audio track")
    elif abs(i["audio_duration"] - dur) > 0.06:
        bad.append(f"sound is {i['audio_duration']:.2f}s, picture {dur:.2f}s")
    out.append(item("file format", "fail" if bad else "pass", "; ".join(bad) or f"H.264 {i['width']}x{i['height']}, {c['fps']} fps, {dur:.1f}s, picture and sound equally long"))
    r = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    out.append(item("decodes cleanly", "fail" if r.returncode or r.stderr.strip() else "pass", r.stderr.strip()[:200] or "every frame decodes"))
    log = ffmpeg_log("-i", path, "-vf", "blackdetect=d=0.4:pix_th=0.06:pic_th=0.98,freezedetect=n=0.0006:d=1.5", "-an", "-f", "null", "-")
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    out.append(item("black frames", "fail" if black else "pass", "black at " + ", ".join(f"{a}-{b}s" for a, b in black) if black else "none"))
    froze = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    card = min((x["start"] for x in tl["layers"] if x["id"] == "end-card" and x.get("enabled", True)), default=dur)
    froze = [x for x in froze if x < card]  # an end card is meant to hold still
    if froze:
        out.append(item("frozen picture", "warn", "picture stands still from " + ", ".join(f"{x:.1f}s" for x in froze)))
    calm = [(a, min(b, card)) for a, b in still(path) if min(b, card) - a >= LONG_STILL]
    if calm:
        out.append(item("still picture", "warn", "hardly anything moves " + ", ".join(f"from {a:.1f}s to {b:.1f}s" for a, b in calm) + ": people scroll on. Give this part a movement, a picture or a cut"))
    elif not froze:
        out.append(item("still picture", "pass", "something moves all the time"))
    if i["has_audio"]:
        from mfs_audio.mix import measure
        m = measure(path)
        if m["lufs"] < -60 or np.isnan(m["lufs"]):
            quiet = not tl["audio"].get("music") and not tl["audio"].get("sfx")
            out.append(item("loudness", "warn" if quiet else "fail", "the video is silent"))
        else:
            ok = abs(m["lufs"] - cfg["target_lufs"]) <= 1.0
            peak = m["peak_db"] <= cfg["true_peak_db"] + 0.5
            out.append(item("loudness", "pass" if ok and peak else "warn", f"{m['lufs']:.1f} LUFS (target {cfg['target_lufs']:g}), peak {m['peak_db']:.1f} dBTP"))
    return out


def loose(project, path):
    """Loudness and stillness of a film that has no timeline here."""
    from mfs_audio.mix import measure
    cfg, out = project.config["audio"], []
    if calm := still(path):
        out.append(item("still picture", "warn", "hardly anything moves " + ", ".join(f"from {a:.1f}s to {b:.1f}s" for a, b in calm) + ": people scroll on. Give this part a movement, a picture or a cut"))
    else:
        out.append(item("still picture", "pass", "something moves all the time"))
    if not probe(path)["has_audio"]:
        return [*out, item("loudness", "fail", "the film has no sound track")]
    m = measure(path)
    ok = abs(m["lufs"] - cfg["target_lufs"]) <= 1.0 and m["peak_db"] <= cfg["true_peak_db"] + 0.5
    return [*out, item("loudness", "pass" if ok else "warn", f"{m['lufs']:.1f} LUFS (target {cfg['target_lufs']:g}), peak {m['peak_db']:.1f} dBTP")]


def run(project, tl, path, final=False, width=None, seen=()):
    items = [*sources(project), *file(project, tl, path, final, width), *layout(project, tl), *seen]
    order = {"fail": 0, "warn": 1, "pass": 2}
    return {"ok": not any(i["level"] == "fail" for i in items), "timeline_hash": T.content_hash(tl), "items": sorted(items, key=lambda i: order[i["level"]])}
