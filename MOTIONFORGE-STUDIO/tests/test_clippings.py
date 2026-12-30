"""Style 30: the draft of the clippings film, its colours, the picture search, and the tool itself with Arabic words on strips."""
import importlib.util
import json
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, clippings, paths, pipeline, reel
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project

SKILL = paths.ROOT / ".claude" / "skills" / "motionforge-studio"
TOOL, SHARED = SKILL / "clippings", SKILL / "reel" / "scripts"
SAID = [[["ليش", 0, .3], ["الزبون", .3, .8], ["غالي؟", .9, 1.4]], [["مو", 2, 2.2], ["لأن", 2.2, 2.4], ["مو", 2.8, 3.], ["غالي", 3., 3.4]]]


def archive():
    spec = importlib.util.spec_from_file_location("clippings_archive", TOOL / "scripts" / "archive.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(*a):
    r = subprocess.run([str(q) for q in a], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


@pytest.mark.parametrize("main,second", [(clippings.MAIN, clippings.SECOND), ("#7c3aec", "#fbc23c"), ("#ffffff", "#0a0a0a"), ("#1f9d55", "#1f9d55")])
def test_words_can_be_read_on_every_strip_and_two_strips_are_told_apart(main, second):
    for ground, _, _, strips in clippings.grounds(main, second):
        assert len(strips) == 2
        assert all(clippings.contrast(bg, ink) >= 3 for bg, ink in strips), (main, ground, strips)
        assert clippings.contrast(strips[0][0], ground) >= 3 and clippings.contrast(strips[0][0], strips[1][0]) >= 1.6


def test_a_strip_carries_two_or_three_short_words_that_are_said_together():
    line = [["كل", 0, .2], ["سنة", .2, .5], ["يبتعد", .5, .9], ["تقريباً", 1.4, 1.8], ["أربعة", 1.8, 2.1], ["سنتيمتر،", 2.1, 2.6], ["مو", 2.6, 2.8]]
    assert [[w[0] for w in q] for q in clippings.chunks(line)] == [["كل", "سنة", "يبتعد"], ["تقريباً", "أربعة"], ["سنتيمتر،"], ["مو"]]


def test_the_draft_gives_every_line_a_scene_and_counts_words_said_twice():
    js = clippings.draft(SAID, {}, ["bag"], "#112233")
    assert js.count("\nsc(") == 2 and js.count("sc(lineEnd") == 1 and "img('bag'" in js and "flat('logo'" in js and "#112233" in js
    assert '{after:w(2,"مو",1)-.01}' in js and "cls:'i'" in js and js.rstrip().endswith("start(END);")
    assert "flat('logo'" not in clippings.draft(SAID, {}, [])
    with pytest.raises(StudioError, match="lamp"):
        clippings.draft(SAID, {"style": "clippings", "clippings": {"objects": [{"say": "غالي", "photo": "lamp"}]}}, ["bag"])


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "clippings"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs clippings"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_what_can_be_made_again(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    for f in ("reel.js", "words.js", "photos/a.jpg", "photos/credits.txt", "img/a.png", "voice/all.wav", "out/preview.mp4", "engine/engine.js"):
        q = p.path("clippings", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    got = {f.relative_to(q.path("clippings")).as_posix() for f in q.path("clippings").rglob("*") if f.is_file()}
    assert got == {"reel.js", "words.js", "photos/a.jpg", "photos/credits.txt", "img/a.png", "voice/all.wav"}


@pytest.mark.parametrize("licence,ok", [("Public domain", True), ("CC0", True), ("PDM", True), ("No restrictions", True), ("CC BY 4.0", False), ("CC BY-SA 3.0", False), ("", False), ("Fair use", False)])
def test_only_pictures_that_belong_to_everyone_are_taken(licence, ok):
    assert archive().free({"extmetadata": {"LicenseShortName": {"value": licence}}}) is ok


def test_a_picture_is_saved_with_its_licence_and_a_restricted_one_is_not(tmp_path, monkeypatch):
    m = archive()
    data = cv2.imencode(".jpg", np.full((3000, 5000, 3), 90, np.uint8))[1].tobytes()
    info = {"url": "u", "width": 5000, "height": 3000, "extmetadata": {"LicenseShortName": {"value": "Public domain"}, "Artist": {"value": "<a href='x'>A. Painter</a>"}}}
    monkeypatch.setattr(m, "ask", lambda **q: {"query": {"pages": {"1": {"imageinfo": [info]}}}})
    monkeypatch.setattr(m, "fetch", lambda url: data)
    m.get(tmp_path, "sea", "Old sea.jpg")
    assert cv2.imread(str(tmp_path / "photos" / "sea.jpg")).shape == (2400, 4000, 3)
    assert "sea: Old sea.jpg | A. Painter | Public domain | https://commons.wikimedia.org/wiki/File:Old_sea.jpg" in (tmp_path / "photos" / "credits.txt").read_text()
    info["extmetadata"]["LicenseShortName"]["value"] = "CC BY-SA 4.0"
    with pytest.raises(SystemExit, match="Choose another"):
        m.get(tmp_path, "two", "Two.jpg")
    assert not (tmp_path / "photos" / "two.jpg").exists()


@pytest.fixture(scope="module")
def handed(tmp_path_factory):
    """A short Arabic voice handed over by the script of the skill, with a picture that is cut out already."""
    p = e2e.fresh(tmp_path_factory.mktemp("clippings"), colors="#1f6f5c,#ffcc00")
    pic = np.zeros((900, 700, 4), np.uint8)
    cv2.ellipse(pic, (350, 450), (250, 330), 0, 0, 360, (40, 90, 230, 255), -1)
    cv2.imwrite(str(p.root.parent / "egg.png"), pic)
    p.add_asset("egg", p.root.parent / "egg.png")
    assert cli.main(["clippings", str(p.root)]) == 0
    f = p.path("clippings")
    shutil.copytree(SKILL / "reel" / "engine", f / "engine")
    shutil.copytree(TOOL / "engine", f / "engine", dirs_exist_ok=True)
    shutil.move(f / "engine" / "index.html", f / "index.html")
    shutil.copytree(TOOL / "sounds", f / "sounds")
    return p, f


@pytest.mark.slow
def test_the_draft_is_drawn_mixed_and_checked_and_its_strip_is_up_when_the_words_are_heard(handed):
    p, f = handed
    run(sys.executable, SHARED / "cutout.py", f)
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    line = json.loads((f / "said.json").read_text(encoding="utf-8"))["lines"][0]
    words = json.loads((f / "words.js").read_text(encoding="utf-8").removeprefix("window.WORDS=").rstrip(";\n"))["1"]
    first = clippings.chunks(line)[0]
    t = words["at"] + dict(map(tuple, words["w"]))[first[0][0].strip(reel.PUNCT)]
    ground, ink = clippings.grounds("#1f6f5c", "#ffcc00")[0][3][0]
    run("node", SHARED / "render.mjs", f, "stills", f"{t + .35:.3f}")
    im = cv2.imread(str(next((f / "out").glob("still-*.jpg"))))[..., ::-1].astype(int)
    part = im[int(im.shape[0] * .12):int(im.shape[0] * .23)]

    def share(c):
        return (np.abs(part - [int(c[i:i + 2], 16) for i in (1, 3, 5)]).max(2) < 60).mean()
    assert share(ground) > .15 and share(ink) > .01
    run("node", SHARED / "render.mjs", f, "draft")
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)
    out = run(sys.executable, TOOL / "scripts" / "check.py", f, "out/draft.mp4")
    assert "light changes" in out and "too much flashing" not in out and "empty picture" not in out and (f / "out" / "cuts.jpg").exists()
    whole = json.loads((f / "out" / "info.json").read_text())["END"] * 30
    assert int(run("node", SHARED / "render.mjs", f, "draft", "0", ".3").split()[0]) <= 14  # a small change: only these seconds are drawn again
    assert len(list((f / "out" / "frames-draft").glob("*.jpg"))) == pytest.approx(whole, abs=1)
    run("node", SHARED / "render.mjs", f, "stills", "1.5")  # frame 45 was not drawn again: its colours are still the drawn ones
    seen, drawn = (cv2.resize(cv2.imread(str(f / "out" / q)), (54, 96), interpolation=cv2.INTER_AREA).astype(int) for q in ("frames-draft/f00045.jpg", "still-01.500.jpg"))
    assert np.abs((seen - drawn).mean((0, 1))).max() < 5
    first = (f / "out" / "frames-draft" / "f00003.jpg").read_bytes()
    run("node", SHARED / "render.mjs", f, "draft", ".6", ".8")
    assert (f / "out" / "frames-draft" / "f00003.jpg").read_bytes() == first  # a second part does not undo the first
    # music in pieces and sounds from the library, on a second; the pictures stay
    (f / "music.json").write_text(json.dumps({"parts": [{"file": "dark-trailer-strings", "from": 13.4, "at": 1, "to": 2}], "duck": .7, "level": -27}))
    (f / "sounds.json").write_text(json.dumps([["stone-hit", 1.5, -6]]))
    before = json.loads(run("ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=nb_frames", "-of", "json", f / "out" / "draft.mp4"))
    assert "Saved" in run(sys.executable, SHARED / "mix.py", f, "draft") and "same pictures" in run(sys.executable, SHARED / "mix.py", f, "draft")
    assert json.loads(run("ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=nb_frames", "-of", "json", f / "out" / "draft.mp4")) == before
    (f / "sounds.json").write_text(json.dumps([["no-such-sound", 1.5, -6]]))
    assert "no-such-sound" in subprocess.run([sys.executable, SHARED / "mix.py", f, "draft"], capture_output=True, text=True).stderr
    mine = "// mine\n" + (f / "reel.js").read_text(encoding="utf-8")
    (f / "reel.js").write_text(mine, encoding="utf-8")
    assert cli.main(["clippings", str(p.root)]) == 0 and (f / "reel.js").read_text(encoding="utf-8") == mine  # a written film is never replaced


@pytest.mark.slow
@pytest.mark.parametrize("cls,word", [("i", "تجمعهن"), ("r", "إلّاً"), ("h", "ينتج")])
def test_a_strip_covers_its_whole_word_and_stays_in_the_picture(handed, cls, word):
    """Letters that climb and hang stay on their strip, and a long line is made smaller until it fits."""
    _, f = handed
    d = f.parent / f"strip-{cls}"
    shutil.copytree(f, d, ignore=shutil.ignore_patterns("out", "voice", "photos", "music.wav"))
    (d / "words.js").write_text('window.WORDS={"1":{"at":0,"d":8,"w":[["a",0]]}};')
    scene = "sc({},{},{{g0:'#ffffff',g1:'#ffffff',vg:0,dots:0,dust:0,dirt:0,beam:[0,0,0]}},[[{},540,960,1.0,{{}}]]);"
    (d / "reel.js").write_text(f"const END=8;{scene.format(0, 3, 0)}bar([['{word}',.1]],{{y:960,fs:260,cls:'{cls}',bg:'#00aa00',col:'#cc0000'}});"
                               f"{scene.format(3, 8, 3)}bar([['{' '.join([word] * 5)}',3.1]],{{y:960,fs:260,cls:'{cls}',bg:'#00aa00',col:'#cc0000'}});start(END);", encoding="utf-8")
    run("node", SHARED / "render.mjs", d, "stills", "2,5")
    for q in sorted((d / "out").glob("still-*.jpg")):
        im = cv2.imread(str(q)).astype(int)
        red, green = ((im[..., a] - im[..., b] > 70) for a, b in ((2, 1), (1, 2)))
        (ry, rx), (gy, gx) = np.where(red), np.where(green)
        s = im.shape[1] / 1080
        assert red.sum() > 2000 and gy.min() < ry.min() and ry.max() < gy.max() and gx.min() < rx.min() and rx.max() < gx.max()
        assert gx.min() >= 30 * s and gx.max() <= 1050 * s


@pytest.mark.slow
def test_the_menu_shows_the_style_with_the_films_own_words_on_strips(tmp_path):
    p = e2e.fresh(tmp_path, headline="سر|التسويق")
    assert cli.main(["menu", str(p.root), "--only", "30"]) == 0
    pic = cv2.imread(str(p.path("renders", "styles.jpg")))[24:664, 24:384].astype(int)
    plain = cv2.resize(cv2.imread(str(paths.STYLES / "clippings.jpg")), (360, 640), interpolation=cv2.INTER_AREA).astype(int)
    rows = np.where((np.abs(pic - plain).max(2) > 60).sum(1) > 20)[0]
    assert len(rows) > 60 and rows.min() > 40 and rows.max() < 600


def test_a_huge_painted_picture_is_not_lost_in_4k():
    """Over 8192 a side the browser draws nothing: such a picture is made at the largest size that works, in its shape."""
    line = next(q for q in (SKILL / "reel" / "engine" / "kit.js").read_text(encoding="utf-8").splitlines() if q.startswith("const canv="))
    js = f"const DPR=2,S=[];const canvR=(w,h,f)=>{{f({{scale:s=>S.push(w,h,s)}});}};{line}canv(3120,4425,()=>0);canv(1000,460,()=>0);console.log(JSON.stringify(S))"
    w, h, s, *small = json.loads(run("node", "-e", js))
    assert h == 8192 and w / h == pytest.approx(3120 / 4425, abs=.001) and s == pytest.approx(8192 / 4425) and small == [2000, 920, 2]


def test_the_skill_installs_for_both_programs_and_keeps_what_was_there(tmp_path):
    """One folder for Claude Code and Google Antigravity; an older copy is put aside, and a folder of somebody else is left alone."""
    box, home = tmp_path / "box", tmp_path / "home"
    (box / "motionforge-studio").mkdir(parents=True)
    shutil.copy(SKILL / "SKILL.md", box / "motionforge-studio")
    shutil.copy(SKILL / "install" / "install.sh", box)
    other = home / ".gemini" / "antigravity" / "skills" / "motionforge-studio"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("name: another\n")
    for _ in range(2):
        subprocess.run(["bash", str(box / "install.sh"), "--no-studio"], env={"HOME": str(home), "PATH": "/usr/bin:/bin"}, check=True, capture_output=True)
    for d in (".claude/skills", ".gemini/config/skills"):
        assert (home / d / "motionforge-studio" / "SKILL.md").read_bytes() == (SKILL / "SKILL.md").read_bytes()
        assert not (home / d / "motionforge-studio" / "motionforge-studio").exists()
    assert len(list((home / ".motionforge-studio-before").iterdir())) == 2
    assert (other / "SKILL.md").read_text() == "name: another\n"
