"""Style 15, app_pop: the scenes of an app's ad, from a brief that names them and from the words alone."""
import json
import shutil

import cv2
import numpy as np
import pytest

import e2e
import media as M
from mfs_core import cli, pipeline
from mfs_core import pop_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import pop_scenes as S
from mfs_project.project import Project
from mfs_qc.checks import _rgb, contrast

ST = styles()["app_pop"]


def _words(text, every=0.5): return [{"w": w, "s": round(i * every, 2), "e": round(i * every + 0.4, 2)} for i, w in enumerate(text.split())]


def test_the_brands_colour_is_kept_when_white_can_be_read_on_it():
    assert D.colours(ST, {"colors": "#e93946"})["main"] == "#e93946"
    pale = D.colours(ST, {"colors": ["#ffe14d"]})["main"]
    assert pale != "#ffe14d" and contrast(_rgb(pale), _rgb("#ffffff")) >= 3.1
    with pytest.raises(StudioError):
        D.colours(ST, {"colors": "red"})


def test_scenes_of_the_brief_open_on_their_words():
    words, snap = _words("افتح التطبيق كلشي بتطبيق واحد خصم لحد خمسين"), lambda t: round(t * 30) / 30
    rows = D.scripted(words, {"scenes": [{"kind": "phone"}, {"say": "كلشي", "kind": "pills"}, {"say": "خصم", "kind": "offer"}]}, 4.2, snap)
    assert [(r["i"], r["j"]) for r in rows] == [(0, 2), (2, 5), (5, 8)]
    assert rows[0]["a"] == 0 and rows[-1]["b"] == 4.2 and all(p["b"] == q["a"] for p, q in zip(rows, rows[1:]))
    assert abs(rows[1]["a"] - (words[2]["s"] - D.EARLY)) < 0.02
    for wrong in ([{}, {"say": "سيارة"}], [{"kind": "rocket"}], [{"kind": "end"}]):
        with pytest.raises(StudioError):
            D.scripted(words, {"scenes": wrong}, 4.2, snap)


def test_lines_take_the_times_of_their_words():
    rows = D._rows(["ماما تريد", "*مندي"], _words("ماما تريد مندي"), 0, 2)
    assert [r["times"] for r in rows] == [[0, 0.5], [1.0]] and [r["main"] for r in rows] == [False, True]
    assert all(t <= 1.6 for r in D._rows(["one two", "*three"], [], 0, 2) for t in r["times"])  # not said: still inside the scene


BRIEF = {"style": "app_pop", "aspect": "9:16", "brand": "طلبك", "colors": "#e93946", "pauses": "keep",
         "scenes": [{"kind": "ring", "figure": "man", "items": ["food"], "thing": "food", "lines": ["أهلاً وسهلاً", "*بكم"]},
                    {"say": "السر", "kind": "offer", "lead": "خصم لحد", "amount": "50%", "zero": "doughnut"}],
         "cta": {"headline": "كلشي بتطبيق واحد", "button": "نزّل التطبيق", "cast": ["man"]}}


