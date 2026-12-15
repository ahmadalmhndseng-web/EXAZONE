"""Deep QA of one render: measured checks a person would otherwise have to spot by eye.

Checks (thresholds in config/qa.json, schema qa_policy/1):
  media        size / audio stream against the project's composition
  loudness     integrated LUFS and true peak
  black        black frames (ffmpeg blackdetect); mid-video = fail
  freeze       frozen picture (ffmpeg freezedetect); a hold that runs to the end is the end card
  silence      silent stretches (ffmpeg silencedetect)
  hook         frame 0 has content and the picture moves by 1 s
  rhythm       visual changes that land on an audio onset, against the chance rate
  safe_zone    readable text under the Reels/TikTok/Shorts UI (the project's own timeline, played in Chromium)
  readability  text on screen shorter than the approved caption floor (base + per-word seconds)

Machines never decide "pass": the verdict is "fail" when a check fails, otherwise "needs_review" (D-027).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

FORGE = Path(__file__).resolve().parent
POLICY = FORGE / "config" / "qa.json"

RUBRIC_PENDING = ["concept", "composition", "typography", "motion_craft", "transitions", "colour", "sound_design", "brand_cta"]


def load_policy(path: Path = POLICY) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _check(status: str, summary: str, value=None, items=None) -> dict:
    c = {"status": status, "summary": summary}
    if value is not None:
        c["value"] = round(float(value), 3)
    if items:
        c["items"] = items
    return c


# ---------------------------------------------------------------- ffmpeg detectors (one decode)
def detect(video: Path, pol: dict, has_audio: bool) -> dict:
    """Black, frozen and silent stretches: {black: [(s, e)], freeze: [(s, e|None)], silence: [(s, e|None)]}."""
    b, f, s = pol["black"], pol["freeze"], pol["silence"]
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
           "-vf", f"blackdetect=d={b['min_s']}:pix_th={b['pixel_threshold']}:pic_th={b['picture_threshold']},"
                  f"freezedetect=n={f['noise']}:d={min(f['warn_s'], 1.0)}"]
    if has_audio:
        cmd += ["-af", f"silencedetect=n={s['noise_db']}dB:d={min(s['warn_s'], 0.5)}"]
    cmd += ["-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    num = r"(-?[\d.]+)"
    black = [(float(a), float(c)) for a, c in re.findall(rf"black_start:{num} black_end:{num}", err)]

    def pairs(starts, ends):
        out = []
        for i, st in enumerate(starts):
            out.append((float(st), float(ends[i]) if i < len(ends) else None))
        return out
    freeze = pairs(re.findall(rf"freeze_start: {num}", err), re.findall(rf"freeze_end: {num}", err))
    silence = pairs(re.findall(rf"silence_start: {num}", err), re.findall(rf"silence_end: {num}", err))
    return {"black": black, "freeze": freeze, "silence": silence}


def check_black(spans, dur: float, pol: dict) -> dict:
    edge = pol["black"]["edge_s"]
    items, bad, dips = [], 0, 0
    for s, e in spans:
        where = "start" if s <= edge else ("end" if e >= dur - edge else "middle")
        items.append({"start": round(s, 2), "end": round(e, 2), "where": where})
        if where == "start" or (where == "middle" and e - s >= pol["black"]["fail_s"]):
            bad += 1
        elif where == "middle":
            dips += 1                   # a short dip to black inside a transition
    if not spans:
        return _check("pass", "no black frames")
    if bad:
        return _check("fail", f"{bad} black stretch(es) before the end", items=items)
    if dips:
        return _check("warn", f"{dips} short dip(s) to black (< {pol['black']['fail_s']} s): check they are intended", items=items)
    return _check("pass", "black only at the very end (fade out)", items=items)


def check_freeze(spans, dur: float, pol: dict) -> dict:
    items, warn = [], 0
    for s, e in spans:
        end = dur if e is None else e
        hold = e is None or end >= dur - 0.05
        d = end - s
        if d < pol["freeze"]["warn_s"] and not hold:
            continue
        items.append({"start": round(s, 2), "end": round(end, 2), "seconds": round(d, 2), "end_hold": hold})
        warn += not hold
    if warn:
        return _check("warn", f"{warn} still stretch(es) >= {pol['freeze']['warn_s']} s before the end card", items=items)
    if items:
        return _check("pass", f"only the final hold is still ({items[-1]['seconds']} s)", items=items)
    return _check("pass", "nothing frozen")


def check_silence(spans, dur: float, pol: dict, has_audio: bool) -> dict:
    if not has_audio:
        return _check("fail", "no audio stream")
    items = []
    for s, e in spans:
        end = dur if e is None else e
        if end - s >= pol["silence"]["warn_s"]:
            items.append({"start": round(s, 2), "end": round(end, 2), "seconds": round(end - s, 2),
                          "tail": end >= dur - 0.05})
    mid = [i for i in items if not i["tail"]]
    if mid:
        return _check("warn", f"{len(mid)} silent stretch(es) >= {pol['silence']['warn_s']} s before the end", items=items)
    if items:
        return _check("pass", f"only the tail is silent ({items[-1]['seconds']} s)", items=items)
    return _check("pass", "sound throughout")


# ---------------------------------------------------------------- picture: hook + rhythm
def picture(video: Path) -> dict:
    import analysis as A
    info = A.probe(video)
    fr = A.decode_frames(video, info)
    bnds = A.pick_boundaries(A.boundary_scores(fr))
    energy = A.motion_energy(fr, [b["t"] for b in bnds if b["kind"] == "cut"])
    luma = fr[0] @ np.array([0.299, 0.587, 0.114], np.float32)
    return {"frame0_contrast": float(luma.std()), "frame0_brightness": float(luma.mean()), "energy": energy,
            "boundaries": bnds, "sample_fps": A.SAMPLE_FPS}


def check_hook(pic: dict, pol: dict, black: dict) -> tuple[dict, int]:
    h = pol["hook"]
    fps = pic["sample_fps"]
    moving = [i / fps for i in range(1, len(pic["energy"])) if pic["energy"][i] > h["motion_threshold"]]
    cands = ([moving[0]] if moving else []) + [b["t"] for b in pic["boundaries"][:1]]
    first = min(cands) if cands else 999.0
    blank = pic["frame0_contrast"] < h["blank_contrast"]
    starts_black = any(i["where"] == "start" for i in black.get("items", []))
    v = {"first_move_s": round(first, 2), "frame0_contrast": round(pic["frame0_contrast"], 3)}
    if blank or starts_black:
        return _check("fail", "frame 0 is blank" + (" (black)" if starts_black else ""), first, [v]), 2
    if first <= h["first_move_by_s"]:
        return _check("pass", f"content on frame 0, first move at {first:.1f} s", first, [v]), 10
    if first <= h["late_move_s"]:
        return _check("warn", f"first move only at {first:.1f} s (aim <= {h['first_move_by_s']} s)", first, [v]), 7
    return _check("warn", f"nothing moves until {first:.1f} s", first, [v]), 4


def check_rhythm(pic: dict, onsets: list[float], dur: float, pol: dict) -> dict:
    r = pol["rhythm"]
    cuts = [b["t"] for b in pic["boundaries"]]
    if not onsets:
        return _check("skipped", "no audio onsets")
    if len(cuts) < r["min_cuts"]:
        return _check("skipped", f"only {len(cuts)} visual change(s)")
    on = np.array(onsets)
    hits = [t for t in cuts if np.abs(on - t).min() <= r["tolerance_s"]]
    ratio = len(hits) / len(cuts)
    # chance: share of the timeline within the tolerance of some onset (what random cut times would score)
    grid = np.arange(0, dur, 0.01)
    chance = float((np.abs(grid[:, None] - on[None, :]).min(1) <= r["tolerance_s"]).mean())
    if chance > r["max_chance"]:
        return _check("skipped", f"sound too dense to tell (a random cut would land on a sound {chance:.0%} of the time)", ratio)
    off = [round(t, 2) for t in cuts if t not in hits]
    summ = f"{len(hits)}/{len(cuts)} visual changes land on a sound (chance {chance:.0%})"
    st = "warn" if ratio < chance + r["margin_over_chance"] else "pass"    # no better than random cut times
    return _check(st, summ, ratio, [{"off_sound_s": off, "chance": round(chance, 3)}] if off else [{"chance": round(chance, 3)}])


def visual_events(pic: dict, pol: dict) -> list[float]:
    """Times something new happens on screen: a shot/scene boundary, or a motion burst: a local peak of
    motion energy at least `jump_ratio` times the median of the previous `base_s` seconds. Ambient motion
    (grain, drift, a slow scroll) sets the baseline, so it never counts by itself."""
    it = pol["interrupt"]
    fps, e = pic["sample_fps"], np.asarray(pic["energy"], float)
    k = max(1, int(round(it["base_s"] * fps)))
    ev = [0.0] + [b["t"] for b in pic["boundaries"]]
    for i in range(1, len(e) - 1):
        base = float(np.median(e[max(0, i - k):i]))
        if e[i] > it["motion_threshold"] and e[i] >= it["jump_ratio"] * base and e[i] >= e[i - 1] and e[i] >= e[i + 1]:
            ev.append(i / fps)
    ev.sort()
    out = []
    for t in ev:
        if not out or t - out[-1] >= it["merge_s"]:
            out.append(round(float(t), 2))
    return out


def check_interrupts(pic: dict, dur: float, pol: dict) -> dict:
    """Pattern interrupt: no stretch longer than max_gap_s without a cut or a new motion burst.
    The end card (last end_hold_s) may hold still."""
    it = pol.get("interrupt")
    if not it:
        return _check("skipped", "policy has no interrupt thresholds")
    if dur < it["min_duration_s"]:
        return _check("skipped", f"video shorter than {it['min_duration_s']} s")
    ev = [t for t in visual_events(pic, pol) if t <= dur - it["end_hold_s"]]
    stops = ev + [max(ev[-1], dur - it["end_hold_s"])]
    gaps = [(round(a, 2), round(b - a, 2)) for a, b in zip(stops, stops[1:])]
    worst = max((g for _, g in gaps), default=0.0)
    long_ = [{"from_s": a, "gap_s": g} for a, g in gaps if g > it["max_gap_s"]]
    summ = f"{len(ev)} visual changes, longest stretch without one {worst:.1f} s (limit {it['max_gap_s']} s)"
    return _check("warn" if long_ else "pass", summ, worst, long_ or [{"events_s": ev}])


# ---------------------------------------------------------------- layout: safe zones + readability
def probe_layout(index_html: Path, w: int, h: int, step: float) -> dict:
    node = shutil.which("node")
    if not node:
        return {"ok": False, "error": "node not installed"}
    with tempfile.TemporaryDirectory() as td:
        job, out = Path(td) / "job.json", Path(td) / "out.json"
        job.write_text(json.dumps({"index": str(index_html), "step": step, "width": w, "height": h}), encoding="utf-8")
        r = subprocess.run([node, str(FORGE / "tools" / "probe_layout.cjs"), str(job), str(out)], capture_output=True, text=True)
        if r.returncode == 3:
            return {"ok": False, "error": "playwright not available to node"}
        if r.returncode or not out.exists():
            return {"ok": False, "error": (r.stderr or r.stdout)[-300:]}
        return json.loads(out.read_text(encoding="utf-8"))


def zones_for(w: int, h: int, pol: dict) -> dict:
    aspect = "9:16" if abs(w / h - 9 / 16) < 0.01 else "default"
    z = pol["safe_zones"].get(aspect, pol["safe_zones"]["default"])
    return {"aspect": aspect, "top": z["top"] * h, "bottom": h - z["bottom"] * h, "left": z["left"] * w, "right": w - z["right"] * w}


def in_frame(b: dict, w: int, h: int) -> bool:
    """Text cut by the frame edge is moving in/out or is decoration (marquees, giant background type): not judged."""
    return b["x"] >= 0 and b["y"] >= 0 and b["x"] + b["w"] <= w and b["y"] + b["h"] <= h


def check_safe_zone(layout: dict, w: int, h: int, pol: dict) -> dict:
    z = zones_for(w, h, pol)
    mo, mp = pol["layout"]["min_opacity"], pol["layout"]["min_overlap_px"]
    hits: dict = {}
    for s in layout["samples"]:
        for b in s["blocks"]:
            if b["o"] < mo or not in_frame(b, w, h) or b.get("allow_safe_zone"):
                continue
            over = {"top": z["top"] - b["y"], "bottom": b["y"] + b["h"] - z["bottom"],
                    "left": z["left"] - b["x"], "right": b["x"] + b["w"] - z["right"]}
            for side, px in over.items():
                if px >= mp:
                    k = (b["id"], side)
                    it = hits.setdefault(k, {"block": b["id"], "text": b["text"], "zone": side, "first_s": s["t"], "last_s": s["t"],
                                             "max_px": 0, "rect": [b["x"], b["y"], b["w"], b["h"]]})
                    it["last_s"] = s["t"]
                    if px > it["max_px"]:
                        it.update(max_px=round(px), rect=[b["x"], b["y"], b["w"], b["h"]], worst_s=s["t"])
    items = sorted(hits.values(), key=lambda i: (i["first_s"], i["block"]))
    if items:
        return _check("warn", f"{len(items)} text block(s) under the {z['aspect']} UI zones", len(items), items)
    return _check("pass", f"all readable text inside the {z['aspect']} safe area")


def check_readability(layout: dict, pol: dict, w: int = 10**6, h: int = 10**6) -> dict:
    r, step, mo = pol["readability"], pol["layout"]["step_s"], pol["layout"]["min_opacity"]
    last = layout["samples"][-1]["t"] if layout["samples"] else 0
    runs: dict = {}
    for s in layout["samples"]:
        for b in s["blocks"]:
            if b["o"] < mo or not in_frame(b, w, h):
                continue
            cur = runs.get(b["id"])
            if cur and abs(cur[-1]["end"] + step - s["t"]) < step / 2:
                cur[-1].update(end=s["t"], words=max(cur[-1]["words"], b["words"]))
            else:
                runs.setdefault(b["id"], []).append({"start": s["t"], "end": s["t"], "words": b["words"], "text": b["text"]})
    items = []
    for bid, lst in runs.items():
        for run in lst:
            if run["end"] >= last - 1e-6:
                continue                          # still on screen at the end
            shown = run["end"] - run["start"] + step
            need = r["base_s"] + r["per_word_s"] * run["words"]
            if shown + r["tolerance_s"] < need - 1e-6:            # float sums of the step must not flag an exact fit
                items.append({"block": bid, "text": run["text"], "start": run["start"], "shown_s": round(shown, 2),
                              "need_s": round(need, 2), "words": run["words"]})
    items.sort(key=lambda i: i["start"])
    if items:
        return _check("warn", f"{len(items)} text block(s) shorter than {r['base_s']} s + {r['per_word_s']} s/word "
                              f"(approved rule {r['rule']})", len(items), items)
    return _check("pass", f"every text block stays long enough to read (rule {r['rule']})")


# ---------------------------------------------------------------- placeholders
def visible_text(html: str) -> list[str]:
    """Text a viewer can read in the composition: text nodes outside script/style, one entry per line."""
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(self):
            super().__init__(); self.skip = 0; self.out = []

        def handle_starttag(self, tag, attrs):
            self.skip += tag in ("script", "style", "title")

        def handle_endtag(self, tag):
            self.skip -= tag in ("script", "style", "title") and self.skip > 0

        def handle_data(self, d):
            if not self.skip and d.strip():
                self.out.append(re.sub(r"\s+", " ", d.strip()))
    pr = P(); pr.feed(html)
    return pr.out


def check_placeholders(html: str, declared: list[str], pol: dict) -> dict:
    pats = [re.compile(x) for x in pol["placeholders"]["patterns"]] + [re.compile(re.escape(d)) for d in declared]
    found: dict = {}
    for line in visible_text(html):
        for pat in pats:
            for m in pat.finditer(line):
                found.setdefault(m.group(0), line[:80])
    if not found:
        return _check("pass", "no placeholder text")
    found = {h: l for h, l in found.items() if not any(h != o and h in o for o in found)}   # longest match only
    items, unknown = [], 0
    for hit, line in found.items():
        known = any(hit in d or d in line for d in declared)
        unknown += not known
        items.append({"text": hit, "in": line, "declared": known})
    if unknown:
        return _check("fail", f"{unknown} undeclared placeholder(s) on screen: replace them or list them in the project record",
                      unknown, items)
    return _check("warn", f"{len(items)} known placeholder(s) on screen: replace before a client or the public sees it",
                  len(items), items)


# ---------------------------------------------------------------- evidence frames
def overlay_frames(video: Path, items: list[dict], w: int, h: int, pol: dict, out_dir: Path, limit: int = 3) -> list[Path]:
    """Frames at the worst safe-zone moments, the UI zones shaded red and the text block outlined yellow."""
    z = zones_for(w, h, pol)
    out = []
    for n, it in enumerate(items[:limit]):
        x, y, bw, bh = it["rect"]
        boxes = [f"drawbox=x=0:y=0:w=iw:h={int(z['top'])}:color=red@0.35:t=fill",
                 f"drawbox=x=0:y={int(z['bottom'])}:w=iw:h=ih-{int(z['bottom'])}:color=red@0.35:t=fill",
                 f"drawbox=x=0:y=0:w={int(z['left'])}:h=ih:color=red@0.25:t=fill",
                 f"drawbox=x={int(z['right'])}:y=0:w=iw-{int(z['right'])}:h=ih:color=red@0.25:t=fill",
                 f"drawbox=x={x}:y={y}:w={max(bw, 2)}:h={max(bh, 2)}:color=yellow:t=6", "scale=540:-2"]
        p = out_dir / f"safe-zone-{n + 1}.png"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(it.get("worst_s", it["first_s"])), "-i", str(video),
                            "-frames:v", "1", "-vf", ",".join(boxes), str(p)], capture_output=True)
        if r.returncode == 0 and p.exists():
            out.append(p)
    return out


# ---------------------------------------------------------------- whole run
def run(pdir: Path, video: Path, info: dict, loud: dict, pol: dict | None = None, layout: bool = True,
        declared: list | None = None) -> dict:
    """All deep checks for one render. Returns {checks, rubric, rubric_pending, issues, warnings, evidence}."""
    import analysis as A
    pol = pol or load_policy()
    dur = float(info.get("duration_s") or 0)
    has_audio = bool(info.get("audio_codec"))
    idx = pdir / "index.html"
    root = idx.read_text(encoding="utf-8") if idx.exists() else ""
    m = re.search(r'data-composition-id="[^"]*"[^>]*data-width="(\d+)"[^>]*data-height="(\d+)"', root)
    cw, ch = (int(m.group(1)), int(m.group(2))) if m else (info.get("width"), info.get("height"))
    checks: dict = {}
    if root:
        checks["placeholders"] = check_placeholders(root, declared or [], pol)

    ok_size = (info.get("width"), info.get("height")) == (cw, ch)
    checks["media"] = _check("pass" if ok_size and has_audio else "fail",
                             f"{info.get('width')}x{info.get('height')} @ {info.get('fps')} fps, "
                             f"{info.get('video_codec')}/{info.get('audio_codec') or 'no audio'}"
                             + ("" if ok_size else f" (composition is {cw}x{ch})"))
    lp = pol["loudness"]
    if loud:
        lok = abs(loud["integrated_lufs"] - lp["target_lufs"]) <= lp["tolerance_lu"]
        pok = loud["true_peak_dbtp"] <= lp["max_true_peak_dbtp"]
        checks["loudness"] = _check("pass" if lok and pok else "fail",
                                    f"{loud['integrated_lufs']} LUFS, TP {loud['true_peak_dbtp']} dBTP "
                                    f"(target {lp['target_lufs']} ±{lp['tolerance_lu']}, TP <= {lp['max_true_peak_dbtp']})",
                                    loud["integrated_lufs"])
    else:
        checks["loudness"] = _check("skipped" if not has_audio else "fail", "loudness not measured")

    det = detect(video, pol, has_audio)
    checks["black"] = check_black(det["black"], dur, pol)
    checks["freeze"] = check_freeze(det["freeze"], dur, pol)
    checks["silence"] = check_silence(det["silence"], dur, pol, has_audio)
    pic = picture(video)
    checks["hook"], hook_score = check_hook(pic, pol, checks["black"])
    checks["rhythm"] = check_rhythm(pic, A.onset_times(video) if has_audio else [], dur, pol)
    checks["interrupt"] = check_interrupts(pic, dur, pol)

    evidence: list[Path] = []
    if layout and not idx.exists():
        checks["safe_zone"] = checks["readability"] = _check("skipped", "project has no index.html")
    elif layout:
        lay = probe_layout(idx, cw, ch, pol["layout"]["step_s"])
        if lay.get("ok"):
            checks["safe_zone"] = check_safe_zone(lay, cw, ch, pol)
            checks["readability"] = check_readability(lay, pol, cw, ch)
            out_dir = pdir / "renders" / "qa"
            out_dir.mkdir(parents=True, exist_ok=True)
            for old in out_dir.glob("safe-zone-*.png"):
                old.unlink()                      # our own evidence from an earlier run
            if checks["safe_zone"]["status"] == "warn" and (info.get("width"), info.get("height")) == (cw, ch):
                evidence = overlay_frames(video, checks["safe_zone"]["items"], cw, ch, pol, out_dir)
        else:
            reason = lay.get("error", "layout probe failed")
            checks["safe_zone"] = _check("skipped", reason)
            checks["readability"] = _check("skipped", reason)

    tech = 10
    tech -= 3 * (not ok_size) + 3 * (not has_audio)
    tech -= 2 * (checks["loudness"]["status"] == "fail")
    tech -= 2 * (checks["black"]["status"] == "fail") + 1 * (checks["black"]["status"] == "warn")
    tech -= 1 * (checks.get("safe_zone", {}).get("status") == "warn")
    tech -= 1 * (checks.get("readability", {}).get("status") == "warn")
    issues = [f"{k}: {c['summary']}" for k, c in checks.items() if c["status"] == "fail"]
    warnings = [f"{k}: {c['summary']}" for k, c in checks.items() if c["status"] == "warn"]
    return {"checks": checks, "rubric": {"hook": hook_score, "technical": max(0, tech)}, "rubric_pending": RUBRIC_PENDING,
            "issues": issues, "warnings": warnings, "evidence": evidence}


AR = {"placeholders": "نصوص مؤقتة", "media": "الملف (الحجم والصوت)", "loudness": "مستوى الصوت", "black": "إطارات سودة", "freeze": "صورة مجمّدة",
      "silence": "سكوت", "hook": "الهوك (أول ثانية)", "rhythm": "القطع ويا الصوت", "interrupt": "كسر النمط", "safe_zone": "المناطق الآمنة",
      "readability": "وقت القراءة"}
MARK = {"pass": "✅", "warn": "⚠️", "fail": "❌", "skipped": "—"}


def report_md(rep: dict) -> str:
    """Human report next to the contact sheet. Arabic labels, numbers as measured."""
    L = [f"# فحص الجودة: {rep['project_id']}", "", f"- الملف: `{rep['render_path']}`", f"- التاريخ: {rep['created_at']}",
         f"- الحكم: **{rep['verdict']}** (الآلة ما تعطي «pass»: القرار الأخير بعد مشاهدتك)", ""]
    if rep.get("rubric"):
        L += ["## الدرجات المقاسة", ""] + [f"- {k}: {v}/10" for k, v in rep["rubric"].items()]
        L += ["", "تحتاج تقييم بالعين: " + "، ".join(rep.get("rubric_pending", [])), ""]
    L += ["## الفحوصات", "", "| الفحص | النتيجة | التفاصيل |", "|---|---|---|"]
    for k, c in rep.get("checks", {}).items():
        L.append(f"| {AR.get(k, k)} | {MARK[c['status']]} | {c['summary']} |")
    for k, c in rep.get("checks", {}).items():
        if c["status"] in ("warn", "fail") and c.get("items"):
            L += ["", f"### {AR.get(k, k)}", ""]
            for it in c["items"][:12]:
                L.append("- " + ", ".join(f"{a}={b}" for a, b in it.items()))
            if len(c["items"]) > 12:
                L.append(f"- … و{len(c['items']) - 12} غيرها")
    if rep.get("evidence"):
        L += ["", "### صور الدليل", ""] + [f"- `{p}`" for p in rep["evidence"]]
    L += ["", f"ورقة اللقطات: `{rep.get('contact_sheet', '')}`", ""]
    return "\n".join(L)
