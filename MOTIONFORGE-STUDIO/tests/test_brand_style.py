"""The brand motion style: which shot follows from what is said, how scenes come and go, and that type and person stay apart."""
import copy

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import brand_director as D
from mfs_core import collage_director as C
from mfs_core import menu, pipeline
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import brand_scenes as S
from mfs_motion import scenes
from mfs_timeline import timeline as T
from test_collage_style import TALK, say

ST = styles()["brand_motion"]
PAL = D.colours(ST, {})
F, SMALL = ST["fonts"]["display"], ST["fonts"]["body"]
SHAPES = [(1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080)]


def scene(kind="flat", **kw):
    return {"id": "x", "type": "motion", "kind": kind, "start": 0, "end": 2.4, "font": F, "small": SMALL, "colors": PAL, "words": [], "figure": None, "box": {"s1": [0, 0, 1, 1]}, **kw}


def line(text, y=-450, size=200, **kw):
    return {"text": text, "font": F, "size": size, "x": 0, "y": y, "t": 0.1, "move": "rise", "width": 900, "tone": "main", **kw}


def footage():
    """A grey picture with a person in the middle of it: (source, picture, matte)."""
    rgb, a = np.full((960, 540, 3), 90, np.uint8), np.zeros((960, 540), np.uint8)
    cv2.ellipse(a, (270, 960), (170, 620), 0, 0, 360, 255, -1)
    rgb[a > 0] = (200, 150, 120)
    return "s1", rgb, a


def test_what_is_said_picks_the_shot():
    talk = say("اليوم عدنا عرض قوي على كل الأجهزة | والسعر مناسب للكل اليوم | بذاكرة 256GB 512GB وحتى 1TB | تقدرون تتواصلون ويانا اليوم | عنواننا بغداد شارع الصناعة")
    brief = {"place": "بغداد|شارع الصناعة"}
    rows = D.choose(C.plan(talk, brief, ST, talk[-1]["e"] + 0.2), talk, brief, True)
    shots = [r["shot"] for r in rows]
    assert shots[0] == "reveal" and "dots" in shots and rows[-1]["figure"] == {"prop": "flats"}
    assert all(p != q or p == "dots" for p, q in zip(shots, shots[1:]))
    assert D.topic(say("هذا السعر مناسب")) == "cash" and D.topic(say("شقق للبيع")) == "keys" and D.topic(say("هلا بيكم")) is None
    plain = D.choose(C.plan(talk, brief, ST, 20), talk, {**brief, "things": "no"}, True)
    assert not any(isinstance(r["figure"], dict) for r in plain)  # the studio's pictures can be left out


def test_every_word_is_shown_once_and_one_line_leads():
    bs = D.stacks(TALK[:10], {"keywords": ["عرض قوي"]}, ST)
    assert " ".join(r["text"] for b in bs for r in b["rows"]).split() == [w["w"] for w in TALK[:10]]
    assert all(sum(r["main"] for r in b["rows"]) == 1 and len(b["rows"]) <= 3 for b in bs)
    for b in bs:
        q = D.block(b["rows"], S.stage(1080, 1920)["type"], ST["fonts"])
        lead = max(range(len(q)), key=lambda i: q[i]["size"])
        assert b["rows"][lead]["main"]
        boxes = [S.word_box(x) for x in q]
        assert all(p[3] <= n[1] for p, n in zip(boxes, boxes[1:]))


def test_words_the_brief_ties_are_not_cut_apart():
    ws = say("هذا كلام طويل وبعده تفاصيل أكثر وياكم اليوم")
    rows = [{"kind": "speaker", "i": 0, "j": 5, "a": 0, "b": 2.4}, {"kind": "speaker", "i": 5, "j": 8, "a": 2.4, "b": 4}]
    D._keep_together(rows, ws, {"keywords": ["تفاصيل|أكثر"]})
    assert rows[0]["j"] == rows[1]["i"] == 6 and rows[0]["b"] == rows[1]["a"] > 2.4


def test_the_word_that_flies_in_has_time_to_land():
    b = {"rows": [{"text": "ماك بوك برو وماك بوك", "times": [0.4, 0.6, 0.8, 1.1, 1.3], "main": False, "key": False}, {"text": "إير", "times": [1.5], "main": True, "key": True}]}
    D._early(b, 0.7)
    assert [r["text"] for r in b["rows"]] == ["ماك بوك", "برو وماك بوك إير"] and b["rows"][0]["main"]


