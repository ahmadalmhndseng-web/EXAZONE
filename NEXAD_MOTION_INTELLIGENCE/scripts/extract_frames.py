#!/usr/bin/env python3
"""47.2 FRAME EXTRACTION ENGINE - adaptive, reason-tagged, frame-accurate.

Builds a frame plan from whatever analysis already exists in the workdir and
extracts exactly those source frames (selected by decode ordinal `n`, so
every file name carries the TRUE source frame index and timestamp).

Levels (sampling is adaptive - event frames are always added):
  quick     ~1 frame / 1.5 s + first/last + both sides of every cut + scene ends
  standard  ~3 frames / s (capped) + quick + transition start/mid/end,
            camera-move start/peak/end, object-motion start/end, typography
            first/full/exit/last, audio impacts
  deep      standard + every frame inside --segment windows, every frame of
            each transition (+-0.3 s) and around fast-motion peaks

Reasons recorded per frame: initial, uniform, scene_start, scene_end,
before_cut, after_cut, transition_start/mid/end, camera_start/peak/end,
fast_motion, object_start/end, type_first/full/exit/last, audio_impact,
segment_dense, final.

IMPORTANT: a sampled set is NOT every original frame. The manifest states
how many of the source frames were extracted.

Usage:
  python3 extract_frames.py VIDEO [--workdir DIR] [--level quick|standard|deep]
        [--segment START END ...] [--max-width 1280] [--format jpg|png]
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import default_workdir, load_probe, log, read_json, rnd, run, tc, time_to_index, write_json  # noqa: E402

RATE = {"quick": 1 / 1.5, "standard": 3.0, "deep": 5.0}
CAP = {"quick": 120, "standard": 400, "deep": 1500}


def plan(wd: Path, level: str, segments):
    probe = load_probe(wd)
    times = np.load(wd / "frame_times.npy")
    n = len(times)
    fps = probe["video"]["average_fps"] or 25
    reasons = defaultdict(set)

    def add(t_or_i, why, is_index=False):
        i = int(t_or_i) if is_index else time_to_index(times, float(t_or_i))
        if 0 <= i < n:
            reasons[i].add(why)

    add(0, "initial", True)
    add(n - 1, "final", True)
    dur = float(times[-1] - times[0])
    step = 1.0 / RATE[level]
    for t in np.arange(times[0], times[-1], step):
        add(t, "uniform")
    sc = read_json(wd / "scenes.json") if (wd / "scenes.json").exists() else None
    if sc:
        for s in sc["scenes"]:
            add(s["start_frame"], "scene_start", True)
            add(s["end_frame"], "scene_end", True)
        for c in sc["cuts"]:
            add(c["frame"] - 1, "before_cut", True)
            add(c["frame"], "after_cut", True)
        if level != "quick":
            for t in sc["transitions"]:
                add(t["start_frame"], "transition_start", True)
                add((t["start_frame"] + t["end_frame"]) // 2, "transition_mid", True)
                add(t["end_frame"], "transition_end", True)
    if level != "quick":
        mo = read_json(wd / "motion.json") if (wd / "motion.json").exists() else None
        if mo:
            for s in mo["camera_segments"]:
                add(s["start_frame"], "camera_start", True)
                add(s["end_frame"], "camera_end", True)
                add(s["start_time"] + (s["time_to_peak_speed_s"] or 0), "camera_peak")
            for o in mo["object_events"]:
                add(o["start_frame"], "object_start", True)
                add(o["end_frame"], "object_end", True)
            pf = mo["per_frame"]
            sp = np.hypot(np.nan_to_num(np.array(pf["tx_w_per_s"], float)),
                          np.nan_to_num(np.array(pf["ty_h_per_s"], float)))
            for j in np.argsort(-sp)[:8]:
                if sp[j] > 0.8:
                    add(pf["frame"][j], "fast_motion", True)
        ty = read_json(wd / "typography.json") if (wd / "typography.json").exists() else None
        if ty:
            for e in ty["elements"]:
                for k, why in (("first_appearance", "type_first"), ("fully_revealed", "type_full"),
                               ("exit_start", "type_exit"), ("last_appearance", "type_last")):
                    if e.get(k) is not None:
                        add(e[k], why)
        au = read_json(wd / "audio.json") if (wd / "audio.json").exists() else None
        if au and au.get("has_audio"):
            for o in au.get("impacts", []):
                add(o["time"], "audio_impact")
    if level == "deep":
        wins = list(segments or [])
        if sc:
            wins += [(t["start_time"] - 0.3, t["end_time"] + 0.3) for t in sc["transitions"]]
        for a, b in wins:
            i0, i1 = time_to_index(times, a), time_to_index(times, b)
            for i in range(i0, i1 + 1):
                reasons[i].add("segment_dense")
    # cap: keep all event frames, thin uniform ones
    idx = sorted(reasons)
    if len(idx) > CAP[level]:
        events = [i for i in idx if reasons[i] - {"uniform"}]
        uni = [i for i in idx if reasons[i] == {"uniform"}]
        room = max(0, CAP[level] - len(events))
        keep = set(events) | set(uni[:: max(1, len(uni) // max(1, room))][:room])
        idx = sorted(keep)
    return [(i, float(times[i]), sorted(reasons[i])) for i in idx], n, fps, dur


def extract(video, out_dir: Path, items, max_w, fmt):
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {}
    chunk = 120
    for c0 in range(0, len(items), chunk):
        part = items[c0:c0 + chunk]
        expr = "+".join(f"eq(n\\,{i})" for i, _, _ in part)
        tmp = out_dir / f"_tmp_{c0:05d}_%04d.{fmt}"
        q = ["-q:v", "3"] if fmt == "jpg" else []
        run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", "0:v:0", "-vf",
             f"select='{expr}',scale='min({max_w},iw)':-2", "-fps_mode", "passthrough", *q, str(tmp)])
        for k, (i, t, _) in enumerate(part):
            src = out_dir / f"_tmp_{c0:05d}_{k + 1:04d}.{fmt}"
            dst = out_dir / f"f{i:06d}_t{t:09.3f}.{fmt}"
            if src.exists():
                src.replace(dst)
                files[i] = dst.name
    for leftover in out_dir.glob("_tmp_*"):
        leftover.unlink()
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--level", default="standard", choices=list(RATE))
    ap.add_argument("--segment", nargs=2, type=float, action="append", metavar=("START", "END"))
    ap.add_argument("--max-width", type=int, default=1280)
    ap.add_argument("--format", default="jpg", choices=["jpg", "png"])
    a = ap.parse_args()
    wd = Path(a.workdir) if a.workdir else default_workdir(a.video)
    items, n, fps, dur = plan(wd, a.level, a.segment)
    log(f"extracting {len(items)} of {n} source frames ({a.level}) ...")
    out_dir = wd / "frames"
    for old in out_dir.glob("f*_t*.*"):
        old.unlink()
    files = extract(a.video, out_dir, items, a.max_width, a.format)
    manifest = {
        "level": a.level, "source_frame_count": n, "extracted": len(files),
        "coverage_note": f"{len(files)} sampled frames out of {n} source frames - analysis of these images is "
                         "sampled-frame analysis, not inspection of every original frame",
        "selection": "decode ordinal n (exact source frame), timestamps from source PTS",
        "frames": [{"frame": i, "time": rnd(t, 4), "tc": tc(t), "reasons": r, "file": files.get(i)}
                   for i, t, r in items if i in files],
    }
    write_json(wd / "frames_manifest.json", manifest)
    print(f"extracted {len(files)} / {n} frames -> {out_dir}")


if __name__ == "__main__":
    main()
