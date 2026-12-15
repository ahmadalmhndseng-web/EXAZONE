"""MOTIONFORGE video analysis: measures a video (a reference or one of our renders) into a video_analysis record.

Only ffmpeg/ffprobe + numpy, so it runs the same on Linux and Windows. It measures; it never copies:
the record holds numbers (timings, pacing, colours, loudness, tempo), and the only image written is a
small keyframe sheet in forge/analysis/<id>/ (git-ignored) for a person to look at.

Calibrated on our own renders, whose true timings are known from events.js (see tests/test_analysis.py).
"""
from __future__ import annotations

import json, subprocess, tempfile
from pathlib import Path

import numpy as np

SAMPLE_FPS = 10           # analysis frame rate: enough for motion-graphics beats, cheap on long references
THUMB_H = 160             # analysis frame height (aspect kept)
CUT, SOFT = 1.0, 0.45     # boundary score thresholds (score 1 = Dp 0.05 or histogram 0.08 between 0.4 s windows)
MIN_GAP_S = 0.8           # two boundaries closer than this are one transition
WIN = 4                   # frames each side of a candidate boundary (0.4 s at 10 fps)


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, **kw)


def probe(video: Path) -> dict:
    r = _run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
              "-of", "json", str(video)], text=True)
    if r.returncode:
        raise ValueError(f"ffprobe cannot read {video}")
    j = json.loads(r.stdout)
    out = {"duration_s": float(j["format"]["duration"]), "has_audio": False}
    for s in j["streams"]:
        if s["codec_type"] == "video" and "width" not in out:
            n, d = s.get("r_frame_rate", "0/1").split("/")
            out.update(width=s["width"], height=s["height"], fps=round(int(n) / max(int(d), 1), 3))
        elif s["codec_type"] == "audio":
            out["has_audio"] = True
    if "width" not in out:
        raise ValueError(f"no video stream in {video}")
    return out


def decode_frames(video: Path, info: dict) -> np.ndarray:
    """(N, H, W, 3) float32 in [0, 1], sampled at SAMPLE_FPS."""
    H = THUMB_H
    W = max(2, round(H * info["width"] / info["height"] / 2) * 2)
    r = _run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={SAMPLE_FPS},scale={W}:{H}:flags=area,format=rgb24",
              "-f", "rawvideo", "-"])
    if r.returncode:
        raise ValueError(r.stderr.decode(errors="replace")[-300:])
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3).astype(np.float32) / 255.0


def _hist(frames: np.ndarray) -> np.ndarray:
    q = np.minimum((frames * 4).astype(np.int32), 3)
    idx = (q[..., 0] * 16 + q[..., 1] * 4 + q[..., 2]).reshape(len(frames), -1)
    h = np.stack([np.bincount(i, minlength=64) for i in idx]).astype(np.float64)
    return h / h.sum(1, keepdims=True)


def boundary_scores(frames: np.ndarray) -> np.ndarray:
    """Change between the 0.4 s before and after each frame: pixel distance and colour-histogram distance.
    Window means make animated motion-graphics transitions (wipes, pushes) register, not only hard cuts."""
    n = len(frames)
    hist = _hist(frames)
    s = np.zeros(n)
    for i in range(WIN, n - WIN + 1):
        dp = np.abs(frames[i - WIN:i].mean(0) - frames[i:i + WIN].mean(0)).mean()
        dh = 0.5 * np.abs(hist[i - WIN:i].mean(0) - hist[i:i + WIN].mean(0)).sum()
        s[i] = max(dp / 0.05, dh / 0.08)
    return s


def pick_boundaries(score: np.ndarray) -> list[dict]:
    floor = max(SOFT, 2 * float(np.median(score)))
    picked: list[int] = []
    for i in np.argsort(score)[::-1]:
        if score[i] < floor:
            break
        if all(abs(int(i) - p) >= MIN_GAP_S * SAMPLE_FPS for p in picked):
            picked.append(int(i))
    return [{"t": round(i / SAMPLE_FPS, 2), "score": round(float(score[i]), 3), "kind": "cut" if score[i] >= CUT else "soft"}
            for i in sorted(picked)]


