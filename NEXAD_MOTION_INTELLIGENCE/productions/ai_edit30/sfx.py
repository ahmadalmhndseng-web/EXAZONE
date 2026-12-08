#!/usr/bin/env python3
"""Motion sound design for ai_edit30, synthesised from scratch (numpy only, no samples).
Every sound is locked to an on-screen event taken from ai_edit.js timings, panned to where the
element sits in frame, and sent through a short room reverb so the layer sounds like one space.
usage: python3 sfx.py sfx.wav"""
import sys, wave
import numpy as np

SR = 48000; DUR = 30.0; N = int(SR * DUR)
rng = np.random.default_rng(21)
L = np.zeros(N); R = np.zeros(N)
T = dict(q=3.125, cur=6.25, s1=9.375, s2=13.125, s3=16.875, s4=20.625, ans=24.375, cta=27.5)


def add(sig, t0, gain=1.0, pan=0.0):
    """pan -1 (left) .. +1 (right). Equal-power."""
    if sig.ndim == 2:
        l, r = sig[:, 0], sig[:, 1]
    else:
        l = r = sig
    i = int(round(t0 * SR)); n = min(len(l), N - i)
    if n <= 0: return
    a = (pan + 1) * np.pi / 4
    L[i:i + n] += l[:n] * gain * np.cos(a) * 1.414; R[i:i + n] += r[:n] * gain * np.sin(a) * 1.414


def filt(x, lo=None, hi=None, q=None, fc=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if hi: m *= 1 / np.sqrt(1 + (f / hi) ** 4)
    if lo: m *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    if fc: m *= 1 / (1 + ((f - fc) / (fc / q)) ** 2)       # resonant peak
    return np.fft.irfft(X * m, len(x))


def env(n, a, d, hold=0.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - hold) / d)


def norm(x, peak=1.0):
    m = np.max(np.abs(x)); return x * (peak / m) if m > 0 else x


# ---------------- sound palette ----------------
def pop(f=900, dur=0.12):
    """soft UI pop: sine with a fast downward pitch blip + tiny air click"""
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f * (1 + 1.2 * np.exp(-t / 0.012))
    body = np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, 0.001, 0.035)
    click = filt(rng.standard_normal(n), lo=3000, hi=9000) * env(n, 0.0003, 0.003) * 0.25
    return norm(body + click, 0.8)


def tick(f=2600):
    """mechanical clock tick: noise transient + short resonant ring + small body"""
    n = int(0.05 * SR); t = np.arange(n) / SR
    tr = filt(rng.standard_normal(n), lo=1500) * env(n, 0.0002, 0.0025)
    ring = np.sin(2 * np.pi * f * t) * env(n, 0.0002, 0.006) * 0.6
    body = np.sin(2 * np.pi * 420 * t) * env(n, 0.0005, 0.01) * 0.35
    return norm(tr + ring + body, 0.7)


def ding(f=1320, dur=1.4):
    """small bell: inharmonic partials with different decays"""
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / d) for k, a, d in [(1, 1, 0.55), (2.01, 0.35, 0.3), (2.76, 0.25, 0.18), (5.4, 0.12, 0.07)])
    return norm(s * np.minimum(1, t / 0.002), 0.7)


