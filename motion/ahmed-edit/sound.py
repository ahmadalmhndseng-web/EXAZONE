"""Music and effects, synthesised from timing.json. Every effect starts one frame after its picture hit."""
import json, subprocess, os, re
import numpy as np
from scipy.signal import butter, sosfilt
T = json.load(open("timing.json")); SR = 48000; n = int(T["duration"] * SR); F = 1 / T["fps"]; B = 60 / T["bpm"]; S, L, st = T["scenes"], T["lock"], T["steps"]
rng = np.random.default_rng(7); drums, music, fx = (np.zeros((n, 2)) for _ in range(3)); hits = []
tt = lambda d: np.arange(int(d * SR)) / SR
flt = lambda v, f, k="low", o=2: sosfilt(butter(o, f, k, fs=SR, output="sos"), v, axis=0)
def put(bus, t, v, g=1, pan=0):
    i = int(round(t * SR)); v = v[:max(0, n - i)]; bus[i:i + len(v), 0] += v * g * min(1, 1 - pan); bus[i:i + len(v), 1] += v * g * min(1, 1 + pan)
noise = lambda d: rng.normal(0, 1, int(d * SR)) * .4
def kick(d=.34): t = tt(d); return np.sin(2 * np.pi * (47 * t + 130 / 34 * (1 - np.exp(-34 * t)))) * np.exp(-8 * t) + flt(noise(d), 3000, "high") * np.exp(-260 * t) * .5
def clap(d=.22): t = tt(d); return flt(noise(d), [900, 5200], "band") * (np.exp(-22 * t) + .7 * np.exp(-160 * ((t - .012) % .012)) * (t < .036)) * 1.4
def hat(d=.06): t = tt(d); return flt(noise(d), 8000, "high") * np.exp(-75 * t)
def tone(f, d, dec, harm=(1, .5, .25), det=0): t = tt(d); return sum(a * np.sin(2 * np.pi * f * (k + 1) * (1 + det) * t) for k, a in enumerate(harm)) * np.exp(-dec * t) * np.minimum(1, t / .002)
def saw(f, d, cut, dec): t = tt(d); v = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 24) if f * k < 15000); return flt(v, cut) * np.exp(-dec * t) * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .01)
def whoosh(d, up=True, lo=300, hi=7000):
    t = tt(d); p = t / d; v = noise(d); out = np.zeros_like(v); bands = np.geomspace(lo, hi, 9); c = p if up else 1 - p
    for i, f in enumerate(bands): out += flt(v, [f * .75, min(f * 1.35, 20000)], "band") * np.exp(-((c * 8 - i) ** 2) / 1.6)
    return out * np.sin(np.pi * p ** (1.8 if up else .5))
def impact(d=.9): t = tt(d); return np.sin(2 * np.pi * (38 * t + 90 / 22 * (1 - np.exp(-22 * t)))) * np.exp(-5 * t) * 1.2 + flt(noise(d), 1800) * np.exp(-26 * t) * 1.2 + flt(noise(d), 2500, "high") * np.exp(-170 * t) * .8
def snip(): v = np.zeros(int(.12 * SR)); [v.__iadd__(np.pad(flt(noise(.05), 3200, "high") * np.exp(-150 * tt(.05)), (int(o * SR), len(v) - int(o * SR) - int(.05 * SR))) * a) for o, a in ((0, 1.6), (.045, 1.1))]; return v
def pop(f=520, d=.12): t = tt(d); return np.sin(2 * np.pi * (f * t + f * .9 / 30 * (1 - np.exp(-30 * t)))) * np.exp(-34 * t)
def hit(t, v, g=1, pan=0, duck=True): put(fx, t + F, v, g, pan); duck and hits.append(t + F)
mid = lambda m: 440 * 2 ** ((m - 69) / 12)

