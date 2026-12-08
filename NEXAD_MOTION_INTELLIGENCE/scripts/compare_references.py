#!/usr/bin/env python3
"""/compare-references - compare the motion language of several analysed references.

Reads each workdir (probe, scenes, motion, typography, audio, motion_dna)
and writes a side-by-side comparison of measured quantities only:
shot lengths, cut rate, transition mix, camera-move mix and durations,
easing families, overshoot use, typography reveal units and stagger,
blur behaviour, parallax/layers, tempo and cut-on-beat counts.

Usage: python3 compare_references.py WORKDIR WORKDIR [...] [--out comparison.md]
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import read_json, write_json  # noqa: E402


def j(wd, n):
    p = Path(wd) / n
    return read_json(p) if p.exists() else None


def profile(wd):
    pr, sc, mo, ty, au, sy = (j(wd, n) for n in ("probe.json", "scenes.json", "motion.json", "typography.json",
                                                 "audio.json", "sync.json"))
    r = {"reference": pr["source"]["file_name"] if pr else str(wd),
         "duration_s": pr["duration_s"] if pr else None,
         "format": f"{pr['video']['display_width']}x{pr['video']['display_height']} @ {pr['video']['average_fps']}" if pr else None}
    if sc:
        r["shots"] = len(sc["scenes"])
        r["ASL_s"] = sc["editing_rhythm"]["average_shot_length_s"]
        r["shots_per_min"] = sc["editing_rhythm"]["cuts_per_minute"]
        r["transitions"] = dict(Counter(t["type"] for t in sc["transitions"])) or "cuts only"
    if mo:
        segs = mo["camera_segments"]
        r["camera_moves"] = dict(Counter(s["movement"].split(" (")[0].split(" + ")[0] for s in segs)) or "none"
        r["camera_move_median_s"] = round(float(np.median([s["duration_s"] for s in segs])), 3) if segs else None
        fam = [s["easing_fit"]["family_group"] for s in segs if s["easing_fit"]]
        fam += [o[k]["family_group"] for o in mo["object_events"] for k in ("position_easing", "scale_easing") if o.get(k)]
        r["easing_groups"] = dict(Counter(fam)) or "n/a"
        r["overshoot_moves"] = sum(1 for o in mo["object_events"] for k in ("position_easing", "scale_easing")
                                   if o.get(k) and o[k]["shape"]["overshoot"] > 0.02)
        r["parallax_layers"] = [s["layers"]["speed_layers_relative"] for s in segs if s.get("layers") and s["layers"]["layer_count"] >= 2] or "none"
        r["blur"] = [b["interpretation"].split(" - ")[0] for b in mo["blur_analysis"] if b["frames_with_blur_index_gt_0.3"]] or "little"
    if ty:
        r["type_reveals"] = dict(Counter(e["reveal_unit"] for e in ty["elements"])) or "none"
        st = [e["stagger_s"] for e in ty["elements"] if e.get("stagger_s")]
        r["type_stagger_s"] = round(float(np.median(st)), 3) if st else None
    if au and au.get("has_audio"):
        r["tempo_bpm"] = au["tempo"]["bpm"] if au.get("tempo") else "not periodic"
        r["impacts"] = len(au["impacts"])
    if sy and sy.get("available"):
        r["cuts_on_beat"] = sy["summary"].get("cuts_on_beat")
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workdirs", nargs="+")
    ap.add_argument("--out", default="comparison.md")
    a = ap.parse_args()
    profs = [profile(w) for w in a.workdirs]
    keys = []
    for p in profs:
        keys += [k for k in p if k not in keys]
    md = ["# Reference comparison - motion language (measured)", "",
          "| Metric | " + " | ".join(p["reference"] for p in profs) + " |", "|---|" + "---|" * len(profs)]
    for k in keys[1:]:
        md.append(f"| {k} | " + " | ".join(str(p.get(k, "-")).replace("|", "/") for p in profs) + " |")
    md += ["", "Shared traits are candidates for a combined Motion DNA; differences show which choices are "
               "reference-specific. Approve nothing into the library without review."]
    Path(a.out).write_text("\n".join(md) + "\n", encoding="utf-8")
    write_json(Path(a.out).with_suffix(".json"), profs)
    print("\n".join(md))


if __name__ == "__main__":
    main()
