"""Checks the finished MP4: format, colour, frozen/black frames, flashing, loudness, sound sync."""
import json, re, subprocess, sys
import numpy as np
f = "out/ahmed-edit-glow.mp4"; T = json.load(open("timing.json")); R = {}
ff = lambda *a: subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", *a], stdout=subprocess.PIPE, check=True).stdout
info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f])); v, a = info["streams"]
R[f"{v['width']}x{v['height']} {v['r_frame_rate']} {v['pix_fmt']} {v['color_space']} + {a['codec_name']} {info['format']['duration']}s"] = (v["width"], v["height"], v["r_frame_rate"], v["color_space"]) == (1080, 1920, "60/1", "bt709") and abs(float(info["format"]["duration"]) - 15) < .05
w, h = 108, 192
F = np.frombuffer(ff("-i", f, "-vf", f"scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv,format=rgb24", "-f", "rawvideo", "-"), np.uint8).reshape(-1, h, w, 3).astype(np.float32)
d = np.abs(np.diff(F, axis=0)).mean((1, 2, 3)); R[f"{len(F)} frames, {(d == 0).sum()} frozen"] = len(F) == 900 and (d == 0).sum() == 0
R[f"darkest frame mean {F.mean((1,2,3)).min():.0f}"] = F.mean((1, 2, 3)).min() > 5
hx = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]); P = T["palette"]
for n, t, y, x in (("ember in the mark", 13.0, 56, 44), ("box fill", 2.9, 90, 20)):   # x, y in the 108x192 frame
    c = np.median(F[int(t * 60)][y - 1:y + 2, x - 1:x + 2].reshape(-1, 3), 0); print("INFO", n, c)
hook = F[0][126:134, 15:93].max(2); R[f"frame 1 hook text brightness {np.percentile(hook, 95):.0f}"] = np.percentile(hook, 95) > 200
# WCAG-style general flash: opposing relative-luminance swings >= 10% over a quarter of the screen, at most 3 pairs a second
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); Y = lin(F / 255) @ np.array([.2126, .7152, .0722]); step = np.diff(Y, axis=0); ev = []
for i in range(0, len(Y) - 4, 2):
    q = Y[i + 4] - Y[i]; dark = np.minimum(Y[i + 4], Y[i]) < .8
    for s in (1, -1):
        if ((s * q > .1) & dark).mean() > .25 and (not ev or ev[-1][1] != s): ev.append((i / 60, s))
worst = max(sum(t <= e[0] < t + 1 for e in ev) for t in np.arange(0, 14, .1)); R[f"flash swings in the worst second: {worst} (limit 6)"] = worst <= 6
e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", f, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
I, pk = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+)", e)[-1]); R[f"{I} LUFS, true peak {pk} dBTP"] = abs(I + 14) <= 1 and pk <= -1
band = lambda flt: np.frombuffer(ff("-i", f, "-af", flt, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"), np.int16).astype(np.float32) / 32768
# clicks and snaps are timed above 1.5 kHz; the logo boom is timed below 150 Hz, because a riser leads into it on purpose
hi, lo, late = band("highpass=f=1500:p=2,highpass=f=1500:p=2"), band("lowpass=f=150:p=2"), []
for t, A in ((1.75, lo), (5.35, hi), (7.0, hi), (9.0, hi), (9.5, hi), (14.0, hi)):
    i0 = int(round((t - .03) * 48000)); env = np.abs(A[i0:i0 + 110 * 48]).reshape(-1, 48).max(1); late.append((np.argmax(env > env.max() / 2) - 30) / 1000 * 60)   # first millisecond above half the local peak
R["sound after picture, in frames: " + " ".join(f"{q:.1f}" for q in late)] = all(-.3 <= q <= 3 for q in late)
for k, ok in R.items(): print("PASS" if ok else "FAIL", k)
sys.exit(not all(R.values()))
