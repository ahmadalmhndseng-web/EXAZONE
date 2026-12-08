#!/usr/bin/env python3
"""47.7 KINETIC TYPOGRAPHY FORENSICS.

Finds text-like regions on every frame (classical detector: strong-edge
blocks whose glyph components share a baseline and a consistent height),
links them over time into text tracks, and measures per track:

  first appearance, fully-revealed time, exit start, last appearance,
  reveal unit (character / word / line / whole) and stagger interval,
  entry/exit direction, scale change, letter-spacing (tracking) change,
  opacity proxy (text-vs-background contrast) and its easing,
  position, alignment, approximate weight class, reading (hold) duration.

The text CONTENT is read only if Tesseract OCR is installed
(`pytesseract` + `tesseract`). Fonts are never identified - only a weight
class and a "serif/sans: verify visually" note are given.

Requires OpenCV (pip install opencv-python-headless).

Usage:
  python3 analyze_typography.py VIDEO [--workdir DIR] [--width 480] [--segment S E]
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import (HAVE_CV2, analysis_size, cv2, default_workdir, die, iter_frames,  # noqa: E402
                          load_probe, log, read_json, rnd, tc, time_to_index, write_json)
from nexad_common import runs as _runs  # noqa: E402
from curve_fit import fit_curve  # noqa: E402

try:
    import pytesseract  # type: ignore
    HAVE_OCR = shutil.which("tesseract") is not None
except Exception:
    HAVE_OCR = False


def glyphs_in_box(g, box):
    x, y, w, h = box
    H, W = g.shape
    pad = max(2, int(0.25 * h))
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    crop = g[y0:y1, x0:x1]
    if crop.size < 30:
        return None
    _, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if (bw > 0).mean() > 0.5:          # text = minority class of the padded crop
        bw = 255 - bw
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
    comps = []
    for i in range(1, n):
        cx0, cy0, cw, ch, ca = st[i]
        if ch < 0.35 * h or ch > 1.3 * h or ca < 6:
            continue
        if cx0 == 0 or cy0 == 0 or cx0 + cw >= crop.shape[1] or cy0 + ch >= crop.shape[0]:
            continue  # touches the padded border -> background, not a glyph
        comps.append((i, st[i]))
    if not comps:
        return None
    hs = np.array([c[1][cv2.CC_STAT_HEIGHT] for c in comps], float)
    ws = np.array([c[1][cv2.CC_STAT_WIDTH] for c in comps], float)
    bottoms = np.array([c[1][cv2.CC_STAT_TOP] + c[1][cv2.CC_STAT_HEIGHT] for c in comps], float)
    tops = np.array([c[1][cv2.CC_STAT_TOP] for c in comps], float)
    hmed = float(np.median(hs))
    align = min(float(np.std(bottoms)), float(np.std(tops))) / max(hmed, 1)
    hcv = float(np.std(hs) / max(np.mean(hs), 1))
    glyph_shape = float(np.mean((ws > 0.12 * hs) & (ws < 1.6 * hs)))
    fills = np.array([c[1][cv2.CC_STAT_AREA] / max(1, c[1][cv2.CC_STAT_WIDTH] * c[1][cv2.CC_STAT_HEIGHT])
                      for c in comps], float)
    diversity = float(np.std(fills) + np.std(ws / np.maximum(hs, 1)))
    means = np.array([float(crop[lab == i].mean()) for i, _ in comps])
    colour_std = float(np.std(means)) / 255
    text_px = np.isin(lab, [i for i, _ in comps])
    fg = crop[text_px]
    bgp = crop[~(bw > 0)]
    contrast = abs(float(fg.mean()) - float(bgp.mean())) / 255 if len(fg) and len(bgp) else 0
    dist = cv2.distanceTransform(text_px.astype(np.uint8), cv2.DIST_L2, 3)
    stroke = 2 * float(np.median(dist[dist > 0])) if (dist > 0).any() else 0
    return {"n": len(comps), "align": align, "hcv": hcv, "hmed": hmed, "contrast": contrast,
            "glyph_shape": glyph_shape, "colour_std": colour_std, "diversity": diversity,
            "stroke_ratio": stroke / max(hmed, 1),
            "text_bright": bool(fg.mean() > bgp.mean()) if len(fg) and len(bgp) else None}


def _line_groups(boxes):
    """Group raw edge blocks that sit on the same text line."""
    boxes = sorted(boxes, key=lambda b: b[0])
    lines = []
    for b in boxes:
        x, y, w, h = b
        for L in lines:
            lx, ly, lw, lh = L["box"]
            vo = min(y + h, ly + lh) - max(y, ly)
            gap = x - (lx + lw)
            if vo > 0.6 * min(h, lh) and max(h, lh) / max(1, min(h, lh)) < 1.6 and gap < 1.5 * max(h, lh):
                x0, y0 = min(lx, x), min(ly, y)
                x1, y1 = max(lx + lw, x + w), max(ly + lh, y + h)
                L["box"] = (x0, y0, x1 - x0, y1 - y0)
                L["parts"] += 1
                break
        else:
            lines.append({"box": b, "parts": 1})
    return lines


def detect_frame(g, W, H):
    grad = cv2.morphologyEx(g, cv2.MORPH_GRADIENT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    m = (grad > 45).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, W // 45), 3)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    raw = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if h < 0.02 * H or h > 0.4 * H or w < 0.01 * W or w > 0.98 * W or a / (w * h) < 0.15:
            continue
        raw.append((int(x), int(y), int(w), int(h)))
    out = []
    for L in _line_groups(raw):
        gi = glyphs_in_box(g, L["box"])
        if not gi:
            continue
        clean = (gi["align"] < 0.1 and gi["hcv"] < 0.3 and gi["colour_std"] < 0.07 and gi["glyph_shape"] > 0.7
                 and (gi["n"] < 3 or gi["diversity"] > 0.08))   # letters differ; stripes/windows do not
        if gi["n"] >= 3 and clean:
            score = min(1.0, 0.5 + 0.08 * gi["n"])
        elif gi["n"] == 2 and clean:
            score = 0.45
        elif gi["glyph_shape"] >= 0.6:
            score = 0.1   # weak: only used to extend an already-confirmed text track
        else:
            continue
        out.append({"box": L["box"], "score": score, "parts": L["parts"], **gi})
    return out


def iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / float(aw * ah + bw * bh - inter + 1e-9)


def near(a, b, W, H):
    """Same text line: vertical overlap and horizontal adjacency/overlap."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    vo = min(ay + ah, by + bh) - max(ay, by)
    if vo < 0.4 * min(ah, bh):
        return False
    gap = max(bx - (ax + aw), ax - (bx + bw))
    return gap < 0.6 * max(ah, bh)