def picture(path, colour, size=(300, 400)):
    im = np.zeros((*size[::-1], 4), np.uint8)
    cv2.ellipse(im, (size[0] // 2, size[1] // 2), (size[0] // 2 - 6, size[1] // 2 - 6), 0, 0, 360, (*colour, 255), -1)
    cv2.imwrite(str(path), im)
    return path


@pytest.fixture(scope="module")
def analyzed(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("pop")
    root = tmp_path / "p"
    run = lambda *a: cli.main([str(x) for x in a])
    (tmp_path / "s.txt").write_text(M.AR, encoding="utf-8")
    assert run("new", root, "--voice", M.voice("ar", M.AR, "ar-IQ-BasselNeural")[0]) == 0 and run("analyze", root) == 0 and run("transcript", root, "--script", tmp_path / "s.txt") == 0
    p = Project(root)
    p.add_asset("man", picture(tmp_path / "man.png", (180, 90, 40), (300, 700)))
    p.add_asset("food", picture(tmp_path / "food.png", (30, 140, 220)))
    p.save()
    return root


@pytest.fixture()
def film(analyzed, tmp_path):
    p = Project(shutil.copytree(analyzed, tmp_path / "p"))
    p.data["brief"] = json.loads(json.dumps(BRIEF))
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    return p


@pytest.mark.slow
def test_a_film_from_a_voice_and_its_scenes(film):
    tl, _ = pipeline.edit(film)
    scenes = [x for x in tl["layers"] if x["type"] == "pop"]
    assert [x["kind"] for x in scenes] == ["ring", "offer", "end"]
    assert scenes[1]["ground"] == "main" and tl["audio"]["music"]["drop"] == pytest.approx(scenes[1]["start"], abs=0.02)
    assert next(q for q in scenes[1]["words"] if q.get("part") == "amount")["text"] == "50%"
    _, report = pipeline.preview(film)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    assert not [i for i in report["items"] if i["level"] == "warn" and i["check"] in ("contrast", "text in frame")]


@pytest.mark.slow
def test_a_voice_alone_is_not_given_a_speaker(film):
    film.data["brief"]["scenes"] = [{"kind": "halo", "figure": "person"}]
    film.save()
    with pytest.raises(StudioError, match="no footage"):
        pipeline.edit(film)
    film.data["brief"].pop("scenes")
    film.save()
    tl, _ = pipeline.edit(film)
    assert not {x["kind"] for x in tl["layers"] if x["type"] == "pop"} & {"window", "capsule", "halo"}


@pytest.mark.slow
@pytest.mark.parametrize("aspect", ["9:16", "1:1", "16:9"])
def test_every_kind_draws_in_every_shape(film, aspect):
    from mfs_render.render import Renderer
    words = M.AR.split()
    film.data["brief"].update(aspect=aspect, scenes=[
        {"kind": "capsule", "figure": "man", "thing": "food"}, {"say": words[3], "kind": "phone", "note": {"title": "طلبك", "text": "اطلب هسه"}},
        {"say": words[6], "kind": "pills", "items": [["مطاعم", "food"], ["ماركت", None]]}, {"say": words[8], "kind": "ride", "figure": "food"},
        {"say": words[10], "kind": "map", "early": 0.3}])
    film.save()
    tl, _ = pipeline.edit(film)
    kinds = [x for x in tl["layers"] if x["type"] == "pop"]
    assert [x["kind"] for x in kinds] == ["capsule", "phone", "pills", "ride", "map", "end"]
    r = Renderer(film, tl, 270)
    for x in kinds:
        for f in (0.1, 0.5, 0.95):
            im = r.still(int((x["start"] + f * (x["end"] - x["start"])) * film.fps))
            assert im.std() > 1, (x["kind"], f)


@pytest.mark.parametrize("hh", [960, 675, 540])
def test_the_end_card_keeps_its_lines_apart(hh):
    cta = {"headline": "كلشي بتطبيق واحد", "button": "نزّل التطبيق", "handle": "07700000000|@demo"}
    ws = D.end_card(cta, {"brand": "طلبك"}, ST["fonts"], {}, {"hh": hh}, 0, 3, True)["words"]
    edges = [(q["y"] - e, q["y"] + e) for q in ws for e in [q["size"] * (0.95 if q.get("part") == "button" else 0.5)]]
    assert all(p[1] <= q[0] + 12 for p, q in zip(edges, edges[1:])) and edges[-1][1] < hh


@pytest.mark.slow
def test_footage_without_a_brief(tmp_path):
    p = e2e.fresh(tmp_path, style="app_pop", cta={"headline": "ابدأ اليوم"})
    tl, _ = pipeline.edit(p)
    scenes = [x for x in tl["layers"] if x["type"] == "pop"]
    assert any(x["kind"] == "window" or x.get("figure") == "person" for x in scenes) and scenes[-1]["kind"] == "end"
    assert all(q["t"] <= x["end"] - x["start"] for x in scenes for q in x["words"])
    assert set(S.KINDS) >= {x["kind"] for x in scenes}
