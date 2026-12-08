#!/usr/bin/env python3
"""Original 15 s, 128 BPM hype bed synthesised from scratch (numpy only, no samples).
Kick on every beat, clap on 2/4, 16th hats, sub bass (Am-F-C-G), a hit on every phrase
change (every 2 beats, locked to the video), riser into a big impact at 13.125 s, fade at 14.7 s.
usage: python3 music.py out.wav"""
import sys, wave
import numpy as np

SR = 48000; BPM = 128; BEAT = 60 / BPM; DUR = 15.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)
t_all = np.arange(N) / SR


def add(sig, t0, gain=1.0, pan=0.0):
    i = int(round(t0 * SR));
    if i >= N: return
    s = sig[: N - i] * gain
    L[i:i + len(s)] += s * np.sqrt(0.5 * (1 - pan)); R[i:i + len(s)] += s * np.sqrt(0.5 * (1 + pan))


def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if hi: m *= 1 / np.sqrt(1 + (f / hi) ** 4)
    if lo: m *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * m, len(x))


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def kick(strong=False):
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.001, 0.18 if strong else 0.14)
    click = fft_filter(rng.standard_normal(n), lo=2000) * env(n, 0.0005, 0.004) * 0.4
    return np.tanh(1.6 * (s + click))


def clap():
    n = int(0.3 * SR); nz = fft_filter(rng.standard_normal(n), lo=900, hi=6000)
    e = sum(env(n, 0.001, 0.012) * (np.arange(n) >= int(k * SR)) for k in (0, 0.008, 0.016)) + 0.6 * env(n, 0.001, 0.09)
    return nz * e * 0.5


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    return fft_filter(rng.standard_normal(n), lo=7000) * env(n, 0.0005, 0.06 if open_ else 0.012) * 0.35


def impact(big=False):
    n = int((2.2 if big else 0.6) * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t / 0.08)) / SR) * env(n, 0.002, 0.9 if big else 0.25)
    nz = fft_filter(rng.standard_normal(n), hi=3500 if big else 2500) * env(n, 0.001, 0.5 if big else 0.08)
    return np.tanh(1.3 * (boom + 0.5 * nz))


def riser(d):
    n = int(d * SR); t = np.arange(n) / SR; x = t / d
    nz = rng.standard_normal(n)
    out = np.zeros(n); seg = int(0.05 * SR)
    for i in range(0, n, seg):  # stepped band-pass sweep up
        c = 300 * (40 ** (i / n)); blk = nz[i:i + seg]
        out[i:i + seg] = fft_filter(np.pad(blk, (0, seg - len(blk))), lo=c * 0.5, hi=c * 2)[:len(blk)]
    tone = np.sin(2 * np.pi * np.cumsum(200 * 8 ** x) / SR) * 0.25
    return (out * 0.6 + tone) * x ** 2


def note_hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


# chords per bar (4 beats): Am F C G
ROOTS = [45, 41, 48, 43]  # A2 F2 C3 G2
CHORDS = [[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62]]
END = 14.7

# drums
for b in range(int(DUR / BEAT) + 1):
    tb = b * BEAT
    if tb >= END: break
    add(kick(strong=b % 2 == 0), tb, 0.9)
    if b % 2 == 1: add(clap(), tb, 0.55)
    for k in (1, 2, 3):
        if tb + k * BEAT / 4 < END: add(hat(open_=(k == 2)), tb + k * BEAT / 4, 0.5 if k == 2 else 0.35, pan=0.3 if k % 2 else -0.3)

# sub bass on 8ths (off-beat pump)
for i in range(int(DUR / (BEAT / 2))):
    t0 = i * BEAT / 2
    if t0 >= END or i % 2 == 0: continue
    root = ROOTS[int(t0 / (4 * BEAT)) % 4]
    n = int(BEAT / 2 * SR); t = np.arange(n) / SR; f = note_hz(root)
    s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, 0.004, 0.16)
    add(np.tanh(1.5 * s), t0, 0.45)

# pad: detuned saws, low-passed, side-chained by the kick
pad = np.zeros(N)
for bar in range(int(DUR / (4 * BEAT)) + 1):
    t0 = bar * 4 * BEAT
    if t0 >= DUR: break
    n = min(int(4 * BEAT * SR), N - int(t0 * SR)); t = np.arange(n) / SR
    s = np.zeros(n)
    for m in CHORDS[bar % 4]:
        for det in (-0.12, 0.0, 0.12):
            f = note_hz(m + det); s += 2 * ((f * t) % 1) - 1
    pad[int(t0 * SR):int(t0 * SR) + n] += s / 9
pad = fft_filter(pad, hi=1800)
duck = 1 - 0.7 * np.exp(-((t_all % BEAT) / 0.09))
pad *= duck * 0.32
L += pad; R += pad

# phrase hits (every 2 beats, locked to the video) + riser + big impact
STEP = 2 * BEAT; T_FINAL = 14 * STEP
for i in range(14):
    add(impact(False), i * STEP, 0.35)
add(riser(T_FINAL - 11.25), 11.25, 0.5)
add(impact(True), T_FINAL, 0.9)

# master: fade out, soft clip, normalise to -1 dBFS
fade = np.clip((DUR - t_all) / (DUR - END), 0, 1)
L *= fade; R *= fade
mix = np.stack([L, R], 1); mix = np.tanh(1.1 * mix); mix /= np.max(np.abs(mix)) / 10 ** (-1 / 20)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('ok', DUR, 's')
