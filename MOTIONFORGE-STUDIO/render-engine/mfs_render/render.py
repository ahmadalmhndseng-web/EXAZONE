"""Render a timeline: stills, previews, finals and the layered package."""
import contextlib
import functools
import multiprocessing as mp
import os
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import skia

from mfs_comp import agency_fx, effects, grade, stack
from mfs_core import jsonio
from mfs_core.errors import StudioError
from mfs_core.media import ClipReader, FrameReader, FrameWriter, ffmpeg, probe, read_audio
from mfs_motion import agency, collage, collage_scenes, diorama, scenes
from mfs_isolation.matting import FineStore, MatteStore, matte_size
from mfs_project.project import Project
from mfs_roto import clean
from mfs_roto.refine import Refiner, apply_shapes
from mfs_timeline import timeline as T

SETTLE = 8  # frames the matte stabiliser runs before the first one used, so chunks join without a jump


class Renderer:
    def __init__(self, project, tl, width=None):
        self.p, self.tl = project, tl
        c = tl["canvas"]
        self.fps = c["fps"]
        self.w = width or c["w"]
        self.h = round(c["h"] * self.w / c["w"] / 2) * 2
        self.scale = self.w / c["w"]
        self.video = tl["layers"][0]
        kinds = [x["type"] for x in tl["layers"]]
        i = kinds.index("subject") if "subject" in kinds else None
        self.subject = tl["layers"][i] if i is not None and tl["layers"][i].get("enabled", True) else None
        on = lambda xs: [x for x in xs if x.get("enabled", True) and x["type"] not in ("video", "subject")]
        self.store = (FineStore if (self.subject or {}).get("isolation") == "fine" else MatteStore)(project.path("work", "mattes"), project.config["matting"])
        self.back = on(tl["layers"][1:i]) if self.subject else []
        self.front = on(tl["layers"][i:]) if self.subject else on(tl["layers"][1:])
        self.scenes = [x for x in [*self.back, *self.front] if scenes.of(x)]  # each fills the frame
        self.back, self.front = ([x for x in xs if not scenes.of(x)] for xs in (self.back, self.front))
        self.order = [x["id"] for x in tl["layers"]]
        self.source_px = (None, None, None)
        self.effects = [x for x in self.front if x["type"] in effects.TYPES]
        self.grader = grade.Grader(self.video.get("look", "clean"), self.w, self.h)
        self.canvas_back, self.canvas_front = (stack.Canvas(self.w, self.h, c["w"]) for _ in range(2))
        self.ctx = {"w": c["w"], "h": c["h"], "fps": self.fps, "asset": self._asset, "footage": self._footage, "clip": self._clip_at}
        self._clips = {}

    @functools.lru_cache(maxsize=32)
    def info(self, source):
        a = jsonio.load(self.p.path("analysis", f"{source}.json"))
        faces = a.get("faces")
        return {**a["info"], "face": float(np.median([f["box"][2] for f in faces])) if faces else None}

    @functools.lru_cache(maxsize=32)
    def _asset(self, name):
        img = skia.Image.open(str(self.p.path(self.p.data["assets"][name]["file"])))
        if img is None:
            raise StudioError(f"Cannot read image asset '{name}'")
        return img

    def _clip_at(self, layer, t):
        """The picture of a `clip` layer at its own time t."""
        if layer["id"] not in self._clips:
            self._clips[layer["id"]] = ClipReader(self.p.path(self.p.data["assets"][layer["asset"]]["file"]))
        return skia.Image.fromarray(self._clips[layer["id"]].at_time(t + layer.get("from", 0)), skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType)

    def _footage(self):
        """The footage of the frame being drawn, at its own size and in the colours of the film."""
        rgb = self.source_px[1]
        return None if rgb is None else self.grader.tone(rgb)

    # --- mattes ---
    @functools.lru_cache(maxsize=32)
    def _print(self, name, colours, dots):
        px = self._asset(name).toarray(colorType=skia.kRGBA_8888_ColorType)
        return collage_scenes.photo_print(px.astype(np.float32) / 255, colours, dots=dots)

    @functools.lru_cache(maxsize=32)
    def _picture(self, name):
        return self._asset(name).withDefaultMipmaps()

    # --- layers that are whole scenes ---
    def _draws(self, x):
        """(the module that draws scene x, how it gets a client's picture, size of the final frame)."""
        S = scenes.of(x)
        return S, self._print if S is collage_scenes else self._picture, (self.tl["canvas"]["w"], self.tl["canvas"]["h"])

    def scene_at(self, t):
        return next((x for x in reversed(self.scenes) if x["start"] <= t < x["end"]), None)

    @functools.lru_cache(maxsize=2)
    def _last(self, ident, words):
        """The last picture of the scene before one that opens it or pushes it away."""
        x = next(x for x in self.scenes if x["id"] == ident)
        old = max((y for y in self.scenes if y["end"] <= x["start"] + 1e-3 and y is not x), key=lambda y: y["end"], default=None)
        if old is None:
            return None
        f, keep = max(0, int(round(old["end"] * self.fps)) - 1), self.source_px
        next(iter(self.plates(f, f + 1, skip=True)))
        S, image, size = self._draws(old)
        who, self.source_px = S.person(old, self.source_px, self.scale, size), keep
        return S.last_picture(old, size, self.scale, who, image, words)

    def scene(self, x, f, words=True):
        """Scene x at timeline frame f, as float RGB. The footage of that frame must have been read last."""
        t, (S, image, size) = max(f / self.fps - x["start"], 0.0), self._draws(x)
        if S is diorama:  # shot by Blender before, and kept; its words are bodies in the picture
            return S.picture(x, f - round(x["start"] * self.fps), self.fps, *self._shot(x)).astype(np.float32) / 255
        before = self._last(x["id"], words) if S.needs_before(x, t) else None
        px = S.frame(x, t, size, self.scale, S.person(x, self.source_px, self.scale, size), image, words, before, seed=f)
        return px[:self.h, :self.w].astype(np.float32) / 255

    def _shot(self, x):
        return self.w, self.h, self.p.path("work", "diorama"), {n: str(self.p.path(self.p.data["assets"][n]["file"])) for n in diorama.assets(x)}

    def needs_matte(self, seg):
        if not self.subject:
            return False
        if self.video.get("background_fx") or self.subject.get("outline"):
            return True
        a, b = seg["start"] / self.fps, (seg["start"] + T.length(seg)) / self.fps
        if any(e.get("kind") in agency_fx.ALPHA and e["start"] < b and e["end"] > a for e in self.effects):
            return True
        if any(scenes.of(x).needs_matte(x) and x["start"] < b and x["end"] > a for x in self.scenes):
            return True
        return any(x["start"] < b and x["end"] > a for x in self.back)

    def prepare(self, everything=False, say=lambda m: None):
        """Run the slow person-isolation step for the segments that need it. Cached on disk."""
        new = 0
        for s in self.tl["segments"]:
            if everything or self.needs_matte(s):
                new += self.store.ensure(s["source"], self.p.path("work", f"{s['source']}.mp4"), self.info(s["source"]), s["in"], s["out"], say)
            self._clean(s["source"])
        for x in self.scenes:
            if scenes.of(x) is diorama:
                diorama.prepare(x, self.fps, *self._shot(x), say)
        return new

    @functools.lru_cache(maxsize=8)
    def _clean(self, source):
        """[(box, restored piece)]: burned-in titles to take off this source. Made once, from the whole recording, and kept in work/."""
        out = []
        for q in self.video.get("clean", []):
            if q["source"] != source:
                continue
            path = self.p.path("work", f"clean_{source}_{jsonio.digest(q)[:12]}.npz")
            if not path.exists():
                cap = cv2.VideoCapture(str(self.p.path("work", f"{source}.mp4")))
                spans = [(s["in"], s["out"]) for s in self.tl["segments"] if s["source"] == source]
                frames = []
                for i in np.unique(np.linspace(0, sum(b - a for a, b in spans) - 1, 45).astype(int)):
                    for a, b in spans:
                        if i < b - a:
                            break
                        i -= b - a
                    cap.set(cv2.CAP_PROP_POS_FRAMES, int(a + i))
                    ok, f = cap.read()
                    if ok:
                        frames.append(f[..., ::-1])
                pic, cover = clean.restore(frames, q["box"], q.get("edge"))
                tmp = path.with_name(f".{os.getpid()}_{path.name}")
                np.savez_compressed(tmp, pic=pic, cover=cover)
                tmp.replace(path)
            d = np.load(path)
            out.append((q["box"], (d["pic"], d["cover"])))
        return out

    # --- camera ---
    def camera(self, f):
        """(source, source->frame matrix) at timeline frame f, in final-frame pixels."""
        f = min(max(int(f), 0), self.tl["duration_frames"] - 1)
        s = next(s for s in self.tl["segments"] if s["start"] <= f < s["start"] + T.length(s))
        i, c = self.info(s["source"]), self.tl["canvas"]
        return s["source"], stack.crop_matrix(s, min(f - s["start"], s["out"] - s["in"] - 1), i["width"], i["height"], c["w"], c["h"])[0]

    def view(self, f, plate=None):
        fx = stack.fx_at(self.video.get("background_fx"), f / self.fps) or {}
        return stack.View(self.camera(f), lambda t: self.camera(round(t * self.fps)), plate, 0 if "light_x" in fx else fx.get("darken", 0))

    def apply_effects(self, pic, t, above=None, alpha=None):
        """Effects that work on `pic`: all of them, or those stacked above one layer."""
        ids = [x["id"] for x in self.front]
        for e in self.effects:
            if above is None or above not in ids or ids.index(e["id"]) > ids.index(above):
                pic = effects.apply(pic, e, t, self.fps, alpha, self.ctx)
        return pic

    # --- frames ---
    def _segment(self, seg, a, b, matte, skip=False):
        """Yield (timeline frame, graded plate, alpha or None) for local frames [a, b) of a segment."""
        n, info = seg["out"] - seg["in"], self.info(seg["source"])
        w, h = info["width"], info["height"]
        a_src, b_src = min(a, n - 1), min(b, n)
        b_src = max(b_src, a_src + 1)
        frames = iter(FrameReader(self.p.path("work", f"{seg['source']}.mp4"), seg["in"] + a_src, seg["in"] + b_src, self.fps, w, h))
        if matte:
            warm = max(0, a_src - SETTLE)
            alphas = iter(self.store.read(seg["source"], seg["in"] + warm, seg["in"] + b_src, info))
            refine = Refiner(**(self.subject or {}).get("matte", {}))
            shapes = [x for x in (self.subject or {}).get("shapes", []) if x.get("source", seg["source"]) == seg["source"]]
            mk = matte_size(info)[0] / w
            for _ in range(a_src - warm):
                refine(next(alphas))
        rgb = al = None
        for i in range(a, b):
            if i < n or rgb is None:
                rgb = next(frames)
                if matte:
                    al = apply_shapes(refine(next(alphas)), shapes, seg["in"] + min(i, n - 1))
                for box, patch in self._clean(seg["source"]):
                    rgb = clean.put(rgb, patch, box, al)
            if skip and self.scene_at((seg["start"] + i + 1e-4) / self.fps):  # a scene hides the plate; it only needs the footage
                self.source_px = (seg["source"], rgb, al)
                yield seg["start"] + i, None, None
                continue
            m, s = stack.crop_matrix(seg, min(i, n - 1), w, h, self.w, self.h)
            pic = stack.sharpen(stack.warp(rgb, m, s, self.w, self.h), s)
            alpha, self.source_px = None, (seg["source"], rgb, al)
            if matte:
                mm = m.copy()
                mm[0, 0] /= mk
                mm[1, 1] /= mk
                alpha = np.clip(stack.warp(al, mm, s / mk, self.w, self.h), 0, 1)
            yield seg["start"] + i, self.grader(pic, seg["start"] + i), alpha

    def plates(self, a, b, force_matte=False, skip=False):
        for seg in self.tl["segments"]:
            s, e = max(a, seg["start"]), min(b, seg["start"] + T.length(seg))
            if s < e:
                yield from self._segment(seg, s - seg["start"], e - seg["start"], force_matte or self.needs_matte(seg), skip)

    def frames(self, a, b):
        """Finished frames [a, b) as uint8 RGB."""
        for f, plate, alpha in self.plates(a, b, skip=True):
            t = (f + 1e-4) / self.fps
            on = self.scene_at(t)
            above = [x for x in self.front if on is None or self.order.index(x["id"]) > self.order.index(on["id"])]
            view, video = self.view(f, plate), {"background_fx": stack.fx_at(self.video.get("background_fx"), t)}
            live = [e for e in self.effects if e["start"] <= t < e["end"] and e in above]
            if on and not live:
                pic = self.scene(on, f)
                if (px := self.canvas_front.draw([x for x in above if x["type"] not in effects.TYPES], t, self.ctx, view)) is not None:
                    pic = stack.over(pic, px)
                yield np.rint(np.clip(pic, 0, 1) * 255).astype(np.uint8)
                continue
            back = self.canvas_back.draw(self.back, t, self.ctx, view)
            if not live:
                front = self.canvas_front.draw([x for x in self.front if x["type"] not in effects.TYPES], t, self.ctx, view)
                yield np.rint(stack.compose(plate, alpha, back, front, video, self.subject, self.scale) * 255).astype(np.uint8)
                continue
            pic, todo = self.scene(on, f) if on else stack.compose(plate, alpha, back, None, video, self.subject, self.scale), []
            for x in [*above, None]:  # an effect changes everything stacked below it
                if x is not None and x["type"] not in effects.TYPES:
                    todo.append(x)
                    continue
                if (px := self.canvas_front.draw(todo, t, self.ctx, view)) is not None:
                    pic = stack.over(pic, px)
                todo = []
                if x is not None:
                    pic = effects.apply(pic, x, t, self.fps, alpha, self.ctx)
            yield np.rint(np.clip(pic, 0, 1) * 255).astype(np.uint8)

    def still(self, frame):
        return next(iter(self.frames(frame, frame + 1)))


