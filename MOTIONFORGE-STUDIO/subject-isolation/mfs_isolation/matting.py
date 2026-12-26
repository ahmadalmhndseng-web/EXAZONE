"""Person matting with RobustVideoMatting, and an on-disk cache of the results.

A matte covers a whole source frame. Changing the crop, the text or the grade therefore never needs
the slow model again; only showing new parts of the footage does.
"""
import os
import re

import cv2
import numpy as np

from mfs_core import models
from mfs_core.media import FrameReader, FrameWriter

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