def merge_line(dets, W, H):
    """Merge word/character boxes on the same line into one line box."""
    dets = sorted(dets, key=lambda d: d["box"][0])
    merged = []
    for d in dets:
        for m in merged:
            if near(m["box"], d["box"], W, H):
                x0 = min(m["box"][0], d["box"][0])
                y0 = min(m["box"][1], d["box"][1])
                x1 = max(m["box"][0] + m["box"][2], d["box"][0] + d["box"][2])
                y1 = max(m["box"][1] + m["box"][3], d["box"][1] + d["box"][3])
                m["box"] = (x0, y0, x1 - x0, y1 - y0)
                m["n"] += d["n"]
                m["score"] = max(m["score"], d["score"]) if m["n"] < 2 else max(m["score"], 0.5)
                m["contrast"] = max(m["contrast"], d["contrast"])
                m["parts"] += 1
                break
        else:
            merged.append({**d, "parts": 1})
    return merged


def build_tracks(per_frame, times, W, H, fps, cuts=()):
    cutset = set(cuts)
    tracks = []
    for fi, dets in enumerate(per_frame):
        if fi in cutset:
            for tr in tracks:
                tr["last"] = -10 ** 9      # never link across a scene cut
        for d in dets:
            if d["score"] < 0.45:
                continue
            best, bs = None, 0.0
            for tr in tracks:
                if fi - tr["last"] > max(2, int(0.08 * fps)):
                    continue
                lb = tr["obs"][-1][1]["box"]
                s = iou(lb, d["box"])
                if s < 0.2 and near(lb, d["box"], W, H):
                    s = 0.21
                if s > bs:
                    best, bs = tr, s
            if best is not None and bs >= 0.2:
                best["obs"].append((fi, d))
                best["last"] = fi
            else:
                tracks.append({"obs": [(fi, d)], "last": fi})
    good = []
    for tr in tracks:
        strong = [d for _, d in tr["obs"] if d["score"] >= 0.5]
        span = tr["obs"][-1][0] - tr["obs"][0][0] + 1
        # text must be confirmed as a clean glyph row on several frames
        if len(strong) >= max(3, int(0.1 * fps)) and len(strong) >= 0.3 * len(tr["obs"]) and \
                span >= max(4, int(0.2 * fps)):
            good.append(tr)
    # drop tracks that are a time-and-space subset of a longer one
    keep = []
    for tr in sorted(good, key=lambda t: -len(t["obs"])):
        f0, f1 = tr["obs"][0][0], tr["obs"][-1][0]
        dup = False
        for k in keep:
            k0, k1 = k["obs"][0][0], k["obs"][-1][0]
            if k0 <= f0 and f1 <= k1:
                kb = {fi: d["box"] for fi, d in k["obs"]}
                hits = sum(1 for fi, d in tr["obs"] if fi in kb and iou(kb[fi], d["box"]) > 0.1)
                if hits >= 0.6 * len(tr["obs"]):
                    dup = True
                    break
        if not dup:
            keep.append(tr)
    # pass 2: extend confirmed tracks with weak detections inside their region
    for tr in keep:
        boxes = np.array([d["box"] for _, d in tr["obs"]], float)
        x0, y0 = boxes[:, 0].min(), boxes[:, 1].min()
        x1, y1 = (boxes[:, 0] + boxes[:, 2]).max(), (boxes[:, 1] + boxes[:, 3]).max()
        lh = float(np.median(boxes[:, 3]))
        reg = (x0 - 0.3 * lh, y0 - 1.2 * lh, x1 + 0.3 * lh, y1 + 1.2 * lh)

        def inside(b):
            cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
            return reg[0] <= cx <= reg[2] and reg[1] <= cy <= reg[3]

        hmed_tr = float(np.median([d["hmed"] for _, d in tr["obs"]]))
        pol = [d.get("text_bright") for _, d in tr["obs"]]
        pol = max(set(pol), key=pol.count)

        def inside(b, _inside=inside):
            return _inside(b)

        def pick(fi):
            c = [d for d in per_frame[fi] if inside(d["box"]) and d.get("text_bright") == pol
                 and 0.5 * hmed_tr <= d["hmed"] <= 1.5 * hmed_tr]
            if not c:
                return None
            if len(c) == 1:
                return c[0]
            bx = np.array([d["box"] for d in c], float)
            ux0, uy0 = bx[:, 0].min(), bx[:, 1].min()
            ux1, uy1 = (bx[:, 0] + bx[:, 2]).max(), (bx[:, 1] + bx[:, 3]).max()
            m = dict(max(c, key=lambda d: d["contrast"]))
            m.update(box=(int(ux0), int(uy0), int(ux1 - ux0), int(uy1 - uy0)),
                     n=sum(d["n"] for d in c), parts=sum(d.get("parts", 1) for d in c))
            return m

        first, last = tr["obs"][0][0], tr["obs"][-1][0]
        gap = max(2, int(0.08 * fps))
        def cont(prev, d, backward=False):
            pb, b = prev["box"], d["box"]
            ok = abs((pb[1] + pb[3] / 2) - (b[1] + b[3] / 2)) < 0.8 * lh and d["n"] <= max(prev["n"], 1) + 3
            if backward:   # before the reveal completes, text can only be "less" than later
                ok = ok and d["n"] <= prev["n"] and d["contrast"] <= prev["contrast"] * 1.15 + 0.02
            return ok

        pre, fi, miss, prev = [], first - 1, 0, tr["obs"][0][1]
        while fi >= 0 and miss <= gap and fi + 1 not in cutset:
            d = pick(fi)
            if d is None or not cont(prev, d, backward=True):
                miss += 1
            else:
                pre.append((fi, d))
                prev, miss = d, 0
            fi -= 1
        post, fi, miss, prev = [], last + 1, 0, tr["obs"][-1][1]
        while fi < len(per_frame) and miss <= gap and fi not in cutset:
            d = pick(fi)
            if d is None or not cont(prev, d):
                miss += 1
            else:
                post.append((fi, d))
                prev, miss = d, 0
            fi += 1
        tr["ends_at_cut"] = fi in cutset or fi >= len(per_frame)
        # fill gaps inside the confirmed span too
        have = {fi for fi, _ in tr["obs"]}
        mid = [(fi, pick(fi)) for fi in range(first, last + 1) if fi not in have]
        tr["obs"] = sorted(pre + tr["obs"] + post + [(fi, d) for fi, d in mid if d is not None],
                           key=lambda o: o[0])
    return keep


