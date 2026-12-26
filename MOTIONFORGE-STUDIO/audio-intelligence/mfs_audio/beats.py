"""Tempo and beat positions of any music file (spectral flux + dynamic programming, after Ellis 2007)."""
import numpy as np


def envelope(x, sr, hop=512, win=2048):
    """Onset strength per hop."""
    x = np.pad(x, (win // 2, win))
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
    mag = np.abs(np.fft.rfft(frames, axis=1))
    edges = np.unique(np.geomspace(2, win // 2, 41).astype(int))
    bands = np.stack([mag[:, a:b].mean(1) for a, b in zip(edges, edges[1:])], 1)
    flux = np.maximum(0, np.diff(np.log1p(100 * bands / (bands.max() + 1e-9)), axis=0, prepend=0)).sum(1)
    flux[0] = 0
    k = np.hanning(int(0.8 * sr / hop) | 1)
    flux = np.maximum(0, flux - np.convolve(flux, k / k.sum(), "same"))
    return flux / (flux.std() + 1e-9), sr / hop


def detect(x, sr):
    """{"bpm", "beats", "confidence"}. confidence near 0 means there is no steady beat; do not sync to it."""
    env, rate = envelope(x, sr)
    if len(env) < rate * 2 or not env.any():
        return {"bpm": None, "beats": [], "confidence": 0.0}
    ac = np.correlate(env, env, "full")[len(env) - 1:]
    ac /= ac[0] + 1e-9
    lags = np.arange(int(rate * 60 / 200), min(len(ac) - 1, int(rate * 60 / 55)))
    prior = np.exp(-0.5 * (np.log2(60 * rate / lags / 118) / 0.7) ** 2)
    best = lags[np.argmax(ac[lags] * prior)]
    y0, y1, y2 = ac[best - 1:best + 2]
    period = best + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12)
    score, back = env.copy(), np.full(len(env), -1)
    lo, hi = int(period * 0.5), int(period * 2)
    pen = -100 * np.log(np.arange(lo, hi + 1) / period) ** 2
    for i in range(lo, len(env)):
        a = max(0, i - hi)
        prev = score[a:i - lo + 1]
        c = prev + pen[::-1][-len(prev):]
        j = int(np.argmax(c))
        if c[j] > 0:
            score[i] += c[j]
            back[i] = a + j
    i = len(env) - int(period) + int(np.argmax(score[-int(period):])) if len(env) > period else int(np.argmax(score))
    seq = []
    while i >= 0:
        seq.append(i)
        i = back[i]
    beats = np.array(seq[::-1]) / rate
    if len(beats) > 3:
        period = np.median(np.diff(beats)) if len(beats) < 8 else (np.polyfit(np.arange(len(beats)), beats, 1)[0])
    else:
        period = period / rate
    return {"bpm": round(60 / float(period), 2), "beats": [round(float(b), 3) for b in beats], "confidence": round(float(np.clip((ac[best] - 0.3) / 0.7, 0, 1)), 3)}  # noise measures just under 0.3


def levels(x, sr, rate, bands=24):
    """Band levels 0..1 per video frame, for audio-reactive graphics."""
    hop, win = sr / rate, 2048
    n = int(len(x) / hop)
    x = np.pad(x, (win // 2, win))
    edges = np.geomspace(60, 9000, bands + 1) / sr * win
    out = np.zeros((n, bands))
    w = np.hanning(win)
    for i in range(n):
        a = int(i * hop)
        m = np.abs(np.fft.rfft(x[a:a + win] * w))
        out[i] = [m[int(e):max(int(e) + 1, int(f))].mean() for e, f in zip(edges, edges[1:])]
    out = np.log1p(out * 4)
    out /= np.percentile(out, 99, axis=0) + 1e-6
    for i in range(1, n):
        out[i] = np.maximum(out[i], out[i - 1] * 0.8)
    return np.round(np.clip(out, 0, 1), 3).tolist()
