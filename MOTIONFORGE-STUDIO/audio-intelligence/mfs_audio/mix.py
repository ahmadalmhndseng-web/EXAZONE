"""Build voice, music and effects stems from a timeline, then the mastered mix."""
import re
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

from mfs_core.media import ffmpeg, ffmpeg_log, read_audio

from . import synth

SR = synth.SR


def db(x):
    return 10 ** (x / 20)


def _place(track, x, at, gain=1.0):
    i = int(round(at * SR))
    a, b = max(0, i), min(len(track), i + len(x))
    if b > a:
        track[a:b] += gain * x[a - i:b - i]


def voice_stem(tl, load, n):
    out, fps = np.zeros((n, 2), np.float32), tl["canvas"]["fps"]
    v = tl["audio"].get("voice", {})
    if not v.get("enabled", True):
        return out
    edge = int(0.006 * SR)  # a short fade at every cut prevents clicks
    ramp = np.linspace(0, 1, edge)[:, None]
    for s in tl["segments"]:
        a = load(s["source"])
        x = a[int(round(s["in"] / fps * SR)):int(round(s["out"] / fps * SR))].copy()
        if len(x) > 2 * edge:
            x[:edge] *= ramp
            x[-edge:] *= ramp[::-1]
        _place(out, x, s["start"] / fps)
    if out.any():
        out = sosfiltfilt(butter(2, 70, "highpass", fs=SR, output="sos"), out, axis=0).astype(np.float32)
    return out * db(v.get("gain_db", 0))


def _loudness_envelope(x, win=0.05):
    k = int(win * SR)
    p = np.convolve((x ** 2).mean(1), np.ones(k) / k, "same")
    return np.sqrt(np.maximum(p, 0))


def duck_curve(voice, depth_db, attack=0.12, release=0.45):
    """Gain for the music: down while somebody speaks, back up in the gaps."""
    n, step = len(voice), 480
    if not voice.any():
        return np.ones(n, np.float32)
    env = _loudness_envelope(voice)[::step]
    on = env > max(0.05 * np.percentile(env, 95), 1e-3)
    ahead = int(attack * SR / step)
    on = np.array([on[i:i + ahead + 1].any() for i in range(len(on))])  # start before the word
    low, g, cur = db(depth_db), np.empty(len(on)), 1.0
    ka, kr = 1 - np.exp(-step / SR / (attack / 3)), 1 - np.exp(-step / SR / (release / 2))
    for i, o in enumerate(on):
        cur += (low - cur) * ka if o else (1 - cur) * kr
        g[i] = cur
    return np.interp(np.arange(n), np.arange(len(g)) * step, g).astype(np.float32)


def music_stem(tl, asset, n):
    m = tl["audio"].get("music")
    if not m or not m.get("enabled", True):
        return np.zeros((n, 2), np.float32)
    if m.get("asset"):
        x = read_audio(asset(m["asset"]), SR)[int(m.get("offset", 0) * SR):]
        if len(x) < n:  # loop with a crossfade
            f = min(SR // 2, len(x) // 4)
            r = np.linspace(0, 1, f)[:, None]
            while len(x) < n:
                y = read_audio(asset(m["asset"]), SR)
                x = np.concatenate([x[:-f], x[-f:] * (1 - r) + y[:f] * r, y[f:]])
    else:
        x, _ = synth.music(m["mood"], n / SR + 0.1, m.get("bpm"), drop=m.get("drop"), gaps=m.get("gaps", ()), cuts=m.get("cuts"), stops=m.get("stops", ()))
    x = x[:n].astype(np.float32)
    out = np.zeros((n, 2), np.float32)
    out[:len(x)] = x
    f = int(min(m.get("fade_out", 1.2) * SR, n))
    if f:
        out[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]
    return out * db(m.get("gain_db", -9))


def sfx_stem(tl, n, asset=None):
    """Built-in sounds by `name` (their loudest point lands on t), and files of the project by `asset` (they start at t)."""
    out = np.zeros((n, 2), np.float32)
    for e in tl["audio"].get("sfx", []):
        if e.get("enabled", True) and "asset" in e:
            _place(out, read_audio(asset(e["asset"]), SR), e["t"], db(e.get("gain_db", -8)))
        elif e.get("enabled", True):
            _place(out, synth.SFX[e["name"]](), e["t"] - synth.PEAK.get(e["name"], 0.0), db(e.get("gain_db", -8)))
    return out


def measure(path):
    """Integrated loudness (LUFS) and true peak (dBTP), by FFmpeg's EBU R128 meter."""
    log = ffmpeg_log("-i", path, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-")
    tail = log[log.rindex("Summary:"):]
    val = lambda key: float(re.search(rf"{key}:\s*(-?[\d.]+|-inf|nan)", tail)[1])
    return {"lufs": val("I"), "peak_db": val("Peak")}


def _voice_gain(voice):
    """Bring speech to a fixed level, so music gains mean the same thing on every recording."""
    if not voice.any():
        return 1.0
    env = _loudness_envelope(voice)
    loud = env[env > 0.1 * env.max()]
    return float(np.clip(db(-18) / max(np.sqrt((loud ** 2).mean()), 1e-5), 0.1, 30))


def build(tl, load_source, asset, cfg, out_dir):
    """Write voice.wav, music.wav, sfx.wav and mix.wav. Returns measurements of the mix.

    The stems carry the final gains, so in any editor they add up to the mix before its peak limiter.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    n = int(round(tl["duration_frames"] / tl["canvas"]["fps"] * SR))
    voice = voice_stem(tl, load_source, n)
    voice = voice * _voice_gain(voice)
    m = tl["audio"].get("music") or {}
    music = music_stem(tl, asset, n) * duck_curve(voice, m.get("duck_db", cfg["duck_db"]))[:, None]
    stems = {"voice": voice, "music": music, "sfx": sfx_stem(tl, n, asset)}
    raw = sum(stems.values())
    out = out_dir / "mix.wav"
    if np.abs(raw).max() < 1e-5:
        for name, x in {**stems, "mix": raw}.items():
            sf.write(out_dir / f"{name}.wav", x, SR, subtype="PCM_24")
        return {"lufs": float("-inf"), "peak_db": float("-inf"), "silent": True}
    with tempfile.TemporaryDirectory(dir=out_dir) as d:
        pre = Path(d) / "pre.wav"
        sf.write(pre, raw, SR, subtype="FLOAT")
        gain = cfg["target_lufs"] - measure(pre)["lufs"]
        ceiling = db(cfg["true_peak_db"] - 0.5)
        for _ in range(4):  # limiting lowers loudness a little; correct for it
            ffmpeg("-i", pre, "-af", f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={ceiling:.5f}:attack=2:release=60:level=0:latency=1,"
                   f"aresample={SR}", "-t", f"{n / SR:.6f}", "-c:a", "pcm_s24le", out)
            got = measure(out)
            miss = cfg["target_lufs"] - got["lufs"]
            if abs(miss) < 0.3:
                break
            gain += float(np.clip(miss, -6, 6))
    for name, x in stems.items():
        sf.write(out_dir / f"{name}.wav", x * db(gain), SR, subtype="FLOAT")
    return {**got, "silent": False, "gain_db": round(gain, 2)}