def analyse_track(tr, frames, times, W, H, fps, off):
    obs = tr["obs"]
    fidx = np.array([o[0] for o in obs])
    n = np.array([o[1]["n"] for o in obs], float)
    con = np.array([o[1]["contrast"] for o in obs], float)
    bx = np.array([o[1]["box"] for o in obs], float)
    cx = (bx[:, 0] + bx[:, 2] / 2) / W
    cy = (bx[:, 1] + bx[:, 3] / 2) / H
    hh = bx[:, 3] / H
    ww = bx[:, 2] / W
    nmax = float(np.percentile(n, 90))
    # hold = longest run of frames that are complete (glyphs, contrast) and not moving
    full_ok = (n >= nmax - 0.5) & (con >= 0.85 * con.max())
    still = np.ones(len(obs), bool)
    still[1:] = (np.abs(np.diff(cx)) < 0.004) & (np.abs(np.diff(cy)) < 0.004) & \
        (np.abs(np.diff(hh)) < 0.004)
    hold = full_ok & still
    rr = [(p, q) for p, q in _runs(hold)]
    if rr:
        full_i, exit_i = max(rr, key=lambda r: r[1] - r[0])
    else:
        full_i = int(np.argmax(full_ok)) if full_ok.any() else len(obs) - 1
        exit_i = len(obs) - 1
    t_first, t_full = times[fidx[0]], times[fidx[full_i]]
    t_exit, t_last = times[fidx[exit_i]], times[fidx[-1]]
    # reveal unit from glyph-count steps during entry
    entry_n = n[: full_i + 1]
    steps = [(fidx[j], entry_n[j] - entry_n[j - 1]) for j in range(1, len(entry_n)) if entry_n[j] > entry_n[j - 1]]
    parts = np.array([o[1].get("parts", 1) for o in obs[: full_i + 1]])
    stagger = None
    if len(steps) >= 2:
        dts = np.diff([times[s[0]] for s in steps])
        stagger = float((times[steps[-1][0]] - times[steps[0][0]]) / max(1, sum(s[1] for s in steps[1:]))) if len(dts) else None
        inc = np.median([s[1] for s in steps])
        unit = "character" if inc <= 1.5 and len(steps) >= 3 else "word / glyph group"
    elif parts.max() > 1 and len(steps) >= 1:
        unit = "word"
    else:
        unit = "whole element (all glyphs at once)"
    # line reveal / mask: height grows while glyph count constant, or box clipped
    entry = []
    dx, dy = cx[full_i] - cx[0], cy[full_i] - cy[0]
    if abs(dy) > 0.01:
        entry.append("rises into place" if dy < 0 else "drops into place")
    if abs(dx) > 0.01 and unit != "character":
        entry.append("slides " + ("right" if dx > 0 else "left"))
    sc = hh[full_i] / max(hh[0], 1e-6)
    if sc > 1.25:
        entry.append(f"scales up (x{sc:.2f} box height)")
    elif sc < 0.8:
        entry.append(f"scales down (x{sc:.2f})")
    if con[0] < 0.6 * con[full_i]:
        entry.append("fades in (contrast ramps)")
    end_i = len(obs) - 1 if exit_i == len(obs) - 1 else exit_i
    first_full = int(np.argmax(n >= nmax - 0.5))
    trk = (ww[end_i] / hh[end_i]) / max(ww[first_full] / hh[first_full], 1e-6)
    tracking = None
    if unit != "character" and trk > 1.08:
        tracking = f"letter-spacing expands ~{(trk - 1) * 100:.0f}% (box aspect) while held"
    exit_desc = []
    if exit_i < len(obs) - 1:
        ex_dx, ex_dy = cx[-1] - cx[exit_i], cy[-1] - cy[exit_i]
        if abs(ex_dy) > 0.01:
            exit_desc.append("moves up" if ex_dy < 0 else "moves down")
        if abs(ex_dx) > 0.01:
            exit_desc.append("moves " + ("right" if ex_dx > 0 else "left"))
        if con[-1] < 0.6 * con[exit_i]:
            exit_desc.append("fades out")
        if hh[-1] < 0.8 * hh[exit_i] and not exit_desc:
            exit_desc.append("clipped / masked out")
    # easing curves for the entry (opacity proxy, position, scale)
    ent = slice(0, full_i + 1)
    eas = {}
    if full_i >= 4:
        if con[0] < 0.6 * con[full_i]:
            eas["opacity_proxy"] = fit_curve(con[ent])
        if abs(dy) > 0.01:
            eas["position_y"] = fit_curve(cy[ent])
        if sc > 1.25 or sc < 0.8:
            eas["scale"] = fit_curve(hh[ent])
    # whole-track descriptors at full reveal
    d_full = obs[full_i][1]
    sr = d_full["stroke_ratio"]
    weight = "light" if sr < 0.09 else ("regular" if sr < 0.14 else ("bold" if sr < 0.2 else "black / heavy"))
    pos_x = cx[full_i]
    align = "centred" if abs(pos_x - 0.5) < 0.05 else ("left" if pos_x < 0.5 else "right")
    text = None
    if HAVE_OCR:
        x, y, w, h = [int(v) for v in bx[full_i]]
        crop = frames[fidx[full_i]][max(0, y - 4): y + h + 4, max(0, x - 4): x + w + 4]
        try:
            text = pytesseract.image_to_string(crop, config="--psm 7").strip() or None
        except Exception:
            text = None
    return {
        "first_appearance": rnd(t_first, 4), "first_tc": tc(t_first),
        "fully_revealed": rnd(t_full, 4), "full_tc": tc(t_full),
        "exit_start": rnd(t_exit, 4) if exit_i < len(obs) - 1 else None,
        "ends_at_cut": bool(tr.get("ends_at_cut")),
        "last_appearance": rnd(t_last, 4), "last_tc": tc(t_last),
        "frames": [int(fidx[0] + off), int(fidx[-1] + off)],
        "entry_duration_s": rnd(t_full - t_first, 3),
        "reading_hold_s": rnd(t_exit - t_full, 3),
        "on_screen_s": rnd(t_last - t_first + 1 / fps, 3),
        "reveal_unit": unit,
        "stagger_s": rnd(stagger, 4),
        "glyph_components_max": int(nmax),
        "entry": entry or ["cut on (appears in one frame)"],
        "exit": exit_desc or (["cut off with the scene"] if tr.get("ends_at_cut") else ["(not measured)"]),
        "tracking": tracking,
        "position": {"x": rnd(pos_x, 3), "y": rnd(cy[full_i], 3)},
        "alignment_estimate": align,
        "box_height_frac": rnd(hh[full_i], 4),
        "weight_class_estimate": weight,
        "polarity": "light text on darker ground" if d_full.get("text_bright") else "dark text on lighter ground",
        "font_category": "not identified - verify visually (serif / sans / script)",
        "text_content": text if text else ("(OCR unavailable - read from frames)" if not HAVE_OCR else None),
        "easing": eas,
        "evidence": "timing, position, size and contrast measured from detected glyph components; "
                    "reveal unit, weight and easing are estimates",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--width", type=int, default=480)
    ap.add_argument("--segment", nargs=2, type=float)
    a = ap.parse_args()
    if not HAVE_CV2:
        die("typography analysis needs OpenCV: pip install opencv-python-headless")
    wd = Path(a.workdir) if a.workdir else default_workdir(a.video)
    probe = load_probe(wd)
    vw, vh = probe["video"]["display_width"], probe["video"]["display_height"]
    W, H = analysis_size(vw, vh, a.width)
    fps = probe["video"]["average_fps"] or 25
    times_all = np.load(wd / "frame_times.npy")
    seg = a.segment or ((probe["analysis_segment"]["start"], probe["analysis_segment"]["end"])
                        if probe.get("analysis_segment") else None)
    off = time_to_index(times_all, seg[0]) if seg else 0
    log(f"typography scan {W}x{H}")
    frames = list(iter_frames(a.video, W, H, "gray", seg[0] if seg else None,
                              (seg[1] - seg[0]) if seg else None))
    times = times_all[off: off + len(frames)] if len(times_all) >= off + len(frames) else \
        (np.arange(len(frames)) + off) / fps
    per = [detect_frame(g, W, H) for g in frames]
    cuts = []
    if (wd / "scenes.json").exists():
        sc = read_json(wd / "scenes.json")
        cuts = [x["start_frame"] - off for x in sc["scenes"][1:]]
    tracks = build_tracks(per, times, W, H, fps, cuts)
    els = [analyse_track(tr, frames, times, W, H, fps, off) for tr in tracks]
    els.sort(key=lambda e: e["first_appearance"])
    # group simultaneous lines -> line stagger
    for i, e in enumerate(els):
        e["id"] = f"T{i + 1}"
    groups = []
    for e in els:
        for g in groups:
            if abs(g[-1]["first_appearance"] - e["first_appearance"]) < 1.0 and \
                    abs(g[-1]["last_appearance"] - e["last_appearance"]) < 0.3:
                g.append(e)
                break
        else:
            groups.append([e])
    line_groups = []
    for g in groups:
        if len(g) > 1:
            st = np.diff([x["first_appearance"] for x in g])
            line_groups.append({"elements": [x["id"] for x in g], "reveal_unit": "line",
                                "line_stagger_s": rnd(float(np.median(st)), 3),
                                "lines": len(g)})
    out = {"analysis_size": [W, H], "ocr_available": HAVE_OCR,
           "detector": "edge-block + glyph baseline alignment (classical); can miss low-contrast, "
                       "script, heavily distorted or 3-D text and can flag text-like graphics",
           "elements": els, "line_groups": line_groups}
    write_json(wd / "typography.json", out)
    print(f"text elements: {len(els)} | multi-line groups: {len(line_groups)} | OCR: {HAVE_OCR}")
    for e in els:
        print(f"  {e['id']} {e['first_tc']} -> {e['last_tc']}  {e['reveal_unit']}"
              f"{' stagger ' + str(e['stagger_s']) + 's' if e['stagger_s'] else ''}  entry: {', '.join(e['entry'])}")
    print(f"-> {wd / 'typography.json'}")


if __name__ == "__main__":
    main()
