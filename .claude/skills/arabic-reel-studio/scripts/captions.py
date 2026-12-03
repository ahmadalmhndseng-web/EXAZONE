#!/usr/bin/env python3
"""Readable Arabic captions (ASS). One look for the whole reel, same size/position for every chunk.
  --style outline : white text, black outline (no box)
  --style box     : white text in a dark box with a thin light edge (reads on white clothes, footage, black)
Chunks of 1..--chunk words, split at pauses; shown --lead seconds before the first word (2 frames).
Word flags in words.json colour the whole chunk: "key" accent (teal), "neg" red (loss / wrong way), "pos" green (action / payoff).
Hidden while any card in cards.json is on screen (cards with "nohide": true don't hide captions).
usage: captions.py words.json cards.json out.ass [--style box] [--y 1420] [--size 80] [--chunk 3]"""
import json, argparse
ap=argparse.ArgumentParser(); ap.add_argument("words"); ap.add_argument("cards"); ap.add_argument("out")
ap.add_argument("--style",default="box",choices=["box","outline"]); ap.add_argument("--accent",default="3DE0D0")
ap.add_argument("--neg",default="FF6B6B"); ap.add_argument("--pos",default="7CE38B")
ap.add_argument("--size",type=int,default=92); ap.add_argument("--y",type=int,default=1420)
ap.add_argument("--chunk",type=int,default=3); ap.add_argument("--lead",type=float,default=0.077)
ap.add_argument("--font",default="Cairo ExtraBold")
a=ap.parse_args(); B="\\"
def ts(t): t=max(t,0); return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
bgr=lambda h:f"&H{h[4:6]}{h[2:4]}{h[0:2]}&"   # \\c takes 6-digit BGR
COL={"key":bgr(a.accent.lstrip('#')),"neg":bgr(a.neg.lstrip('#')),"pos":bgr(a.pos.lstrip('#'))}
W=json.load(open(a.words,encoding="utf-8"))
cards=[c for c in json.load(open(a.cards))["cards"] if not c.get("virtual") and not c.get("nohide")]
hide=[]
for s,e in sorted((c["in"],c["out"]-0.12) for c in cards):
    if hide and s<=hide[-1][1]+0.05: hide[-1]=(hide[-1][0],max(hide[-1][1],e))
    else: hide.append((s,e))
# chunking: 1..N words, break at pauses >= 0.18 s
chunks=[]; cur=[]
for i,w in enumerate(W):
    cur.append(w); gap=(W[i+1]["s"]-w["e"]) if i+1<len(W) else 9
    if len(cur)>=a.chunk or gap>=0.18: chunks.append(cur); cur=[]
if cur: chunks.append(cur)
ev=[]
for k,g in enumerate(chunks):
    s=g[0]["s"]-a.lead; e=(chunks[k+1][0]["s"]-a.lead) if k+1<len(chunks) else g[-1]["e"]+0.3
    e=min(e,g[-1]["e"]+0.6)
    flag=next((f for f in ("neg","pos","key") if any(x.get(f) for x in g)),None)
    col="{"+B+"c"+(COL[flag] if flag else "&HFFFFFF&")+"}"
    txt=" ".join(x["w"] for x in g)
    for hs,he in hide:
        if e<=hs or s>=he: continue
        if s>=hs-0.001: s=e
        else: e=hs
    if e-s<0.05: continue
    if a.style=="box":   # light edge layer + dark box layer
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},E,,0,0,0,,{{{B}pos(540,{a.y})}}{txt}")
        ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},N,,0,0,0,,{{{B}pos(540,{a.y})}}{col}{txt}")
    else:
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},N,,0,0,0,,{{{B}pos(540,{a.y}){B}q2}}{col}{txt}")
if a.style=="box":
    sty=(f"Style: E,{a.font},{a.size},&H00F0F0F0,&H00F0F0F0,&H40F0F0F0,&H00000000,0,0,0,0,100,100,0,0,3,21,0,5,50,50,0,178\n"
         f"Style: N,{a.font},{a.size},&H00FFFFFF,&H00FFFFFF,&H18201A14,&H00000000,0,0,0,0,100,100,0,0,3,18,0,5,50,50,0,178")
else:
    sty=f"Style: N,{a.font},{a.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,50,50,0,178"
hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{sty}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(a.out,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n"); print(len(chunks),"chunks,",len(ev),"events ->",a.out)
