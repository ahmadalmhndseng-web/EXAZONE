"""One small file that holds a project, so that work goes on in another session or on another machine.

It carries the footage as it came, the timeline with its history, the analysis, the cut-outs and the decisions.
What can be made again (working copies, renders, layers, preview videos) stays out.
"""
import os
import shutil
import stat
import zipfile
from pathlib import Path

from mfs_core import jsonio
from mfs_core.errors import StudioError

from .project import Project

FILES = ("project.json", "timeline.json", "approvals.json", "social.json", "sources/*", "assets/*", "analysis/*", "work/history/*", "work/mattes/*",
         "review/round-*/*.json", "review/round-*/*.jpg", "review/round-*/*.html",
         *(f"screen/film/{q}" for q in ("*.js", "*.json", "*.txt", "*.jpg", "*.png", "*.ttf", "*.otf", "clip.mp4", ".work/prep.json", ".work/voice.wav", ".work/raw/*", ".work/who/*")),
         *(f"{d}/{q}" for d in ("reel", "clippings", "depth", "room", "neon", "glass", "rope", "door", "oldbook", "pageburst") for q in ("*.js", "*.json", "*.txt", "music.*", "photos/*", "img/*", "voice/*", "sounds/*")))
FOLDERS = ("sources", "assets", "work", "analysis", "renders", "review")


def pack(project, out):
    """Write the project to one file. Returns its path."""
    out = Path(out).resolve()
    if out.exists():
        raise StudioError(f"{out} already exists")
    project.verify_sources()
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for f in sorted({f for g in FILES for f in project.root.glob(g) if f.is_file()}):
                z.write(f, f.relative_to(project.root).as_posix())
        part.replace(out)
    finally:
        part.unlink(missing_ok=True)
    return out


def unpack(file, root, working_copy):
    """Open a saved project in a new folder. `working_copy(project, source id)` makes what the file leaves out."""
    root = Path(root).resolve()
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise StudioError(f"{root} already exists and is not empty")
    if not Path(file).is_file():
        raise StudioError(f"File not found: {file}")
    if not zipfile.is_zipfile(file):
        raise StudioError(f"{file} is not a saved project")
    new = not root.exists()
    with zipfile.ZipFile(file) as z:
        names = z.namelist()
        if "project.json" not in names or not all(any(Path(n).match(g) and n.count("/") == g.count("/") for g in FILES) and ".." not in Path(n).parts for n in names):
            raise StudioError(f"{file} is not a saved project")
        try:
            z.extractall(root)
            for d in FOLDERS:
                (root / d).mkdir(exist_ok=True)
            p = Project(root)
            if p.data.get("format") != "motionforge-studio/1":
                raise StudioError(f"{file} was not saved by this studio")
            for s in [*p.data["sources"], *p.data["assets"].values()]:
                f = p.path(s["file"])
                if not f.is_file() or jsonio.file_sha256(f) != s["sha256"]:
                    raise StudioError(f"The saved file is damaged: {s['file']}")
                os.chmod(f, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            for s in p.data["sources"]:
                working_copy(p, s["id"])
        except BaseException:  # leave nothing half open
            for f in root.iterdir() if root.exists() else ():
                shutil.rmtree(f) if f.is_dir() else f.unlink()
            if new and root.exists():
                root.rmdir()
            raise
    return p
