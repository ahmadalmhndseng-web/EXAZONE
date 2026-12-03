#!/usr/bin/env python3
"""Final render (--punch for hard-cut punch-ins on key lines): colour grade + step zooms on pauses + captions + overlay PNGs + voice/sfx mix (-14..-15 LUFS).
usage: compose.py video.mp4 words.json captions.ass ovdir out.mp4 [--sfx sfx.wav] [--music bed.wav --music-db -26]"""
import subprocess, json, argparse
ap=argparse.ArgumentParser()
for k in ["video","words","ass","ov","out"]: ap.add_argument(k)
ap.add_argument("--sfx"); ap.add_argument("--music"); ap.add_argument("--music-db",type=float,default=-26); ap.add_argument("--zoom",type=float,default=1.15)
ap.add_argument("--anchor-y",type=float,default=0.32,help="vertical zoom anchor (0 top .. 1 bottom); 0.32 keeps the face in frame")
ap.add_argument("--punch",help="JSON [[t,zoom],...]: hard-cut punch-ins instead of automatic pause zooms")
a=ap.parse_args()
D=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.video]))
w=json.load(open(a.words,encoding="utf-8"))
pts=[(0.0,1.0)]; last=0.0; z=1.0
for i in range(1,len(w)):      # alternate zoom at natural pauses, every 2.2-4 s
    t=w[i]["s"]; gap=w[i]["s"]-w[i-1]["e"]
    if (t-last>=2.2 and gap>=0.08) or t-last>=4.0: z=a.zoom if z==1.0 else 1.0; pts.append((round(t,2),z)); last=t
if a.punch: pts=[(0.0,1.0)]+[(float(t),float(z)) for t,z in json.load(open(a.punch))]
ze=str(pts[0][1])
for t,zz in pts[1:]: ze=f"if(gte(t,{t}),{zz},{ze})"
grade=("hqdn3d=3:3:4:4,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
       "curves=m='0/0 0.12/0.24 0.4/0.58 0.75/0.86 1/1',eq=contrast=1.08:saturation=1.22,"
       "colorbalance=rs=0.02:rm=0.04:bm=-0.03:rh=0.02,unsharp=5:5:0.9:3:3:0.4")
vf=(f"[0:v]{grade},scale=w='trunc(1080*({ze})/2)*2':h='trunc(1920*({ze})/2)*2':eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)*{a.anchor_y},ass={a.ass}[v];"
    f"[v][1:v]overlay=0:0:format=auto,format=yuv420p[o]")
# pass 1: audio mix on its own (loudnorm in the same graph as the video made ffmpeg end the picture ~1.3 s early)
af=f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=9,apad=whole_dur={D}[vo]"; ains=["-i",a.video]; mix=["[vo]"]; k=1
if a.sfx: ains+=["-i",a.sfx]; mix.append(f"[{k}:a]"); k+=1
if a.music: ains+=["-stream_loop","-1","-i",a.music]; af+=f";[{k}:a]volume={a.music_db}dB[mu]"; mix.append("[mu]"); k+=1
af+=f";{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.84:level=false,atrim=0:{D}[a]"   # true-peak headroom after SFX
mixwav=a.out+".mix.wav"
subprocess.run(["ffmpeg","-y","-v","error"]+ains+["-filter_complex",af,"-map","[a]","-ar","48000","-ac","2",mixwav],check=True)
# pass 2: picture + mixed audio
subprocess.run(["ffmpeg","-y","-v","error","-i",a.video,"-framerate","30","-i",f"{a.ov}/%05d.png","-i",mixwav,"-filter_complex",vf,
  "-map","[o]","-map","2:a","-t",str(D),"-r","30","-c:v","libx264","-preset","veryfast","-crf","18","-c:a","aac","-b:a","192k",
  "-movflags","+faststart",a.out],check=True)
import os; os.remove(mixwav)
print("done ->",a.out)
