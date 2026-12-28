"""Code-synthesized sound effects for short-form video: every sound is a function of time, no samples.

Every sound is synthesized with numpy and scipy (no external samples) and ready to drop into any video project.

Tuned for short-form edits: bright, short, punchy transients.
Every file is high-passed at 400 Hz (except the stone sounds, which keep their weight) and stays under -1 dBTP. 48 kHz mono WAV.

    python make_sfx.py            # all sounds + audition.wav + spectrogram.png
    python make_sfx.py pop ding   # just these
"""
import subprocess, sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

SR = 48000
OUT = Path(__file__).resolve().parent
rng = np.random.default_rng(7)


def t(secs):
    return np.arange(int(secs * SR)) / SR


def env(n, attack=0.002, decay=0.1, curve=1.0):
    """Fast attack, exponential decay; decay is the time to fall about 60 dB."""
    x = np.arange(n) / SR
    a = np.clip(x / max(attack, 1e-4), 0, 1)
    return a * np.exp(-6.9 * np.maximum(x - attack, 0) / decay) ** curve


def band(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def hp(x, f=400, order=4):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def sweep(f0, f1, secs, shape="exp"):
    """Sine whose pitch glides f0 -> f1."""
    x = t(secs)
    f = f0 * (f1 / f0) ** (x / secs) if shape == "exp" else f0 + (f1 - f0) * x / secs
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def bell(freq, secs, decay, partials=((1, 1), (2.76, 0.5), (5.4, 0.25), (8.93, 0.12))):
    """Glassy bell: inharmonic partials, higher ones die faster."""
    x, out = t(secs), np.zeros(int(secs * SR))
    for ratio, amp in partials:
        out += amp * np.sin(2 * np.pi * freq * ratio * x) * env(len(x), 0.001, decay / ratio ** 0.5)
    return out


def place(*parts):
    """[(start_seconds, signal), ...] -> one signal."""
    n = max(int(s * SR) + len(p) for s, p in parts)
    out = np.zeros(n)
    for s, p in parts:
        i = int(s * SR)
        out[i:i + len(p)] += p
    return out


def mix(*xs):
    """Sum signals of different lengths, all starting at 0."""
    return place(*[(0, x) for x in xs])


def noise(secs):
    return rng.standard_normal(int(secs * SR))


# ---- the sounds -------------------------------------------------------------------------------

def tick():  # glassy UI tick for a card or label change
    n = noise(0.04)
    return mix(band(n, 4000, 11000) * env(len(n), 0.0005, 0.018), 0.5 * bell(5200, 0.06, 0.03))


def pop():  # bubble pop for a sticker or polaroid landing
    s = sweep(700, 1900, 0.07)
    return mix(s * env(len(s), 0.001, 0.06), 0.3 * band(noise(0.07), 3000, 9000) * env(int(0.07 * SR), 0.0005, 0.01))


def ding():  # one clean notification note
    return bell(1760, 1.0, 0.7)


def chime_up():  # two-note "new message" chime
    return place((0, bell(1319, 0.7, 0.45)), (0.09, bell(1976, 0.9, 0.6)))


def success():  # three-note sparkly arpeggio for the payoff
    notes = [1568, 1976, 2637]
    return place(*[(i * 0.075, bell(f, 0.9, 0.55) * (0.8 + 0.1 * i)) for i, f in enumerate(notes)],
                 (0.25, 0.25 * sparkle_grains(0.6, 12)))


def sparkle_grains(secs, count):
    parts = []
    for _ in range(count):
        f = rng.uniform(3500, 8000)
        parts.append((rng.uniform(0, secs * 0.7), bell(f, 0.25, rng.uniform(0.08, 0.2)) * rng.uniform(0.3, 1)))
    return place(*parts)


def sparkle():  # twinkle over a reveal
    s = sparkle_grains(0.8, 22)
    return s * np.linspace(1, 0.4, len(s))


def whoosh():  # airy swish for a cut or a panel sliding in
    secs = 0.45
    n, x = noise(secs), t(secs)
    out = np.zeros_like(n)
    # move a narrow band from 1.5 kHz up to 7 kHz and back down a bit, in short blocks
    block = 256
    centre = 1500 * (7000 / 1500) ** np.sin(np.pi * x / secs * 0.6) ** 1.5
    for i in range(0, len(n), block):
        c = centre[i]
        out[i:i + block] = band(n[max(0, i - 2048):i + block], c * 0.7, min(c * 1.4, 20000), 2)[-len(n[i:i + block]):]
    shape = np.sin(np.pi * x / secs) ** 2
    return out * shape


def swipe():  # short quick swipe, half a whoosh
    w = whoosh()
    w = w[int(0.12 * SR):int(0.36 * SR)]
    return w * np.hanning(len(w))


def riser():  # 1.2 s shimmer rising into a chime, for a section cut
    secs = 1.2
    x = t(secs)
    ramp = (x / secs) ** 2
    n = band(noise(secs), 2500, 12000) * ramp * 0.6
    tone = sweep(600, 2400, secs) * ramp * 0.35 + sweep(900, 3600, secs) * ramp * 0.2
    return place((0, n + tone), (secs - 0.02, bell(2637, 0.8, 0.55)), (secs, 0.4 * sparkle_grains(0.5, 8)))


def glass_tap():  # Tap Mode: finger on the glass panel
    return mix(bell(3100, 0.18, 0.06, ((1, 1), (2.3, 0.4), (3.9, 0.2))), 0.4 * band(noise(0.01), 2000, 9000))


def paper_flick():  # Paper Notes: a torn-paper label snapping in
    secs = 0.12
    n = noise(secs)
    crackle = (rng.random(len(n)) > 0.985) * rng.standard_normal(len(n)) * 3
    return band(n + crackle, 1500, 9000) * env(len(n), 0.001, 0.08)


def paper_slide():  # a paper card sliding across the desk
    secs = 0.35
    n = noise(secs) + (rng.random(int(secs * SR)) > 0.99) * 2.0
    x = t(secs)
    return band(n, 1800, 8000) * np.sin(np.pi * x / secs) ** 1.5 * 0.6


def tape_rip():  # tape pulled off a receipt
    secs = 0.28
    n = noise(secs)
    grain = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(90, 260, len(n))) / SR))
    return band(n, 1200, 10000) * grain * env(len(n), 0.01, 0.3)


