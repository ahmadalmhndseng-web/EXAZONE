"""Original music bed + sound design for a motion ad, synthesised with numpy.

No samples, no licences: every sound is generated here, deterministically.
Timings come from the project's events.js (window.EV = {...}), which the HTML
timeline reads too, so picture and sound stay locked.

Usage : python3 -I make_audio.py <project>
Output: <project>/audio/mix.wav  (48 kHz stereo, peak ~ -1 dBFS)

events.js keys
  bpm, duration, drop (drums enter), end (final hit + ring-out)
  mood: groove | uplift | luxury | trap | arabic | tension   (default groove)
  tension (dark cinematic, documentary/awareness): low drone, heartbeat pulse after `drop`,
          "swell": [a, b] tension build, "calm": t -> resolves to a warm major pad (the fix)
  SFX lists (seconds): hit, boom, whoosh, swish, riser*, pop, tick, blip,
                       snip, ding, click, shimmer, glitch, type,
                       chime (check / success), thump (soft low), creak, fizz, clock (tick-tock pair)
  Span lists ([start, end] pairs): rumble (heat / machine rumble), hiss (vapour / air jet)
  *riser times are where the riser ENDS (it builds up to that moment).
  Any time may be a word reference from words.js: "@بالإخراج", "@صح#1" (2nd hit), "@عرضك-0.2".
"""
import json, re, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
SR = 48000
ev = json.loads(re.search(r"\{.*\}", (ROOT / "events.js").read_text(encoding="utf-8"), re.S).group(0))
# "@word", "@word#1" (2nd occurrence), "@word+0.1" -> absolute time from words.js (voice-led timing)
_wp = ROOT / "words.js"
WORDS = json.loads(re.search(r"\[.*\]", _wp.read_text(encoding="utf-8"), re.S).group(0)) if _wp.exists() else []
_strip = lambda x: re.sub(r"[\u064B-\u0652\u0640«»\"'.,!?؟،؛:…()]", "", str(x))


def resolve(v):
    if not isinstance(v, str):
        return v
    m = re.match(r"@([^#+\-]+)(?:#(\d+))?([+\-][0-9.]+)?$", v.strip())
    if not m:
        raise SystemExit(f"bad time ref {v}")
    q = _strip(m.group(1))
    hits = [w for w in WORDS if _strip(w["w"]) == q] or [w for w in WORDS if q in _strip(w["w"])]   # exact word first
    n = int(m.group(2) or 0)
    if len(hits) <= n:
        raise SystemExit(f"word not found in words.js: {v} (run make_vo.py first)")
    return hits[n]["t"] + float(m.group(3) or 0)


for _k, _v in list(ev.items()):
    if isinstance(_v, list):
        ev[_k] = [[resolve(y) for y in x] if isinstance(x, list) else resolve(x) for x in _v]
    elif _k in ("drop", "end", "calm") and isinstance(_v, str):
        ev[_k] = resolve(_v)
MOOD = ev.get("mood", "groove")
DUR = ev["duration"] + 1.5
N = int(DUR * SR)
rng = np.random.default_rng(7)


def t_arr(sec):
    return np.arange(int(sec * SR)) / SR


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        s = (1 - a) * v + a * s; y[i] = s
    return y


def highpass(x, fc):
    return x - lowpass(x, fc)


def place(buf, snd, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i < 0:
        snd = snd[-i:]; i = 0
    j = min(len(buf), i + len(snd))
    if i >= len(buf) or j <= i:
        return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += snd[: j - i] * gain * l * 1.414
    buf[i:j, 1] += snd[: j - i] * gain * r * 1.414


# ---------- instruments ----------
def kick(punch=110, decay=0.16):
    t = t_arr(0.45)
    f = 45 + punch * np.exp(-t / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, decay) + 0.25 * rng.standard_normal(len(t)) * env(len(t), 0.0005, 0.004)


def snare():
    t = t_arr(0.3)
    return 0.7 * highpass(rng.standard_normal(len(t)), 1500) * env(len(t), 0.001, 0.07) + 0.5 * np.sin(2 * np.pi * 190 * t) * env(len(t), 0.001, 0.05)


def clap():
    t = t_arr(0.3); n = highpass(rng.standard_normal(len(t)), 1200)
    e = sum(env(len(t), 0.0005, 0.012) * (np.arange(len(t)) >= int(k * SR)) for k in (0, 0.011, 0.022)) + env(len(t), 0.0005, 0.09) * 0.6
    return n * e * 0.6


def hat(open_=False):
    t = t_arr(0.25 if open_ else 0.06)
    return highpass(rng.standard_normal(len(t)), 7000) * env(len(t), 0.0005, 0.08 if open_ else 0.015)


def bass(freq, length, glide_to=None):
    t = t_arr(length)
    f = freq if glide_to is None else freq + (glide_to - freq) * np.clip(t / 0.08, 0, 1)
    ph = 2 * np.pi * np.cumsum(np.full(len(t), f) if np.isscalar(f) else f) / SR
    return np.tanh(1.5 * (np.sin(ph) + 0.3 * np.sin(2 * ph))) * env(len(t), 0.005, length * 0.6)


def pad(freqs, length, bright=1800):
    t = t_arr(length)
    x = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.5 * t)) for f in freqs) / len(freqs)
    e = np.minimum(1, t / 0.15) * np.minimum(1, np.maximum(0, length - t) / 0.3)
    return lowpass(x * e, bright)


