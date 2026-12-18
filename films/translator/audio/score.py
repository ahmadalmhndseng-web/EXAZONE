"""Original score + sound design for the Nabra concept film (synthesised, no samples).
python3 audio/score.py audio/mix_raw.wav  [--stems DIR]
Cues mirror engine/script.js T (120 BPM, beat = 0.5 s)."""
import sys, os, numpy as np, wave

SR, DUR, BPM = 48000, 20.0, 120
N = int(SR * DUR)
BEAT = 60 / BPM
T = dict(translate=0.45, friend=3.5, sendFriend=5.5, reply=6.6, back=7.4, client=8.0, sign=10.0, press=11.5,
         compare=12.5, link=13.25, end=16.5, mark=17.0)
rng = np.random.default_rng(7)
tt = np.arange(N) / SR

def hz(n): return 440 * 2 ** ((n - 69) / 12)
def env(n, a=.005, d=.3, s=0.0, r=.2, hold=0):
    n = int(n); x = np.arange(n) / SR
    e = np.where(x < a, x / a, np.exp(-(x - a) / max(d, 1e-4)) * (1 - s) + s)
    if hold: e = e * np.clip((hold + r - x) / r, 0, 1)
    return e
def put(buf, sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if j <= i: return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[0, i:j] += sig[:j - i] * gain * l * 1.414; buf[1, i:j] += sig[:j - i] * gain * r * 1.414
def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); z = 0.0
    for i in range(len(x)): z = (1 - a) * x[i] + a * z; y[i] = z
    return y
def lp_fast(x, fc, passes=2):
    k = max(1, int(SR / fc / 2)); w = np.ones(k) / k
    for _ in range(passes): x = np.convolve(x, w, mode='same')
    return x
def noise(n): return rng.standard_normal(int(n))

# ------------------------------------------------------------------ instruments
def pluck(note, dur=.6, bright=1.0):
    n = int(dur * SR); x = np.arange(n) / SR; f = hz(note)
    s = sum((.6 ** k) * bright ** k * np.sin(2 * np.pi * f * (k + 1) * x) * np.exp(-x * (5 + 6 * k)) for k in range(4))
    return s * np.minimum(1, x / .003)
def keys(note, dur=1.8):                       # soft electric-piano-like tone
    n = int(dur * SR); x = np.arange(n) / SR; f = hz(note)
    s = np.sin(2 * np.pi * f * x + .8 * np.sin(2 * np.pi * f * 2 * x) * np.exp(-x * 3)) * np.exp(-x * 1.6)
    return s * np.minimum(1, x / .004) * np.clip((dur - x) / .15, 0, 1)
def pad(notes, dur, cutoff=1400):
    n = int(dur * SR); x = np.arange(n) / SR; s = np.zeros(n)
    for nt in notes:
        for det in (-.08, .08):
            ph = 2 * np.pi * hz(nt + det) * x; s += (2 * ((ph / (2 * np.pi)) % 1) - 1) * .25
    s = lp_fast(s, cutoff)
    return s * np.clip(x / .4, 0, 1) * np.clip((dur - x) / .5, 0, 1)
def bass(note, dur=.45):
    n = int(dur * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * hz(note) * x) + .25 * np.sin(4 * np.pi * hz(note) * x)) * np.exp(-x * 4) * np.minimum(1, x / .004)
def kick():
    n = int(.35 * SR); x = np.arange(n) / SR; f = 50 + 90 * np.exp(-x * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 9)
def clap():
    n = int(.2 * SR); x = np.arange(n) / SR; e = np.exp(-x * 30) + .6 * np.exp(-np.maximum(0, x - .012) * 35) * (x > .012)
    return np.diff(noise(n + 1)) * e * .5
def hat(open_=False):
    n = int((.18 if open_ else .05) * SR); x = np.arange(n) / SR
    return np.diff(np.diff(noise(n + 2))) * np.exp(-x * (18 if open_ else 70)) * .25
def shaker():
    n = int(.09 * SR); x = np.arange(n) / SR
    return np.diff(noise(n + 1)) * np.sin(np.pi * x / .09) ** 2 * .3

# ------------------------------------------------------------------ sound effects
def tick(pitch=1.0):
    n = int(.03 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * pitch * x) * .5 + np.diff(noise(n + 1)) * .4) * np.exp(-x * 220)
