"""Shared helpers for NEXAD Motion Intelligence (Module 47).

Only the Python standard library, numpy and the ffmpeg/ffprobe binaries are
required. OpenCV (cv2) and Pillow are optional and detected at runtime.

Conventions used by every script:
  * Times are seconds (float) taken from the source's own presentation
    timestamps; frame indices are 0-based decode-order ordinals in
    presentation order ("source frame index").
  * Every numeric value written to JSON carries an `evidence` label:
      "measured"  - computed directly from pixels/samples
      "estimated" - derived from a model fit or heuristic classification
  * Source videos are opened read-only and never modified.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

MODULE_VERSION = "47.1.0"

try:  # optional
    import cv2  # type: ignore

    HAVE_CV2 = True
except Exception:  # pragma: no cover
    cv2 = None
    HAVE_CV2 = False

try:  # optional
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    HAVE_PIL = True
except Exception:  # pragma: no cover
    HAVE_PIL = False


# ---------------------------------------------------------------- utilities
def die(msg: str, code: int = 2) -> None:
    print(f"[nexad] ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def log(msg: str) -> None:
    print(f"[nexad] {msg}", file=sys.stderr)


def require_binaries() -> None:
    missing = [b for b in ("ffmpeg", "ffprobe") if shutil.which(b) is None]
    if missing:
        die(
            "missing " + ", ".join(missing) + ". Install FFmpeg: "
            "Ubuntu/Debian `sudo apt-get install -y ffmpeg`, macOS `brew install ffmpeg`, "
            "Windows `winget install Gyan.FFmpeg`."
        )


def run(cmd: list[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None,
                         stderr=subprocess.PIPE if capture else None)
    if check and res.returncode != 0:
        err = res.stderr.decode("utf-8", "replace")[-2000:] if res.stderr else ""
        die(f"command failed ({res.returncode}): {' '.join(cmd[:6])} ...\n{err}")
    return res


def tc(t: float | None, fps: float | None = None) -> str:
    """Format seconds as HH:MM:SS.mmm (and +frame if fps given)."""
    if t is None or (isinstance(t, float) and math.isnan(t)):
        return "--"
    sign = "-" if t < 0 else ""
    t = abs(t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t - h * 3600 - m * 60
    out = f"{sign}{h:02d}:{m:02d}:{s:06.3f}"
    return out


def sha256_file(path: str | Path, limit_bytes: int | None = None) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        read = 0
        while True:
            chunk = fh.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
            read += len(chunk)
            if limit_bytes and read >= limit_bytes:
                break
    return h.hexdigest()


def write_json(path: str | Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, default=_json_default)


def read_json(path: str | Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        v = float(o)
        return None if math.isnan(v) or math.isinf(v) else v
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def rnd(x, n=4):
    if x is None:
        return None
    try:
        xf = float(x)
    except Exception:
        return x
    if math.isnan(xf) or math.isinf(xf):
        return None
    return round(xf, n)


def default_workdir(video: str | Path) -> Path:
    v = Path(video)
    return Path("analysis") / v.stem


# ---------------------------------------------------------------- probing
def ffprobe_json(path: str | Path) -> dict:
    res = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
               "-show_streams", str(path)])
    return json.loads(res.stdout.decode("utf-8", "replace"))


def parse_rate(r: str | None) -> float | None:
    if not r or r in ("0/0", "N/A"):
        return None
    try:
        f = Fraction(r)
        return float(f) if f > 0 else None
    except Exception:
        return None


def frame_timestamps(path: str | Path, stream: int = 0) -> np.ndarray:
    """Presentation timestamps of every video frame (sorted).

    Uses packet pts (no decode) - fast and exact for normal files. Falls back
    to decoded frame timestamps if packets have no pts.
    """
    res = run(["ffprobe", "-v", "error", "-select_streams", f"v:{stream}",
               "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", str(path)])
    ts = []
    for line in res.stdout.decode().splitlines():
        part = line.split(",")[0].strip()
        if part and part != "N/A":
            try:
                ts.append(float(part))
            except ValueError:
                pass
    if len(ts) < 2:
        res = run(["ffprobe", "-v", "error", "-select_streams", f"v:{stream}",
                   "-show_entries", "frame=best_effort_timestamp_time", "-of", "csv=p=0",
                   str(path)])
        ts = [float(x) for x in res.stdout.decode().split() if x not in ("", "N/A")]
    arr = np.array(sorted(ts), dtype=np.float64)
    return arr


def analysis_size(width: int, height: int, target_w: int) -> tuple[int, int]:
    w = min(target_w, width)
    h = int(round(height * w / width / 2.0)) * 2
    return int(w) // 2 * 2, max(2, h)


def iter_frames(path: str | Path, width: int, height: int, pix: str = "gray",
                start: float | None = None, duration: float | None = None):
    """Yield decoded frames (numpy uint8) at the given analysis size.

    One output frame per source frame (`-fps_mode passthrough`) so the n-th
    yielded frame corresponds to source frame ordinal (offset + n).
    """
    ch = {"gray": 1, "rgb24": 3}[pix]
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start is not None and start > 0:
        cmd += ["-ss", f"{start:.6f}"]
    cmd += ["-i", str(path)]
    if duration is not None:
        cmd += ["-t", f"{duration:.6f}"]
    cmd += ["-map", "0:v:0", "-an", "-sn", "-fps_mode", "passthrough",
            "-vf", f"scale={width}:{height}:flags=area,format={pix}",
            "-f", "rawvideo", "-pix_fmt", pix, "pipe:1"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = width * height * ch
    try:
        while True:
            buf = proc.stdout.read(size)
            if not buf or len(buf) < size:
                break
            arr = np.frombuffer(buf, dtype=np.uint8)
            yield arr.reshape((height, width)) if ch == 1 else arr.reshape((height, width, ch))
    finally:
        proc.stdout.close()
        proc.wait()


def load_probe(workdir: Path) -> dict:
    p = workdir / "probe.json"
    if not p.exists():
        die(f"{p} not found - run video_probe.py first")
    return read_json(p)


def time_to_index(times: np.ndarray, t: float) -> int:
    i = int(np.searchsorted(times, t - 1e-6))
    return max(0, min(len(times) - 1, i))


# ---------------------------------------------------------------- signal
def smooth(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1 or len(x) < 3:
        return x.astype(float)
    k = min(k, len(x))
    ker = np.ones(k) / k
    pad = k // 2
    xp = np.pad(x.astype(float), (pad, k - 1 - pad), mode="edge")
    return np.convolve(xp, ker, mode="valid")


def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Return [start, end] inclusive index pairs of True runs."""
    out = []
    i = 0
    n = len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def merge_runs(rs: list[tuple[int, int]], gap: int) -> list[tuple[int, int]]:
    if not rs:
        return []
    out = [list(rs[0])]
    for a, b in rs[1:]:
        if a - out[-1][1] - 1 <= gap:
            out[-1][1] = b
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def mad(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    if len(x) == 0:
        return 0.0
    return float(np.median(np.abs(x - np.median(x))))


def confidence_label(score: float) -> str:
    if score >= 0.75:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"