def pluck(freq, decay=0.12):
    t = t_arr(0.5)
    x = np.sign(np.sin(2 * np.pi * freq * t)) * 0.5 + np.sin(2 * np.pi * freq * 2 * t) * 0.3
    return lowpass(x, 2500) * env(len(t), 0.002, decay)


def keys(freq, length=1.2):            # soft electric-piano-ish tone
    t = t_arr(length)
    x = np.sin(2 * np.pi * freq * t + 0.8 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t / 0.3))
    return x * env(len(t), 0.004, 0.6)


def oud(freq):                         # plucked, slightly nasal string
    t = t_arr(0.6)
    x = sum(np.sin(2 * np.pi * freq * h * t) / h ** 1.2 for h in range(1, 7))
    return lowpass(x, 3200) * env(len(t), 0.002, 0.18)


def doum():
    t = t_arr(0.4); f = 70 + 60 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.18)


def tek():
    t = t_arr(0.08)
    return (highpass(rng.standard_normal(len(t)), 2500) * 0.6 + np.sin(2 * np.pi * 900 * t)) * env(len(t), 0.0005, 0.02)


# ---------- sound effects ----------
def sweep_noise(length, f0, f1, power=1.6):
    n = rng.standard_normal(int(length * SR)); out = np.zeros_like(n); s1 = s2 = 0.0
    for i in range(len(n)):
        fc = f0 + (f1 - f0) * (i / len(n)) ** power
        a = np.exp(-2 * np.pi * fc / SR)
        s1 = (1 - a) * n[i] + a * s1; s2 = (1 - a) * s1 + a * s2; out[i] = s1 - s2
    return out


def sfx_whoosh():
    t = t_arr(0.55)
    return sweep_noise(0.55, 300, 5300) * np.sin(np.pi * np.clip(t / 0.55, 0, 1)) ** 2 * 3.0


def sfx_swish():
    t = t_arr(0.25)
    return sweep_noise(0.25, 1500, 9000, 1.0) * np.sin(np.pi * np.clip(t / 0.25, 0, 1)) ** 2 * 2.5


def sfx_riser(length=1.6):
    t = t_arr(length)
    noise = sweep_noise(length, 200, 7000, 2.2) * (t / length) ** 2 * 2.5
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * (t / length) ** 2) / SR) * (t / length) ** 3 * 0.35
    return noise + tone


def sfx_hit():
    t = t_arr(0.6); f = 38 + 70 * np.exp(-t / 0.05)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.25) + 0.35 * highpass(rng.standard_normal(len(t)), 2500) * env(len(t), 0.0005, 0.02)


def sfx_boom():                        # cinematic sub drop
    t = t_arr(1.6); f = 32 + 90 * np.exp(-t / 0.12)
    return np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(len(t), 0.002, 0.7)


def sfx_pop():
    t = t_arr(0.12); f = 500 + 700 * (t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.035)


def sfx_tick():
    t = t_arr(0.03)
    return highpass(rng.standard_normal(len(t)), 3000) * env(len(t), 0.0003, 0.004)


def sfx_blip():
    t = t_arr(0.15)
    return np.sign(np.sin(2 * np.pi * 330 * t)) * 0.4 * env(len(t), 0.001, 0.05)


def sfx_snip():
    t = t_arr(0.15); s = np.zeros(len(t)); k = sfx_tick(); s[: len(k)] += k
    off = int(0.045 * SR); s[off: off + len(k)] += k[: max(0, min(len(k), len(t) - off))]
    return 0.6 * np.sin(2 * np.pi * 2600 * t) * env(len(t), 0.0005, 0.03) + s