def marker():  # marker scribble under a word
    secs = 0.5
    x = t(secs)
    strokes = np.abs(np.sin(2 * np.pi * 7 * x)) ** 0.6  # seven back-and-forth strokes a second
    squeak = sweep(2400, 2900, secs, "lin") * 0.15 * strokes
    return (band(noise(secs), 2500, 7000) * strokes + squeak) * np.sin(np.pi * x / secs) ** 0.5


def shutter():  # phone camera shutter: two snaps
    def snap():
        n = noise(0.03)
        return band(n, 2000, 10000) * env(len(n), 0.0005, 0.02)
    return place((0, snap()), (0.055, 0.8 * snap()))


def typing():  # a burst of laptop keys
    parts, at = [], 0.0
    for _ in range(9):
        k = band(noise(0.03), 2500, 9000) * env(int(0.03 * SR), 0.0005, 0.015) * rng.uniform(0.5, 1)
        parts.append((at, k))
        at += rng.uniform(0.06, 0.12)
    return place(*parts)


def count_ticks():  # fast ticks for a number counting up (1 s)
    return place(*[(i * 1 / 22, tick() * (0.6 + 0.4 * i / 22)) for i in range(22)])


def nope():  # wrong / myth: two bright descending notes, not a low buzz
    return place((0, bell(1568, 0.4, 0.22)), (0.12, bell(1175, 0.5, 0.3)))


def glitch():  # digital stutter for a jump cut
    parts = []
    for i in range(6):
        f = rng.choice([2200, 3300, 4400, 5500])
        s = np.sign(np.sin(2 * np.pi * f * t(0.025))) * 0.3
        parts.append((i * 0.035, s * np.hanning(len(s))))
    return mix(place(*parts), 0.3 * band(noise(0.2), 3000, 12000) * env(int(0.2 * SR), 0.001, 0.2))


# ---- editor staples: the whooshes, fades and hits every reel editor reaches for -----------------

