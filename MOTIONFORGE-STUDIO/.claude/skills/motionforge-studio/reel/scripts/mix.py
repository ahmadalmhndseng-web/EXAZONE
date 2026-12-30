"""Put voice, music and soft sounds together, then join them with the pictures.

  python mix.py <reel folder> [draft|preview|final]

Needs out/info.json (node render.mjs <reel> info). Music is optional: music.mp3 (or .wav, .m4a) in the reel folder.
The soft sounds are made here, so nothing has to be downloaded. To use your own, put pop.wav, whoosh.wav, click.wav,
tick.wav, key.wav or camera.wav in a folder called sounds/.
music.json is optional too: {"start": 45.6, "keys": [[0,0],[13.2,0],[15.5,-14]]} starts 45.6 s into the track and changes its
loudness in dB at those seconds of the reel. A film of style 30 brings its own sounds/ and more of them, louder in their place.
A recording in one piece is voice/all.wav; then every line in words.js says when it starts (at).
"""
import sys, os, re, glob, json, shutil, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
root = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'final'; P = lambda *a: os.path.join(root, *a)
I = json.load(open(P('out/info.json'))); R = 48000; END = I['END']; N = int(END * R); db = lambda x: 10 ** (x / 20); t = np.arange(N) / R
def load(f, d=None):
    c = ['ffmpeg', '-v', 'error', '-i', f] + (['-t', str(d)] if d else []) + ['-ac', '2', '-ar', str(R), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).copy()
rms = lambda x: float(np.sqrt((x ** 2).mean()) + 1e-9)
# ---- soft sounds, drawn as waves
rng = np.random.default_rng(4); T = lambda d: np.arange(int(d * R)) / R
band = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=R, output='sos'), x)
def make(k, v):
    if k == 'pop': x = T(.13); y = np.sin(2 * np.pi * (330 * x + 28 * (1 - np.exp(-x * 60)))) * np.exp(-x * 42) * np.clip(x / .002, 0, 1)
    elif k == 'whoosh': x = T(.5); e = np.sin(np.pi * x / .5) ** 2.2; n = rng.standard_normal(len(x)); m = x / .5; y = e * (band(n, 250, 900) * (1 - m) + band(n, 700, 2600) * m * .8)
    elif k == 'click': x = T(.09); y = np.sin(2 * np.pi * 150 * x) * np.exp(-x * 55) + .35 * band(rng.standard_normal(len(x)), 1200, 4200) * np.exp(-x * 260)
    elif k == 'tick': x = T(.04); y = band(rng.standard_normal(len(x)), 2200, 5200) * np.exp(-x * 190)
    elif k == 'key': x = T(.06); y = band(rng.standard_normal(len(x)), 900 + v * 160, 3600) * np.exp(-x * 120) + .3 * np.sin(2 * np.pi * (210 + v * 17) * x) * np.exp(-x * 90)
    else: x = T(.16); n = band(rng.standard_normal(len(x)), 1500, 6000); y = n * np.exp(-x * 130) + .8 * n * np.exp(-np.clip(x - .075, 0, 1) * 130) * (x > .075)
    y = y / np.abs(y).max(); y[-200:] *= np.linspace(1, 0, 200); return np.stack([y, y], 1).astype('f4')
LEVEL = dict(pop=-21, whoosh=-24, click=-18, tick=-23, key=-24, camera=-24); bank = {}
LIVELY = os.path.exists(P('sounds/suck.wav'))  # style 30
if LIVELY: LEVEL.update(thump=-9, camera=-13, snap=-16, swish=-22, deep=-20, suck=-22, toggle=-19)
def sound(k, i):
    v = i % 3 if k == 'key' else 0
    if (k, v) not in bank:
        f = P('sounds', k + '.wav'); x = load(f) if os.path.exists(f) else make(k, v); bank[k, v] = x / np.abs(x).max()
    return bank[k, v]
def add(track, x, at):
    a = max(0, int(at * R)); x = x[:max(0, N - a)]; track[a:a + len(x)] += x
