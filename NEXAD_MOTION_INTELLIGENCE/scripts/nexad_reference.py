#!/usr/bin/env python3
"""NEXAD Motion Intelligence - command runner for the Module 47 commands.

  reference            VIDEO [--segment S E]   standard full analysis
  reference-deep       VIDEO [--segment S E]   deep: dense frames, Farneback flow, wider analysis
  reference-camera     VIDEO                    camera movement only
  reference-motion     VIDEO [--track X Y W H T] object movement + easing
  reference-transition VIDEO                    transitions only
  reference-type       VIDEO                    kinetic typography
  reference-blur       VIDEO                    motion blur
  reference-audio      VIDEO                    sound + visual synchronisation
  extract-dna          --workdir DIR            (re)generate motion_dna.json from an analysis
  apply-dna            --dna FILE --brief FILE  scaffold an ORIGINAL adaptation
  compare-references   DIR DIR [...]            compare motion language of analyses
  build-library        stage|list|approve|reject ...  approval-gated knowledge library

Every analysis writes into analysis/<video-stem>/ (or --workdir) and never
modifies the source video. Each run ends with validate_analysis.py.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable

STEPS = {
    "reference": ["probe", "scenes", "motion", "refine", "type", "audio", "frames", "sheet", "report"],
    "reference-deep": ["probe", "scenes", "motion", "refine", "type", "audio", "frames", "sheet", "report"],
    "reference-camera": ["probe", "scenes", "motion", "refine", "frames", "sheet", "report"],
    "reference-motion": ["probe", "scenes", "motion", "frames", "sheet", "report"],
    "reference-transition": ["probe", "scenes", "motion", "refine", "frames", "sheet", "report"],
    "reference-type": ["probe", "scenes", "type", "frames", "sheet", "report"],
    "reference-blur": ["probe", "scenes", "motion", "frames", "sheet", "report"],
    "reference-audio": ["probe", "scenes", "motion", "refine", "type", "audio", "report"],
}
FOCUS = {"reference": "all", "reference-deep": "all", "reference-camera": "camera", "reference-motion": "motion",
         "reference-transition": "transition", "reference-type": "type", "reference-blur": "blur",
         "reference-audio": "audio"}


def call(script, *args):
    cmd = [PY, str(HERE / script), *map(str, args)]
    print("$", " ".join(cmd[1:]), flush=True)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(f"step failed: {script}")


def analyse(cmd, a):
    video = Path(a.video)
    if not video.exists():
        sys.exit(f"Video not accessible: {video}. Nothing was analysed - no observations can be reported.")
    wd = Path(a.workdir) if a.workdir else Path("analysis") / video.stem
    deep = cmd == "reference-deep"
    level = "deep" if deep else "standard"
    seg = ["--segment", *a.segment] if a.segment else []
    for st in STEPS[cmd]:
        if st == "probe":
            call("video_probe.py", video, "--workdir", wd, "--integrity", a.integrity, *seg)
        elif st == "scenes":
            call("detect_scenes.py", video, "--workdir", wd)
        elif st == "motion":
            extra = ["--track", *a.track] if getattr(a, "track", None) else []
            call("analyze_motion.py", video, "--workdir", wd, "--level", level, *extra)
        elif st == "refine":
            call("detect_scenes.py", video, "--workdir", wd, "--refine")
        elif st == "type":
            call("analyze_typography.py", video, "--workdir", wd, "--width", 640 if deep else 480)
        elif st == "audio":
            call("extract_audio.py", video, "--workdir", wd)
        elif st == "frames":
            fseg = []
            for s in (a.segment and [a.segment]) or []:
                fseg += ["--segment", *s]
            call("extract_frames.py", video, "--workdir", wd, "--level", level, *fseg)
        elif st == "sheet":
            call("generate_contact_sheet.py", "--workdir", wd)
        elif st == "report":
            call("build_report.py", "--workdir", wd, "--focus", FOCUS[cmd])
    call("validate_analysis.py", "--workdir", wd)
    print(f"\nDone. Report: {wd / 'report.md'}  |  Timeline: {wd / 'timeline.md'}  |  DNA draft: {wd / 'motion_dna.json'}")
    print("Next: look at the contact sheets and fill the VISUAL REVIEW blocks before relying on the report.")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd in STEPS:
        ap = argparse.ArgumentParser(prog=f"nexad_reference.py {cmd}")
        ap.add_argument("video")
        ap.add_argument("--workdir")
        ap.add_argument("--segment", nargs=2)
        ap.add_argument("--integrity", default="quick", choices=["full", "quick", "skip"])
        ap.add_argument("--track", nargs=5)
        analyse(cmd, ap.parse_args(rest))
    elif cmd == "extract-dna":
        ap = argparse.ArgumentParser(prog="extract-dna")
        ap.add_argument("--workdir", required=True)
        a = ap.parse_args(rest)
        call("build_report.py", "--workdir", a.workdir)
        call("validate_analysis.py", "--workdir", a.workdir, "--skip-hash")
    elif cmd == "apply-dna":
        call("apply_dna.py", *rest)
    elif cmd == "compare-references":
        call("compare_references.py", *rest)
    elif cmd == "build-library":
        call("build_library.py", *rest)
    else:
        sys.exit(f"unknown command {cmd}\n{__doc__}")


if __name__ == "__main__":
    main()
