"""Last check of a finished film.

  python check.py <film's folder> [out/preview.mp4]

Voice on time, loudness, frozen or empty pictures, single odd frames, too much flashing, and how lively it is.
Writes out/cuts.jpg: the pictures around the biggest changes. Look at it.
"""
import sys, os, glob, json, subprocess
import cv2
import numpy as np
root = sys.argv[1]; P = lambda *a: os.path.join(root, *a); f = P(sys.argv[2]) if len(sys.argv) > 2 else P('out/preview.mp4')
if not os.path.exists(f): sys.exit(f'There is no file {f}')
I = json.load(open(P('out/info.json'))); run = lambda *c: subprocess.run(c, capture_output=True)
q = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', f).stdout)['streams'][0]
a, b = map(int, q['r_frame_rate'].split('/')); fps = a / b; w, h = (90, 160) if q['height'] > q['width'] else (160, 90); bad = []
def say(t, s): bad.append(t); print(f'  {t:6.2f} s  {s}')
v = np.frombuffer(run('ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={w}:{h}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-').stdout, np.uint8).reshape(-1, h, w, 3)
print(f"{q['width']}x{q['height']}, {fps:g} pictures a second, {len(v) / fps:.2f} seconds")
g = v.mean(3); d = np.abs(np.diff(v.astype(np.int16), axis=0)).mean((1, 2, 3))
def runs(x, least, what):                                              # stretches where something stays true
    n = 0
    for i, y in enumerate(np.append(x, False)):
        if y: n += 1
        else:
            if n / fps > least: say((i - n) / fps, f'{what} for {n / fps:.2f} s')
            n = 0
runs(d < .02, .5, 'nothing moves'); runs(v.std((1, 2)).mean(1) < 14, .1, 'almost empty picture')
n2 = np.abs(v[2:].astype(np.int16) - v[:-2]).mean((1, 2, 3))
for i in range(len(n2)):
    m = min(d[i], d[i + 1])
    if m > 18 and n2[i] < .55 * m: say((i + 1) / fps, 'one single picture does not belong here')
# ---- flashing: opposite changes of light over more than a quarter of the picture. More than 3 flashes (6 changes) in a second can harm people
L = (g / 255) ** 2.2; ext = L[0].copy(); s = np.zeros_like(ext); fl = []
for i in range(1, len(L)):
    up = (L[i] - ext > .1) & (ext < .8); dn = (ext - L[i] > .1) & (L[i] < .8)
    if ((up & (s <= 0)) | (dn & (s >= 0))).mean() > .25: fl.append(i / fps)
    ext = np.where(up | dn, L[i], np.where(s > 0, np.maximum(ext, L[i]), np.where(s < 0, np.minimum(ext, L[i]), ext))); s = np.where(up, 1, np.where(dn, -1, s))
most = max([(sum(x <= y < x + 1 for y in fl), x) for x in fl], default=(0, 0)); print(f'strongest second of light changes: {most[0]} (6 is the limit)')
if most[0] > 6: say(most[1], f'too much flashing: {most[0]} light changes in one second, at ' + ', '.join(f'{y:.2f}' for y in fl if most[1] <= y < most[1] + 1))
# ---- how alive it is
st = max(1, round(fps / 15)); G = g[::st]; j = np.where(np.abs(np.diff(G, axis=0)).mean((1, 2)) > 18)[0] / 15; hard = [x for k, x in enumerate(j) if not k or x - j[k - 1] > .21]
print(f'big picture changes: {len(hard) / (len(v) / fps) * 10:.0f} in 10 seconds (8 to 16 is this style)')
gap = np.diff([0] + hard + [len(v) / fps]); k = int(gap.argmax())
if gap[k] > 2.6: say(([0] + hard)[k], f'no big change for {gap[k]:.1f} s, add a zoom or a cut on a word')
# ---- sound
au = lambda p: np.frombuffer(run('ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-').stdout, 'f4'); mix = au(f)
for n, at in [('all', 0)] if I.get('whole') else enumerate(I['LINES']):
    r = glob.glob(P('voice', f'{n}.*')) if n else []
    if not r: continue
    c = au(r[0])[:480000]; A = max(0, int((at - .5) * 16000)); m = mix[A:A + len(c) + 16000]; N = len(m) + len(c); x = np.fft.irfft(np.fft.rfft(m, N) * np.conj(np.fft.rfft(c, N)), N)[:16000]
    off = ((A + int(np.argmax(x))) / 16000 - at) * 1000; print(f'voice {n}: {off:+.0f} ms from its words')
    if abs(off) > 45: say(at, f'voice {n} is late or early')
e = [l.strip() for l in run('ffmpeg', '-hide_banner', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr.decode().splitlines()[-14:]]; print('loudness ' + ', '.join(' '.join(l.split()) for l in e if l.startswith(('I:', 'Peak:'))) + '  (about -14 LUFS, peak under -1)')
# ---- sheet of the biggest changes
top = []
for i in sorted(np.argsort(-d)[:70]):
    if not top or i - top[-1] > fps * .2: top.append(int(i))
W = 5 * w + 6; col = 4 if h > w else 2; S = np.full((max(1, -(-len(top) // col)) * (h + 14), col * W, 3), 34, np.uint8)
for n, i in enumerate(top):
    x, y = n % col * W, n // col * (h + 14); cv2.putText(S, f'{i / fps:.2f} s', (x + 2, y + 10), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 230, 255), 1, cv2.LINE_AA)
    q = np.hstack(v[max(0, i - 1):i + 4])[..., ::-1]; S[y + 13:y + 13 + h, x:x + q.shape[1]] = q
cv2.imwrite(P('out/cuts.jpg'), S, [cv2.IMWRITE_JPEG_QUALITY, 88])
print('No problems found. Look at out/cuts.jpg, then watch it once with sound.' if not bad else f'{len(bad)} thing(s) to look at. Closing the camera shutter gives a short empty picture on purpose.')
