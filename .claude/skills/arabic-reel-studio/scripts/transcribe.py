#!/usr/bin/env python3
"""Whisper large-v3 transcription -> words.json [{w,s,e,key}] (text is good, word timing is rough: run align.py after)."""
import sys, json, wave, subprocess, os
import numpy as np
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
wav = os.path.splitext(out)[0] + "_16k.wav"
subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-ac","1","-ar","16000",wav], check=True)
with wave.open(wav) as w:  # numpy input avoids the PyAV 'metadata_errors' bug
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
m = WhisperModel("large-v3", device="auto", compute_type="int8")
segs, _ = m.transcribe(a, language=os.environ.get("LANG_CODE","ar"), word_timestamps=True, vad_filter=True)
out_w = [{"w": x.word.strip(), "s": round(x.start,2), "e": round(x.end,2), "key": False}
         for s in segs for x in s.words if x.word.strip()]
json.dump(out_w, open(out,"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(out_w), "words ->", out, "| audio:", wav)
