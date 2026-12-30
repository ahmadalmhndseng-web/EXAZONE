"""Style 31: the draft of the film in depth, its colours, and the tool itself with a voice and a picture."""
import json
import shutil
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, depth, paths, pipeline
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project
from test_clippings import SAID, SHARED, SKILL, run

TOOL = SKILL / "depth"


@pytest.mark.parametrize("main,second", [(depth.MAIN, depth.SECOND), ("#7c3aec", "#1f6f5c"), ("#ffffff", "#0a0a0a"), ("#ffd400", "#ffd400")])
def test_cream_words_are_read_on_the_dark_wall_and_black_ones_under_the_marker(main, second):
    assert depth.contrast(depth.dark(main), "#f6ecd8") >= 11
    assert depth.contrast(depth.marker(second), "#1d1712") >= 8


def test_no_two_neighbours_are_the_same_kind_of_scene():
    said = [[["كلمة", 0, .3]] * n for n in (3, 9, 4, 8, 2, 7, 3)]
    plans = [{"photo": "bag" if i in (0, 5) else None} for i in range(7)]
    kinds = depth.scenes(said, plans)
    assert all(a != b for a, b in zip(kinds, kinds[1:])) and {"room", "file", "column"} <= set(kinds)
    assert all(len(line) <= 6 for line, k in zip(said, kinds) if k == "column")


def test_the_draft_gives_every_line_a_scene_and_counts_words_said_twice():
    js = depth.draft([*SAID, SAID[1]], {}, ["bag"], "#112233")
    assert js.count("scene(go(") == 3 and "img('bag'" in js and "img('logo'" in js and "#112233" in js
    assert 'w(2,"مو",1)' in js or 'w(3,"مو",1)' in js
    assert js.rstrip().endswith("start(END);") and "img('logo'" not in depth.draft(SAID, {}, [])
    with pytest.raises(StudioError, match="lamp"):
        depth.draft(SAID, {"style": "depth", "depth": {"objects": [{"say": "غالي", "photo": "lamp"}]}}, ["bag"])


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "depth"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs depth"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_what_can_be_made_again(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"reel.js", "words.js", "sounds.json", "img/a.png", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "engine/engine.js"}:
        q = p.path("depth", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("depth")).as_posix() for f in q.path("depth").rglob("*") if f.is_file()} == keep


def folder(f):
    """What depth.sh does after the voice has been handed over."""
    shutil.copytree(SKILL / "reel" / "engine", f / "engine")
    shutil.copytree(SKILL / "clippings" / "engine" / "fonts", f / "engine" / "fonts", dirs_exist_ok=True)
    shutil.copytree(TOOL / "engine", f / "engine", dirs_exist_ok=True)
    shutil.move(f / "engine" / "index.html", f / "index.html")
    shutil.copytree(SKILL / "clippings" / "sounds", f / "sounds")


@pytest.mark.slow
def test_the_draft_is_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c,#ffcc00")
    pic = np.zeros((900, 700, 4), np.uint8)
    cv2.ellipse(pic, (350, 450), (250, 330), 0, 0, 360, (40, 90, 230, 255), -1)
    cv2.imwrite(str(tmp_path / "egg.png"), pic)
    p.add_asset("egg", tmp_path / "egg.png")
    assert cli.main(["depth", str(p.root)]) == 0
    f = p.path("depth")
    folder(f)
    run(sys.executable, SHARED / "cutout.py", f)
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    run("node", SHARED / "render.mjs", f, "draft")
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.2)
    out = run(sys.executable, SKILL / "clippings" / "scripts" / "check.py", f, "out/draft.mp4")
    assert "too much flashing" not in out and "empty picture" not in out


@pytest.mark.slow
def test_a_scene_becomes_a_photo_that_stays_on_the_page_seen_from_the_side(tmp_path):
    f = tmp_path / "film"
    folder(f)
    (f / "words.js").write_text("window.WORDS={};")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};")
    (f / "reel.js").write_text("""const a=scene(0,1,{bg:'#00c800',look:{dust:0,bloom:0,vg:0,con:1}});
const b=scene(1,2,{bg:'#000000',ap:0,look:{dust:0,bloom:0,vg:0,con:1},cam:t=>({yaw:.12,tilt:-.12,d:1700})});
put(paint(100,150,k=>{k.fillStyle='#ffffff';k.fillRect(0,0,100,150)}),{w:900});
portal(a,null,{x:CX-250,y:CY+250,w:300,z:3});
tag('اسم',1,{x:CX,y:300,z:10,bg:'#0000ff',col:'#0000ff',sh:0});put(paint(9,9,k=>{k.fillStyle='#000000';k.fillRect(0,0,9,9)}),{w:900,y:-150,z:500});start(2);""")
    run("node", SHARED / "render.mjs", f, "stills", "1.5")
    im = cv2.imread(str(next((f / "out").glob("still-*.jpg"))))[..., ::-1].astype(int)
    green = (im[..., 1] > 150) & (im[..., 0] < 90)
    assert ((im[..., 2] > 180) & (im[..., 0] < 60) & (im[..., 1] < 60)).mean() > .01  # the name plate is not covered by what stands nearer
    ys, xs = np.nonzero(green)
    assert .05 < green.mean() < .16 and xs.mean() < 540 and ys.mean() > 960