def thump(f=70, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    return norm(np.sin(2 * np.pi * np.cumsum(f + 60 * np.exp(-t / 0.02)) / SR) * env(n, 0.002, 0.09), 0.9)


def whoosh(dur=0.5, f0=300, f1=3000, width=1.8, stereo_sweep=0.0):
    """air whoosh: band-passed noise whose centre glides f0->f1, bell-shaped level, optional L->R travel"""
    n = int(dur * SR); x = np.linspace(0, 1, n); nz = rng.standard_normal(n)
    out = np.zeros(n); seg = int(0.012 * SR)
    for i in range(0, n, seg):
        p = i / n; c = f0 * (f1 / f0) ** p; blk = nz[i:i + seg]
        out[i:i + len(blk)] = filt(np.pad(blk, (0, seg - len(blk))), lo=c / width, hi=c * width)[:len(blk)]
    e = np.sin(np.pi * x) ** 1.6 * (1 - 0.3 * x)
    s = norm(out * e, 0.6)
    if stereo_sweep:
        pan = -stereo_sweep + 2 * stereo_sweep * x; a = (pan + 1) * np.pi / 4
        return np.stack([s * np.cos(a) * 1.414, s * np.sin(a) * 1.414], 1)
    return s


def swell(dur=1.0, f=220):
    """soft tonal swell (rising level, slight upward glide) for reveals"""
    n = int(dur * SR); t = np.arange(n) / SR; x = t / dur
    s = sum(np.sin(2 * np.pi * f * k * (1 + 0.02 * x) * t) / k for k in (1, 1.5, 2, 3))
    s += filt(rng.standard_normal(n), lo=800, hi=4000) * 0.15
    return norm(s * x ** 2 * np.minimum(1, (1 - x) / 0.05), 0.5)


def slide(dur=0.8):
    """objects sliding together: filtered friction noise with slight pitch-up, ends in a snap"""
    n = int(dur * SR); x = np.linspace(0, 1, n)
    fr = filt(rng.standard_normal(n), lo=500, hi=2500) * (np.sin(np.pi * x) ** 0.8) * 0.5
    return norm(fr, 0.5)


def snap():
    """magnetic snap: sharp click + mid knock + low body"""
    n = int(0.18 * SR); t = np.arange(n) / SR
    click = filt(rng.standard_normal(n), lo=2500) * env(n, 0.0002, 0.0018)
    knock = np.sin(2 * np.pi * 1150 * t) * env(n, 0.0003, 0.012) * 0.7
    body = np.sin(2 * np.pi * np.cumsum(140 + 120 * np.exp(-t / 0.01)) / SR) * env(n, 0.001, 0.04) * 0.8
    return norm(click + knock + body, 0.9)


def blip(f=1000):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return norm(np.sin(2 * np.pi * f * t) * env(n, 0.002, 0.03, hold=0.012) + 0.3 * np.sin(4 * np.pi * f * t) * env(n, 0.001, 0.012), 0.6)


def scan(dur=1.4):
    """scanner sweep: narrow resonant noise sweeping up with a light shimmer LFO"""
    n = int(dur * SR); x = np.linspace(0, 1, n); nz = rng.standard_normal(n); out = np.zeros(n); seg = int(0.01 * SR)
    for i in range(0, n, seg):
        c = 900 * 3 ** (i / n); blk = nz[i:i + seg]
        out[i:i + len(blk)] = filt(np.pad(blk, (0, seg - len(blk))), fc=c, q=12)[:len(blk)]
    hum = np.sin(2 * np.pi * 180 * np.arange(n) / SR) * 0.15
    return norm((out + hum) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * x)) * np.sin(np.pi * x) ** 0.6, 0.45)


