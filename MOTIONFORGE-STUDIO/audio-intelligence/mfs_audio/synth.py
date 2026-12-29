"""Sound effects and music beds made in code, so every sound is free of third-party rights. Mono float32 in, stereo out."""
import itertools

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


# --- sounds for type that stands in the room ("directing": "space") ---------------------------------
# Each is noise or a tone shaped here and then set to a balance of low and high: nine octave bands from 50 Hz up, in dB.

OCTAVES = 50.0 * 2 ** np.arange(9)


def _balance(y, levels):
    """Set the energy of the nine octave bands of a stereo sound, relative to its total."""
    want, pad = np.array(levels, float), np.pad(y, ((SR // 4, SR // 4), (0, 0)))
    fr = np.fft.rfftfreq(len(pad), 1 / SR)
    for _ in range(3):
        F = np.fft.rfft(pad, axis=0)
        e = np.sum(np.abs(F) ** 2, 1)
        have = np.array([e[(fr >= c / 2 ** 0.5) & (fr < c * 2 ** 0.5)].sum() for c in OCTAVES])
        gain = np.clip(want - 10 * np.log10(have / have.sum() + 1e-7), -16, 16)
        pad = np.fft.irfft(F * 10 ** (np.interp(np.log(fr + 20), np.log(OCTAVES), gain) / 20)[:, None], len(pad), axis=0)
    y, k, m = pad[SR // 4:SR // 4 + len(y)], int(0.002 * SR), int(0.02 * SR)
    y[:k] *= np.linspace(0, 1, k)[:, None]
    y[-m:] *= np.linspace(1, 0, m)[:, None]
    return _norm(y, 0.75)


def _bell(t, d, peak, up=2.0, down=2.0):
    return np.where(t < peak, np.clip(t / peak, 0, 1) ** up, np.clip((d - t) / (d - peak), 0, 1) ** down)


def _air(d, peak, f0, f1, f2, seed, q=1.0, up=2.0, down=2.0, pan=(-0.6, 0.6), wide=0.5, low=0.4):
    """Air that rushes past: louder and brighter until it is here, then away."""
    t, k = _t(d), int(peak * SR)
    n = _rng(seed).normal(size=len(t))
    x = np.concatenate([g / np.sqrt((g ** 2).mean() + 1e-9) for g in (_sweep(n[:k], f0, f1, q, 16), _sweep(n[k:], f1, f2, q, 16))])
    x = x + 2 * low * _band(_rng(seed + 90).normal(size=len(t)), 120, 320)
    return _stereo(x * _bell(t, d, peak, up, down), wide, pan)


def _grains(d, times, seed, gains=None):
    """Small dry knocks."""
    x, r, t = np.zeros(int(d * SR)), _rng(seed), _t(0.06)
    for i, a in enumerate(times):
        s = _band(r.normal(size=len(t)), 700, 4000) * np.exp(-t * 120) + 0.35 * np.sin(2 * np.pi * r.uniform(900, 2400) * t) * np.exp(-t * 168)
        j = int(a * SR)
        m = min(len(t), len(x) - j)
        x[j:j + m] += s[:m] * (1 if gains is None else gains[i])
    return x


def _rattle(d, n, peak, seed, air, step=None):
    at = np.arange(n) * (step or d * 0.8 / n) + 0.03
    y, z = _stereo(_grains(d, at, seed, 0.45 + 0.55 * np.exp(-((at - peak) / 0.16) ** 2)), 0.6, (-0.5, 0.5)), _air(d, peak, 300, 1900, 700, seed + 3, 0.9, low=0)
    return y / np.abs(y).max() + air * z / np.abs(z).max()


def _zap(d, f0, f1, fall, decay, seed):
    t = _t(d)
    x = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * fall)) / SR) * np.exp(-t * decay) * np.clip(t / 0.001, 0, 1)
    return _stereo(x + 0.45 * _band(_rng(seed).normal(size=len(t)), 2000, 12000) * np.exp(-t * 160), 0.1)


def fly_through(): return _balance(_air(0.52, 0.23, 260, 2600, 600, 1, 1.1, wide=0.9, low=0.5), (-40, -40, -10, -4, -7, -8, -9, -13, -22))
def swing_in(): return _balance(_air(0.38, 0.2, 300, 1900, 700, 2, pan=(-0.8, 0.8)), (-40, -40, -9, -5, -6, -7, -11, -21, -24))
def snap(): return _balance(_zap(0.15, 3200, 190, 95, 26, 3), (-40, -40, -12, -6, -5, -7, -10, -15, -18))
def tumble(): return _balance(_zap(0.2, 4200, 120, 38, 14, 4), (-40, -34, -10, -3, -6, -8, -20, -22, -15))
def soft_air(): return _balance(_air(0.4, 0.2, 250, 1500, 500, 5), (-40, -39, -13, -5, -5, -8, -11, -17, -26))
def whip_in(): return _balance(_air(0.26, 0.1, 500, 3000, 900, 6, 1, 2, 2.4, (0.8, -0.6), 0.3, 0.3), (-40, -40, -8, -6, -7, -7, -8, -11, -19))
def draw_line(): return _balance(_air(0.35, 0.21, 700, 3200, 1600, 8, 0.7, 1.4, 2, (-0.9, 0.9)), (-40, -40, -13, -5, -5, -7, -14, -11, -15))
def open_beam(): return _balance(_air(0.5, 0.24, 220, 2300, 900, 9, 1.3, 2.6, 1.5, (-0.2, 0.8), 1, 0.5), (-40, -40, -10, -4, -6, -8, -11, -15, -19))
def chain(): return _balance(_rattle(0.42, 9, 0.14, 10, 1.2), (-40, -40, -11, -4, -7, -13, -10, -10, -17))
def light_sweep(): return _balance(_air(0.22, 0.1, 1500, 5200, 3000, 11, 0.6, 1.6, 2, low=0.3), (-40, -40, -22, -11, -4, -5, -12, -10, -14))
def letters(): return _balance(_rattle(0.56, 8, 0.38, 12, 0.55, 0.0667), (-40, -40, -13, -5, -6, -7, -10, -14, -18))


def white_flash(d=0.5, seed=1):
    t, r = _t(d), _rng(seed)
    x = _band(r.normal(size=len(t)), 600, 12000) * _bell(t, d, 0.17, 1.6, 2.2)
    gate = np.repeat(r.random(24) > 0.3, len(t) // 24 + 1)[:len(t)] * 0.75 + 0.25
    dirt = _band(np.repeat(r.normal(size=len(t) // 18 + 1), 18)[:len(t)], 900, 9000)
    y = (x + 0.5 * dirt * _bell(t, d, 0.17, 2, 3)) * gate + 0.5 * _band(r.normal(size=len(t)), 120, 500) * np.exp(-((t - 0.17) / 0.07) ** 2)
    return _balance(_stereo(y, 0.8), (-40, -36, -12, -7, -6, -8, -11, -8, -9))


def mouse():
    x = np.zeros(int(0.17 * SR))
    for a, g, f in ((0, 1, 3900), (0.078, 0.75, 4700)):  # down, up
        t = _t(0.03)
        j = int(a * SR)
        x[j:j + len(t)] += g * (0.5 * np.sin(2 * np.pi * f * t) * np.exp(-t * 420) + _band(_rng(f).normal(size=len(t)), 1500, 14000) * np.exp(-t * 520) + 0.5 * np.sin(2 * np.pi * 620 * t) * np.exp(-t * 260))
    return _balance(_stereo(x), (-34, -27, -15, -8, -8, -11, -14, -3, -14))


def reverse(d=0.72):
    t = _t(d)
    x = _band(_rng(5).normal(size=len(t)), 900, None) * (t / d) ** 3.2 + 0.05 * sum(np.sin(2 * np.pi * f * t + f) for f in (2093, 3136, 4186, 5274, 6272)) * (t / d) ** 2.4
    return _balance(_stereo(x * np.clip((d - t) / 0.018, 0, 1), 0.7), (-40, -38, -14, -5, -11, -14, -9, -7, -7))


def shimmer(d=1.8):
    t, r = _t(d), _rng(21)
    y = _stereo(0.9 * _band(r.normal(size=len(t)), 2500, 15000) * _bell(t, d, 0.2, 2, 5), 0.8) + _stereo(0.5 * _band(r.normal(size=len(t)), 150, 600) * _bell(t, d, 0.12, 2, 8))
    for i, f in enumerate((2093, 2637, 3136, 3951, 4186, 5274, 6272, 7902)):
        a = 0.10 + 0.05 * i
        s = np.sin(2 * np.pi * f * (t + 0.0006 * np.sin(2 * np.pi * (4 + i * 0.6) * t))) * np.exp(-np.clip(t - a, 0, None) * (2.6 + 0.35 * i)) * np.clip((t - a) / 0.02, 0, 1)
        y += (0.42 * s / (1 + 0.25 * i))[:, None] * np.array([1 + (-1) ** i * 0.5, 1 - (-1) ** i * 0.5])
    return _balance(y, (-40, -40, -15, -7, -13, -14, -12, -8, -3))


# --- sounds of the agency style ("directing": "agency") ----------------------------------------------

def boom(d=1.3):
    """The floor drops out under a word: a short knock, then a long low note that sinks."""
    t = _t(d)
    x = np.sin(2 * np.pi * np.cumsum(36 + 70 * np.exp(-t * 22)) / SR) * np.exp(-t * 3.0) * np.clip(t / 0.002, 0, 1)
    return _norm(_stereo(np.tanh(2.0 * x) + 0.18 * _band(_rng(31).normal(size=len(t)), 900, 4500) * np.exp(-t * 90)))


def focus(d=0.34):
    """The lens hunts: breath, and the small click of a ring that stops."""
    y = _air(d, 0.13, 900, 420, 1700, 33, 0.8, 1.6, 2.2, (0.3, -0.3), 0.4, 0.6)
    k = int(0.235 * SR)
    c = click()
    y[k:k + len(c)] += 0.5 * np.abs(y).max() * c[:len(y) - k]
    return _balance(y, (-40, -30, -8, -5, -7, -9, -14, -18, -22))


def paper(d=0.42, seed=35):
    """Paper tears: many tiny fibres, faster and faster."""
    t, r = _t(d), _rng(seed)
    gate = np.repeat(r.random(int(d * 420) + 1) ** 2.2, SR // 420 + 1)[:len(t)]
    x = _band(r.normal(size=len(t)), 700, 9000) * gate * _bell(t, d, 0.12, 0.7, 1.4) + 0.5 * _band(r.normal(size=len(t)), 180, 900) * _bell(t, d, 0.09, 1, 3)
    return _balance(_stereo(x, 0.4, (-0.5, 0.5)), (-40, -34, -15, -9, -6, -5, -6, -10, -16))


def glass(d=0.95, seed=37):
    """Something brittle bursts and its pieces fall."""
    t, r = _t(d), _rng(seed)
    y = _stereo(_band(r.normal(size=len(t)), 1500, 12000) * np.exp(-t * 34), 0.6)
    for i in range(26):
        a, f = 0.012 + 0.55 * r.random() ** 1.8, r.uniform(1900, 7600)
        q = np.clip(t - a, 0, None)
        s = np.sin(2 * np.pi * f * q) * np.exp(-q * r.uniform(18, 46)) * (t > a) * 0.42 * (1 - a)
        p = r.uniform(0.2, 0.8)
        y += s[:, None] * np.array([p, 1 - p])
    return _balance(y, (-40, -36, -18, -13, -9, -6, -5, -7, -12))


def ink(d=0.62):
    """A dark swell that is cut off when the picture is gone."""
    t = _t(d)
    x = _sweep(_rng(39).normal(size=len(t)), 160, 3400, 0.8) * (t / d) ** 2.2 + 0.8 * np.sin(2 * np.pi * np.cumsum(48 + 130 * (t / d) ** 2) / SR) * (t / d) ** 1.6
    return _balance(_stereo(x * np.clip((d - t) / 0.02, 0, 1), 0.6), (-14, -9, -7, -7, -8, -10, -13, -18, -24))


def ball(d=0.26):
    """A rubber ball on a hard floor."""
    t = _t(d)
    x = np.sin(2 * np.pi * np.cumsum(250 + 420 * np.exp(-t * 60)) / SR) * np.exp(-t * 26) + 0.35 * _band(_rng(41).normal(size=len(t)), 1200, 6000) * np.exp(-t * 170)
    return _norm(_stereo(x), 0.75)


def tube(d=0.7):
    """A neon tube starts."""
    t = _t(d)
    on = np.where((t < 0.05) | ((t > 0.11) & (t < 0.16)) | (t > 0.26), 1.0, 0.05)
    hum = sum(np.sin(2 * np.pi * 100 * k * t + k) / k ** 0.7 for k in (1, 2, 3, 5, 7, 9))
    x = hum * on * np.exp(-t * 2.4) + 1.2 * _band(_rng(43).normal(size=len(t)), 3000, 9000) * sum(np.exp(-((t - a) / 0.006) ** 2) for a in (0.004, 0.11, 0.26))
    return _balance(_stereo(x * np.clip((d - t) / 0.1, 0, 1), 0.3), (-30, -12, -8, -8, -9, -10, -9, -12, -18))


# --- sounds of the halftone and the magazine style ----------------------------------------------------------------------

def data(d=0.46, seed=41):
    """Squares that flicker: a dry comb of very short, very high ticks."""
    t, r = _t(d), _rng(seed)
    y = np.zeros(len(t))
    for i in range(21):
        a, n = int((0.02 * i + r.uniform(0, 0.006)) * SR), int(0.007 * SR)
        f, q = r.uniform(5200, 12500), np.arange(n) / SR
        y[a:a + n] += np.sin(2 * np.pi * f * q) * np.exp(-q * 620) * r.uniform(0.35, 1) * np.sin(np.pi * min(1, (i + 2) / 22)) ** 0.5
    return _norm(_stereo(y + 0.25 * _band(r.normal(size=len(t)), 6000, 14000) * (np.abs(y) > 0.05), 0.4, (-0.45, 0.45)), 0.7)


def ping(d=0.75):
    """Two clear notes, the second a fourth higher."""
    t = _t(d)
    note = lambda f, a: np.where(t >= a, (np.sin(2 * np.pi * f * (t - a)) + 0.32 * np.sin(2 * np.pi * 2.01 * f * (t - a)) + 0.10 * np.sin(2 * np.pi * 3.98 * f * (t - a))) * np.exp(-np.clip(t - a, 0, 9) * 8.5) * np.clip((t - a) / 0.004, 0, 1), 0)
    return _norm(_stereo(note(1318.5, 0) + 0.85 * note(1760.0, 0.085), 0.5, (0.25, -0.25)), 0.7)


def tv_off(d=0.62):
    """An old television goes off: a tone falls out of the ear's reach, a crackle, and the glass is dark."""
    t = _t(d)
    f = 250 + 1080 * np.exp(-t * 16)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13) + 0.6 * np.sin(2 * np.pi * 58 * t) * np.exp(-t * 11)
    x += 0.35 * _band(_rng(51).normal(size=len(t)), 2500, 9000) * np.exp(-((t - 0.02) / 0.018) ** 2)
    return _norm(_stereo(x * np.clip(t / 0.003, 0, 1), 0.2), 0.8)


def heartbeat(d=0.75):
    """Two soft, deep strokes."""
    t = _t(d)
    hit = lambda a, g: np.where(t >= a, np.sin(2 * np.pi * (56 * (t - a) + 1.1 * (1 - np.exp(-np.clip(t - a, 0, 9) * 40)))) * np.exp(-np.clip(t - a, 0, 9) * 17) * np.clip((t - a) / 0.006, 0, 1), 0) * g
    x = hit(0.02, 0.85) + hit(0.29, 1.0)
    return _norm(_stereo(np.tanh(1.8 * x) + 0.10 * _band(x, 90, 400)), 0.85)


def clack(d=0.22):
    """The two sticks of a clapper."""
    t, r = _t(d), _rng(53)
    x = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, g, q in ((920, 1, 60), (1480, .8, 75), (2370, .55, 95), (410, .6, 45)))
    x += 0.9 * _band(r.normal(size=len(t)), 1500, 8000) * np.exp(-t * 190)
    return _norm(_stereo(x * np.clip(t / 0.0008, 0, 1), 0.25), 0.85)


MAGAZINE = (tv_off, heartbeat, clack)
HALFTONE = (data, ping)
AGENCY = (boom, focus, paper, glass, ink, ball, tube)
SPACE = (fly_through, swing_in, snap, tumble, soft_air, whip_in, draw_line, open_beam, chain, light_sweep, letters, white_flash, mouse, reverse, shimmer)
SFX = {f.__name__: f for f in (whoosh, swish, impact, pop, click, ding, riser, glitch, tick, sub, *SPACE, *AGENCY, *HALFTONE, *MAGAZINE)}
# Where in the sound the ear hears the event, in seconds. The mixer puts this point on the visual event.
PEAK = {"whoosh": 0.24, "swish": 0.14, "riser": 1.38, "fly_through": 0.23, "swing_in": 0.2, "soft_air": 0.2, "whip_in": 0.1, "draw_line": 0.1, "open_beam": 0.12,
        "light_sweep": 0.1, "white_flash": 0.18, "reverse": 0.7, "shimmer": 0.1, "focus": 0.13, "paper": 0.1, "ink": 0.6}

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
    "trap": (137.14, (0, 8, 10, 7), True, 1.0, 0.5),
    "agency": (91, (0, 8, 5, 7), True, 0.6, 0.4),
}


def trap(duration, cuts=None, stops=(), seed=7):
    """A dark beat for a film of five scenes: few deep hits and bells until the first cut, then the full beat; every cut has its bass."""
    B, n, r = 60 / MOODS["trap"][0], int(duration * SR), _rng(seed)
    c = [0.0, *(cuts or [round(duration * k / B) * B for k in (.44, .555, .706, .839)])]
    out, A0, last = np.zeros((n + 4 * SR, 2)), c[1], c[4]
    of = lambda i, k: c[i] + k * ((c[i + 1] if i < 4 else duration) - c[i])  # a moment inside scene i

    def add(t, x, g=1., pan=0.):
        i, x = int(max(t, 0) * SR), np.stack([x * min(1, 1 - pan), x * min(1, 1 + pan)], 1) if x.ndim == 1 else x
        if i < len(out):
            out[i:i + len(x)] += g * x[:len(out) - i]

    def bass(t, f, d, g, slide=None):
        q = _t(d)
        fr = f * (1 + 2.2 * np.exp(-q * 45)) + (0 if slide is None else (slide - f) * np.clip((q - d * .45) / (d * .3), 0, 1))
        add(t, _band(np.tanh(2.4 * np.sin(2 * np.pi * np.cumsum(fr) / SR)) * np.clip(q / .003, 0, 1) * np.exp(-q * 1.1) * np.clip((d - q) / .06, 0, 1), None, 1500), g)
        q = _t(.02)
        add(t, _band(r.normal(size=len(q)), 1500, None) * np.exp(-q * 260), g * .22)

    def clap(t, g=.3):
        q = _t(.28)
        add(t, _band(r.normal(size=len(q)), 900, 6500) * (np.exp(-q * 22) + .8 * np.exp(-((q - .012) / .003) ** 2)), g)

    def hat(t, g=.09, d=.05, pan=.2):
        q = _t(d)
        add(t, _band(r.normal(size=len(q)), 7500, None) * np.exp(-q * 4 / d), g, pan)

    def bell(t, f, g=.08, pan=0.):
        q = _t(1.1)
        x = sum(a * np.sin(2 * np.pi * f * m * q + .6 * np.sin(2 * np.pi * f * 1.41 * q) * np.exp(-q * 9)) * np.exp(-q * d) for m, a, d in ((1, 1, 4.5), (2.01, .4, 7), (3.02, .18, 11)))
        add(t, x * np.clip(q / .002, 0, 1), g, pan)
        add(t + .33, _band(x, None, 2200), g * .33, -pan)
    roots, first = (55., 43.65, 49., 41.2), -int(np.ceil(A0 / (4 * B)))
    for k in range(first, int((last - A0) / (4 * B)) + 1):  # the bed
        f, q, t = roots[k % 4] * 2, _t(4 * B + .5), A0 + k * 4 * B
        e = np.clip(q / .3, 0, 1) * np.clip((len(q) / SR - q) / .5, 0, 1)
        x = sum(np.sin(2 * np.pi * f * m * (1 + dt) * q + m) / m ** 1.4 for m in (1, 1.5, 2, 2.378 if k % 4 == 0 else 2.52, 3, 4) for dt in (-.002, .0015))
        add(t, _band((x * e)[max(0, -int(t * SR)):], None, 1500 if k < 0 else 1100), .055 if k < 0 else .026)
    tune = (0, None, 3, 7, None, 8, 7, 3, 0, None, 3, 10, None, 8, 7, 5)
    for k in range(-int(2 * A0 / B), int(2 * (last - A0) / B)):
        if (note := tune[k % 16]) is not None:
            bell(A0 + k * B / 2, 440 * 2 ** (note / 12), .15 if k < -1 else .08, .35 if k % 2 else -.35)
    bass(.06, 55, .8, .40)  # before the first cut
    for t, f in zip([1.01, *list(stops)[2::2]], itertools.cycle((55, 43.65, 49))):
        bass(t, f, .8, .52)
        clap(t, .10)
    for k in range(-int(A0 / B), -1):
        t = A0 + k * B
        if k % 2:
            clap(t, .08)
        hat(t + B / 2, .06)
        if 1. < t < A0 - 1.1:
            q = _t(.22)
            add(t, np.sin(2 * np.pi * (48 * q + 1.6 * (1 - np.exp(-q * 40)))) * np.exp(-q * 14), .30)
    q = _t(min(1.0, A0))
    x = _band(r.normal(size=len(q)), 2500, None) * .5 + .11 * np.sin(np.pi * np.cumsum(300 * 30 ** q) / SR)
    add(A0 - q[-1] - .06, x * (q / q[-1]) ** 2.6, .32)
    for i, k, f, d, g, s in ((1, 0, 55, .85, .66, None), (1, .5, 55, .40, .5, None), (1, .75, 43.65, .40, .5, None), (2, 0, 49, 1.0, .66, None), (2, .455, 49, .45, .5, 41.2), (2, .66, 41.2, .75, .5, 55),
                             (3, 0, 55, .50, .66, None), (3, .26, 43.65, .65, .5, None), (3, .61, 49, .70, .5, 41.2), (4, 0, 55, 2.2, .66, None)):
        bass(of(i, k), f, d, g, s)
    for i, k in ((1, .5), (2, .27), (2, .766), (3, .26), (3, .78)):
        clap(of(i, k), .30)
    for k in range(int((last - .1 - A0) / (B / 4))):
        t = A0 + k * B / 4
        if not (of(2, .77) < t < of(2, .89) or c[2] - .16 < t < c[2] or last - .25 < t):
            hat(t, (.11 if k % 4 == 0 else .065) * (1 if k % 2 == 0 else .7), .045, .25 if k % 2 else -.2)
            if k % 16 in (6, 7, 14):
                hat(t + B / 12, .05, .03)
                hat(t + B / 6, .055, .03)
    for d, f, g, p in ((0, 440, .16, 0), (.22, 659.3, .12, .3), (.44, 880, .12, -.3)):
        bell(last + d, f, g, p)
    q = _t(2.5)
    add(last, _band(sum(np.sin(2 * np.pi * f * m * q) / m for f in (110, 164.8, 220, 277.2) for m in (1, 2, 3)), None, 1300) * np.clip(q / .02, 0, 1) * np.exp(-q * .9), .035)
    out, k = out[:n], min(n, int(.7 * SR))
    out[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None]
    return _norm(np.tanh(1.1 * out), 0.8), np.arange(A0 % B, duration, B)


def music(mood, duration, bpm=None, seed=11, drop=None, gaps=(), cuts=None, stops=()):
    """A loop-free bed. Returns (stereo float32, beat times).

    drop: second at which kick and bass come in, always at the start of a bar; before it only chords and melody play.
    gaps: moments at which the drums and bass leave out one beat.
    cuts, stops: for "trap", the four seconds at which the film's scenes change and those at which its camera arrives.
    """
    if mood == "trap":
        return trap(duration, cuts, stops)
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
