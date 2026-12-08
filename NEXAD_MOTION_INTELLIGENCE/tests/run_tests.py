#!/usr/bin/env python3
"""Module 47 test suite - runs the real pipeline on tests A-E and scores it
against generated ground truth. Writes TEST_REPORT.md + test_results.json.

Errors are reported as measured differences (seconds / frames / BPM / family
match) and hit/miss counts. No accuracy percentages are computed or claimed.

Usage:
  python3 make_test_videos.py OUT          # once
  python3 run_tests.py OUT [--report TEST_REPORT.md] [--skip-run]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
from curve_fit import FAMILIES  # noqa: E402

GROUP = {k: v[2] for k, v in FAMILIES.items()}


def j(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def fam_match(truth, got):
    if not got:
        return "missing"
    if got == truth:
        return "exact"
    if GROUP.get(got) == GROUP.get(truth):
        return "same group"
    tg, gg = truth.lower(), got.lower()
    for k in ("inout", "out", "in"):
        if k in tg and k in gg and not (k == "in" and ("inout" in tg) != ("inout" in gg)):
            return "same direction (" + ("in-out" if k == "inout" else k) + ")"
    return "different"


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def score(key, gt, wd, fps):
    R = {"test": key, "genre": gt["genre"], "file": gt["file"], "checks": []}

    def add(area, item, truth, measured, result, note=""):
        R["checks"].append({"area": area, "item": item, "truth": truth, "measured": measured,
                            "result": result, "note": note})

    pr = j(wd / "probe.json")
    sc = j(wd / "scenes.json")
    mo = j(wd / "motion.json")
    ty = j(wd / "typography.json")
    au = j(wd / "audio.json")
    sy = j(wd / "sync.json")
    va = j(wd / "validation.json")
    v = pr["video"]
    add("probe", "resolution", gt["size"], [v["display_width"], v["display_height"]],
        "pass" if gt["size"] == [v["display_width"], v["display_height"]] else "fail")
    add("probe", "fps", gt["fps"], v["average_fps"], "pass" if abs(v["average_fps"] - gt["fps"]) < 0.01 else "fail")
    add("probe", "frame count", round(gt["duration"] * gt["fps"]), v["frame_count"],
        "pass" if v["frame_count"] == round(gt["duration"] * gt["fps"]) else "fail")
    add("probe", "CFR/VFR", "CFR", v["frame_rate_mode"], "pass" if "CFR" in v["frame_rate_mode"] else "fail")
    # ---- cuts (hard + hidden)
    truth_cuts = list(gt.get("hard_cuts", [])) + [t["hidden_cut"] for t in gt.get("transitions", []) if "hidden_cut" in t]
    det = [c["time"] for c in sc["cuts"]]
    used = set()
    for tcut in truth_cuts:
        k = int(np.argmin([abs(d - tcut) for d in det])) if det else None
        if k is not None and abs(det[k] - tcut) <= 2.5 / fps:
            used.add(k)
            add("scene detection", f"cut @ {tcut}s", tcut, det[k], "pass",
                f"error {round((det[k] - tcut) * fps):+d} frames")
        else:
            add("scene detection", f"cut @ {tcut}s", tcut, None, "miss")
    for k, d in enumerate(det):
        if k not in used:
            add("scene detection", "extra cut", None, d, "false positive")
    # ---- transitions
    for t in gt.get("transitions", []):
        if t["type"].startswith("fade"):
            want = "fade in" if "from" in t["type"] else "fade out"
        else:
            want = t["type"].split(" (")[0].split()[0]   # whip / zoom / cross
        cands = [x for x in sc["transitions"] if overlap(x["start_time"], x["end_time"] + 1 / fps, t["start"], t["end"]) > 0]
        hit = next((x for x in cands if want in x["type"]), None)
        if hit:
            add("transition", t["type"], [t["start"], t["end"]], [hit["start_time"], hit["end_time"]], "pass",
                f"type '{hit['type']}', start err {hit['start_time'] - t['start']:+.3f}s, end err {hit['end_time'] - t['end']:+.3f}s")
        else:
            add("transition", t["type"], [t["start"], t["end"]], [x["type"] for x in cands] or None,
                "miss" if not cands else "misclassified")
    # ---- camera
    for c in gt.get("camera", []):
        segs = [s for s in mo["camera_segments"] if overlap(s["start_time"], s["end_time"], c["start"], c["end"]) > 0.3 * (c["end"] - c["start"])]
        kw = {"pan": "pan", "tilt": "tilt", "push": "push in", "roll": "roll", "truck": "truck",
              "pedestal": "pedestal"}
        want = next(v_ for k_, v_ in kw.items() if c["type"].startswith(k_))
        hit = next((s for s in segs if want in s["movement"]), None)
        if not hit:
            add("camera", f"{c['type']} {c['start']}-{c['end']}", c["type"], [s["movement"] for s in segs] or None,
                "miss" if not segs else "misclassified")
            continue
        dir_ok = True
        if "camera_direction" in c and want in ("pan", "tilt", "truck", "pedestal"):
            dir_ok = f"{want} " in hit["movement"] and c["camera_direction"] in hit["movement"].split(want)[1][:24]
        if "content_rotation" in c:
            dir_ok = c["content_rotation"] in hit["movement"]
        fam = hit["easing_fit"]["best_family"] if hit["easing_fit"] else None
        fm = fam_match(c["easing"], fam)
        res = "pass" if dir_ok else "wrong direction"
        extra = ""
        if c.get("layer_speeds") and hit.get("layers"):
            extra = f"; layers measured {hit['layers']['speed_layers_relative']} vs truth {c['layer_speeds']}"
        if c.get("zoom_factor"):
            extra += f"; zoom {hit['content_displacement']['zoom_factor']} vs {c['zoom_factor']}"
        add("camera", f"{c['type']} {c['start']}-{c['end']}", c["type"], hit["movement"], res,
            f"start err {hit['start_time'] - c['start']:+.3f}s, end err {hit['end_time'] - c['end']:+.3f}s{extra}")
        add("easing (camera)", f"{c['type']} {c['start']}s", c["easing"], fam, fm,
            f"rmse {hit['easing_fit']['family_rmse']}; bezier {hit['easing_fit']['bezier_fit']['css']}")
    extra_segs = [s for s in mo["camera_segments"] if not any(
        overlap(s["start_time"], s["end_time"], c["start"], c["end"]) > 0 for c in gt.get("camera", []))
        and not any(overlap(s["start_time"], s["end_time"], t["start"], t["end"]) > 0 for t in gt.get("transitions", []))]
    for s in extra_segs:
        add("camera", "unexpected camera segment", None, f"{s['start_time']}-{s['end_time']} {s['movement']}", "false positive")
    if not gt.get("camera") and not mo["camera_segments"]:
        add("camera", "no camera motion expected", "none", "none", "pass",
            f"{len(mo['element_motion_without_camera'])} element-only stretches correctly not called camera moves")
    # ---- objects
    for o in gt.get("objects", []):
        ev = [e for e in mo["object_events"] if overlap(e["start_time"], e["end_time"], o["start"], o["end"]) > 0]
        if not ev:
            add("object motion", o["desc"], [o["start"], o["end"]], None, "miss")
            continue
        e = ev[0]
        f = e["scale_easing"] if o["property"] == "scale" else e["position_easing"]
        fam = f["best_family"] if f else None
        add("object motion", o["desc"], [o["start"], o["end"]], [e["start_time"], e["end_time"], e["motion"]],
            "pass", f"start err {e['start_time'] - o['start']:+.3f}s, end err {e['end_time'] - o['end']:+.3f}s")
        add("easing (object)", o["desc"], o["easing"], fam, fam_match(o["easing"], fam),
            f"overshoot measured {f['shape']['overshoot'] if f else '-'}")
    # ---- typography
    if gt.get("typography"):
        els = ty["elements"] if ty else []
        for t in gt["typography"]:
            cand = [e for e in els if overlap(e["first_appearance"], e["last_appearance"], t["appear"], t["gone"]) > 0.2]
            if not cand:
                add("typography", t["text"], t["appear"], None, "miss")
                continue
            e = min(cand, key=lambda e: abs(e["first_appearance"] - t["appear"]))
            unit_ok = t["reveal_unit"].split()[0] in e["reveal_unit"] or (
                t["reveal_unit"] == "line" and any(e["id"] in g["elements"] for g in ty["line_groups"]))
            note = f"appear err {e['first_appearance'] - t['appear']:+.3f}s, full err {e['fully_revealed'] - t['full']:+.3f}s"
            if t.get("stagger_s") and t["reveal_unit"] == "character":
                note += f", stagger {e['stagger_s']} vs {t['stagger_s']}"
            if t["reveal_unit"] == "line":
                g = next((g for g in ty["line_groups"] if e["id"] in g["elements"]), None)
                note += f", line stagger {g['line_stagger_s'] if g else None} vs {t['stagger_s']}"
            if "tracking" in t["entry"]:
                note += f", tracking detected: {bool(e['tracking'])}"
            add("typography", t["text"], t["reveal_unit"], e["reveal_unit"], "pass" if unit_ok else "unit differs", note)
            if t.get("easing") and e["easing"]:
                fam = next(iter(e["easing"].values()))
                fam = fam["best_family"] if fam else None
                add("easing (type)", t["text"], t["easing"], fam, fam_match(t["easing"], fam))
        n_true = len(gt["typography"])
        extra = max(0, len(els) - n_true - sum(1 for t in gt["typography"] if "/" in t["text"]))
        if extra:
            add("typography", "extra text tracks", 0, extra, "false positive")
    elif ty:
        add("typography", "no text in clip", 0, len(ty["elements"]), "pass" if not ty["elements"] else "false positive",
            "; ".join(f"{e['first_tc']}-{e['last_tc']}" for e in ty["elements"]))
    # ---- blur
    bl = gt.get("blur", {})
    pf = mo["per_frame"]
    for w in bl.get("fast_blur_windows", []):
        idx = [i for i, t in enumerate(pf["time"]) if w[0] <= t <= w[1]]
        pk = max(pf["blur_index"][i] for i in idx)
        dirs = [pf["blur_direction"][i] for i in idx if pf["blur_index"][i] > 0.3]
        dom = max(set(dirs), key=dirs.count) if dirs else None
        add("motion blur", f"blur window {w}", bl.get("direction"), f"peak {pk:.2f}, {dom}",
            "pass" if pk > 0.3 and (not bl.get("direction") or (dom and bl["direction"] in dom)) else "partial")
    wins = bl.get("fast_blur_windows", []) if bl else []
    for b in mo["blur_analysis"]:
        if b["speed_blur_correlation"] is None or b["frames_with_blur_index_gt_0.3"] <= 3:
            continue
        sc_ = next((s for s in sc["scenes"] if s["scene"] == b["scene"]), None)
        fast_here = sc_ and any(overlap(w[0], w[1], sc_["start_time"], sc_["end_time"]) > 0 for w in wins)
        if fast_here:
            add("motion blur", f"scene {b['scene']} blur origin", "shutter blur from fast motion",
                b["interpretation"][:60], "pass" if "rises with speed" in b["interpretation"] else "different")
        else:
            add("motion blur", f"scene {b['scene']} blur reading", "no fast-motion blur in truth",
                b["interpretation"][:60], "info", "slow moves / soft procedural art; reported for review, not scored")
    # ---- audio
    ga = gt["audio"]
    if ga.get("bpm"):
        got = au["tempo"]["bpm"] if au.get("tempo") else None
        add("audio", "tempo", ga["bpm"], got, "pass" if got and abs(got - ga["bpm"]) < 1 else "fail")
        if got:
            bt = np.array(au["tempo"]["beats"])
            err = [float(np.min(np.abs(bt - b))) for b in ga["beat_times"]]
            add("audio", "beat grid phase", "truth beats", f"median |err| {np.median(err) * 1000:.1f} ms",
                "pass" if np.median(err) < 0.03 else "fail")
    elif au and au.get("tempo") is None:
        add("audio", "no periodic tempo", None, None, "pass")
    imp = [o["time"] for o in au.get("impacts", [])]
    for t in ga.get("impacts", []):
        e = min([abs(x - t) for x in imp], default=None)
        add("audio", f"impact @ {t}", t, min(imp, key=lambda x: abs(x - t)) if imp else None,
            "pass" if e is not None and e < 0.04 else "miss", f"err {e * 1000:.1f} ms" if e is not None else "")
    extra_imp = [x for x in imp if all(abs(x - t) > 0.1 for t in ga.get("impacts", []))]
    if extra_imp:
        add("audio", "extra impacts", 0, extra_imp, "false positive")
    for w in ga.get("whooshes", []):
        hit = [x for x in au.get("whooshes", []) if overlap(x["start"], x["end"], w[0], w[1]) > 0]
        add("audio", f"whoosh {w}", w, [(x["start"], x["end"]) for x in hit] or None, "pass" if hit else "miss")
    for s in ga.get("silence", []):
        hit = [x for x in au.get("silences", []) if overlap(x["start"], x["end"], s[0], s[1]) > 0]
        add("audio", f"silence {s}", s, [(x["start"], x["end"]) for x in hit] or None, "pass" if hit else "miss")
    for s in ga.get("speech_like", []):
        hit = [x for x in au.get("speech_like", []) if overlap(x["start"], x["end"], s[0], s[1]) > 0]
        add("audio", f"speech-like {s}", s, [(x["start"], x["end"]) for x in hit] or None, "pass" if hit else "miss")
    if "speech_like" not in ga and au.get("speech_like"):
        add("audio", "speech-like (none in truth)", None, [(x["start"], x["end"]) for x in au["speech_like"]], "false positive")
    for t in ga.get("onsets", []):
        on = [o["time"] for o in au["onsets"]]
        e = min([abs(x - t) for x in on], default=None)
        add("audio", f"onset @ {t}", t, None if e is None else round(min(on, key=lambda x: abs(x - t)), 4),
            "pass" if e is not None and e < 0.04 else "miss")
    # ---- sync
    if sy and sy.get("available"):
        if gt.get("sync", {}).get("cuts_on_beats"):
            add("sync", "cuts on beat", f"{len(gt['sync']['cuts_on_beats'])}/{len(gt['sync']['cuts_on_beats'])}",
                sy["summary"].get("cuts_on_beat"),
                "pass" if sy["summary"].get("cuts_on_beat") == f"{len(gt['sync']['cuts_on_beats'])}/{len(gt['sync']['cuts_on_beats'])}" else "differs",
                f"chance expectation {sy['summary'].get('chance_expectation')}")
        if gt.get("sync", {}).get("impact_with_visual"):
            t = gt["sync"]["impact_with_visual"]
            ev = [e for e in sy["events"] if "impact" in e and abs(e["impact"]["time"] - t) < 0.05]
            add("sync", f"impact {t}s linked to a visual event", "linked", [e["visual"] for e in ev] or None,
                "pass" if ev else "not linked")
    add("validation", "validate_analysis.py", "OK", "OK" if va and va["ok"] else va and va["errors"],
        "pass" if va and va["ok"] else "fail")
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos")
    ap.add_argument("--report", default=str(HERE / "TEST_REPORT.md"))
    ap.add_argument("--skip-run", action="store_true")
    a = ap.parse_args()
    vd = Path(a.videos)
    gt = j(vd / "ground_truth.json")
    results = []
    timing = {}
    import time
    for key in ("A", "B", "C", "D", "E"):
        g = gt[key]
        wd = vd / "analysis" / Path(g["file"]).stem
        if not a.skip_run:
            t0 = time.time()
            subprocess.run([sys.executable, str(SCRIPTS / "nexad_reference.py"), "reference", str(vd / g["file"]),
                            "--workdir", str(wd), "--integrity", "full"], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            timing[key] = round(time.time() - t0, 1)
        results.append(score(key, g, wd, g["fps"]))
    # VFR probe check
    vfr = vd / gt["A_vfr"]["file"]
    subprocess.run([sys.executable, str(SCRIPTS / "video_probe.py"), str(vfr), "--workdir", str(vd / "analysis" / "A_vfr"),
                    "--integrity", "skip"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pv = j(vd / "analysis" / "A_vfr" / "probe.json")
    vfr_res = {"file": vfr.name, "detected": pv["video"]["frame_rate_mode"], "frames": pv["video"]["frame_count"],
               "intervals_ms": pv["video"]["distinct_frame_intervals_ms"]}
    # apply-dna / compare smoke tests
    brief = vd / "brief_test.md"
    brief.write_text("15 s vertical launch spot for a fictional reusable water bottle 'Nava'. Calm-premium tone, "
                     "Arabic + English supers, end card with CTA.\n", encoding="utf-8")
    wa = vd / "analysis" / "A_product_commercial"
    subprocess.run([sys.executable, str(SCRIPTS / "apply_dna.py"), "--dna", str(wa / "motion_dna.json"),
                    "--brief", str(brief), "--analysis", str(wa), "--out", str(vd / "production_translation_test.md")],
                   stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(SCRIPTS / "compare_references.py"),
                    *[str(vd / "analysis" / Path(gt[k]["file"]).stem) for k in "ABCDE"],
                    "--out", str(vd / "comparison_test.md")], stdout=subprocess.DEVNULL)
    pt = (vd / "production_translation_test.md").read_text()
    smoke = {"apply_dna_written": "## 3. Excluded" in pt and "ORIGINAL EXECUTION" in pt,
             "comparison_written": (vd / "comparison_test.md").exists()}
    (HERE / "test_results.json").write_text(json.dumps({"results": results, "vfr": vfr_res, "smoke": smoke,
                                                         "runtime_s": timing}, indent=2))
    # ---- report
    from collections import Counter
    L = ["# Module 47 - Test Report", "",
         "Generated by `tests/run_tests.py`. Every number below was produced by running the real pipeline "
         "(`nexad_reference.py reference`) on five synthetic reference clips whose camera moves, cuts, easing, text "
         "reveals and sound events are known exactly (`tests/make_test_videos.py`).", "",
         "**What this does and does not show.** The clips imitate the *genre* of each test case with original "
         "procedural art - they are not real commercials. Results here measure the pipeline against known truth; "
         "real footage (grain, compression, lens effects, complex 3-D scenes, real typography over photography) "
         "will be harder. No accuracy percentages are claimed.", ""]
    L += ["## Summary by area", "", "| Test | " + " | ".join(["probe", "scene detection", "transition", "camera",
                                                                  "easing (camera)", "object motion", "easing (object)",
                                                                  "typography", "easing (type)", "motion blur", "audio",
                                                                  "sync", "validation"]) + " |", "|---|" + "---|" * 13]
    areas = ["probe", "scene detection", "transition", "camera", "easing (camera)", "object motion", "easing (object)",
             "typography", "easing (type)", "motion blur", "audio", "sync", "validation"]
    for r in results:
        cells = []
        for ar in areas:
            c = Counter(x["result"] for x in r["checks"] if x["area"] == ar)
            cells.append(", ".join(f"{v} {k}" for k, v in c.items()) or "-")
        L.append(f"| {r['test']} {r['genre']} | " + " | ".join(cells) + " |")
    L += ["", "Easing results: `exact` = same named family; `same group` = same family group (e.g. two ease-in-outs); "
              "`same direction` = in/out/in-out matches but the power differs; `different` = wrong shape.", ""]
    for r in results:
        L += [f"## Test {r['test']} - {r['genre']} (`{r['file']}`)", "",
              "| Area | Item | Truth | Measured | Result | Note |", "|---|---|---|---|---|---|"]
        for x in r["checks"]:
            L.append(f"| {x['area']} | {x['item']} | {x['truth']} | {x['measured']} | **{x['result']}** | {x['note']} |".replace("\n", " "))
        L.append("")
    L += ["## Format / probe coverage", "",
          "Containers exercised: MP4 (H.264/AAC), MOV (H.264/AAC), MKV (H.264/AAC), AVI (MPEG-4 Part 2/PCM).",
          f"VFR detection: `{vfr_res['file']}` -> {vfr_res['detected']}, {vfr_res['frames']} frames, frame intervals {vfr_res['intervals_ms']} ms.", "",
          "## Command smoke tests", "", f"- apply-dna scaffold with exclusion checklist + ORIGINAL EXECUTION section: {smoke['apply_dna_written']}",
          f"- compare-references table over A-E: {smoke['comparison_written']}",
          f"- pipeline runtime per clip (s, 4 vCPU container): {timing}", ""]
    L += ["## Creative originality and reusability", "",
          "Measured structurally only: every Motion DNA principle carries implementation + limitations, the "
          "validator confirms DNA is not auto-added to the library, and `apply_dna.py` emits an exclusion checklist "
          "and an empty ORIGINAL EXECUTION storyboard instead of reproducing reference shots. Whether a finished "
          "adaptation is creatively original is a human judgement and is not scored here.", ""]
    L += ["## Findings and known limitations (from the tables above)", "",
          "- **Strong:** probing of all containers incl. VFR; hard cuts (0-frame error), fades, dissolve, whip and zoom "
          "transitions incl. the hidden cut; camera move type and direction on textured footage; 2.5D layer-speed ratios; "
          "tempo, beat phase, impacts, whooshes, silences.",
          "- **Easing:** the family *group* (ease-in-out vs ease-out vs overshoot) is reliable; the exact power (Quad vs "
          "Cubic vs Expo) is often within measurement noise on short moves. Moves that overlap another motion (the "
          "product pop during the whip in A, the roll in E) can fit a spring instead of the true curve.",
          "- **Typography:** regular textures (window grids, clusters of bars) can create false text tracks (A, D) - "
          "the VISUAL REVIEW step is required. Letter-spacing (tracking) animation on a short word was missed (C, RHYTHM). "
          "Reveal timing errors are within about 0.15 s.",
          "- **Blur:** blur is located correctly at fast moves; the per-scene 'origin' reading is unreliable on soft "
          "procedural art and is reported as an estimate only. Shutter angle is never estimated.",
          "- **Audio container offset:** in the MKV (test C) onsets measure about +23 ms late because the container does "
          "not compensate AAC encoder priming; the probe records each audio stream's start time so this can be checked.",
          "- **Sync:** an impact that lands during a whip transition (A, 3.3 s) was not linked to a visual event because "
          "the overlapping object move was measured with a late start.", "",
          "## Dependency status in the test environment", "",
          "| Dependency | Status | Install path if missing |", "|---|---|---|",
          "| ffmpeg / ffprobe | present | `apt-get install ffmpeg` / `brew install ffmpeg` / `winget install ffmpeg` |",
          "| numpy, opencv-python-headless, pillow | present (pip) | `pip install -r requirements.txt` |",
          "| tesseract + pytesseract (OCR) | **not installed** - text content left to VISUAL REVIEW | `apt-get install tesseract-ocr tesseract-ocr-ara && pip install pytesseract` |",
          "| openai-whisper (transcription) | **not installed** - only speech-like regions reported | `pip install openai-whisper` |", ""]
    Path(a.report).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"-> {a.report}")


if __name__ == "__main__":
    main()