def sfx_ding():
    t = t_arr(0.9)
    return (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * env(len(t), 0.002, 0.25) * 0.6


def sfx_click():
    t = t_arr(0.05)
    return (np.sin(2 * np.pi * 1800 * t) * 0.5 + highpass(rng.standard_normal(len(t)), 2000)) * env(len(t), 0.0003, 0.006)


def sfx_shimmer():
    t = t_arr(1.4)
    return sum(np.sin(2 * np.pi * f * t) * env(len(t), 0.003 + k * 0.03, 0.5) for k, f in enumerate([1568, 2093, 2637, 3136])) * 0.25


def sfx_glitch():
    t = t_arr(0.22); x = np.sign(np.sin(2 * np.pi * 90 * t)) * (rng.standard_normal(len(t)) > 0.3)
    gate = (np.floor(t / 0.018) % 2 == 0)
    return highpass(x * gate * 0.5, 400)


def sfx_type():
    s = np.zeros(int(0.5 * SR))
    for k in range(6):
        c = sfx_click() * (0.6 + 0.4 * ((k * 37) % 5) / 5)
        i = int((k * 0.075 + (k % 2) * 0.012) * SR); s[i: i + len(c)] += c[: len(s) - i]
    return s


# ---------- music by mood ----------
music = np.zeros((N, 2))
beat = 60 / ev["bpm"]
bar = 4 * beat
end_hit = ev.get("end", ev["duration"] - 3)
drop = ev.get("drop", 1.0)
nbars = int(np.ceil(ev["duration"] / bar))

def sfx_chime():
    t = t_arr(1.4)
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * a for f, d, a in ((1318.5, 3.5, 0.5), (1975.5, 4.5, 0.35), (2637, 6, 0.2)))


def sfx_thump():
    t = t_arr(0.5)
    return np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 25)) * t) * np.exp(-t * 9) + lowpass(rng.standard_normal(len(t)), 300) * np.exp(-t * 30) * 0.3


def sfx_creak():
    t = t_arr(0.9)
    f = 140 + 40 * np.sin(2 * np.pi * 1.3 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    grit = (rng.random(len(t)) < 0.02) * 1.0
    return lowpass(saw * (0.6 + 0.4 * grit), 1600) * env(len(t), 0.08, 0.7) * 0.6


def sfx_fizz():
    t = t_arr(1.2)
    crackle = (rng.random(len(t)) < 0.006) * rng.standard_normal(len(t)) * 3
    return highpass(rng.standard_normal(len(t)) * 0.25 + crackle, 2500) * env(len(t), 0.05, 1.0)


def sfx_clock():
    a, b = sfx_tick(), sfx_tick()
    out = np.zeros(int(0.6 * SR)); out[:len(a)] += a; out[int(0.5 * SR):int(0.5 * SR) + len(b)] += lowpass(b, 1800) * 0.8
    return out


def span_rumble(sec):
    n = int(sec * SR); t = np.arange(n) / SR
    body = lowpass(rng.standard_normal(n), 120) * 3 + np.sin(2 * np.pi * 48 * t) * 0.4
    return body * np.minimum(1, np.minimum(t / 0.8, (sec - t) / 0.8))


def span_hiss(sec):
    n = int(sec * SR); t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 3500) * 0.5 * np.minimum(1, np.minimum(t / 0.15, (sec - t) / 0.4)) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t))


