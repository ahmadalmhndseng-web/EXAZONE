#!/usr/bin/env python3
"""47.2 / 47.5 / 47.8 - SCENE DETECTION, TRANSITION FORENSICS, COMPOSITION.

Pass 1 (pixels only):
  * hard cuts            - isolated spikes in colour-histogram and pixel change
  * flash / insert frames- two cuts <= 2 frames apart
  * fades / dips         - luma runs towards black or white
  * gradual transitions  - sustained change whose end-points differ; each is
                           tested against a dissolve model (M = (1-a)A + aB) and
                           a wipe/mask model (each pixel is either A or B)
  * possible match cuts  - hard cut whose coarse edge layout is preserved
  * per-scene composition- palette, luma, contrast, edge centroid, negative
                           space, symmetry, thirds placement (proxies)

Pass 2 (--refine, needs motion.json from analyze_motion.py):
  re-labels motion-driven transitions (whip pan, zoom, push/slide) and flags
  motion-matched cuts using the global-motion estimate on both sides.

Usage:
  python3 detect_scenes.py VIDEO [--workdir DIR] [--width 160] [--refine]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import (analysis_size, default_workdir, iter_frames, load_probe, log,  # noqa: E402
                          mad, read_json, rnd, runs, merge_runs, smooth, tc, time_to_index,
                          write_json)


# ------------------------------------------------------------------ signals
def hist_rgb(f: np.ndarray, bins: int = 8) -> np.ndarray:
    q = (f // (256 // bins)).astype(np.int32)
    idx = q[..., 0] * bins * bins + q[..., 1] * bins + q[..., 2]
    h = np.bincount(idx.ravel(), minlength=bins ** 3).astype(np.float64)
    return h / h.sum()


def gray(f: np.ndarray) -> np.ndarray:
    return (0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]).astype(np.float32)


def lap_var(g: np.ndarray) -> float:
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    return float(lap.var())


def edge_map(g: np.ndarray) -> np.ndarray:
    gx = np.abs(np.diff(g, axis=1))[:-1, :]
    gy = np.abs(np.diff(g, axis=0))[:, :-1]
    return gx + gy


def coarse(m: np.ndarray, gh: int = 6, gw: int = 8) -> np.ndarray:
    h, w = m.shape
    m = m[: h - h % gh, : w - w % gw]
    return m.reshape(gh, m.shape[0] // gh, gw, m.shape[1] // gw).mean(axis=(1, 3))


# ------------------------------------------------------------------ composition
def kmeans_palette(f: np.ndarray, k: int = 5, iters: int = 12) -> list[dict]:
    px = f.reshape(-1, 3).astype(np.float32)
    rng = np.random.default_rng(0)
    if len(px) > 6000:
        px = px[rng.choice(len(px), 6000, replace=False)]
    cent = px[rng.choice(len(px), k, replace=False)]
    for _ in range(iters):
        d = ((px[:, None, :] - cent[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            if np.any(lab == j):
                cent[j] = px[lab == j].mean(0)
    share = np.bincount(lab, minlength=k) / len(lab)
    order = np.argsort(-share)
    return [{"hex": "#%02x%02x%02x" % tuple(int(c) for c in cent[j]), "share": rnd(share[j], 3)}
            for j in order]


@np.errstate(invalid="ignore", divide="ignore")
def composition(f: np.ndarray) -> dict:
    g = gray(f)
    e = edge_map(g)
    h, w = e.shape
    tot = e.sum() + 1e-9
    ys, xs = np.mgrid[0:h, 0:w]
    cx, cy = float((e * xs).sum() / tot / w), float((e * ys).sum() / tot / h)
    c = coarse(e, 8, 8)
    neg = float((c < 0.25 * c.mean()).mean())
    mirror = np.fliplr(g)
    sym = float(np.corrcoef(g.ravel(), mirror.ravel())[0, 1])
    thirds = [(1 / 3, 1 / 3), (2 / 3, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 2 / 3), (0.5, 0.5)]
    dists = [((cx - a) ** 2 + (cy - b) ** 2) ** 0.5 for a, b in thirds]
    nearest = ["upper-left third", "upper-right third", "lower-left third", "lower-right third",
               "centre"][int(np.argmin(dists))]
    hsv_s = (f.max(-1).astype(float) - f.min(-1)) / (f.max(-1).astype(float) + 1e-6)
    grid3 = coarse(e, 3, 3)
    return {
        "evidence": "measured proxies on a downscaled frame (not semantic understanding)",
        "mean_luma": rnd(g.mean() / 255, 3),
        "contrast_std": rnd(g.std() / 255, 3),
        "mean_saturation": rnd(hsv_s.mean(), 3),
        "palette": kmeans_palette(f),
        "visual_weight_centroid": {"x": rnd(cx, 3), "y": rnd(cy, 3)},
        "weight_nearest_anchor": nearest,
        "negative_space_fraction": rnd(neg, 3),
        "left_right_symmetry": rnd(sym, 3),
        "edge_density_3x3": [[rnd(v / (grid3.max() + 1e-9), 2) for v in row] for row in grid3],
        "key": "high-key" if g.mean() > 150 else ("low-key" if g.mean() < 80 else "mid-key"),
    }


# ------------------------------------------------------------------ transitions
def classify_gradual(frames, a, b):
    """Classify frames a..b given endpoints A=frames[a-1], B=frames[b+1]."""
    A = gray(frames[a - 1]).astype(np.float64)
    B = gray(frames[b + 1]).astype(np.float64)
    D = B - A
    dd = float((D ** 2).sum()) + 1e-9
    alphas, resid, wipe_frac, ab_frac, masks = [], [], [], [], []
    lum = []
    for i in range(a, b + 1):
        M = gray(frames[i]).astype(np.float64)
        lum.append(M.mean() / 255)
        al = float(((M - A) * D).sum() / dd)
        alphas.append(al)
        r = M - (A + al * D)
        resid.append(float((r ** 2).sum() / dd))
        dA, dB = np.abs(M - A), np.abs(M - B)
        diff_px = np.abs(D) > 25
        if diff_px.sum() > 20:
            nearA = (dA < 12) & diff_px
            nearB = (dB < 12) & diff_px
            ab_frac.append(float((nearA | nearB).sum() / diff_px.sum()))
            wipe_frac.append(float(nearB.sum() / diff_px.sum()))
            masks.append(nearB & diff_px)
        else:
            ab_frac.append(0.0)
            wipe_frac.append(0.0)
            masks.append(None)
    alphas = np.array(alphas)
    resid = np.array(resid)
    ab = np.array(ab_frac)
    wf = np.array(wipe_frac)
    lum = np.array(lum)
    endl = (gray(frames[a - 1]).mean() / 255, gray(frames[b + 1]).mean() / 255)
    info = {"alpha_curve": [rnd(x, 3) for x in alphas], "dissolve_residual": rnd(resid.mean(), 4),
            "pixels_explained_by_A_or_B": rnd(ab.mean(), 3)}
    mono = np.all(np.diff(alphas) > -0.08)
    if lum.min() < 0.06 and min(endl) > lum.min() + 0.05:
        return "dip to black", info, 0.8
    if lum.max() > 0.94 and max(endl) < lum.max() - 0.05:
        return "dip to white / flash", info, 0.75
    if resid.mean() < 0.06 and mono and alphas[0] < 0.6 and alphas[-1] > 0.4:
        if ab.mean() > 0.85 and np.ptp(wf) > 0.4:
            pass  # wipe also explains it; decide below
        else:
            return "cross dissolve", info, 0.85 if resid.mean() < 0.03 else 0.65
    if ab.mean() > 0.80 and np.all(np.diff(wf) > -0.05) and np.ptp(wf) > 0.3:
        # wipe/mask reveal: direction from where B appears first
        good = [m for m in masks if m is not None and 0.1 < m.mean() < 0.9]
        direction, shape = "unknown", "mask"
        if good:
            m = good[len(good) // 2].astype(float)
            h, w = m.shape
            cols, rows = m.mean(0), m.mean(1)
            ys, xs = np.mgrid[0:h, 0:w]
            cy, cx = (m * ys).sum() / m.sum() / h, (m * xs).sum() / m.sum() / w
            col_step = np.ptp(cols)
            row_step = np.ptp(rows)
            if col_step > 0.6 and col_step >= row_step:
                direction = "left-to-right" if cols[: w // 3].mean() > cols[-w // 3:].mean() else "right-to-left"
                shape = "linear wipe"
            elif row_step > 0.6:
                direction = "top-to-bottom" if rows[: h // 3].mean() > rows[-h // 3:].mean() else "bottom-to-top"
                shape = "linear wipe"
            elif abs(cx - 0.5) < 0.15 and abs(cy - 0.5) < 0.15:
                centre = m[h // 3: 2 * h // 3, w // 3: 2 * w // 3].mean()
                edge = np.concatenate([m[:, : w // 8].ravel(), m[:, -w // 8:].ravel()]).mean()
                shape, direction = ("iris / radial reveal", "centre-out") if centre > edge else \
                    ("iris close", "outside-in")
            else:
                shape = "shape/mask reveal"
                direction = f"B-region centroid at ({cx:.2f},{cy:.2f})"
        info["mask_shape"] = shape
        info["direction"] = direction
        return "mask reveal / wipe", info, 0.75
    return "motion/complex transition (needs --refine)", info, 0.35


# ------------------------------------------------------------------ main
def detect(video, wd: Path, width: int, seg):
    probe = load_probe(wd)
    vw, vh = probe["video"]["display_width"], probe["video"]["display_height"]
    W, H = analysis_size(vw, vh, width)
    times_all = np.load(wd / "frame_times.npy")
    fps = probe["video"]["average_fps"] or probe["video"]["nominal_fps_r_frame_rate"] or 25
    start, dur, off = None, None, 0
    if seg:
        start, dur = seg[0], seg[1] - seg[0]
        off = time_to_index(times_all, seg[0])
    log(f"decoding at {W}x{H} for scene analysis ...")
    frames = list(iter_frames(video, W, H, "rgb24", start, dur))
    n = len(frames)
    if n < 3:
        raise SystemExit("too few frames decoded")
    if len(times_all) >= off + n:
        times = times_all[off: off + n]
    else:
        log("timestamp table shorter than decoded frames; using index/fps")
        times = (np.arange(n) + off) / fps
    grays = [gray(f) for f in frames]
    hists = [hist_rgb(f) for f in frames]
    dpix = np.zeros(n)
    dhist = np.zeros(n)
    luma = np.array([g.mean() / 255 for g in grays])
    sharp = np.array([lap_var(g) for g in grays])
    for i in range(1, n):
        dpix[i] = np.abs(grays[i] - grays[i - 1]).mean() / 255
        dhist[i] = 0.5 * np.abs(hists[i] - hists[i - 1]).sum()

    # ---- hard cuts: peaks of a combined change score; a cut may span 2 frames
    # (a blended frame at the cut is common with motion blur / frame blending)
    cs = dhist + 2 * dpix
    cuts = []
    used = set()
    for i in range(1, n):
        lo, hi = max(1, i - 3), min(n, i + 4)
        if cs[i] < cs[lo:hi].max() or i in used:
            continue
        i0, i1 = i, i
        nxt = cs[i + 1] if i + 1 < n else -1
        prv = cs[i - 1] if i - 1 >= 1 else -1
        if max(nxt, prv) > 0.4 * cs[i]:
            if nxt >= prv:
                i1 = i + 1
            else:
                i0 = i - 1
        out = [j for j in list(range(i0 - 4, i0)) + list(range(i1 + 1, i1 + 5)) if 0 < j < n]
        nb_c = max([cs[j] for j in out] or [0])
        nb_h = max([dhist[j] for j in out] or [0])
        pk_h, pk_p = float(dhist[i0:i1 + 1].max()), float(dpix[i0:i1 + 1].max())
        e = min(n - 1, i1 + 1) if i1 > i0 else i1
        across_h = float(0.5 * np.abs(hists[i0 - 1] - hists[e]).sum())
        across_p = float(np.abs(grays[i0 - 1] - grays[e]).mean() / 255)
        iso = (cs[i] > 2.5 * nb_c + 0.05) or (pk_h > 0.3 and pk_h > 3.0 * nb_h)
        if not iso or (across_h < 0.15 and across_p < 0.06) or cs[i] < 0.2:
            continue
        used.update(range(i0, i1 + 1))
        cf = i0 if i1 == i0 or dhist[i0] >= 0.5 * dhist[i1] else i1   # first frame with new content
        ctx = [dpix[j] for j in out]
        fast_ctx = float(np.median(ctx)) if ctx else 0.0
        ea, eb = coarse(edge_map(grays[i0 - 1])), coarse(edge_map(grays[e]))
        corr = float(np.corrcoef(ea.ravel(), eb.ravel())[0, 1]) if ea.std() > 0 and eb.std() > 0 else 0.0
        conf = min(1.0, 0.5 + pk_h * 0.5 + pk_p * 2)
        cuts.append({"frame": int(cf + off), "time": rnd(times[cf], 4), "tc": tc(times[cf]),
                     "change_frames": int(i1 - i0 + 1),
                     "blended_cut_frame": bool(i1 > i0),
                     "hist_change": rnd(pk_h, 3), "pixel_change": rnd(pk_p, 3),
                     "surrounding_motion": rnd(fast_ctx, 3),
                     "inside_fast_motion": bool(fast_ctx > 0.05),
                     "edge_layout_correlation": rnd(corr, 3),
                     "possible_match_cut": bool(corr > 0.6),
                     "confidence": rnd(conf, 2), "evidence": "measured"})
    cut_idx = {c["frame"] - off for c in cuts}

    # ---- flash / insert frames
    flashes = []
    for c1, c2 in zip(cuts, cuts[1:]):
        if c2["frame"] - c1["frame"] <= 2:
            flashes.append({"start_frame": c1["frame"], "end_frame": c2["frame"] - 1,
                            "time": c1["time"], "frames": c2["frame"] - c1["frame"]})

    # ---- gradual transitions: window test
    # For a window [i-k, i+k] with end-point difference E:
    #   dissolve -> middle frame ~ average of end points      (R/E small)
    #   wipe     -> middle frame is pixel-wise either A or B  (Wm/E small)
    #   camera/object motion satisfies neither.
    G = np.stack(grays).astype(np.float32) / 255.0
    cand_windows = []
    for k in (3, 6, 12, 20):
        for i in range(k, n - k):
            A, B, M = G[i - k], G[i + k], G[i]
            E = float(np.abs(B - A).mean())
            if E < 0.035:
                continue
            biggest_step = float(dpix[i - k + 1: i + k + 1].max())
            if biggest_step > 0.55 * E:
                continue  # one frame carries the change -> a cut, not gradual
            if min(A.mean(), B.mean(), M.mean()) < 0.05:
                continue  # fades to/from black are reported as fades
            dm = np.abs(B - A) > 0.08
            if dm.mean() < 0.25:
                continue  # local change (a text/element fade), not a frame transition
            R = float(np.abs(M - 0.5 * (A + B)).mean()) / E
            if R < 0.15:
                cand_windows.append((i, k, "dissolve", R))
                continue
            near = np.minimum(np.abs(M - A), np.abs(M - B)) < 0.04
            match = float(near[dm].mean())
            if match > 0.9:
                nb = (np.abs(M - B) < 0.04) & dm
                cells = coarse(nb.astype(np.float32), 6, 6) / np.maximum(coarse(dm.astype(np.float32), 6, 6), 1e-6)
                coherent = float(np.mean(np.minimum(cells, 1 - np.clip(cells, 0, 1)))) < 0.12
                if coherent and 0.1 < nb.sum() / dm.sum() < 0.9:
                    cand_windows.append((i, k, "wipe", 1 - match))
    transitions = []
    if cand_windows:
        centres = sorted(cand_windows)
        groups, cur = [], [centres[0]]
        for c in centres[1:]:
            if c[0] - cur[-1][0] <= 3:
                cur.append(c)
            else:
                groups.append(cur)
                cur = [c]
        groups.append(cur)
        for g in groups:
            kmax = max(c[1] for c in g)
            ci = int(round(np.median([c[0] for c in g if c[1] == kmax])))
            a0, b0 = max(1, ci - kmax - 2), min(n - 2, ci + kmax + 2)
            A, B = G[a0 - 1], G[b0 + 1]
            D = B - A
            dd = float((D ** 2).sum()) + 1e-9
            al = np.array([float(((G[j] - A) * D).sum() / dd) for j in range(a0, b0 + 1)])
            # walk outwards from the alpha=0.5 crossing while alpha keeps changing
            m = int(np.argmin(np.abs(al - 0.5)))
            lo_i = m
            while lo_i > 0 and al[lo_i - 1] < al[lo_i] - 0.01 and al[lo_i - 1] > 0.02:
                lo_i -= 1
            hi_i = m
            while hi_i < len(al) - 1 and al[hi_i + 1] > al[hi_i] + 0.01 and al[hi_i + 1] < 0.98:
                hi_i += 1
            if hi_i - lo_i < 1:
                continue
            a, b = a0 + lo_i, a0 + hi_i
            if any(a <= c <= b for c in cut_idx):
                continue
            kind, info, conf = classify_gradual(frames, a, b)
            pre = luma[max(0, a - 3): a]
            post = luma[b + 1: b + 4]
            if len(pre) and pre.min() < 0.06 and luma[b] > 0.06:
                kind, conf = "fade in (from black)", 0.85
            elif len(post) and post.min() < 0.06 and luma[a] > 0.06:
                kind, conf = "fade out (to black)", 0.85
            elif len(pre) and pre.min() > 0.94:
                kind, conf = "fade in (from white)", 0.8
            elif len(post) and post.min() > 0.94:
                kind, conf = "fade out (to white)", 0.8
            if kind.startswith("motion"):
                kind = "dissolve-like" if g[0][2] == "dissolve" else "wipe-like"
                conf = 0.4
            info["window_test"] = {"model": g[0][2], "score": rnd(min(c[3] for c in g), 3)}
            bnd = a + int(np.argmin(np.abs(al[a - a0: b - a0 + 1] - 0.5)))
            transitions.append({
                "type": kind, "start_frame": int(a + off), "end_frame": int(b + off),
                "start_time": rnd(times[a], 4), "end_time": rnd(times[b], 4),
                "start_tc": tc(times[a]), "end_tc": tc(times[b]),
                "duration_s": rnd(times[b] - times[a] + 1 / fps, 4),
                "duration_frames": int(b - a + 1),
                "boundary_frame": int(bnd + off),
                "endpoint_change": rnd(float(np.abs(G[a - 1] - G[b + 1]).mean()), 3),
                "details": info, "confidence": rnd(conf, 2),
                "evidence": "measured change signals; type is an estimated classification"})
    # cuts inside fast motion become candidate motion-masked transitions (resolved by --refine)
    for c in cuts:
        c["inside_transition"] = False
        if c["inside_fast_motion"]:
            ci = c["frame"] - off
            a = ci
            while a > 1 and dpix[a - 1] > 0.05:
                a -= 1
            b = ci
            while b < n - 2 and dpix[b + 1] > 0.05:
                b += 1
            transitions.append({
                "type": "motion-masked cut (needs --refine)", "start_frame": int(a + off),
                "end_frame": int(b + off), "start_time": rnd(times[a], 4), "end_time": rnd(times[b], 4),
                "start_tc": tc(times[a]), "end_tc": tc(times[b]),
                "duration_s": rnd(times[b] - times[a] + 1 / fps, 4), "duration_frames": int(b - a + 1),
                "boundary_frame": int(c["frame"]), "endpoint_change": None,
                "details": {"hidden_cut_frame": int(c["frame"])}, "confidence": 0.4,
                "evidence": "cut measured; surrounding fast motion measured; type needs --refine"})
    transitions.sort(key=lambda t: t["start_frame"])

    # ---- fades (scene start/end to black/white)
    fades = []
    for kind, mask in (("black", luma < 0.05), ("white", luma > 0.95)):
        for a, b in runs(mask):
            if b - a + 1 >= 2 or a == 0 or b == n - 1:
                fades.append({"type": f"{kind} frames", "start_time": rnd(times[a], 4),
                              "end_time": rnd(times[b], 4), "start_frame": int(a + off),
                              "end_frame": int(b + off), "evidence": "measured (mean luma)"})
    # fade ramps into/out of those runs
    for f in fades:
        a = f["start_frame"] - off
        j = a
        while j > 1 and luma[j - 1] > luma[j] + 0.004:
            j -= 1
        if a - j >= 3:
            f["fade_out_from_time"] = rnd(times[j], 4)
            f["fade_out_frames"] = int(a - j)
        b = f["end_frame"] - off
        k = b
        while k < n - 2 and luma[k + 1] > luma[k] + 0.004:
            k += 1
        if k - b >= 3:
            f["fade_in_until_time"] = rnd(times[k], 4)
            f["fade_in_frames"] = int(k - b)

    # ---- scenes
    bounds = sorted({c["frame"] - off for c in cuts} |
                    {t["boundary_frame"] - off for t in transitions if not t["type"].startswith("fade")})
    starts = [0] + [x for x in bounds if 0 < x < n]
    scenes = []
    for k, s in enumerate(starts):
        e = (starts[k + 1] - 1) if k + 1 < len(starts) else n - 1
        mid = (s + e) // 2
        scenes.append({
            "scene": k + 1, "start_frame": int(s + off), "end_frame": int(e + off),
            "start_time": rnd(times[s], 4), "end_time": rnd(times[e], 4),
            "start_tc": tc(times[s]), "end_tc": tc(times[e]),
            "duration_s": rnd(times[e] - times[s] + 1 / fps, 4),
            "representative_frame": int(mid + off),
            "mean_sharpness": rnd(sharp[s: e + 1].mean(), 2),
            "composition": composition(frames[mid]),
        })
    durs = np.array([s["duration_s"] for s in scenes])
    out = {
        "analysis_size": [W, H], "frames_analysed": n, "frame_offset": off, "fps": fps,
        "method": "colour-histogram + pixel-difference change detection on every decoded frame",
        "cuts": cuts, "flash_frames": flashes, "transitions": transitions, "fades": fades,
        "scenes": scenes,
        "editing_rhythm": {
            "scene_count": len(scenes),
            "average_shot_length_s": rnd(durs.mean(), 3),
            "median_shot_length_s": rnd(np.median(durs), 3),
            "shortest_s": rnd(durs.min(), 3), "longest_s": rnd(durs.max(), 3),
            "cuts_per_minute": rnd(len(scenes) / max(1e-6, (times[-1] - times[0] + 1 / fps)) * 60, 2),
            "evidence": "measured",
        },
        "signals": {"time": [rnd(t, 4) for t in times], "pixel_change": [rnd(x, 4) for x in dpix],
                    "hist_change": [rnd(x, 4) for x in dhist], "luma": [rnd(x, 4) for x in luma],
                    "sharpness": [rnd(x, 2) for x in sharp]},
    }
    return out


def refine(wd: Path):
    sc = read_json(wd / "scenes.json")
    mo = read_json(wd / "motion.json")
    pf = mo["per_frame"]
    idx = {f: i for i, f in enumerate(pf["frame"])}
    fps = sc["fps"]

    def window(a, b, key):
        vals = [pf[key][idx[f]] for f in range(a, b + 1) if f in idx and pf[key][idx[f]] is not None]
        return np.array(vals, float)

    for t in sc["transitions"]:
        a, b = t["start_frame"], t["end_frame"]
        tx = window(a, b, "tx_w_per_s")
        ty = window(a, b, "ty_h_per_s")
        zs = window(a, b, "zoom_per_s")
        bl = window(a, b, "blur_index")
        if len(tx) == 0:
            continue
        peak_x, peak_y = float(np.max(np.abs(tx))), float(np.max(np.abs(ty)))
        peak_z = float(np.max(np.abs(zs))) if len(zs) else 0
        blur = float(np.nanmax(bl)) if len(bl) else 0
        t["motion_evidence"] = {"peak_horizontal_speed_frame_widths_per_s": rnd(peak_x, 3),
                                "peak_vertical_speed_frame_heights_per_s": rnd(peak_y, 3),
                                "peak_zoom_rate_per_s": rnd(peak_z, 3), "peak_blur_index": rnd(blur, 3)}
        if not (t["type"].startswith("motion") or "needs --refine" in t["type"]):
            continue
        inl = window(a, b, "inlier_ratio")
        hist_peak = max(sc["signals"]["hist_change"][a - sc["frame_offset"]: b - sc["frame_offset"] + 1] or [0])
        if len(inl) and float(np.min(inl)) > 0.5 and hist_peak < 0.15 and "hidden_cut_frame" not in t["details"]:
            t["type"] = "in-shot camera/object move (not a transition)"
            t["confidence"] = 0.6
            continue
        if max(peak_x, peak_y) > 1.2 and blur > 0.3:
            axis = "horizontal" if peak_x >= peak_y else "vertical"
            sgn = np.sign(tx[np.argmax(np.abs(tx))]) if axis == "horizontal" else np.sign(ty[np.argmax(np.abs(ty))])
            cam = ("camera whips left" if sgn > 0 else "camera whips right") if axis == "horizontal" else \
                ("camera whips up" if sgn > 0 else "camera whips down")
            t["type"] = "whip pan transition"
            t["direction"] = cam + " (content moves opposite)"
            t["confidence"] = 0.7
        elif peak_z > 1.0:
            t["type"] = "zoom transition (" + ("zoom in" if zs[np.argmax(np.abs(zs))] > 0 else "zoom out") + ")"
            t["confidence"] = 0.65
        elif max(peak_x, peak_y) > 0.5:
            t["type"] = "push / slide transition"
            t["direction"] = "content moves " + (("right" if tx[np.argmax(np.abs(tx))] > 0 else "left")
                                                 if peak_x >= peak_y else
                                                 ("down" if ty[np.argmax(np.abs(ty))] > 0 else "up"))
            t["confidence"] = 0.55
        else:
            t["type"] = "morph / complex transition (inspect frames)"
            t["confidence"] = 0.3
    # motion-match across hard cuts
    for c in sc["cuts"]:
        f = c["frame"]
        before = window(f - 4, f - 1, "tx_w_per_s"), window(f - 4, f - 1, "ty_h_per_s")
        after = window(f + 1, f + 4, "tx_w_per_s"), window(f + 1, f + 4, "ty_h_per_s")
        if all(len(x) for x in before + after):
            vb = np.array([before[0].mean(), before[1].mean()])
            va = np.array([after[0].mean(), after[1].mean()])
            nb, na = np.linalg.norm(vb), np.linalg.norm(va)
            if nb > 0.15 and na > 0.15:
                cos = float(vb @ va / (nb * na))
                c["motion_direction_continuity"] = rnd(cos, 3)
                c["possible_motion_match_cut"] = bool(cos > 0.8)
    sc["transitions"] = [t for t in sc["transitions"] if not t["type"].startswith("in-shot")]
    sc["refined_with_motion"] = True
    write_json(wd / "scenes.json", sc)
    return sc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--width", type=int, default=160)
    ap.add_argument("--refine", action="store_true", help="re-classify transitions with motion.json")
    a = ap.parse_args()
    wd = Path(a.workdir) if a.workdir else default_workdir(a.video)
    if a.refine:
        sc = refine(wd)
    else:
        probe = load_probe(wd)
        seg = probe.get("analysis_segment")
        sc = detect(a.video, wd, a.width, (seg["start"], seg["end"]) if seg else None)
        write_json(wd / "scenes.json", sc)
    print(f"scenes: {len(sc['scenes'])} | cuts: {len(sc['cuts'])} | "
          f"transitions: {len(sc['transitions'])} | fades: {len(sc['fades'])}")
    for t in sc["transitions"]:
        print(f"  {t['start_tc']} -> {t['end_tc']}  {t['type']}  ({t['duration_frames']} f)")
    print(f"-> {wd / 'scenes.json'}")


if __name__ == "__main__":
    main()
