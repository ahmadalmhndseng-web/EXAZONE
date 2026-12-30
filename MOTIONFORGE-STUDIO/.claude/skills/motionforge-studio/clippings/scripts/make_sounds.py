"""Draws the style's own sounds as waves and saves them in sounds/, so nothing has to be licensed or downloaded.

  python make_sounds.py [folder]

Each sound has its loudest moment at a fixed time (PEAK in engine/lib.js); S(...) in reel.js lines that moment up with the picture.
"""
import sys, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
R = 48000; rng = np.random.default_rng(12)
T = lambda d: np.arange(int(d * R)) / R
bp = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], 'band', fs=R, output='sos'), x)
lp = lambda x, a, o=2: sosfilt(butter(o, a, 'low', fs=R, output='sos'), x)
N = lambda x: rng.standard_normal(len(x))
sweep = lambda x, f0, f1, d: np.sin(2 * np.pi * (f1 * x + (f0 - f1) * d * (1 - np.exp(-x / d))))      # tone that falls from f0 to f1
def clack(x, at, body, bright, fall):                                                               # one small mechanical part hitting another
    u = x - at; e = np.where(u >= 0, np.exp(-np.clip(u, 0, 9) * fall), 0) * np.clip(u / .0006, 0, 1); q = np.zeros(len(x))
    for f, a, k in ((body, 1, 1), (body * 1.62, .6, 1.3), (body * 2.71, .4, 1.7), (bright, .22, 2.4)): q += a * np.sin(2 * np.pi * f * u + f) * np.where(u >= 0, np.exp(-np.clip(u, 0, 9) * fall * k), 0)
    return .55 * q * np.clip(u / .0006, 0, 1) + bp(N(x), 900, 7500) * e * .8
def air(x, peak, a, b, up, down):                                                                   # moving air: noise whose colour rises and falls
    e = np.where(x < peak, np.clip(x / peak, 0, 1) ** up, np.exp(-np.clip(x - peak, 0, 9) * down)); m = e ** .7
    n = N(x); return e * (bp(n, a, a * 3) * (1 - m) + bp(n, b, b * 3) * m)
def room(y, d=.11, g=.16):                                                                          # a very small room around it
    n = int(d * R); h = rng.standard_normal(n) * np.exp(-np.arange(n) / n * 5.5); h /= np.sqrt((h ** 2).sum()); return y + g * np.convolve(y, h)[:len(y)]
def camera(): x = T(.36); return room(.5 * clack(x, .115, 1250, 6100, 170) + .25 * air(x, .15, 2500, 4500, 3, 60) + clack(x, .189, 980, 5600, 105) + .4 * bp(N(x), 5000, 14000) * np.where(x > .189, np.exp(-np.clip(x - .189, 0, 9) * 60), 0) + .35 * clack(x, .235, 1500, 6800, 170))
def snap(): x = T(.28); return room(clack(x, .054, 1500, 5600, 120) + .25 * clack(x, .020, 1150, 5200, 260))
def toggle(): x = T(.18); return room(.35 * clack(x, .018, 900, 4100, 230) + clack(x, .053, 540, 3600, 160), g=.10)
def swish(): x = T(.27); return air(x, .085, 260, 620, 2.2, 22) + .25 * air(x, .085, 1200, 2600, 3, 40)
def deep(): x = T(.60); return air(x, .15, 130, 420, 2, 9) + .35 * lp(N(x), 160) * np.exp(-((x - .15) / .10) ** 2)
def suck(): x = T(.52); return air(x, .40, 90, 330, 3, 60) + .22 * air(x, .40, 600, 1500, 5, 80)
def thump(): x = T(.32); return sweep(x, 150, 52, .035) * np.exp(-x * 15) * np.clip(x / .003, 0, 1) + .10 * bp(N(x), 200, 1400) * np.exp(-x * 90)
def pop(): x = T(.13); return np.sin(2 * np.pi * (330 * x + 28 * (1 - np.exp(-x * 60)))) * np.exp(-x * 42) * np.clip(x / .002, 0, 1)
def whoosh(): x = T(.5); e = np.sin(np.pi * x / .5) ** 2.2; n = N(x); m = x / .5; return e * (bp(n, 250, 900) * (1 - m) + bp(n, 700, 2600) * m * .8)
def click(): x = T(.09); return np.sin(2 * np.pi * 150 * x) * np.exp(-x * 55) + .35 * bp(N(x), 1200, 4200) * np.exp(-x * 260)
def tick(): x = T(.04); return bp(N(x), 2200, 5200) * np.exp(-x * 190)
def key(): x = T(.06); return bp(N(x), 1000, 3600) * np.exp(-x * 120) + .3 * np.sin(2 * np.pi * 225 * x) * np.exp(-x * 90)
if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sounds'); os.makedirs(o, exist_ok=True)
    for f in (camera, snap, toggle, swish, deep, suck, thump, pop, whoosh, click, tick, key):
        y = f(); y = y / np.abs(y).max() * .9; n = min(400, len(y) // 5); y[-n:] *= np.linspace(1, 0, n)
        s = np.sqrt(np.convolve(y ** 2, np.ones(240) / 240, 'same')); wavfile.write(os.path.join(o, f.__name__ + '.wav'), R, (np.stack([y, y], 1) * 32767).astype('i2')); print(f'{f.__name__:8s} {len(y) / R:.2f} s, loudest at {np.argmax(s) / R:.3f} s')
