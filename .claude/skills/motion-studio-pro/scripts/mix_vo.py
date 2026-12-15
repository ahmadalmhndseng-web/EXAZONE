"""Lay the voiceover clips over the music bed with ducking.
Inputs : <project>/audio/mix.wav (from make_audio.py), <project>/audio/vo/<key>.wav
         placement from events.js  "vo": {"vo1": 0.4, ...}  (seconds)
Output : <project>/audio/final.wav  (the file index.html plays)
         <project>/words.js  window.WORDS = [{w, t (absolute s), d, k (keyword), line, i}] for captions/timing.
With no "vo" key (or no clips) it just copies the music, so final.wav always exists.
Usage  : python3 -I mix_vo.py <project> [--duck-db 9] [--lufs -14]
The result is loudness-normalised (default -14 LUFS, true peak -1.5 dBTP) for social platforms.
"""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith("--")]
root = Path(args[0] if args else ".").resolve()
duck_db = float(sys.argv[sys.argv.index("--duck-db") + 1]) if "--duck-db" in sys.argv else 9.0
SR = 48000
ev = json.loads(re.search(r"\{.*\}", (root / "events.js").read_text(encoding="utf-8"), re.S).group(0))

def read(p):
    w = wave.open(str(p)); ch = w.getnchannels(); assert w.getframerate() == SR, p
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch)

music = read(root / "audio" / "mix.wav")
N = len(music)
vo = np.zeros(N, np.float32); act = np.zeros(N, np.float32)
WORDS = []
plc = root / "audio" / "vo" / "placement.json"
VO_AT = json.loads(plc.read_text(encoding="utf-8")) if plc.exists() else {k: v for k, v in ev.get("vo", {}).items() if not isinstance(v, str)}
for k, t in VO_AT.items():
    wj = root / "audio" / "vo" / f"{k}.words.json"
    if wj.exists():
        for i, w in enumerate(json.loads(wj.read_text(encoding="utf-8"))):
            WORDS.append({"w": w["w"], "t": round(t + w["t"], 3), "d": w["d"], "k": w.get("k", False), "line": k, "i": i})
    p = root / "audio" / "vo" / f"{k}.wav"
    if not p.exists():
        print("missing", p); continue
    v = read(p)[:, 0]
    v = v / (np.abs(v).max() + 1e-9) * 0.9
    i = int(t * SR); j = min(N, i + len(v))
    vo[i:j] += v[: j - i]
    act[max(0, i - int(0.15 * SR)): min(N, j + int(0.3 * SR))] = 1
    print(f"{k}: {t:.2f}s -> {t + len(v) / SR:.2f}s")

win = int(0.12 * SR)
act = np.convolve(act, np.ones(win, np.float32) / win, mode="same")
duck = 1 - act * (1 - 10 ** (-duck_db / 20))
# one-pole high-pass ~90 Hz to clean the voice's low rumble
a = np.exp(-2 * np.pi * 90 / SR); d = np.diff(vo, prepend=0.0); hp = np.empty_like(vo); s = 0.0
for n in range(N):
    s = a * s + d[n]; hp[n] = s

mix = music * duck[:, None] + hp[:, None] * 1.05
peak = float(np.abs(mix).max())
if peak > 0.97:
    mix *= 0.97 / peak
(root / "words.js").write_text("window.WORDS = " + json.dumps(WORDS, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"words.js: {len(WORDS)} timed words")
out = root / "audio" / "final.wav"
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
lufs = sys.argv[sys.argv.index("--lufs") + 1] if "--lufs" in sys.argv else "-14"
tmp = out.with_name("final_norm.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11",
                "-ar", str(SR), "-ac", "2", str(tmp)], check=True)
tmp.replace(out)
print("wrote", out, f"(normalised to {lufs} LUFS)")
