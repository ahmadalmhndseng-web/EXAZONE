#!/usr/bin/env python3
"""Write down a video/audio file's words with exact timings, using Whisper on this computer.
Free, offline after the first model download. No API keys.
Usage: .venv-whisper/bin/python tools/transcribe-local.py <file> [out.json] [--lang ar|en|...] [--model large-v3-turbo]
Output: JSON with segments and words: [{"word","start","end"}] in seconds.
"""
import json, sys, argparse, pathlib
from faster_whisper import WhisperModel
p = argparse.ArgumentParser()
p.add_argument("src"); p.add_argument("out", nargs="?")
p.add_argument("--lang", default=None, help="language code, e.g. ar or en (default: auto-detect)")
p.add_argument("--model", default="large-v3-turbo")
a = p.parse_args()
out = pathlib.Path(a.out or pathlib.Path(a.src).with_suffix(".words.json"))
model = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = model.transcribe(a.src, language=a.lang, word_timestamps=True, vad_filter=True)
data = {"language": info.language, "duration": info.duration, "segments": [], "words": []}
for s in segs:
    ws = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for w in (s.words or [])]
    data["segments"].append({"text": s.text.strip(), "start": round(s.start, 3), "end": round(s.end, 3)})
    data["words"] += ws
out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"language={info.language} words={len(data['words'])} -> {out}")
