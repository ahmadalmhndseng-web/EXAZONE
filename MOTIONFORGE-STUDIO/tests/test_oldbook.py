"""Style 37: the plan of the paper collage, its papers, and the kit itself with a voice, a picture and a logo."""
import json
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import cli, oldbook, pipeline
from mfs_core.errors import StudioError
from mfs_core.media import probe
from mfs_project.project import Project
from test_clippings import SKILL

KIT = SKILL / "oldbook"


def line(text, at, step=.4):
    return [[w, round(at + i * step, 2), round(at + i * step + .3, 2)] for i, w in enumerate(text.split())]


SAID = [line("للأخطبوط ثلاثة قلوب،", .3), line("وهو يحتاجها كلها.", 1.7), line("زين،", 3.4), line("قلبان يدفعان 20 لتر.", 4.0), line("والثالث يتوقف.", 6.4)]


def test_scenes_keep_every_word_and_are_neither_short_nor_endless():
    long = [line("كلمة ثانية ثالثة رابعة.", 1.7 * i) for i in range(12)]
    for said in (SAID, long):
        groups = oldbook.scenes(said)
        assert [q for g in groups for q in g] == said
        assert all(sum(map(len, g)) <= oldbook.WORDS + 2 for g in groups)
    assert 4 <= len(oldbook.scenes(long)) <= 6


def test_say_holds_exactly_the_spoken_words_and_a_caption_for_each_part():
    data = json.loads(oldbook.script(SAID, {}, []))
    assert " ".join(q["say"] for q in data["lines"]).replace(" ... ", " ").split() == [w[0] for q in SAID for w in q]
    assert all(len(q["say"].split("...")) == len(q["caption"]) for q in data["lines"])
    assert data["loop"] and not json.loads(oldbook.script(SAID, {}, [], ""))["loop"]
    assert "20" in [q["number"] for q in data["lines"]]
    assert all(q["from"] == ["", ""] for q in data["lines"])  # a source is never invented


def test_the_draft_has_a_scene_for_every_line_and_a_title_on_the_first_frame():
    js = oldbook.draft(SAID, {"headline": "ثلاثة قلوب"}, ["octopus"], "")
    assert js.count("(t,d)=>{") == len(json.loads(oldbook.script(SAID, {}, []))["lines"])
    assert 'ransom("ثلاثة قلوب",540,330,190,-9' in js and '"octopus"' in js and "'logo'" in js
    assert 'ransom("زين"' not in js
    assert "'logo'" not in oldbook.draft(SAID, {}, [])
    with pytest.raises(StudioError, match="lamp"):
        oldbook.draft(SAID, {"style": "oldbook", "oldbook": {"objects": [{"say": "قلوب", "photo": "lamp"}]}}, [])


@pytest.mark.parametrize("colors,ground", [("", "red"), ("#7b3aec,#a78bfa", "main")])
def test_the_papers_are_the_brands_own(colors, ground):
    names, extra = oldbook.papers({"colors": colors})
    assert ground in names and set(extra) == ({"main", "second"} if colors else set())
    assert all(n in extra or n in oldbook.PAPERS for n in names)


def test_it_is_no_style_for_mfs_edit_nor_for_a_wide_film():
    class P:
        data, blank, fps = {"brief": {"style": "oldbook", "aspect": "16:9"}, "assets": {}}, False, 30
    from mfs_core.director import direct
    with pytest.raises(StudioError, match="mfs oldbook"):
        direct(P, [])
    with pytest.raises(StudioError, match="upright"):
        oldbook.hand_over(P, [])


def test_a_saved_project_keeps_the_plan(tmp_path):
    p = Project.create(tmp_path / "a", "a")
    keep = {"script.json", "art.json", "video.js", "said.json", "photos/a.png", "voice/all.wav"}
    for f in keep | {"out/preview.mp4", "frames/00001.jpg", "tex/a.png"}:
        q = p.path("oldbook", f)
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f)
    q = pipeline.open_saved(pipeline.save(p, tmp_path / "a.mfs"), tmp_path / "b")
    assert {f.relative_to(q.path("oldbook")).as_posix() for f in q.path("oldbook").rglob("*") if f.is_file()} == keep


def tool(f, name):
    return subprocess.run([sys.executable, name], cwd=f, capture_output=True, text=True)


def test_the_voice_keeps_its_own_clock_and_a_lost_word_is_told(tmp_path):
    shutil.copy(KIT / "kit-ar" / "make_voice.py", tmp_path)
    (tmp_path / "said.json").write_text(json.dumps({"lines": SAID, "seconds": 7.5}))
    plan = json.loads(oldbook.script(SAID, {}, []))
    (tmp_path / "script.json").write_text(json.dumps(plan))
    assert tool(tmp_path, "make_voice.py").returncode == 0
    t = json.loads((tmp_path / "timing.json").read_text())
    got = [round(v["start"] + w, 2) for v in t["vo"] for q in v["parts"] for w in q["w"]]
    assert got == [w[1] for q in SAID for w in q]
    plan["lines"][-1]["say"] += " زيادة"
    (tmp_path / "script.json").write_text(json.dumps(plan))
    assert "more words than the voice" in tool(tmp_path, "make_voice.py").stderr


@pytest.mark.slow
def test_the_draft_is_drawn_mixed_and_checked(tmp_path):
    p = e2e.fresh(tmp_path, colors="#1f6f5c,#ffcc00")
    pic = np.zeros((600, 500, 4), np.uint8)
    cv2.ellipse(pic, (250, 300), (180, 230), 0, 0, 360, (40, 90, 230, 255), -1)
    cv2.imwrite(str(tmp_path / "egg.png"), pic)
    p.add_asset("egg", tmp_path / "egg.png")
    cv2.imwrite(str(tmp_path / "logo.png"), np.full((300, 300, 3), (200, 30, 90), np.uint8))
    p.add_asset("logo", tmp_path / "logo.png")
    r = subprocess.run(["bash", SKILL / "scripts" / "oldbook.sh", p.root], capture_output=True, text=True)
    assert r.returncode == 0 and "READY" in r.stdout, r.stdout + r.stderr
    f = p.path("oldbook")
    import os
    r = subprocess.run(["bash", "build.sh"], cwd=f, capture_output=True, text=True, env={**os.environ, "PY": sys.executable})
    assert r.returncode == 0, r.stdout + r.stderr
    i = probe(f / "out" / "preview.mp4")
    assert (i["width"], i["height"]) == (1080, 1920) and i["has_audio"]
    assert i["duration"] == pytest.approx(json.loads((f / "out" / "info.json").read_text())["END"], abs=.1)
    egg = cv2.imread(str(f / "tex" / "egg.png"), cv2.IMREAD_UNCHANGED)
    h, w = egg.shape[:2]
    assert egg[h // 2, w // 2, 2] > 200 and egg[0, 0, 3] < 30  # its own colour, and cut out
    report, _ = pipeline.check(p)
    assert report["ok"] and report["film"].endswith("oldbook/out/preview.mp4")
    assert not [x for x in report["items"] if x["check"] in ("voice in time", "loudness") and x["level"] != "pass"]
    assert cli.main(["oldbook", str(p.root)]) == 0  # again: the plan is kept