MOODS = {
    # roots (bass Hz), chords (pad Hz), melody line
    "groove": dict(roots=[55.0, 43.65, 65.41, 49.0], chords=[[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]],
                   mel=[659.3, 587.3, 523.3, 587.3, 659.3, 784, 659.3, 523.3]),
    "uplift": dict(roots=[65.41, 49.0, 55.0, 43.65], chords=[[261.6, 329.6, 392], [196, 246.9, 293.7], [220, 261.6, 329.6], [174.6, 220, 261.6]],
                   mel=[784, 659.3, 784, 880, 784, 659.3, 587.3, 659.3]),
    "luxury": dict(roots=[46.25, 41.2, 55.0, 49.0], chords=[[185, 233.1, 277.2, 349.2], [164.8, 207.7, 246.9, 311.1], [220, 277.2, 329.6, 415.3], [196, 246.9, 293.7, 370]],
                   mel=[554.4, 493.9, 415.3, 493.9, 554.4, 659.3, 554.4, 415.3]),
    "trap": dict(roots=[41.2, 41.2, 49.0, 36.7], chords=[[164.8, 196, 246.9], [164.8, 196, 246.9], [196, 246.9, 293.7], [146.8, 174.6, 220]],
                 mel=[659.3, 587.3, 493.9, 587.3, 659.3, 493.9, 392, 493.9]),
    # D hijaz flavour: D Eb F# G A Bb C
    "arabic": dict(roots=[73.4, 73.4, 98.0, 73.4], chords=[[293.7, 370, 440], [293.7, 370, 440], [392, 466.2, 587.3], [293.7, 370, 440]],
                   mel=[587.3, 622.3, 740, 784, 880, 784, 740, 622.3]),
    # A minor drone, resolves to F major / C major on "calm"
    "tension": dict(roots=[55.0, 55.0, 51.9, 55.0], chords=[[220, 261.6, 329.6], [220, 261.6, 311.1], [207.7, 261.6, 311.1], [220, 261.6, 329.6]],
                    mel=[659.3, 622.3, 659.3, 523.3, 493.9, 523.3, 440, 493.9]),
}
M = MOODS.get(MOOD, MOODS["groove"])
K, S, CL, H, HO = kick(), snare(), clap(), hat(), hat(True)
if MOOD == "tension":                                     # drone + heartbeat + swell, then calm
    calm = ev.get("calm", end_hit)
    sw = ev.get("swell", [calm - 5, calm - 0.4])
    tt = np.arange(N) / SR
    drone = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 55.4 * 2 * tt) + 0.3 * np.sin(2 * np.pi * 82.4 * tt)) * 0.18
    drone += lowpass(rng.standard_normal(N), 400) * 0.25
    g = np.clip((tt - 0.0) / 1.5, 0, 1) * np.where(tt < calm, 1.0, np.clip(1 - (tt - calm) / 0.3, 0, 1))
    g = g * (1 + 1.6 * np.clip((tt - sw[0]) / (sw[1] - sw[0]), 0, 1) * (tt < sw[1] + 0.05))
    hiss_up = highpass(rng.standard_normal(N), 5000) * 0.06 * np.clip((tt - sw[0]) / (sw[1] - sw[0]), 0, 1) * (tt < sw[1])
    music[:, 0] += drone * g + hiss_up; music[:, 1] += drone * g * 0.95 + hiss_up
    hb = kick(60, 0.22)
    t0 = drop
    while t0 < min(calm, ev["duration"]):
        fast = sw[0] <= t0 < sw[1]
        place(music, hb, t0, 0.55); place(music, hb, t0 + 0.22, 0.35)
        t0 += beat * (1 if fast else 2)
    # near-silence right before calm, then warm resolution
    for i, ch in enumerate(([174.6, 220, 261.6, 349.2], [261.6, 329.6, 392, 523.3])):
        place(music, pad(ch, 2.6, 1600), calm + 0.05 + i * 2.4, 0.16, pan=-0.1)
    for k, f in enumerate([523.3, 659.3, 784, 659.3, 880, 784]):
        if calm + 0.4 + k * 0.5 < ev["duration"]: place(music, keys(f), calm + 0.4 + k * 0.5, 0.09, pan=0.2)
    nbars = 0
