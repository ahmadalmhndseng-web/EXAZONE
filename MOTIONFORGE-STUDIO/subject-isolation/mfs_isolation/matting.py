"""Person matting with RobustVideoMatting, and an on-disk cache of the results.

A matte covers a whole source frame. Changing the crop, the text or the grade therefore never needs
the slow model again; only showing new parts of the footage does.
"""
import os
import re
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from mfs_core import models
from mfs_core.media import FrameReader, FrameWriter

from . import room

WARMUP = 6  # frames the recurrent model needs to settle


def matte_size(info, limit=2_100_000):
    """Mattes of 4K footage are made at about 1080p; edges gain nothing above that and it takes four times as long."""
    w, h = info["width"], info["height"]
    k = min(1.0, (limit / (w * h)) ** 0.5)
    return round(w * k / 2) * 2, round(h * k / 2) * 2


FACE = 92  # a face narrower than this in the model's working picture gets a loose edge around the hair


def working_side(info, base=512, limit=1280):
    """Long side the model works at: more for a small person in a big frame, whose edge is lost at the usual size."""
    long = max(info["width"], info["height"])
    want = FACE / info["face"] * long if info.get("face") else base
    return int(min(long, max(base, min(want, limit))))


class Matter:
    def __init__(self, model="rvm_mobilenetv3", long_side=512, threads=0):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads or os.cpu_count() or 1
        self.net = ort.InferenceSession(str(models.get(model)), so, providers=["CPUExecutionProvider"])
        self.long_side = long_side
        self.reset()

    def reset(self):
        self.state = [np.zeros((1, 1, 1, 1), np.float32)] * 4

    def __call__(self, rgb):
        """HxWx3 uint8 -> HxW uint8 alpha. Call in frame order; the model carries memory between frames."""
        x = rgb.astype(np.float32).transpose(2, 0, 1)[None] / 255
        ratio = np.array([min(1.0, self.long_side / max(rgb.shape[:2]))], np.float32)
        r = self.state
        _, a, *self.state = self.net.run(None, {"src": x, "r1i": r[0], "r2i": r[1], "r3i": r[2], "r4i": r[3],
                                                "downsample_ratio": ratio})
        return np.rint(a[0, 0] * 255).astype(np.uint8)


