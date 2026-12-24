"""Effects-led soundtrack, synthesised from timing.json. Each effect starts one frame after its picture hit."""
import json, subprocess, os
import numpy as np
from scipy.signal import butter, sosfilt
T = json.load(open("timing.json")); SR = 48000; n = int(T["duration"] * SR); F = 1 / T["fps"]; B = .5; SP, U, S, K, E = T["spark"], T["ui"], T["steps"], T["words"], T["end"]
rng = np.random.default_rng(11); drums, music, fx = (np.zeros((n, 2)) for _ in range(3)); hits = []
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


def boom(d=2.2): t = tt(d); return (np.sin(2 * np.pi * (34 * t + 75 / 14 * (1 - np.exp(-14 * t)))) * np.exp(-2.1 * t) * 1.3 + flt(noise(d), 900) * np.exp(-7 * t) * 1.1 + flt(noise(d), [1800, 7000], "band") * np.exp(-34 * t) * .8)
def key(): d = .05; t = tt(d); return flt(noise(d), [1400, 6500], "band") * np.exp(-130 * t) * 1.6 + np.sin(2 * np.pi * rng.uniform(170, 230) * t) * np.exp(-90 * t) * .4
def click(): v = np.zeros(int(.12 * SR)); a = key(); v[:len(a)] += a * 1.4; i = int(.055 * SR); v[i:i + len(a)] += key() * .8; return v
def pad(m, d, a=.5, r=.6):
    t = tt(d); v = sum(np.sin(2 * np.pi * mid(m) * k * (1 + c) * t + k) / k ** 1.6 for k in range(1, 7) for c in (-.0016, .0019)); return flt(v, 1500) * np.minimum(1, t / a) * np.minimum(1, (d - t) / r) * .2
def bell(m, d=.9): return tone(mid(m), d, 6, (1, .35, .18, .08))

# bed: a low F minor pad that opens at the logo, then a light pulse; the full beat plays only under the finished reel
for m, g in ((29, .5), (41, .35)): put(music, 0, pad(m, 1.8, 1.2, .3), g)
for t0, d, ch in ((1.75, 2.4, (41, 53, 56, 60)), (3.95, 2.1, (37, 49, 56, 61)), (5.9, 1.6, (44, 51, 56, 63)), (7.35, 1.7, (39, 51, 58, 63)), (9.0, 2.1, (41, 53, 60, 65)), (11.25, 3.75, (41, 53, 56, 60, 67))):
    for k, m in enumerate(ch): put(music, t0, pad(m, d, .12 if t0 in (1.75, 9.0, 11.25) else .4, .9 if t0 > 11 else .4), .42 if k else .6, (k - 1.5) * .22)
for k in range(int((T["expand"][1] - 2.0) / .25)):
    t = 2.0 + k * .25
    if t < U["click"] or t >= S[0]: put(drums, t, hat(.04), .07 if k % 2 else .04, .3 * (-1) ** k)
    if t >= S[0] and k % 2 == 0: put(drums, t, kick(.25), .5); put(music, t + .25, saw(mid(29 + 12), .2, 500, 9), .35)
for k in range(8):
    t = K[0] + k * .25; k % 2 == 0 and put(drums, t, kick(), .95); k % 4 == 2 and put(drums, t, clap(), .5); put(drums, t + .125, hat(), .15, .25)
    put(music, t, saw(mid(29 + (12 if k % 2 else 0)), .22, 700, 6), .6)

