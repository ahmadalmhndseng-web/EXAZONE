"""Style 26: its picture in the menu, and the tidied speech handed to the screen tool."""
import json

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, menu, pipeline, screen
from mfs_core.errors import StudioError
from mfs_core.media import probe, read_audio
from mfs_project.project import Project


def test_sentences_end_at_a_pause_a_stop_and_before_they_grow_too_long():
    w = [["a", 0, .3], ["b.", .3, .6], ["c", .7, 1.], ["d", 1.7, 2.], *[["x", 2 + i * .2, 2.2 + i * .2] for i in range(20)]]
    got = screen.sentences(w)
    assert [len(q) for q in got] == [2, 1, 16, 5] and [x for q in got for x in q] == w


def test_the_head_on_the_poster_stays_under_the_headline_and_the_body_reaches_its_foot():
    rgb, alpha = np.zeros((1280, 720, 3), np.uint8), np.zeros((1280, 720), np.uint8)
    rgb[...] = (0, 0, 255)
    cv2.ellipse(alpha, (360, 500), (130, 190), 0, 0, 360, 255, -1)
    cv2.rectangle(alpha, (60, 640), (660, 1279), 255, -1)
    face = [250, 400, 220, 250]
    with_, bare = (screen.poster(rgb, a, face, "سر\nالتسويق الناجح").astype(int) for a in (alpha, np.zeros_like(alpha)))
    words = np.where((np.abs(bare[:480] - [241, 238, 230]).max(2) > 60).any(1))[0]
    person = np.where((np.abs(with_ - [0, 0, 255]).max(2) < 40).any(1))[0]
    assert len(words) and person.min() > words[words < 420].max() + 5 and person.max() == with_.shape[0] - 1


def test_the_screen_is_no_style_for_mfs_edit(tmp_path):
    class P:
        data, blank, fps = {"brief": {"style": "screen"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs screen"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_of_the_screen(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    for f in ("film.js", "words.json", "clip.mp4", ".work/prep.json", ".work/who/00001.jpg", "video.mp4", "check/m000.jpg"):
        q = p.path("screen", "film", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    got = {f.relative_to(q.path("screen", "film")).as_posix() for f in q.path("screen", "film").rglob("*") if f.is_file()}
    assert got == {"film.js", "words.json", "clip.mp4", ".work/prep.json", ".work/who/00001.jpg"}  # finished videos can be made again


@pytest.mark.slow
def test_the_speech_is_handed_over_and_the_menu_shows_the_style(tmp_path, capsys):
    p = e2e.fresh(tmp_path, headline="سر|التسويق")
    before = p.path("project.json").read_bytes()
    assert cli.main(["screen", str(p.root)]) == 0
    out = capsys.readouterr().out
    d = p.path("screen", "film")
    t, i = json.loads((d / "transcript.json").read_text(encoding="utf-8")), probe(d / "clip.mp4")
    assert t["words"] and t["starts"][0] == 0 and t["lang"] == "ar" and f"{t['dur']:.1f} s left" in out
    assert (i["width"], i["height"]) == (t["w"], t["h"]) and i["duration"] == pytest.approx(t["dur"], abs=.1)
    assert all(0 <= a < b <= t["dur"] + .01 for _, a, b in t["words"])
    x = read_audio(d / "clip.mp4", 16000, mono=True)
    said = np.concatenate([x[int(a * 16000):int(b * 16000)] for _, a, b in t["words"]])
    assert np.abs(said).mean() > .005
    assert sorted(f.name for f in d.iterdir()) == ["clip.mp4", "transcript.json", "transcript.txt"]
    assert cli.main(["menu", str(p.root), "--only", "26"]) == 0
    pic = cv2.imread(str(p.path("renders", "styles.jpg")))[24:664, 24:384].astype(float)
    empty = menu.sample("screen", 360)[..., ::-1].astype(float)
    change = np.abs(pic - empty).max(2) > 40
    assert change[205:470, 188:322].mean() > .25 and change[:195].mean() < .02  # the poster holds the speaker, the room is as it was
    assert json.loads(before)["sources"] == json.loads(p.path("project.json").read_text())["sources"] and not p.path("timeline.json").exists()
