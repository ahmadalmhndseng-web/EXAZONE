import numpy as np
import pytest
import soundfile as sf

import media as M
from mfs_audio import beats, mix, synth
from mfs_core.media import read_audio

SR = 48000
CFG = {"target_lufs": -14.0, "true_peak_db": -1.0, "duck_db": -13.0}


def tl(frames=150, **audio):
    return {"canvas": {"fps": 30}, "duration_frames": frames, "segments": [{"source": "s1", "in": 0, "out": frames, "start": 0}], "audio": audio}


@pytest.mark.parametrize("name", sorted(synth.SFX))
def test_effects_are_audible_clean_and_repeatable(name):
    a, b = synth.SFX[name](), synth.SFX[name]()
    assert np.array_equal(a, b) and a.shape[1] == 2 and np.isfinite(a).all()
    assert 0.3 < np.abs(a).max() <= 0.9
    assert np.abs(a[-50:]).max() < 0.1  # does not end in a click


@pytest.mark.parametrize("mood", sorted(synth.MOODS))
def test_beats_are_found_where_they_were_written(mood):
    x, truth = synth.music(mood, 16)
    got = beats.detect(x.mean(1), SR)
    ratio = got["bpm"] / synth.MOODS[mood][0]
    assert min(abs(ratio - r) for r in (0.5, 1, 2)) < 0.02, got["bpm"]
    grid = np.arange(0, 16, 30 / synth.MOODS[mood][0])
    err = [np.abs(grid - b).min() for b in got["beats"][1:-1]]
    assert np.median(err) < 0.03


def test_noise_has_no_beat():
    x = np.random.default_rng(0).normal(size=SR * 8) * 0.1
    assert beats.detect(x, SR)["confidence"] < 0.02
    assert beats.detect(np.zeros(SR * 4), SR)["bpm"] is None


def test_effect_lands_on_its_event():
    x = mix.sfx_stem(tl(sfx=[{"t": 1.0, "name": "impact"}, {"t": 3.0, "name": "whoosh"}]), 5 * SR)
    e = np.convolve(np.abs(x).mean(1), np.ones(480) / 480, "same")
    onset = np.argmax(np.abs(x).mean(1) > 1e-3) / SR
    assert abs(onset - 1.0) < 0.01
    assert abs((2 * SR + np.argmax(e[2 * SR:])) / SR - 3.0) < 0.08


def test_music_ducks_under_speech_and_returns():
    v = np.zeros((5 * SR, 2), np.float32)
    v[2 * SR:3 * SR] = 0.2 * np.sin(np.arange(SR) * 0.05)[:, None]
    g = 20 * np.log10(mix.duck_curve(v, -13))
    assert g[SR] > -0.5 and g[int(2.5 * SR)] < -12 and g[int(4.6 * SR)] > -1
    assert g[int(2.02 * SR)] < -8  # already down when the word starts


@pytest.mark.parametrize("level", [0.01, 0.9])
def test_master_hits_target_from_quiet_and_loud_recordings(tmp_path, level):
    t = np.arange(5 * SR) / SR
    src = (level * np.sin(2 * np.pi * 180 * t) * (np.sin(2 * np.pi * 2.5 * t) > 0)).astype(np.float32)
    got = mix.build(tl(music={"mood": "energetic"}, sfx=[{"t": 2, "name": "impact"}]), lambda s: np.stack([src, src], 1), None, CFG, tmp_path)
    m = mix.measure(tmp_path / "mix.wav")
    assert abs(m["lufs"] + 14) < 0.7 and m["peak_db"] <= -0.9, m
    assert got["lufs"] == m["lufs"]
    a = [sf.read(tmp_path / f"{n}.wav")[0] for n in ("voice", "music", "sfx", "mix")]
    assert all(len(x) == 5 * SR for x in a)
    r = np.corrcoef((a[0] + a[1] + a[2])[:, 0], a[3][:, 0])[0, 1]
    assert r > 0.98  # stems add up to the mix, apart from limiting


def test_silence_is_reported_not_boosted(tmp_path):
    assert mix.build(tl(), lambda s: np.zeros((5 * SR, 2), np.float32), None, CFG, tmp_path)["silent"]


def test_user_music_is_looped_to_length(tmp_path):
    x, _ = synth.music("chill", 3)
    sf.write(tmp_path / "m.wav", x, SR)
    y = mix.music_stem(tl(music={"asset": "music", "gain_db": 0, "fade_out": 0}), lambda n: tmp_path / "m.wav", 8 * SR)
    assert np.abs(y[7 * SR:]).max() > 0.1


@pytest.mark.slow
def test_music_under_a_real_voice(tmp_path):
    wav, _ = M.voice("ar", M.AR, "ar-IQ-BasselNeural")
    v = read_audio(wav, SR)
    got = mix.build(tl(int(len(v) / SR * 30), music={"mood": "corporate"}), lambda s: v, None, CFG, tmp_path)
    voice, music = (sf.read(tmp_path / f"{n}.wav")[0] for n in ("voice", "music"))
    env = mix._loudness_envelope(voice.astype(np.float32))
    on = env > 0.2 * env.max()
    diff = 20 * np.log10(np.sqrt((voice[on] ** 2).mean()) / np.sqrt((music[on] ** 2).mean()))
    print(f"\nvoice is {diff:.1f} dB above music while speaking; {got}")
    assert diff > 12


def test_a_spike_from_the_encoder_is_not_kept(tmp_path, monkeypatch):
    from mfs_audio import mix as X
    from mfs_render import render as R
    wav = tmp_path / "m.wav"
    sf.write(wav, 0.3 * np.sin(np.arange(48000) * 0.05), 48000)
    peaks = iter([6.2, 3.0, -1.4, -9])
    monkeypatch.setattr(X, "measure", lambda f: {"peak_db": next(peaks)})
    R.encode_sound(wav, tmp_path / "out.m4a", -0.5)
    assert next(peaks) == -9 and (tmp_path / "out.m4a").stat().st_size > 1000  # the third try was clean, no fourth
