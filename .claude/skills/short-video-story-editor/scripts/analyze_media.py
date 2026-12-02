#!/usr/bin/env python3
"""Analyze a video or audio file for short-form editing.

Outputs (in --out dir):
  analysis.json   duration, resolution, fps, shots (scene cuts), silences,
                  speech segments, loudness (LUFS), pacing stats
  sheets/shot_XXX.jpg   contact sheet (frames) per shot   [video only]
  overview.jpg          one frame per shot in a grid       [video only]

Usage:
  python3 analyze_media.py input.mp4 --out analysis_dir [--scene 0.3] [--silence-db -35] [--silence-min 0.35]
Requires ffmpeg/ffprobe on PATH.
"""
import argparse, json, math, os, re, subprocess, sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    if r.returncode != 0:
        sys.exit(f"ffprobe failed: {r.stderr}")
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    out = {"duration": float(info["format"].get("duration", 0)), "has_video": v is not None, "has_audio": a is not None}
    if v:
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        out.update(width=v["width"], height=v["height"],
                   fps=round(float(num) / float(den), 3) if float(den) else None,
                   aspect="9:16" if v["height"] > v["width"] else ("1:1" if v["height"] == v["width"] else "16:9-ish"))
        # attached cover art in audio files is not real video
        if v.get("disposition", {}).get("attached_pic"):
            out["has_video"] = False
    return out


def detect_scenes(path, threshold):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"])
    times = [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    return sorted(set(round(t, 3) for t in times))


def detect_silence(path, db, min_dur):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=noise={db}dB:d={min_dur}", "-vn", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", r.stderr)]
    sil = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        sil.append({"start": round(max(s, 0), 3), "end": round(e, 3) if e else None})
    return sil


def loudness(path):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-vn", "-f", "null", "-"])
    m = re.findall(r"I:\s*(-?[\d.]+) LUFS", r.stderr)
    lra = re.findall(r"LRA:\s*([\d.]+) LU", r.stderr)
    return {"integrated_lufs": float(m[-1]) if m else None, "lra": float(lra[-1]) if lra else None}


def contact_sheets(path, shots, out_dir):
    os.makedirs(os.path.join(out_dir, "sheets"), exist_ok=True)
    for i, s in enumerate(shots):
        dur = max(s["end"] - s["start"], 0.05)
        n = 4 if dur > 1.0 else 2
        fps = n / dur
        dst = os.path.join(out_dir, "sheets", f"shot_{i:03d}.jpg")
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(s["start"]), "-t", str(dur), "-i", path,
             "-vf", f"fps={fps:.4f},scale=270:-2,tile={n}x1:padding=4", "-frames:v", "1", dst])
        s["sheet"] = os.path.relpath(dst, out_dir)
    # overview: middle frame of each shot
    tmp = os.path.join(out_dir, "_mid")
    os.makedirs(tmp, exist_ok=True)
    for i, s in enumerate(shots):
        mid = (s["start"] + s["end"]) / 2
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", path,
             "-frames:v", "1", "-vf", f"scale=216:-2,drawtext=text='{i}  {s['start']:.1f}s':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6",
             os.path.join(tmp, f"{i:04d}.jpg")])
    cols = min(6, max(1, len(shots)))
    rows = math.ceil(len(shots) / cols)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", "1", "-i", os.path.join(tmp, "%04d.jpg"),
         "-vf", f"tile={cols}x{rows}:padding=4", "-frames:v", "1", os.path.join(out_dir, "overview.jpg")])
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="analysis")
    ap.add_argument("--scene", type=float, default=0.3, help="scene-change threshold 0..1 (lower = more cuts)")
    ap.add_argument("--silence-db", type=float, default=-35)
    ap.add_argument("--silence-min", type=float, default=0.35)
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    info = probe(a.input)
    dur = info["duration"]
    result = {"file": os.path.abspath(a.input), **info}

    if info["has_video"]:
        cuts = [t for t in detect_scenes(a.input, a.scene) if 0.05 < t < dur - 0.05]
        bounds = [0.0] + cuts + [dur]
        shots = [{"index": i, "start": round(bounds[i], 3), "end": round(bounds[i + 1], 3),
                  "length": round(bounds[i + 1] - bounds[i], 3)} for i in range(len(bounds) - 1)]
        lengths = [s["length"] for s in shots]
        result["shots"] = shots
        result["pacing"] = {
            "shot_count": len(shots),
            "avg_shot_length": round(sum(lengths) / len(lengths), 3),
            "min_shot_length": min(lengths), "max_shot_length": max(lengths),
            "cuts_per_second": round(len(cuts) / dur, 3) if dur else None,
            "first_cut_at": cuts[0] if cuts else None,
            "cuts_in_first_3s": len([c for c in cuts if c <= 3]),
            "shots_over_4s": [s["index"] for s in shots if s["length"] > 4],
        }
        if not a.no_sheets:
            contact_sheets(a.input, shots, a.out)

    if info["has_audio"]:
        sil = detect_silence(a.input, a.silence_db, a.silence_min)
        for s in sil:
            if s["end"] is None:
                s["end"] = round(dur, 3)
            s["length"] = round(s["end"] - s["start"], 3)
        speech, cur = [], 0.0
        for s in sil:
            if s["start"] - cur > 0.05:
                speech.append({"start": round(cur, 3), "end": s["start"]})
            cur = s["end"]
        if dur - cur > 0.05:
            speech.append({"start": round(cur, 3), "end": round(dur, 3)})
        result["silences"] = sil
        result["speech_segments"] = speech
        result["audio"] = {
            **loudness(a.input),
            "total_silence_s": round(sum(s["length"] for s in sil), 3),
            "silence_ratio": round(sum(s["length"] for s in sil) / dur, 3) if dur else None,
            "starts_silent_s": sil[0]["length"] if sil and sil[0]["start"] < 0.05 else 0.0,
            "tightened_duration_s": round(sum(x["end"] - x["start"] for x in speech), 3),
        }

    flags = []
    p = result.get("pacing", {})
    if p and (p.get("first_cut_at") or dur) > 3:
        flags.append("لا يوجد قطع في أول 3 ثوانٍ — الهوك غالبًا بطيء")
    if p.get("shots_over_4s"):
        flags.append(f"لقطات أطول من 4 ث بدون تغيير: {p['shots_over_4s']}")
    au = result.get("audio", {})
    if au.get("starts_silent_s", 0) > 0.2:
        flags.append(f"يبدأ بصمت {au['starts_silent_s']} ث — ابدأ بالصوت من الفريم 0")
    if au.get("silence_ratio") and au["silence_ratio"] > 0.15:
        flags.append(f"نسبة الصمت {au['silence_ratio']*100:.0f}% — يمكن تقصيره إلى ~{au['tightened_duration_s']} ث")
    if au.get("integrated_lufs") is not None and not (-16.5 <= au["integrated_lufs"] <= -11.5):
        flags.append(f"مستوى الصوت {au['integrated_lufs']} LUFS — المستهدف حوالي -14")
    if info.get("has_video") and info.get("aspect") != "9:16":
        flags.append(f"الأبعاد {info.get('width')}x{info.get('height')} — ليست 9:16")
    result["flags"] = flags

    with open(os.path.join(a.out, "analysis.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in ("duration", "pacing", "audio", "flags") if k in result}, ensure_ascii=False, indent=2))
    print(f"\nWrote {os.path.join(a.out, 'analysis.json')}")


if __name__ == "__main__":
    main()
