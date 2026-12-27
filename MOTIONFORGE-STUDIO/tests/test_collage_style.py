"""The collage style: what its director decides from the words, how its scenes are drawn, checked and taken apart."""
import copy

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import collage_director as D
from mfs_core import menu, pipeline
from mfs_core.director import norm, styles
from mfs_core.errors import StudioError
from mfs_motion import collage as C
from mfs_motion import collage_scenes as S
from mfs_timeline import timeline as T

ST = styles()["collage"]
PAL = D.colours(ST, {})
F = ST["fonts"]["display"]


def say(text, step=0.45, start=0.3):
    out, t = [], start
    for w in text.split():
        if w == "|":
            t += 0.6
            continue
        out.append({"w": w, "s": round(t, 3), "e": round(t + step * 0.85, 3)})
        t += step
    return out


TALK = say("اليوم عدنا عرض قوي على كل الأجهزة | وبكل الألوان موجودة | بذاكرة 256GB 512GB وحتى 1TB | تقدرون تتواصلون ويانا اليوم | عنواننا بغداد شارع الصناعة")


def scene(kind="speaker", **kw):
    return {"id": "x", "type": "collage", "kind": kind, "start": 0, "end": 2.0, "font": F, "small": ST["fonts"]["body"], "colors": PAL, "words": [], "box": {"s1": [0, 0, 1, 1]}, "tone": [0.1, 0.8], **kw}


def line(text, y=600, size=200, **kw):
    return {"text": text, "font": F, "size": size, "x": 0, "y": y, "t": 0.1, "move": "slam", "width": 940, **kw}


def test_words_decide_the_scenes_and_nothing_is_invented():
    end = TALK[-1]["e"] + 0.2
    brief = {"products": [{"body": "#ccc"}], "place": "بغداد|شارع الصناعة"}
    rows = D.plan(TALK, brief, ST, end)
    kinds = [r["kind"] for r in rows]
    assert kinds[0] == "speaker" and {"products", "list", "place"} <= set(kinds)
    assert rows[0]["a"] == 0 and rows[-1]["b"] == end and all(p["b"] == q["a"] and p["j"] == q["i"] for p, q in zip(rows, rows[1:]))
    assert (rows[0]["i"], rows[-1]["j"]) == (0, len(TALK))
    x = next(r for r in rows if r["kind"] == "list")
    assert [i["text"] for i in x["items"]] == ["256GB", "512GB", "1TB"] and x["label"] == "ذاكرة"
    bare = [r["kind"] for r in D.plan(TALK, {}, ST, end)]
    assert "products" not in bare and "place" not in bare  # only with something of the client's to show
    assert "place" not in [r["kind"] for r in D.plan(TALK, {"place": "البصرة"}, ST, end)]
    assert all(r["kind"] != "speaker" for r in D.plan(TALK, {}, ST, end, lambda a, b: False))  # nobody in the picture


def test_every_spoken_word_is_read_and_the_important_one_is_large():
    bs = D.beats(TALK[:10], {"keywords": ["عرض قوي"]}, ST)
    assert " ".join(r["text"] for b in bs for r in b["rows"]).split() == [w["w"] for w in TALK[:10]]
    assert all(sum(r["main"] for r in b["rows"]) == 1 and len(b["rows"]) <= 2 for b in bs)
    assert any("عرض قوي" in r["text"] and r["main"] and r["key"] for b in bs for r in b["rows"])  # words of the brief stay together
    assert not any(norm(b["rows"][-1]["text"].split()[-1]) in ("كل", "على") for b in bs[:-1])


def test_pauses_that_were_cut_out_still_separate_phrases():
    words = [{"w": w, "s": i * 0.4 + (1.0 if i > 2 else 0), "e": i * 0.4 + 0.35 + (1.0 if i > 2 else 0)} for i, w in enumerate("one two three four five".split())]
    segs = [{"source": "s1", "in": 0, "out": 36, "start": 0}, {"source": "s1", "in": 65, "out": 100, "start": 36}]
    an = [{"id": "s1", "speech": {"words": words}}]
    from mfs_core.director import words_on_timeline
    got = D.mark_pauses(words_on_timeline(segs, an, 30), segs, an, 30)
    assert got[3]["s"] - got[2]["e"] < 0.2 and got[3]["pause"] > 0.9
    assert [" ".join(r["text"] for r in b["rows"]) for b in D.beats(got, {}, ST)][0] == "one two three"


def test_client_colours_stay_readable():
    from mfs_qc.checks import _rgb, contrast
    p = D.colours(ST, {"colors": "#203a8f, #f5f5f5"})
    assert contrast(_rgb(p["accent"]), _rgb(p["ink"])) >= 5 and contrast(_rgb("#ffffff"), _rgb(p["lit"])) > 5
    assert D.colours(ST, {"colors": ["#ff7ad9"]})["accent"] == "#ff7ad9"
    for wrong in ("red", "#12", "#gggggg"):
        with pytest.raises(StudioError):
            D.colours(ST, {"colors": wrong})


