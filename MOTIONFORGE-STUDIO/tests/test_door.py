"""Style 36, two worlds: the draft (which word is the door, what happens to which thing) and the tool, which draws a word as a real hole between two worlds."""
import json
import re
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, door, pipeline, reel
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_core.menu import blender_here
from mfs_project.project import Project
from test_clippings import SHARED, SKILL, run
from test_neon import line

TOOL = SKILL / "door"
FILM = TOOL / "engine" / "film.py"
needs_blender = pytest.mark.skipif(not blender_here(), reason="Blender is not installed (mfs setup --blender)")
AD = [line("محلك", "فارغ"), line("الكاميرا", "مو", "السبب", at=1.4), line("هسه", "كلشي", "يختلف", at=3.2), line("تصوير", "احترافي", at=5), line("احجز", "موعدك", at=6.4)]


def plan(*a, **k):
    return json.loads(door.draft(*a, **k))


def test_the_door_is_a_word_that_says_things_change():
    assert door.opens(AD) == (2, 0)
    assert door.opens(AD, "يختلف") == (2, 2) and door.opens([line("واحد", "اثنين", "ثلاثة"), line("أربعة", "خمسة", at=2), line("ستة", "سبعة", at=4)]) == (1, 1)
    with pytest.raises(StudioError, match="not in the speech"):
        door.opens(AD, "سمكة")
    with pytest.raises(StudioError, match="two halves"):
        door.opens([line("كلمة", "وحدة")])


def test_each_thing_suffers_what_is_said_of_it():
    f = plan(AD, {}, [], "")
    assert [(q["thing"], q["does"]) for q in f["paper"]] == [("shop", "falls"), ("camera", "crossed")] and f["paper"][1]["on"] == "مو"
    assert f["door"] == "هسه" and [q["thing"] for q in f["world"]] == ["shop", "camera"] and f["mark"]["rows"] == ["احجز موعدك"] and f["colors"]["main"] == door.VIOLET
    shown = " ".join([*(r for q in f["paper"] for r in q["rows"]), *f["above"], f["door"], *(r for q in f["world"] for r in q["rows"]), *f["mark"]["rows"]])
    assert shown.split() == [w[0] for q in AD for w in q]                 # everything is said, in order
    assert "mark" not in plan(AD, {}, [])


def test_the_client_s_picture_name_and_colour_are_used():
    f = plan(AD, {"style": "door", "colors": "#0e9f6e", "brand": "النور", "door": {"word": "يختلف", "objects": [{"say": "تصوير", "photo": "shoe"}]}}, ["shoe"], "")
    assert f["world"][0]["thing"] == "photo:shoe" and f["above"] == ["هسه كلشي"] and f["mark"]["rows"] == [{"text": "النور", "for": "احجز موعدك"}]
    assert reel.contrast(f["colors"]["main"], "#ffffff") >= 2.4


def test_long_lines_are_broken_into_rows_and_halved():
    assert door.halves(line("الزبون", "يمر", "وما", "يدخل")) == ["الزبون يمر", "وما يدخل"] and door.halves(line("نعم")) == ["نعم"]
    assert [len(q) for q in door.parts([line(*"كلمة " .split() * 9)])] == [4, 5] or sum(len(q) for q in door.parts([line(*["كلمة"] * 9)])) == 9
    assert [len(q) for q in door.parts([line("هاي"), line("وهاي", "قصيرة", at=.5)])] == [3]


