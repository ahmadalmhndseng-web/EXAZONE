"""Style 18, world: scenes on one ground, from a brief that names them and from the words alone."""
import json
import shutil

import cv2
import numpy as np
import pytest

import media as M
from mfs_core import cli, pipeline
from mfs_core import world_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import world as W
from mfs_project.project import Project
from mfs_qc.checks import _rgb, contrast

ST = styles()["world"]


def test_the_darker_colour_is_the_ground_and_thin_type_can_be_read_on_it():
    a, b = D.colours(ST, {"colors": "#fdc50a,#0b3a7a"}), D.colours(ST, {"colors": "#0b3a7a,#fdc50a"})
    assert a == b and a["hot"] == "#fdc50a"
    for asked in ("#fdc50a,#0b3a7a", "#ff0000", "#ffffff,#ffee00", "#101010,#151515", ""):
        c = D.colours(ST, {"colors": asked} if asked else {})
        assert contrast(_rgb(c["ink"]), _rgb(c["ground"])) >= 5.2 and contrast(_rgb(c["hot"]), _rgb(c["ground"])) >= 2.7, asked
    with pytest.raises(StudioError):
        D.colours(ST, {"colors": "red"})


def test_a_short_heavy_word_is_drawn_out_and_nothing_is_wider_than_its_place():
    row = lambda text, main: {"text": text, "main": main, "times": [0.0]}
    qs, high, wide = D.block([row("هسه بأنسب", False), row("سعر", True)], 800, ST["fonts"])
    assert qs[1]["stretch"] > 1.3 * D._width({**qs[1], "stretch": None}) and wide <= 805
    assert qs[0]["y"] < qs[1]["y"] and high > qs[1]["y"] - qs[0]["y"]
    qs, _, wide = D.block([row("كلمة طويلة جداً ما تنتهي بسرعة أبداً", True), row("M-ONE", True)], 800, ST["fonts"])
    assert wide <= 805 and not qs[1].get("stretch")


def test_the_camera_rests_on_what_it_was_sent_to():
    L = {"camera": {"start": [0, 0, 2, 0], "moves": [{"a": 0.2, "b": 1.0, "to": [0, 0, 1, 0]}, {"a": 2.0, "b": 3.0, "to": [900, 1500, 1, 10], "via": [[100, 500], [800, 1000]]}]}}
    assert np.allclose(W.view(L, 0), [0, 0, 2, 0], atol=8) and np.allclose(W.view(L, 1.5), [0, 0, 1, 0], atol=8)  # it is never quite still
    assert np.allclose(W.view(L, 3.2), [900, 1500, 1, 10], atol=8)
    way = np.array([W.view(L, t)[1] for t in np.linspace(2, 3, 30)])
    assert (np.diff(way) > -1e-6).all()


BRIEF = {"style": "world", "aspect": "9:16", "brand": "M-ONE", "colors": "#fdc50a,#0b3a7a", "pauses": "keep", "cta": {"headline": "M-ONE", "button": "تواصلوا ويانا", "handle": "بغداد"}}


