"""Style 33: the draft of the neon studio, and the tool itself with a speaker who keeps every pixel and who no word may touch."""
import json
import shutil
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, neon, pipeline
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_core.room import GRID
from mfs_project.project import Project
from test_clippings import SAID, SHARED, SKILL, run

TOOL = SKILL / "neon"


def line(*w, at=0.):
    return [[q, at + i * .5, at + i * .5 + .4] for i, q in enumerate(w)]


@pytest.mark.parametrize("colors", ["#0a0a0a", "#1f6f5c,#ffcc00", "#ffffff", "#ffcc00"])
def test_the_studio_is_not_black_and_white_words_are_read_on_it(colors):
    c = neon.colour({"colors": colors})
    assert neon.contrast(c, neon.DARK) >= 2.4 and neon.contrast(c, "#ffffff") >= 2.4
    assert neon.colour({}) == neon.MAIN


def test_a_list_becomes_neon_and_a_sentence_does_not():
    got = neon.items(line("نهتم", "بالمحتوى", "والتصوير", "والترويج"))
    assert [q[0] for q in got] == ["المحتوى", "التصوير", "الترويج"] and [q[1] for q in got] == [.5, 1., 1.5]
    assert [q[0] for q in neon.items(line("فكرة،", "تصوير،", "نشر"))] == ["فكرة", "تصوير", "نشر"]
    assert not neon.items(line("وإنت", "بس", "استقبل", "زبائنك")) and not neon.items(line("هذا", "أحسن", "مكان"))


def test_the_icon_says_what_the_word_says_and_is_drawn():
    assert [neon.icon(w) for w in ("المحتوى", "التصوير", "الترويج", "توصيل مجاني", "شي ثاني")] == ["content", "camera", "megaphone", "truck", "star"]
    drawn = (TOOL / "engine" / "icons.js").read_text(encoding="utf-8")
    assert all(f"\n {k}:'" in drawn for k in [*neon.ICONS, "star", "spark"])


def test_a_line_without_room_over_the_speaker_gets_a_shot_of_its_own_but_never_two():
    said = [line("صاحب", "محل؟"), line("نهتم", "بالمحتوى", "والتصوير", "والترويج", at=2), line("وإنت", "استقبل", "زبائنك", at=5), line("راسلنا", "هسه", at=8)]
    plans = [{"photo": None}] * 4
    full = neon.scenes(said, plans, [.05] * 4)
    assert not full[0]["wall"] and full[1]["wall"] and not full[2]["wall"] and full[1]["kind"] == "neon" and full[3]["call"]
    assert not any(q["wall"] for q in neon.scenes(said, plans, [.9] * 4)) and all(q["wall"] for q in neon.scenes(said, plans))


def test_the_draft_has_a_cut_with_light_and_ends_with_the_brand():
    said = [line("صاحب", "محل؟"), line("نهتم", "بالمحتوى", "والتصوير", "والترويج", at=3), line("راسلنا", "هسه", at=6)]
    js = neon.draft(said, {}, ["bag"], "#112233")
    assert "say([[\"نهتم\",3.0]]" in js and "icon(\"chat\"" in js
    assert "shot(0," in js and "leak:1" in js and "logo(" in js and "#112233" in js and js.rstrip().endswith("start(END);")
    assert "logo(" not in neon.draft(SAID, {}, [])


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "neon"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs neon"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_the_pictures_of_the_speaker(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"reel.js", "words.js", "sounds.json", "img/a.png", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "engine/engine.js", "speaker/f00001.jpg"}:
        q = p.path("neon", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("neon")).as_posix() for f in q.path("neon").rglob("*") if f.is_file()} == keep


def folder(f):
    """What neon.sh does after the hand-over."""
    shutil.copytree(TOOL / "engine", f / "engine")
    shutil.move(f / "engine" / "index.html", f / "index.html")
    shutil.copytree(SKILL / "clippings" / "sounds", f / "sounds")


def film(f, reel, speaker=None):
    folder(f)
    (f / "words.js").write_text("window.WORDS={};")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};")
    (f / "speaker.js").write_text(f"window.SPEAKER={json.dumps(speaker)};")
    (f / "reel.js").write_text(reel, encoding="utf-8")
    return f


