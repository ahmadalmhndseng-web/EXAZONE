"""Original score + sound design for the Talabatey ad, synthesised here (no third-party audio).
120 BPM, A minor (Am F C G). python3 audio.py raw.wav"""
import sys, numpy as np, wave
SR, DUR, BPM = 48000, 23.5, 120
n = int(SR * DUR); L = np.zeros(n); R = np.zeros(n)
beat = 60 / BPM
rng = np.random.default_rng(1)
def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if i >= n or j <= i: return
    s = sig[:j - i] * gain
    L[i:j] += s * np.sqrt(0.5 * (1 - pan)); R[i:j] += s * np.sqrt(0.5 * (1 + pan))
def env(d, a=0.002, k=8.0):
    t = np.arange(int(d * SR)) / SR
    return np.minimum(1, t / a) * np.exp(-k * t), t
def lp(x, a):  # one-pole low-pass
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y
def hp(x, a=0.9): return x - lp(x, 1 - a)

def kick():
    e, t = env(0.35, 0.001, 9); f = 45 + 95 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * e
def clap():
    e, t = env(0.22, 0.001, 18); x = hp(rng.standard_normal(len(t)), .6) * e
    return x * 0.5
def hat():
    e, t = env(0.06, 0.0005, 70); return hp(rng.standard_normal(len(t)), .2) * e * .35
def bass(f, d):
    e, t = env(d, 0.004, 3.5); x = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 6))
    return np.tanh(1.6 * x) * e * .55
def pluck(f, d=0.45):
    e, t = env(d, 0.002, 7); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)) * e
def pad(fs, d):
    t = np.arange(int(d * SR)) / SR; a = np.minimum(1, t / 0.08) * np.exp(-t * 1.2)
    return sum(np.sin(2 * np.pi * f * t + .3 * np.sin(2 * np.pi * 5 * t)) for f in fs) * a / len(fs)
def pop(f0=700, f1=1500):
    e, t = env(0.07, 0.001, 55); f = f0 + (f1 - f0) * np.minimum(1, t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * e
def ding(f=1568):
    e, t = env(1.0, 0.001, 4.5)
    return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6) + .3 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)) * e
def whoosh(d=0.45, up=True):
    m = int(d * SR); x = rng.standard_normal(m); t = np.arange(m) / m
    shape = np.sin(np.pi * t) ** 2
    a = (0.02 + 0.35 * (t if up else 1 - t))
    y = np.empty(m); acc = 0.0
    for i in range(m): acc += a[i] * (x[i] - acc); y[i] = acc
    return y * shape * 1.6
def tick():
    e, t = env(0.03, 0.0003, 120); return np.sin(2 * np.pi * 2400 * t) * e
def vroom(d=1.0):
    t = np.arange(int(d * SR)) / SR; f = 70 + 90 * (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * .4 + np.sin(ph) * .6
    x *= 0.6 + 0.4 * np.sin(2 * np.pi * 28 * t)
    return lp(x, 0.08) * np.sin(np.pi * t / d) ** 1.5 * 1.8
def riser(d):
    m = int(d * SR); t = np.arange(m) / m; x = rng.standard_normal(m)
    y = np.empty(m); acc = 0.0
    for i in range(m): acc += (0.01 + 0.5 * t[i] ** 2) * (x[i] - acc); y[i] = acc
    return y * t ** 2 * 1.2
def impact():
    e, t = env(1.6, 0.001, 2.6)
    return np.sin(2 * np.pi * (38 + 60 * np.exp(-t * 18)) * t) * e * 1.1 + hp(rng.standard_normal(len(t)), .5) * np.exp(-t * 7) * .35

A2, F2, C3, G2 = 110.0, 87.31, 130.81, 98.0
CH = [(A2, [440, 523.25, 659.25]), (F2, [349.23, 440, 523.25]), (C3, [392, 523.25, 659.25]), (G2, [392, 493.88, 587.33])]
DROP = (11.0, 12.0)        # breath for the badge
END_HIT = 20.25
for b in range(int(END_HIT / beat) + 1):
    t = b * beat
    if t >= END_HIT: break
    in_drop = DROP[0] <= t < DROP[1]
    if t >= 0.5 and not in_drop: add(kick(), t, .9)
    if b % 2 == 1 and t >= 2.5 and not in_drop: add(clap(), t, .55)
    if t >= 2.5 and not in_drop:
        add(hat(), t + beat / 2, .8, .3); add(hat(), t, .4, -.3)
    root, notes = CH[(b // 4) % 4]
    if not in_drop and t >= 0.5:
        add(bass(root, beat * .45), t, .7); add(bass(root, beat * .4), t + beat / 2, .45)
    if t >= 2.5 or t < 2.5:
        for k in range(2):
            nt = notes[(b * 2 + k) % 3] * (2 if (b % 8) >= 6 else 1)
            add(pluck(nt), t + k * beat / 2, .16 if not in_drop else .1, -.4 if k else .4)
# sound design on picture events
for k in range(9): add(pop(600 + 60 * k, 1300 + 60 * k), 0.5 + 0.25 * (k - 1) if k else 0.02, .35)
add(whoosh(.5), 2.3, .5); add(impact() * .4, 2.5, .5)
for j in range(11): add(tick(), 2.6 + .03 * j + .3, .18, (j % 3 - 1) * .5)
add(ding(1760), 4.3, .22)
add(whoosh(.45, False), 5.4, .55)
for tt in (6.75, 8.15, 9.5): add(whoosh(.35), tt - .05, .28, .2)
add(whoosh(.4), 10.75, .5); add(ding(1568), 11.15, .28); add(pad([220, 329.6, 440], 1.0), 11.0, .25)
add(impact(), 12.0, .55); add(whoosh(.3), 12.3, .35)
add(pop(500, 1100), 14.6, .4, .3); add(pop(500, 1250), 15.05, .4, .3)
add(whoosh(.35, False), 16.45, .5)
v = vroom(1.0); m = len(v); pan = np.linspace(.9, -.9, m)
i0 = int(16.6 * SR); L[i0:i0 + m] += v * .45 * np.sqrt(.5 * (1 - pan)); R[i0:i0 + m] += v * .45 * np.sqrt(.5 * (1 + pan))
add(pop(400, 900), 18.35, .4)
add(riser(1.0), END_HIT - 1.0, .35)
add(vroom(.45) * .8, 20.15, .35, -.5)
add(impact(), END_HIT, .8)
add(pad([220, 261.6, 329.6, 440], 3.2), END_HIT, .6)
add(pluck(880, 1.2), END_HIT, .3); add(pluck(1318.5, 1.2), END_HIT + .25, .2, .3)
add(ding(2093), 21.0, .18)
# fade tail, gentle limiter
fade = np.ones(n); k0 = int((DUR - 1.2) * SR); fade[k0:] = np.linspace(1, 0, n - k0) ** 2
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L /= mx; R /= mx
L = np.tanh(L * 1.3) / np.tanh(1.3); R = np.tanh(R * 1.3) / np.tanh(1.3)
out = (np.stack([L, R], 1) * 0.89 * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
