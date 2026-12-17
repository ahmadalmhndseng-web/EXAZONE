"""Original score + sound design (synthesised here; no third-party audio). D major, 100 BPM.
Cue times mirror engine/main.js. python3 audio/score.py out.wav"""
import sys, json, wave, numpy as np
SR, DUR = 48000, 32.0
n = int(SR * DUR); L = np.zeros(n); R = np.zeros(n); rng = np.random.default_rng(4)
BEAT = 0.6
def add(x, t, g=1.0, pan=0.0):
    i = int(t * SR); j = min(n, i + len(x))
    if i < 0 or i >= n: return
    L[i:j] += x[:j - i] * g * np.sqrt(.5 * (1 - pan)); R[i:j] += x[:j - i] * g * np.sqrt(.5 * (1 + pan))
def tt(d): return np.arange(int(d * SR)) / SR
def env(d, a=.005, k=4.0): t = tt(d); return np.minimum(1, t / a) * np.exp(-k * t), t
def lp(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y
def piano(f, d=1.6, k=3.2):
    e, t = env(d, .004, k)
    return sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * h * .9) / h ** 1.3 for h in range(1, 7)) * e * .6
def pad(fs, d, a=.6, r=1.2):
    t = tt(d); e = np.minimum(1, t / a) * np.minimum(1, (d - t) / r)
    return sum(np.sin(2 * np.pi * f * t + .2 * np.sin(2 * np.pi * .3 * t)) + .3 * np.sin(2 * np.pi * f * 2.003 * t) for f in fs) * e / len(fs) * .5
def kick():
    e, t = env(.4, .001, 8); return np.sin(2 * np.pi * np.cumsum(42 + 90 * np.exp(-t * 28)) / SR) * e
def hat():
    e, t = env(.05, .0005, 80); x = rng.standard_normal(len(t)); return (x - lp(x, .3)) * e * .25
def snap():
    e, t = env(.18, .001, 22); x = rng.standard_normal(len(t)); return (x - lp(x, .15)) * e * .4
def whoosh(d=.6, up=True):
    m = int(d * SR); x = rng.standard_normal(m); u = np.arange(m) / m; a = .015 + .3 * (u if up else 1 - u)
    y = np.empty(m); acc = 0.0
    for i in range(m): acc += a[i] * (x[i] - acc); y[i] = acc
    return y * np.sin(np.pi * u) ** 2 * 1.5
def chime(f=1760, d=1.4):
    e, t = env(d, .001, 3.5); return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5)) * e * .5
def impact():
    e, t = env(2.0, .001, 2.2); x = rng.standard_normal(len(t))
    return np.sin(2 * np.pi * (36 + 50 * np.exp(-t * 16)) * t) * e + lp(x, .2) * np.exp(-t * 6) * .3
def riser(d):
    m = int(d * SR); u = np.arange(m) / m; x = rng.standard_normal(m); y = np.empty(m); acc = 0.0
    for i in range(m): acc += (.01 + .45 * u[i] ** 2) * (x[i] - acc); y[i] = acc
    return y * u ** 2
def click():
    e, t = env(.03, .0002, 160); return np.sin(2 * np.pi * 3200 * t) * e
def spray(d):
    m = int(d * SR); x = rng.standard_normal(m); y = x - lp(x, .5); u = np.arange(m) / m
    return y * np.sin(np.pi * u) * .18
# chords: D A Bm G (two bars each = 8 beats)
CH = [(146.83, [293.66, 369.99, 440.0]), (110.0, [277.18, 329.63, 440.0]), (123.47, [293.66, 369.99, 493.88]), (98.0, [293.66, 392.0, 493.88])]
add(pad([146.83, 220.0, 293.66], 4.6, 1.5, 1.0), 0.0, .7)
add(lp(rng.standard_normal(int(4.5 * SR)), .02) * np.minimum(1, tt(4.5) / 1.5) * .6, 0.0, .5)   # air
for b in range(int(32 / BEAT)):
    t = b * BEAT; ci = (b // 8) % 4; root, notes = CH[ci]
    if t < 0.6 or (16.0 <= t < 19.5) or t >= 27.6: arp_g = .12 if 16.0 <= t < 19.5 else (.0 if t >= 27.6 else .1)
    else: arp_g = .2
    add(piano(notes[b % 3] * (2 if b % 4 == 3 else 1), 1.2), t, arp_g, -.3 if b % 2 else .3)
    if b % 8 == 0 and t < 27.6: add(pad([root * 2] + notes, 8 * BEAT + .6, .4, .8), t, .35 if 16 <= t < 19.5 else .45)
    groove = (4.0 <= t < 14.0) or (19.5 <= t < 27.5)
    if groove:
        add(kick(), t, .8); add(hat(), t + BEAT / 2, 1, .4)
        if b % 2: add(snap(), t, .7)
        add(piano(root / 2, .5, 6) * 1.2, t, .5)
# routes: one whoosh + note per launch (times as in main.js)
geo = json.load(open('data/geo.json')); mx = max(r['length_m'] for r in geo['routes'])
for i, r in enumerate(geo['routes']):
    t0 = 9.9 - (2.2 + 3.6 * r['length_m'] / mx)
    add(whoosh(.5), t0 - .1, .25, (-1) ** i * .5); add(chime(880 * 2 ** ((i % 5) / 12 * 2), .9), t0, .12, (-1) ** i * .4)
for i in range(12): add(click(), 1.0 + i * .2, .25, (i % 3 - 1) * .5)          # pins
add(impact(), 9.9, .9); add(chime(1174.7, 2.0), 9.95, .3); add(chime(1760, 1.6), 10.3, .2)
add(riser(2.0), 14.0, .6); add(whoosh(1.0), 15.1, .6)
add(impact(), 16.0, .7); add(click(), 16.02, .6)                                   # lamp on
add(whoosh(.6, False), 16.25, .35); add(pad([293.66, 369.99, 440, 587.3], 3.6, .3, 1.0), 16.0, .5)
for k, (ts, pay) in enumerate([(19.5, 1.15), (21.5, 1.6), (23.5, 1.45), (25.5, 1.65)]):
    add(whoosh(.45), ts - .25, .35, .3 * (-1) ** k); add(click(), ts, .5)
    add(chime([1568, 1760, 1318.5, 2093][k], 1.3), ts + pay, .35)
add(spray(1.3), 21.8, 1.0, .3); add(piano(196, .6, 7), 24.0, .4)
add(whoosh(.8), 27.2, .5); add(impact(), 27.6, .8)
add(pad([146.83, 220.0, 293.66, 369.99, 440.0], 4.4, .2, 2.4), 27.6, .9)
for k, f in enumerate([587.33, 739.99, 880.0, 1174.66]): add(piano(f, 3.0, 1.4), 28.0 + k * .15, .35, (k - 1.5) * .3)
fade = np.ones(n); k0 = int(30.6 * SR); fade[k0:] = np.linspace(1, 0, n - k0) ** 2; L *= fade; R *= fade
m = max(abs(L).max(), abs(R).max()); L /= m; R /= m
L = np.tanh(1.4 * L) / np.tanh(1.4); R = np.tanh(1.4 * R) / np.tanh(1.4)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1) * .89 * 32767).astype(np.int16).tobytes())