def test_client_colours_carry_white_type():
    from mfs_qc.checks import _rgb, contrast
    for asked in (None, "#ffd400,#ffe9a0", "#7a1f5c", "#0e4a9e,#fe4b1b"):
        p = D.colours(ST, {"colors": asked})
        assert contrast(_rgb(p["main"]), _rgb("#ffffff")) >= 5 and contrast(_rgb(p["hot"]), _rgb("#ffffff")) >= 3.1
    with pytest.raises(StudioError):
        D.colours(ST, {"colors": "blue"})


def test_wrong_scene_settings_are_refused_in_words():
    assert S.problems(scene()) == []
    bad = S.problems(scene("party", words=[{"text": "a"}], colors={}, leave="fade", figure={"prop": "car"}))
    for part in ("party", "words.0", "hot", "fade", "figure"):
        assert any(part in m for m in bad), part
    assert S.problems(scene("dots")) and S.problems(scene("wall", items=[{}])) and S.problems(scene("reveal", box=None))
    assert S.assets(scene(figure={"asset": "p1"}, logo="logo", items=[{"asset": "p2"}])) == ["p2", "p1", "logo"]
    assert scenes.of(scene()) is S and scenes.of({"type": "text"}) is None


@pytest.mark.parametrize("size", SHAPES)
def test_type_has_its_own_place_beside_the_person_in_every_shape(size):
    P = S.stage(*size)
    for edges in ([False, False], [True, False], [False, True]):
        flip = P["wide"] and edges == [False, True]
        who = S.to_frame(S.person_box(scene(figure="person", ratio=0.9, edges=edges, flip=flip), size), size, 1.0)
        x, y, w, h = P["type"]
        b = S.to_frame([(-x if flip else x) - w / 2, y - h / 2, (-x if flip else x) + w / 2, y + h / 2], size, 1.0)
        assert b[0] >= 0 and b[1] >= 0 and b[2] <= size[0] and b[3] <= size[1]
        assert min(b[2], who[2]) - max(b[0], who[0]) <= 0.02 * size[0] or min(b[3], who[3]) - max(b[1], who[1]) <= 0.02 * size[1]
        if edges[0] and not P["wide"]:
            assert who[0] <= 0  # where the footage cut an arm, the cut lies outside the frame


def test_every_kind_of_scene_draws_and_only_the_words_change():
    photo = S._image(np.dstack([np.full((300, 400, 3), 0.6, np.float32), np.ones((300, 400), np.float32)]))
    for kind in S.KINDS:
        L = scene(kind, words=[line("كلمة", move="type" if kind == "end" else "rise", tone=D.TONE.get(kind, "main"))], items=[{"text": "16GB", "t": 0.2, "asset": "p"}], figure="person", brand="M-ONE")
        who = S.person(L, footage(), 0.25, (1080, 1920))
        full, clean = (S.frame(L, 1.6, (1080, 1920), 0.25, who, lambda n: photo, words=w) for w in (True, False))
        assert full.shape == (480, 270, 3) and full.dtype == np.uint8
        d = np.abs(full.astype(int) - clean).max(2)
        b = [int(v * 0.25) for v in S.to_frame(S.word_box(L["words"][0]), (1080, 1920))]
        assert d[b[1]:b[3], b[0]:b[2]].max() > 60, kind
        d[max(0, b[1] - 40):b[3] + 40] = 0
        assert d.max() < 25, kind


def test_type_behind_the_person_never_touches_them():
    """The person is a layer of their own: where the matte is solid, the picture is the same with and without the words."""
    L = scene("reveal", words=[line("خلف الشخص", y=0, size=260, behind=True, tone="white")])
    _, rgb, a = px = footage()
    who = S.person(L, px, 0.5, (1080, 1920))
    full, clean = (S.frame(L, 2.1, (1080, 1920), 0.5, who, None, words=w).astype(int) for w in (True, False))
    d = np.abs(full - clean).max(2)
    inside = cv2.erode(a, np.ones((9, 9))) > 0
    assert d[inside].max() == 0 and d[~(cv2.dilate(a, np.ones((9, 9))) > 0)].max() > 60