# 1. spark, mark, logo
d = SP["land"]; t = tt(d); put(fx, 0, np.sin(2 * np.pi * np.cumsum(2600 - 1900 * (t / d) ** 1.4) / SR) * (t / d) ** .7 * .10); put(fx, 0, whoosh(d, False), .6)
hit(SP["land"], bell(77, .5), .22); hit(SP["land"], pop(180), .4, duck=False)
for i in range(8): put(fx, SP["draw"] + i * .05, bell((77, 80, 84, 89, 84, 89, 92, 96)[i], .35), .05 + .006 * i, .4 * (-1) ** i); put(fx, SP["draw"] + i * .05, key(), .18)
hit(SP["fill"], impact(.5), .45); hit(SP["fill"], bell(72), .14, duck=False); put(fx, SP["whip"], whoosh(SP["logo"] - SP["whip"] + .02, lo=200, hi=9000), 1.5); hit(SP["logo"], boom(), 1.0)
# 2. request box
put(fx, U["box"] - .02, whoosh(.4, False), .8); hit(U["box"] + .22, pop(160), .5, duck=False)
for a, f, p in ((U["placeholder"], 420, .4), (U["send"], 520, -.4), (U["plus"], 600, .4)): put(fx, a + .1, pop(f), .28, p)
for i in range(5): put(fx, U["chips"] + i * U["chipStep"] + .1, pop(340 * 1.12 ** i), .3, .4 - .2 * i)
hit(U["file"] + .1, pop(240), .7); put(fx, U["file"], whoosh(.2), .5)
for i in range(len(T["copy"]["prompt"])):
    if T["copy"]["prompt"][i] != " ": put(fx, U["type"] + (i + .5) / len(T["copy"]["prompt"]) * (U["typeEnd"] - U["type"]) + F, key(), rng.uniform(.4, .62), rng.uniform(-.25, .25))
put(fx, 3.4, whoosh(.7, lo=150, hi=2500), .5); put(fx, U["cursor"], whoosh(.3), .3); hit(U["click"], click(), 1.3); hit(U["click"], boom(.7), .4, duck=False); put(fx, U["out"], whoosh(.5, False, 200, 8000), 1.2)
# 3. the five steps
for i in range(5): put(fx, S[0] + i * .1 + F, snip(), .8, .3 * (-1) ** i) if i < 4 else None
for i, a in enumerate(S): hit(a, bell((65, 68, 72, 75, 77)[i]), .3, .15 * (-1) ** i); hit(a, impact(.3), .4, duck=False); put(fx, a + .1, key(), .5)
put(fx, S[1] + .03, whoosh(.36, lo=900, hi=9000), .6); put(fx, S[4], whoosh(.5, lo=600, hi=9000), .5); put(fx, T["expand"][0], whoosh(T["expand"][1] - T["expand"][0], lo=150, hi=9000), 1.5)
# 4. finished reel, then the collapse to a line
for i, a in enumerate(K): hit(a, impact(), .85 if i else 1.05); put(fx, a + .3, whoosh(.2), .45)
put(fx, T["collapse"] - .24, whoosh(.24, lo=200, hi=10000), 1.4); hit(T["collapse"], snip(), .6); hit(E["mark"] - .06, boom(), 1.0)
# 5. name and call to action
for i in range(9): put(fx, E["letters"] + i * E["letterStep"] + F, bell((72, 75, 77, 80, 84, 84, 87, 89, 92)[i], .5), .055, -.4 + .1 * i)
for a, f in ((E["s1"], 460), (E["s2"], 560)): hit(a, pop(f), .4, duck=False); put(fx, a - .02, whoosh(.2), .35)
put(fx, E["cta"] - .05, whoosh(.25), .5); hit(E["cta"] + .08, impact(.5), .6); put(fx, E["click"] - .48, whoosh(.3), .3); hit(E["click"], click(), 1.3); hit(E["click"], bell(77, 1), .26, duck=False); hit(E["click"], bell(84, 1), .16, duck=False)

duck = np.ones(n)
for h in hits:
    i, k = int(h * SR), int(.2 * SR); g = 10 ** (-8 / 20); duck[i:i + k] = np.minimum(duck[i:i + k], np.linspace(g, 1, k)[:max(0, n - i)])
mixd = drums * (.5 + .5 * duck[:, None]) + music * duck[:, None] + fx
mixd = np.tanh(mixd * .85); mixd *= .89 / np.abs(mixd).max(); mixd[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
os.makedirs("out", exist_ok=True); (mixd * 32767).astype("<i2").tofile("out/mix.raw")
src = ["-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "out/mix.raw"]; ln = "loudnorm=I=-14:TP=-1.8:LRA=11"
e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *src, "-af", ln + ":print_format=json", "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
m = json.loads(e[e.rindex("{"):]); print("before master", m["input_i"], "LUFS", m["input_tp"], "dBTP")
gain = -14 - float(m["input_i"])
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *src, "-af", f"volume={gain}dB,aresample=192000,alimiter=limit=0.80:attack=1:release=60:level=0,aresample=48000", "out/mix.wav"], check=True)