def motion_energy(frames: np.ndarray, cut_times: list[float] = ()) -> np.ndarray:
    """Movement inside shots: % of full-scale change per sample. The jump at a hard cut is not movement,
    so the samples around each cut take the larger of their neighbours' values."""
    d = np.r_[0.0, np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2, 3))] * 100
    for t in cut_times:
        i = int(round(t * SAMPLE_FPS))
        lo, hi = max(0, i - 2), min(len(d), i + 2)
        around = np.r_[d[max(0, lo - 2):lo], d[hi:hi + 2]]
        d[lo:hi] = around.max() if len(around) else 0.0
    return d


def palette(frames: np.ndarray, k: int = 6, seed: int = 7) -> list[tuple[str, float]]:
    """Dominant colours by k-means on sampled pixels (deterministic)."""
    rng = np.random.default_rng(seed)
    px = frames.reshape(-1, 3)
    px = px[rng.choice(len(px), size=min(len(px), 40000), replace=False)]
    c = px[[rng.integers(len(px))]]
    for _ in range(1, k):                                     # k-means++ init
        d = ((px[:, None] - c[None]) ** 2).sum(-1).min(1)
        c = np.vstack([c, px[rng.choice(len(px), p=d / d.sum())]]) if d.sum() > 0 else np.vstack([c, c[:1]])
    for _ in range(12):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    share = np.bincount(lab, minlength=k) / len(lab)
    out = {}
    for j in np.argsort(share)[::-1]:
        hx = "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c[j])
        out[hx] = out.get(hx, 0) + float(share[j])
    return [(h, round(s, 3)) for h, s in out.items() if s >= 0.01]


def look(frames: np.ndarray) -> dict:
    mx, mn = frames.max(-1), frames.min(-1)
    luma = frames @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return {"brightness": round(float(luma.mean()), 3), "contrast": round(float(luma.std()), 3),
            "saturation": round(float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean()), 3)}


SR, HOP = 22050, 512


def _flux(video: Path):
    """Mono audio, its spectral flux and the frames per second of the flux curve, or None without audio."""
    r = _run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
    a = np.frombuffer(r.stdout, np.float32)
    if r.returncode or len(a) < SR:
        return None
    n = len(a) // HOP
    spec = np.abs(np.fft.rfft(a[:n * HOP].reshape(n, HOP) * np.hanning(HOP), axis=1))
    return a, np.r_[0.0, np.maximum(0, np.diff(np.log1p(spec), axis=0)).sum(1)], SR / HOP


def _onsets(flux: np.ndarray, fr: float) -> list[int]:
    """Flux peaks well above the local level, at least 0.1 s apart (indices into flux)."""
    n = len(flux)
    thr = np.convolve(flux, np.ones(43) / 43, "same") * 1.6 + flux.std() * 0.5
    on = [i for i in range(1, n - 1) if flux[i] > thr[i] and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]]
    return [i for j, i in enumerate(on) if j == 0 or i - on[j - 1] > 0.1 * fr]


def onset_times(video: Path) -> list[float]:
    """Audio onsets (hits, whooshes, word starts) in seconds; [] without audio."""
    f = _flux(video)
    return [] if f is None else [round(i / f[2], 3) for i in _onsets(f[1], f[2])]


def audio_features(video: Path) -> dict:
    f = _flux(video)
    if f is None:
        return {}
    a, flux, fr = f
    sr = SR
    on = _onsets(flux, fr)
    # tempo: comb over the onset autocorrelation (beat + 2x + 4x lag) beats the half-tempo trap of a single peak
    f = flux - flux.mean()
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    grid = np.arange(70, 180.5, 0.5)
    sc = np.array([sum(np.interp(60 * fr / b * m, np.arange(len(ac)), ac) / m for m in (1, 2, 4)) for b in grid])
    best = float(grid[int(sc.argmax())])
    conf = float((sc.max() - np.median(sc)) / (np.abs(sc).max() + 1e-9))
    out = {"onsets_per_min": round(len(on) / (len(a) / sr) * 60, 1), "bpm_confidence": round(conf, 3)}
    if conf >= 0.9:                 # calibrated: drum-driven beds score >= 1.0, voice-led/tension beds ~0.5
        out["bpm"] = best
    return out


