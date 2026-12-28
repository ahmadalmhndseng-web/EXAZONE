"""Shared set-up for the end-to-end tests: one short, analysed project that tests copy."""
import shutil
import subprocess

import media as M
import numpy as np
from mfs_core import pipeline
from mfs_core.media import ffmpeg
from mfs_project.project import Project

TEXT = "السر الأول هو المحتوى القوي. السر الثاني هو التصوير."


def base_project():
    """Real person (CC BY sample footage) with a separate synthetic voice. Analysed once, kept in the cache."""
    root = M.CACHE / "e2e-base"
    if (root / "analysis" / "s1.json").exists():
        return root
    shutil.rmtree(root, ignore_errors=True)
    wav, _ = M.voice("e2e", TEXT, "ar-IQ-BasselNeural")
    clip = M.CACHE / "e2e-talk.mp4"
    ffmpeg("-ss", 20, "-i", M.footage("head-pose-face-detection-male.mp4"), "-i", wav, "-t", 5.5, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", 14, "-c:a", "aac", clip)
    p = Project.create(root, "e2e")
    p.add_source(clip)
    pipeline.analyze(p)
    return root


def fresh(tmp_path, **brief):
    shutil.copytree(base_project(), tmp_path / "p")
    p = Project(tmp_path / "p")
    p.data["brief"] = brief
    p.save()
    return p


def keep_mattes(p):
    """Share finished mattes with the next test; they depend only on the footage."""
    for kind in ("mattes", "mattes-fine"):
        dst = base_project() / "work" / kind
        dst.mkdir(exist_ok=True)
        for f in [*p.path("work", kind).glob("s1_*.mkv"), *p.path("work", kind).glob("room_s1.npz")]:
            if not (dst / f.name).exists():
                tmp = dst / f".{p.root.parent.name}-{f.name}"
                shutil.copyfile(f, tmp)
                tmp.replace(dst / f.name)


def rgba(path, f, w, h):
    """Frame f of an exported layer as float RGBA."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{f}),scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgba",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 4).astype(np.float32) / 255
