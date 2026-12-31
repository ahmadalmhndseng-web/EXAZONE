"""Style 32: the draft of the documentary room, the places it knows, and the tool itself with a speaker who no word may touch."""
import json
import shutil
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, pipeline, room
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project
from test_clippings import SAID, SHARED, SKILL, run

TOOL = SKILL / "room"


def test_a_place_is_known_with_the_letters_that_join_it():
    assert [room.place(w) for w in ("لإيران", "وبغداد،", "بالعراق", "للكويت", "البصرة")] == ["إيران", "بغداد", "العراق", "الكويت", "البصرة"]
    assert not any(room.place(w) for w in ("من", "بلد", "عن", "الناس", "وصل"))


def test_the_countries_it_names_are_on_the_map():
    world = json.loads((TOOL / "engine" / "geo" / "world.json").read_text(encoding="utf-8"))
    names = {q["properties"]["name"] for q in world["objects"]["countries"]["geometries"]}
    assert set(room.PLACES["lands"].values()) <= names
    assert all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in room.PLACES["cities"].values())


@pytest.mark.parametrize("colors", ["#0a0a0a", "#1f6f5c,#ffcc00", "#ffffff"])
def test_the_brand_is_seen_at_night_and_without_one_the_land_is_orange(colors):
    assert room.contrast(room.colour({"colors": colors}), room.NIGHT) >= 4
    assert room.colour({}) == room.LAND


def test_a_place_becomes_a_map_and_a_speaker_is_not_covered_all_the_time():
    line = lambda *w: [[q, i * .5, i * .5 + .4] for i, q in enumerate(w)]
    said = [line("شلون", "بدت", "الحكاية؟"), line("من", "بغداد", "قبل", "سنين"), line("راحت", "للبصرة", "بالليل", "وحدها"), line("شالت", "كتاب", "قديم", "وياها"), line("وبعدين", "رجعت", "للبيت", "وحدها")]
    kinds = [k for k, _ in room.scenes(said, [{"photo": None}] * 5, True)]
    assert kinds[0] == kinds[-1] == "room" and kinds[1] == "map" and all("room" in q for q in zip(kinds, kinds[1:]))


def test_the_draft_opens_darkens_and_ends_with_the_brand():
    js = room.draft([*SAID, SAID[1]], {}, ["bag"], "#112233")
    assert "opening(0)" in js and "'up'" in js and "dim(L[" in js and 'logo(' in js and "#112233" in js and js.rstrip().endswith("start(END);")
    assert "logo(" not in room.draft(SAID, {}, [])
    with pytest.raises(StudioError, match="lamp"):
        room.draft(SAID, {"style": "room", "room": {"objects": [{"say": "غالي", "photo": "lamp"}]}}, ["bag"])


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "room"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs room"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_the_pictures_of_the_speaker(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"reel.js", "words.js", "sounds.json", "img/a.png", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "engine/engine.js", "speaker/f00001.jpg"}:
        q = p.path("room", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("room")).as_posix() for f in q.path("room").rglob("*") if f.is_file()} == keep


def folder(f):
    """What room.sh does after the hand-over."""
    shutil.copytree(TOOL / "engine", f / "engine")
    shutil.move(f / "engine" / "index.html", f / "index.html")
    shutil.copytree(TOOL / "things", f / "img", dirs_exist_ok=True)
    shutil.copytree(SKILL / "clippings" / "sounds", f / "sounds")


def film(f, reel, speaker=None):
    folder(f)
    (f / "words.js").write_text("window.WORDS={};")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};")
    (f / "speaker.js").write_text(f"window.SPEAKER={json.dumps(speaker)};")
    (f / "places.js").write_text("const LANDS=" + json.dumps(room.PLACES["lands"]) + ",CITIES=" + json.dumps(room.PLACES["cities"]) + ";")
    (f / "reel.js").write_text(reel, encoding="utf-8")
    return f


def still(f, t):
    out = run("node", SHARED / "render.mjs", f, "stills", str(t))
    return cv2.imread(str(f / "out" / f"still-{t:06.3f}.jpg"))[..., ::-1].astype(int), out


@pytest.mark.slow
def test_a_voice_alone_is_handed_over_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c")
    assert cli.main(["room", str(p.root)]) == 0
    f = p.path("room")
    folder(f)
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    run("node", SHARED / "render.mjs", f, "draft")
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)
    out = run(sys.executable, SKILL / "clippings" / "scripts" / "check.py", f, "out/draft.mp4")
    assert "too much flashing" not in out


