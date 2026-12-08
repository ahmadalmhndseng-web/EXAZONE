#!/usr/bin/env python3
"""/apply-dna - 47.12 ORIGINAL CREATIVE ADAPTATION scaffold.

Takes a Motion DNA profile and a new project brief and writes a
production-translation document that keeps REFERENCE TECHNIQUE and
ORIGINAL EXECUTION separate:

  * the brief (verbatim) and the selected reusable principles
  * an exclusion checklist (identity elements that must not transfer)
  * a timing grid for the new duration (beat grid if the DNA has a tempo,
    shot-length distribution otherwise)
  * easing tokens (CSS / GSAP) taken from the measured fits
  * an empty ORIGINAL EXECUTION storyboard to be designed - the script
    never invents creative content or copies the reference's shots

Usage: python3 apply_dna.py --dna motion_dna.json --brief brief.md
         [--duration 15] [--analysis WORKDIR] [--out production_translation.md]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import read_json  # noqa: E402

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dna", required=True, nargs="+")
    ap.add_argument("--brief", required=True)
    ap.add_argument("--duration", type=float)
    ap.add_argument("--analysis", nargs="*", default=[])
    ap.add_argument("--out", default="production_translation.md")
    a = ap.parse_args()
    brief = Path(a.brief).read_text(encoding="utf-8")
    dnas = [read_json(p) for p in a.dna]
    dur = a.duration
    if dur is None:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(s|sec|seconds|ثانية)", brief)
        dur = float(m.group(1)) if m else 15.0
    principles = [p for d in dnas for p in d["principles"]]
    selected = [p for p in principles if p["confidence"] in ("high", "medium") and not p["reusability"].startswith("low")]
    bpm = asl = None
    easing = []
    for wd in a.analysis:
        au = Path(wd) / "audio.json"
        sc = Path(wd) / "scenes.json"
        mo = Path(wd) / "motion.json"
        if au.exists():
            t = read_json(au).get("tempo")
            bpm = bpm or (t and t["bpm"])
        if sc.exists():
            asl = asl or read_json(sc)["editing_rhythm"]["median_shot_length_s"]
        if mo.exists():
            m = read_json(mo)
            for s in m["camera_segments"]:
                if s["easing_fit"]:
                    easing.append(("camera " + s["dominant_component"], s["easing_fit"]))
            for o in m["object_events"]:
                for k in ("position_easing", "scale_easing"):
                    if o.get(k):
                        easing.append(("element " + o["motion"], o[k]))
    L = ["# Production Translation - original adaptation", "",
         "> REFERENCE TECHNIQUE = general principles below. ORIGINAL EXECUTION = everything you design in "
         "section 5. Nothing in section 5 may reproduce the reference's identity or shots.", "",
         "## 1. New project brief", "", brief.strip(), "",
         "## 2. Reference techniques selected (from Motion DNA)", ""]
    for p in selected:
        L.append(f"- **{p['id']} {p['category']}** - {p['description']}  \n  Implementation: "
                 f"{p['suggested_implementation']}  \n  Confidence {p['confidence']}; limits: {p['limitations']}")
    L += ["", "## 3. Excluded (must not transfer)", "",
          "- [ ] Logos, brand names, product designs, mascots/characters",
          "- [ ] Distinctive artwork, illustrations, 3-D assets, textures",
          "- [ ] Exact scene layouts, framings and shot order of the reference",
          "- [ ] Copy / taglines / on-screen text content and the reference's typefaces",
          "- [ ] Colour palette used as identity; music and sound design",
          "- [ ] Reference-specific items listed in the DNA: "
          + "; ".join(str(d.get("excluded_identity_elements", {}).get("items_found")) for d in dnas), "",
          "## 4. Timing grid for the new piece", ""]
    if bpm:
        period = 60 / bpm
        beats = np.arange(0, dur + 1e-6, period)
        L += [f"Beat grid {bpm} BPM ({period:.3f} s). Candidate cut / landing points (every 2 beats):", "",
              ", ".join(f"{b:.2f}" for b in beats[::2]), ""]
    if asl:
        n = max(1, int(round(dur / asl)))
        L += [f"Reference median shot length {asl} s -> about {n} shots in {dur:g} s.", ""]
    if easing:
        L += ["Easing tokens (measured on the reference, reusable as technique):", "", "```css"]
        seen = set()
        for name, f in easing:
            key = f["best_family"]
            if key in seen:
                continue
            seen.add(key)
            L.append(f"--ease-{key}: {f['bezier_fit']['css']};  /* {name}; GSAP {f['gsap']} */")
        L += ["```", ""]
    tpl = TEMPLATE_DIR / "storyboard_template.md"
    L += ["## 5. ORIGINAL EXECUTION - new concept and storyboard (to design)", "",
          "Concept (one paragraph, about the NEW product/message): _to write_", "",
          "Composition: _different framings from the reference_ | Typography: _original typeface and treatment_ | "
          "Camera: _new choreography using the selected move types_ | Transitions: _new motivated transitions_", "",
          tpl.read_text(encoding="utf-8") if tpl.exists() else "", "",
          "## 6. Technical implementation plan", "",
          "- Tool: (After Effects / Remotion / GSAP+Playwright / Blender)",
          "- Build order: layout -> camera rig -> element animation -> transitions -> type -> blur -> sound",
          "- Apply easing tokens from section 4; keep measured durations as starting values, then tune",
          "- Review against the exclusion checklist before delivery", ""]
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"selected {len(selected)} principles -> {a.out}")


if __name__ == "__main__":
    main()
