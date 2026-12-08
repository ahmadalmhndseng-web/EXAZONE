#!/usr/bin/env python3
"""47.3 CAMERA / 47.4 MOTION CURVES / 47.6 MOTION BLUR - motion analysis.

For every consecutive frame pair (inside a shot) it measures:
  * global 2-D image motion: translation, scale, roll (similarity transform,
    RANSAC on tracked points) -> camera-like motion of the frame content
  * tracking quality (inlier ratio) and residual motion -> object motion,
    parallax, layer separation
  * a moving-object track (three-frame differencing after compensating the
    global motion) -> centroid, box, area over time
  * blur: gradient energy, directional anisotropy, radial vs tangential
    energy -> blur index and blur direction, compared with speed

From these it builds camera-movement segments (type, direction, timing,
speed, acceleration/deceleration, easing fit) and object-motion events.

IMPORTANT LIMITS (also written into motion.json):
  * Everything is measured in the 2-D image plane. Pan vs truck and zoom vs
    dolly are separated only through parallax evidence; real focal length,
    sensor size, shutter angle and 3-D camera paths are NOT recoverable.
  * "Camera" motion means "dominant whole-frame motion"; a large object that
    fills the frame can be mistaken for camera motion.

Usage:
  python3 analyze_motion.py VIDEO [--workdir DIR] [--level quick|standard|deep]
        [--flow auto|lk|farneback|phase] [--track X Y W H T] [--segment S E]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import (HAVE_CV2, analysis_size, cv2, default_workdir, iter_frames,  # noqa: E402
                          load_probe, log, read_json, rnd, runs, merge_runs, smooth, tc,
                          time_to_index, write_json)
from curve_fit import fit_curve  # noqa: E402

LEVEL_WIDTH = {"quick": 240, "standard": 320, "deep": 480}


# ------------------------------------------------------------- estimation
def phase_shift(a: np.ndarray, b: np.ndarray):
    """Translation of b relative to a (numpy phase correlation)."""
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    A = np.fft.fft2(a * win)
    B = np.fft.fft2(b * win)
    R = B * np.conj(A)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    pk = np.unravel_index(np.argmax(r), r.shape)
    peak = float(r[pk])
    dy, dx = pk
    if dy > h // 2:
        dy -= h
    if dx > w // 2:
        dx -= w
    return float(dx), float(dy), peak


def similarity_from_matrix(M, W, H):
    a, b = M[0, 0], M[1, 0]
    s = math.hypot(a, b)
    rot = math.degrees(math.atan2(b, a))
    c = np.array([W / 2, H / 2, 1.0])
    cc = M @ c
    return float(cc[0] - W / 2), float(cc[1] - H / 2), s, rot


def estimate_pair(prev, cur, W, H, flow_mode):
    """Return dict of global motion + point data for prev->cur."""
    res = {"tx": np.nan, "ty": np.nan, "scale": np.nan, "rot": np.nan, "inlier": 0.0,
           "coverage": 1.0 if (not HAVE_CV2 or flow_mode == "phase") else 0.0, "points": 0, "p0": None, "p1": None, "inl": None, "M": None}
    if not HAVE_CV2 or flow_mode == "phase":
        dx, dy, peak = phase_shift(prev.astype(np.float32), cur.astype(np.float32))
        res.update(tx=dx, ty=dy, scale=1.0, rot=0.0, inlier=min(1.0, peak * 4), points=0,
                   M=np.array([[1, 0, dx], [0, 1, dy]], float))
        return res
    dx, dy = 0.0, 0.0
    try:
        (dx, dy), _ = cv2.phaseCorrelate(prev.astype(np.float32), cur.astype(np.float32),
                                         cv2.createHanningWindow((W, H), cv2.CV_32F))
    except Exception:
        pass
    if flow_mode == "farneback":
        flow = cv2.calcOpticalFlowFarneback(prev, cur, None, 0.5, 4, 21, 3, 5, 1.1, 0)
        step = max(4, W // 48)
        ys, xs = np.mgrid[step // 2:H:step, step // 2:W:step]
        p0 = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float32)
        p1 = p0 + flow[ys.ravel(), xs.ravel()]
        ok = np.ones(len(p0), bool)
    else:
        p0 = cv2.goodFeaturesToTrack(prev, maxCorners=500, qualityLevel=0.005, minDistance=5,
                                     blockSize=5)
        if p0 is None or len(p0) < 30:
            step = max(6, W // 32)
            ys, xs = np.mgrid[step // 2:H:step, step // 2:W:step]
            g = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float32).reshape(-1, 1, 2)
            p0 = g if p0 is None else np.concatenate([p0, g])
        p0 = p0.reshape(-1, 1, 2).astype(np.float32)
        guess = (p0 + np.array([dx, dy], np.float32)).astype(np.float32)
        p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, p0, guess.copy(), winSize=(21, 21),
                                             maxLevel=4, flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
                                             criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
        # forward-backward check
        pb, st2, _ = cv2.calcOpticalFlowPyrLK(cur, prev, p1, p0.copy(), winSize=(21, 21), maxLevel=4,
                                              flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
        fb = np.linalg.norm((pb - p0).reshape(-1, 2), axis=1)
        ok = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 1.0)
        p0 = p0.reshape(-1, 2)
        p1 = p1.reshape(-1, 2)
    p0v, p1v = p0[ok], p1[ok]
    res["points"] = int(len(p0v))
    if len(p0v) < 8:
        res.update(tx=dx, ty=dy, scale=1.0, rot=0.0, inlier=0.0,
                   M=np.array([[1, 0, dx], [0, 1, dy]], float))
        return res
    M, inl = cv2.estimateAffinePartial2D(p0v, p1v, method=cv2.RANSAC, ransacReprojThreshold=1.0,
                                         maxIters=3000, confidence=0.995)
    if M is None:
        res.update(tx=dx, ty=dy, scale=1.0, rot=0.0, inlier=0.0,
                   M=np.array([[1, 0, dx], [0, 1, dy]], float))
        return res
    inl = inl.ravel().astype(bool)
    tx, ty, s, r = similarity_from_matrix(M, W, H)
    pin = p0v[inl]
    cov = 0.0
    if len(pin) >= 8:
        # occupied cells of a 6x6 grid -> how much of the frame supports the estimate
        gx = np.clip((pin[:, 0] / W * 6).astype(int), 0, 5)
        gy = np.clip((pin[:, 1] / H * 6).astype(int), 0, 5)
        cov = len(set(zip(gx.tolist(), gy.tolist()))) / 36.0
    res.update(tx=tx, ty=ty, scale=s, rot=r, inlier=float(inl.mean()), p0=p0v, p1=p1v,
               inl=inl, M=M, coverage=cov)
    return res


def point_stats(r, W):
    """Parallax / layer evidence from point displacements of one pair."""
    if r["p0"] is None or len(r["p0"]) < 20:
        return None
    d = r["p1"] - r["p0"]
    pred = (r["M"][:, :2] @ r["p0"].T).T + r["M"][:, 2]
    resid = np.linalg.norm(r["p1"] - pred, axis=1)
    mag = np.linalg.norm(d, axis=1)
    med_mag = float(np.median(mag))
    if med_mag < 0.3:
        return {"parallax_index": 0.0, "med_mag": med_mag, "dx": d[:, 0], "dy": d[:, 1]}
    # robust spread of residual among the 80 % best points (exclude objects)
    q = np.sort(resid)[: max(5, int(len(resid) * 0.8))]
    return {"parallax_index": float(np.median(q) / (med_mag + 1e-6)), "med_mag": med_mag,
            "dx": d[:, 0], "dy": d[:, 1]}


def blur_metrics(g: np.ndarray):
    g = g.astype(np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) / 2
    gy[1:-1, :] = (g[2:, :] - g[:-2, :]) / 2
    H, W = g.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    rx, ry = xs - W / 2, ys - H / 2
    rn = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
    rx, ry = rx / rn, ry / rn
    ex, ey = float((gx ** 2).mean()), float((gy ** 2).mean())
    erad = float(((gx * rx + gy * ry) ** 2).mean())
    etan = float(((-gx * ry + gy * rx) ** 2).mean())
    tot = ex + ey + 1e-9
    return {"energy": tot, "aniso_xy": (ey - ex) / tot, "radial": (etan - erad) / (erad + etan + 1e-9)}


def object_mask(prev, cur, nxt, Mpc, Mcn):
    """Three-frame difference after compensating global motion."""
    H, W = cur.shape
    if HAVE_CV2:
        wp = cv2.warpAffine(prev, Mpc, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        Minv = cv2.invertAffineTransform(Mcn)
        wn = cv2.warpAffine(nxt, Minv, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    else:
        wp, wn = prev, nxt
    d1 = np.abs(cur.astype(np.int16) - wp.astype(np.int16)) > 22
    d2 = np.abs(cur.astype(np.int16) - wn.astype(np.int16)) > 22
    m = (d1 & d2).astype(np.uint8)
    border = max(2, W // 40)
    m[:border, :] = 0
    m[-border:, :] = 0
    m[:, :border] = 0
    m[:, -border:] = 0
    if HAVE_CV2:
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
        if n <= 1:
            return None, 0
        areas = stats[1:, cv2.CC_STAT_AREA]
        big = [i + 1 for i in np.argsort(-areas) if areas[i] > 0.002 * W * H]
        if not big:
            return None, 0
        k = big[0]
        x, y, w, h, a = stats[k]
        return (float(cents[k][0] / W), float(cents[k][1] / H), float(w / W), float(h / H),
                float(a / (W * H))), len(big)
    ys, xs = np.nonzero(m)
    if len(xs) < 0.002 * W * H:
        return None, 0
    return (float(xs.mean() / W), float(ys.mean() / H), float(np.ptp(xs) / W), float(np.ptp(ys) / H),
            float(len(xs) / (W * H))), 1


# ------------------------------------------------------------- ROI tracking
def track_roi(frames, start_i, box, W, H, sx, sy):
    if not HAVE_CV2:
        return None
    x, y, w, h = [int(round(v)) for v in (box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy)]
    tmpl0 = frames[start_i][y:y + h, x:x + w]
    if tmpl0.size == 0:
        return None
    out = {}
    for direction in (1, -1):
        scale = 1.0
        i = start_i
        while 0 <= i < len(frames):
            best = None
            for ds in (0.96, 1.0, 1.04):
                s = scale * ds
                tw, th = max(4, int(w * s)), max(4, int(h * s))
                if tw >= W or th >= H:
                    continue
                t = cv2.resize(tmpl0, (tw, th))
                r = cv2.matchTemplate(frames[i], t, cv2.TM_CCOEFF_NORMED)
                _, mv, _, ml = cv2.minMaxLoc(r)
                if best is None or mv > best[0]:
                    best = (mv, ml, s, tw, th)
            if best is None or best[0] < 0.5:
                break
            mv, ml, scale, tw, th = best
            out[i] = (float((ml[0] + tw / 2) / W), float((ml[1] + th / 2) / H), float(scale), float(mv))
            i += direction
    return out


# ------------------------------------------------------------- segments
def build_camera_segments(pf, scenes, fps, W):
    n = len(pf["frame"])
    tx = np.nan_to_num(np.array(pf["tx_w_per_s"], float))
    ty = np.nan_to_num(np.array(pf["ty_h_per_s"], float))
    zr = np.nan_to_num(np.array(pf["zoom_per_s"], float))
    rr = np.nan_to_num(np.array(pf["roll_deg_per_s"], float))
    inl = np.nan_to_num(np.array(pf["inlier_ratio"], float))
    par = np.array([np.nan if v is None else v for v in pf["parallax_index"]], float)
    blur = np.nan_to_num(np.array(pf["blur_index"], float))
    times = np.array(pf["time"], float)
    frames = np.array(pf["frame"])
    segs = []
    statics = []
    element_segs = []
    k = max(3, int(round(fps / 8)) | 1)
    for sc in scenes:
        a = int(np.searchsorted(frames, sc["start_frame"]))
        b = int(np.searchsorted(frames, sc["end_frame"], side="right")) - 1
        if b - a < 3:
            continue
        sl = slice(a + 1, b + 1)  # first frame of a scene has no in-shot predecessor
        vx, vy = smooth(np.abs(tx[sl]), k), smooth(np.abs(ty[sl]), k)
        vz = smooth(np.abs(zr[sl]), k) * 0.5
        vr = smooth(np.abs(np.sin(np.radians(rr[sl]))), k) * 0.5
        v = np.sqrt(vx ** 2 + vy ** 2 + vz ** 2 + vr ** 2)   # edge-displacement speed, frames/s
        floor = max(0.02, 3 * float(np.percentile(v, 10)))
        act = v > floor
        rs = merge_runs(runs(act), gap=max(2, int(0.1 * fps)))
        # split runs at deep speed valleys (two moves back to back)
        split = []
        for p, q in rs:
            cut_pts = [p]
            for m in range(p + 2, q - 1):
                if v[m] <= v[m - 1] and v[m] <= v[m + 1]:
                    lp, rp = v[cut_pts[-1]:m].max(), v[m + 1:q + 1].max()
                    if v[m] < 0.35 * min(lp, rp):
                        cut_pts.append(m)
            cut_pts.append(q + 1)
            for u0, u1 in zip(cut_pts, cut_pts[1:]):
                split.append((u0, u1 - 1))
        # extend each piece over its slow ease-in / ease-out tails
        ext = []
        for j, (p, q) in enumerate(split):
            pk = v[p:q + 1].max()
            tail = max(0.004, 0.03 * pk)
            left_lim = ext[-1][1] + 1 if ext else 0
            right_lim = split[j + 1][0] - 1 if j + 1 < len(split) else len(v) - 1
            while p - 1 >= left_lim and v[p - 1] > tail and v[p - 1] <= v[p] * 1.05:
                p -= 1
            while q + 1 <= right_lim and v[q + 1] > tail and v[q + 1] <= v[q] * 1.05:
                q += 1
            ext.append((p, q))
        rs = [(p, q) for p, q in ext if (q - p + 1) >= max(4, int(0.15 * fps))]
        if not rs:
            # jitter test for handheld
            jit = float(np.std(tx[sl]) + np.std(ty[sl]))
            statics.append({"scene": sc["scene"], "start_time": sc["start_time"], "end_time": sc["end_time"],
                            "type": "handheld micro-motion" if jit > 0.04 else "static / locked-off",
                            "jitter": rnd(jit, 4), "evidence": "measured"})
            continue
        for p, q in rs:
            i0, i1 = a + 1 + p, a + 1 + q
            seg = slice(i0, i1 + 1)
            cx = np.cumsum(tx[seg] / fps)  # frame widths
            cy = np.cumsum(ty[seg] / fps)
            cz = np.cumsum(zr[seg] / fps)  # log zoom
            cr = np.cumsum(rr[seg] / fps)
            comp = {"horizontal": abs(cx[-1]), "vertical": abs(cy[-1]),
                    "zoom": abs(cz[-1]) * 0.5, "roll": abs(math.sin(math.radians(cr[-1]))) * 0.5}
            # also consider path length for whips that return
            mx = max(comp.values()) + 1e-9
            present = [c for c, v in comp.items() if v > 0.3 * mx]
            dom = max(comp, key=comp.get)
            par_seg = float(np.nanmedian(par[seg])) if np.any(~np.isnan(par[seg])) else float("nan")
            peak_speed = {"horizontal_w_per_s": rnd(np.max(np.abs(tx[seg])), 3),
                          "vertical_h_per_s": rnd(np.max(np.abs(ty[seg])), 3),
                          "zoom_per_s": rnd(np.max(np.abs(zr[seg])), 3),
                          "roll_deg_per_s": rnd(np.max(np.abs(rr[seg])), 2)}
            dur = float(times[i1] - times[i0] + 1 / fps)
            labels = []
            if "zoom" in present:
                zin = cz[-1] > 0
                if not np.isnan(par_seg) and par_seg > 0.12:
                    labels.append(("dolly in / push in (depth parallax present)" if zin else
                                   "dolly out / pull out (depth parallax present)"))
                else:
                    labels.append(("push in / zoom in (no measurable parallax: optical/digital zoom "
                                   "or flat-layer scale)") if zin else
                                  "pull out / zoom out (no measurable parallax)")
            if "horizontal" in present:
                cam = "right" if cx[-1] < 0 else "left"
                if not np.isnan(par_seg) and par_seg > 0.12:
                    labels.append(f"truck / track {cam} (parallax present)")
                else:
                    labels.append(f"pan {cam} (or flat 2-D layer move)")
            if "vertical" in present:
                cam = "down" if cy[-1] < 0 else "up"
                if not np.isnan(par_seg) and par_seg > 0.12:
                    labels.append(f"pedestal / crane {cam} (parallax present)")
                else:
                    labels.append(f"tilt {cam} (or flat 2-D layer move)")
            if "roll" in present:
                labels.append("roll (content rotates " + ("clockwise; camera rolls counter-clockwise)" if cr[-1] > 0
                                                          else "counter-clockwise; camera rolls clockwise)"))
            cov = np.nan_to_num(np.array(pf["track_coverage"], float))[seg]
            lum = np.nan_to_num(np.array(pf["luma"], float))[seg]
            reliable = float(np.mean((cov >= 0.35) & (lum > 0.08)))
            hp = max(peak_speed["horizontal_w_per_s"], peak_speed["vertical_h_per_s"])
            min_inl = float(np.min(inl[seg]))
            if hp > 1.5 and dur < 0.8:
                labels.insert(0, "whip pan")
            # layer analysis
            layers = pf.get("_layers", {})
            lay = [layers[i] for i in range(i0, i1 + 1) if i in layers]
            layer_info = None
            if lay and dom in ("horizontal", "vertical"):
                allv = np.concatenate(lay)
                hist, edges = np.histogram(allv, bins=24, range=(-1.2, 1.2))
                peaks = [i for i in range(1, 23) if hist[i] >= hist[i - 1] and hist[i] > hist[i + 1]
                         and hist[i] > 0.06 * hist.sum()]
                if hist[0] > hist[1] and hist[0] > 0.06 * hist.sum():
                    peaks = [0] + peaks
                if hist[23] > hist[22] and hist[23] > 0.06 * hist.sum():
                    peaks.append(23)
                ratios = [rnd((edges[i] + edges[i + 1]) / 2, 2) for i in peaks]
                opp = any(r < -0.15 for r in ratios) and any(r > 0.15 for r in ratios)
                layer_info = {"speed_layers_relative": ratios, "layer_count": len(peaks),
                              "opposite_directions": bool(opp),
                              "note": "point speeds normalised by the fastest layer (95th pct)"}
                if len(peaks) >= 2 and not opp:
                    labels.append(f"layer parallax / 2.5D ({len(peaks)} speed layers)")
                if opp and "horizontal" in present:
                    labels.append("orbit / arc candidate (fore- and background move in opposite directions)")
            # easing of dominant component (fastest layer when several parallax layers exist,
            # because the whole-frame estimate can jump between layers)
            series = {"horizontal": cx, "vertical": cy, "zoom": cz, "roll": cr}[dom]
            if layer_info and layer_info["layer_count"] >= 2 and dom in ("horizontal", "vertical"):
                fl = pf["_fast"]["fast_layer_dx" if dom == "horizontal" else "fast_layer_dy"]
                series = np.cumsum(fl[i0:i1 + 1])
                layer_info["easing_series"] = "fastest layer (90th percentile point speed)"
            fit = fit_curve(np.concatenate([[0.0], series]))
            speed_series = {"horizontal": np.abs(tx[seg]), "vertical": np.abs(ty[seg]),
                            "zoom": np.abs(zr[seg]), "roll": np.abs(rr[seg])}[dom]
            pk = int(np.argmax(smooth(speed_series, 3)))
            if reliable < 0.5:
                element_segs.append({
                    "scene": sc["scene"], "start_time": rnd(times[i0], 4), "end_time": rnd(times[i1], 4),
                    "start_tc": tc(times[i0]), "end_tc": tc(times[i1]),
                    "note": "whole-frame motion not measurable (flat/low-texture or dark background); "
                            "the motion belongs to on-screen elements - see object_events / typography",
                    "reliable_fraction": rnd(reliable, 3)})
                continue
            segs.append({
                "scene": sc["scene"],
                "camera_estimate_reliable_fraction": rnd(reliable, 3),
                "start_frame": int(frames[i0]), "end_frame": int(frames[i1]),
                "start_time": rnd(times[i0], 4), "end_time": rnd(times[i1], 4),
                "start_tc": tc(times[i0]), "end_tc": tc(times[i1]),
                "duration_s": rnd(dur, 3),
                "movement": " + ".join(labels) if labels else "minor motion",
                "dominant_component": dom,
                "components_present": present,
                "content_displacement": {"horizontal_frame_widths": rnd(cx[-1], 4),
                                         "vertical_frame_heights": rnd(cy[-1], 4),
                                         "zoom_factor": rnd(math.exp(cz[-1]), 4),
                                         "roll_deg": rnd(cr[-1], 2),
                                         "evidence": "measured (2-D image plane, analysis resolution)"},
                "peak_speed": peak_speed,
                "time_to_peak_speed_s": rnd(times[i0 + pk] - times[i0], 3),
                "acceleration_phase_s": rnd(times[i0 + pk] - times[i0], 3),
                "deceleration_phase_s": rnd(times[i1] - times[i0 + pk], 3),
                "parallax_index_median": rnd(par_seg, 3),
                "min_tracking_inlier_ratio": rnd(min_inl, 3),
                "peak_blur_index": rnd(float(np.max(blur[seg])), 3),
                "layers": layer_info,
                "easing_fit": fit,
                "evidence": "displacement/speed measured; movement type, easing and camera "
                            "interpretation estimated",
            })
    return segs, statics, element_segs


def _mask_stats(m):
    ys, xs = np.nonzero(m)
    if len(xs) < 12:
        return None
    H, W = m.shape
    x0, x1 = np.percentile(xs, [2, 98])
    y0, y1 = np.percentile(ys, [2, 98])
    return ((x0 + x1) / 2 / W, (y0 + y1) / 2 / H, (x1 - x0) / W, (y1 - y0) / H, len(xs) / (W * H),
            x0 / W, x1 / W, y0 / H, y1 / H)


def build_object_events(pf, fps, scenes, frames, segs):
    """Moving elements inside locked-off stretches.

    Activity comes from three-frame differencing; each active stretch is then
    measured against two clean plates (the frame before and the frame after
    the stretch): the element is what differs from BOTH plates. This gives a
    full silhouette (position, size) instead of edge fragments.
    """
    n = len(pf["frame"])
    times = np.array(pf["time"], float)
    fr = np.array(pf["frame"])
    cam = np.zeros(n, bool)
    for sg in segs:
        cam[(fr >= sg["start_frame"]) & (fr <= sg["end_frame"])] = True
    have = np.array([v is not None for v in pf["obj_cx"]]) & ~cam
    events = []
    pad = max(2, int(0.25 * fps))
    scene_of = np.zeros(n, int)
    for sc in scenes:
        scene_of[(fr >= sc["start_frame"]) & (fr <= sc["end_frame"])] = sc["scene"]
    for a, b in merge_runs(runs(have), gap=max(2, int(0.2 * fps))):
        if b - a + 1 < max(3, int(0.08 * fps)):
            continue
        sid = scene_of[a]
        # extend to frames where the picture has stopped changing (clean plates)
        def still(i):
            return float(np.abs(frames[i].astype(np.int16) - frames[i - 1].astype(np.int16)).mean()) < 0.4
        lim = int(1.5 * fps)
        lo, hi = a, b
        while lo > 0 and scene_of[lo - 1] == sid and not cam[lo - 1] and a - lo < lim and \
                (a - lo < pad or not still(lo)):
            lo -= 1
        while hi < n - 1 and scene_of[hi + 1] == sid and not cam[hi + 1] and hi - b < lim and \
                (hi - b < pad or not still(hi + 1)):
            hi += 1
        P0, P1 = frames[lo].astype(np.int16), frames[hi].astype(np.int16)
        D0, D1 = [], []
        for i in range(lo, hi + 1):
            F = frames[i].astype(np.int16)
            D0.append(np.abs(F - P0) > 24)
            D1.append(np.abs(F - P1) > 24)
        # mode: element APPEARS (before-plate is clean), DISAPPEARS (after-plate is clean)
        # or MOVES between two visible poses (intersection of both differences)
        Dp = np.abs(P1 - P0) > 24                      # initial pose U final pose (or one of them)
        inter_max = max(int((d0 & d1).sum()) for d0, d1 in zip(D0, D1))
        ratio = Dp.sum() / max(1, inter_max)
        q = (a - lo) + max(1, (b - a) // 4)            # early in the motion: states differ most
        a0, a1 = int(D0[q].sum()), int(D1[q].sum())
        if ratio > 1.6:
            mode = "moves (both plates)"               # visible at both ends -> two poses
        elif a0 * 1.4 < a1:
            mode = "appears (before-plate)"
        elif a1 * 1.4 < a0:
            mode = "disappears (after-plate)"
        else:
            mode = "moves (both plates)"
        stats = []
        for d0, d1 in zip(D0, D1):
            m = d0 if mode.startswith("appears") else (d1 if mode.startswith("disappears") else d0 & d1)
            if HAVE_CV2:
                m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
            stats.append(_mask_stats(m))
        idx = [i for i, st in enumerate(stats) if st is not None]
        if len(idx) < 4:
            continue
        # an element entering/leaving through a frame edge is partly hidden: anchor its
        # position on the visible opposite edge using the full (unclipped) size
        full_w = max(st[2] for st in stats if st)
        full_h = max(st[3] for st in stats if st)
        e = 0.015
        xl, yl, szl, clipped = [], [], [], 0
        for st in stats:
            if not st:
                xl.append(np.nan); yl.append(np.nan); szl.append(np.nan)
                continue
            cx, cy, w, h, _a, bx0, bx1, by0, by1 = st
            if bx0 < e and bx1 < 1 - e and w < 0.95 * full_w:
                cx, clipped = bx1 - full_w / 2, clipped + 1
            elif bx1 > 1 - e and bx0 > e and w < 0.95 * full_w:
                cx, clipped = bx0 + full_w / 2, clipped + 1
            if by0 < e and by1 < 1 - e and h < 0.95 * full_h:
                cy, clipped = by1 - full_h / 2, clipped + 1
            elif by1 > 1 - e and by0 > e and h < 0.95 * full_h:
                cy, clipped = by0 + full_h / 2, clipped + 1
            xl.append(cx); yl.append(cy)
            szl.append(math.sqrt((full_w if clipped and w < full_w else w) * (full_h if clipped and h < full_h else h)))
        # frames whose mask is empty because the element already sits at its rest pose
        # (identical to a plate): locate it in that plate by template matching
        valid = [i for i, st in enumerate(stats) if st]
        if HAVE_CV2 and valid and mode.startswith("moves"):
            Hh, Ww = frames[lo].shape
            for end_i, plate, rng in ((valid[-1], frames[hi], range(valid[-1] + 1, len(stats))),):
                if not len(rng):
                    continue
                st = stats[end_i]
                bx0, bx1, by0, by1 = (int(st[5] * Ww), int(st[6] * Ww) + 1, int(st[7] * Hh), int(st[8] * Hh) + 1)
                tpl = frames[lo + end_i][by0:by1, bx0:bx1]
                if tpl.shape[0] < 6 or tpl.shape[1] < 6 or tpl.shape[0] >= Hh or tpl.shape[1] >= Ww:
                    continue
                r = cv2.matchTemplate(plate, tpl, cv2.TM_CCOEFF_NORMED)
                _, mv, _, ml = cv2.minMaxLoc(r)
                if mv < 0.5:
                    continue
                rx = (ml[0] + tpl.shape[1] / 2) / Ww
                ry = (ml[1] + tpl.shape[0] / 2) / Hh
                # only trust it if the matched spot is consistent with the visible motion
                if abs(rx - xl[end_i]) > 0.25 or abs(ry - yl[end_i]) > 0.25:
                    continue
                k = rng[-1] if rng[0] > end_i else rng[0]
                xl[k], yl[k], szl[k] = rx, ry, szl[end_i]
        x = pd_fill(np.array(xl, float))
        y = pd_fill(np.array(yl, float))
        sz = pd_fill(np.array(szl, float))
        # motion interval = where position or size is still changing
        dpos = np.hypot(np.diff(x), np.diff(y))
        dsz = np.abs(np.diff(sz))
        moving = (dpos > 0.0012) | (dsz > 0.0012)
        mv = runs(moving)
        if not mv:
            continue
        s0 = mv[0][0]
        s1 = mv[-1][1] + 1
        if s1 - s0 < 3:
            continue
        xs, ys, ss = x[s0:s1 + 1], y[s0:s1 + 1], sz[s0:s1 + 1]
        dx, dy = xs[-1] - xs[0], ys[-1] - ys[0]
        scale = float(ss[-1] / ss[0]) if ss[0] > 1e-3 else float("inf")
        path = float(np.sum(np.hypot(np.diff(xs), np.diff(ys))))
        grow = abs(math.log(max(min(scale, 1e3), 1e-3))) > 0.15
        if max(abs(dx), abs(dy)) < 0.03 and not grow:
            continue
        direction = []
        if abs(dx) > 0.03:
            direction.append("right" if dx > 0 else "left")
        if abs(dy) > 0.03:
            direction.append("down" if dy > 0 else "up")
        g0, g1 = lo + s0, lo + s1
        axis = xs if abs(dx) >= abs(dy) else ys
        kind = []
        if direction:
            kind.append("translate " + "-".join(direction))
        if grow:
            kind.append("scale " + ("up" if scale > 1 else "down"))
        events.append({
            "scene": int(sid), "motion": " + ".join(kind),
            "start_time": rnd(times[g0], 4), "end_time": rnd(times[g1], 4),
            "start_tc": tc(times[g0]), "end_tc": tc(times[g1]),
            "start_frame": int(fr[g0]), "end_frame": int(fr[g1]),
            "duration_s": rnd(times[g1] - times[g0], 3),
            "start_pos": {"x": rnd(xs[0], 3), "y": rnd(ys[0], 3)},
            "end_pos": {"x": rnd(xs[-1], 3), "y": rnd(ys[-1], 3)},
            "direction": "-".join(direction) or "in place",
            "path_length_frame_units": rnd(path, 3),
            "size_ratio_end_vs_start": rnd(scale, 3) if math.isfinite(scale) else "appears from ~0",
            "peak_speed_frames_per_s": rnd(float(np.max(np.hypot(np.diff(xs), np.diff(ys)))) * fps, 3),
            "position_easing": fit_curve(axis) if direction else None,
            "scale_easing": fit_curve(ss) if grow else None,
            "method": "plate difference (locked-off camera), mode: " + mode,
            "evidence": "silhouette position/size measured; easing estimated; boundary approximate",
        })
    return events


def pd_fill(x):
    x = x.copy()
    idx = np.arange(len(x))
    m = ~np.isnan(x)
    if m.sum() == 0:
        return x
    return np.interp(idx, idx[m], x[m])


# ------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--level", default="standard", choices=list(LEVEL_WIDTH))
    ap.add_argument("--flow", default="auto", choices=["auto", "lk", "farneback", "phase"])
    ap.add_argument("--width", type=int)
    ap.add_argument("--segment", nargs=2, type=float, metavar=("START", "END"))
    ap.add_argument("--track", nargs=5, type=float, metavar=("X", "Y", "W", "H", "T"),
                    help="track a region (source pixels) visible at time T")
    a = ap.parse_args()
    wd = Path(a.workdir) if a.workdir else default_workdir(a.video)
    probe = load_probe(wd)
    vw, vh = probe["video"]["display_width"], probe["video"]["display_height"]
    W, H = analysis_size(vw, vh, a.width or LEVEL_WIDTH[a.level])
    fps = probe["video"]["average_fps"] or probe["video"]["nominal_fps_r_frame_rate"] or 25
    flow = a.flow
    if flow == "auto":
        flow = ("farneback" if a.level == "deep" else "lk") if HAVE_CV2 else "phase"
    if not HAVE_CV2 and flow != "phase":
        log("OpenCV not installed -> falling back to phase correlation (translation only). "
            "Install: pip install opencv-python-headless")
        flow = "phase"
    times_all = np.load(wd / "frame_times.npy")
    seg = a.segment or ((probe["analysis_segment"]["start"], probe["analysis_segment"]["end"])
                        if probe.get("analysis_segment") else None)
    off = time_to_index(times_all, seg[0]) if seg else 0
    scenes = read_json(wd / "scenes.json")["scenes"] if (wd / "scenes.json").exists() else \
        [{"scene": 1, "start_frame": 0, "end_frame": len(times_all) - 1,
          "start_time": float(times_all[0]), "end_time": float(times_all[-1])}]
    cut_frames = {s["start_frame"] for s in scenes}

    log(f"motion analysis {W}x{H}, flow={flow}, level={a.level}")
    frames = list(iter_frames(a.video, W, H, "gray",
                              seg[0] if seg else None, (seg[1] - seg[0]) if seg else None))
    n = len(frames)
    times = times_all[off: off + n] if len(times_all) >= off + n else (np.arange(n) + off) / fps
    keys = ["frame", "time", "tx_px", "ty_px", "tx_w_per_s", "ty_h_per_s", "zoom_per_s",
            "roll_deg_per_s", "inlier_ratio", "track_coverage", "luma", "tracked_points", "parallax_index", "blur_energy",
            "blur_index", "blur_aniso_xy", "blur_radial", "blur_direction", "obj_cx", "obj_cy",
            "obj_w", "obj_h", "obj_area", "moving_components"]
    pf = {k: [] for k in keys}
    pairs = [None] * n
    layers = {}
    fast_layer = {"fast_layer_dx": np.zeros(n), "fast_layer_dy": np.zeros(n)}
    for i in range(n):
        fidx = i + off
        pf["frame"].append(int(fidx))
        pf["time"].append(rnd(times[i], 5))
        if i == 0 or fidx in cut_frames:
            pairs[i] = None
            for k in ("tx_px", "ty_px", "tx_w_per_s", "ty_h_per_s", "zoom_per_s", "roll_deg_per_s",
                      "parallax_index"):
                pf[k].append(None)
            pf["inlier_ratio"].append(None)
            pf["track_coverage"].append(None)
            pf["tracked_points"].append(0)
        else:
            r = estimate_pair(frames[i - 1], frames[i], W, H, flow)
            pairs[i] = r
            pf["tx_px"].append(rnd(r["tx"], 3))
            pf["ty_px"].append(rnd(r["ty"], 3))
            pf["tx_w_per_s"].append(rnd(r["tx"] / W * fps, 4))
            pf["ty_h_per_s"].append(rnd(r["ty"] / H * fps, 4))
            pf["zoom_per_s"].append(rnd(math.log(max(r["scale"], 1e-3)) * fps, 4))
            pf["roll_deg_per_s"].append(rnd(r["rot"] * fps, 3))
            pf["inlier_ratio"].append(rnd(r["inlier"], 3))
            pf["track_coverage"].append(rnd(r["coverage"], 3))
            pf["tracked_points"].append(r["points"])
            ps = point_stats(r, W)
            pf["parallax_index"].append(rnd(ps["parallax_index"], 4) if ps else None)
            if ps and len(ps["dx"]) >= 20:
                for key, comp in (("fast_layer_dx", ps["dx"]), ("fast_layer_dy", ps["dy"])):
                    sgn = np.sign(np.median(comp)) or 1.0
                    fast_layer[key][i] = float(sgn * np.percentile(np.abs(comp), 90))
            if ps and ps["med_mag"] > 0.8:
                dom = ps["dx"] if abs(np.median(ps["dx"])) >= abs(np.median(ps["dy"])) else ps["dy"]
                ref = np.percentile(np.abs(dom), 95) + 1e-6
                sign = np.sign(np.median(dom)) or 1
                layers[i] = (dom * sign / ref).astype(np.float32)
        bm = blur_metrics(frames[i])
        pf["luma"].append(rnd(float(frames[i].mean()) / 255, 4))
        pf["blur_energy"].append(bm["energy"])
        pf["blur_aniso_xy"].append(rnd(bm["aniso_xy"], 4))
        pf["blur_radial"].append(rnd(bm["radial"], 4))
        if i % 100 == 0:
            log(f"  {i}/{n}")
    # object masks (needs prev & next inside the same shot)
    for i in range(n):
        ok = 0 < i < n - 1 and pairs[i] is not None and pairs[i + 1] is not None
        res, cnt = (object_mask(frames[i - 1], frames[i], frames[i + 1], pairs[i]["M"],
                                pairs[i + 1]["M"]) if ok else (None, 0))
        if res:
            for k, v in zip(("obj_cx", "obj_cy", "obj_w", "obj_h", "obj_area"), res):
                pf[k].append(rnd(v, 4))
        else:
            for k in ("obj_cx", "obj_cy", "obj_w", "obj_h", "obj_area"):
                pf[k].append(None)
        pf["moving_components"].append(cnt)
    # blur index relative to the sharpest frames of the same scene
    energy = np.array(pf["blur_energy"])
    an = np.array(pf["blur_aniso_xy"], float)
    ra = np.array(pf["blur_radial"], float)
    fr = np.array(pf["frame"])
    bidx = np.zeros(n)
    bdir = [""] * n
    for sc in scenes:
        m = (fr >= sc["start_frame"]) & (fr <= sc["end_frame"])
        if not m.any():
            continue
        e = energy[m]
        ref = np.percentile(e, 90) + 1e-9
        bidx[m] = np.clip(1 - e / ref, 0, 1)
        base_an = np.median(an[m][e >= np.percentile(e, 60)]) if m.sum() > 3 else 0
        base_ra = np.median(ra[m][e >= np.percentile(e, 60)]) if m.sum() > 3 else 0
        for j in np.nonzero(m)[0]:
            if bidx[j] < 0.15:
                bdir[j] = "sharp"
                continue
            dan, dra = an[j] - base_an, ra[j] - base_ra
            if dra > 0.08 and abs(dan) < 0.25:
                bdir[j] = "radial (zoom-like)"
            elif dra < -0.08 and abs(dan) < 0.25:
                bdir[j] = "rotational"
            elif dan > 0.12:
                bdir[j] = "horizontal"
            elif dan < -0.12:
                bdir[j] = "vertical"
            else:
                bdir[j] = "isotropic (defocus or omni-directional)"
    pf["blur_index"] = [rnd(x, 4) for x in bidx]
    pf["blur_direction"] = bdir
    pf["blur_energy"] = [rnd(x, 2) for x in energy]

    pf_internal = dict(pf)
    pf_internal["_layers"] = layers
    pf_internal["_fast"] = fast_layer
    segs, statics, element_segs = build_camera_segments(pf_internal, scenes, fps, W)
    objs = build_object_events(pf, fps, scenes, frames, segs)

    # blur vs speed relationship per scene
    blur_rel = []
    speed = np.hypot(np.nan_to_num(np.array(pf["tx_w_per_s"], float)),
                     np.nan_to_num(np.array(pf["ty_h_per_s"], float)))
    speed = speed + np.abs(np.nan_to_num(np.array(pf["zoom_per_s"], float))) * 0.5
    for sc in scenes:
        m = (fr >= sc["start_frame"]) & (fr <= sc["end_frame"])
        if m.sum() < 8:
            continue
        s, b = speed[m], bidx[m]
        if np.std(s) < 1e-4 or np.std(b) < 1e-4:
            corr = None
        else:
            corr = float(np.corrcoef(s, b)[0, 1])
        blurry = b > 0.3
        dirs = [bdir[j] for j in np.nonzero(m)[0] if bdir[j] not in ("", "sharp")]
        common = max(set(dirs), key=dirs.count) if dirs else None
        if corr is not None and corr > 0.6:
            interp = "blur rises with speed - consistent with shutter-based (optical or rendered) motion blur"
        elif blurry.any() and (corr is None or corr < 0.3):
            interp = ("blur present without matching speed - stylistic/applied blur, defocus, or blur "
                      "on a moving object not captured by global motion")
        else:
            interp = "little or no motion blur measured"
        blur_rel.append({"scene": sc["scene"], "speed_blur_correlation": rnd(corr, 3),
                         "frames_with_blur_index_gt_0.3": int(blurry.sum()),
                         "peak_blur_index": rnd(b.max(), 3), "dominant_blur_direction": common,
                         "interpretation": interp,
                         "evidence": "blur index measured (gradient energy vs sharpest frames of "
                                     "the scene); origin is an estimate"})

    out = {
        "analysis_size": [W, H], "flow_method": flow, "level": a.level, "fps": fps,
        "units": {"tx_w_per_s": "frame widths per second of CONTENT motion (camera moves opposite)",
                  "zoom_per_s": "log scale change per second (+ = content grows = push in)",
                  "roll_deg_per_s": "degrees per second, + = clockwise in image coords",
                  "parallax_index": "median residual after similarity fit / median motion (0 = flat)",
                  "blur_index": "0 sharp .. 1 fully smeared relative to the scene's sharpest frames"},
        "limitations": [
            "2-D image-plane measurement; no focal length, sensor or 3-D path is recovered",
            "pan vs truck and zoom vs dolly are separated by parallax evidence only",
            "large foreground objects can dominate the global motion estimate",
            "shutter angle is not inferred; blur origin is a qualitative estimate",
            "object track uses motion masks - box/centroid are approximate",
        ],
        "camera_segments": segs,
        "static_shots": statics,
        "element_motion_without_camera": element_segs,
        "object_events": objs,
        "blur_analysis": blur_rel,
        "per_frame": pf,
    }
    if a.track:
        x, y, w, h, t0 = a.track
        si = time_to_index(times, t0)
        tr = track_roi(frames, si, (x, y, w, h), W, H, W / vw, H / vh)
        if tr:
            ks = sorted(tr)
            xs = [tr[k][0] for k in ks]
            ys = [tr[k][1] for k in ks]
            ss = [tr[k][2] for k in ks]
            out["roi_track"] = {
                "start_time": rnd(times[ks[0]], 4), "end_time": rnd(times[ks[-1]], 4),
                "samples": [{"time": rnd(times[k], 4), "frame": int(k + off), "x": rnd(tr[k][0], 4),
                             "y": rnd(tr[k][1], 4), "scale": rnd(tr[k][2], 4), "match": rnd(tr[k][3], 3)}
                            for k in ks],
                "x_easing": fit_curve(xs) if np.ptp(xs) > 0.02 else None,
                "y_easing": fit_curve(ys) if np.ptp(ys) > 0.02 else None,
                "scale_easing": fit_curve(ss) if np.ptp(ss) > 0.04 else None,
                "evidence": "measured template match; easing estimated"}
    write_json(wd / "motion.json", out)
    print(f"camera segments: {len(segs)} | static shots: {len(statics)} | object events: {len(objs)}")
    for s in segs:
        ef = s["easing_fit"]["best_family"] if s["easing_fit"] else "-"
        print(f"  {s['start_tc']} -> {s['end_tc']}  {s['movement']}  [ease ~ {ef}]")
    print(f"-> {wd / 'motion.json'}")


if __name__ == "__main__":
    main()
