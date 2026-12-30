"""Style 35: the draft of the rope tool, and the tool itself: a scene for what each line says, its event on a word, music only where there is none."""
import json
import shutil
import sys

import numpy as np
import pytest

import e2e
import test_neon
from mfs_core import cli, pipeline, rope
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project
from test_clippings import SHARED, SKILL, run
from test_neon import line, still

TOOL = SKILL / "rope"
POEM = [line("كل", "عقدة", "وإلها", "حل"), line("إنت", "صاحب", "القرار", at=3), line("وتذكر", "التاريخ", at=6), line("لا", "تنتظر", at=9), line("نبني", "البيت", at=11), line("روح", "ابدأ", at=14), line("القرار", "بيدك", at=17)]


def test_every_line_gets_the_scene_of_what_it_speaks_of():
    got = rope.scenes(POEM)
    assert [q["kind"] for q in got] == ["knot", "crown", "tunnel", "no", "house", "order", "tie"]
    assert [POEM[q["line"] - 1][q["on"]][0] for q in got] == ["حل", "القرار", "التاريخ", "لا", "البيت", "ابدأ", "بيدك"]


def test_lines_that_say_nothing_known_take_turns_and_never_repeat_at_once():
    kinds = [q["kind"] for q in rope.scenes([line("هذا", "شيء", at=3 * i) for i in range(9)])]
    assert kinds[0] == "knot" and kinds[-1] == "tie" and all(len(set(kinds[i:i + 4])) == 4 for i in range(6))


def test_a_long_line_is_halved_at_its_rest():
    long = [["كلمة", .5 * i, .5 * i + .4] for i in range(5)] + [["كلمة", 3.6 + .5 * i, 4 + .5 * i] for i in range(5)]
    assert rope.gather([long]) == [(1, 0, 5), (1, 5, 10)] and rope.gather([POEM[0]]) == [(1, 0, 4)]


def test_the_draft_says_everything_and_takes_its_seconds_from_the_words():
    js = rope.draft(POEM, {}, [], "")
    assert js.startswith("//") and js.rstrip().endswith("start(END);") and 'draw(L[2]-0.12,{shape:"crown",words:say(2),on:w(2,"القرار")});' in js
    assert 'no(L[4]-0.12,{big:"لا",bigAt:w(4,"لا"),words:say(4,1,2),on:w(4,"تنتظر")+.3});' in js and 'echo:"ابدأ"' in js and 'logo(lineEnd(7)+.55,{ground:""});' in js
    assert "logo(" not in rope.draft(POEM, {}, []) and rope.draft([POEM[0]], {}, []).count("knot(") == 1


def test_it_is_no_style_for_mfs_edit():
    class P:
        data, blank, fps = {"brief": {"style": "rope"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs rope"):
        direct(P, [])


def test_a_saved_project_keeps_the_film_and_not_the_tool(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"reel.js", "words.js", "music.json", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "engine/engine.js"}:
        q = p.path("rope", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("rope")).as_posix() for f in q.path("rope").rglob("*") if f.is_file()} == keep


def folder(f):
    """What rope.sh does after the hand-over."""
    shutil.copytree(TOOL / "engine", f / "engine")
    shutil.move(f / "engine" / "index.html", f / "index.html")
    (f / "img").mkdir(exist_ok=True)


@pytest.fixture
def film(monkeypatch):
    monkeypatch.setattr(test_neon, "folder", folder)
    return test_neon.film


@pytest.mark.slow
def test_a_voice_alone_is_handed_over_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c")
    assert cli.main(["rope", str(p.root)]) == 0
    f = p.path("rope")
    folder(f)
    assert json.loads((f / "music.json").read_text())["parts"][0]["file"] == rope.LIBRARY[0]
    assert "scenes" in run("node", SHARED / "render.mjs", f, "info")
    info = json.loads((f / "out" / "info.json").read_text())
    assert info["CUES"] and all(q[0].startswith("lib:") for q in info["CUES"])
    out = run("node", SHARED / "render.mjs", f, "draft")
    assert "NOT ON A WORD" not in out and "TOO SHORT" not in out
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(info["END"], abs=.2)
    assert "too much flashing" not in run(sys.executable, SKILL / "clippings" / "scripts" / "check.py", f, "out/draft.mp4")


@pytest.mark.slow
def test_the_example_is_drawn_in_the_colour_of_the_brand_without_a_warning(tmp_path, film):
    f = film(tmp_path / "film", (TOOL / "example" / "reel.js").read_text(encoding="utf-8"))
    shutil.copy(TOOL / "example" / "words.js", f / "words.js")
    (f / "settings.js").write_text("window.SIZE={W:1080,H:1920};window.COLORS={main:'#0e9f6e'};")
    im, out = still(f, 4.2)                                               # the crown, all drawn, and its word
    assert not any(q in out for q in ("TOO SHORT", "NOT ON A WORD", "cannot draw"))
    r, g, b = im.mean((0, 1))
    assert g > r * 1.3 and g > b * 1.1 and (im[250:560].min(2) > 240).sum() > 20000
    assert np.ptp(im[850:1550].astype(int), axis=2).min() < 20            # the rope has no colour of its own


@pytest.mark.slow
def test_mistakes_are_said_in_words(tmp_path, film):
    f = film(tmp_path / "film", "knot(0,{words:[['شاي',1.4]]});draw(3,{shape:'fish',by:'jump',words:[]});point(4,{by:'split',words:[]});order(4.2,{words:[]});start(6);", {})
    (f / "words.js").write_text('window.WORDS={"1":{"at":0.2,"d":0.5,"w":[["شاي",0]]}};', encoding="utf-8")
    out = still(f, 2)[1]
    assert "NOT ON A WORD" in out and "cannot draw" in out and 'called "jump"' in out and "TOO SHORT" in out
