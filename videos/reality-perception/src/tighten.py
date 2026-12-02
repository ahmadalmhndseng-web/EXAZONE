import json,subprocess,sys
d=json.load(open(sys.argv[1])); dur=d['duration']
keep={5.201:0.3,29.468:0.3,30.333:0.3}
segs=[];cur=0.0;t=0.0;mapping=[]
for s in d['silences']:
    segs.append((cur,s['start'])); mapping.append((cur,s['start'],t)); t+=s['start']-cur
    k=keep.get(s['start'],0.18); h=k/2
    segs.append((s['start'],s['start']+h)); segs.append((s['end']-h,s['end'])); t+=k
    cur=s['end']
segs.append((cur,dur)); mapping.append((cur,dur,t)); t+=dur-cur
f="".join(f"[0]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[s{i}];" for i,(a,b) in enumerate(segs))
f+="".join(f"[s{i}]" for i in range(len(segs)))+f"concat=n={len(segs)}:v=0:a=1,loudnorm=I=-14:TP=-1.5[o]"
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",sys.argv[2],"-filter_complex",f,"-map","[o]","-ar","48000","-ac","2",sys.argv[3]],check=True)
json.dump([{"orig":[a,b],"new_start":round(n,3),"new_end":round(n+b-a,3)} for a,b,n in mapping],open(sys.argv[4],"w"),indent=1)
print("new duration",round(t,3))
for m in json.load(open(sys.argv[4])): print(m)