def click():
    n = int(.06 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1700 * x) * np.exp(-x * 160) + np.sin(2 * np.pi * 600 * x) * np.exp(-x * 90) * .6)
def whoosh(dur=.5, up=True, f0=300, f1=3000):
    n = int(dur * SR); x = np.arange(n) / SR; s = noise(n)
    fc = np.linspace(f0, f1, n) if up else np.linspace(f1, f0, n)
    out = np.zeros(n); z = 0.0
    a = np.exp(-2 * np.pi * fc / SR)
    for i in range(n): z = (1 - a[i]) * s[i] + a[i] * z; out[i] = z
    return out * np.sin(np.pi * x / dur) ** 1.5 * 3
def pop(f=900):
    n = int(.14 * SR); x = np.arange(n) / SR; fr = f * (1 + .8 * np.exp(-x * 40))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-x * 26)
def chime(note, dur=1.2):
    n = int(dur * SR); x = np.arange(n) / SR; f = hz(note)
    return (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 6)) * np.exp(-x * 3.2) * np.minimum(1, x / .002)
def paper(dur=.45):
    n = int(dur * SR); x = np.arange(n) / SR
    return lp_fast(np.diff(noise(n + 1)), 6000, 1) * np.sin(np.pi * x / dur) * (.6 + .4 * np.sin(2 * np.pi * 23 * x)) * 1.4
def thump():
    n = int(.6 * SR); x = np.arange(n) / SR; f = 42 + 60 * np.exp(-x * 18)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 5)

# ------------------------------------------------------------------ build
music = np.zeros((2, N)); sfx = np.zeros((2, N))
F, Dm, Bb, C, Am = [53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 48, 52]
bars = [F, Dm, Bb, C, F, Am, Bb, C]                    # one chord per 2-s bar, 0-16 s
for b, ch in enumerate(bars):
    t0 = b * 2.0
    put(music, pad([n + 12 for n in ch], 2.15, 1100 if b < 4 else 900), t0, 0, .09 if b < 2 else .05)
