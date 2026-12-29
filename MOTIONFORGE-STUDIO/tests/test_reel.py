"""Style 29: the speech handed to the reel tool, its first draft, cut-outs, and the tool itself with Arabic words."""
import importlib.util
import json
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, models, paths, pipeline, reel
from mfs_core.errors import StudioError
from mfs_core.media import probe, read_audio
from mfs_project.project import Project

TOOL = paths.ROOT / ".claude" / "skills" / "motionforge-studio" / "reel"
SAID = [[["ليش", 0, .3], ["الزبون", .3, .8], ["غالي؟", .9, 1.4]], [["مو", 2, 2.2], ["لأن", 2.2, 2.4], ["مو", 2.4, 2.6], ["غالي", 2.6, 3]]]


def script(name):
    spec = importlib.util.spec_from_file_location(f"reel_{name}", TOOL / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_line_ends_with_its_sentence_at_a_rest_and_before_it_grows_too_long():
    w = [["a", 0, .3], ["b.", .3, .6], ["c", .7, 1.], ["d", 1.7, 2.], *[["x", 2 + i * .2, 2.2 + i * .2] for i in range(10)]]
    got = reel.lines(w)
    assert [len(q) for q in got] == [2, 1, 8, 3] and [x for q in got for x in q] == w


def test_the_draft_gives_every_line_a_scene_its_large_word_and_a_photo_and_counts_words_said_twice():
    js = reel.draft(SAID, {"colors": "#112233,#ffcc00"}, ["bag", "clock"], "#112233")
    assert js.count("use(scene(") == 3 and "img('bag'" in js and "img('clock'" in js and "img('logo'" in js and "disc(" not in js
    assert 'w(2,"مو",1)' in js and 'say(1,"غالي؟",{cls:\'i\'' in js and "#112233" in js
    assert "img('logo'" not in reel.draft(SAID, {}, []) and reel.draft(SAID, {}, []).count("disc(") == 2
    p = reel.plan(SAID, {"reel": {"objects": [{"say": "غالي", "photo": "clock"}]}}, ["bag", "clock"])
    assert [q["photo"] for q in p] == ["clock", "clock"]
    with pytest.raises(StudioError, match="lamp"):
        reel.plan(SAID, {"reel": {"objects": [{"say": "غالي", "photo": "lamp"}]}}, ["bag"])


@pytest.mark.parametrize("main", ["#7c3aec", "#ffe08a", "#1f9d55", "#e4405f", "#0a0a0a", "#ffffff"])
def test_words_can_be_read_on_all_three_grounds(main):
    for g0, _, ink, big in reel.grounds(main):
        assert min(reel.contrast(g0, ink), reel.contrast(g0, big)) >= 3, (main, g0, ink, big)
    assert reel.contrast("#ffffff", "#000000") == pytest.approx(21)


def test_the_reel_is_no_style_for_mfs_edit(tmp_path):
    class P:
        data, blank, fps = {"brief": {"style": "reel"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs reel"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_what_can_be_made_again(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    for f in ("reel.js", "words.js", "photos/a.jpg", "photos/credits.txt", "img/a.png", "voice/all.wav", "out/preview.mp4", "engine/engine.js"):
        q = p.path("reel", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    got = {f.relative_to(q.path("reel")).as_posix() for f in q.path("reel").rglob("*") if f.is_file()}
    assert got == {"reel.js", "words.js", "photos/a.jpg", "photos/credits.txt", "img/a.png", "voice/all.wav"}


def test_the_models_for_cutting_out_are_not_part_of_the_set_up():
    assert all(models.REGISTRY[n].get("later") for n in ("birefnet_lite", "midas_small")) and not models.REGISTRY["whisper-base"].get("later")


def test_photos_are_found_by_name_large_ones_first_and_one_of_each():
    rows = [["1", "LAMP", "Brand Desk Lamp Brass Finish Tall", "a", 600], ["2", "LAMP", "Desk Lamp, Black", "b", 2000], ["3", "LAMP", "Desk Lamp, Black with two arms", "c", 2000],
            ["4", "HAT", "Clamps", "d", 2000], ["5", "TABLE", "Desk", "e", 2000]]
    find = script("photos").search
    assert [r[0] for r in find(rows, "desk lamp")] == ["2", "3", "1"] and find(rows, "lamp", 1)[0][0] == "2" and find(rows, "moon") == []


def test_a_print_is_wiped_off_and_the_black_around_the_object_does_not_come_in():
    rng = np.random.default_rng(1)
    im = np.zeros((400, 400, 4), np.uint8)
    im[60:340, 60:340, 3] = 255
    im[60:340, 60:340, :3] = 170 + rng.integers(-6, 7, (280, 280, 1))
    clean = im.copy()
    im[190:215, 80:320, :3] = 20
    for up in (0, .2):
        got = script("wipe").wipe(im, [.17, .44, .66, .13], up)
        assert np.abs(got[180:225, 70:330, :3].astype(int) - clean[180:225, 70:330, :3]).max() < 30
        assert (got[..., 3] == im[..., 3]).all() and (got[70:150] == im[70:150]).all()


@pytest.fixture(scope="module")
def handed(tmp_path_factory):
    """A short Arabic voice handed over, with a picture that is cut out already."""
    p = e2e.fresh(tmp_path_factory.mktemp("reel"), colors="#1f6f5c,#ffcc00")
    pic = np.zeros((900, 700, 4), np.uint8)
    cv2.ellipse(pic, (350, 450), (250, 330), 0, 0, 360, (40, 90, 230, 255), -1)
    cv2.imwrite(str(p.root.parent / "egg.png"), pic)
    p.add_asset("egg", p.root.parent / "egg.png")
    assert cli.main(["reel", str(p.root)]) == 0
    f = p.path("reel")
    shutil.copytree(TOOL / "engine", f / "engine")
    shutil.move(f / "engine" / "index.html", f / "index.html")
    return p, f


def run(*a):
    r = subprocess.run([str(q) for q in a], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


@pytest.mark.slow
def test_the_speech_is_handed_over_in_lines_with_the_second_of_every_word(handed):
    p, f = handed
    words = json.loads((f / "words.js").read_text(encoding="utf-8").removeprefix("window.WORDS=").rstrip(";\n"))
    assert len(words) >= 2 and all(q["w"][0][1] == 0 for q in words.values())
    at = [q["at"] + t for q in words.values() for _, t in q["w"]]
    assert at == sorted(at) and probe(f / "voice" / "all.wav")["duration"] >= at[-1]
    x = read_audio(f / "voice" / "all.wav", 16000, mono=True)
    assert np.abs(np.concatenate([x[int(q["at"] * 16000):int((q["at"] + q["d"]) * 16000)] for q in words.values()])).mean() > .005
    assert (f / "music.wav").exists() and "img('egg'" in (f / "reel.js").read_text(encoding="utf-8")
    mine = "// mine\n" + (f / "reel.js").read_text(encoding="utf-8")
    (f / "reel.js").write_text(mine, encoding="utf-8")
    assert cli.main(["reel", str(p.root)]) == 0 and (f / "reel.js").read_text(encoding="utf-8") == mine  # a written film is never replaced
    assert not p.path("timeline.json").exists()


@pytest.mark.slow
def test_the_draft_is_cut_out_drawn_and_mixed_and_words_are_up_when_heard(handed):
    p, f = handed
    s = TOOL / "scripts"
    assert "egg" in run(sys.executable, s / "cutout.py", f)
    cut = cv2.imread(str(f / "img" / "egg.png"), -1)
    assert cut.shape[2] == 4 and .7 < (cut[..., 3] > 128).mean() < .8 and (f / "img" / "egg_d.png").exists()  # an ellipse in its box: .785
    assert "scenes" in run("node", s / "render.mjs", f, "info")
    big = reel.plan(json.loads((f / "said.json").read_text(encoding="utf-8"))["lines"][:1], {}, [])[0]["big"][0].strip(reel.PUNCT)
    words = json.loads((f / "words.js").read_text(encoding="utf-8").removeprefix("window.WORDS=").rstrip(";\n"))["1"]
    t = words["at"] + dict(map(tuple, words["w"]))[big]
    end = words["at"] + words["d"]
    times = [round(max(t - .25, 0), 3), round(min(t + .5, end), 3)]
    run("node", s / "render.mjs", f, "stills", ",".join(map(str, times)))
    before, after = (cv2.imread(str(q)).astype(int) for q in sorted((f / "out").glob("still-*.jpg")))
    h, w = before.shape[:2]

    def ink(im):  # the large word stands around y 700 of 1920, in the brand's green on cream
        q = im[int(h * .24):int(h * .40), int(w * .06):int(w * .94)]
        return (np.abs(q - [92, 111, 31]).max(2) < 60).mean()
    assert ink(before) < .01 and ink(after) > .03
    run("node", s / "render.mjs", f, "draft")
    run(sys.executable, s / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)


@pytest.mark.slow
@pytest.mark.parametrize("cls,font,word", [("i", '700 300px "Aref Ruqaa"', "تجمعهن"), ("h", "900 300px Tajawal", "إلّاً"), ("r", "400 300px Rakkas", "ينتج")])
def test_no_letter_is_cut_off_in_any_arabic_face(handed, cls, font, word):
    """Slanted letters climb far above their line: a word has the same ink as on a sheet with plenty of room."""
    _, f = handed
    d = f.parent / f"face-{cls}"
    shutil.copytree(f, d, ignore=shutil.ignore_patterns("out", "voice", "photos", "music.wav"))
    (d / "words.js").write_text('window.WORDS={"1":{"at":0,"d":8,"w":[["a",0]]}};')
    scene = "use(scene({},{},{{g0:'#ffffff',g1:'#ffffff',cam:[[0,0,0,1,0],[9,0,0,1,0]]}}));"
    free = f"k.font='{font}';k.direction='rtl';k.textAlign='center';k.fillStyle='#000000';k.fillText('{word}',540,900)"
    (d / "reel.js").write_text(f"const END=8;{scene.format(0, 3)}text([['{word}',-2]],{{cls:'{cls}',fs:300,x:540,y:900,col:'#000000'}});"
                               f"{scene.format(4, 9)}put(paint(1080,1920,k=>{{{free}}}),{{x:540,y:960,w:1080,t:3,sh:0,drift:0}});start(END);", encoding="utf-8")
    run("node", TOOL / "scripts" / "render.mjs", d, "stills", "1.5,6")
    word_, sheet = ((cv2.imread(str(q), 0) < 120).sum() for q in sorted((d / "out").glob("still-*.jpg")))
    assert sheet > 5000 and word_ == pytest.approx(sheet, rel=.02)


@pytest.mark.slow
def test_the_menu_shows_the_style_with_the_films_own_words_above_the_objects(tmp_path):
    p = e2e.fresh(tmp_path, headline="سر|التسويق")
    assert cli.main(["menu", str(p.root), "--only", "29"]) == 0
    pic = cv2.imread(str(p.path("renders", "styles.jpg")))[24:664, 24:384].astype(int)
    plain = cv2.resize(cv2.imread(str(paths.STYLES / "reel.jpg")), (360, 640), interpolation=cv2.INTER_AREA).astype(int)
    rows = np.where((np.abs(pic - plain).max(2) > 60).sum(1) > 3)[0]
    assert len(rows) > 40 and 30 < rows.min() and rows.max() < 216  # the lamp begins at 217