def _init():
    cv2.setNumThreads(1)


def _chunk(root, tl, a, b, width, out, crf, preset):
    r = Renderer(Project(root), tl, width)
    with FrameWriter(out, r.w, r.h, r.fps, crf=crf, preset=preset, threads=2) as wr:
        for f in r.frames(a, b):
            wr.write(f)


def _moved(r, px, t, above=None):
    """A straight-alpha layer with the picture effects that apply to it."""
    if not any(e["start"] <= t < e["end"] for e in r.effects):
        return px
    f = px.astype(np.float32) / 255
    f = np.clip(r.apply_effects(np.ascontiguousarray(np.dstack([f[..., :3] * f[..., 3:], f[..., 3:]])), t, above), 0, 1)
    f[..., :3] /= np.maximum(f[..., 3:], 1e-4)
    return np.rint(np.clip(f, 0, 1) * 255).astype(np.uint8)


def _layer(root, tl, ident, out, words=None):
    """One layer to a ProRes file. Returns its (start, end) frames.

    words: for a scene, a second file for its words, so that both can be drawn in one go.
    """
    r = Renderer(Project(root), tl)
    n = tl["duration_frames"]
    if ident == "plate":
        with FrameWriter(out, r.w, r.h, r.fps, "prores422") as wr:
            for f, plate, alpha in r.plates(0, n):
                t = (f + 1e-4) / r.fps
                pic = stack.compose(plate, alpha, None, None, {"background_fx": stack.fx_at(r.video.get("background_fx"), t)}, None, r.scale)
                wr.write(np.rint(np.clip(r.apply_effects(pic, t, alpha=alpha), 0, 1) * 255).astype(np.uint8))
        return 0, n
    if ident == "subject":
        with FrameWriter(out, r.w, r.h, r.fps, "prores4444") as wr:
            for f, plate, alpha in r.plates(0, n, force_matte=True):
                px = stack.subject_rgba(plate, alpha, r.scale, r.subject.get("outline"))
                wr.write(_moved(r, px, (f + 1e-4) / r.fps))
        return 0, n
    x = T.layer(tl, ident)
    a, b = int(np.ceil(x["start"] * r.fps - 1e-3)), min(n, int(np.ceil(x["end"] * r.fps - 1e-3)))
    if scenes.of(x):
        with FrameWriter(out, r.w, r.h, r.fps, "prores422") as wr, FrameWriter(words, r.w, r.h, r.fps, "prores4444s") if words else contextlib.nullcontext() as wr2:
            for f, _, _ in r.plates(a, b, skip=True):
                clean = np.rint(r.scene(x, f, words=False) * 255).astype(np.uint8)
                wr.write(clean)
                if words:
                    wr2.write(collage.lift(np.rint(r.scene(x, f) * 255).astype(np.uint8), clean))
        return a, b
    with FrameWriter(out, r.w, r.h, r.fps, "prores4444") as wr:
        for f, plate in ((f, p) for f, p, _ in r.plates(a, b)) if x.get("adaptive") or x["type"] in agency.LIVE else ((f, None) for f in range(a, b)):
            px = r.canvas_front.draw([x], (f + 1e-4) / r.fps, r.ctx, r.view(f, plate))
            if px is None:
                wr.write(np.zeros((r.h, r.w, 4), np.uint8))
                continue
            al = px[..., 3:].astype(np.float32)
            rgb = np.where(al > 0, px[..., :3] * 255.0 / np.maximum(al, 1), 0)
            wr.write(_moved(r, np.dstack([np.minimum(np.rint(rgb), 255).astype(np.uint8), px[..., 3]]), (f + 1e-4) / r.fps, ident))
    return a, b