# section A (0-3.5): sparse plucks rising with the translation
arp = [0, 1, 2, 1]
for i in range(int(3.5 / (BEAT / 2))):
    t0 = i * BEAT / 2; ch = bars[int(t0 // 2)]
    if t0 < .45 and i % 2: continue
    put(music, pluck(ch[arp[i % 4]] + 24, .5, .9), t0, (-.35 if i % 2 else .35), .2)
    if i % 4 == 0 and t0 >= 2.0: put(music, bass(ch[0] - 12, .9), t0, 0, .2)
# section B friend (3.5-8): bouncy bass, claps, brighter plucks
for i in range(int((8.0 - 3.5) / (BEAT / 2))):
    t0 = 3.5 + i * BEAT / 2; ch = bars[min(7, int(t0 // 2))]
    put(music, pluck(ch[(i * 2) % 3] + 24 + (12 if i % 4 == 3 else 0), .45, 1.1), t0, (-.4 if i % 2 else .4), .10)
    if i % 2 == 0: put(music, bass(ch[0] - 12 + (7 if i % 4 == 2 else 0)), t0, 0, .30)
    if i % 4 == 0: put(music, kick(), t0, 0, .45)
    if i % 4 == 2: put(music, clap(), t0, 0, .28)
    put(music, hat(i % 2 == 1), t0, .25, .5)
# section C client (8-12.5): sustained keys, shaker, no claps
for b in range(4, 7):
    t0 = b * 2.0
    if t0 + 2 <= 8.0: continue
    for k, n in enumerate(bars[b]): put(music, keys(n + 12, 1.9), max(t0, 8.0) + k * .03, (k - 1) * .3, .10)
    put(music, keys(bars[b][0], 1.9), max(t0, 8.0), 0, .16)
for i in range(int((12.5 - 8.0) / (BEAT / 2))):
    t0 = 8.0 + i * BEAT / 2
    put(music, shaker(), t0, .3, .35 if i % 2 else .2)
    if i % 4 == 0: put(music, kick(), t0, 0, .22)
# section D compare (12.5-16.5): both worlds together
for i in range(int((16.5 - 12.5) / (BEAT / 2))):
    t0 = 12.5 + i * BEAT / 2; ch = bars[min(7, int(t0 // 2))]
    put(music, pluck(ch[(i * 2) % 3] + 24, .45, 1.0), t0, (-.4 if i % 2 else .4), .08)
    if i % 2 == 0: put(music, bass(ch[0] - 12), t0, 0, .28)
    if i % 4 == 0: put(music, kick(), t0, 0, .4)
    if i % 4 == 2: put(music, clap(), t0, 0, .2)
    put(music, shaker(), t0, .3, .25)
for k, n in enumerate(bars[6]): put(music, keys(n + 12, 1.9), 12.5 + k * .03, (k - 1) * .3, .07)
for k, n in enumerate(bars[7]): put(music, keys(n + 12, 1.9), 14.5 + k * .03, (k - 1) * .3, .07)
# ending: C sus on 16.5, resolve to F add9 on the mark at 17.0, ring out
put(music, pad([60, 65, 67], .6, 900), 16.5, 0, .06)
for k, n in enumerate([53, 60, 64, 67, 69, 72]): put(music, keys(n, 3.0), 17.0 + k * .025, (k - 2.5) * .15, .09)
put(music, pad([65, 69, 72, 79], 3.0, 800), 17.0, 0, .05)
put(music, bass(41, 2.5), 17.0, 0, .35)
fade = np.clip((19.9 - tt) / 1.1, 0, 1); fade[tt < 18.8] = 1; music *= fade

# effects, timed to the picture
for i in range(8): put(sfx, tick(1 + .06 * i), T['translate'] + .06 + i * .1, (i / 7 - .5) * .8, .18)          # words translate
put(sfx, whoosh(.9, True, 400, 5000), T['translate'] - .1, 0, .10)
for i, t0 in enumerate([.03, .13, .23]): put(sfx, tick(1.6), t0, .2 - .2 * i, .12)                                 # meaning words light
put(sfx, click(), 1.8, 0, .12)                                                                                       # toggle appears
put(sfx, click(), T['friend'], -.15, .35); put(sfx, whoosh(.6, True, 500, 4000), T['friend'] + .05, 0, .12)          # choose Friend
put(sfx, whoosh(.45, True, 600, 6000), T['sendFriend'] - .05, .45, .22); put(sfx, pop(1200), T['sendFriend'] + .38, .45, .25)  # send
for i in range(4): put(sfx, tick(.7), T['reply'] - .45 + i * .11, -.4, .07)                                        # typing
put(sfx, pop(700), T['reply'], -.4, .32)                                                                             # reply arrives
put(sfx, whoosh(.5, False, 400, 3000), T['back'], 0, .14)
put(sfx, click(), T['client'], .15, .35); put(sfx, paper(.6), T['client'] + .1, 0, .16)                               # choose New client
put(sfx, paper(.5), T['sign'], 0, .14)                                                                               # email chrome
put(sfx, click(), T['press'], .4, .4); put(sfx, chime(84, .9), T['press'] + .12, .4, .10); put(sfx, chime(91, 1.0), T['press'] + .24, .4, .09)
put(sfx, whoosh(.55, True, 300, 3500), T['compare'] - .05, 0, .16)
for i, nt in enumerate([77, 81, 84]): put(sfx, chime(nt, 1.0), T['link'] + i * .5 + .1, -.2 + .2 * i, .08)          # same meaning, three times
put(sfx, whoosh(.55, True, 300, 6000), T['end'], 0, .16)
put(sfx, thump(), T['mark'], 0, .45); put(sfx, chime(89, 2.2), T['mark'] + .02, 0, .06)

mix = music + sfx
mix *= .145 / np.sqrt((mix[:, :int(16.5 * SR)] ** 2).mean())       # rough loudness target before the limiter
mix = .78 * np.tanh(mix / .78)                                      # soft peak limiter
out = sys.argv[1] if len(sys.argv) > 1 else 'audio/mix_raw.wav'
def write(path, x):
    x = np.clip(x, -1, 1); d = (x.T * 32767).astype('<i2')
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
write(out, mix)
if '--stems' in sys.argv:
    d = sys.argv[sys.argv.index('--stems') + 1]; os.makedirs(d, exist_ok=True)
    k = .145 / np.sqrt(((music + sfx)[:, :int(16.5 * SR)] ** 2).mean())   # same gain as the mix, before limiting
    write(os.path.join(d, 'music.wav'), music * k); write(os.path.join(d, 'sfx.wav'), sfx * k)
print('wrote', out)