def test_it_is_no_style_for_mfs_edit_and_only_tall(tmp_path):
    class P:
        data, blank, fps = {"brief": {"style": "door"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs door"):
        direct(P, [])
    P.data["brief"]["aspect"] = "16:9"
    with pytest.raises(StudioError, match="tall"):
        door.hand_over(P, [])


def test_a_saved_project_keeps_the_plan_and_not_the_pictures(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"film.json", "said.json", "photos/shoe.png", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "out/drawn/paper-540-x/00001.png"}:
        q = p.path("door", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("door")).as_posix() for f in q.path("door").rglob("*") if f.is_file()} == keep


def film(folder, **change):
    folder.mkdir(parents=True)
    for d in ("photos", "img", "voice"):
        (folder / d).mkdir()
    f = {**json.loads((TOOL / "example" / "film.json").read_text(encoding="utf-8")), **change}
    (folder / "film.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    shutil.copy(TOOL / "example" / "said.json", folder)
    return folder


def test_every_word_takes_its_second_from_the_speech(tmp_path):
    f = film(tmp_path / "f")
    out = run(sys.executable, FILM, f, "info")
    assert '"يتغير" at 3.69 s' in out and "SHORT" not in out and "NOT SHOWN" not in out
    info, music = json.loads((f / "out" / "info.json").read_text()), json.loads((f / "music.json").read_text())
    assert dict(map(tuple, info["texts"]))["والزبائن"] == 5.9 and info["END"] == pytest.approx(9.7, abs=.3)
    a, b = music["parts"]
    assert a["low"] and a["to"] == b["at"] == 3.69 and a["from"] == pytest.approx(b["from"] - 3.69) and "low" not in b   # the same track, muffled until the word
    assert all(q[0].startswith("lib:") for q in info["CUES"])


@pytest.mark.parametrize("change, says", [({"door": "سمكة"}, "NOT SAID"), ({"around": ["fish"]}, "UNKNOWN THING"), ({"around": ["photo:shoe"]}, "NO PICTURE"), ({"paper": [{"thing": "shop", "does": "jumps", "rows": ["محلك"]}]}, "UNKNOWN"),
                                          ({"paper": [{"thing": "shop", "on": "يتغير", "rows": ["محلك"]}]}, "no word of its own"), ({"paper": [], "above": [], "door": "فارغ"}, "TOO EARLY"), ({"world": []}, "EMPTY")])
def test_mistakes_are_said_in_words(tmp_path, change, says):
    r = subprocess.run([sys.executable, str(FILM), str(film(tmp_path / "f", **change)), "info"], capture_output=True, text=True)
    assert r.returncode and says in r.stderr and "Traceback" not in r.stderr


def test_every_thing_the_draft_can_choose_is_drawn():
    code = (TOOL / "engine" / "shapes.py").read_text(encoding="utf-8")
    drawn = set(re.findall(r'^    "([a-z ]+)": ', code, re.M))
    assert set(door.MEANS) - {"film"} <= drawn and all(f"`{d}`" in (TOOL / "reference.md").read_text() for d in ("falls", "crossed", "cut", "pile", "shakes", "shrinks", "leaves", "stands"))


@needs_blender
@pytest.mark.slow
def test_the_other_world_is_seen_through_the_letters_only(tmp_path):
    f = film(tmp_path / "f")
    im = np.full((300, 200, 4), 0, np.uint8); im[50:250, 40:160] = (0, 0, 230, 255)
    cv2.imwrite(str(f / "photos" / "shoe.png"), im)
    p = json.loads((f / "film.json").read_text()); p["world"][0]["thing"] = "photo:shoe"; p["paper"][0]["thing"] = "photo:shoe"
    (f / "film.json").write_text(json.dumps(p, ensure_ascii=False))
    run(sys.executable, FILM, f, "look", 0.4, 3.95, 5.4, 9.5)
    s = cv2.imread(str(f / "out" / "look.jpg")).astype(int)
    a, b, c, d = (s[:600, 360 * i:360 * (i + 1)] for i in range(4))
    colour = lambda q: np.ptp(q, axis=2) > 50  # noqa: E731
    assert colour(a).mean() < .002                                        # paper has no colour, the client's red picture neither
    assert .01 < colour(b).mean() < .35 and not colour(b[:150]).any()     # light only where the word is
    red = lambda q: ((q[..., 2] > 130) & (q[..., 1] < 90)).mean()  # noqa: E731
    assert red(c) > .02 > red(d) and colour(d).mean() > .5                # there it has its colour; at the end the brand stands in its place
    g = c[20:140].reshape(-1, 3)
    assert (g.min(1) > 225).mean() > .03                                  # white words


@needs_blender
@pytest.mark.slow
def test_a_voice_alone_is_handed_over_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c")
    assert cli.main(["door", str(p.root)]) == 0
    f = p.path("door")
    assert not (f / "music.wav").exists() and json.loads((f / "film.json").read_text())["music"] == door.LIBRARY
    m = json.loads((f / "film.json").read_text())
    run(sys.executable, FILM, f, "draft", 90)
    run(sys.executable, SHARED / "mix.py", f, "draft")
    i = probe(f / "out" / "draft.mp4")
    end = json.loads((f / "out" / "info.json").read_text())["END"]
    assert (i["width"], i["height"]) == (540, 960) and i["has_audio"] and i["duration"] == pytest.approx(end, abs=.1) and m["door"]
    rep, _ = pipeline.check(p, f / "out" / "draft.mp4")
    assert next(q for q in rep["items"] if q["check"] == "voice in time")["level"] == "pass"
    before = {q: q.stat().st_mtime for q in (f / "out" / "drawn").rglob("*.*g")}
    m["colors"]["main"] = "#7b3aec"
    (f / "film.json").write_text(json.dumps(m, ensure_ascii=False))
    run(sys.executable, FILM, f, "draft", 90)                             # another colour: only the other world is drawn again
    left = {q: q.stat().st_mtime for q in (f / "out" / "drawn").rglob("*.*g")}
    assert {q for q in before if "paper-" in str(q)} <= set(left) and all(left[q] == t for q, t in before.items() if "paper-" in str(q)) and not any("world-" in str(q) and q in left for q in before)
