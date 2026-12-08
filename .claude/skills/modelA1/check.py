#!/usr/bin/env python3
"""Ground-truth motion check for a rendered shot (reads <shot>.truth.json from render.mjs).

Reports camera speed continuity, turn-rate continuity, jerk and end state, all measured
from the renderer's own per-frame camera record (not estimated from pixels).
Optional: --module47 <path/to/nexad_reference.py> also runs the blind Module 47 analysis
on the MP4 and reports cuts and camera segments.

usage: python3 check.py motion_out/my_shot.truth.json [--module47 PATH] [--json]
"""
import argparse, json, math, os, subprocess, sys


def norm(v):
    return math.sqrt(sum(x * x for x in v))


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def analyse(truth):
    fr = truth["frames"]; fps = truth["fps"]; dt = 1.0 / fps
    cams = [f["cam"] for f in fr]; dirs = [f["dir"] for f in fr]
    speed = [norm(sub(cams[i + 1], cams[i])) / dt for i in range(len(cams) - 1)]
    turn = []
    for i in range(len(dirs) - 1):
        a, b = dirs[i], dirs[i + 1]   # atan2(|a x b|, a.b): precise for tiny angles (acos is not)
        cr = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
        turn.append(math.degrees(math.atan2(norm(cr), sum(x * y for x, y in zip(a, b)))) / dt)
    dspeed = [abs(speed[i + 1] - speed[i]) for i in range(len(speed) - 1)]
    dturn = [abs(turn[i + 1] - turn[i]) for i in range(len(turn) - 1)]
    vel = [[x / dt for x in sub(cams[i + 1], cams[i])] for i in range(len(cams) - 1)]
    acc = [[x / dt for x in sub(vel[i + 1], vel[i])] for i in range(len(vel) - 1)]
    jerk = [norm([x / dt for x in sub(acc[i + 1], acc[i])]) for i in range(len(acc) - 1)]
    peak = max(speed) if speed else 0.0
    peak_turn = max(turn) if turn else 0.0
    out = {
        "shot": truth.get("shot") or truth.get("test"), "frames": len(fr), "fps": fps,
        "duration_s": truth.get("duration"), "samples": truth.get("samples"),
        "shutter_deg": round(360 * truth.get("shutter", 0.5)),
        "camera_path_length_u": round(sum(speed) * dt, 3),
        "peak_camera_speed_u_s": round(peak, 3),
        "max_speed_change_per_frame_u_s": round(max(dspeed), 4) if dspeed else 0.0,
        "speed_change_vs_peak": round(max(dspeed) / peak, 4) if dspeed and peak > 1e-9 else 0.0,
        "peak_turn_rate_deg_s": round(peak_turn, 3),
        "max_turn_rate_change_per_frame_deg_s": round(max(dturn), 4) if dturn else 0.0,
        "peak_jerk_u_s3": round(max(jerk), 2) if jerk else 0.0,
        "start_speed_u_s": round(speed[0], 4) if speed else 0.0,
        "end_speed_u_s": round(speed[-1], 4) if speed else 0.0,
    }
    # flags: a hard jump is a frame-to-frame change larger than 15% of the peak (camera "pop")
    flags = []
    if dspeed and peak > 1e-9 and max(dspeed) / peak > 0.15:
        i = dspeed.index(max(dspeed)); flags.append(f"speed jump at {(i + 1) * dt:.2f}s ({max(dspeed):.3f} u/s)")
    if dturn and peak_turn > 1e-9 and max(dturn) / peak_turn > 0.15:
        i = dturn.index(max(dturn)); flags.append(f"turn-rate jump at {(i + 1) * dt:.2f}s ({max(dturn):.2f} deg/s)")
    if any(norm(sub(cams[i + 1], cams[i])) / max(peak * dt, 1e-9) > 4 for i in range(len(cams) - 1)):
        flags.append("camera teleport (possible hard cut in the path)")
    out["flags"] = flags or ["none"]
    return out


def module47(script, mp4, workdir):
    """Blind Module 47 analysis of the rendered MP4 (it never sees the truth file)."""
    r = subprocess.run([sys.executable, script, "reference", mp4, "--workdir", workdir], capture_output=True, text=True)
    load = lambda f: json.load(open(os.path.join(workdir, f))) if os.path.exists(os.path.join(workdir, f)) else None  # noqa: E731
    sc, mo, va = load("scenes.json"), load("motion.json"), load("validation.json")
    if sc is None:
        return {"error": (r.stderr or r.stdout or "no output")[-800:]}
    segs = (mo or {}).get("camera_segments", [])
    return {
        "analysis_dir": workdir,
        "cuts": [c.get("time") for c in sc.get("cuts", [])],
        "transitions": [t.get("type") for t in sc.get("transitions", [])],
        "scenes": len(sc.get("scenes", [])),
        "camera_segments": [f"{g['start_time']:.2f}-{g['end_time']:.2f}s {g['movement'].split(' (')[0]}"
                            + (f" [{g['easing_fit']['best_family']}]" if g.get("easing_fit") else "") for g in segs],
        "validation": ("OK" if va and not va.get("errors") else f"errors: {(va or {}).get('errors')}"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("truth"); ap.add_argument("--module47"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    truth = json.load(open(a.truth))
    res = analyse(truth)
    if a.module47:
        mp4 = a.truth.replace(".truth.json", ".mp4")
        wd = os.path.join(os.path.dirname(os.path.abspath(a.truth)), "analysis", res["shot"])
        res["module47_blind"] = module47(a.module47, mp4, wd) if os.path.exists(mp4) else "mp4 not found"
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for k, v in res.items():
            print(f"{k:40s} {v}")


if __name__ == "__main__":
    main()
