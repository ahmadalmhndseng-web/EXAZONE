"""Finds the speaker in every frame with MotionForge Studio's cut-out, in place of the Mac-only engine/person.swift:
person.py <folder with jpg frames> <output folder>   -> one grey mask for each frame, and faces.json

About a third of a second for each frame. MONTAGE_FINE=1 also compares with the empty room behind the speaker: four times as slow,
for footage where a trace of the old background stays."""
import json
import os
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

from mfs_core.media import FrameWriter
from mfs_footage.visual import FaceDetector
from mfs_isolation.matting import FineStore, Matter

FPS, SIDE, WARM = 25, 640, 8


def read(f):
    return np.ascontiguousarray(cv2.imread(str(f))[..., ::-1])


def quick(files):
    matter = Matter("rvm_resnet50", SIDE)
    for f in reversed(files[1:WARM + 1]):  # the model needs a few frames to settle: the first ones, backwards
        matter(read(f))
    for f in files:
        yield matter(read(f))


def fine(files, info):
    with tempfile.TemporaryDirectory() as tmp:
        film = Path(tmp) / "film.mkv"
        with FrameWriter(film, info["width"], info["height"], FPS) as wr:
            for f in files:
                wr.write(read(f))
        store = FineStore(Path(tmp) / "mattes", {"model": "rvm_mobilenetv3", "working_long_side": 512, "threads": 0})
        store.ensure("p", film, info, 0, len(files))
        yield from store.read("p", 0, len(files), info)


def main(src, out):
    files, out = sorted(Path(src).glob("*.jpg")), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    h, w = read(files[0]).shape[:2]
    find, meta = FaceDetector(), []
    for f in files:
        box = max(find.detect(read(f)), key=lambda b: b[2], default=None)
        meta.append({"f": f.name, **({"face": box[:4]} if box else {})})
    info = {"width": w, "height": h, "fps": FPS, "frames": len(files), "duration": len(files) / FPS}
    if faces := sorted(m["face"][2] for m in meta if "face" in m):
        info["face"] = faces[len(faces) // 2]
    for f, m in zip(files, fine(files, info) if os.environ.get("MONTAGE_FINE") else quick(files)):
        cv2.imwrite(str(out / f"{f.stem}.png"), m if m.shape[:2] == (h, w) else cv2.resize(m, (w, h)))
    (out / "faces.json").write_text(json.dumps(meta))


if __name__ == "__main__":
    main(*sys.argv[1:3])
