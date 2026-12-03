#!/usr/bin/env python3
"""Simple, readable Arabic captions (ASS). White text, black outline, key words in accent colour,
same size/position for every word. Hidden while any card in cards.json is on screen.
usage: captions.py words.json cards.json out.ass [--accent 3DE0D0] [--size 88] [--y 1180] [--chunk 3]"""
import json, argparse
ap=argparse.ArgumentParser(); ap.add_argument("words"); ap.add_argument("cards"); ap.add_argument("out")
ap.add_argument("--accent",default="3DE0D0"); ap.add_argument("--size",type=int,default=88)
ap.add_argument("--y",type=int,default=1180); ap.add_argument("--chunk",type=int,default=3); ap.add_argument("--font",default="Cairo ExtraBold")
a=ap.parse_args(); B="\\"
def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
h=a.accent.lstrip('#'); ACC=f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&"   # RGB -> ASS BGR
W=json.load(open(a.words,encoding="utf-8"))
cards=[c for c in json.load(open(a.cards))["cards"] if not c.get("virtual")]
wins=sorted((c["in"],c["out"]-0.12) for c in cards); hide=[]
for s,e in wins:
    if hide and s<=hide[-1][1]+0.05: hide[-1]=(hide[-1][0],max(hide[-1][1],e))
    else: hide.append((s,e))
ev=[]
for i in range(0,len(W),a.chunk):
    g=W[i:i+a.chunk]; s=g[0]["s"]; e=W[i+a.chunk]["s"] if i+a.chunk<len(W) else g[-1]["e"]+0.3
    txt=" ".join(("{"+B+"c"+ACC+"}" if x.get("key") else "{"+B+"c&H00FFFFFF&}")+x["w"] for x in g)
    for hs,he in hide:          # clip / drop around cards
        if e<=hs or s>=he: continue
        if s>=hs-0.001: s=e      # starts inside a card -> drop
        else: e=hs
    if e-s>=0.05: ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},N,,0,0,0,,{{{B}pos(540,{a.y}){B}q2}}{txt}")
hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: N,{a.font},{a.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,50,50,0,178

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(a.out,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n"); print(len(ev),"caption events ->",a.out)