for b in range(nbars):
    t0 = b * bar
    if t0 >= end_hit:
        break
    ci = b % 4
    intro = t0 < drop
    root = M["roots"][ci]
    if MOOD == "uplift":                                  # four on the floor, offbeat open hats
        for q in range(4):
            if not intro: place(music, K, t0 + q * beat, 0.85)
            place(music, HO, t0 + q * beat + beat / 2, 0.14 * (0.5 if intro else 1), pan=0.3)
        for st in (beat, 3 * beat):
            if t0 + st >= drop: place(music, CL, t0 + st, 0.5)
        if not intro:
            for q in range(4): place(music, bass(root, beat * 0.45), t0 + q * beat + beat / 2, 0.32)
    elif MOOD == "luxury":                                # sparse, warm, lots of air
        if not intro: place(music, kick(80, 0.3), t0, 0.7)
        if t0 + 2 * beat >= drop: place(music, CL, t0 + 2 * beat, 0.25, pan=-0.2)
        for h in range(4):
            place(music, H, t0 + h * beat + beat / 2, 0.08, pan=0.4)
        if not intro: place(music, bass(root, bar * 0.9), t0, 0.3)
    elif MOOD == "trap":                                  # half-time snare, rolling hats, 808 glides
        for kt in (0, 0.75 * beat, 2.5 * beat):
            if not intro: place(music, K, t0 + kt, 0.9)
        if t0 + 2 * beat >= drop: place(music, CL, t0 + 2 * beat, 0.6); place(music, S, t0 + 2 * beat, 0.35)
        for h in range(16):
            roll = (b % 2 == 1 and h >= 12)
            place(music, H, t0 + h * beat / 4, 0.16 * (0.5 if intro else 1), pan=0.3)
            if roll: place(music, H, t0 + h * beat / 4 + beat / 8, 0.12, pan=0.3)
        if not intro: place(music, bass(root * 1.0, beat * 1.5, root * (1.5 if ci == 3 else 1)), t0, 0.45)
    elif MOOD == "arabic":                                # maqsum-ish doum/tek pattern
        for q, kind in enumerate("D.T.TD.T"):
            tt = t0 + q * beat / 2
            if kind == "D" and not intro: place(music, doum(), tt, 0.8)
            if kind == "T": place(music, tek(), tt, 0.35 * (0.6 if intro else 1), pan=0.25)
        if not intro: place(music, bass(root, bar * 0.9), t0, 0.3)
    else:                                                 # groove (boom-bap-ish)
        for kt in (0, 1.5 * beat, 2.5 * beat):
            if not intro: place(music, K, t0 + kt, 0.9)
        for st in (beat, 3 * beat):
            if t0 + st >= drop: place(music, S, t0 + st, 0.55)
        for h in range(8):
            place(music, HO if h == 7 else H, t0 + h * beat / 2, (0.18 if h % 2 else 0.25) * (0.5 if intro else 1.0), pan=0.3)
        if not intro: place(music, bass(root, bar * 0.95), t0, 0.35)
    place(music, pad(M["chords"][ci], bar, 1400 if MOOD == "luxury" else 1800), t0, 0.14 if MOOD == "luxury" else 0.12, pan=-0.2)
    if b >= 1:
        inst = keys if MOOD == "luxury" else oud if MOOD == "arabic" else pluck
        steps = 2 if MOOD == "luxury" else 4
        for k in range(steps):
            f = M["mel"][(b * steps + k) % 8]
            place(music, inst(f), t0 + k * (bar / steps) + (beat / 2 if steps == 4 else 0), 0.10 if inst is pluck else 0.12, pan=0.25)

# final hit + ring-out
if MOOD != "tension":
    place(music, pad(M["chords"][0] + [M["chords"][0][0] * 2], 2.6), end_hit, 0.2)
    place(music, K, end_hit, 1.0)

# ---------- effects ----------
fx = np.zeros((N, 2))
bank = {
    "hit": (sfx_hit(), 0.7), "boom": (sfx_boom(), 0.6), "whoosh": (sfx_whoosh(), 0.22), "swish": (sfx_swish(), 0.18),
    "pop": (sfx_pop(), 0.30), "tick": (sfx_tick(), 0.25), "blip": (sfx_blip(), 0.12), "snip": (sfx_snip(), 0.35),
    "ding": (sfx_ding(), 0.30), "click": (sfx_click(), 0.45), "shimmer": (sfx_shimmer(), 0.22),
    "glitch": (sfx_glitch(), 0.25), "type": (sfx_type(), 0.3),
    "chime": (sfx_chime(), 0.28), "thump": (sfx_thump(), 0.6), "creak": (sfx_creak(), 0.35), "fizz": (sfx_fizz(), 0.3),
    "clock": (sfx_clock(), 0.35),
}
for name, (snd, g) in bank.items():
    for i, at in enumerate(ev.get(name, [])):
        place(fx, snd, at, g, pan=(-0.2 if i % 2 else 0.2) if name in ("tick", "pop", "swish") else 0.0)
for name, fn, g in (("rumble", span_rumble, 0.35), ("hiss", span_hiss, 0.22)):
    for a, b in ev.get(name, []):
        place(fx, fn(b - a), a, g)
R = sfx_riser()
for at in ev.get("riser", []):
    place(fx, R, at - len(R) / SR, 0.22)

mix = music * 0.8 + fx
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix *= 0.89 / np.max(np.abs(mix))
fade = int(0.6 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]

out = ROOT / "audio" / "mix.wav"
out.parent.mkdir(exist_ok=True)
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("wrote", out, f"{DUR:.1f}s mood={MOOD}")
