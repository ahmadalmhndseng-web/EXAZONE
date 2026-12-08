#!/usr/bin/env python3
"""47.9 AUDIO EXTRACTION & ANALYSIS.

Extracts the audio track (never modifies the source) and measures, from the
audio samples only:

  * onsets (spectral flux) with strength
  * tempo + beat grid (onset autocorrelation; reported only when periodic)
  * impacts   - noisy (non-tonal) onsets with low-band energy and a long (>0.25 s)
                decay; short kicks are onsets/beats, tonal notes are accents, not impacts
  * whooshes  - 0.15-1.5 s swells of high-band noise (rise then fall)
  * silences  - stretches below -45 dBFS relative to the file peak
  * speech-like stretches (syllabic 3-8 Hz modulation of the voice band) -
    a heuristic, NOT speech recognition; music with vocals can trigger it
  * loudness: integrated LUFS / true peak via FFmpeg ebur128
  * dynamic changes (envelope jumps / drops)

Nothing here is inferred from the picture: an event is reported only if it
is in the samples. If the file has no audio stream, audio.json says so.

Usage: python3 extract_audio.py VIDEO [--workdir DIR] [--keep-wav]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nexad_common import default_workdir, load_probe, log, rnd, run, runs, smooth, tc, write_json  # noqa: E402

SR = 22050
HOP = 256
NFFT = 1024


def load_audio(video, wd, keep):
    wav = wd / "audio_mono_22k.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
         "-c:a", "pcm_s16le", str(wav)])
    raw = run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"]).stdout
    y = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if not keep:
        wav.unlink(missing_ok=True)
    return y, (wav if keep else None)


def stft_mag(y):
    n = 1 + max(0, (len(y) - NFFT) // HOP)
    win = np.hanning(NFFT)
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    frames = y[idx] * win
    return np.abs(np.fft.rfft(frames, axis=1))


def peaks(x, thr, min_dist):
    out = []
    last = -10 ** 9
    for i in range(1, len(x) - 1):
        if x[i] > thr[i] and x[i] >= x[i - 1] and x[i] >= x[i + 1] and i - last >= min_dist:
            out.append(i)
            last = i
    return out


def loudness(video):
    r = run(["ffmpeg", "-nostats", "-v", "info", "-i", str(video), "-map", "0:a:0", "-af", "ebur128=peak=true",
             "-f", "null", "-"], check=False)
    txt = r.stderr.decode("utf-8", "replace")
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    lra = re.findall(r"LRA:\s+([\d.]+) LU", txt)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    return {"integrated_lufs": float(i[-1]) if i else None, "loudness_range_lu": float(lra[-1]) if lra else None,
            "true_peak_dbfs": float(tp[-1]) if tp else None, "evidence": "measured (FFmpeg ebur128)"}


def analyse(y):
    dur = len(y) / SR
    S = stft_mag(y)
    fr = np.fft.rfftfreq(NFFT, 1 / SR)
    # flux at frame i reflects energy entering the window's leading half -> 0.75*NFFT anchor
    t = (np.arange(len(S)) * HOP + 0.75 * NFFT) / SR
    fps_env = SR / HOP
    # envelopes
    rms = np.sqrt(np.convolve(y ** 2, np.ones(HOP) / HOP, mode="same")[::HOP][: len(S)] + 1e-12)
    peak = np.abs(y).max() + 1e-12
    db = 20 * np.log10(rms / peak + 1e-12)
    logS = np.log1p(S * 10)
    flux = np.maximum(0, np.diff(logS, axis=0)).sum(1)
    flux = np.concatenate([[0], flux])
    flux_n = flux / (flux.max() + 1e-9)
    # adaptive onset threshold
    med = np.array([np.median(flux_n[max(0, i - 20): i + 20]) for i in range(len(flux_n))])
    thr = med + 0.08 + 0.5 * np.std(flux_n)
    on_idx = peaks(flux_n, thr, int(0.06 * fps_env))
    low = S[:, fr < 150].sum(1)
    high = S[:, (fr > 2000) & (fr < 9000)].sum(1)
    total = S.sum(1) + 1e-9
    lflux = np.concatenate([[0], np.maximum(0, np.diff(np.log1p(S[:, fr < 200] * 10), axis=0)).sum(1)])
    lflux_n = lflux / (lflux.max() + 1e-9)
    # sample-level envelope (1 ms) for precise onset times
    k = max(1, SR // 1000)
    env1 = np.convolve(np.abs(y), np.ones(k) / k, mode="same")

    def refine(ti):
        a = max(0, int((ti - 0.035) * SR))
        b = min(len(y), int((ti + 0.035) * SR))
        seg = env1[a:b]
        if len(seg) < 10:
            return ti
        base = float(np.percentile(seg[: max(1, len(seg) // 4)], 50))
        top = float(seg.max())
        if top <= base * 1.5:
            return ti
        j = int(np.argmax(seg > base + 0.3 * (top - base)))
        return (a + j) / SR

    # low-band onsets (kicks, booms) that the full-band detector can miss under noise
    lmed = np.array([np.median(lflux_n[max(0, i - 20): i + 20]) for i in range(len(lflux_n))])
    l_idx = peaks(lflux_n, np.maximum(0.25, 4 * lmed), int(0.06 * fps_env))
    lowmax = low.max() + 1e-9
    l_idx = [i for i in l_idx if low[i: i + 3].max() > 0.15 * lowmax                 # real low-end energy
             and 20 * np.log10((low[i: i + 3].max() + 1e-9) / (low[max(0, i - 3)] + 1e-9)) > 6]  # sharp attack
    md = int(0.04 * fps_env)
    full_set = set(on_idx)
    low_only = {i for i in l_idx if all(abs(i - j) > 2 for j in on_idx)}
    on_idx = sorted(full_set | low_only)
    band = (fr > 500) & (fr < 8000)
    onsets = []
    for i in on_idx:
        a, b = i, min(len(S) - 1, i + int(0.08 * fps_env))
        lowr = float(low[a:b + 1].mean() / total[a:b + 1].mean())
        ti = refine(t[i]) if i in full_set else float(t[i])
        # decay: time for the level to fall 12 dB below the onset peak
        pk = int(np.argmax(db[i: i + int(0.1 * fps_env) + 1])) + i
        after = np.nonzero(db[pk:] < db[pk] - 12)[0]
        decay = float(after[0] / fps_env) if len(after) else float((len(db) - pk) / fps_env)
        sub = S[i:i + 3, band] + 1e-9
        flat = float(np.mean(np.exp(np.mean(np.log(sub), 1)) / np.mean(sub, 1)))
        onsets.append({"time": rnd(ti, 4), "tc": tc(ti), "strength": rnd(flux_n[i], 3),
                       "spectral_flatness": rnd(flat, 3),
                       "low_band_strength": rnd(float(lflux_n[max(0, i - 1): i + md + 2].max()), 3),
                       "low_band_own": rnd(float(lflux_n[max(0, i - 1): i + 2].max()), 3),
                       "low_freq_share": rnd(lowr, 3), "decay_12db_s": rnd(decay, 3),
                       "level_dbfs_rel": rnd(db[pk], 1)})
    # tempo from onset autocorrelation
    env = flux_n - smooth(flux_n, int(fps_env))
    env = np.maximum(env, 0)
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    ac /= ac[0] + 1e-9
    lags = np.arange(len(ac)) / fps_env
    band = (lags >= 60 / 200) & (lags <= 60 / 60)
    tempo = None
    if band.any() and dur > 3:
        li = np.nonzero(band)[0]
        best = li[np.argmax(ac[li])]
        strength = float(ac[best])
        # prefer the 70-160 BPM octave
        bpm = 60 / lags[best]
        for mult in (2, 0.5):
            cand = bpm * mult
            if 70 <= cand <= 160 and not (70 <= bpm <= 160):
                bpm = cand
        # refine with parabolic interpolation
        if 0 < best < len(ac) - 1:
            y0, y1, y2 = ac[best - 1], ac[best], ac[best + 1]
            off = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-9)
            bpm_ref = 60 / ((best + off) / fps_env)
            if abs(bpm_ref - 60 / lags[best]) < 3:
                bpm = bpm * bpm_ref / (60 / lags[best])
        if strength > 0.25 and len(onsets) >= 6:
            period = 60 / bpm
            # phase: maximise onset energy on the grid
            phases = np.linspace(0, period, 100, endpoint=False)
            scores = []
            pulse = flux_n + 2.0 * lflux_n     # beats are usually carried by the low end (kick)
            for ph in phases:
                grid = np.arange(ph, dur, period)
                gi = np.clip(np.round(grid * fps_env).astype(int), 0, len(flux_n) - 1)
                scores.append(sum(pulse[max(0, g - 1): g + 2].max() for g in gi))
            ph = phases[int(np.argmax(scores))]
            # snap the grid phase to the refined onset times that sit on it
            on_ts = np.array([o["time"] for o in onsets])
            near_on = [on_ts[np.argmin(np.abs(on_ts - g))] - g for g in np.arange(ph, dur, period)
                       if np.min(np.abs(on_ts - g)) < 0.06]
            if near_on:
                ph = (ph + float(np.median(near_on))) % period
            beats = np.arange(ph, dur, period)
            on_t = np.array([o["time"] for o in onsets])
            hit = [float(np.min(np.abs(on_t - b))) for b in beats] if len(on_t) else []
            tempo = {"bpm": rnd(bpm, 2), "periodicity": rnd(strength, 3), "beat_period_s": rnd(period, 4),
                     "first_beat": rnd(ph, 4), "beats": [rnd(b, 4) for b in beats],
                     "beats_with_onset_within_50ms": int(sum(h < 0.05 for h in hit)),
                     "evidence": "estimated (autocorrelation of onset envelope + grid phase fit)"}
    # impacts: strong onsets with a low-frequency share
    impacts = [o for o in onsets if o["low_band_strength"] > 0.3 and o["decay_12db_s"] > 0.25
               and o["spectral_flatness"] > 0.2]   # noisy (non-tonal) transient with a long low tail
    dedup = []
    for o in impacts:                                  # one impact per 0.1 s: keep the true low attack
        if dedup and o["time"] - dedup[-1]["time"] < 0.1:
            if o["low_band_own"] > dedup[-1]["low_band_own"]:
                dedup[-1] = o
        else:
            dedup.append(o)
    impacts = dedup
    # whoosh: high-band swell 0.15-1.5 s, rise then fall, noise-like (flat spectrum)
    hb = smooth(high / (high.max() + 1e-9), int(0.05 * fps_env))
    whoosh = []
    act = hb > max(0.12, np.median(hb) * 3)
    for a, b in runs(act):
        d = (b - a) / fps_env
        if not 0.15 <= d <= 1.5:
            continue
        seg = hb[a:b + 1]
        pk = int(np.argmax(seg))
        if 0.15 < pk / max(1, len(seg) - 1) < 0.85:
            sub = S[a:b + 1, (fr > 1000) & (fr < 9000)] + 1e-9
            flat = float(np.mean(np.exp(np.mean(np.log(sub), 1)) / np.mean(sub, 1)))
            if flat > 0.2:
                whoosh.append({"start": rnd(t[a], 4), "peak": rnd(t[a + pk], 4), "end": rnd(t[b], 4),
                               "duration_s": rnd(d, 3), "spectral_flatness": rnd(flat, 3),
                               "evidence": "measured high-band swell; 'whoosh' label is an estimate"})
    # silence
    sil = []
    for a, b in runs(db < -45):
        if (b - a) / fps_env >= 0.3:
            sil.append({"start": rnd(t[a], 3), "end": rnd(min(dur, t[b]), 3), "duration_s": rnd((b - a) / fps_env, 3)})
    # speech-like: voice band (250-3500) envelope modulated at 3-8 Hz
    vb = S[:, (fr > 250) & (fr < 3500)].sum(1)
    speech = []
    win = int(0.8 * fps_env)
    flags = np.zeros(len(S), bool)
    for i in range(0, max(1, len(S) - win), int(0.2 * fps_env)):
        e = vb[i:i + win]
        if e.mean() < 0.05 * vb.max():
            continue
        e = e - e.mean()
        spec = np.abs(np.fft.rfft(e * np.hanning(len(e))))
        mf = np.fft.rfftfreq(len(e), 1 / fps_env)
        syl = spec[(mf >= 3) & (mf <= 8)].sum() / (spec[(mf > 0.5) & (mf < 20)].sum() + 1e-9)
        harm = vb[i:i + win].sum() / (total[i:i + win].sum())
        if syl > 0.45 and harm > 0.5:
            flags[i:i + win] = True
    for a, b in runs(flags):
        if (b - a) / fps_env >= 0.6:
            speech.append({"start": rnd(t[a], 3), "end": rnd(t[b], 3),
                           "note": "speech-like modulation (heuristic, not transcription)"})
    # dynamic changes: 0.5 s smoothed level jumps > 6 dB
    lv = smooth(db, int(0.5 * fps_env))
    dyn = []
    step = int(0.5 * fps_env)
    for i in range(step, len(lv) - step, step // 2):
        dlt = lv[i + step // 2] - lv[i - step // 2]
        if abs(dlt) > 6 and (not dyn or t[i] - dyn[-1]["time"] > 0.5):
            dyn.append({"time": rnd(t[i], 3), "change_db": rnd(dlt, 1),
                        "type": "build / hit" if dlt > 0 else "drop / release"})
    return {
        "duration_s": rnd(dur, 3), "sample_rate_analysis": SR, "envelope_rate_hz": rnd(fps_env, 2),
        "onsets": onsets, "tempo": tempo, "impacts": impacts, "whooshes": whoosh, "silences": sil,
        "speech_like": speech, "dynamic_changes": dyn,
        "envelope": {"time": [rnd(x, 3) for x in t[::4]], "level_dbfs_rel": [rnd(x, 1) for x in db[::4]]},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--workdir")
    ap.add_argument("--keep-wav", action="store_true")
    a = ap.parse_args()
    wd = Path(a.workdir) if a.workdir else default_workdir(a.video)
    probe = load_probe(wd)
    if not probe.get("has_audio"):
        write_json(wd / "audio.json", {"has_audio": False,
                                       "note": "no audio stream - no sound events can be reported"})
        print("no audio stream; audio.json records that no sound analysis was possible")
        return
    log("extracting audio ...")
    y, wav = load_audio(a.video, wd, a.keep_wav)
    if len(y) < SR // 2:
        write_json(wd / "audio.json", {"has_audio": True, "note": "audio stream too short to analyse"})
        return
    out = {"has_audio": True, **analyse(y), "loudness": loudness(a.video),
           "limitations": ["no source separation: voice/music/SFX labels are heuristics",
                           "tempo reported only when the onset envelope is periodic",
                           "events are from the audio only - never inferred from the picture"]}
    if wav:
        out["wav"] = str(wav)
    write_json(wd / "audio.json", out)
    tp = out["tempo"]
    print(f"onsets: {len(out['onsets'])} | tempo: {tp['bpm'] if tp else 'not periodic'} | impacts: "
          f"{len(out['impacts'])} | whooshes: {len(out['whooshes'])} | silences: {len(out['silences'])} | "
          f"speech-like: {len(out['speech_like'])} | {out['loudness']['integrated_lufs']} LUFS")
    print(f"-> {wd / 'audio.json'}")


if __name__ == "__main__":
    main()