def test_wrong_scene_settings_are_refused_in_words():
    assert S.problems(scene()) == []
    bad = S.problems(scene("party", words=[{"text": "a"}], colors={}))
    assert any("party" in m for m in bad) and any("words.0" in m for m in bad) and any("accent2" in m for m in bad)
    assert S.problems(scene("list")) and S.problems(scene(box=None)) and S.problems(scene(words=[line(" ")]))
    assert S.assets(scene("card", logo="logo", items=[{"asset": "p1"}, {"body": "#fff"}])) == ["p1", "logo"]


def test_a_longer_word_shrinks_to_its_place_and_shapes_keep_away_from_type():
    q = line("سعر", size=300)
    a, b = S.word_box(q), S.word_box({**q, "text": "كلام أطول بكثير من المكان المخصص له"})
    assert b[2] - b[0] <= 941 and a[3] - a[1] > b[3] - b[1]
    L = scene(words=[line("سعر", y=-690)])
    assert not S.free(L, 0, -690, 50) and S.free(L, 0, 300, 150)


@pytest.mark.parametrize("size", [(1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)])
def test_places_for_type_are_inside_every_shape_and_off_the_speaker(size):
    P = S.stage(*size)
    who = S.to_frame(S.person_box(scene(ratio=0.9), size), size)
    for k in ("type", "head"):
        x, y, w, h = P[k]
        b = S.to_frame([x - w / 2, y - h / 2, x + w / 2, y + h / 2], size)
        assert b[0] >= 0 and b[1] >= 0 and b[2] <= size[0] and b[3] <= size[1]
        assert min(b[2], who[2]) - max(b[0], who[0]) <= 0.02 * size[0] or min(b[3], who[3]) - max(b[1], who[1]) <= 0.02 * size[1]


def test_every_kind_of_scene_draws_and_only_the_words_change():
    photo = np.dstack([np.full((300, 400, 3), 0.6, np.float32), np.ones((300, 400), np.float32)])
    who = (np.dstack([np.full((250, 220, 3), 0.5, np.float32), np.ones((250, 220), np.float32)]).astype(np.float32), 4.0)
    image = lambda name, pal, dots: S.photo_print(photo, pal, dots=dots)
    for kind in S.KINDS:
        L = scene(kind, words=[line("كلمة")], items=[{"text": "16GB", "t": 0.2, "asset": "p"}, {"text": "50%", "t": 0.6, "asset": "p"}], chat=[], phone={"t": 0.1, "lines": ["هلا"]}, tag={"t": 0.1, "text": "خصم"}, enter="zoom", leave="whip")
        full, clean = (S.frame(L, 1.2, (1080, 1920), 0.25, who, image, words=w) for w in (True, False))
        assert full.shape == (480, 270, 3) and full.dtype == np.uint8
        d = np.abs(full.astype(int) - clean).max(2)
        b = [int(v * 0.25) for v in S.to_frame(S.word_box(L["words"][0]), (1080, 1920))]
        assert d[b[1]:b[3], b[0]:b[2]].max() > 60 and d[:150].max() < 25, kind
        back = C.lift(full, clean).astype(np.float32) / 255
        again = clean / 255 * (1 - back[..., 3:]) + back[..., :3] * back[..., 3:]
        assert cv2.PSNR((again * 255).astype(np.uint8), full) > 33, kind


def test_copies_of_a_picture_go_when_it_goes():
    im = np.ones((64, 64, 4), np.float32)
    key = id(im)
    C.World(100, 100).add(im, scale=0.2)
    assert any(k[0] == key for k in C._COPIES)
    del im
    assert not any(k[0] == key for k in C._COPIES)


def test_the_menu_shows_a_moment_with_words():
    tl = {"duration_frames": 120, "canvas": {"fps": 30}, "layers": [scene(words=[line("a", t=0.1, end=0.8), line("b", t=0.9), line("c", t=1.0)]), {**scene("word"), "id": "y", "start": 2.0, "end": 4.0}]}
    assert 1.4 < menu.best_moment(tl) < 1.9


@pytest.mark.slow
def test_layers_of_the_package_stack_to_the_film(tmp_path):
    from mfs_render import render as R
    p = e2e.fresh(tmp_path, style="collage", headline="سر التسويق", max_duration=3, badge="خصم 50%")
    tl, _ = pipeline.edit(p)
    tl = copy.deepcopy(tl)
    tl["canvas"].update(w=360, h=640)  # a scene is laid out in its own units, so a small canvas is the same film
    T.Document(p).save(tl)
    r = R.Renderer(p, tl)
    r.prepare()
    e2e.keep_mattes(p)
    facts = R.export_package(p, tl)
    names = [c[0] for c in facts["layers"]]
    assert names[:2] == ["plate", "subject"] and "scene-1" in names and "scene-1 words" in names
    x = T.layer(tl, "scene-1")
    n = facts["layers"][names.index("scene-1")]
    for t in (0.05, 0.9, x["end"] - 0.1):
        f = int(t * 30)
        pic = e2e.rgba(p.path("package", n[1]), f - n[2], 360, 640)[..., :3]
        w = e2e.rgba(p.path("package", facts["layers"][names.index("scene-1 words")][1]), f - n[2], 360, 640)
        got = pic * (1 - w[..., 3:]) + w[..., :3] * w[..., 3:]
        assert cv2.PSNR((got * 255).astype(np.uint8), r.still(f)) > 32
