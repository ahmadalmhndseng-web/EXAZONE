#!/usr/bin/env python3
"""Assemble a 9:16 short from an edit plan (plan.json) with ffmpeg.

plan.json format:
{
  "output": {"width": 1080, "height": 1920, "fps": 30},
  "fit": "crop",                 # "crop" (fill & center-crop) or "blur" (blurred background)
  "segments": [
    {"src": "raw.mp4", "in": 12.4, "out": 15.1, "zoom": 1.0, "speed": 1.0, "mute": false, "note": "HOOK"},
    {"src": "raw.mp4", "in": 3.0,  "out": 6.2,  "zoom": 1.15}
  ],
  "music": {"src": "music.mp3", "volume": 0.15, "start": 0},   # optional, ducked under speech
  "subtitles": "subs.srt",       # optional, burned in (Arabic works via libass)
  "subtitle_style": "FontName=Cairo,FontSize=16,Bold=1,Outline=3,Alignment=2,MarginV=120",
  "loudnorm": true               # normalize to -14 LUFS
}
Paths are relative to the plan file.  Usage:  python3 assemble_edit.py plan.json --out final.mp4
"""
import argparse, json, os, subprocess, sys, tempfile


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + " ".join(cmd) + "\n" + r.stderr[-2000:])


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def atempo_chain(speed):
    parts, s = [], speed
    while s > 2.0:
        parts.append("atempo=2.0"); s /= 2.0
    while s < 0.5:
        parts.append("atempo=0.5"); s /= 0.5
    parts.append(f"atempo={s:.4f}")
    return ",".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out", default="final.mp4")
    a = ap.parse_args()
    base = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan, encoding="utf-8"))
    o = plan.get("output", {})
    W, H, FPS = o.get("width", 1080), o.get("height", 1920), o.get("fps", 30)
    fit = plan.get("fit", "crop")
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)

    tmp = tempfile.mkdtemp(prefix="assemble_")
    seg_files = []
    for i, s in enumerate(plan["segments"]):
        src, zoom, speed = P(s["src"]), float(s.get("zoom", 1.0)), float(s.get("speed", 1.0))
        zw, zh = int(W * zoom) // 2 * 2, int(H * zoom) // 2 * 2
        if fit == "blur":
            vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20[bg];"
                  f"[b]scale={zw}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,crop={W}:{H}")
        else:
            vf = f"[0:v]scale={zw}:{zh}:force_original_aspect_ratio=increase,crop={W}:{H}"
        vf += f",setpts=PTS/{speed},fps={FPS},setsar=1,format=yuv420p[v]"
        dur = (float(s["out"]) - float(s["in"]))
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(s["in"]), "-t", f"{dur:.3f}", "-i", src]
        if s.get("mute") or not has_audio(src):
            cmd += ["-f", "lavfi", "-t", f"{dur/speed:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            af = "[1:a]anull[a]"
        else:
            af = f"[0:a]{atempo_chain(speed)},aresample=48000,aformat=channel_layouts=stereo[a]"
        out = os.path.join(tmp, f"seg{i:03d}.mp4")
        cmd += ["-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", out]
        sh(cmd)
        seg_files.append(out)

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in seg_files)
    joined = os.path.join(tmp, "joined.mp4")
    sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

    inputs, fc, amap = ["-i", joined], [], "[0:a]"
    if plan.get("music"):
        m = plan["music"]
        inputs += ["-ss", str(m.get("start", 0)), "-stream_loop", "-1", "-i", P(m["src"])]
        fc.append(f"[1:a]volume={m.get('volume', 0.15)},aresample=48000[m];[m][0:a]sidechaincompress=threshold=0.03:ratio=8:release=300[md];"
                  f"[0:a][md]amix=inputs=2:duration=first:normalize=0[mix]")
        amap = "[mix]"
    if plan.get("loudnorm", True):
        fc.append(f"{amap}loudnorm=I=-14:TP=-1:LRA=11[aout]")
        amap = "[aout]"
    vmap = "0:v"
    if plan.get("subtitles"):
        style = plan.get("subtitle_style", "FontName=Cairo,FontSize=16,Bold=1,Outline=3,Alignment=2,MarginV=120")
        subp = P(plan["subtitles"]).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        fc.append(f"[0:v]subtitles='{subp}':force_style='{style}'[vout]")
        vmap = "[vout]"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs]
    if fc:
        cmd += ["-filter_complex", ";".join(fc)]
    cmd += ["-map", vmap, "-map", amap if amap.startswith("[") else "0:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest", os.path.abspath(a.out)]
    sh(cmd)
    print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
