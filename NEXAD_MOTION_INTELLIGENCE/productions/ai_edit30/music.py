#!/usr/bin/env python3
"""Original 30 s calm-tech bed at 96 BPM, synthesised from scratch (numpy only).
Warm electric-piano chords (Fmaj7-Em7-Dm7-Cmaj7), soft kick/clap/shaker, sub bass,
clock ticks under the hook counter, soft whooshes on every section change, a chime on each step,
a gentle riser into the answer. usage: python3 music.py out.wav"""
import sys, wave
import numpy as np

SR = 48000; BPM = 96; BEAT = 60 / BPM; DUR = 30.0; N = int(SR * DUR)
SEC = {"q": 3.125, "cur": 6.25, "s1": 9.375, "s2": 13.125, "s3": 16.875, "s4": 20.625, "ans": 24.375, "cta": 27.5}
rng = np.random.default_rng(3)
L = np.zeros(N); R = np.zeros(N); tt = np.arange(N) / SR


def add(sig, t0, gain=1.0, pan=0.0):
    i = int(round(t0 * SR))
    if i >= N or i + len(sig) <= 0: return
    s = sig[: N - i] * gain
    L[i:i + len(s)] += s * np.sqrt(0.5 * (1 - pan)); R[i:i + len(s)] += s * np.sqrt(0.5 * (1 + pan))


def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if hi: m *= 1 / np.sqrt(1 + (f / hi) ** 4)
    if lo: m *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * m, len(x))


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731


def kick():
    n = int(0.4 * SR); t = np.arange(n) / SR
    return np.tanh(1.2 * np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t / 0.03)) / SR) * env(n, 0.002, 0.16))


def clap():
    n = int(0.25 * SR); return filt(rng.standard_normal(n), lo=1200, hi=5000) * env(n, 0.002, 0.07) * 0.35


def shaker():
    n = int(0.08 * SR); return filt(rng.standard_normal(n), lo=6000) * env(n, 0.01, 0.025) * 0.18


def tick():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 3200 * t) * 0.5 + filt(rng.standard_normal(n), lo=4000) * 0.4) * env(n, 0.0005, 0.006)


def epiano(midi, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(midi)
    s = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.4))  # light FM bell tone
    s += 0.25 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.3)
    return s * env(n, 0.006, 1.6) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))


def whoosh(d=0.6, up=True):
    n = int(d * SR); x = np.linspace(0, 1, n); nz = rng.standard_normal(n); out = np.zeros(n); seg = int(0.02 * SR)
    for i in range(0, n, seg):
        p = i / n; c = 400 * (12 ** (p if up else 1 - p)); blk = nz[i:i + seg]
        out[i:i + len(blk)] = filt(np.pad(blk, (0, seg - len(blk))), lo=c * 0.6, hi=c * 1.8)[:len(blk)]
    return out * np.sin(np.pi * x) ** 2 * 0.5


def chime(m=84):
    n = int(1.2 * SR); t = np.arange(n) / SR; f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.2)) * env(n, 0.002, 0.45) * 0.3


def riser(d):
    n = int(d * SR); x = np.linspace(0, 1, n)
    return (whoosh(d, True) * 1.2 + 0.15 * np.sin(2 * np.pi * np.cumsum(220 * 4 ** x) / SR)) * x ** 2


CHORDS = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]  # Fmaj7 Em7 Dm7 Cmaj7
ROOTS = [41, 40, 38, 36]
BAR = 4 * BEAT; END = 29.5

# chords: every bar, voiced + a soft re-strike on beat 3
for b in range(int(DUR / BAR) + 1):
    t0 = b * BAR
    if t0 >= END: break
    for k, m in enumerate(CHORDS[b % 4]):
        add(epiano(m, BAR * 1.2), t0 + k * 0.012, 0.11, pan=(k - 1.5) * 0.25)
        add(epiano(m + 12, BAR * 0.6), t0 + 2 * BEAT + k * 0.01, 0.035, pan=(1.5 - k) * 0.3)
    n = int(BAR * SR); t = np.arange(n) / SR; f = hz(ROOTS[b % 4])
    add(np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.02) * np.exp(-t / 2.2), t0, 0.32)

# drums start after the hook (from the question), lighter in the answer
for i in range(int(DUR / BEAT)):
    tb = i * BEAT
    if tb < SEC["q"] or tb >= END: continue
    soft = 0.6 if tb >= SEC["ans"] else 1.0
    if i % 4 in (0, 2) or (i % 8 == 7): add(kick(), tb, 0.55 * soft)
    if i % 2 == 1: add(clap(), tb, 0.8 * soft)
    for k in (0, 1, 2, 3): add(shaker(), tb + k * BEAT / 4, (0.9 if k % 2 else 0.5) * soft, pan=0.35 if k % 2 else -0.35)

# hook: clock ticks accelerating under the counter (0.55-2.05 s), then a soft hit
tk = 0.55
while tk < 2.05:
    add(tick(), tk, 0.6, pan=0.2)
    tk += 0.16 - 0.11 * (tk - 0.55) / 1.5          # interval shrinks from 160 ms to 50 ms
add(chime(88), 2.05, 0.9); add(kick(), 2.05, 0.5)

# section transitions: whoosh into each section, chime on each step
for k, t0 in SEC.items():
    add(whoosh(0.55), t0 - 0.4, 0.55, pan=-0.2)
    if k.startswith("s"): add(chime(84 if k in ("s1", "s3") else 86), t0 + 0.2, 0.7, pan=0.25)
add(riser(SEC["ans"] - 22.5), 22.5, 0.6)
add(chime(91), SEC["ans"], 0.8); add(chime(84), SEC["ans"] + 0.05, 0.5)

fade = np.clip((DUR - tt) / (DUR - END), 0, 1) * np.clip(tt / 0.05, 0, 1)
mix = np.stack([L * fade, R * fade], 1); mix = np.tanh(1.05 * mix); mix /= np.max(np.abs(mix)) / 10 ** (-1 / 20)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
print("ok")