def keyframe_sheet(video: Path, times: list[float], out_png: Path, cols: int = 6) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        for i, t in enumerate(times):
            _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                  "-vf", "scale=-2:300", str(Path(td) / f"k{i:03d}.png")])
        rows = max(1, -(-len(times) // cols))
        _run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", str(Path(td) / "k%03d.png"),
              "-vf", f"tile={min(cols, max(1, len(times)))}x{rows}:padding=4:color=black", "-frames:v", "1", str(out_png)])


def analyse(video: Path, *, rid: str, subject: dict, out_dir: Path, rel, now: str, loudness=None, sha=None) -> dict:
    """Full analysis -> video_analysis/1 record. `rel` maps paths to repo-relative strings."""
    info = probe(video)
    fr = decode_frames(video, info)
    score = boundary_scores(fr)
    bnds = pick_boundaries(score)
    energy = motion_energy(fr, [b["t"] for b in bnds if b["kind"] == "cut"])
    dur = info["duration_s"]
    edges = [0.0] + [b["t"] for b in bnds] + [round(dur, 2)]
    shots = []
    for j, (s, e) in enumerate(zip(edges, edges[1:])):
        if e - s < 0.05:
            continue
        seg = energy[int(s * SAMPLE_FPS):max(int(s * SAMPLE_FPS) + 1, int(e * SAMPLE_FPS))]
        shot = {"start": round(s, 2), "end": round(e, 2), "energy": round(float(seg.mean()), 3)}
        if j > 0:
            shot["boundary"] = bnds[j - 1]["kind"]
        shots.append(shot)
    per_s = [round(float(energy[i:i + SAMPLE_FPS].mean()), 3) for i in range(0, len(energy), SAMPLE_FPS)]
    pal = palette(fr)
    rec = {"schema": "video_analysis/1", "id": rid, "subject": subject, "source": rel(video),
           "duration_s": round(dur, 3), "fps": info["fps"], "width": info["width"], "height": info["height"],
           "shots": shots, "palette": [h for h, _ in pal], "palette_share": [s for _, s in pal], "look": look(fr),
           "motion": {"energy_per_s": per_s, "mean": round(float(energy.mean()), 3),
                      "peak_t": round(float(energy.argmax()) / SAMPLE_FPS, 2)},
           "pacing": {"cuts_per_min": round(sum(b["kind"] == "cut" for b in bnds) / dur * 60, 2),
                      "changes_per_min": round(len(bnds) / dur * 60, 2),
                      "avg_shot_s": round(dur / max(1, len(shots)), 2), "hook_s": shots[0]["end"] if shots else round(dur, 2)},
           "method": {"tool": "forge.analysis", "version": "1",
                      "params": {"sample_fps": SAMPLE_FPS, "cut": CUT, "soft": SOFT, "min_gap_s": MIN_GAP_S}},
           "created_at": now}
    if sha:
        rec["source_sha256"] = sha
    if info["has_audio"]:
        aud = audio_features(video)
        aud.update({k: v for k, v in (loudness or {}).items() if k in ("integrated_lufs", "true_peak_dbtp")})
        rec["audio"] = aud
    sheet = out_dir / "keyframes.png"
    keyframe_sheet(video, [round((s["start"] + s["end"]) / 2, 2) for s in shots][:36], sheet)
    (out_dir / "curves.json").write_text(json.dumps({"sample_fps": SAMPLE_FPS, "boundary_score": [round(float(x), 3) for x in score],
                                                     "energy": [round(float(x), 3) for x in energy], "boundaries": bnds}),
                                         encoding="utf-8")
    if sheet.exists():
        rec["keyframe_sheet"] = rel(sheet)
    return rec
