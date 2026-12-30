"""Style 34: the draft of the glass tool, and the tool itself: no letter on the speaker, every piece on a word, one flash, the cut voice under the pictures."""
import json
import shutil
import sys

import cv2
import numpy as np
import pytest

import e2e
import test_neon
from mfs_core import cli, glass, pipeline
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project
from test_clippings import SAID, SHARED, SKILL, run
from test_neon import line, person, still

TOOL = SKILL / "glass"
TALK = [line("شاي", "الورد", "بأنسب", "سعر"), line("تلقوها", "عدنا", at=3), line("بحجم", "100g", "250g", "و500g", "وهمينه", at=6), line("بكل", "الأنواع", "وكل", "الألوان", at=10), line("راسلنا", "هسه", at=14)]


def test_a_list_of_sizes_two_things_of_one_kind_and_the_word_that_carries():
    a, b, got = glass.rows(TALK[2])
    assert (a, b) == (1, 4) and [q[0] for q in got] == ["100g", "250g", "500g"] and [q[1] for q in got] == [6.5, 7., 7.5]
    assert glass.rows(line("نهتم", "بالمحتوى", "والتصوير", "والترويج"))[2][0] == ["المحتوى", .5]
    assert glass.rows(line("هذا", "أحسن", "مكان")) is None
    first, two = glass.pair(TALK[3])
    assert first[0] == "بكل" and two == [["الأنواع", 10.5], ["الألوان", 11.5]] and glass.pair(TALK[1]) is None
    assert TALK[1][glass.key(TALK[1])][0] == "تلقوها" and glass.opening(TALK[0]) == 2
    assert [glass.bare(q) for q in ("بحجم", "بذاكرة", "بطاقة", "بيت", "سعر")] == ["حجم", "ذاكرة", "بطاقة", "بيت", "سعر"]
    assert glass.mark("مشكلة") == "bad" and glass.mark("مجاناً") == "good" and glass.mark("شاي") is None


def test_every_line_gets_its_kind_of_piece_and_one_cut_flashes():
    got = glass.scenes(TALK)
    assert [q["kind"] for q in got] == ["lead", "neon", "list", "panes", "dome"]
    assert [q["flash"] for q in got].count(True) == 1 and got[1]["flash"] and got[-1]["call"]


def test_the_draft_says_everything_and_takes_its_seconds_from_the_words():
    js = glass.draft(TALK, {}, [], "#112233", side=["l", "l", "r", "l", "l"])
    assert js.count("flash:1") == 1 and js.rstrip().endswith("start(END);") and 'lead("شاي الورد",w(1,"شاي")' in js
    assert 'list("حجم"' in js and 'side:"r"' in js and js.count("pane(") == 2 and 'icon:"chat"' in js and '"وهمينه"' in js and "logo(" in js
    assert "logo(" not in glass.draft(SAID, {}, [])


def test_the_side_with_more_room_is_found():
    left = "".join("1" if i % 18 < 8 else "0" for i in range(576))
    assert glass.sides([left], .2, 0, 1) == "r" and glass.sides([left[::-1]], .2, 0, 1) == "l"


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "glass"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs glass"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_the_pictures_of_the_speaker(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"reel.js", "words.js", "sounds.json", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "engine/engine.js", "speaker/f00001.jpg"}:
        q = p.path("glass", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("glass")).as_posix() for f in q.path("glass").rglob("*") if f.is_file()} == keep


def folder(f):
    """What glass.sh does after the hand-over."""
    shutil.copytree(TOOL / "engine", f / "engine")
    for n in ("room.jpg", "icons.js"):
        shutil.copy(SKILL / "neon" / "engine" / n, f / "engine" / n)
    shutil.move(f / "engine" / "index.html", f / "index.html")
    shutil.copytree(SKILL / "clippings" / "sounds", f / "sounds")


@pytest.fixture
def film(monkeypatch):
    monkeypatch.setattr(test_neon, "folder", folder)
    return test_neon.film


@pytest.mark.slow
def test_a_voice_alone_is_handed_over_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c")
    assert cli.main(["glass", str(p.root)]) == 0
    f = p.path("glass")
    folder(f)
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    out = run("node", SHARED / "render.mjs", f, "draft")
    assert "NOT ON A WORD" not in out
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)
    assert "too much flashing" not in run(sys.executable, SKILL / "clippings" / "scripts" / "check.py", f, "out/draft.mp4")


@pytest.mark.slow
def test_the_long_word_runs_behind_the_head_and_no_letter_is_on_the_person(tmp_path, film):
    alpha, speaker = person(tmp_path)
    alpha[:] = 0
    cv2.ellipse(alpha, (540, 860), (120, 200), 0, 0, 360, 255, -1)        # a head,
    cv2.ellipse(alpha, (540, 1500), (330, 460), 0, 0, 360, 255, -1)       # and shoulders
    plate = np.where(alpha[..., None] > 0, np.uint8([60, 190, 60]), np.uint8([90, 90, 90]))
    d = tmp_path / "film" / "speaker"
    cv2.imwrite(str(d / "f00000.jpg"), plate, [cv2.IMWRITE_JPEG_QUALITY, 98])
    cv2.imwrite(str(d / "m00000.png"), np.dstack([np.zeros((1920, 1080, 3), np.uint8), alpha]))
    grid = "".join("1" if v > .04 else "0" for v in cv2.resize((alpha > 40).astype(np.float32), glass.room.GRID, interpolation=cv2.INTER_AREA).ravel())
    f = film(tmp_path / "film", "shot(0,{});neon('تلقوها',.3,{out:3});capsule('هسه',.5,{out:3});start(3);", {**speaker, "face": [540, 860], "grid": [grid]})
    im, out = still(f, 2)
    assert "NO WORDS" not in out
    inside = cv2.erode(alpha, np.ones((13, 13), np.uint8)) > 0
    white = im.min(2) > 215
    assert not white[inside].any()
    ys = np.flatnonzero(white[600:1060].any(1)) + 600                     # the word stands at the height of the head, on both sides of it
    assert len(ys) and white[ys[0]:ys[-1] + 1, :400].sum() > 400 and white[ys[0]:ys[-1] + 1, 680:].sum() > 400
    assert (im[840:880, 500:580, 1] > im[840:880, 500:580, 0] * 1.15).mean() > .97      # the face is the face


@pytest.mark.slow
def test_a_piece_off_the_words_or_without_a_place_is_reported_and_a_second_flash_refused(tmp_path, film):
    _, speaker = person(tmp_path)
    f = film(tmp_path / "film", "shot(0,{});lead('شاي',1.4,{out:3});shot(3,{flash:1});shot(4,{flash:1});start(6);", {**speaker, "grid": ["1" * 576]})
    (f / "words.js").write_text('window.WORDS={"1":{"at":0.2,"d":0.5,"w":[["شاي",0]]}};', encoding="utf-8")
    out = still(f, 2)[1]
    assert "NOT ON A WORD" in out and "NO WORDS" in out and "Only one cut" in out


@pytest.mark.slow
def test_the_example_is_drawn_in_the_colour_of_the_brand_without_a_warning(tmp_path, film):
    f = film(tmp_path / "film", (TOOL / "example" / "reel.js").read_text(encoding="utf-8"))
    shutil.copy(TOOL / "example" / "words.js", f / "words.js")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};window.COLORS={main:'#0e9f6e'};")
    im, out = still(f, 8.6)
    assert not any(q in out for q in ("NO WORDS", "NOT ON A WORD", "no icon"))
    r, g, b = im.mean((0, 1))
    assert g > r * 1.4 and g > b * 1.1 and (im.min(2) > 215).sum() > 5000
