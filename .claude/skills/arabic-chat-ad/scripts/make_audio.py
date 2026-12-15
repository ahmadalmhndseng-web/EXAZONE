"""Synthesise an original 120 BPM beat + sound effects for the ad.

Every sound is generated here from numpy (no samples, no licensing issues).
Timings come from events.js, which the HTML timeline also reads, so audio and
visuals stay locked.  Usage: python3 -I make_audio.py <project>.  Output: <project>/audio/mix.wav (48 kHz, stereo).
"""
import json, re, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()   # project folder
SR = 48000
ev = json.loads(re.search(r"\{.*\}", (ROOT / "events.js").read_text(), re.S).group(0))
DUR = ev["duration"] + 1.5          # small tail, trimmed by data-duration
N = int(DUR * SR)
rng = np.random.default_rng(7)      # deterministic noise


def t_arr(sec):
    return np.arange(int(sec * SR)) / SR


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        s = (1 - a) * v + a * s; y[i] = s
    return y


def highpass(x, fc):
    return x - lowpass(x, fc)


def place(buf, snd, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    j = min(len(buf), i + len(snd))
    if i >= len(buf):
        return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += snd[: j - i] * gain * l * 1.414
    buf[i:j, 1] += snd[: j - i] * gain * r * 1.414


# ---------- drum + synth voices ----------
def kick():
    t = t_arr(0.45)
    f = 45 + 110 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(len(t), 0.001, 0.16) + 0.25 * rng.standard_normal(len(t)) * env(len(t), 0.0005, 0.004)


def snare():
    t = t_arr(0.3)
    n = highpass(rng.standard_normal(len(t)), 1500) * env(len(t), 0.001, 0.07)
    body = np.sin(2 * np.pi * 190 * t) * env(len(t), 0.001, 0.05)
    return 0.7 * n + 0.5 * body


def hat(open_=False):
    t = t_arr(0.25 if open_ else 0.06)
    return highpass(rng.standard_normal(len(t)), 7000) * env(len(t), 0.0005, 0.08 if open_ else 0.015)


def bass(freq, length):
    t = t_arr(length)
    x = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    return np.tanh(1.5 * x) * env(len(t), 0.005, length * 0.6)


def pad(freqs, length):
    t = t_arr(length)
    x = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.5 * t)) for f in freqs) / len(freqs)
    e = np.minimum(1, t / 0.15) * np.minimum(1, (length - t) / 0.3)
    return lowpass(x * e, 1800)


def pluck(freq):
    t = t_arr(0.5)
    x = np.sign(np.sin(2 * np.pi * freq * t)) * 0.5 + np.sin(2 * np.pi * freq * 2 * t) * 0.3
    return lowpass(x, 2500) * env(len(t), 0.002, 0.12)


# ---------- sound effects ----------
def sfx_whoosh():
    t = t_arr(0.55)
    n = rng.standard_normal(len(t))
    out = np.zeros_like(n); s1 = s2 = 0.0
    for i in range(len(n)):                      # swept band-pass
        fc = 300 + 5000 * (i / len(n)) ** 1.6
        a = np.exp(-2 * np.pi * fc / SR)
        s1 = (1 - a) * n[i] + a * s1
        s2 = (1 - a) * s1 + a * s2
        out[i] = s1 - s2
    shape = np.sin(np.pi * np.clip(t / 0.55, 0, 1)) ** 2
    return out * shape * 3.0


def sfx_hit():
    t = t_arr(0.6)
    f = 38 + 70 * np.exp(-t / 0.05)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.25)
    crack = highpass(rng.standard_normal(len(t)), 2500) * env(len(t), 0.0005, 0.02)
    return boom + 0.35 * crack


def sfx_pop():
    t = t_arr(0.12)
    f = 500 + 700 * (t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.035)


def sfx_tick():
    t = t_arr(0.03)
    return highpass(rng.standard_normal(len(t)), 3000) * env(len(t), 0.0003, 0.004)