def svf_band(x, fc, damp):
    """Band-pass with a cutoff that moves every sample (Chamberlin state-variable filter)."""
    fc = np.minimum(np.broadcast_to(fc, x.shape), 7500)
    f = 2 * np.sin(np.pi * fc / SR)
    low = bp = 0.0
    out = np.empty_like(x)
    for i in range(len(x)):
        low += f[i] * bp
        high = x[i] - low - damp * bp
        bp += f[i] * high
        out[i] = bp
    return out


def swell(secs, peak_at, tail=0.25, build=2.5):
    """0..1 envelope: builds to peak_at (fraction of secs), then dies away over tail (fraction)."""
    u = t(secs) / secs
    return np.where(u < peak_at, (u / peak_at) ** build, np.exp(-5 * (u - peak_at) / tail))


def air(secs, peak_at, f_lo, f_hi, damp=0.5, tail=0.25, build=2.5):
    """One pass of air: the filter opens as it gets close (brighter at the peak), like a real fly-by."""
    e = swell(secs, peak_at, tail, build)
    n = noise(secs)
    return svf_band(n, f_lo * (f_hi / f_lo) ** e, damp) * e


def whoosh_fast():  # quick cut whoosh
    return air(0.38, 0.55, 700, 6000, 0.5)


def whoosh_big():  # big transition whoosh: whistle layer + broad air layer
    return mix(air(0.9, 0.6, 500, 6500, 0.18, 0.3), 0.8 * air(0.9, 0.6, 900, 7000, 1.2, 0.3))


def whoosh_double():  # swish-swish
    return place((0, air(0.3, 0.55, 800, 5500, 0.4)), (0.16, 1.1 * air(0.32, 0.55, 1100, 7000, 0.4)))


def swoosh_in():  # builds and stops dead on the cut
    x = mix(air(0.55, 0.97, 600, 7000, 0.3, 0.05, 3), 0.6 * air(0.55, 0.97, 1200, 7500, 1.2, 0.05, 3))
    return x[:int(0.55 * 0.985 * SR)]


def whoosh_out():  # starts at full and flies away
    return mix(air(0.7, 0.04, 400, 6500, 0.3, 0.6, 1), 0.6 * air(0.7, 0.04, 900, 7000, 1.2, 0.5, 1))


def zoom_in():  # rising whoosh with a pitch climb, for a punch-in
    secs = 0.6
    e = swell(secs, 0.95, 0.05, 2)
    return mix(air(secs, 0.95, 800, 7000, 0.35, 0.05, 2), 0.35 * sweep(700, 3200, secs) * e)


def hit():  # bright snappy impact
    crack = band(noise(0.25), 900, 9000) * env(int(0.25 * SR), 0.0005, 0.12)
    knock = sweep(1100, 480, 0.18) * env(int(0.18 * SR), 0.001, 0.15)
    tail = band(noise(0.9), 1500, 7000) * env(int(0.9 * SR), 0.01, 0.8) * 0.18  # short room
    return mix(crack, 0.9 * knock, tail)


def whoosh_hit():  # whoosh straight into a hit
    return place((0, swoosh_in()), (0.53, 1.2 * hit()))


def fade_out():  # downlifter: falls away under a fade to black
    secs = 1.6
    u = t(secs) / secs
    e = np.exp(-3.2 * u) * np.minimum(u / 0.02, 1)
    n = svf_band(noise(secs), 6500 * (500 / 6500) ** u, 0.6) * e
    tone = (sweep(2400, 450, secs) + 0.5 * sweep(3600, 680, secs)) * e * 0.35
    return mix(n, tone)


def reverse_cymbal():  # swells into a cut
    secs = 1.5
    u = t(secs) / secs
    e = np.exp(5 * (u - 1))
    shimmer = place(*[(0, np.sin(2 * np.pi * f * t(secs))) for f in (3100, 4270, 5650, 7130, 8800)]) * 0.12
    return (band(noise(secs), 3000, 13000) + shimmer) * e


def reverse_swell():  # reversed bell + reverb, sucks into the next word
    b = mix(bell(1760, 1.4, 1.0), 0.25 * band(noise(1.4), 1500, 9000) * env(int(1.4 * SR), 0.005, 1.2))
    return b[::-1]


