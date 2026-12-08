#!/usr/bin/env python3
"""Contact sheets (visual evidence with timecodes) - 47.14 section O.

Builds from frames_manifest.json:
  contact_sheet_NN.jpg   all extracted frames, labelled
                         "f<frame>  HH:MM:SS.mmm  <reasons>"
  scenes_sheet.jpg       one representative frame per scene

Uses Pillow when available; otherwise falls back to FFmpeg's tile filter
(no labels - the manifest still maps tiles to frames).

Usage: python3 generate_contact_sheet.py [VIDEO] --workdir DIR [--cols 6] [--per-page 36]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import HAVE_PIL, die, read_json, run, tc, write_json  # noqa: E402

if HAVE_PIL:
    from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                   "/System/Library/Fonts/Menlo.ttc", "C:/Windows/Fonts/consola.ttf"]

SHORT = {"initial": "init", "final": "final", "uniform": "", "scene_start": "S>", "scene_end": "S|",
         "before_cut": "pre-cut", "after_cut": "CUT", "transition_start": "TR>", "transition_mid": "TR~",
         "transition_end": "TR|", "camera_start": "CAM>", "camera_peak": "CAM^", "camera_end": "CAM|",
         "fast_motion": "FAST", "object_start": "OBJ>", "object_end": "OBJ|", "type_first": "TXT>",
         "type_full": "TXT=", "type_exit": "TXT<", "type_last": "TXT|", "audio_impact": "IMPACT",
         "segment_dense": "dense"}


def font(size):
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


def sheet(entries, frames_dir: Path, out: Path, cols: int, thumb_w: int, title: str):
    ims = []
    for e in entries:
        p = frames_dir / e["file"]
        if p.exists():
            im = Image.open(p).convert("RGB")
            h = int(im.height * thumb_w / im.width)
            ims.append((e, im.resize((thumb_w, h))))
    if not ims:
        return None
    th = max(im.height for _, im in ims)
    lab = 34
    rows = (len(ims) + cols - 1) // cols
    W = cols * thumb_w + (cols + 1) * 6
    H = 40 + rows * (th + lab + 6) + 6
    canvas = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(canvas)
    d.text((8, 10), title, fill=(235, 235, 235), font=font(16))
    f = font(12)
    for k, (e, im) in enumerate(ims):
        r, c = divmod(k, cols)
        x = 6 + c * (thumb_w + 6)
        y = 40 + r * (th + lab + 6)
        canvas.paste(im, (x, y))
        tags = " ".join(t for t in (SHORT.get(z, z) for z in e.get("reasons", [])) if t)
        d.text((x + 2, y + im.height + 2), f"f{e['frame']}  {e['tc']}", fill=(255, 220, 120), font=f)
        d.text((x + 2, y + im.height + 17), tags[:40], fill=(170, 200, 255), font=f)
    canvas.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--per-page", type=int, default=36)
    ap.add_argument("--thumb-width", type=int, default=240)
    a = ap.parse_args()
    wd = Path(a.workdir)
    man = read_json(wd / "frames_manifest.json")
    frames_dir = wd / "frames"
    out = []
    entries = [e for e in man["frames"] if e.get("file")]
    if not entries:
        die("no extracted frames - run extract_frames.py first")
    if HAVE_PIL:
        pages = [entries[i:i + a.per_page] for i in range(0, len(entries), a.per_page)]
        for k, pg in enumerate(pages):
            p = sheet(pg, frames_dir, wd / f"contact_sheet_{k + 1:02d}.jpg", a.cols, a.thumb_width,
                      f"NEXAD 47 evidence  page {k + 1}/{len(pages)}  {pg[0]['tc']} - {pg[-1]['tc']}  "
                      f"({man['extracted']} of {man['source_frame_count']} source frames)")
            if p:
                out.append(p.name)
        if (wd / "scenes.json").exists():
            sc = read_json(wd / "scenes.json")
            by_frame = {e["frame"]: e for e in entries}
            reps = []
            for s in sc["scenes"]:
                cands = [e for e in entries if s["start_frame"] <= e["frame"] <= s["end_frame"]]
                if cands:
                    mid = min(cands, key=lambda e: abs(e["frame"] - s["representative_frame"]))
                    reps.append({**mid, "reasons": [f"scene {s['scene']}  {s['duration_s']}s"]})
            if reps:
                p = sheet(reps, frames_dir, wd / "scenes_sheet.jpg", min(6, len(reps)), a.thumb_width,
                          f"Scenes ({len(reps)})")
                if p:
                    out.append(p.name)
    else:
        files = sorted(frames_dir.glob("f*_t*.*"))
        run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", str(frames_dir / "f*_t*.*"),
             "-vf", f"scale={a.thumb_width}:-2,tile={a.cols}x{(len(files) + a.cols - 1) // a.cols}",
             "-frames:v", "1", str(wd / "contact_sheet_01.jpg")])
        out.append("contact_sheet_01.jpg (unlabelled - Pillow not installed: pip install pillow)")
    write_json(wd / "contact_sheets.json", {"sheets": out})
    print("contact sheets:", ", ".join(out))


if __name__ == "__main__":
    main()
