#!/usr/bin/env python3
"""Place each voiceover sentence on its video section, speed up only where needed (pitch kept),
duck the music under the voice, master to -14 LUFS.
usage: python3 vo_mix.py vo_raw.mp3   -> out/ai_edit30_vo.mp4"""
import json, subprocess, sys
VO = sys.argv[1] if len(sys.argv) > 1 else "vo_raw.mp3"
segs = json.load(open("vo_segments.json"))["segments"]
DUR, GAP, LEAD, SPILL, TMIN, TMAX = 30.0, 0.12, 0.10, 0.35, 1.08, 1.30
plan, prev_end = [], 0.0
for i, s in enumerate(segs):
    nxt = segs[i + 1]["section"] if i + 1 < len(segs) else DUR - 0.15
    start = max(s["section"] - LEAD if i else 0.05, prev_end + GAP)
    length = s["end"] - s["start"]
    avail = nxt + (SPILL if i + 1 < len(segs) else 0) - start
    tempo = min(TMAX, max(TMIN, length / avail))
    prev_end = start + length / tempo
    plan.append((s, start, tempo, prev_end))
    print(f"{s['text'][:28]:30s} at {start:6.2f}s  x{tempo:.2f}  ends {prev_end:6.2f}s (section {s['section']:.3f})")
if prev_end > DUR: sys.exit(f"voice overruns the video by {prev_end - DUR:.2f}s")
inputs, chains, labels = ["-i", "out/ai_edit30.mp4", "-i", "music.wav"], [], []
for k, (s, start, tempo, _) in enumerate(plan):
    inputs += ["-ss", f"{s['start']}", "-to", f"{s['end']}", "-i", VO]
    chains.append(f"[{k + 2}:a]aresample=48000,atempo={tempo:.4f},afade=t=in:d=0.02,afade=t=out:st={(s['end'] - s['start']) / tempo - 0.04:.3f}:d=0.04,"
                  f"adelay={int(start * 1000)}|{int(start * 1000)}[v{k}]")
    labels.append(f"[v{k}]")
fc = ";".join(chains) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,volume=1.6[vo];" \
     "[vo]asplit=2[vo1][vo2];[1:a]volume=0.55[mus];[mus][vo1]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[duck];" \
     "[duck][vo2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1:LRA=9[a]"
cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", "out/ai_edit30_vo.mp4"]
subprocess.run(cmd, check=True); print("-> out/ai_edit30_vo.mp4")