def riser_long():  # 2.5 s tension riser, wobble speeds up
    secs = 2.5
    x, u = t(secs), t(secs) / secs
    rate = 4 + 18 * u ** 2
    trem = 0.65 + 0.35 * np.sin(2 * np.pi * np.cumsum(rate) / SR)
    saw = sum(2 * ((np.cumsum(500 * d * (4) ** u) / SR) % 1) - 1 for d in (1, 1.006, 1.5))
    return (band(saw, 400, 9000) * 0.3 + band(noise(secs), 2000, 12000) * 0.6) * u ** 2 * trem


def tape_stop():  # everything slows to a halt
    secs = 0.8
    u = t(secs) / secs
    speed = np.where(u < 0.2, 1, np.exp(-5 * (u - 0.2)))
    out = sum(2 * ((np.cumsum(f * speed) / SR) % 1) - 1 for f in (880, 1320, 1760))
    return band(out, 400, 8000) * np.where(u < 0.2, 1, 1 - (u - 0.2) / 0.8)


def rewind():  # fast-rewind warble
    secs = 0.8
    x = t(secs)
    chop = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 24 * x))
    f = 1500 * (4.5) ** (x / secs) * (1 + 0.15 * np.sin(2 * np.pi * 9 * x))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return (0.5 * tone + band(noise(secs), 2000, 9000)) * chop * np.sin(np.pi * x / secs) ** 0.5


def record_scratch():  # vinyl scratch, back and forth
    secs = 0.4
    x = t(secs)
    pos = np.sin(2 * np.pi * 2.5 * x)  # hand moving the record
    speed = np.abs(np.gradient(pos)) * SR / 8
    f = 400 + 2600 * speed / speed.max()
    return svf_band(noise(secs), f * 2, 0.15) * (speed / speed.max()) ** 0.7


def camera_flash():  # flash charging whine, then the snap
    whine = sweep(2000, 9000, 0.45) * np.linspace(0, 0.25, int(0.45 * SR))
    return place((0, whine), (0.45, shutter()), (0.45, 0.6 * band(noise(0.3), 3000, 12000) * env(int(0.3 * SR), 0.001, 0.25)))


def mouse_click():  # press and release
    def c(f):
        n = band(noise(0.012), f, f * 3) * env(int(0.012 * SR), 0.0002, 0.006)
        return mix(n, 0.4 * bell(f * 1.2, 0.02, 0.01))
    return place((0, c(2500)), (0.07, 0.6 * c(3200)))


def pop_up():  # text box popping onto screen
    s = sweep(500, 1700, 0.09) * env(int(0.09 * SR), 0.001, 0.09)
    return mix(s, 0.5 * band(noise(0.015), 2000, 9000))


def bling():  # wink shine, quick rising glints
    return place(*[(i * 0.035, bell(f, 0.35, 0.18) * (0.6 + 0.08 * i)) for i, f in
                   enumerate([2093, 2637, 3136, 4186, 5274, 6272])])


def ka_ching():  # cash register for money lines
    coins = place(*[(rng.uniform(0.06, 0.4), bell(rng.uniform(4000, 7500), 0.2, 0.08) * rng.uniform(0.3, 0.8))
                    for _ in range(18)])
    return place((0, mouse_click()), (0.05, bell(2637, 0.9, 0.6)), (0.11, bell(3520, 1.0, 0.7)), (0.05, coins))


def glitch_long():  # longer digital stutter
    return place(*[(i * 0.2, glitch() * rng.uniform(0.6, 1)) for i in range(3)])


# ---------- stone: deep, so they skip the 400 Hz high-pass
def _low(x, f):
    return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)


def _slab(secs, f, r):
    """A heavy block landing: falling sub tone, a dull body, a short scrape of grit, then small chips."""
    x = t(secs)
    n = r.standard_normal(len(x))
    out = np.sin(2 * np.pi * (f * x + 36 * (1 - np.exp(-x * 28)) / 28)) * np.exp(-x * 9)
    out += _low(n, 380) * np.exp(-x * 22) * 2.2 + band(n, 500, 2600, 2) * np.exp(-x * 48) * 1.1
    for _ in range(26):
        i, k = int((0.05 + r.random() ** 1.6 * 0.55) * SR), int(0.012 * SR)
        chip = band(r.standard_normal(k), r.uniform(900, 2200), r.uniform(3000, 6000), 2) * np.exp(-np.arange(k) / SR * 320)
        out[i:i + k] += (chip * r.uniform(0.05, 0.28) * np.exp(-i / SR * 3))[:len(out[i:i + k])]
    return out


