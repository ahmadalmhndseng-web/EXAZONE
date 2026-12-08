#!/usr/bin/env python3
"""/build-library - approval-gated reference knowledge library (47.13).

Nothing is ever added to the permanent library automatically.

  stage   --dna motion_dna.json [--ids CAM-1 EAS-1 ...]
          copies principles into knowledge/_staging/ as PENDING candidates
  list    shows staged candidates
  approve CANDIDATE_ID --by NAME [--category camera_library|...]
          moves a candidate into knowledge/<category>/ with an approval record
          (only on an explicit user decision)
  reject  CANDIDATE_ID   deletes a staged candidate

Staged/approved entries store technique only (principle, parameters,
evidence timecodes, limitations) - never frames, audio or identity assets.

Usage: python3 build_library.py <stage|list|approve|reject> ... [--library DIR]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import read_json, write_json  # noqa: E402

DEFAULT_LIB = Path(__file__).resolve().parent.parent / "knowledge"
CAT = {"Camera Language": "camera_library", "Transition Language": "transition_library",
       "Typography Language": "typography_library", "Easing Language": "easing_library",
       "Motion Language": "easing_library", "Blur Language": "motion_blur_library",
       "Depth Language": "composition_library", "Composition Principles": "composition_library",
       "Timing and Rhythm": "composition_library", "Editing Rhythm": "transition_library",
       "Sound Synchronization": "transition_library"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["stage", "list", "approve", "reject"])
    ap.add_argument("candidate", nargs="?")
    ap.add_argument("--dna")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--by")
    ap.add_argument("--category")
    ap.add_argument("--library", default=str(DEFAULT_LIB))
    a = ap.parse_args()
    lib = Path(a.library)
    stg = lib / "_staging"
    stg.mkdir(parents=True, exist_ok=True)
    if a.action == "stage":
        if not a.dna:
            sys.exit("--dna required")
        dna = read_json(a.dna)
        n = 0
        for p in dna["principles"]:
            if a.ids and p["id"] not in a.ids:
                continue
            cid = hashlib.sha1((dna["reference"]["sha256"] + p["id"]).encode()).hexdigest()[:10]
            write_json(stg / f"{cid}.json", {
                "kind": "reference_technique", "candidate_id": cid, "status": "pending_approval",
                "category": CAT.get(p["category"], "composition_library"),
                "source_reference": {"file": dna["reference"]["file"], "sha256": dna["reference"]["sha256"]},
                "principle": p, "staged_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "note": "technique only - no frames, audio or identity assets stored"})
            n += 1
        print(f"staged {n} candidate(s) in {stg} - nothing added to the library. Review, then approve explicitly.")
    elif a.action == "list":
        for f in sorted(stg.glob("*.json")):
            d = read_json(f)
            print(f"{d['candidate_id']}  [{d['category']}]  {d['principle']['id']}: {d['principle']['description'][:90]}")
    elif a.action in ("approve", "reject"):
        if not a.candidate:
            sys.exit("candidate id required")
        f = stg / f"{a.candidate}.json"
        if not f.exists():
            sys.exit(f"no staged candidate {a.candidate}")
        if a.action == "reject":
            f.unlink()
            print("rejected and removed from staging")
            return
        if not a.by:
            sys.exit("--by NAME required: approval must be an explicit user decision")
        d = read_json(f)
        d["status"] = "approved"
        d["approval"] = {"approved_by": a.by, "approved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        cat = a.category or d["category"]
        dest = lib / cat / f"ref_{a.candidate}.json"
        write_json(dest, d)
        f.unlink()
        print(f"approved -> {dest}")


if __name__ == "__main__":
    main()
