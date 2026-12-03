#!/usr/bin/env python3
"""Audio mix for kinetic ads.  python3 -I mix.py mix.json   (run from the project folder)
mix.json: {"dur":10, "voice":"assets/voice.mp3",
  "voice_at":1.0                      # whole VO delayed by N s   -- OR --
  "segs":[[a,b,t],...]                # cut VO [a,b] and place at t (words on beats)
  "cuts":[1.59,3.23],                 # one soft whoosh 0.22 s before each cut
  "music":"../talabati-motion/assets/music/city-groove.mp3","music_ss":60.3,"music_vol":0.22,
  "frames":"frames/%05d.jpg","out":"out/ad.mp4"}
Steps: segments (input seeking!) -> amix -> loudnorm in its own pass -> encode -> checks.
"""
import json, subprocess as sp, sys, os
c = json.load(open(sys.argv[1])); D = c["dur"]; R = lambda *a: sp.run(["ffmpeg", "-v", "error", "-y", *a], check=True, timeout=120)
os.makedirs(os.path.dirname(c["out"]) or ".", exist_ok=True)
R("-f", "lavfi", "-i", "anoisesrc=color=pink:d=0.4:a=0.5", "-af",
  "highpass=f=400,lowpass=f=5000,afade=t=in:d=0.25:curve=exp,afade=t=out:st=0.25:d=0.15,volume=0.5", "-ar", "48000", "-ac", "2", "sfx_w.wav")
inp, f, lab = [], [], []
def add(path, filt):
    inp.extend(["-i", path]) if isinstance(path, str) else inp.extend(path); k = len(lab); f.append(f"[{k}:a]{filt}[i{k}]"); lab.append(f"[i{k}]")
if "segs" in c:
    for i, (a, b, t) in enumerate(c["segs"]):
        # -ss/-to BEFORE -i: output seeking keeps old timestamps and afade then silences the clip
        R("-ss", str(a), "-to", str(b), "-i", c["voice"], "-af", "asetpts=PTS-STARTPTS,afade=t=out:st=%.3f:d=0.03" % (b - a - 0.03), "-ar", "48000", "-ac", "2", f"sfx_v{i}.wav")
        add(f"sfx_v{i}.wav", f"adelay={int(t*1000)}:all=1")
else:
    add(c["voice"], f"aresample=48000,adelay={int(c.get('voice_at',0)*1000)}:all=1")
for t in c.get("cuts", []):
    add("sfx_w.wav", f"adelay={int(max(0,t-0.22)*1000)}:all=1")
if c.get("music"):
    add(["-ss", str(c.get("music_ss", 0)), "-t", str(D), "-i", c["music"]], f"aresample=48000,volume={c.get('music_vol',0.22)},afade=t=out:st={D-1}:d=1")
R(*inp, "-filter_complex", ";".join(f) + ";" + "".join(lab) + f"amix=inputs={len(lab)}:normalize=0:duration=longest,atrim=0:{D}[o]", "-map", "[o]", "-ac", "2", "mix_raw.wav")
R("-i", "mix_raw.wav", "-af", "loudnorm=I=-14.5:TP=-1.5:LRA=7", "-ar", "48000", "mix.wav")
R("-framerate", "30", "-i", c.get("frames", "frames/%05d.jpg"), "-i", "mix.wav", "-c:v", "libx264", "-crf", "20", "-maxrate", "10M", "-bufsize", "20M",
  "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", c["out"])
# checks: every VO piece must be audible, overall loudness, no long silences
for i in range(len(c.get("segs", []))):
    m = sp.run(["ffmpeg", "-hide_banner", "-i", f"sfx_v{i}.wav", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = float(m.split("mean_volume: ")[1].split(" ")[0]); print(f"seg{i} mean {v} dB", "<-- SILENT!" if v < -60 else "")
e = sp.run(["ffmpeg", "-hide_banner", "-i", c["out"], "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print([l.strip() for l in e.splitlines()[-12:] if l.strip().startswith(("I:", "Peak:"))])
s = sp.run(["ffmpeg", "-hide_banner", "-i", c["out"], "-af", "silencedetect=n=-35dB:d=0.4", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
print("silences:", [l.split("] ")[1] for l in s.splitlines() if "silence_start" in l] or "none")
