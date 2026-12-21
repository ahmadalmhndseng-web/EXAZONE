import numpy as np, wave, sys

SR = 44100
DUR = 26.0
N = int(SR * DUR)
rng = np.random.default_rng(7)  # seeded: deterministic output
out = np.zeros(N)


def add(sig, t):
    i = int(t * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    out[i:j] += sig[: j - i]


def tt(d):
    return np.arange(int(SR * d)) / SR


def kick():
    t = tt(0.35)
    f = 120 * np.exp(-t * 18) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.9


def hat():
    t = tt(0.07)
    n = rng.standard_normal(len(t))
    n = np.diff(n, prepend=0)
    return n * np.exp(-t * 60) * 0.22


def whoosh(d=0.7):
    t = tt(d)
    n = rng.standard_normal(len(t))
    # sweeping low-pass via moving average width shrinking
    env = np.sin(np.pi * t / d) ** 2
    k = (t / d)
    y = np.zeros_like(n)
    acc = 0.0
    for i in range(len(n)):
        a = 0.02 + 0.6 * k[i]
        acc += a * (n[i] - acc)
        y[i] = acc
    return y * env * 1.6


def pop():
    t = tt(0.16)
    f = 900 * np.exp(-t * 25) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22) * 0.5


def hit():
    t = tt(0.9)
    n = rng.standard_normal(len(t)) * np.exp(-t * 6) * 0.35
    s = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 4) * 0.8
    return n + s


def pluck(freq, d=0.4):
    t = tt(d)
    y = (np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * 7)
    return y * 0.16


def pad(freq, d):
    t = tt(d)
    env = np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.5)
    return (np.sin(2 * np.pi * freq * t) + np.sin(2 * np.pi * freq * 1.005 * t)) * env * 0.05


BPM = 120
beat = 60 / BPM
# music bed
for b in range(int(DUR / beat)):
    t = b * beat
    if t >= 3.0:
        add(kick(), t)
        add(hat(), t + beat / 2)
    # minor arpeggio (A minor)
    notes = [220.0, 261.63, 329.63, 392.0]
    add(pluck(notes[b % 4] * (2 if t > 12 else 1)), t)
for k, f in enumerate([110.0, 87.31, 130.81, 98.0, 110.0, 87.31]):
    add(pad(f, 4.4), k * 4.2)

# sound design cues (match scene starts and card entrances)
for t in [3.4, 6.9, 12.4, 17.9, 21.9]:
    add(whoosh(), t)
for t in [0.2, 22.0]:
    add(hit(), t)
for base in (7.5, 13.0):
    for i in range(5):
        add(pop(), base + 0.8 * i)
for t in (18.6, 19.2, 19.8, 20.4, 23.1):
    add(pop(), t)

# fade out, normalise
fade = np.clip((DUR - np.arange(N) / SR) / 1.2, 0, 1)
out *= fade
out /= max(1e-9, np.abs(out).max()) * 1.15
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