# ---- voice, every line at the same loudness
vo = np.zeros((N, 2), 'f4')
for i, at in [('all', 0)] if I.get('whole') else enumerate(I['LINES']):
    f = glob.glob(P('voice', f'{i}.*')) if i else []
    if not f: continue
    v = load(f[0]); loud = np.abs(v).max(1) > .02; v *= db(-17) / rms(v[loud] if loud.any() else v); f_ = 240
    v[:f_] *= np.linspace(0, 1, f_)[:, None]; v[-f_:] *= np.linspace(1, 0, f_)[:, None]; add(vo, v, at)
env = np.sqrt(np.convolve((vo ** 2).mean(1), np.ones(7200) / 7200, 'same')); speaking = env > .03
# ---- music, well under the voice and a little lower while somebody speaks
mu = np.zeros((N, 2), 'f4'); m = [f for f in glob.glob(P('music.*')) if f.rsplit('.', 1)[1].lower() in ('mp3', 'wav', 'm4a', 'aac', 'ogg', 'flac')]
if m:
    J = json.load(open(P('music.json'))) if os.path.exists(P('music.json')) else {}
    x = load(m[0], END + J.get('start', 0))[round(J.get('start', 0) * R):]
    if LIVELY: x = sosfilt(butter(2, 90, 'high', fs=R, output='sos'), x, axis=0).astype('f4')  # its thumps need the deep end for themselves
    if J.get('keys'): x *= (10 ** (np.interp(np.arange(len(x)) / R, *zip(*J['keys'])) / 20))[:, None].astype('f4')
    x *= db(-31.5) / rms(x); x = x[:len(mu)]; mu[:len(x)] = x; duck = 1 - .42 * np.clip(env / .06, 0, 1); duck = np.convolve(duck, np.ones(9600) / 9600, 'same')
    mu *= (duck * np.clip(t / .3, 0, 1) * np.clip((END - t) / 1.6, 0, 1))[:, None]
fx = np.zeros((N, 2), 'f4'); n = 0
for k, at, g, *pan in I['CUES']:
    if k not in LEVEL: sys.exit(f'Unknown sound "{k}". Use: {", ".join(LEVEL)}')
    if g <= 0 or at < 0 or at > END - .1: continue
    p = float(np.clip(pan[0] if pan else 0, -1, 1)); add(fx, sound(k, n) * db(LEVEL[k] + 20 * np.log10(g) + n % 4 * .4) * np.array([1 - max(p, 0), 1 + min(p, 0)], 'f4'), at); n += 1
if LIVELY: fx *= np.convolve(1 - .3 * np.clip(env / .06, 0, 1), np.ones(4800) / 4800, 'same')[:, None]  # many sounds: they step back about 3 dB under speech
wavfile.write(P('out/mix-raw.wav'), R, (vo + mu + fx).astype('f4'))
if not speaking.any(): print(f'{n} sounds, no voice files found')
else:
    d = lambda a, b: 20 * np.log10(rms(a[speaking]) / rms(b[speaking]))
    print(f'{n} sounds' + (f', voice is {d(vo, mu):.0f} dB above the music (15 to 18 is good)' if m else ', no music file found'))
base = ['ffmpeg', '-hide_banner', '-y', '-i', P('out/mix-raw.wav'), '-af']; aim = 'loudnorm=I=-14:TP=-1.2:LRA=11'
r = subprocess.run(base + [aim + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
q = dict(re.findall(r'"(input_\w+|target_offset)" : "([-\d.inf]+)"', r))
extra = f":measured_I={q['input_i']}:measured_TP={q['input_tp']}:measured_LRA={q['input_lra']}:measured_thresh={q['input_thresh']}:offset={q['target_offset']}:linear=true" if 'inf' not in ''.join(q.values()) else ''
subprocess.run(base + [aim + extra, '-ar', str(R), P('out/mix.wav')], capture_output=True, check=True)
if which not in ('draft', 'preview', 'final'): sys.exit('Say draft, preview or final')
fr = P('out', 'frames-' + which)
if not os.path.exists(fr + '/fps.txt'): sys.exit(f'Sound is ready in out/mix.wav. There are no {which} pictures yet: run node render.mjs <reel> {which}')
o = P('out', which + '.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', open(fr + '/fps.txt').read().strip(), '-i', fr + '/f%05d.jpg', '-i', P('out/mix.wav'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23' if which == 'draft' else '17', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', o], check=True)
shutil.rmtree(fr)  # thousands of pictures, now in the film
print('Saved', o)