@pytest.mark.slow
def test_things_stand_behind_the_speaker_and_no_word_touches_the_person(tmp_path):
    H, W = 1920, 1080
    alpha = np.zeros((H, W), np.uint8)
    cv2.ellipse(alpha, (540, 1400), (330, 760), 0, 0, 360, 255, -1)       # from 640 down
    plate = np.where(alpha[..., None] > 0, np.uint8([0, 210, 0]), np.uint8([90, 90, 90]))
    (tmp_path / "film" / "speaker").mkdir(parents=True)
    mask = np.dstack([np.zeros((H, W, 3), np.uint8), alpha])
    cv2.imwrite(str(tmp_path / "f.jpg"), plate)
    cv2.imwrite(str(tmp_path / "m.png"), mask)
    grid = "".join("1" if v > .04 else "0" for v in cv2.resize((alpha > 40).astype(np.float32), room.GRID, interpolation=cv2.INTER_AREA).ravel())
    speaker = {"n": 1, "fps": 30, "step": .2, "face": [540, 850], "grid": [grid]}
    say = "say([['كلمة',.5],['ذهب',.8]],{key:'ذهب',y:1200,out:3})"
    f = film(tmp_path / "film", f"stage({{mood:0}});thing('crown',{{on:.1,x:540,y:980,w:900,behind:1}});{say};start(3);", speaker)
    shutil.copy(tmp_path / "f.jpg", f / "speaker" / "f00000.jpg")
    shutil.copy(tmp_path / "m.png", f / "speaker" / "m00000.png")
    im, out = still(f, 2)
    assert "NO WORDS" not in out
    body = cv2.erode(alpha, np.ones((41, 41), np.uint8)) > 0
    green = (im[..., 1] > im[..., 0] * 1.3) & (im[..., 1] > im[..., 2] * 1.3)
    assert green[body].mean() > .97                                         # neither the crown nor a word on the person
    gold = (im[..., 0] > 190) & (im[..., 2] < 150)
    ys = np.nonzero(gold)[0]
    assert len(ys) > 2000 and np.percentile(ys, 5) > 60 and (np.nonzero(gold)[0] < 800).any()
    # a person who fills the picture: the words are left out, and it is said
    (f / "speaker.js").write_text("window.SPEAKER=" + json.dumps({**speaker, "grid": ["1" * 576]}) + ";")
    _, out = still(f, 2)
    assert "NO WORDS" in out


@pytest.mark.slow
def test_the_map_has_sea_and_the_country_in_the_colour_of_the_brand(tmp_path):
    f = film(tmp_path / "film", "stage({});map({t:0,end:9,enter:'cut',on:'بغداد',cam:[[0,'العراق',.8,0]]}).light(.5);start(9);")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};window.COLORS={land:'#2060ff'};")
    im, _ = still(f, 3)
    blue = (im[..., 2] > 110) & (im[..., 2] > im[..., 0] * 1.8)
    ys, xs = np.nonzero(blue)
    assert .08 < blue.mean() < .4 and 380 < np.median(xs) < 700                # Iraq in the middle, found by its capital
    sea = (im[..., 2] > im[..., 0] * 1.6) & (im[..., 0] < 45) & (im[..., 1] > im[..., 0] * 1.5)
    assert .01 < sea.mean() < .3                                              # the Gulf is there, and it is not everywhere


@pytest.mark.slow
def test_a_rented_town_leaves_no_lake_in_the_land(tmp_path):
    f = film(tmp_path / "film", "stage({});map({t:0,end:9,enter:'cut',on:'Kazakhstan',cam:[[0,[63.3,45.9],4,0]]});start(9);")
    im, _ = still(f, 3)
    sea = (im[..., 2] > im[..., 0] * 1.6) & (im[..., 1] > im[..., 0] * 1.5)
    assert sea[700:1050, 300:800].mean() < .01


def test_a_gold_number_has_the_same_type_as_the_words():
    """The Arabic face and the Latin face must be declared for the same single weight, or the browser takes a serif for 2026."""
    html = (TOOL / "engine" / "index.html").read_text(encoding="utf-8")
    for weight in (700, 800):
        assert html.count(f"font-weight:{weight};") == 2
    assert "200 1000" not in html