def stone_hit():  # a block of stone lands
    return _slab(0.9, 62, np.random.default_rng(4))


def stone_shatter():  # the block breaks and the pieces fall
    r = np.random.default_rng(5)
    out = np.zeros(int(1.5 * SR))
    h = _slab(1.2, 48, r)
    out[int(0.02 * SR):int(0.02 * SR) + len(h)] += h
    for _ in range(120):
        i, k = int(r.random() ** 1.9 * 1.2 * SR), int(r.uniform(0.006, 0.03) * SR)
        s = band(r.standard_normal(k), r.uniform(500, 1800), r.uniform(2400, 7000), 2) * np.exp(-np.arange(k) / SR * r.uniform(90, 320))
        out[i:i + k] += (s * r.uniform(0.1, 0.8) * np.exp(-i / SR * 2.2))[:len(out[i:i + k])]
    return out


def stone_scrape():  # stone sliding on stone
    r, x = np.random.default_rng(6), t(2.6)
    rough = (0.6 + 0.4 * _low(r.standard_normal(len(x)), 14) * 18).clip(0.1, 1.4)
    return (band(r.standard_normal(len(x)), 180, 1500, 2) * rough + _low(r.standard_normal(len(x)), 120) * 2) * np.sin(np.pi * x / 2.6) ** 0.7


SOUNDS = {f.__name__.replace("_", "-"): f for f in [
    tick, pop, ding, chime_up, success, sparkle, whoosh, swipe, riser, glass_tap, paper_flick, paper_slide,
    tape_rip, marker, shutter, typing, count_ticks, nope, glitch,
    whoosh_fast, whoosh_big, whoosh_double, swoosh_in, whoosh_out, zoom_in, whoosh_hit, hit, fade_out,
    reverse_cymbal, reverse_swell, riser_long, tape_stop, rewind, record_scratch, camera_flash, mouse_click,
    pop_up, bling, ka_ching, glitch_long, stone_hit, stone_shatter, stone_scrape]}
DEEP = {"stone-hit", "stone-shatter", "stone-scrape"}

LOUD = -11  # dBFS RMS of the loudest 20 ms; store-bought editor SFX sit around here, so ticks no longer vanish
CEIL = 10 ** (-1.3 / 20)  # true-peak ceiling, under -1 dBTP


def finish(x, deep=False):
    x = sosfilt(butter(2, 30, "highpass", fs=SR, output="sos"), x) if deep else hp(hp(x))  # no low end
    x = x[np.argmax(np.abs(x) > 1e-4):]  # sound starts on sample 0, so it lands on the frame
    fade = min(len(x), int(0.01 * SR))
    x[-fade:] *= np.linspace(1, 0, fade)
    win = int(0.02 * SR)
    sq = np.convolve(x ** 2, np.ones(win) / win, "valid") if len(x) > win else [np.mean(x ** 2)]
    gain = 10 ** (LOUD / 20) / np.sqrt(np.max(sq) + 1e-12)
    gain = min(gain, 3 * CEIL / (np.abs(x).max() + 1e-9))  # push peaks at most ~10 dB into the limiter
    x = CEIL * np.tanh(x * gain / CEIL)  # soft limiter: louder without hard clipping
    true_peak = np.abs(resample_poly(x, 4, 1)).max()  # 4x oversampled, catches peaks between samples
    return x / max(1, true_peak / CEIL)


def write_wav(path, x):
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    only = set(sys.argv[1:])
    made = {}
    for name, fn in SOUNDS.items():
        if only and name not in only: continue
        made[name] = finish(fn(), name in DEEP)
        write_wav(OUT / f"{name}.wav", made[name])
        print(f"{name:12s} {len(made[name]) / SR:5.2f}s")
    if not only:  # every sound in a row with gaps, to listen through once
        gap = np.zeros(int(0.7 * SR))
        write_wav(OUT / "audition.wav", np.concatenate([np.concatenate([s, gap]) for s in made.values()]))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(OUT / "audition.wav"), "-lavfi",
                        "showspectrumpic=s=1600x500:legend=1:scale=log", str(OUT / "spectrogram.png")], check=True)
        print("audition.wav, spectrogram.png")


main()