class MatteStore:
    """Mattes on disk as lossless grey video, one file per frame range: <source>_<start>_<end>.mkv"""

    def __init__(self, folder, cfg):
        self.folder, self.cfg = folder, cfg
        folder.mkdir(parents=True, exist_ok=True)

    def ranges(self, source):
        out = []
        for p in self.folder.glob(f"{source}_*.mkv"):
            if m := re.fullmatch(rf"{re.escape(source)}_(\d+)_(\d+)\.mkv", p.name):
                out.append((int(m[1]), int(m[2]), p))
        return sorted(out)

    def find(self, source, a, b):
        """(file, offset of frame a inside it) or None."""
        for s, e, p in self.ranges(source):
            if s <= a and b <= e:
                return p, a - s
        return None

    def ensure(self, source, video, info, a, b, say=lambda m: None):
        """Make sure frames [a, b) are matted. Returns the number of frames newly computed."""
        if self.find(source, a, b):
            return 0
        w, h, fps = info["width"], info["height"], info["fps"]
        mw, mh = matte_size(info)
        first = max(0, a - WARMUP)
        matter = Matter(self.cfg["model"], working_side(info, self.cfg["working_long_side"]) * max(mw, mh) // max(w, h), self.cfg["threads"])
        out = self.folder / f"{source}_{a}_{b}.mkv"
        tmp = out.with_name("." + out.name)
        say(f"{source}: isolating the person, frames {a}-{b}")
        with FrameWriter(tmp, mw, mh, fps, "gray") as wr:
            for i, frame in enumerate(FrameReader(video, first, b, fps, w, h), first):
                m = matter(frame if (mw, mh) == (w, h) else cv2.resize(frame, (mw, mh), interpolation=cv2.INTER_AREA))
                if i >= a:
                    wr.write(m)
        tmp.replace(out)
        return b - a

    def read(self, source, a, b, info):
        hit = self.find(source, a, b)
        if not hit:
            raise KeyError(f"No matte for {source} frames {a}-{b}")
        p, off = hit
        return FrameReader(p, off, off + b - a, info["fps"], *matte_size(info), gray=True)


class FineStore(MatteStore):
    """Mattes for a person who leaves their room and stands on a new, light background, where every trace of the old one shows.

    A stronger model looks at the person alone, at the full size of the footage, and the edge is then checked against the empty room
    (see room.py). About four times as slow as the usual mattes, which are made first: they say where the person is."""

    MODEL, WARM, LIMIT = "rvm_resnet50", 10, 1100

    def __init__(self, folder, cfg):
        super().__init__(folder.with_name(folder.name + "-fine"), cfg)
        self.coarse = MatteStore(folder, cfg)

    def _room(self, source, video, info, say):
        path = self.folder / f"room_{source}.npz"
        if not path.exists():
            say(f"{source}: looking for the empty room behind the person")
            size = matte_size(info)
            total = int(info.get("frames") or info["duration"] * info["fps"]) - 1
            cap, frames, mattes = cv2.VideoCapture(str(video)), [], []
            matter = Matter(self.cfg["model"], working_side(info, self.cfg["working_long_side"]) * max(size) // max(info["width"], info["height"]), self.cfg["threads"])
            for f in np.unique(np.linspace(0, max(0, total - 1), room.SAMPLES).astype(int)):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
                ok, x = cap.read()
                if ok:
                    x = cv2.resize(x[..., ::-1], size, interpolation=cv2.INTER_AREA)
                    matter.reset()
                    matter(x)
                    frames.append(x)
                    mattes.append(matter(x))
            cap.release()
            got = room.empty(frames, mattes) if frames else None
            tmp = path.with_name(f".{os.getpid()}_{path.name}")
            np.savez_compressed(tmp, **({"pic": got[0], "sure": got[1]} if got else {}))
            tmp.replace(path)
        d = np.load(path)
        return (d["pic"], d["sure"]) if "pic" in d else None

    def ensure(self, source, video, info, a, b, say=lambda m: None):
        if self.find(source, a, b):
            return 0
        self.coarse.ensure(source, video, info, a, b, say)
        w, h, fps, (mw, mh) = info["width"], info["height"], info["fps"], matte_size(info)
        behind, seen = self._room(source, video, info, say), np.zeros((mh, mw), np.uint8)
        for m in self.coarse.read(source, a, b, info):
            seen = np.maximum(seen, m)
        ys, xs = np.where(seen > 25)
        if not len(ys):
            ys, xs = np.array([0, mh - 1]), np.array([0, mw - 1])
        pad = round(0.05 * max(np.ptp(xs), np.ptp(ys))) + 16
        x0, y0 = max(0, xs.min() - pad) // 2 * 2, max(0, ys.min() - pad) // 2 * 2
        x1, y1 = min(mw, xs.max() + pad), min(mh, ys.max() + pad)
        side = min(max(x1 - x0, y1 - y0), self.LIMIT)
        say(f"{source}: cutting the person out cleanly, frames {a}-{b}")
        n = min(4, os.cpu_count() or 1, max(1, (b - a) // 20))
        cuts = [a + (b - a) * i // n for i in range(n + 1)]
        models.get(self.MODEL)

        def part(i):
            out, first = [], max(0, cuts[i] - self.WARM)
            matter = Matter(self.MODEL, side, max(1, (os.cpu_count() or 1) // n))
            for f, x in enumerate(FrameReader(video, first, cuts[i + 1], fps, w, h), first):
                x = np.ascontiguousarray((x if (mw, mh) == (w, h) else cv2.resize(x, (mw, mh), interpolation=cv2.INTER_AREA))[y0:y1, x0:x1])
                m = matter(x)
                if f >= cuts[i]:
                    out.append(room.clean(x, m, (behind[0][y0:y1, x0:x1], behind[1][y0:y1, x0:x1]), mh) if behind else m)
            return out
        out = self.folder / f"{source}_{a}_{b}.mkv"
        tmp = out.with_name("." + out.name)
        with ThreadPoolExecutor(n) as pool, FrameWriter(tmp, mw, mh, fps, "gray") as wr:
            for m in room.tidy(sum(pool.map(part, range(n)), []), mh):
                whole = np.zeros((mh, mw), np.uint8)
                whole[y0:y1, x0:x1] = m
                wr.write(whole)
        tmp.replace(out)
        return b - a
