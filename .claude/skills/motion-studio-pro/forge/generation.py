"""Image and video generation for projects, behind a cost gate.

Two kinds of generator:
  local-procedural   free, runs here: seeded numpy recipes written to PNG / MP4 (original, no model, no samples).
  agent-side paid    Claude's connectors (ElevenLabs image/video). Python never calls them. Claude calls the connector
                     once (generations_count 1, never a retry) only after the user approved the cost in their own
                     words, then registers the file here.

Lifecycle of a generated_asset record (data/assets/<id>.json):
  plan -> [approve --said "<user's words>"   paid only] -> run (local) | register <file> (agent-side) -> generated
  any time before generated: reject --reason
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

RECIPES = {
    "gradient": {"kind": "image", "params": {"colors": ["#0b1220", "#1e40af"], "angle": 90},
                 "about": "linear gradient between colours; angle in degrees (90 = top to bottom)"},
    "bokeh": {"kind": "image", "params": {"bg": "#0b1220", "colors": ["#f59e0b", "#38bdf8"], "count": 24, "seed": 7, "blur": 0.06},
              "about": "soft out-of-focus light discs on a background"},
    "grain": {"kind": "image", "params": {"strength": 0.08, "seed": 7},
              "about": "film-grain tile on mid grey (overlay it with blend mode)"},
    "bokeh-drift": {"kind": "video", "params": {"bg": "#0b1220", "colors": ["#f59e0b", "#38bdf8"], "count": 18, "seed": 7,
                                                "blur": 0.06, "duration_s": 4.0, "fps": 30, "drift": 0.04},
                    "about": "bokeh discs drifting on closed loops: the last frame meets the first (seamless loop)"},
}


def _rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def params_for(name: str, given: dict) -> dict:
    if name not in RECIPES:
        raise KeyError(f"unknown recipe {name!r}; known: {', '.join(RECIPES)}")
    p = dict(RECIPES[name]["params"])
    unknown = set(given) - set(p)
    if unknown:
        raise KeyError(f"{name} has no parameter(s) {sorted(unknown)}")
    p.update(given)
    return p


def _grid(w: int, h: int):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / w, y / h


def gradient(w: int, h: int, p: dict) -> np.ndarray:
    x, y = _grid(w, h)
    a = np.deg2rad(p["angle"])
    t = x * np.cos(a) * (w / max(w, h)) + y * np.sin(a) * (h / max(w, h))
    t = (t - t.min()) / max(1e-6, t.max() - t.min())
    cols = [_rgb(c) for c in p["colors"]]
    seg = t * (len(cols) - 1)
    i = np.minimum(seg.astype(int), len(cols) - 2)
    f = (seg - i)[..., None]
    lo = np.stack(cols)[i]; hi = np.stack(cols)[i + 1]
    dither = np.random.default_rng(0).uniform(-0.5, 0.5, (h, w, 1)).astype(np.float32) / 255   # no 8-bit banding
    return lo * (1 - f) + hi * f + dither


def _discs(w, h, p, rng):
    n = int(p["count"])
    return {"cx": rng.random(n), "cy": rng.random(n), "r": 0.03 + rng.random(n) * 0.09, "a": 0.25 + rng.random(n) * 0.5,
            "c": rng.integers(0, len(p["colors"]), n), "ph": rng.random(n) * 2 * np.pi}


def _bokeh_frame(w, h, p, d, dx=None, dy=None) -> np.ndarray:
    img = np.broadcast_to(_rgb(p["bg"]), (h, w, 3)).copy()
    cols = [_rgb(c) for c in p["colors"]]
    soft = max(1e-3, float(p["blur"]))
    for k in range(len(d["r"])):
        # units of frame width on both axes, so discs stay round on tall frames
        cx = d["cx"][k] + (0 if dx is None else dx[k]); cy = (d["cy"][k] + (0 if dy is None else dy[k])) * (h / w)
        r = d["r"][k]; reach = r * (1 + soft * 2)
        x0, x1 = max(0, int((cx - reach) * w)), min(w, int((cx + reach) * w) + 2)
        y0, y1 = max(0, int((cy - reach) * w)), min(h, int((cy + reach) * w) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) / w      # only the disc's box is computed
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((r - dist) / (soft * r * 4) + 0.5, 0, 1) * d["a"][k]
        box = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = box + (1 - box) * (m[..., None] * cols[d["c"][k]])   # screen blend: light adds up
    return np.clip(img, 0, 1)


def bokeh(w, h, p) -> np.ndarray:
    return _bokeh_frame(w, h, p, _discs(w, h, p, np.random.default_rng(int(p["seed"]))))


def grain(w, h, p) -> np.ndarray:
    rng = np.random.default_rng(int(p["seed"]))
    n = rng.normal(0, float(p["strength"]), (h, w, 1)).astype(np.float32)
    return np.clip(0.5 + np.repeat(n, 3, axis=2), 0, 1)


def bokeh_drift_frames(w, h, p):
    rng = np.random.default_rng(int(p["seed"]))
    d = _discs(w, h, p, rng)
    n = max(2, int(round(p["duration_s"] * p["fps"])))
    for i in range(n):
        th = 2 * np.pi * i / n                               # one full turn over the clip: frame n == frame 0
        yield _bokeh_frame(w, h, p, d, p["drift"] * np.cos(th + d["ph"]), p["drift"] * np.sin(th + d["ph"]))


def _ffmpeg_write(frames, w, h, out: Path, fps: float | None = None, scale_to: tuple | None = None) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}"]
    vf = ["-vf", f"scale={scale_to[0]}:{scale_to[1]}:flags=bicubic"] if scale_to else []
    if fps:
        cmd += ["-r", str(fps), "-i", "-", *vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(out)]
    else:
        cmd += ["-i", "-", "-frames:v", "1", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f in frames:
        pr.stdin.write((np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    pr.stdin.close()
    err = pr.stderr.read().decode(errors="replace")
    if pr.wait():
        raise RuntimeError(f"ffmpeg failed: {err[-300:]}")


def render(name: str, params: dict, w: int, h: int, out: Path) -> dict:
    """Make the asset. Returns output facts (width, height, duration_s)."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is needed")
    p = params_for(name, params)
    if name == "bokeh-drift":
        sw, sh = (w // 2) // 2 * 2, (h // 2) // 2 * 2       # soft discs: draw at half size, scale up
        _ffmpeg_write(bokeh_drift_frames(sw, sh, p), sw, sh, out, fps=p["fps"], scale_to=(w, h))
        return {"width": w, "height": h, "duration_s": round(max(2, int(round(p["duration_s"] * p["fps"]))) / p["fps"], 3)}
    img = {"gradient": gradient, "bokeh": bokeh, "grain": grain}[name](w, h, p)
    _ffmpeg_write([img], w, h, out)
    return {"width": w, "height": h}


def ext_for(kind: str) -> str:
    return ".mp4" if kind == "video" else ".png"


def parse_params(pairs: list[str]) -> dict:
    """k=v pairs; v is JSON when it parses (numbers, lists), else a string."""
    out = {}
    for s in pairs:
        k, _, v = s.partition("=")
        if not k or not _:
            raise ValueError(f"expected key=value, got {s!r}")
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out
