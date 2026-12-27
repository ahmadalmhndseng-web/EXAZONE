"""Films that start from a recorded voice: clips laid under it, or no footage at all."""
import json

import numpy as np
import pytest

import media as M
from mfs_core import brand_director as D
from mfs_core import cli, pipeline
from mfs_core import collage_director as C
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_core.media import ffmpeg, probe
from mfs_footage import voice_over as V
from mfs_project.project import Project
from mfs_timeline import timeline as T
from test_collage_style import say

ST = styles()["brand_motion"]


def _words(n, every=0.5): return [{"w": "x", "s": i * every, "e": i * every + 0.4} for i in range(n)]


@pytest.mark.parametrize("lengths,total", [([20, 15, 12], 30), ([5, 6], 30), ([40], 12), ([0.8], 5), ([3, 9, 2], 14.2)])
def test_clips_fill_the_voice_exactly(lengths, total):
    parts = V.shares(lengths, total, _words(int(total * 2)))
    assert sum(p[2] for p in parts) == pytest.approx(total, abs=0.03)
    assert all(a >= 0 and a + long <= lengths[k] + 0.01 for k, a, long in parts)
    assert [p[0] for p in parts[:len(lengths)]] == list(range(len(lengths)))[:len(parts)]
    if sum(lengths) >= total:
        assert len(parts) == len(lengths)  # enough footage: every clip once
    if min(lengths) > 2:
        assert min(p[2] for p in parts[:-1] or parts) > 1  # no flashes


def test_a_clip_changes_between_two_words():
    words = _words(24)
    cuts = np.cumsum([p[2] for p in V.shares([8, 8, 8], 12, words)])[:-1]
    assert not any(w["s"] < c < w["e"] for c in cuts for w in words)


def test_the_picture_under_a_voice(tmp_path):
    voice = tmp_path / "v.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=300:r=48000:d=2.5", voice)
    clips = [M.synthetic_clip(tmp_path / f"{n}.mp4", frames=45) for n in "ab"]
    p = Project.create(tmp_path / "p")
    words = _words(5)
    p.add_voice(voice, clips, lambda files, sound, out: V.plate(files, sound, out, words, (216, 384), 30))
    info = probe(p.path(p.source("s1")["file"]))
    assert (info["width"], info["height"]) == (216, 384) and info["duration"] == pytest.approx(2.5, abs=0.05) and info["has_audio"]
    assert not p.blank and len(p.verify_sources()) == 4  # what was given stays in the vault as it came
    with pytest.raises(StudioError):
        p.add_voice(voice, [], None)  # a project has one base


def test_wrong_files_are_refused(tmp_path, capsys):
    (tmp_path / "x.txt").write_text("x")
    assert cli.main(["new", str(tmp_path / "p")]) == 1 and "--voice" in capsys.readouterr().err
    assert cli.main(["new", str(tmp_path / "q"), "--voice", str(tmp_path / "x.txt")]) == 1 and "sound file" in capsys.readouterr().err


def test_without_footage_no_scene_shows_any():
    talk = say("سيارتك تحجي وياك كل يوم | صوت غريب من المحرك اليوم | ويانا الفحص بالكمبيوتر كل يوم | نكلك السعر قبل ما نبدي | احجز موعدك اليوم ويانا")
    brief = {"products": [{"asset": "car"}], "pictures": [{"asset": "scan", "say": "الفحص|بالكمبيوتر"}]}
    nobody = lambda a, b: False
    rows = D.choose(C.plan(talk, brief, ST, 14, nobody), talk, brief, True, True)
    assert not {r["shot"] for r in rows} & {"reveal", "card"} and all(r["figure"] != "person" for r in rows)
    said = next(r for r in rows if r["figure"] == {"asset": "scan"})
    assert "الفحص" in [w["w"] for w in talk[said["i"]:said["j"]]]
    assert any(r["figure"] == {"asset": "car"} for r in rows)
    assert all(p["shot"] != q["shot"] for p, q in zip(rows, rows[1:]))


def test_words_tied_by_the_brief_share_a_line():
    ws = say("قهوتنا نحمصها كل يوم")
    lines = [r["text"] for b in C.beats(ws, {"keywords": ["كل يوم"]}, ST) for r in b["rows"]]
    assert any("كل يوم" in x for x in lines)


@pytest.mark.slow
def test_a_film_from_a_voice_and_its_script_alone(tmp_path, capsys):
    wav, _ = M.voice("ar", M.AR, "ar-IQ-BasselNeural")[:2]
    root, script = tmp_path / "ad", tmp_path / "script.txt"
    script.write_text(M.AR, encoding="utf-8")
    run = lambda *a: cli.main([str(x) for x in a])
    assert run("new", root, "--voice", wav, "--language", "ar", "--brand", "المتجر", "--cta", "تواصل ويانا") == 0
    assert run("analyze", root) == 0 and run("transcript", root, "--script", script) == 0
    p = Project(root)
    words = json.loads(p.path("analysis", "s1.json").read_text())["speech"]["words"]
    assert [w["w"] for w in words] == M.AR.split() and p.blank
    assert run("menu", root) == 1 and "style 14" in capsys.readouterr().err
    assert run("edit", root, "--style", "2") == 1 and "needs footage" in capsys.readouterr().err
    assert run("edit", root, "--style", "14") == 0
    tl = T.Document(Project(root)).load()
    scenes = [x for x in tl["layers"] if x["type"] == "motion"]
    assert not {x["kind"] for x in scenes} & {"reveal", "card"}
    grounds = [x.get("ground") for x in scenes if x["kind"] == "word"]
    assert len(grounds) < 2 or len(set(grounds)) > 1
    _, report = pipeline.preview(Project(root))
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