def sparkle(dur=0.9, n_grains=18):
    out = np.zeros((int(dur * SR) + SR // 2, 2))
    for k in range(n_grains):
        g = ding(f=2000 + rng.random() * 3500, dur=0.35) * (0.4 + 0.6 * rng.random()) * (1 - k / n_grains)
        i = int(rng.random() ** 1.5 * dur * SR); p = rng.uniform(-0.8, 0.8); a = (p + 1) * np.pi / 4
        out[i:i + len(g), 0] += g * np.cos(a); out[i:i + len(g), 1] += g * np.sin(a)
    return out * 0.6


def lock_clunk():
    n = int(0.3 * SR); t = np.arange(n) / SR
    metal = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in [(620, 0.05), (1730, 0.03), (2950, 0.02)])
    return norm(metal * 0.5 + thump(95, 0.3)[:n] * 0.8 + filt(rng.standard_normal(n), lo=2000) * env(n, 0.0003, 0.004) * 0.6, 0.85)


# ---------------- event map (times from ai_edit.js) ----------------
# HOOK
add(whoosh(0.45, 400, 2200), 0.0, 0.35)                                  # label rises
for k, tk in enumerate(np.cumsum([0.0] + [0.16 - 0.11 * j / 18 for j in range(18)]) + 0.55):  # accelerating counter ticks
    if tk < 2.05: add(tick(2600 + 40 * k), tk, 0.45, pan=0.15 * (-1) ** k)
add(ding(1568), 2.05, 0.55); add(thump(60), 2.05, 0.5)                     # counter lands on 00:03:00
add(whoosh(0.4, 600, 4000), 2.05, 0.3); add(pop(700), 2.2, 0.5)            # "في 3 دقائق فقط؟"
# QUESTION
add(swell(1.1, 196), T['q'] - 0.6, 0.35)                                  # giant ? fades in
for k, d in enumerate([0.1, 0.45, 0.85]): add(pop(620 + 160 * k), T['q'] + d + 0.05, 0.42)
# CURIOSITY
add(whoosh(0.4, 500, 3000), T['cur'] + 0.05, 0.3)
add(whoosh(0.55, 250, 1200, stereo_sweep=0.0), T['cur'] + 0.45, 0.3)     # card rises
add(lock_clunk(), T['cur'] + 0.85, 0.5)                                   # lock settles
add(pop(980), T['cur'] + 1.25, 0.45)                                      # chip "تابع حتى النهاية"
# STEP headers (chip pop + title air) shared by all 4 steps
for s in ('s1', 's2', 's3', 's4'):
    add(pop(1180), T[s] + 0.08, 0.42); add(whoosh(0.4, 600, 3500), T[s] + 0.18, 0.28); add(whoosh(0.5, 250, 1400), T[s] + 0.38, 0.25)
# STEP 1: playhead starts, clips slide together (right->left in RTL) and snap, readout turns teal
add(tick(1800), T['s1'] + 0.6, 0.3, pan=0.6)
add(slide(0.8), T['s1'] + 1.4, 0.3, pan=0.0)
for k in range(3): add(snap(), T['s1'] + 2.05 + k * 0.05, 0.7 - 0.15 * k, pan=0.4 - 0.4 * k)
add(blip(1320), T['s1'] + 2.2, 0.4); add(blip(1760), T['s1'] + 2.3, 0.35)
# STEP 2: caption words pop one by one (RTL: right to left in the stereo field)
for k in range(4): add(pop(820 + 90 * k, 0.1), T['s2'] + 0.9 + k * 0.42, 0.4, pan=0.35 - 0.23 * k)
add(blip(1480), T['s2'] + 2.6, 0.25)
# STEP 3: thumbnails land, scanner sweeps right->left, scores blip, best take selected
for k in range(6): add(tick(2200 + 120 * k), T['s3'] + 0.45 + k * 0.07, 0.3, pan=[0.5, 0, -0.5][k % 3])
add(scan(1.4), T['s3'] + 0.8, 0.45, pan=0.0)
scores = [62, 91, 48, 77, 85, 55]
for k, sc in enumerate(scores):
    add(blip(500 + sc * 12), T['s3'] + 0.8 + 1.4 * (k + 1) / 7, 0.38, pan=[0.5, 0, -0.5][k % 3])
add(ding(1760, 1.2), T['s3'] + 2.3, 0.5); add(ding(2637, 1.0), T['s3'] + 2.36, 0.3); add(thump(55, 0.3), T['s3'] + 2.3, 0.3)
# STEP 4: off-beat cut markers glide then snap onto the beats
add(whoosh(0.5, 300, 1800), T['s4'] + 1.3, 0.3)
for k in range(7): add(snap(), T['s4'] + 1.66 + k * 0.012, 0.4, pan=0.75 - 0.25 * k)
add(blip(1320), T['s4'] + 1.95, 0.35); add(blip(1980), T['s4'] + 2.05, 0.35)
# ANSWER
add(pop(760), T['ans'] + 0.12, 0.4)
add(whoosh(0.45, 400, 2600), T['ans'] + 0.4, 0.28); add(whoosh(0.45, 400, 2600), T['ans'] + 0.75, 0.25)
add(swell(1.0, 262), T['ans'] + 0.9, 0.3); add(whoosh(0.45, 400, 2600), T['ans'] + 1.5, 0.25)
add(sparkle(0.9), T['ans'] + 1.9, 0.55); add(ding(1047, 1.6), T['ans'] + 1.9, 0.45)  # "لتُبدع"
# CTA
add(whoosh(0.45, 500, 3000), T['cta'] + 0.05, 0.3)
add(pop(1050), T['cta'] + 0.47, 0.45, pan=0.45)   # احفظ الفيديو (right)
add(pop(880), T['cta'] + 0.55, 0.45, pan=-0.45)   # تابع للمزيد (left)
# section-change air (soft, under everything)
for t0 in T.values(): add(whoosh(0.6, 200, 900, stereo_sweep=0.5), t0 - 0.45, 0.22)

# ---------------- room reverb + master ----------------
ir_n = int(0.9 * SR); ir = filt(rng.standard_normal(ir_n), hi=5000) * np.exp(-np.arange(ir_n) / SR / 0.22); ir /= np.sqrt(np.sum(ir ** 2))
def conv(x):
    m = len(x) + ir_n; return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
Lw, Rw = conv(L), conv(np.roll(R, 37))
mix = np.stack([L + 0.16 * Lw, R + 0.16 * Rw], 1)
mix = filt(mix[:, 0], lo=90), filt(mix[:, 1], lo=90)
mix = np.stack(mix, 1); mix = np.tanh(mix * 0.9); mix /= np.max(np.abs(mix)) / 10 ** (-3 / 20)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "sfx.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
print("ok")
