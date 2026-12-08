#!/usr/bin/env python3
"""47.1 VIDEO INPUT & INSPECTION.

Inspects a reference video (any container/codec FFmpeg can read: MP4, MOV,
MKV, AVI, WEBM, ...) and writes <workdir>/probe.json.

Reports duration, resolution, FPS (nominal and average), aspect ratios,
codecs, audio streams, exact frame count, constant vs variable frame rate,
and file integrity. Also records a SHA-256 of the source so later steps can
prove the original file was never modified.

Usage:
  python3 video_probe.py VIDEO [--workdir DIR] [--integrity full|quick|skip]
                               [--segment START END]
"""
from __future__ import annotations

import argparse
import os
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import (MODULE_VERSION, default_workdir, die, ffprobe_json,  # noqa: E402
                          frame_timestamps, log, parse_rate, require_binaries, rnd, run,
                          sha256_file, tc, write_json)


def integrity_check(path: str, mode: str, duration: float | None) -> dict:
    if mode == "skip":
        return {"checked": False, "mode": "skip"}
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if mode == "quick" and duration and duration > 20:
        # decode head and tail only
        heads = [(0, 5), (max(0.0, duration - 5), 5)]
        errors = []
        for ss, t in heads:
            r = run(cmd + ["-ss", str(ss), "-t", str(t), "-i", path, "-f", "null", "-"],
                    check=False)
            errors += [e for e in r.stderr.decode("utf-8", "replace").splitlines() if e.strip()]
        return {"checked": True, "mode": "quick (first/last 5 s decoded)",
                "decode_errors": len(errors), "error_samples": errors[:10],
                "ok": len(errors) == 0}
    r = run(cmd + ["-i", path, "-f", "null", "-"], check=False)
    errs = [e for e in r.stderr.decode("utf-8", "replace").splitlines() if e.strip()]
    return {"checked": True, "mode": "full decode", "exit_code": r.returncode,
            "decode_errors": len(errs), "error_samples": errs[:10],
            "ok": r.returncode == 0 and len(errs) == 0}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--integrity", default="full", choices=["full", "quick", "skip"])
    ap.add_argument("--segment", nargs=2, type=float, metavar=("START", "END"),
                    help="restrict later analysis to this segment (seconds)")
    a = ap.parse_args()

    require_binaries()
    src = Path(a.video)
    if not src.exists():
        die(f"video not found: {src}. Nothing was analysed - provide an accessible file path.")
    wd = Path(a.workdir) if a.workdir else default_workdir(src)
    wd.mkdir(parents=True, exist_ok=True)

    info = ffprobe_json(src)
    streams = info.get("streams", [])
    vstreams = [s for s in streams if s.get("codec_type") == "video"
                and not s.get("disposition", {}).get("attached_pic")]
    astreams = [s for s in streams if s.get("codec_type") == "audio"]
    if not vstreams:
        die("no decodable video stream found")
    v = vstreams[0]
    fmt = info.get("format", {})

    width, height = int(v.get("width", 0)), int(v.get("height", 0))
    rotation = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rotation = int(sd["rotation"])
    if abs(rotation) in (90, 270):
        disp_w, disp_h = height, width
    else:
        disp_w, disp_h = width, height
    sar = v.get("sample_aspect_ratio", "1:1")
    try:
        sar_f = Fraction(*map(int, sar.split(":"))) if sar and sar != "0:1" else Fraction(1)
    except Exception:
        sar_f = Fraction(1)
    dar = Fraction(disp_w, disp_h) * sar_f if disp_h else None

    log("reading frame timestamps ...")
    ts = frame_timestamps(src)
    n_frames = int(len(ts))
    r_rate = parse_rate(v.get("r_frame_rate"))
    avg_rate = parse_rate(v.get("avg_frame_rate"))
    dts = np.diff(ts) if n_frames > 1 else np.array([])
    dts = dts[dts > 0]
    if len(dts):
        med = float(np.median(dts))
        spread = float((np.percentile(dts, 99) - np.percentile(dts, 1)) / med) if med else 0
        unique_ms = sorted(set(np.round(dts * 1000, 1).tolist()))
        is_vfr = spread > 0.10
        measured_fps = 1.0 / med if med else None
    else:
        med, spread, unique_ms, is_vfr, measured_fps = None, 0, [], False, None
    duration = float(fmt.get("duration") or v.get("duration") or (ts[-1] if n_frames else 0))
    v_start = float(v.get("start_time") or 0.0)

    integ = integrity_check(str(src), a.integrity, duration)

    profile = {
        "module": "NEXAD Motion Intelligence 47.1",
        "module_version": MODULE_VERSION,
        "source": {
            "path": str(src.resolve()),
            "file_name": src.name,
            "size_bytes": src.stat().st_size,
            "sha256": sha256_file(src),
            "container": fmt.get("format_name"),
            "note": "source opened read-only; never modified",
        },
        "duration_s": rnd(duration, 4),
        "duration_tc": tc(duration),
        "video": {
            "codec": v.get("codec_name"),
            "profile": v.get("profile"),
            "pix_fmt": v.get("pix_fmt"),
            "coded_width": width,
            "coded_height": height,
            "rotation_deg": rotation,
            "display_width": disp_w,
            "display_height": disp_h,
            "sample_aspect_ratio": sar,
            "display_aspect_ratio": f"{dar.numerator}:{dar.denominator}" if dar else None,
            "display_aspect_decimal": rnd(float(dar), 4) if dar else None,
            "orientation": "vertical" if disp_h > disp_w else ("square" if disp_h == disp_w else "horizontal"),
            "nominal_fps_r_frame_rate": rnd(r_rate, 4),
            "average_fps": rnd(avg_rate, 4),
            "measured_fps_median_interval": rnd(measured_fps, 4),
            "frame_count": n_frames,
            "frame_count_method": "ffprobe packet pts count",
            "first_pts_s": rnd(float(ts[0]) if n_frames else v_start, 6),
            "last_pts_s": rnd(float(ts[-1]) if n_frames else None, 6),
            "frame_rate_mode": "variable (VFR)" if is_vfr else "constant (CFR)",
            "frame_interval_spread": rnd(spread, 4),
            "distinct_frame_intervals_ms": unique_ms[:12],
            "bit_rate": v.get("bit_rate"),
            "color_space": v.get("color_space"),
            "color_transfer": v.get("color_transfer"),
            "color_primaries": v.get("color_primaries"),
        },
        "audio_streams": [
            {
                "index": s.get("index"),
                "codec": s.get("codec_name"),
                "sample_rate": int(s.get("sample_rate", 0) or 0),
                "channels": s.get("channels"),
                "channel_layout": s.get("channel_layout"),
                "duration_s": rnd(float(s["duration"]), 4) if s.get("duration") else None,
                "language": (s.get("tags") or {}).get("language"),
                "start_time_s": rnd(float(s["start_time"]), 4) if s.get("start_time") not in (None, "N/A") else None,
            }
            for s in astreams
        ],
        "has_audio": bool(astreams),
        "other_streams": [s.get("codec_type") for s in streams
                          if s.get("codec_type") not in ("video", "audio")],
        "integrity": integ,
        "analysis_segment": {"start": a.segment[0], "end": a.segment[1]} if a.segment else None,
        "evidence": "measured (ffprobe/ffmpeg container + packet metadata)",
    }
    write_json(wd / "probe.json", profile)
    np.save(wd / "frame_times.npy", ts)
    vv = profile["video"]
    print(f"{src.name}: {tc(duration)} | {disp_w}x{disp_h} ({vv['display_aspect_ratio']}) | "
          f"{vv['average_fps']} fps {vv['frame_rate_mode']} | {n_frames} frames | "
          f"{vv['codec']} | audio streams: {len(astreams)} | integrity ok: {integ.get('ok')}")
    print(f"-> {wd / 'probe.json'}")


if __name__ == "__main__":
    main()
