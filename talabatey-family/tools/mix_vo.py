"""Mix the Iraqi voiceover (audio/vo/vo*.wav) over audio/mix.wav with ducking.
Output: audio/mix_vo.wav (48 kHz stereo). Placement in VO_AT (seconds)."""
import wave, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SR = 48000
VO_AT = {"vo1": 0.4, "vo2": 8.3, "vo3": 16.0, "vo4": 22.9}

def read(p):
    w = wave.open(str(p)); n = w.getnframes(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch)

music = read(ROOT / "audio" / "mix.wav")
N = len(music)
vo = np.zeros(N, np.float32)
for k, t in VO_AT.items():
    v = read(ROOT / "audio" / "vo" / f"{k}.wav")[:, 0]
    v = v / (np.abs(v).max() + 1e-9) * 0.9
    i = int(t * SR); j = min(N, i + len(v)); vo[i:j] += v[: j - i]

# ducking envelope: 1 where voice active (with 0.15s pre / 0.3s post), smoothed
act = np.zeros(N, np.float32)
for k, t in VO_AT.items():
    L = len(read(ROOT / "audio" / "vo" / f"{k}.wav"))
    act[max(0, int((t - 0.15) * SR)): min(N, int(t * SR) + L + int(0.3 * SR))] = 1
win = int(0.12 * SR); kern = np.ones(win, np.float32) / win
act = np.convolve(act, kern, mode="same")
duck = 1 - act * (1 - 10 ** (-9 / 20))          # -9 dB under the voice

# light voice EQ: simple high-pass (~90 Hz) one-pole
a = np.exp(-2 * np.pi * 90 / SR); y = np.zeros_like(vo); prev_x = prev_y = 0.0
y = vo - np.concatenate([[0], vo[:-1]])
from itertools import accumulate
# one-pole HP via lfilter-equivalent loop (vectorised enough for 26 s)
out_hp = np.empty_like(vo); acc = 0.0
for n in range(N):
    acc = a * acc + y[n]; out_hp[n] = acc
vo = out_hp * 1.05

mix = music * duck[:, None] + vo[:, None]
peak = np.abs(mix).max()
if peak > 0.97: mix *= 0.97 / peak
pcm = (mix * 32767).astype(np.int16)
out = ROOT / "audio" / "mix_vo.wav"
w = wave.open(str(out), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(pcm.tobytes()); w.close()
print("wrote", out, "peak", round(float(peak), 3))
