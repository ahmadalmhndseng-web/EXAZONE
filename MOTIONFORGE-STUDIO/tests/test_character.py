"""Drawn characters: cut out of green, a mouth that follows the voice, movement, and the end card they stand on."""
import json

import cv2
import numpy as np
import pytest

import media as M
from mfs_core import brand_director as D
from mfs_core import cli, pipeline
from mfs_core.errors import StudioError
from mfs_motion import brand_scenes as S
from mfs_motion import speaker
from mfs_project.project import Project
from mfs_roto.ground import cutout
from mfs_timeline import timeline as T

MOUTH, EYES = (400, 420, 74), [(300, 300, 40), (500, 300, 40)]


def drawing():
    """A pale character on green with a soft shadow at its feet."""
    im = np.full((900, 800, 3), (40, 200, 30), np.uint8)
    cv2.ellipse(im, (400, 760), (260, 30), 0, 0, 360, (24, 120, 18), -1)
    im = cv2.GaussianBlur(im, (0, 0), 9)
    cv2.ellipse(im, (400, 420), (240, 330), 0, 0, 360, (205, 225, 235), -1)
    for x, y, r in EYES:
        cv2.circle(im, (x, y), r, (20, 20, 20), -1)
    cv2.ellipse(im, (400, 405), (70, 26), 0, 0, 180, (40, 50, 120), 10)
    return cv2.GaussianBlur(im, (0, 0), 1)


def test_cutout_leaves_ground_and_shadow_behind():
    px = cutout(drawing())
    h, w = px.shape[:2]
    assert abs(w / 2 - 480) < 14 and abs(h / 2 - 660) < 14
    a = px[..., 3]
    want = np.pi * 480 * 660
    assert abs((a > 128).sum() - want) < 0.02 * want
    solid = px[a > 128][:, :3].astype(int)
    assert (solid[:, 1] - solid[:, [0, 2]].max(1)).max() < 8  # no green rim


def test_cutout_wants_green():
    with pytest.raises(StudioError):
        cutout(np.full((300, 300, 3), 200, np.uint8))


def test_mouth_opens_and_eyes_close():
    im = np.dstack([drawing(), np.full((900, 800), 255, np.uint8)])
    frames, blink = speaker.faces(im, MOUTH, EYES)
    dark = lambda p: int((p[340:640, 300:500, :3].max(2) < 140).sum())
    size = [dark(p) for p in frames]
    assert len(frames) == len(blink) == 4 and size == sorted(size) and size[3] > 1.8 * size[1] > 0
    assert np.array_equal(frames[0], im)
    eye = lambda p: int((p[260:340, 260:340, :3].max(2) < 60).sum())
    assert eye(blink[0]) < 0.35 * eye(frames[0])
    assert all(np.array_equal(p[700:], im[700:]) and np.array_equal(p[..., 3], im[..., 3]) for p in frames + blink)  # only the face changes


FIG = {"asset": "a", "frames": list("abcd"), "blink": list("efgh"), "act": "talk"}


def shot(level, t=0.5):
    L = {"kind": "flat", "start": 0, "end": 3, "words": [], "figure": FIG, "level": [level] * 90}
    s = S.Shot.__new__(S.Shot)
    s.L, s.t = L, t
    return s


def test_mouth_follows_the_voice():
    assert [shot(v)._face(FIG) for v in (0, 0.3, 0.6, 0.9)] == list("abcd")
    assert {shot(0, t / 30)._face(FIG) for t in range(75)} == {"a", "e"}  # it blinks now and then


@pytest.mark.parametrize("act", S.ACTS)
def test_acts_stay_small(act):
    for i in range(90):
        s = shot(0.8, i / 30)
        s.L = {**s.L, "figure": {**FIG, "act": act}}
        x, y, wide, high, turn = s.act(800)
        assert abs(x) < 12 and abs(y) < 40 and abs(wide - 1) < 0.05 and abs(high - 1) < 0.05 and abs(turn) < 5


def test_things_of_equal_weight():
    words = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("for men women and children today".split())]
    b, i, j = D.series(words, {"equal": ["men|women|and children"]})
    assert (i, j) == (1, 5) and [r["text"] for r in b["rows"]] == ["men", "women", "and children"]
    assert b["rows"][2]["times"] == [1.5, 2.0]
    assert D.series(words, {"equal": ["boys|girls"]}) is None and D.series(words, {}) is None


def test_character_needs_a_cutout(tmp_path, capsys):
    im = tmp_path / "t.jpg"
    cv2.imwrite(str(im), drawing())
    assert cli.main(["cutout", str(im), str(tmp_path / "t.png")]) == 0
    assert cv2.imread(str(tmp_path / "t.png"), -1).shape[2] == 4
    assert cli.main(["cutout", str(tmp_path / "none.jpg"), str(tmp_path / "x.png")]) != 0


@pytest.mark.slow
def test_a_film_told_by_a_drawing(tmp_path, capsys):
    wav, _ = M.voice("ar", M.AR, "ar-IQ-BasselNeural")[:2]
    root, script, pic = tmp_path / "ad", tmp_path / "script.txt", tmp_path / "c.png"
    script.write_text(M.AR, encoding="utf-8")
    cv2.imwrite(str(pic), cutout(drawing()))
    run = lambda *a: cli.main([str(x) for x in a])
    assert run("new", root, "--voice", wav, "--language", "ar", "--brand", "المتجر") == 0
    assert run("analyze", root) == 0 and run("transcript", root, "--script", script) == 0
    capsys.readouterr()
    assert run("character", root, "c", pic, "--mouth", "246,326,74", "--eyes", "146,216,40:346,216,40") == 0
    fig = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    said = M.AR.split()
    brief = tmp_path / "b.json"
    brief.write_text(json.dumps({"style": "brand_motion", "pictures": [{**fig, "say": said[0], "shot": "flat"}], "pauses": "keep", "end_on": said[-1],
                                 "cta": {"headline": "واحد|اثنين", "button": "احجز", "handle": "بغداد", "figure": fig}}, ensure_ascii=False), encoding="utf-8")
    assert run("edit", root, "--brief", brief) == 0
    doc = T.Document(Project(root)).load()
    scenes = [x for x in doc["layers"] if x["type"] == "motion"]
    first, end = scenes[0], scenes[-1]
    assert first["figure"]["asset"] == fig["asset"] and first["shot" if "shot" in first else "kind"] == "flat" and max(first["level"]) > 0.6
    words = json.loads(Project(root).path("analysis", "s1.json").read_text())["speech"]["words"]
    assert end["kind"] == "end" and end["start"] < words[-1]["s"] and max(end["level"]) > 0.3  # the last word is said over the card
    assert end["end"] - end["start"] >= 3.0 and end["figure"] == fig
    _, report = pipeline.preview(Project(root))
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