# music: F minor, four bars of two seconds, muffled until the grade arrives
roots, chords = [29, 25, 32, 27], [(53, 56, 60, 63), (49, 53, 56, 60), (56, 60, 63, 67), (51, 55, 58, 62)]
for b in range(int(T["duration"] / B)):
    t = b * B; bar = (b // 4) % 4; brk = S["match"] <= t < S["lockup"]; end = t >= 14
    if end: continue
    if not brk: put(drums, t, kick(), .95)
    if b % 2 and not brk: put(drums, t, clap(), .5)
    for e in (0, .5): put(drums, t + (e + (.03 if e else 0)) * B, hat(), .16 if e else .08, .25 if e else -.25)
    if t >= 2 and not brk: put(drums, t + .75 * B, hat(.04), .09, .4)
    if brk: continue
    if not (st["cut"] <= t < st["sound"]):
        for e, g in ((.25, .8), (.5, 1), (.75, .8)): put(music, t + e * B, saw(mid(roots[bar] + 12), B * .24, 620, 7), .5 * g)
        for m in chords[bar]: put(music, t + .5 * B, saw(mid(m), .2, 2600, 14), .11, (m % 5 - 2) * .2)
    if t >= st["sound"]:
        for e, k in ((0, 0), (.25, 2), (.5, 3), (.75, 1)): put(music, t + e * B, tone(mid(chords[bar][k] + 12), .3, 12, (1, .3, .12)), .13, .35 * (-1) ** k)
for m in (29, 41, 53, 56, 60, 63, 68): put(music, 14.0, tone(mid(m), 1.0, 3.2, (1, .4, .2)), .16, (m % 3 - 1) * .3)
put(drums, 14.0, kick(), .9)
def muffle(bus):
    a, b = T["sweep"]; dark = flt(bus, 420, o=2) * 1.1; p = np.clip((np.arange(n) / SR - a) / (b - a), 0, 1)[:, None] ** 2; return dark * (1 - p) + bus * p
drums, music = muffle(drums), muffle(music)

# effects
put(fx, 0, flt(noise(1.6), [200, 2400], "band") * (1 - tt(1.6) / 1.6) * .10)
hit(.5, pop(200), .35); put(fx, T["sweep"][0], whoosh(.8), 1.1); hit(2.0, impact(), .8); put(fx, 2.28, whoosh(.24), .5)
for i in range(3): hit(S["titleRaw"] + .25 * i, impact(.35), .5 + .12 * i, (-.3, .3, 0)[i])
for t in [st["cut"], *T["razor"]]: hit(t, snip(), 1.1)
put(fx, st["colour"] + .02, whoosh(.55, lo=900, hi=9000), .6)
for i, m in enumerate((72, 75, 79, 84, 87)): put(fx, st["colour"] + .12 + i * .07, tone(mid(m), .5, 8, (1, .2)), .11, (i - 2) * .3)
hit(st["sound"], impact(.5), .55)
for i, t in enumerate(T["captions"]): hit(t, pop(420 * 1.2 ** i), .55, duck=False)
put(fx, 6.26, whoosh(.24), .6); hit(S["titleMotion"], impact(), .9); hit(S["titleMotion"] + .5, impact(), .95)
d = .62; t = tt(d); p = t / d; put(fx, S["curve"] + .06, np.sin(2 * np.pi * np.cumsum(180 + 720 * p ** 3) / SR) * np.sin(np.pi * p) * .22)
hit(S["curve"] + .5, pop(900), .3, duck=False)
for i in range(4): hit(S["shapes"] + T["shapeEvery"] * i, tone(mid((65, 68, 72, 77)[i]), .25, 15), .3, (-1) ** i * .3, duck=False); put(fx, S["shapes"] + .25 * i + F, whoosh(.16, False), .3)
put(fx, S["rows"], whoosh(.7, False), .7)
for i in range(8): hit(S["match"] + T["matchEvery"] * i, pop(300 * 2 ** (i / 6)), .55, duck=False); put(fx, S["match"] + T["matchEvery"] * i + F, snip(), .35, (-1) ** i * .4)
put(fx, 10.4, whoosh(1.08, lo=200, hi=9000), 1.0)
hit(L["name"], impact(), 1.0); hit(L["edit"], impact(.6), .9); put(fx, L["edit"] + F, snip(), .5)
hit(L["s1"], pop(500), .45, duck=False); hit(L["s2"], pop(620), .45, duck=False)
for i, m in enumerate((77, 84, 89)): hit(L["cta"] + i * .05, tone(mid(m), .9, 5, (1, .25, .1)), .2, (i - 1) * .3, duck=(i == 0))

duck = np.ones(n)
for h in hits:
    i, k = int(h * SR), int(.2 * SR); g = 10 ** (-8 / 20); duck[i:i + k] = np.minimum(duck[i:i + k], np.linspace(g, 1, k)[:max(0, n - i)])
mixd = drums * (.4 + .6 * duck[:, None]) + music * duck[:, None] * .9 + fx
mixd = np.tanh(mixd * .85); mixd *= .89 / np.abs(mixd).max(); mixd[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
os.makedirs("out", exist_ok=True); (mixd * 32767).astype("<i2").tofile("out/mix.raw")
src = ["-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "out/mix.raw"]; ln = "loudnorm=I=-14:TP=-1.8:LRA=11"
e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *src, "-af", ln + ":print_format=json", "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
m = json.loads(e[e.rindex("{"):]); print("before master", m["input_i"], "LUFS", m["input_tp"], "dBTP")
gain = -14 - float(m["input_i"])
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *src, "-af", f"volume={gain}dB,aresample=192000,alimiter=limit=0.80:attack=1:release=60:level=0,aresample=48000", "out/mix.wav"], check=True)
