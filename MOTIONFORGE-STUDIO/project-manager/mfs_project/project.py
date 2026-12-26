"""Project folders, the read-only source vault and the project state machine."""
import os
import re
import shutil
import stat
import time
from pathlib import Path

from mfs_core import config, jsonio
from mfs_core.errors import SourceTampered, StudioError

STATES = {
    "created": {"analyzed"},
    "analyzed": {"analyzed", "edited"},
    "edited": {"analyzed", "edited", "in_review"},
    "in_review": {"analyzed", "edited", "in_review", "approved", "changes_requested"},
    "changes_requested": {"analyzed", "edited", "in_review"},
    "approved": {"analyzed", "edited", "in_review", "changes_requested", "exported"},
    "exported": {"analyzed", "edited", "in_review", "exported"},
}
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mts"}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Project:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if not (self.root / "project.json").is_file():
            raise StudioError(f"No MotionForge Studio project at {self.root}")
        self.data = jsonio.load(self.root / "project.json")

    @classmethod
    def create(cls, root, name=None, brief=None, settings=None):
        root = Path(root).resolve()
        if root.exists() and any(root.iterdir()):
            raise StudioError(f"{root} already exists and is not empty")
        for d in ("sources", "assets", "work", "analysis", "renders", "review"):
            (root / d).mkdir(parents=True, exist_ok=True)
        jsonio.save(root / "project.json", {
            "format": "motionforge-studio/1", "name": name or root.name, "created": now(), "state": "created",
            "settings": settings or {}, "brief": brief or {}, "sources": [], "assets": {}, "log": []})
        return cls(root)

    # persistence
    def save(self):
        jsonio.save(self.root / "project.json", self.data)

    def path(self, *parts):
        """A path inside the project. Refuses to leave the project folder."""
        p = self.root.joinpath(*parts).resolve()
        if p != self.root and self.root not in p.parents:
            raise StudioError(f"Path escapes the project: {p}")
        return p

    @property
    def config(self):
        return config.load(self.data["settings"])

    @property
    def fps(self):
        return self.config["project"]["fps"]

    @property
    def state(self):
        return self.data["state"]

    def advance(self, state, note=""):
        if state not in STATES[self.state]:
            raise StudioError(f"Project is '{self.state}'; it cannot become '{state}' from there")
        self.data["state"] = state
        self.data["log"].append({"at": now(), "state": state, "note": note})
        self.save()

    # source vault
    def _vault(self, src, folder, ident):
        src = Path(src).resolve()
        if not src.is_file():
            raise StudioError(f"File not found: {src}")
        clean = re.sub(r"[^\w.-]+", "_", src.name)
        dst = self.path(folder, f"{ident}__{clean}")
        sha = jsonio.file_sha256(src)
        shutil.copyfile(src, dst)
        if jsonio.file_sha256(dst) != sha:
            dst.unlink()
            raise StudioError(f"Copy of {src} does not match the original")
        os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        return {"file": f"{folder}/{dst.name}", "original": str(src), "sha256": sha}

    def add_source(self, src):
        if Path(src).suffix.lower() not in VIDEO:
            raise StudioError(f"Not a supported video file: {src}")
        ident = f"s{len(self.data['sources']) + 1}"
        self.data["sources"].append({"id": ident, **self._vault(src, "sources", ident)})
        self.save()
        return ident

    def add_asset(self, role, src):
        """role: music, logo, or any name used by an image layer."""
        self.data["assets"][role] = self._vault(src, "assets", role)
        self.save()

    def source(self, ident):
        for s in self.data["sources"]:
            if s["id"] == ident:
                return s
        raise StudioError(f"Unknown source '{ident}'")

    def verify_sources(self):
        """Raise if a vault copy, or an original that still exists, is not what was imported."""
        report = []
        for s in [*self.data["sources"], *self.data["assets"].values()]:
            if jsonio.file_sha256(self.path(s["file"])) != s["sha256"]:
                raise SourceTampered(f"Vault copy changed: {s['file']}")
            orig = Path(s["original"])
            same = jsonio.file_sha256(orig) == s["sha256"] if orig.is_file() else None
            if same is False:
                raise SourceTampered(f"Original footage changed since import: {orig}")
            report.append({"file": s["file"], "original": "unchanged" if same else "no longer at its old path"})
        return report
