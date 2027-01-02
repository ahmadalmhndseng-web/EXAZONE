"""Style 38: the place of the film in a song, letters without seams, the plan, and the film itself drawn from a page, works, a logo and a song."""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
import pytest
import soundfile as sf

from mfs_audio import beats
from mfs_core import cli, pageburst, pipeline
from mfs_core.errors import StudioError
from mfs_core.media import ffmpeg, probe
from mfs_project.project import Project
from test_clippings import SKILL

SR = 44100
TIME = {"start": 0, "drop": 6.95, "first": .95, "step": .375, "end": 17.4}
WORK = [{"name": f"w{i}", "file": f"../assets/w{i}.jpg"} for i in range(3)]
PAGE = {"name": "مخبز السنبلة", "cta": {"handle": "@demo.bakery", "button": "اطلب هسه"}}


def song(bpm=120, seconds=30, drop_beat=18, start=.2):
    """A quiet click on every beat; from drop_beat on a loud one with a bass under it."""
    x, step, rng = np.zeros(seconds * SR), 60 / bpm, np.random.default_rng(1)
    for k in range(int((seconds - start) / step)):
        a, loud = int((start + k * step) * SR), k >= drop_beat
        t = np.arange(min(int(.12 * SR), len(x) - a)) / SR
        x[a:a + len(t)] += (.5 if loud else .06) * np.exp(-t * 40) * (np.sin(2 * np.pi * 90 * t) + .5 * rng.standard_normal(len(t)))
        if loud:
            t = np.arange(min(int(step * SR), len(x) - a)) / SR
            x[a:a + len(t)] += .2 * np.sin(2 * np.pi * 55 * t)
    return x


@pytest.mark.parametrize("bpm,step", [(120, .5), (90, 60 / 180), (150, .4)])
def test_the_burst_falls_where_the_song_comes_in(bpm, step):
    drop = {120: 18, 90: 9, 150: 20}[bpm]
    x = song(bpm, drop_beat=drop)
    g = pageburst.grid(beats.detect(x, SR), x, SR)
    assert g["step"] == pytest.approx(step, abs=.004)
    assert g["drop"] == pytest.approx(.2 + drop * 60 / bpm, abs=.06)
    assert g["start"] + g["first"] + 16 * g["step"] == pytest.approx(g["drop"], abs=.01) and g["start"] >= 0
    assert g["end"] == pytest.approx(g["first"] + 40 * g["step"] + pageburst.TAIL, abs=.3)


def test_a_wished_second_is_taken_and_a_song_that_cannot_carry_the_film_is_refused():
    x = song()
    found = beats.detect(x, SR)
    assert pageburst.grid(found, x, SR, 12.3)["drop"] == pytest.approx(12.2, abs=.06)
    with pytest.raises(StudioError, match="too short"):
        pageburst.grid(found, x[:12 * SR], SR)
    with pytest.raises(StudioError, match="no steady beat"):
        pageburst.grid({"bpm": None, "beats": [], "confidence": 0.0}, x, SR)


def test_joined_letters_are_one_outline_and_are_read_from_the_right():
    d = pageburst.outline("تصير")
    big = [q for q in d["poly"] if cv2.contourArea(np.array(q["o"], np.float32)) > 40000]
    assert len(big) == 1  # one body, and its dots beside it
    assert [q["i"] for q in d["letters"]] == [2, 1, 0]  # the last two are one sign of this font
    assert sum(len(q["h"]) for q in big) == 1  # the eye of the sad stays open
    assert [q["i"] for q in pageburst.outline("AB 7")["letters"]] == [0, 1, 2]


def test_nothing_is_made_up_and_every_place_has_a_work():
    f = pageburst.plan(PAGE, WORK, TIME)
    assert (f["job"], f["bio"], f["logo"], f["say"]) == ("", "", None, ["مخبز السنبلة"])
    assert len(f["stops"]) == 5 and len(f["slams"]) == 4 and len(f["hook"]) == 2 and len(f["calm"]) == 3
    assert {s["work"] for s in f["stops"] + f["slams"]} <= {"w0", "w1", "w2"}
    f = pageburst.plan({**PAGE, "headline": "لا تفتح هاي الصفحة وأنت جوعان", "pageburst": {"stops": ["واحد"], "say": list("ابتثج")}}, WORK, TIME)
    assert " ".join(f["hook"]) == "لا تفتح هاي الصفحة وأنت جوعان" and all(f["hook"])
    assert [s["text"] for s in f["stops"]] == ["واحد", "", "", "", ""] and len(f["say"]) == 4
    with pytest.raises(StudioError, match="handle"):
        pageburst.plan({"name": "x"}, WORK, TIME)
    with pytest.raises(StudioError, match="no works"):
        pageburst.plan(PAGE, [], TIME)