@pytest.fixture(scope="module")
def analyzed(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("world")
    root = tmp_path / "p"
    run = lambda *a: cli.main([str(x) for x in a])
    (tmp_path / "s.txt").write_text(M.AR, encoding="utf-8")
    assert run("new", root, "--voice", M.voice("ar", M.AR, "ar-IQ-BasselNeural")[0]) == 0 and run("analyze", root) == 0 and run("transcript", root, "--script", tmp_path / "s.txt") == 0
    p, im = Project(root), np.zeros((400, 300, 4), np.uint8)
    cv2.ellipse(im, (150, 200), (140, 190), 0, 0, 360, (30, 140, 220, 255), -1)
    cv2.imwrite(str(tmp_path / "photo.png"), im)
    p.add_asset("photo1", tmp_path / "photo.png")
    p.save()
    return root


@pytest.fixture()
def film(analyzed, tmp_path):
    p = Project(shutil.copytree(analyzed, tmp_path / "p"))
    p.data["brief"] = json.loads(json.dumps(BRIEF))
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    return p


def scenes(*kinds):
    """The voice cut into as many scenes, each with the words that are said in it."""
    ws, out = [w.strip("،.") for w in M.AR.split()], []
    for i, k in enumerate(kinds):
        mine = ws[i * len(ws) // len(kinds):(i + 1) * len(ws) // len(kinds)]
        q = {"say": mine[0], "kind": k, "lines": [mine[0]]}
        rest = " ".join(mine[1:]) or mine[0]
        q.update({"count": {"items": ["10GB", "1TB"]}, "stairs": {"items": [[rest, "eye"], "M-ONE"]}, "place": {"items": [rest, "بغداد"]}, "reveal": {"thing": {"asset": "photo1"}, "below": ["*" + rest]},
                  "words": {"thing": {"asset": "photo1", "act": "flip"}, "below": ["*" + rest]}, "spin": {"below": [rest]}, "open": {"lines": ["*" + mine[0], rest]}, "name": {"text": "M-ONE"}, "rail": {"text": max(rest.split(), key=len)}}.get(k, {"text": rest}))
        out.append(q)
    return out


@pytest.mark.slow
def test_a_film_from_a_voice_alone_passes_and_never_stands_two_scenes_on_one_place(film):
    tl, notes = pipeline.edit(film)
    L, end = [x for x in tl["layers"] if x["type"] == "world"]
    assert (L["kind"], end["kind"]) == ("world", "end") and L["end"] == end["start"] and tl["audio"]["music"] is None
    said, shown = set(M.AR.replace("،", " ").replace(".", " ").split()), " ".join(q["text"] for q in L["words"]).split()
    assert len(said & set(shown)) >= 0.9 * len(said)
    at = [[s["x"] + s["box"][0], s["y"] + s["box"][1], s["x"] + s["box"][2], s["y"] + s["box"][3]] for s in L["stations"] if s["kind"] != "band"]
    assert not any(D.hits(p, q, 0) for i, p in enumerate(at) for q in at[i + 1:])
    assert not [e for e in tl["audio"]["sfx"] if end["start"] - 0.1 < e["t"] < end["start"]]  # silent before the blow
    _, report = pipeline.preview(film)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    assert not [i for i in report["items"] if i["level"] == "warn" and i["check"] in ("contrast", "text in frame", "overlap")], report["items"]


@pytest.mark.slow
@pytest.mark.parametrize("aspect", ["9:16", "1:1", "16:9"])
@pytest.mark.parametrize("kinds", [("open", "rail", "spin", "count"), ("open", "name", "stairs"), ("open", "eye", "words", "click"), ("open", "button", "reveal", "place")])
def test_every_kind_draws_in_every_shape(film, aspect, kinds):
    from mfs_render.render import Renderer
    film.data["brief"].update(aspect=aspect, scenes=scenes(*kinds))
    film.save()
    tl, _ = pipeline.edit(film)
    L, end = [x for x in tl["layers"] if x["type"] == "world"]
    assert [s["kind"] for s in L["stations"] if s["kind"] != "band"] == list(kinds)
    r = Renderer(film, tl, 270)
    for t in np.linspace(0.6, end["end"] - 0.1, 14):
        assert r.still(int(t * film.fps)).std() > 4, t
    size = (tl["canvas"]["w"], tl["canvas"]["h"])
    for q in L["words"]:
        if not W.moving(q):
            box = W.on_screen(L, q, size)[0]
            assert box[0] > -2 and box[1] > -2 and box[2] < size[0] + 2 and box[3] < size[1] + 2, (q["text"], box)


@pytest.mark.slow
def test_a_wrong_brief_is_explained(film):
    for wrong, said in (([{}, {"say": "سيارة"}], "not said"), ([{"kind": "rocket"}], "Unknown kind"), ([{"kind": "count"}], "needs items"), ([{"kind": "words", "thing": {"asset": "photo9"}}], "mfs add"),
                        ([{"kind": "reveal"}], "cut-out picture"), ([{"kind": "rail", "text": "دار"}], "cannot lead"), ([{"kind": "words", "go": "up"}, {"say": M.AR.split()[3]}], "Unknown way")):
        film.data["brief"]["scenes"] = wrong
        film.save()
        with pytest.raises(StudioError, match=said):
            pipeline.edit(film)
