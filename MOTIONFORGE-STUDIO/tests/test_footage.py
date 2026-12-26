import numpy as np
import pytest

import media as M
from mfs_core.media import ffmpeg, probe, read_audio
from mfs_footage import editing, speech, visual
from mfs_footage.conform import conform


def test_conform_handles_rotation_and_variable_rate(tmp_path):
    a = M.synthetic_clip(tmp_path / "a.mp4", frames=60)
    ffmpeg("-i", a, "-vf", "select='not(eq(mod(n,5),2))'", "-fps_mode", "vfr", "-c:v", "libx264", "-c:a", "copy", tmp_path / "v.mp4")
    ffmpeg("-display_rotation", 90, "-i", tmp_path / "v.mp4", "-c", "copy", tmp_path / "r.mp4")
    assert probe(tmp_path / "r.mp4")["rotation"] in (90, -90)
    info = conform(tmp_path / "r.mp4", tmp_path / "w.mp4", tmp_path / "w.wav", 30, 2160, 48000)
    assert (info["width"], info["height"]) == (180, 320)
    assert abs(info["frames"] - 60) <= 2
    assert abs(len(read_audio(tmp_path / "w.wav", 48000)) / 48000 - info["duration"]) < 0.01


def test_conform_tone_maps_hdr(tmp_path):
    ffmpeg("-f", "lavfi", "-i", "color=c=0xBFBFBF:s=320x180:d=0.5:r=30", "-vf", "format=yuv420p10le", "-c:v", "libx265", "-x265-params",
           "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc", tmp_path / "h.mp4")
    assert probe(tmp_path / "h.mp4")["hdr"]
    conform(tmp_path / "h.mp4", tmp_path / "w.mp4", tmp_path / "w.wav", 30, 2160, 48000)
    out = probe(tmp_path / "w.mp4")
    assert out["transfer"] == "bt709" and out["pix_fmt"] == "yuv420p"


def test_scene_cut_found_exactly_and_motion_is_not_a_cut(tmp_path):
    M.synthetic_clip(tmp_path / "a.mp4", frames=60)
    assert visual.scan(tmp_path / "a.mp4", 30)["cuts"] == [0, 30]


def test_cut_plan_removes_pauses_and_never_cuts_a_word():
    words = [{"w": "a", "s": 0.5, "e": 0.9}, {"w": "b", "s": 1.0, "e": 1.4}, {"w": "c", "s": 3.0, "e": 3.6}, {"w": "d", "s": 3.7, "e": 4}]
    keep = editing.keep_ranges({"words": words, "vad": []}, 6.0)
    assert len(keep) == 2
    for w in words:
        assert any(a <= w["s"] and w["e"] <= b for a, b in keep)
    assert sum(b - a for a, b in keep) < 3


def test_silent_footage_picks_the_liveliest_shot():
    scan = {"cuts": [0, 60, 120], "motion": [1] * 10 + [15] * 10, "motion_step": 6}
    assert editing.silent_ranges(scan, 4.0, 30, target=1.5, shot=1.8)[0][0] >= 2.0


def test_framing_follows_a_face_and_stays_inside_the_picture():
    faces = [{"f": f, "box": [1500 + f, 300, 200, 200]} for f in range(0, 90, 6)]
    keys, (cw, ch) = editing.framing(faces, 0, 90, 1920, 1080, 1080, 1920, 30)
    assert abs(cw / ch - 1080 / 1920) < 1e-6 and ch == 1080
    for _, x, y in keys:
        assert cw / 2 <= x <= 1920 - cw / 2 and y == 540
        assert 1500 < x < 1800
    assert len(editing.framing([], 0, 90, 1920, 1080, 1080, 1920, 30)[0]) == 1


