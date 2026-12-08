#!/usr/bin/env python3
"""Validate an analysis bundle (47.13 / 47.14 quality gate).

Checks (ERROR fails the run, WARN is reported):
  * source preservation   - source file still exists and its SHA-256 matches probe.json
  * timestamp sanity      - every time inside [0, duration], start <= end,
                            frame indices inside [0, frame_count)
  * evidence labelling    - measured/estimated labels on camera, object, type, transitions
  * honesty rules         - no invented accuracy percentages, no shutter-angle
                            claims, no font identification, no exact camera
                            parameters (focal length, sensor) in report/DNA
  * report completeness   - sections A-O and the exact 47.10 timeline header
  * Motion DNA schema     - every principle has description, evidence timestamps,
                            interpretation, confidence (high|medium|low),
                            reusability, implementation, limitations
  * library guard         - knowledge entries must carry an explicit approval record

Usage: python3 validate_analysis.py --workdir DIR [--library KNOWLEDGE_DIR] [--skip-hash]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import read_json, sha256_file, write_json  # noqa: E402

TIMELINE_HEADER = "| Timecode | Scene | Camera | Object Motion | Typography | Transition | Blur | Audio |"
SECTIONS = [f"## {c}." for c in "ABCDEFGHIJKLMNO"]
DNA_FIELDS = ["description", "evidence_timestamps", "technical_interpretation", "confidence", "reusability",
              "suggested_implementation", "limitations"]
BANNED = [
    (r"\b\d{1,3}(\.\d+)?\s?%\s*(accura|precis|correct|reliab)", "invented accuracy percentage"),
    (r"(accura|precis)\w*\s*(of|:|=)\s*\d{1,3}(\.\d+)?\s?%", "invented accuracy percentage"),
    (r"shutter angle\s*(of|is|was|=|:)\s*\d", "shutter angle claimed from visuals"),
    (r"focal length\s*(of|is|was|=|:)\s*\d", "exact focal length claimed"),
    (r"\b(font|typeface)\s*(is|was|=|:)\s*(?!not\b)[A-Z][\w-]+", "font identification claimed"),
]


def tc_to_s(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--library")
    ap.add_argument("--skip-hash", action="store_true")
    a = ap.parse_args()
    wd = Path(a.workdir)
    errors, warns, passed = [], [], []

    def chk(ok, msg, warn=False):
        (passed if ok else (warns if warn else errors)).append(msg)

    probe = read_json(wd / "probe.json")
    dur = probe["duration_s"] + 0.05
    nfr = probe["video"]["frame_count"]
    src = Path(probe["source"]["path"])
    if not a.skip_hash:
        chk(src.exists(), f"source still present: {src.name}")
        if src.exists():
            chk(sha256_file(src) == probe["source"]["sha256"], "source unchanged (SHA-256 matches probe)")

    def times_ok(name, items, keys, fkeys=()):
        bad = []
        for it in items:
            vals = [it.get(k) for k in keys if it.get(k) is not None]
            if any(not (-0.001 <= v <= dur) for v in vals):
                bad.append(it)
            if len(vals) == 2 and vals[0] > vals[1] + 1e-6:
                bad.append(it)
            for fk in fkeys:
                if it.get(fk) is not None and not (0 <= it[fk] < nfr):
                    bad.append(it)
        chk(not bad, f"{name}: {len(items)} items, timestamps/frames in range" + (f" ({len(bad)} bad)" if bad else ""))

    sc = read_json(wd / "scenes.json") if (wd / "scenes.json").exists() else None
    if sc:
        times_ok("scenes", sc["scenes"], ["start_time", "end_time"], ["start_frame", "end_frame"])
        times_ok("cuts", sc["cuts"], ["time"], ["frame"])
        times_ok("transitions", sc["transitions"], ["start_time", "end_time"], ["start_frame", "end_frame"])
        st = [s["start_time"] for s in sc["scenes"]]
        chk(st == sorted(st), "scenes are in time order")
        chk(all("evidence" in t for t in sc["transitions"]), "transitions carry evidence labels")
    mo = read_json(wd / "motion.json") if (wd / "motion.json").exists() else None
    if mo:
        times_ok("camera segments", mo["camera_segments"], ["start_time", "end_time"], ["start_frame", "end_frame"])
        times_ok("object events", mo["object_events"], ["start_time", "end_time"])
        chk(all("evidence" in s for s in mo["camera_segments"] + mo["object_events"]), "motion items carry evidence labels")
        chk(all(s["easing_fit"] is None or "estimated" in s["easing_fit"]["evidence"] for s in mo["camera_segments"]),
            "easing fits labelled as estimated")
        chk(bool(mo.get("limitations")), "motion limitations stated")
    ty = read_json(wd / "typography.json") if (wd / "typography.json").exists() else None
    if ty:
        times_ok("text elements", ty["elements"], ["first_appearance", "last_appearance"])
        chk(all(e["font_category"].startswith("not identified") or e.get("font_verified") for e in ty["elements"]),
            "no unverified font identification")
    au = read_json(wd / "audio.json") if (wd / "audio.json").exists() else None
    if au and au.get("has_audio"):
        times_ok("audio onsets", au["onsets"], ["time"])
    rep = (wd / "report.md").read_text(encoding="utf-8") if (wd / "report.md").exists() else ""
    chk(bool(rep), "report.md exists")
    if rep:
        missing = [s for s in SECTIONS if s not in rep]
        chk(not missing, "report has sections A-O" + (f" (missing {missing})" if missing else ""))
        chk(TIMELINE_HEADER in rep, "report contains the 47.10 timeline with the required columns")
        for t in re.findall(r"\| (\d\d:\d\d:\d\d\.\d{3}) \|", rep):
            if tc_to_s(t) > dur:
                errors.append(f"timeline timecode beyond duration: {t}")
                break
    dna = read_json(wd / "motion_dna.json") if (wd / "motion_dna.json").exists() else None
    if dna:
        bad = [p["id"] for p in dna["principles"] if any(f not in p or p[f] in (None, "", []) for f in DNA_FIELDS)
               or p["confidence"] not in ("high", "medium", "low")]
        chk(not bad, f"Motion DNA: {len(dna['principles'])} principles complete" + (f" (incomplete: {bad})" if bad else ""))
        ev_bad = [p["id"] for p in dna["principles"] for t in p["evidence_timestamps"] if tc_to_s(t) > dur]
        chk(not ev_bad, "Motion DNA evidence timestamps inside the video")
        chk("not in permanent library" in dna.get("library_status", ""), "DNA not auto-added to the library")
    text = rep + json.dumps(dna or {}, ensure_ascii=False)
    for rx, why in BANNED:
        m = re.search(rx, text, re.I)
        chk(m is None, f"honesty: no {why}" + (f" -> '{m.group(0)}'" if m else ""))
    if a.library:
        lib = Path(a.library)
        for f in lib.rglob("*.json"):
            if "_staging" in f.parts:
                continue
            d = read_json(f)
            if d.get("kind") == "reference_technique":
                ap_ = d.get("approval") or {}
                chk(bool(ap_.get("approved_by")) and bool(ap_.get("approved_at")),
                    f"library entry {f.name} has an approval record")
    out = {"errors": errors, "warnings": warns, "passed": passed, "ok": not errors}
    write_json(wd / "validation.json", out)
    for p in passed:
        print("  PASS ", p)
    for w in warns:
        print("  WARN ", w)
    for e in errors:
        print("  FAIL ", e)
    print(f"validation: {'OK' if not errors else 'FAILED'} ({len(passed)} passed, {len(warns)} warnings, {len(errors)} errors)")
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
