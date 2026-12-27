"""Sound effects and music beds made in code, so every sound is free of third-party rights. Mono float32 in, stereo out."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _t(d): return np.arange(int(d * SR)) / SR
def _rng(seed): return np.random.default_rng(seed)


def _band(x, lo, hi, order=2):
    if lo and hi:
        sos = butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo:
        sos = butter(order, lo, "highpass", fs=SR, output="sos")
    else:
        sos = butter(order, hi, "lowpass", fs=SR, output="sos")
    return sosfilt(sos, x)


def _sweep(x, f0, f1, q=0.6, steps=24):
    """Noise through a moving band-pass: overlapping windows, each with its own filter."""
    n, out = len(x), np.zeros(len(x))
    hop = max(1, n // steps)
    for i in range(steps + 1):
        a, b = max(0, (i - 1) * hop), min(n, (i + 1) * hop)
        if a >= b:
            continue
        f = f0 * (f1 / f0) ** (i / steps)
        seg = _band(x[a:b], f * (1 - q / 2), min(f * (1 + q / 2), SR * 0.45))
        c = i * hop
        out[a:b] += seg * np.clip(1 - np.abs(np.arange(a, b) - c) / hop, 0, 1)
    return out


def _stereo(x, width=0.0, pan=(0.0, 0.0)):
    n = len(x)
    p = np.linspace(pan[0], pan[1], n)
    d = int(width * 0.012 * SR)
    r = np.concatenate([np.zeros(d), x])[:n]
    out = np.stack([x * np.sqrt((1 - p) / 2), r * np.sqrt((1 + p) / 2)], 1) * np.sqrt(2)
    k = min(n, int(0.008 * SR))
    out[-k:] *= np.linspace(1, 0, k)[:, None]  # the delayed side would otherwise be cut off mid-sound
    return out


def _norm(x, peak=0.85):
    return (x * peak / max(1e-9, np.abs(x).max())).astype(np.float32)


def whoosh(d=0.55, seed=1):
    t = _t(d)
    env = np.sin(np.pi * np.clip(t / d, 0, 1) ** 0.75) ** 2
    return _norm(_stereo(_sweep(_rng(seed).normal(size=len(t)), 350, 5200) * env, 0.5, (-0.7, 0.7)))


def swish(d=0.28, seed=2):
    t = _t(d)
    return _norm(_stereo(_sweep(_rng(seed).normal(size=len(t)), 1800, 8000) * np.sin(np.pi * t / d) ** 2, 0.3, (0.5, -0.5)), 0.7)


def impact(d=1.1, seed=3):
    t = _t(d)
    f = 46 + 90 * np.exp(-t * 26)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.2)
    x += 0.5 * _band(_rng(seed).normal(size=len(t)), None, 2600) * np.exp(-t * 30)
    return _norm(_stereo(np.tanh(1.8 * x)))


def pop(d=0.12, seed=4):
    t = _t(d)
    return _norm(_stereo(np.sin(2 * np.pi * np.cumsum(420 + 700 * np.exp(-t * 60)) / SR) * np.exp(-t * 42) * np.clip(t / 0.002, 0, 1)), 0.7)


def click(d=0.05, seed=5):
    t = _t(d)
    return _norm(_stereo(_band(_rng(seed).normal(size=len(t)), 1800, 9000) * np.exp(-t * 190)), 0.6)


def ding(d=1.2, seed=6):
    t = _t(d)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((1318.5, 1, 4), (2637, .45, 6), (3951, .2, 9)))
    return _norm(_stereo(x * np.clip(t / 0.003, 0, 1), 0.4), 0.6)


def riser(d=1.4, seed=7):
    t = _t(d)
    x = _sweep(_rng(seed).normal(size=len(t)), 300, 7000) * (t / d) ** 2.2
    x += 0.25 * np.sin(2 * np.pi * np.cumsum(180 + 620 * (t / d) ** 2) / SR) * (t / d) ** 2
    return _norm(_stereo(x * np.clip((d - t) / 0.02, 0, 1), 0.6))


def glitch(d=0.32, seed=8):
    r, t = _rng(seed), _t(d)
    x = np.repeat(r.normal(size=len(t) // 40 + 1), 40)[:len(t)]
    gate = np.repeat(r.random(16) > 0.4, len(t) // 16 + 1)[:len(t)]
    return _norm(_stereo(_band(x, 400, 9000) * gate * np.exp(-t * 5), 0.6), 0.6)


def tick(d=0.045, seed=9):
    t = _t(d)
    x = np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 260) + 0.5 * _band(_rng(seed).normal(size=len(t)), 2500, 11000) * np.exp(-t * 420)
    return _norm(_stereo(x), 0.5)


def sub(d=1.6):
    """A deep hit that is felt more than heard."""
    t = _t(d)
    x = np.sin(2 * np.pi * np.cumsum(41 + 34 * np.exp(-t * 14)) / SR) * np.exp(-t * 2.6) * np.clip(t / 0.004, 0, 1)
    return _norm(_stereo(np.tanh(1.5 * x)))


SFX = {f.__name__: f for f in (whoosh, swish, impact, pop, click, ding, riser, glitch, tick, sub)}
# Where in the sound the ear hears the event, in seconds. The mixer puts this point on the visual event.
PEAK = {"whoosh": 0.24, "swish": 0.14, "riser": 1.38}

MOODS = {  # bpm, chord roots (semitones from A2), minor?, drums, brightness
    "energetic": (124, (0, 8, 3, 10), True, 1.0, 1.0),
    "corporate": (108, (0, 7, 9, 5), False, 0.6, 0.8),
    "cinematic": (80, (0, 8, 3, 7), True, 0.35, 0.45),
    "luxury": (92, (0, 5, 8, 7), True, 0.45, 0.5),
    "chill": (88, (0, 9, 5, 7), False, 0.5, 0.6),
    "tech": (128, (0, 0, 8, 10), True, 1.0, 1.0),
    "house": (122, (0, 3, 8, 10), True, 1.0, 0.7),
    "bounce": (90, (0, 7, 9, 5), False, 0.95, 0.95),
    "drive": (128, (0, 9, 5, 7), False, 0.85, 0.9),
}


def music(mood, duration, bpm=None, seed=11, drop=None, gaps=()):
    """A loop-free bed. Returns (stereo float32, beat times).

    drop: second at which kick and bass come in, always at the start of a bar; before it only chords and melody play.
    gaps: moments at which the drums and bass leave out one beat.
    """
    if drop:
        bar = 240 / (bpm or MOODS[mood][0])
        early = -drop % bar
        x, b = _music(mood, duration + early, bpm, seed, drop + early, [g + early for g in gaps])
        i = int(early * SR)
        x = x[i:i + int(duration * SR)].copy()
        k = min(len(x), int(0.02 * SR))
        x[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
        return x, b[b >= early] - early
    return _music(mood, duration, bpm, seed, 0.0, gaps)


def _music(mood, duration, bpm, seed, drop, gaps):
    base, roots, minor, drums, bright = MOODS[mood]
    bpm = bpm or base
    beat = 60 / bpm
    n = int(duration * SR)
    out = np.zeros((n + 2 * SR, 2))
    r = _rng(seed)

    def add(at, x, g, rhythm=False):
        if rhythm and (at < drop - 0.01 or any(a - 0.01 <= at < a + beat - 0.01 for a in quiet)):
            return
        i = int(at * SR)
        if i < n:
            x = x if x.ndim == 2 else np.stack([x, x], 1)
            m = min(len(x), len(out) - i)
            out[i:i + m] += g * x[:m]
    t = _t(0.35)
    kick = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 38)) / SR) * np.exp(-t * 11)
    t = _t(0.06)
    hat = _band(r.normal(size=len(t)), 7000, None) * np.exp(-t * 75)
    t = _t(0.2)
    clap = _band(r.normal(size=len(t)), 900, 5000) * np.exp(-t * 24)
    beats = np.arange(0, duration, beat)
    bar = 4 * beat
    quiet = [round(g / beat) * beat for g in gaps]
    third = 3 if minor else 4
    tp = _t(bar + 0.6)
    for b in range(int(np.ceil(duration / bar))):
        root = 110 * 2 ** (roots[b % 4] / 12)
        env = np.clip(tp / 0.25, 0, 1) * np.clip((bar + 0.6 - tp) / 0.6, 0, 1)
        pad = np.zeros((len(tp), 2))
        for semi in (0, third, 7, 12):
            f = root * 2 ** (semi / 12)
            for h in range(1, 6):
                a = bright ** h / h
                pad[:, 0] += a * np.sin(2 * np.pi * f * h * 1.0015 * tp + h)
                pad[:, 1] += a * np.sin(2 * np.pi * f * h * 0.9985 * tp + 2 * h)
        add(b * bar, pad * env[:, None], 0.045)
        for k in range(8):
            d = _t(beat * 0.48)
            add(b * bar + k * beat / 2, np.sin(2 * np.pi * root / 2 * d) * np.exp(-d * 5) * np.clip(d / 0.004, 0, 1), 0.20, True)
        for k, long in ((0, 1.4), (1.5, 0.9), (2.5, 1.4)) if mood == "bounce" else ():  # a round, long bass that bounces off the beat
            d = _t(beat * long)
            f = root / 2 * (1 + 0.5 * np.exp(-d * 30))
            add(b * bar + k * beat, np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.clip(d / 0.006, 0, 1) * np.clip((beat * long - d) / 0.08, 0, 1), 0.34, True)
        arp = (0, 7, 12, 12 + third, 19, 12, 7, 12)
        for k in range(8):
            d = _t(beat * 0.9)
            add(b * bar + k * beat / 2, np.sin(2 * np.pi * root * 2 * 2 ** (arp[k] / 12) * d) * np.exp(-d * 7) * np.clip(d / 0.003, 0, 1), (0.24 if mood == "bounce" and b * bar + k * beat / 2 < drop - 0.01 else 0.07) * bright)
    for i, bt in enumerate(beats):
        if drums >= 0.6 or i % 2 == 0:
            add(bt, kick, 0.55 * max(drums, 0.4), True)
        if i % 2 and drums >= 0.45:
            add(bt, clap, 0.22 * drums, True)
        add(bt + beat / 2, hat, 0.12 * drums, True)
        if mood == "bounce" and bt < drop - 0.01 and i % 2:
            add(bt, clap, 0.14)  # fingers snap while the drums wait
    out = out[:n]
    fade = np.clip(np.arange(n) / (0.02 * SR), 0, 1)
    return _norm(np.tanh(1.2 * out * fade[:, None]), 0.8), beats
