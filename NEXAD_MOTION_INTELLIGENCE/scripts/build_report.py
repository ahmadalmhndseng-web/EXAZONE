#!/usr/bin/env python3
"""47.9 SYNC / 47.10 TIMELINE / 47.11 MOTION DNA / 47.14 REPORT builder.

Reads whatever analysis exists in the workdir (probe, scenes, motion,
typography, audio, frames manifest) and writes:

  timeline.md / timeline.json   - 47.10 table
      | Timecode | Scene | Camera | Object Motion | Typography | Transition | Blur | Audio |
  sync.json                     - visual <-> audio alignment (audio events come
                                  from the samples only)
  motion_dna.json               - 47.11 NEXAD MOTION DNA (draft, rule-based,
                                  every principle with evidence timestamps)
  report.md                     - 47.14 sections A-O

Sections that need human/visual judgement (lighting, storytelling,
brand elements to exclude) are emitted as explicit VISUAL REVIEW blocks -
they are never auto-filled with guesses.

Usage: python3 build_report.py --workdir DIR [--focus all|camera|motion|transition|type|blur|audio]
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import MODULE_VERSION, read_json, rnd, tc, write_json  # noqa: E402

VISUAL_REVIEW = "> **VISUAL REVIEW REQUIRED** - fill from the contact sheets / frames; do not guess."


def load(wd: Path, name):
    p = wd / name
    return read_json(p) if p.exists() else None


# ------------------------------------------------------------------ sync
def visual_events(sc, mo, ty):
    ev = []
    if sc:
        for c in sc["cuts"]:
            ev.append(("cut", c["time"]))
        for t in sc["transitions"]:
            ev.append(("transition_start", t["start_time"]))
            ev.append(("transition_boundary", t["start_time"] + (t["boundary_frame"] - t["start_frame"]) / sc["fps"]))
    if mo:
        for s in mo["camera_segments"]:
            ev.append(("camera_start", s["start_time"]))
        for o in mo["object_events"]:
            ev.append(("object_start", o["start_time"]))
            ev.append(("object_end", o["end_time"]))
    if ty:
        for e in ty["elements"]:
            ev.append(("type_appear", e["first_appearance"]))
    return sorted(ev, key=lambda x: x[1])


def build_sync(sc, mo, ty, au, fps):
    if not au or not au.get("has_audio"):
        return {"available": False, "note": "no audio stream - no sound synchronisation can be stated"}
    tol = 1.0 / fps + 0.005
    near = 2.0 / fps + 0.005
    beats = np.array(au["tempo"]["beats"]) if au.get("tempo") else np.array([])
    onsets = np.array([o["time"] for o in au["onsets"]])
    impacts = np.array([o["time"] for o in au["impacts"]])
    wh = au.get("whooshes", [])
    rows = []
    for kind, t in visual_events(sc, mo, ty):
        r = {"visual": kind, "time": rnd(t, 4), "tc": tc(t)}
        for name, arr in (("beat", beats), ("onset", onsets), ("impact", impacts)):
            if len(arr):
                j = int(np.argmin(np.abs(arr - t)))
                off = float(t - arr[j])
                if abs(off) <= near:
                    r[name] = {"time": rnd(arr[j], 4), "offset_ms": rnd(off * 1000, 1),
                               "class": "on (<=1 frame)" if abs(off) <= tol else "near (<=2 frames)"}
        for w in wh:
            if w["start"] - near <= t <= w["end"] + near:
                r["whoosh"] = {"span": [w["start"], w["end"]], "peak": w["peak"]}
        rows.append(r)
    cuts = [r for r in rows if r["visual"] == "cut"]
    summary = {"tolerance_on_ms": rnd(tol * 1000, 1), "tolerance_near_ms": rnd(near * 1000, 1)}
    if len(beats) and cuts:
        period = au["tempo"]["beat_period_s"]
        on = sum(1 for r in cuts if "beat" in r and r["beat"]["class"].startswith("on"))
        summary["cuts_on_beat"] = f"{on}/{len(cuts)}"
        summary["chance_expectation"] = rnd(len(cuts) * min(1.0, 2 * tol / period), 2)
        summary["note"] = ("compare the count with the chance expectation; a count well above it suggests "
                           "deliberate beat cutting")
    if len(impacts):
        summary["impacts_with_visual_event"] = f"{sum(1 for r in rows if 'impact' in r and r['impact']['class'].startswith(('on', 'near')))} visual events near {len(impacts)} impacts"
    return {"available": True, "summary": summary, "events": rows,
            "evidence": "visual times measured from frames, audio times measured from samples; "
                        "association by time proximity only"}


# ------------------------------------------------------------------ timeline
def build_timeline(sc, mo, ty, au, fps):
    cols = ["Scene", "Camera", "Object Motion", "Typography", "Transition", "Blur", "Audio"]
    ev = []

    def add(t, col, text):
        ev.append((float(t), col, text))

    if sc:
        for s in sc["scenes"]:
            add(s["start_time"], "Scene", f"S{s['scene']} starts ({s['duration_s']} s)")
        for c in sc["cuts"]:
            add(c["time"], "Transition", "hard cut" + (" (blended frame)" if c.get("blended_cut_frame") else "")
                + (" / possible match cut" if c.get("possible_match_cut") else ""))
        for t in sc["transitions"]:
            add(t["start_time"], "Transition", f"{t['type']} begins ({t['duration_s']} s)")
            add(t["end_time"], "Transition", f"{t['type']} ends")
    if mo:
        for s in mo["camera_segments"]:
            ef = s["easing_fit"]["best_family"] if s["easing_fit"] else "?"
            add(s["start_time"], "Camera", f"{s['movement']} begins [~{ef}]")
            add(s["end_time"], "Camera", "settles")
        for s in mo["static_shots"]:
            add(s["start_time"], "Camera", s["type"])
        for o in mo["object_events"]:
            add(o["start_time"], "Object Motion", f"{o['motion']} begins")
            add(o["end_time"], "Object Motion", "settles")
        pf = mo["per_frame"]
        b = np.array(pf["blur_index"], float)
        cutf = set()
        if sc:
            for c in sc["cuts"]:
                cutf.update(range(c["frame"] - 1, c["frame"] + c.get("change_frames", 1)))
        for i in range(1, len(b) - 1):
            if pf["frame"][i] in cutf:
                continue  # a blended cut frame is not motion blur
            if b[i] > 0.35 and b[i] >= b[i - 1] and b[i] > b[i + 1]:
                add(pf["time"][i], "Blur", f"blur peak {b[i]:.2f} {pf['blur_direction'][i]}")
    if ty:
        for e in ty["elements"]:
            add(e["first_appearance"], "Typography", f"{e['id']} enters: {e['reveal_unit']}, {', '.join(e['entry'][:2])}")
            add(e["fully_revealed"], "Typography", f"{e['id']} fully revealed")
            if e.get("exit_start") is not None:
                add(e["exit_start"], "Typography", f"{e['id']} exit: {', '.join(e['exit'][:2])}")
    if au and au.get("has_audio"):
        for o in au["impacts"]:
            add(o["time"], "Audio", "impact")
        for w in au["whooshes"]:
            add(w["start"], "Audio", f"whoosh-like swell (peak {tc(w['peak'])})")
        for s in au["silences"]:
            add(s["start"], "Audio", f"silence ({s['duration_s']} s)")
        for s in au["speech_like"]:
            add(s["start"], "Audio", "speech-like begins (heuristic)")
        for d in au["dynamic_changes"]:
            add(d["time"], "Audio", f"{d['type']} {d['change_db']} dB")
        if au.get("tempo"):
            add(au["tempo"]["first_beat"], "Audio", f"beat grid ~{au['tempo']['bpm']} BPM")
    ev.sort()
    rows = []
    for t, col, text in ev:
        if rows and abs(rows[-1]["t"] - t) <= 0.5 / fps:
            rows[-1][col] = (rows[-1].get(col, "") + "; " if rows[-1].get(col) else "") + text
        else:
            rows.append({"t": t, col: text})
    md = ["| Timecode | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for r in rows:
        md.append(f"| {tc(r['t'])} | " + " | ".join(r.get(c, "") for c in cols) + " |")
    return rows, "\n".join(md)


# ------------------------------------------------------------------ DNA
def P(pid, cat, desc, ev, interp, conf, reuse, impl, lim):
    return {"id": pid, "category": cat, "description": desc,
            "evidence_timestamps": [tc(t) for t in sorted(set(ev))[:12]],
            "technical_interpretation": interp, "confidence": conf, "reusability": reuse,
            "suggested_implementation": impl, "limitations": lim}


def easing_pool(mo, ty):
    fits = []
    if mo:
        for s in mo["camera_segments"]:
            if s["easing_fit"]:
                fits.append(("camera", s["start_time"], s["easing_fit"]))
        for o in mo["object_events"]:
            for k in ("position_easing", "scale_easing"):
                if o.get(k):
                    fits.append(("object", o["start_time"], o[k]))
    if ty:
        for e in ty["elements"]:
            for k, f in e["easing"].items():
                if f:
                    fits.append(("type", e["first_appearance"], f))
    return fits


def build_dna(wd, probe, sc, mo, ty, au, sync):
    pr = []
    dur = probe["duration_s"]
    # 1 camera language
    if mo:
        segs = mo["camera_segments"]
        if segs:
            kinds = Counter(s["movement"].split(" (")[0].split(" + ")[0] for s in segs)
            durs = [s["duration_s"] for s in segs]
            frac = sum(durs) / dur
            pr.append(P("CAM-1", "Camera Language",
                        f"{len(segs)} measured camera moves, median {np.median(durs):.2f} s; most frequent: "
                        f"{kinds.most_common(1)[0][0]}; camera is moving {frac * 100:.0f}% of the running time",
                        [s["start_time"] for s in segs],
                        "Whole-frame 2-D motion (similarity fit). " + ", ".join(f"{k} x{v}" for k, v in kinds.items()),
                        "high" if all(s.get("camera_estimate_reliable_fraction", 1) > 0.7 for s in segs) else "medium",
                        "high - movement grammar is independent of subject matter",
                        "Re-use the move types and durations, not the framing: animate a virtual camera "
                        "(AE 3D camera / Three.js / GSAP on a wrapper) with the measured duration and easing.",
                        "2-D measurement; pan vs truck and zoom vs dolly rely on parallax evidence only"))
        if mo["static_shots"]:
            pr.append(P("CAM-2", "Camera Language",
                        f"{len(mo['static_shots'])} shot(s) are locked-off; motion there comes from elements",
                        [s["start_time"] for s in mo["static_shots"]],
                        "No whole-frame motion above noise floor", "high", "high",
                        "Alternate locked-off product beats with moving-camera beats", "-"))
    # 2 motion language
    if mo and mo["object_events"]:
        oe = mo["object_events"]
        over = [o for o in oe for k in ("position_easing", "scale_easing")
                if o.get(k) and o[k]["shape"]["overshoot"] > 0.02]
        pr.append(P("MOT-1", "Motion Language",
                    f"{len(oe)} element moves: " + ", ".join(sorted({o['motion'] for o in oe}))
                    + (f"; {len(over)} with overshoot (settle-back)" if over else ""),
                    [o["start_time"] for o in oe],
                    "Silhouettes measured against clean plates in locked-off shots",
                    "medium", "high - element choreography transfers to any product",
                    "Entrances: translate/scale with ease-out (overshoot where measured), then hold.",
                    "only elements in locked-off stretches are measured; overlapping camera motion hides starts"))
    # 3 easing language
    fits = easing_pool(mo, ty)
    if fits:
        groups = Counter(f[2]["family_group"] for f in fits)
        beziers = [f[2]["bezier_fit"]["cubic_bezier"] for f in fits if f[2]["bezier_fit"]["rmse"] < 0.05]
        med = [round(float(np.median([b[i] for b in beziers])), 2) for i in range(4)] if beziers else None
        pr.append(P("EAS-1", "Easing Language",
                    "Easing families measured: " + ", ".join(f"{k} x{v}" for k, v in groups.most_common()),
                    [f[1] for f in fits],
                    f"Median well-fitting Bezier: cubic-bezier({', '.join(map(str, med))})" if med else "no clean Bezier fits",
                    "medium", "high - easing is the most transferable part of a motion style",
                    f"CSS `cubic-bezier({', '.join(map(str, med))})`; GSAP CustomEase; AE graph editor influence "
                    "set from the Bezier handles" if med else "use the per-move fits in motion.json",
                    "fits are to sampled 2-D measurements, not the original keyframes"))
    # 4 transitions
    if sc:
        trs = sc["transitions"]
        hard = [c for c in sc["cuts"]]
        kinds = Counter(t["type"] for t in trs)
        ev_t = [c["time"] for c in hard] + [t["start_time"] for t in trs]
        desc = (f"{len(hard)} cut(s); {len(trs)} other transition(s): " + (", ".join(f"{k} x{v}" for k, v in kinds.items()) or "none"))
        if not ev_t:
            desc = "No cuts or transitions detected: the piece plays as one continuous shot; scene change is carried by camera movement"
            ev_t = [0.0, round(sc["scenes"][-1]["end_time"], 3)] if sc.get("scenes") else [0.0]
        pr.append(P("TRN-1", "Transition Language", desc, ev_t,
                    "Cuts: isolated histogram/pixel change; gradual: dissolve/wipe models; motion-masked cuts "
                    "classified with camera speed and blur",
                    "high" if hard or trs else "medium", "high",
                    "See section L recipes for each transition type found",
                    "morphs and complex 3-D transitions are only labelled 'complex' - inspect frames"))
    # 5 typography
    if ty and ty["elements"]:
        els = ty["elements"]
        units = Counter(e["reveal_unit"] for e in els)
        stag = [e["stagger_s"] for e in els if e.get("stagger_s")]
        holds = [e["reading_hold_s"] for e in els if e.get("reading_hold_s")]
        pr.append(P("TYP-1", "Typography Language",
                    "Reveal units: " + ", ".join(f"{k} x{v}" for k, v in units.items())
                    + (f"; character stagger ~{np.median(stag) * 1000:.0f} ms" if stag else "")
                    + (f"; median hold {np.median(holds):.2f} s" if holds else ""),
                    [e["first_appearance"] for e in els],
                    "Text tracks from glyph detection; content not read unless OCR available",
                    "medium", "high - reveal grammar, not the type design",
                    "Split text by the measured unit; stagger at the measured interval; ease-out entries; "
                    "use ORIGINAL typefaces and copy", "fonts are never identified; verify every text track visually"))
    # 6 blur
    if mo and mo["blur_analysis"]:
        ba = [b for b in mo["blur_analysis"] if b["frames_with_blur_index_gt_0.3"] > 0]
        if ba:
            pr.append(P("BLR-1", "Blur Language",
                        "; ".join(f"S{b['scene']}: {b['interpretation']}" for b in ba[:4]),
                        [sc["scenes"][b["scene"] - 1]["start_time"] for b in ba] if sc else [],
                        "blur index vs speed correlation per scene", "medium", "medium",
                        "Use renderer motion blur (shutter-based) rather than a fixed directional blur when "
                        "blur tracked speed; add directional blur only on fast frames",
                        "shutter angle is NOT estimated from appearance"))
    # 7 depth
    if mo:
        lay = [s for s in mo["camera_segments"] if s.get("layers") and s["layers"]["layer_count"] >= 2]
        par = [s for s in mo["camera_segments"] if (s.get("parallax_index_median") or 0) > 0.12]
        if lay or par:
            pr.append(P("DEP-1", "Depth Language",
                        "Depth through parallax: " + "; ".join(
                            f"{tc(s['start_time'])} layers {s['layers']['speed_layers_relative']}" for s in lay)
                        if lay else "Parallax present on camera moves",
                        [s["start_time"] for s in lay + par],
                        "distinct point-speed clusters = separated depth layers", "medium", "high",
                        "Build 3-5 layers; drive them from one null/camera with speed ratios from the "
                        "measured clusters", "ratios are relative to the fastest layer"))
    # 8 composition
    if sc:
        anchors = Counter(s["composition"]["weight_nearest_anchor"] for s in sc["scenes"])
        neg = [s["composition"]["negative_space_fraction"] for s in sc["scenes"]]
        pr.append(P("CMP-1", "Composition Principles",
                    f"Visual weight sits mostly at: {anchors.most_common(1)[0][0]}; median negative space "
                    f"{np.median(neg):.2f} of the frame",
                    [s["start_time"] for s in sc["scenes"]],
                    "edge-density centroid and low-detail grid cells (proxies)", "low",
                    "medium - principles only; never copy layouts",
                    "Keep the hero near the measured anchor and keep comparable breathing room",
                    "proxies, not semantic understanding - confirm on frames; palette is reference-specific "
                    "and must not be reused as identity"))
    # 9 timing
    if sc:
        er = sc["editing_rhythm"]
        pr.append(P("TIM-1", "Timing and Rhythm",
                    f"ASL {er['average_shot_length_s']} s (median {er['median_shot_length_s']} s), "
                    f"{er['cuts_per_minute']} shots/min",
                    [s["start_time"] for s in sc["scenes"]], "measured from scene boundaries", "high", "high",
                    "Match the shot-length distribution in the new edit's timing grid", "-"))
    # 10 sound sync
    if sync.get("available"):
        sm = sync["summary"]
        txt = []
        if "cuts_on_beat" in sm:
            txt.append(f"cuts on beat {sm['cuts_on_beat']} (chance ~{sm['chance_expectation']})")
        if "impacts_with_visual_event" in sm:
            txt.append(sm["impacts_with_visual_event"])
        synced = [e["time"] for e in sync["events"] if any(k in e for k in ("beat", "impact", "whoosh"))]
        if txt or synced:
            pr.append(P("SND-1", "Sound Synchronization", "; ".join(txt) or "visual events aligned with audio events",
                        synced, "time proximity of measured visual and audio events", "medium", "high",
                        "Place cuts / element landings on the beat grid; put impacts on landings and whooshes "
                        "across fast moves", "association by timing only - causality is not proven"))
    # 11 editing rhythm
    if sc and len(sc["scenes"]) >= 3:
        d = np.array([s["duration_s"] for s in sc["scenes"]])
        slope = float(np.polyfit(np.arange(len(d)), d, 1)[0])
        trend = "shots shorten toward the end (accelerating)" if slope < -0.05 else \
            ("shots lengthen toward the end (decelerating)" if slope > 0.05 else "even shot lengths")
        pr.append(P("EDT-1", "Editing Rhythm", f"{trend}; durations {', '.join(map(str, d.round(2)))} s",
                    [s["start_time"] for s in sc["scenes"]], "linear trend of shot lengths", "medium", "high",
                    "Reproduce the curve of shot lengths, not the shots", "short pieces give weak trends"))
    return {
        "name": "NEXAD MOTION DNA", "module": f"47.11 (v{MODULE_VERSION})",
        "reference": {"file": probe["source"]["file_name"], "sha256": probe["source"]["sha256"],
                      "duration_s": dur},
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "status": "draft - auto-generated from measurements; review before use",
        "library_status": "not in permanent library (requires explicit user approval via build_library.py)",
        "principles": pr,
        "excluded_identity_elements": {
            "rule": "never transfer: logos, brand names, product designs, characters, distinctive artwork, "
                    "exact scene layouts, copy/text content, colour palette as identity, music",
            "items_found": "VISUAL REVIEW REQUIRED - list the reference's identity elements here"},
    }


# ------------------------------------------------------------------ recipes
RECIPES = {
    "whip pan": [
        "Outgoing shot: accelerate a horizontal camera move with an ease-in (measured family) over the last ~{d} s",
        "Add directional motion blur proportional to speed (renderer shutter blur preferred)",
        "Hard-cut at peak speed/blur; incoming shot continues the SAME direction and decelerates with ease-out",
        "Layer a whoosh whose peak sits on the cut; keep the incoming subject landing on a beat",
    ],
    "zoom transition": [
        "Scale outgoing shot towards a focal point with an exponential ease-in over ~{d} s",
        "Cut at maximum scale (radial blur optional); incoming shot starts over-scaled and eases out to 1.0",
        "Keep the focal point continuous across the cut (screen position of interest)",
    ],
    "cross dissolve": ["Overlap shots for {d} s with linear opacity on the incoming layer",
                       "Keep both shots slow/static during the overlap to avoid mush"],
    "mask reveal / wipe": ["Animate a matte edge across the frame over {d} s ({dir})",
                           "Ease the matte (ease-in-out); optional feathered edge"],
    "dip to black": ["Fade to black then from black, each ~half of {d} s"],
    "fade in (from black)": ["Opacity 0->1 over {d} s at the open"],
    "fade out (to black)": ["Opacity 1->0 over {d} s at the close"],
    "push / slide transition": ["Move outgoing and incoming layers together by one frame width over {d} s ({dir})"],
    "hard cut": ["Cut on action or on beat; keep subject screen position continuous for smoothness"],
}


def recipes(sc, mo, ty):
    out = []
    seen = set()
    if sc:
        for t in sc["transitions"]:
            key = next((k for k in RECIPES if t["type"].startswith(k)), None)
            if key and key not in seen:
                seen.add(key)
                out.append((f"Transition - {t['type']} (evidence {t['start_tc']})",
                            [s.format(d=t["duration_s"], dir=t.get("details", {}).get("direction", t.get("direction", "")))
                             for s in RECIPES[key]]))
        if sc["cuts"] and "hard cut" not in seen:
            out.append(("Transition - hard cut", RECIPES["hard cut"]))
    if mo:
        for s in mo["camera_segments"][:6]:
            ef = s["easing_fit"]
            if ef:
                out.append((f"Camera - {s['movement'].split(' (')[0]} ({s['start_tc']})", [
                    f"Duration {s['duration_s']} s; dominant axis {s['dominant_component']}",
                    f"Displacement {s['content_displacement']}",
                    f"Ease {ef['best_family']} ({ef['gsap']}) or {ef['bezier_fit']['css']}",
                    f"Peak speed after {s['time_to_peak_speed_s']} s"]))
        for o in mo["object_events"][:6]:
            f = o.get("position_easing") or o.get("scale_easing")
            if f:
                out.append((f"Element - {o['motion']} ({o['start_tc']})", [
                    f"Duration {o['duration_s']} s; from {o['start_pos']} to {o['end_pos']} (frame units)",
                    f"Ease {f['best_family']} / {f['bezier_fit']['css']}; overshoot {f['shape']['overshoot']}"]))
    if ty:
        for e in ty["elements"][:6]:
            out.append((f"Type - {e['reveal_unit']} ({e['first_tc']})", [
                f"Entry {e['entry_duration_s']} s: {', '.join(e['entry'])}",
                f"Stagger {e['stagger_s']} s" if e.get("stagger_s") else "No measurable stagger",
                f"Hold {e['reading_hold_s']} s; exit: {', '.join(e['exit'])}",
                "Use original typeface and copy"]))
    return out


# ------------------------------------------------------------------ report
def table(rows, cols):
    md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        md.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(md)


def build_report(wd, probe, sc, mo, ty, au, fm, sync, tl_md, dna, focus):
    v = probe["video"]
    L = [f"# Reference Video Analysis - {probe['source']['file_name']}",
         f"_NEXAD Motion Intelligence 47 (v{MODULE_VERSION}) - generated "
         f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} - focus: {focus}_", "",
         "> Technique study only. Identity elements of the reference (logo, product design, artwork, copy, "
         "palette as identity, music, exact layouts) are excluded from every recipe and adaptation.", ""]
    L += ["## A. Video Technical Profile", table([
        ["File", probe["source"]["file_name"]], ["SHA-256", probe["source"]["sha256"][:16] + "..."],
        ["Container", probe["source"]["container"]], ["Duration", f"{probe['duration_tc']} ({probe['duration_s']} s)"],
        ["Resolution", f"{v['display_width']}x{v['display_height']} ({v['display_aspect_ratio']}, {v['orientation']})"],
        ["FPS", f"{v['average_fps']} avg / {v['nominal_fps_r_frame_rate']} nominal - {v['frame_rate_mode']}"],
        ["Frames", v["frame_count"]], ["Video codec", f"{v['codec']} {v['profile'] or ''} {v['pix_fmt']}"],
        ["Audio", "; ".join(f"{a['codec']} {a['sample_rate']} Hz {a['channels']} ch (start {a.get('start_time_s')} s)"
                            for a in probe["audio_streams"]) or "none"],
        ["Integrity", f"{probe['integrity'].get('mode')} - ok: {probe['integrity'].get('ok')}"]], ["Field", "Value"]), ""]
    if sc:
        L += ["## B. Scene-by-Scene Breakdown", table(
            [[s["scene"], s["start_tc"], s["end_tc"], s["duration_s"], f"{s['start_frame']}-{s['end_frame']}",
              s["composition"]["key"], s["composition"]["weight_nearest_anchor"]] for s in sc["scenes"]],
            ["#", "Start", "End", "Dur (s)", "Frames", "Key", "Visual weight"]),
            f"\nEditing rhythm: {sc['editing_rhythm']}", "", VISUAL_REVIEW + " Add one line per scene: subject, action, story role.", ""]
    else:
        L += ["## B. Scene-by-Scene Breakdown", "Not run in this mode (scene detection step skipped). Run `/reference` for the full analysis.", ""]
    if mo:
        L += ["## C. Camera Movement Timeline", table(
            [[s["start_tc"], s["end_tc"], s["movement"], s["peak_speed"], s["parallax_index_median"],
              s.get("camera_estimate_reliable_fraction")] for s in mo["camera_segments"]]
            + [[s["start_time"], s["end_time"], s["type"], "-", "-", "-"] for s in mo["static_shots"]],
            ["Start", "End", "Movement (estimated)", "Peak speed (measured)", "Parallax idx", "Reliable"]),
            "\nUnits: " + "; ".join(f"{k}: {v}" for k, v in mo["units"].items()), ""]
        if mo["element_motion_without_camera"]:
            L += ["Whole-frame motion not measurable (flat/dark backgrounds) at: " +
                  ", ".join(f"{e['start_tc']}-{e['end_tc']}" for e in mo["element_motion_without_camera"]), ""]
        L += ["## D. Object Movement Analysis", table(
            [[o["start_tc"], o["end_tc"], o["motion"], o["start_pos"], o["end_pos"], o["size_ratio_end_vs_start"],
              o["method"].split("mode: ")[-1]] for o in mo["object_events"]],
            ["Start", "End", "Motion", "From", "To", "Size ratio", "Mode"]) if mo["object_events"] else "No element motion measured in locked-off stretches.", ""]
        if mo.get("roi_track"):
            L += [f"ROI track: {mo['roi_track']['start_time']}-{mo['roi_track']['end_time']} s", ""]
    else:
        L += ["## C. Camera Movement Timeline", "Not run in this mode (motion step skipped). Run `/reference` for the full analysis.", "",
              "## D. Object Movement Analysis", "Not run in this mode (motion step skipped).", ""]
    fits = easing_pool(mo, ty)
    L += ["## E. Motion Curve Estimates",
          "Measured: displacement/size/contrast samples. Estimated: family and Bezier (fit to samples).", ""]
    if fits:
        L += [table([[tc(t), src, f["best_family"], f["family_rmse"], f["bezier_fit"]["css"], f["bezier_fit"]["rmse"],
                      f["shape"]["overshoot"], f["shape"]["peak_velocity_at"], f["confidence"]] for src, t, f in fits],
                    ["At", "Source", "Family", "RMSE", "Bezier fit", "Bezier RMSE", "Overshoot", "Peak vel. at", "Conf."]), ""]
    if sc:
        L += ["## F. Transition Analysis", table(
            [[t["start_tc"], t["end_tc"], t["type"], t["duration_frames"], t.get("direction") or t["details"].get("direction", ""),
              t["confidence"]] for t in sc["transitions"]] +
            [[c["tc"], c["tc"], "hard cut" + (" (motion-masked)" if c.get("inside_fast_motion") else ""), c["change_frames"],
              "match-cut candidate" if c.get("possible_match_cut") else "", c["confidence"]] for c in sc["cuts"]],
            ["Start", "End", "Type", "Frames", "Direction / note", "Conf."]), ""]
    else:
        L += ["## F. Transition Analysis", "Not run in this mode (scene detection step skipped). Run `/reference` for the full analysis.", ""]
    if mo:
        L += ["## G. Motion Blur Analysis", table(
            [[b["scene"], b["speed_blur_correlation"], b["frames_with_blur_index_gt_0.3"], b["peak_blur_index"],
              b["dominant_blur_direction"], b["interpretation"]] for b in mo["blur_analysis"]],
            ["Scene", "Speed-blur corr.", "Blurred frames", "Peak", "Direction", "Interpretation (estimate)"]),
            "\nShutter angle is not inferred from appearance.", ""]
    else:
        L += ["## G. Motion Blur Analysis", "Not run in this mode (motion step skipped). Run `/reference` for the full analysis.", ""]
    if ty:
        L += ["## H. Typography Analysis", table(
            [[e["id"], e["first_tc"], e["full_tc"], tc(e["exit_start"]) if e.get("exit_start") else "-", e["last_tc"],
              e["reveal_unit"], e["stagger_s"] or "-", ", ".join(e["entry"]), ", ".join(e["exit"]), e["tracking"] or "-",
              e["alignment_estimate"], e["weight_class_estimate"], e["reading_hold_s"]] for e in ty["elements"]],
            ["ID", "First", "Full", "Exit", "Last", "Reveal", "Stagger s", "Entry", "Exit", "Tracking", "Align", "Weight", "Hold s"]),
            f"\nLine groups: {ty['line_groups']}", f"\nOCR available: {ty['ocr_available']}. Fonts are not identified.",
            VISUAL_REVIEW + " Confirm each text track is real text; note text role (headline/CTA/legal).", ""]
    else:
        L += ["## H. Typography Analysis", "Not run in this mode (typography step skipped). Run `/reference` for the full analysis.", ""]
    if sc:
        L += ["## I. Composition Analysis", table(
            [[s["scene"], s["composition"]["visual_weight_centroid"], s["composition"]["negative_space_fraction"],
              s["composition"]["left_right_symmetry"], s["composition"]["contrast_std"],
              " ".join(p["hex"] for p in s["composition"]["palette"][:4])] for s in sc["scenes"]],
            ["Scene", "Weight centroid", "Neg. space", "Symmetry", "Contrast", "Palette (reference-only)"]),
            "", VISUAL_REVIEW + " Foreground/midground/background, lighting direction, hierarchy, how composition serves the story.", ""]
    else:
        L += ["## I. Composition Analysis", "Not run in this mode (scene detection step skipped). Run `/reference` for the full analysis.", ""]
    L += ["## J. Audio Synchronization"]
    if au and au.get("has_audio"):
        L += [f"Tempo: {au['tempo']['bpm'] if au.get('tempo') else 'not periodic'} | onsets {len(au['onsets'])} | "
              f"impacts {[o['time'] for o in au['impacts']]} | whooshes {[(w['start'], w['end']) for w in au['whooshes']]} | "
              f"silences {[(s['start'], s['end']) for s in au['silences']]} | speech-like {[(s['start'], s['end']) for s in au['speech_like']]} | "
              f"loudness {au['loudness']}", "", f"Sync summary: {sync.get('summary')}", "",
              table([[e["tc"], e["visual"], e.get("beat", {}).get("offset_ms", ""), e.get("onset", {}).get("offset_ms", ""),
                      e.get("impact", {}).get("offset_ms", ""), "yes" if "whoosh" in e else ""] for e in sync["events"]],
                    ["Visual event", "Kind", "Beat offset ms", "Onset offset ms", "Impact offset ms", "In whoosh"]), ""]
    else:
        L += ["No audio stream - nothing is stated about sound.", ""]
    L += ["## 47.10 Reference Video Timeline", tl_md, ""]
    L += ["## K. Motion DNA Profile", "Full profile: `motion_dna.json` (draft; not added to the library).", "",
          table([[p["id"], p["category"], p["description"], p["confidence"]] for p in dna["principles"]],
                ["ID", "Category", "Principle", "Conf."]), ""]
    L += ["## L. Reusable Technical Recipes"]
    for title, steps in recipes(sc, mo, ty):
        L += [f"**{title}**"] + [f"{i + 1}. {s}" for i, s in enumerate(steps)] + [""]
    L += ["## M. Original Adaptation Recommendations",
          "1. Keep: measured timing grid, easing families, transition mechanics, reveal grammar, depth layering.",
          "2. Replace: subject, composition, typography design, palette, copy, sound design and music.",
          "3. Run `nexad_reference.py apply-dna --dna motion_dna.json --brief <brief.md>` to scaffold an original "
          "storyboard and production plan (see references/creative-adaptation.md).",
          "4. Never rebuild the reference shot-for-shot without explicit rights.", ""]
    L += ["## N. Confidence and Limitations",
          "- Timestamps: from source PTS; frame indices are source ordinals. Event times are +-1 frame unless stated.",
          "- Camera: 2-D image-plane analysis; no lens/sensor/3-D path recovered." if mo else "",
          *(f"- {x}" for x in (mo["limitations"] if mo else [])),
          *(f"- Audio: {x}" for x in (au.get("limitations", []) if au else [])),
          f"- Typography: {ty['detector']}" if ty else "- Typography: not analysed",
          f"- Frames: {fm['coverage_note']}" if fm else "- Frames: not extracted",
          "- No accuracy percentages are claimed; see tests/TEST_REPORT.md for measured errors on ground-truth clips.", ""]
    L += ["## O. Visual Evidence and Timecodes"]
    sheets = load(wd, "contact_sheets.json")
    if sheets:
        L += [f"- `{s}`" for s in sheets["sheets"]]
    if fm:
        L += ["", table([[f["frame"], f["tc"], ", ".join(f["reasons"]), f"frames/{f['file']}"]
                         for f in fm["frames"] if set(f["reasons"]) - {"uniform"}][:150],
                        ["Frame", "Timecode", "Why", "File"])]
    return "\n".join(x for x in L if x is not None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--focus", default="all")
    a = ap.parse_args()
    wd = Path(a.workdir)
    probe = load(wd, "probe.json")
    if not probe:
        sys.exit("probe.json missing")
    sc, mo, ty, au, fm = (load(wd, n) for n in ("scenes.json", "motion.json", "typography.json", "audio.json",
                                                 "frames_manifest.json"))
    fps = probe["video"]["average_fps"] or 25
    sync = build_sync(sc, mo, ty, au, fps)
    write_json(wd / "sync.json", sync)
    rows, tl_md = build_timeline(sc, mo, ty, au, fps)
    write_json(wd / "timeline.json", [{"timecode": tc(r["t"]), **{k: v for k, v in r.items()}} for r in rows])
    (wd / "timeline.md").write_text("# Reference Video Timeline (47.10)\n\n" + tl_md + "\n", encoding="utf-8")
    dna = build_dna(wd, probe, sc, mo, ty, au, sync)
    write_json(wd / "motion_dna.json", dna)
    rep = build_report(wd, probe, sc, mo, ty, au, fm, sync, tl_md, dna, a.focus)
    (wd / "report.md").write_text(rep + "\n", encoding="utf-8")
    print(f"timeline rows: {len(rows)} | DNA principles: {len(dna['principles'])} -> {wd / 'report.md'}")


if __name__ == "__main__":
    main()
