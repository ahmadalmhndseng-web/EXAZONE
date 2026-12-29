"""Last check of a finished file: frozen pictures, sudden jumps, blank moments, late voice.

  python check.py <reel folder> [out/preview.mp4]
"""
import sys, os, glob, json, subprocess
import numpy as np
root = sys.argv[1]; P = lambda *a: os.path.join(root, *a); f = P(sys.argv[2]) if len(sys.argv) > 2 else P('out/preview.mp4')
I = json.load(open(P('out/info.json')))
if not os.path.exists(f): sys.exit(f'There is no file {f}')
probe = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', f], capture_output=True, text=True).stdout)['streams'][0]
a, b = map(int, probe['r_frame_rate'].split('/')); fps = a / b; w = 108 if probe['height'] > probe['width'] else 192; h = 300 - w
v = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={w}:{h}', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).reshape(-1, h, w).astype(np.int16)
print(f"{probe['width']}x{probe['height']}, {fps:g} fps, {len(v) / fps:.2f} seconds"); found = 0
def say(t, s):
    global found; found += 1; print(f'  {t:6.2f} s  {s}')
d = np.abs(np.diff(v, axis=0)).mean((1, 2)); cuts = [s[0] for s in I['scenes']]
run = 0
for i, x in enumerate(np.append(d, 9)):
    if x < .02: run += 1
    else:
        if run / fps > 1.2: say((i - run) / fps, f'nothing moves for {run / fps:.1f} s')
        run = 0
for i in range(len(d)):
    m = np.median(d[max(0, i - 6):i + 7])
    if d[i] > 3 * m + 2.2 and not any(-.1 < i / fps - c < .5 for c in cuts): say((i + 1) / fps, 'the picture jumps')
flat = v.std((1, 2)) < 5; run = 0
for i, x in enumerate(np.append(flat, False)):
    if x: run += 1
    else:
        if run / fps > .45: say((i - run) / fps, f'almost empty picture for {run / fps:.1f} s')
        run = 0
au = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, 'f4')
mix = au(f)
for i, s in [('all', 0)] if I.get('whole') else enumerate(I['LINES']):
    g = glob.glob(P('voice', f'{i}.*')) if i else []
    if not g: continue
    c = au(g[0]); c = c[:480000]; A = max(0, int((s - .3) * 16000)); seg = mix[A:A + len(c) + 9600]; n = 2 * max(len(seg), len(c))
    x = np.fft.irfft(np.fft.rfft(seg, n) * np.conj(np.fft.rfft(c, n)))[:9600]; off = (int(np.argmax(np.abs(x))) - (int(s * 16000) - A)) / 16
    if abs(off) > 45: say(s, f'the voice ({i}) is {off:.0f} ms away from its words')
print('No problems found. Now watch it once with sound and once without.' if not found else f'{found} thing(s) to look at. Open those moments with: node render.mjs <reel> stills <seconds>')
