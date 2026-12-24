"""Checks the encoded MP4, not the source frames: format, loop seam, colour, black or frozen frames."""
import json, subprocess, sys
import numpy as np
f = sys.argv[1] if len(sys.argv) > 1 else "out/swiss-chronometer.mp4"
T = json.load(open("timing.json"))
st = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-of", "json", f]))["streams"][0]
print({k: st.get(k) for k in ("codec_name", "width", "height", "r_frame_rate", "nb_read_packets", "pix_fmt", "color_space", "color_primaries", "color_transfer")})
w, h = 270, 480
raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-vf", f"scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)
d = np.array([np.abs(v[i + 1] - v[i]).mean() for i in range(len(v) - 1)])
seam, p90 = np.abs(v[0] - v[-1]).mean(), np.percentile(d, 90)
hexv = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)])
o, c = hexv(T["palette"]["obsidian"]), hexv(T["palette"]["chalk"])
po, pc = np.median(v[0][460:476, 200:260].reshape(-1, 3), 0), np.median(v[0][250:270, 60:85].reshape(-1, 3), 0)
R = {
    "frame count": len(v) == T["fps"] * T["duration"],
    f"loop seam {seam:.3f} <= p90 {p90:.3f}": seam <= p90,
    f"obsidian {po} vs {o}": np.abs(po - o).max() <= 3,
    f"chalk {pc} vs {c}": np.abs(pc - c).max() <= 3,
    f"frozen frames: {(d == 0).sum()}": (d == 0).sum() == 0,
    f"darkest frame mean {v.mean((1, 2, 3)).min():.1f} (no black frame)": v.mean((1, 2, 3)).min() > 15,
    f"motion on frame 1: {d[0]:.3f}": d[0] > 0,
}
for k, ok in R.items(): print("PASS" if ok else "FAIL", k)
print("largest jumps at", sorted((round((i + 1) / T["fps"], 2), round(float(d[i]), 1)) for i in np.argsort(d)[-6:]))
sys.exit(not all(R.values()))
