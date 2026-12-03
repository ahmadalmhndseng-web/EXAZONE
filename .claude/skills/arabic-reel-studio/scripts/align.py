#!/usr/bin/env python3
"""Forced-align words.json text onto the audio (MMS CTC). Fixes Whisper's stuck/stacked word times.
usage: align.py audio_16k.wav words.json out.json [--tools tools]"""
import sys, json, re, os, argparse
ap=argparse.ArgumentParser(); ap.add_argument("wav"); ap.add_argument("words"); ap.add_argument("out"); ap.add_argument("--tools",default="tools")
a=ap.parse_args(); sys.path.insert(0, os.path.abspath(a.tools))
import onnxruntime, ctc_forced_aligner as C
mp=os.path.abspath(os.path.join(a.tools,"model.onnx")); C.ensure_onnx_model(mp, C.MODEL_URL)
sess=onnxruntime.InferenceSession(mp); tok=C.Tokenizer()
em,stride=C.generate_emissions(sess, C.load_audio(a.wav), batch_size=2)
W=json.load(open(a.words,encoding="utf-8"))
strip=lambda t:re.sub(r'[ً-ْٰـ]','',t)
tokens,starred=C.preprocess_text(" ".join(strip(w['w']) for w in W), romanize=True, language="ara")
segs,scores,blank=C.get_alignments(em,tokens,tok)
res=C.postprocess_results(starred, C.get_spans(tokens,segs,blank), stride, scores)
assert len(res)==len(W), (len(res),len(W))
for w,r in zip(W,res): w['s']=round(r['start'],2); w['e']=round(r['end'],2)
for i,w in enumerate(W):  # no zero-length words
    nxt=W[i+1]['s'] if i+1<len(W) else w['e']+0.3
    w['e']=round(max(w['e'],min(w['s']+0.15,nxt)),2)
json.dump(W,open(a.out,"w",encoding="utf-8"),ensure_ascii=False,indent=0); print("aligned",len(W),"->",a.out)