@pytest.mark.slow
def test_faces_are_found_on_real_footage(tmp_path):
    ffmpeg("-ss", 10, "-i", M.footage("head-pose-face-detection-female.mp4"), "-t", 3, "-an", tmp_path / "f.mp4")
    conform(tmp_path / "f.mp4", tmp_path / "w.mp4", tmp_path / "w.wav", 30, 2160, 48000)
    faces = visual.track_faces(tmp_path / "w.mp4", 768, 432, 30)
    assert len(faces) >= 13  # of 15 samples
    x, y, w, h = np.median([f["box"] for f in faces], 0)
    assert 140 < x + w / 2 < 420 and 80 < y + h / 2 < 330


@pytest.mark.slow
def test_a_small_face_in_a_tall_frame_is_found(tmp_path):
    ffmpeg("-ss", 10, "-i", M.footage("head-pose-face-detection-female.mp4"), "-t", 2, "-an", "-vf",
           "scale=576:-2,pad=576:1072:0:600:gray", tmp_path / "f.mp4")
    conform(tmp_path / "f.mp4", tmp_path / "w.mp4", tmp_path / "w.wav", 30, 2160, 48000)
    faces = visual.track_faces(tmp_path / "w.mp4", 576, 1072, 30)
    assert len(faces) >= 9  # of 10 samples
    assert 620 < np.median([f["box"][1] + f["box"][3] / 2 for f in faces]) < 900


def test_corrected_transcript_shows_one_text_and_times_another():
    toks = speech.tokens("بذاكرة 256GB{ميتين وستة وخمسين جيجابايت} وحتى - 2TB{اثنين}")
    assert [speech.shown(t) for t in toks] == ["بذاكرة", "256GB", "وحتى", "2TB"]
    assert speech.spoken(toks[1]) == "ميتينوستةوخمسينجيجابايت" and speech.spoken(toks[0]) == "بذاكرة"


@pytest.mark.slow
def test_corrected_transcript_is_timed_and_used_by_the_analysis(tmp_path):
    from mfs_core import jsonio
    from mfs_footage import analyze
    from mfs_project.project import Project
    wav, truth = M.voice("ar", M.AR, "ar-IQ-BasselNeural")
    p = Project.create(tmp_path / "p")
    p.data["sources"] = [{"id": "s1"}]
    audio = read_audio(wav, speech.SR, mono=True)
    ffmpeg("-i", wav, p.path("work", "s1.wav"))
    jsonio.save(p.path("analysis", "s1.json"), {"id": "s1", "speech": {"vad": [[0.1, len(audio) / speech.SR]], "words": []}})
    assert analyze.correct(p, f"s1 0.1-{len(audio) / speech.SR:.2f} | " + " ".join(t[0] for t in truth)) == len(truth)
    got = jsonio.load(p.path("analysis", "s1.json"))["speech"]["words"]
    assert max(abs(g["s"] - t[1]) for g, t in zip(got, truth, strict=True)) < 0.12
    assert " ".join(t[0] for t in truth) in analyze.transcript(p)
    with pytest.raises(Exception, match="Line 1"):
        analyze.correct(p, "no such format")


@pytest.mark.slow
@pytest.mark.parametrize("key,text,name", [("ar", M.AR, "ar-IQ-BasselNeural"), ("en", M.EN, "en-US-AriaNeural")], ids=["arabic", "english"])
def test_word_times_match_the_true_word_boundaries(key, text, name):
    wav, truth = M.voice(key, text, name)
    r = speech.transcribe(read_audio(wav, speech.SR, mono=True))
    got = r["words"]
    if any("%" in g["w"] for g in got):  # written "90%" is spoken as two words; only the first has a start to match
        truth = [t for t in truth if t[0] != "percent"]
    assert r["language"] == ("ar" if key == "ar" else "other")
    assert len(got) == len(truth)
    err = np.array([g["s"] - s for g, (_, s, _) in zip(got, truth, strict=True)])
    print(f"\n{key}: start error mean {err.mean():+.3f}s, median |e| {np.median(abs(err)):.3f}s, max |e| {abs(err).max():.3f}s")
    print(" ".join(g["w"] for g in got))
    assert np.median(np.abs(err)) < 0.06 and np.abs(err).max() < 0.25
    assert all(a["s"] <= b["s"] for a, b in zip(got, got[1:]))
