#!/usr/bin/env python3
"""Synthesise a royalty-free ad soundtrack: beat + bass + whoosh on transitions + pops on reveals.

Usage:
  python3 soundtrack.py --duration 19.3 --whoosh 1.0,2.9,5.7 --pops 0.45,3.4,3.6 \
      [--hits 10.95] [--bpm 120] [--mood energetic|chill|luxury] [--out music.wav]

Times are in seconds and should come from the GSAP timeline: whoosh = swoosh start times,
pops = element pop-in times, hits = one or two big emphasis moments (an offer stamp, a price drop).
"""
import argparse, wave
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--cues', help='cues JSON written by render.js (sets duration, whoosh, pops, hits, mood, bpm)')
p.add_argument('--duration', type=float)
p.add_argument('--whoosh', default='')
p.add_argument('--pops', default='')
p.add_argument('--hits', default='')
p.add_argument('--bpm', type=float, default=None)
p.add_argument('--mood', default='energetic', choices=['energetic', 'chill', 'luxury', 'epic'])
p.add_argument('--out', default='music.wav')
p.add_argument('--seed', type=int, default=7)
A = p.parse_args()
if A.cues:
    import json
    C = json.load(open(A.cues))
    A.duration = A.duration or C['duration']
    A.whoosh = A.whoosh or ','.join(map(str, C.get('whoosh', [])))
    A.pops = A.pops or ','.join(map(str, C.get('pops', [])))
    A.hits = A.hits or ','.join(map(str, C.get('hits', [])))
    pass
    A.bpm = A.bpm
if not A.duration: p.error('--duration or --cues is required')
times = lambda s: [float(x) for x in s.split(',') if x.strip()]

MOODS = {  # bpm, bass root notes (Hz), drum gain, chord
    'energetic': (120, [55, 55, 65.4, 49], 1.0, [220, 277.2, 329.6]),
    'chill':     (96,  [49, 41.2, 55, 46.2], .7, [196, 246.9, 293.7]),
    'epic':      (90,  [36.7, 36.7, 43.7, 41.2], 1.0, [146.8, 174.6, 220.0, 293.7]),
    'luxury':    (84,  [41.2, 43.7, 49, 36.7], .5, [164.8, 207.7, 246.9, 329.6]),
}
bpm, notes, dg, chord_f = MOODS[A.mood]
bpm = A.bpm or bpm
SR = 44100; N = int(SR * A.duration); out = np.zeros(N); rng = np.random.default_rng(A.seed)

def add(sig, t, g=1.0):
    i = int(t * SR)
    if i >= N: return
    j = min(N, i + len(sig)); out[i:j] += g * sig[: j - i]
def env(n, a=.002, d=.2):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d)
def kick():
    n = int(.35 * SR); t = np.arange(n) / SR; f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .12)
def hat():
    n = int(.06 * SR); s = np.diff(rng.standard_normal(n), prepend=0); return s * env(n, .0005, .015)
def clap():
    n = int(.2 * SR); s = np.convolve(rng.standard_normal(n), np.ones(4) / 4, 'same'); return s * env(n, .001, .05)
def bass(freq, length):
    n = int(length * SR); t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * freq * t)) * .5 + np.sin(2 * np.pi * freq * t)
    return np.convolve(s, np.ones(30) / 30, 'same') * env(n, .005, length * .6)
def whoosh(length=.6):
    n = int(length * SR); s = rng.standard_normal(n)
    k = np.linspace(2, 40, n).astype(int); c = np.cumsum(s); idx = np.arange(n); a0 = np.maximum(0, idx - k)
    sm = (c - np.where(a0 > 0, c[a0 - 1], 0)) / (idx - a0 + 1)
    return (s - sm) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * .6
def pop(freq=900):
    n = int(.12 * SR); t = np.arange(n) / SR; f = freq * (1 + 1.5 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .03)

beat = 60 / bpm; music_end = max(0, A.duration - 2.5)
for b in range(int(music_end / beat)):
    t = b * beat
    add(kick(), t, .9 * dg); add(hat(), t + beat / 2, .25 * dg)
    if b % 4 == 2: add(clap(), t, .35 * dg)
    add(bass(notes[(b // 4) % 4], beat * .9), t, .22)
for t in times(A.whoosh): add(whoosh(), t, .1)
for t in times(A.pops): add(pop(), t, .35)
for t in times(A.hits): add(kick(), t, 1.0); add(clap(), t, .6)
n = int(min(2.5, A.duration) * SR); tt = np.arange(n) / SR
add(sum(np.sin(2 * np.pi * f * tt) for f in chord_f) * env(n, .02, .9), music_end, .12)

if A.mood == 'epic':
    out[:] = 0
    def boom():
        n=int(1.2*SR); t=np.arange(n)/SR; f=38+70*np.exp(-t*18)
        return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,.002,.45) + np.convolve(rng.standard_normal(n),np.ones(60)/60,'same')*env(n,.001,.08)*.8
    def tom(fr):
        n=int(.5*SR); t=np.arange(n)/SR; f=fr*(1+.6*np.exp(-t*25))
        return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,.001,.18)
    def pad(freqs,length):
        n=int(length*SR); t=np.arange(n)/SR; s=np.zeros(n)
        for f in freqs:
            for d in (-0.6,0,0.6):
                ph=2*np.pi*(f+d)*t; s+=((ph/np.pi)%2-1)*.25+np.sin(ph)
        s=np.convolve(s,np.ones(40)/40,'same'); a=np.minimum(1,t/1.2)*np.minimum(1,(length-t)/0.8)
        return s*a/len(freqs)
    prog=[[73.4,110,146.8,174.6],[58.3,116.5,146.8,174.6],[65.4,130.8,164.8,196],[55,110,138.6,164.8]]
    bar=beat*4; nb=int(np.ceil(A.duration/bar))
    for i in range(nb):
        add(pad(prog[i%4],bar+.4), i*bar, .12 + .10*min(1,i/max(1,nb-2)))
    for b in range(int(music_end/beat)):
        t=b*beat; inten=min(1,.35+t/A.duration)
        if b%4==0: add(boom(),t,.9*inten)
        if b%4==2: add(boom(),t,.55*inten)
        if b%2==1: add(tom(110),t,.35*inten); add(tom(130),t+beat/2,.25*inten)
        if b>=8: add(hat(),t+beat/2,.12*inten)
    for t in times(A.whoosh): add(whoosh(), t, .1)
    for t in times(A.hits): add(boom(), t, 1.1)
    add(boom(), music_end, 1.2)
    n=int(min(2.5,A.duration)*SR); tt=np.arange(n)/SR
    add(pad([73.4,146.8,220,293.7],2.5), music_end, .35)
fs = int(max(0, A.duration - 1.5) * SR); out[fs:] *= np.linspace(1, 0, N - fs)
out = out / (np.max(np.abs(out)) or 1) * .89
w = wave.open(A.out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
print(f'soundtrack -> {A.out} ({A.duration}s, {A.mood}, {bpm:.0f} bpm)')