def _pool(cfg):
    n = cfg["render"]["workers"] or os.cpu_count() or 1
    # spawn, not fork: the model runtime and FFmpeg pipes do not survive a fork safely
    return ProcessPoolExecutor(n, mp.get_context("spawn"), initializer=_init), n


def sound(project, tl, out_dir):
    from mfs_audio import mix
    cache = {}

    def load(s):
        if s not in cache:
            cache[s] = read_audio(project.path("work", f"{s}.wav"), mix.SR)
        return cache[s]
    return mix.build(tl, load, lambda n: project.path(project.data["assets"][n]["file"]), project.config["audio"], out_dir)


def encode_sound(wav, out, limit):
    """AAC without clicks. FFmpeg's encoder now and then turns a clean mix into a spike of several dB; other settings avoid it."""
    from mfs_audio.mix import measure
    tries = []
    for n, how in enumerate((("256k", "twoloop"), ("256k", "fast"), ("320k", "twoloop"), ("192k", "fast"))):
        f = out.with_name(f"{out.stem}-{n}.m4a")
        ffmpeg("-i", wav, "-c:a", "aac", "-b:a", how[0], "-aac_coder", how[1], "-ar", 48000, f)
        tries.append((measure(f)["peak_db"], n, f))
        if tries[-1][0] <= limit:
            break
    min(tries)[2].replace(out)