def test_the_logo_says_what_it_stands_on(tmp_path):
    cut = np.zeros((200, 300, 4), np.uint8)
    cv2.circle(cut, (150, 100), 60, (20, 40, 200, 255), -1)
    cv2.imwrite(str(tmp_path / "a.png"), cut)
    got = pageburst._logo(tmp_path / "a.png", tmp_path / "o.png")
    assert not got["opaque"] and got["color"] == "#c82814" and cv2.imread(str(tmp_path / "o.png")).shape[:2] == (121, 121)
    cv2.imwrite(str(tmp_path / "b.png"), np.full((80, 80, 3), (10, 200, 30), np.uint8))
    assert pageburst._logo(tmp_path / "b.png", tmp_path / "o.png") == {"opaque": True, "color": "#1ec80a", "ground": "#1ec80a"}


def page(tmp_path, music=True, **brief):
    p = Project.create(tmp_path / "p", "p")
    p.data.update(post=True, brief={**PAGE, **brief})
    p.save()
    if music:
        t = np.arange(24 * SR) / SR  # a held chord under the beat, as music has: bare clicks have no loudness to speak of
        sf.write(tmp_path / "song.wav", .4 * song(150, 24, 20) + .1 * sum(np.sin(2 * np.pi * f * t) for f in (220, 277, 330)) * np.where(t > 8.2, 1, .4), SR)
        p.add_asset("music", tmp_path / "song.wav")
    for i, c in enumerate([(40, 60, 200), (60, 170, 80), (200, 120, 40)]):
        cv2.imwrite(str(tmp_path / f"w{i}.jpg"), np.full((1000, 800, 3), c, np.uint8))
        p.add_asset(f"w{i}", tmp_path / f"w{i}.jpg")
    ffmpeg("-f", "lavfi", "-i", "testsrc=s=540x960:r=25:d=4", "-pix_fmt", "yuv420p", tmp_path / "v.mp4")
    p.add_asset("film", tmp_path / "v.mp4")
    return p


def test_the_plan_belongs_to_the_person_and_the_rest_follows_it(tmp_path):
    p = page(tmp_path)
    assert cli.main(["pageburst", str(p.root)]) == 0
    f = p.path("pageburst")
    d = json.loads((f / "film.json").read_text())
    assert d["frames"] == {"w0": 1, "w1": 1, "w2": 1, "film": 66} and d["sounds"] is False  # their own song plays alone
    px = cv2.imread(str(f / "clips" / "w0-001.jpg"))
    assert px.shape == (1280, 720, 3) and np.abs(px[640, 360].astype(int) - (40, 60, 200)).max() < 8  # whole, in its own colours
    d["stops"][0]["text"] = "خبز حار"
    (f / "film.json").write_text(json.dumps(d))
    pipeline.pageburst(p)
    assert json.loads((f / "film.json").read_text())["stops"][0]["text"] == "خبز حار" and "خبز حار" in json.loads((f / "glyphs.json").read_text())
    d["slams"][0]["work"] = "lost"
    (f / "film.json").write_text(json.dumps(d))
    with pytest.raises(StudioError, match="lost"):
        pipeline.pageburst(p)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert q.path("pageburst", "film.json").exists() and q.path("pageburst", "music.wav").exists()


def test_it_is_no_style_for_mfs_edit_for_a_wide_film_or_without_music(tmp_path):
    from mfs_core.director import direct
    p = page(tmp_path, music=False, style="pageburst")
    with pytest.raises(StudioError, match="mfs pageburst"):
        direct(p, [])
    with pytest.raises(StudioError, match="No music"):
        pipeline.pageburst(p)
    p.data["brief"]["aspect"] = "16:9"
    with pytest.raises(StudioError, match="upright"):
        pipeline.pageburst(p)


@pytest.mark.slow
def test_the_film_is_drawn_mixed_and_checked(tmp_path):
    p = page(tmp_path, colors="#e0a800")
    cv2.imwrite(str(tmp_path / "logo.png"), np.full((300, 300, 3), (200, 30, 90), np.uint8))
    p.add_asset("logo", tmp_path / "logo.png")
    r = subprocess.run(["bash", SKILL / "scripts" / "pageburst.sh", p.root], capture_output=True, text=True)
    assert r.returncode == 0 and "READY" in r.stdout, r.stdout + r.stderr
    f, tool = p.path("pageburst"), SKILL / "reel" / "scripts"
    env = {**os.environ, "NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()}
    for c in (["node", tool / "render.mjs", ".", "info"], ["node", tool / "render.mjs", ".", "draft"], [sys.executable, tool / "mix.py", ".", "draft"]):
        r = subprocess.run(c, cwd=f, capture_output=True, text=True, env=env)
        assert r.returncode == 0 and "ERROR" not in r.stdout, r.stdout + r.stderr
    film = f / "out" / "draft.mp4"
    i, d = probe(film), json.loads((f / "film.json").read_text())
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(d["time"]["end"], abs=.1)
    ffmpeg("-sseof", -.3, "-i", film, "-frames:v", 1, tmp_path / "end.png")
    b, g, red = cv2.imread(str(tmp_path / "end.png"))[390, 270]
    assert b > 180 and red < 120 and g < 60  # the squares have become the logo
    report, _ = pipeline.check(p, film)
    assert report["ok"], report["items"]
    assert not [x for x in report["items"] if x["check"] in ("still picture", "loudness", "numbers") and x["level"] != "pass"]