def test_scenes_open_like_doors_and_out_of_a_letter():
    before = np.zeros((480, 270, 3), np.float32)
    doors = S.frame(scene("word", enter="doors"), 0.1, (1080, 1920), 0.25, None, None, before=before)
    assert doors[240, 135].min() > 200 and doors[240, 4].max() < 40
    iris = S.frame(scene("word", enter="iris"), 0.0, (1080, 1920), 0.25, None, None)
    assert np.abs(iris[5, 5].astype(int) - [14, 74, 158]).max() < 8
    x, y = S.heart("سعر", F, 300)
    b = S.word_box(line("سعر", y=0, size=300))
    assert b[0] < x < b[2] and b[1] < y < b[3]


def test_ways_out_follow_each_other_with_variety():
    ls = [scene(k, id=k, start=i * 2.4, end=(i + 1) * 2.4, words=[line("كلمة", main=True)], leave=None) for i, k in enumerate(("reveal", "flat", "jump", "word", "turn", "arch", "ring", "scroll", "wall"))]
    D._transitions(ls, lambda *a: None)
    out = [x["leave"] for x in ls]
    assert not any(p == q == "whip" for p, q in zip(out, out[1:])) and {"whip", "dive", "zoom", "spin"} <= set(out)
    by = {x["id"]: x for x in ls}
    assert by["turn"]["enter"] == "iris" and by["ring"]["enter"] == "spin" and by["wall"]["enter"] == "doors"
    assert all(x["leave"] in S.LEAVE and x.get("enter", "cut") in S.ENTER for x in ls)


@pytest.mark.parametrize("size", SHAPES)
def test_the_end_card_fits_every_shape(size):
    cta = {"headline": "العرض لغاية الخميس", "button": "احجز الآن", "handle": "0770 000 0000|@account|بغداد، شارع الصناعة"}
    L = D.end_card(cta, {"brand": "اسم الشركة"}, ST["fonts"], PAL, S.stage(*size), 0, 3.1, True, [])
    assert L["logo"] == "logo" and [q["text"] for q in L["words"] if q.get("part") == "contact"] == cta["handle"].split("|")
    boxes = sorted((S.to_frame(S.word_box(q), size) for q in L["words"]), key=lambda b: b[1])
    assert all(b[0] >= 0 and b[1] >= 0 and b[2] <= size[0] and b[3] <= size[1] for b in boxes)
    assert all(p[3] <= q[1] + 2 for p, q in zip(boxes, boxes[1:]))


def test_the_menu_shows_a_moment_with_words():
    tl = {"duration_frames": 120, "canvas": {"fps": 30}, "layers": [scene(figure="person", words=[line("a", end=0.8), line("b", t=0.9), line("c", t=1.0)]), {**scene("word"), "id": "y", "start": 2.4, "end": 4.0}]}
    assert 1.2 < menu.best_moment(tl) < 2.3


@pytest.mark.slow
def test_layers_of_the_package_stack_to_the_film(tmp_path):
    from mfs_render import render as R
    p = e2e.fresh(tmp_path, style="brand_motion", headline="سر التسويق", max_duration=3, badge="خصم 50%", cta={"headline": "اسم", "button": "تواصل"})
    tl, _ = pipeline.edit(p)
    tl = copy.deepcopy(tl)
    tl["canvas"].update(w=360, h=640)  # a scene is laid out in its own units, so a small canvas is the same film
    T.Document(p).save(tl)
    r = R.Renderer(p, tl)
    r.prepare()
    e2e.keep_mattes(p)
    facts = R.export_package(p, tl)
    names = [c[0] for c in facts["layers"]]
    assert names[:2] == ["plate", "subject"]
    for x in r.scenes:
        n = facts["layers"][names.index(x["id"])]
        words = p.path("package", facts["layers"][names.index(f"{x['id']} words")][1])
        for t in (0.05, 0.55 * (x["end"] - x["start"]), x["end"] - x["start"] - 0.1):
            f = int((x["start"] + t) * 30)
            pic = e2e.rgba(p.path("package", n[1]), f - n[2], 360, 640)[..., :3]
            w = e2e.rgba(words, f - n[2], 360, 640)
            got = pic * (1 - w[..., 3:]) + w[..., :3] * w[..., 3:]
            assert cv2.PSNR((got * 255).astype(np.uint8), r.still(f)) > 30, (x["id"], t)