def sfx_blip():
    t = t_arr(0.15)
    return np.sign(np.sin(2 * np.pi * 330 * t)) * 0.4 * env(len(t), 0.001, 0.05)


def sfx_snip():
    t = t_arr(0.15)
    metal = np.sin(2 * np.pi * 2600 * t) * env(len(t), 0.0005, 0.03)
    return 0.6 * metal + sfx_tick_pad(len(t))


def sfx_tick_pad(n):
    s = np.zeros(n); k = sfx_tick(); s[: len(k)] += k
    off = int(0.045 * SR); s[off: off + len(k)] += k[: max(0, min(len(k), n - off))]
    return s


def sfx_ding():
    t = t_arr(0.9)
    return (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * env(len(t), 0.002, 0.25) * 0.6


def sfx_click():
    t = t_arr(0.05)
    return (np.sin(2 * np.pi * 1800 * t) * 0.5 + highpass(rng.standard_normal(len(t)), 2000)) * env(len(t), 0.0003, 0.006)


# ---------- arrange the beat ----------
music = np.zeros((N, 2))
beat = 60 / ev["bpm"]
bar = 4 * beat
K, S, H, HO = kick(), snare(), hat(), hat(True)
# A minor-ish progression (Am - F - C - G), one chord per bar
roots = [55.0, 43.65, 65.41, 49.0]
chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]]
melody = [659.3, 587.3, 523.3, 587.3, 659.3, 784, 659.3, 523.3]
end_hit = ev.get("end", 22.5)
drop = ev.get("drop", 1.0)
nbars = int(np.ceil(ev["duration"] / bar))
for b in range(nbars):
    t0 = b * bar
    if t0 >= end_hit:
        break
    ci = b % 4
    intro = t0 < drop                                  # drums enter on the drop
    if not intro:
        for kt in (0, 1.5 * beat, 2.5 * beat):          # boom-bap-ish kick pattern
            place(music, K, t0 + kt, 0.9)
    for st in (beat, 3 * beat):
        if t0 + st >= drop:
            place(music, S, t0 + st, 0.55)
    for h in range(8):
        tt = t0 + h * beat / 2
        if tt < end_hit:
            place(music, HO if h == 7 else H, tt, (0.18 if h % 2 else 0.25) * (0.5 if intro else 1.0), pan=0.3)
    place(music, bass(roots[ci], bar * 0.95), t0, 0.35 if not intro else 0.0)
    place(music, pad([f for f in chords[ci]], bar), t0, 0.12, pan=-0.2)
    if b >= 1:                                         # little pluck hook from bar 1
        for k in range(4):
            place(music, pluck(melody[(b * 4 + k) % 8]), t0 + k * beat + beat / 2, 0.10, pan=0.25)
# end: big chord ring-out after the final hit
place(music, pad([220, 261.6, 329.6, 440], 2.4), end_hit, 0.18)
place(music, K, end_hit, 1.0)

# ---------- effects ----------
fx = np.zeros((N, 2))
bank = {
    "hit": (sfx_hit(), 0.7), "whoosh": (sfx_whoosh(), 0.22), "pop": (sfx_pop(), 0.30),
    "tick": (sfx_tick(), 0.25), "blip": (sfx_blip(), 0.12), "snip": (sfx_snip(), 0.35),
    "ding": (sfx_ding(), 0.30), "click": (sfx_click(), 0.45),
}
for name, (snd, g) in bank.items():
    for i, at in enumerate(ev.get(name, [])):
        place(fx, snd, at, g, pan=(-0.2 if i % 2 else 0.2) if name in ("tick", "pop") else 0.0)

mix = music * 0.8 + fx
mix = np.tanh(mix * 1.1) / np.tanh(1.1)                  # gentle soft clip
mix *= 0.89 / np.max(np.abs(mix))                        # peak ~ -1 dBFS
fade = int(0.6 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]

out = ROOT / "audio" / "mix.wav"
out.parent.mkdir(exist_ok=True)
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("wrote", out, f"{DUR:.1f}s")
