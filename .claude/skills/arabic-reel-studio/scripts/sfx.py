#!/usr/bin/env python3
"""One soft whoosh when each card/scene appears (nothing else: users found two sounds distracting).
usage: sfx.py cards.json out.wav [--gain 0.18]"""
import json, wave, argparse, numpy as np
ap=argparse.ArgumentParser(); ap.add_argument("cards"); ap.add_argument("out"); ap.add_argument("--gain",type=float,default=0.18); a=ap.parse_args()
cfg=json.load(open(a.cards)); SR=48000; n=int(SR*cfg["dur"]); rng=np.random.default_rng(1); x=np.zeros(n)
def whoosh(d=0.5):
    m=int(SR*d); t=np.linspace(0,1,m); nz=rng.standard_normal(m); y=0; o=np.zeros(m)
    for k in range(m): al=0.015+0.12*np.sin(np.pi*t[k])**2; y+=al*(nz[k]-y); o[k]=y
    return o*np.sin(np.pi*t)**2*10
for c in cfg["cards"]:
    if c.get("virtual"): continue
    w=whoosh(); i=int(max(0,c["in"]-0.1)*SR); w=w[:n-i]; x[i:i+len(w)]+=w*a.gain
x=np.clip(x,-1,1); f=wave.open(a.out,"wb"); f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype("<i2").tobytes()); f.close(); print("sfx ->",a.out)