def final_width(canvas, size="hd"):
    """How wide the final is: `hd` as the film's own frame, `4k` with a short side of 2160. Type and drawings are drawn anew at that size."""
    w, h = canvas["w"], canvas["h"]
    return max(w, round(w * 2160 / min(w, h) / 2) * 2) if size == "4k" else w


def render(project, tl, out, final=False, say=lambda m: None, size="hd"):
    """Render to an MP4. Returns facts about the file."""
    cfg = project.config
    rc, c = cfg["render"], tl["canvas"]
    width = final_width(c, size) if final else round(c["w"] * min(1.0, rc["preview_height"] / max(c["w"], c["h"])) / 2) * 2
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Renderer(project, tl, width).prepare(say=say)
    n = tl["duration_frames"]
    with tempfile.TemporaryDirectory(dir=project.path("work"), prefix="render-") as d:
        d = Path(d)
        say("mixing sound")
        audio = sound(project, tl, d / "audio")
        pool, workers = _pool(cfg)
        k = max(1, min(workers * 2, n // 15))
        edges = [round(i * n / k) for i in range(k + 1)]
        say(f"rendering {n} frames at {width} px wide")
        crf, preset = (rc["final_4k_crf"] if width > c["w"] else rc["final_crf"], rc["final_preset"]) if final else (rc["preview_crf"], rc["preview_preset"])
        with pool:
            jobs = [pool.submit(_chunk, project.root, tl, a, b, width, d / f"{i:04d}.mp4", crf, preset) for i, (a, b) in enumerate(zip(edges, edges[1:]))]
            for j in jobs:
                j.result()
        (d / "list.txt").write_text("".join(f"file '{i:04d}.mp4'\n" for i in range(k)))
        tmp = out.with_name("." + out.name)
        encode_sound(d / "audio" / "mix.wav", d / "mix.m4a", max(audio["peak_db"], cfg["audio"]["true_peak_db"]) + 0.5)
        ffmpeg("-f", "concat", "-safe", 0, "-i", d / "list.txt", "-i", d / "mix.m4a", "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", tmp)
        tmp.replace(out)
        if final:
            stems = project.path("package", "audio")
            shutil.rmtree(stems, ignore_errors=True)
            shutil.move(d / "audio", stems)
    info = probe(out)
    if info["frames"] != n:
        raise StudioError(f"Render has {info['frames']} frames, expected {n}")
    return {"file": str(out), "width": info["width"], "height": info["height"], "frames": n, "audio": audio}


def export_package(project, tl, say=lambda m: None):
    """Write every layer as its own ProRes file, plus an XML timeline that stacks them."""
    from mfs_timeline import xmeml
    folder = project.path("package", "layers")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    r = Renderer(project, tl)
    say("isolating the person for the whole video")
    if r.subject:
        r.prepare(everything=True, say=say)
    order = [("plate", "plate")]
    for x in tl["layers"][1:]:
        if x.get("enabled", True) and x["type"] not in effects.TYPES:  # effects are already in the layers they change
            if scenes.of(x):  # its words are a layer of their own
                order += [(x["id"], x["id"]), *([(f"{x['id']} words", None)] if x["words"] and scenes.of(x) is not diorama else [])]
            else:
                order.append(("subject", "subject") if x["type"] == "subject" else (x["id"], x["id"]))
    pool, _ = _pool(project.config)
    say(f"writing {len(order)} layers")
    clips = []
    with pool:
        jobs = []
        files = [folder / f"{i:02d}_{''.join(ch if ch.isalnum() else '_' for ch in label)}.mov" for i, (label, _) in enumerate(order)]
        for i, ((label, ident), f) in enumerate(zip(order, files)):
            if ident is None:  # written together with the scene below it
                jobs.append((label, f, jobs[-1][2]))
                continue
            words = files[i + 1] if i + 1 < len(order) and order[i + 1][1] is None else None
            jobs.append((label, f, pool.submit(_layer, project.root, tl, ident, f, words)))
        for label, f, j in jobs:
            a, b = j.result()
            clips.append((label, f"layers/{f.name}", a, b))
    xml = project.path("package", "timeline.xml")
    xmeml.export(project.data["name"], tl["canvas"], tl["duration_frames"], clips, [(n, f"audio/{n}.wav") for n in ("voice", "music", "sfx")], xml)
    jsonio.save(project.path("package", "timeline.json"), tl)
    return {"layers": clips, "xml": str(xml)}


def contact_sheet(project, tl, out, count=12, width=360):
    r = Renderer(project, tl, width)
    r.prepare()
    n = tl["duration_frames"]
    pics = []
    for i in range(count):
        f = min(n - 1, int((i + 0.5) * n / count))
        img = r.still(f).copy()
        cv2.putText(img, f"{f / r.fps:.1f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(img, f"{f / r.fps:.1f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        pics.append(img)
    cols = 6 if r.h > r.w else 4
    pics += [np.zeros_like(pics[0])] * (-len(pics) % cols)
    sheet = np.vstack([np.hstack(pics[i:i + cols]) for i in range(0, len(pics), cols)])
    cv2.imwrite(str(out), sheet[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
