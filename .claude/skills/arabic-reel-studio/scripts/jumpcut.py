#!/usr/bin/env python3
import argparse, subprocess, re, json
ap=argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--db",type=float,default=-35); ap.add_argument("--min",type=float,default=0.35)
ap.add_argument("--pad",type=float,default=0.08)
a=ap.parse_args()
dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.inp]))
log=subprocess.run(["ffmpeg","-hide_banner","-i",a.inp,"-af",f"silencedetect=n={a.db}dB:d={a.min}","-f","null","-"],capture_output=True,text=True).stderr
st=[float(x) for x in re.findall(r"silence_start: ([0-9.]+)",log)]
en=[float(x) for x in re.findall(r"silence_end: ([0-9.]+)",log)]
keep=[]; cur=0.0
for s,e in zip(st,en+[dur]*(len(st)-len(en))):
    if s-cur>0.05: keep.append((cur,min(s+a.pad,dur)))
    cur=max(e-a.pad,0)
if dur-cur>0.05: keep.append((cur,dur))
sel="+".join(f"between(t,{s:.3f},{e:.3f})" for s,e in keep)
subprocess.run(["ffmpeg","-y","-v","error","-i",a.inp,"-vf",f"select='{sel}',setpts=N/FRAME_RATE/TB","-af",f"aselect='{sel}',asetpts=N/SR/TB","-c:v","libx264","-preset","veryfast","-crf","17","-c:a","aac","-b:a","192k",a.out],check=True)
json.dump(keep,open(a.out+".segments.json","w"))
print(f"kept {len(keep)} segments, {sum(e-s for s,e in keep):.1f}s of {dur:.1f}s")
