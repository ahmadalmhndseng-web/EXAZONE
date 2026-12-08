#!/usr/bin/env python3
"""Verify the five production tests two ways:
1. ground truth exported by the renderer (exact camera/object state per frame)
2. blind measurement of the rendered MP4 with the Module 47 pipeline (nexad_reference.py)
Writes out/verification.json and PRODUCTION_TEST_REPORT.md. No accuracy percentages."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
OUT = HERE / "out"
sys.path.insert(0, str(SCRIPTS))
from nexad_common import iter_frames  # noqa: E402

TESTS = ["camera_orbit", "transitions", "typography", "blur", "tracking"]


def jl(p):
    return json.loads(Path(p).read_text())


def analyse(name, rerun):
    wd = OUT / "analysis" / name
    if rerun or not (wd / "validation.json").exists():
        subprocess.run([sys.executable, str(SCRIPTS / "nexad_reference.py"), "reference", str(OUT / f"{name}.mp4"),
                        "--workdir", str(wd)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    g = lambda f: jl(wd / f) if (wd / f).exists() else None  # noqa: E731
    return {k: g(f"{k}.json") for k in ("probe", "scenes", "motion", "typography", "validation")}


def kin(pos, fps):
    """velocity, acceleration, jerk magnitudes from a per-frame position track"""
    p = np.asarray(pos, float)
    v = np.diff(p, axis=0) * fps
    a = np.diff(v, axis=0) * fps
    j = np.diff(a, axis=0) * fps
    n = lambda x: np.linalg.norm(x, axis=1)  # noqa: E731
    return n(v), n(a), n(j)


def ang_rate(dirs, fps):
    d = np.asarray(dirs, float)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    c = np.clip(np.sum(d[1:] * d[:-1], axis=1), -1, 1)
    return np.degrees(np.arccos(c)) * fps  # deg/s


def hf_rms(x, win=9):
    x = np.asarray(x, float)
    k = np.ones(win) / win
    lo = np.convolve(np.pad(x, win // 2, mode="edge"), k, mode="valid")
    return float(np.sqrt(np.mean((x - lo) ** 2)))


def cam_summary(m):
    segs = m["motion"]["camera_segments"] if m["motion"] else []
    return [f"{s['start_time']:.2f}-{s['end_time']:.2f}s {s['movement'].split(' (')[0]}"
            + (f" [{s['easing_fit']['best_family']}]" if s.get("easing_fit") else "") for s in segs]


def v_camera_orbit(tr, m, fps):
    F = tr["frames"]
    sp, ac, jk = kin([f["cam"] for f in F], fps)
    th = np.array([f["theta_deg"] for f in F]); r = np.array([f["radius"] for f in F])
    dv = np.abs(np.diff(sp))
    return {
        "truth": {
            "wide_start_radius": r[0], "final_radius": r[-1], "orbit_sweep_deg": round(th[-1] - th[0], 1),
            "peak_camera_speed_u_s": round(sp.max(), 3),
            "max_frame_to_frame_speed_change_u_s": round(dv.max(), 4),
            "speed_change_vs_peak": round(dv.max() / sp.max(), 4),
            "end_speed_u_s": round(sp[-1], 4),
            "peak_jerk_u_s3": round(jk.max(), 2),
        },
        "measured": {"cuts": len(m["scenes"]["cuts"]), "transitions": [t["type"] for t in m["scenes"]["transitions"]],
                     "camera_segments": cam_summary(m)},
    }


def v_transitions(tr, m, fps):
    F = tr["frames"]
    sp, ac, jk = kin([f["cam"] for f in F], fps)
    rate = ang_rate([f["dir"] for f in F], fps)
    zones = [f["zone"] for f in F]
    changes = [(F[i]["t"], zones[i - 1], zones[i]) for i in range(1, len(F)) if zones[i] != zones[i - 1]]
    return {
        "truth": {
            "zone_changes": changes,
            "peak_camera_speed_u_s": round(sp.max(), 3),
            "max_frame_to_frame_speed_change_u_s": round(np.abs(np.diff(sp)).max(), 4),
            "speed_change_vs_peak": round(np.abs(np.diff(sp)).max() / sp.max(), 4),
            "peak_turn_rate_deg_s": round(rate.max(), 2),
            "max_turn_rate_change_deg_s": round(np.abs(np.diff(rate)).max(), 3),
            "camera_cuts_in_path": 0,
        },
        "measured": {"cuts": [c["time"] for c in m["scenes"]["cuts"]],
                     "transitions": [f"{t['start_time']:.2f}-{t['end_time']:.2f}s {t['type']}" for t in m["scenes"]["transitions"]],
                     "scenes": len(m["scenes"]["scenes"]), "camera_segments": cam_summary(m)},
    }


def v_typography(tr, m, fps):
    F = tr["frames"]
    ph = [f["phase"] for f in F]
    runs, s = [], 0
    for i in range(1, len(ph) + 1):
        if i == len(ph) or ph[i] != ph[s]:
            runs.append((ph[s], F[s]["t"], round(F[i - 1]["t"] + 1 / fps, 3))); s = i
    ty = m["typography"] or {"elements": [], "line_groups": []}
    els = [{k: e.get(k) for k in ("id", "first_tc", "full_tc", "last_tc", "reveal_unit", "stagger_s", "reading_hold_s", "entry", "tracking")}
           for e in ty["elements"]]
    return {"truth": {"phases": runs, "design_stagger_s": 0.075, "letters_kept_through_morph": "R, E, A, C, T (5 of 6; spare E fades)",
                      "hold_CREATE_s": round(next(r[2] - r[1] for r in runs if r[0] == "hold CREATE"), 3),
                      "hold_REACT_s": round(next(r[2] - r[1] for r in runs if r[0] == "hold REACT"), 3),
                      "morph_s": round(next(r[2] - r[1] for r in runs if r[0].startswith("morph")), 3)},
            "measured": {"text_tracks": els, "cuts": len(m["scenes"]["cuts"])}}


def v_blur(tr, m, fps):
    """measure the wheel's horizontal smear in the pixels and compare with the smear the speed predicts"""
    W, H = tr["size"]
    F = tr["frames"]
    w, h = 960, 540
    frames = np.stack([f for f in iter_frames(OUT / "blur.mp4", w, h, "gray")]).astype(np.float32)
    plate = frames[0]                       # wheel is off-screen at t=0
    rest = np.abs(frames[-1] - plate) > 18  # wheel at rest (sharp)
    ys, xs = np.nonzero(rest)
    cy = int(np.median(ys)); band = slice(cy - 6, cy + 7)
    rest_w = xs.max() - xs.min() + 1
    sx = np.array([f["screen_x_px"] for f in F]) * w / W
    vpx = np.gradient(sx) * fps                                # px/s at analysis scale
    pred = np.abs(vpx) * tr["shutter"] / fps                   # predicted smear length (px)
    rows = []
    for i, fr in enumerate(frames):
        cols = np.nonzero((np.abs(fr[band] - plate[band]) > 18).any(axis=0))[0]
        if len(cols) < 3 or cols.min() <= 1 or cols.max() >= w - 2:   # skip frames where the wheel touches the edge
            continue
        rows.append((F[i]["t"], F[i]["speed_u_per_s"], pred[i], (cols.max() - cols.min() + 1) - rest_w))
    a = np.array(rows)
    moving = a[a[:, 1] > 0.5]
    corr = float(np.corrcoef(moving[:, 2], moving[:, 3])[0, 1]) if len(moving) > 5 else None
    err = moving[:, 3] - moving[:, 2]
    sample = [dict(t=round(r[0], 3), speed=round(r[1], 2), predicted_smear_px=round(r[2], 1), measured_smear_px=round(r[3], 1))
              for r in a[:: max(1, len(a) // 10)]]
    stop_t = next((F[i]["t"] for i in range(len(F)) if F[i]["speed_u_per_s"] < 0.01), None)
    mo = m["motion"]
    return {"truth": {"entry_speed_u_s": round(max(f["speed_u_per_s"] for f in F), 2), "stops_at_s": stop_t,
                      "shutter_deg": round(tr["shutter"] * 360), "subframes": tr["samples"]},
            "measured": {"frames_compared": int(len(moving)), "corr_predicted_vs_measured_smear": round(corr, 4) if corr else None,
                         "median_abs_error_px": round(float(np.median(np.abs(err))), 2),
                         "max_abs_error_px": round(float(np.max(np.abs(err))), 2),
                         "analysis_scale": f"{w}x{h}", "samples": sample,
                         "module47_blur": mo["blur_analysis"] if mo else None,
                         "object_events": [f"{o['start_time']:.2f}-{o['end_time']:.2f}s {o['motion']} "
                                           f"[{(o.get('position_easing') or {}).get('best_family')}]" for o in (mo["object_events"] if mo else [])]}}


def v_tracking(tr, m, fps):
    F = tr["frames"]
    cam = np.array([f["cam"] for f in F]); obj = np.array([f["obj"] for f in F])
    damped = ang_rate([f["dir"] for f in F], fps)
    rigid = ang_rate(obj - cam, fps)                 # baseline: camera locked straight onto the raw (shaky) subject
    ndc = np.array([f["obj_ndc"] for f in F])
    hf_d, hf_r = hf_rms(damped), hf_rms(rigid)
    sp, ac, jk = kin(cam, fps)
    pf = m["motion"]["per_frame"] if m["motion"] else None
    meas = None
    if pf:
        tx, ty = np.array(pf["tx_w_per_s"], float), np.array(pf["ty_h_per_s"], float)
        ok = np.isfinite(tx) & np.isfinite(ty)
        meas = {"image_motion_hf_residual_rms": round(hf_rms(np.hypot(tx[ok], ty[ok])), 4),
                "image_motion_median": round(float(np.median(np.hypot(tx[ok], ty[ok]))), 4)}
    return {"truth": {
        "subject_in_frame_all_frames": bool(np.all(np.abs(ndc) < 1)),
        "subject_offset_from_centre_ndc_median": round(float(np.median(np.hypot(*ndc.T))), 3),
        "subject_offset_from_centre_ndc_max": round(float(np.max(np.hypot(*ndc.T))), 3),
        "camera_turn_rate_hf_rms_deg_s": round(hf_d, 3),
        "rigid_lookat_turn_rate_hf_rms_deg_s": round(hf_r, 3),
        "shake_reduction_factor": round(hf_r / hf_d, 1) if hf_d > 0 else None,
        "camera_peak_jerk_u_s3": round(jk.max(), 2),
        "subject_jitter": "6.7/9.9/13.3 Hz sines (0.06/0.04/0.03 u) + 3 gusts (0.35 u) at 2.6, 5.9, 8.1 s"},
        "measured": {"module47_image_motion": meas, "camera_segments": cam_summary(m), "cuts": len(m["scenes"]["cuts"])}}


def main():
    rerun = "--rerun" in sys.argv
    res = {}
    for n in TESTS:
        if not (OUT / f"{n}.mp4").exists():
            continue
        tr = jl(OUT / f"{n}.truth.json")
        m = analyse(n, rerun)
        r = globals()[f"v_{n}"](tr, m, tr["fps"])
        p = m["probe"]["video"]
        r["file"] = {"name": f"{n}.mp4", "resolution": f"{p['display_width']}x{p['display_height']}", "fps": p["average_fps"],
                     "frames": p["frame_count"], "duration_s": m["probe"]["duration_s"]}
        r["module47_validation"] = "OK" if m["validation"] and m["validation"]["ok"] else (m["validation"] or {}).get("errors")
        res[n] = r
        print(n, json.dumps(r["truth"])[:200])
    (OUT / "verification.json").write_text(json.dumps(res, indent=2, default=float))
    print("-> out/verification.json")


if __name__ == "__main__":
    main()