def still(f, t):
    out = run("node", SHARED / "render.mjs", f, "stills", str(t))
    return cv2.imread(str(f / "out" / f"still-{t:06.3f}.jpg"))[..., ::-1].astype(int), out


@pytest.mark.slow
def test_a_voice_alone_is_handed_over_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c")
    assert cli.main(["neon", str(p.root)]) == 0
    f = p.path("neon")
    folder(f)
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    run("node", SHARED / "render.mjs", f, "draft")
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)
    out = run(sys.executable, SKILL / "clippings" / "scripts" / "check.py", f, "out/draft.mp4")
    assert "too much flashing" not in out


def person(tmp_path, grid=None):
    H, W = 1920, 1080
    alpha = np.zeros((H, W), np.uint8)
    cv2.ellipse(alpha, (540, 1400), (330, 760), 0, 0, 360, 255, -1)       # from 640 down
    plate = np.where(alpha[..., None] > 0, np.uint8([60, 190, 60]), np.uint8([90, 90, 90]))
    (tmp_path / "film" / "speaker").mkdir(parents=True)
    cv2.imwrite(str(tmp_path / "film" / "speaker" / "f00000.jpg"), plate, [cv2.IMWRITE_JPEG_QUALITY, 98])
    cv2.imwrite(str(tmp_path / "film" / "speaker" / "m00000.png"), np.dstack([np.zeros((H, W, 3), np.uint8), alpha]))
    grid = grid or "".join("1" if v > .04 else "0" for v in cv2.resize((alpha > 40).astype(np.float32), GRID, interpolation=cv2.INTER_AREA).ravel())
    return alpha, {"n": 1, "fps": 30, "step": .2, "face": [540, 850], "grid": [grid]}


@pytest.mark.slow
def test_glass_stands_behind_the_speaker_no_word_touches_them_and_the_face_keeps_its_colour(tmp_path):
    alpha, speaker = person(tmp_path)
    words = "say([['كلمة',.5],['ذهب',.8]],{key:'ذهب',y:1200,out:3});"
    f = film(tmp_path / "film", f"shot(0,{{}});prop('star',{{t:0,x:540,y:800,w:900,blur:0}});{words}start(3);", speaker)
    im, out = still(f, 2)
    assert "NO WORDS" not in out
    body = cv2.erode(alpha, np.ones((41, 41), np.uint8)) > 0
    green = (im[..., 1] > im[..., 0] * 1.15) & (im[..., 1] > im[..., 2] * 1.05)
    assert green[body][: body.sum() // 2].mean() > .97                     # neither the star nor a word on the person
    assert np.abs(im[840:880, 500:580].mean((0, 1)) - (60, 190, 60)).max() < 26     # the face as filmed
    white = im.min(2) > 215
    assert white[:640].sum() > 2000 and not white[cv2.erode(alpha, np.ones((9, 9), np.uint8)) > 0].any()          # the words stand over the head
    assert im[300:600, :80, 2].mean() > im[300:600, :80, 1].mean() * 1.25     # the room in the light of the brand


@pytest.mark.slow
def test_words_get_smaller_before_they_are_left_out(tmp_path):
    alpha, speaker = person(tmp_path)
    f = film(tmp_path / "film", "shot(0,{});neon([['فكرة',.2,'star'],['تصوير',.4,'camera'],['نشر',.6,'chat']],{out:3});start(3);", speaker)
    im, out = still(f, 2)
    assert "NO WORDS" not in out and (im.min(2) > 215).sum() > 2000
    (f / "speaker.js").write_text("window.SPEAKER=" + json.dumps({**speaker, "grid": ["1" * 576]}) + ";")
    assert "NO WORDS" in still(f, 2)[1]


@pytest.mark.slow
def test_the_example_is_drawn_in_the_colour_of_the_brand_without_a_warning(tmp_path):
    f = film(tmp_path / "film", (TOOL / "example" / "reel.js").read_text(encoding="utf-8"))
    shutil.copy(TOOL / "example" / "words.js", f / "words.js")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};window.COLORS={main:'#0e9f6e'};")
    im, out = still(f, 5.5)
    assert "NO WORDS" not in out and "no icon" not in out
    r, g, b = im.mean((0, 1))
    assert g > r * 1.4 and g > b * 1.1 and (im.min(2) > 215).sum() > 8000
