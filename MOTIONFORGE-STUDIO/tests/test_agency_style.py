"""The style in which what is said walks through the room with the speaker."""
import numpy as np
import pytest

import e2e
from mfs_audio import synth
from mfs_comp import effects
from mfs_comp.stack import Canvas
from mfs_core import agency_director as A
from mfs_core import pipeline
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import agency
from mfs_timeline import timeline as T

W, H = 1080, 1920
FONTS = {"plain": "changa:800 / montserrat:700", "key": "changa:800 / montserrat:900", "script": "aref-ruqaa:700", "shock": "changa:800 / anton:400"}
BASE = {"start": 0.0, "end": 2.4, "x": 540, "y": 800, "colors": ["#c4120a"], "fonts": FONTS, "rtl": True}
ROW = {"text": "السعر", "voice": "key", "size": 190, "x": 0, "y": 0, "times": [0.1]}
LAYERS = {
    "lines": {"type": "ag_lines", "rows": [{"text": "هسه بأنسب", "voice": "plain", "size": 110, "x": 0, "y": -170, "times": [0.0, 0.2]}, ROW, {"text": "ويانا", "voice": "script", "size": 100, "x": 0, "y": 170, "times": [0.3]}]},
    "shock": {"type": "ag_lines", "rows": [{**ROW, "text": "SALE", "voice": "shock"}], "rotation": -6}, "box": {"type": "ag_box", "text": "السعر", "size": 200},
    "back": {"type": "ag_ring", "part": "back", "text": "بكل الموديلات وكل الألوان", "voices": ["plain", "key", "plain", "key"], "size": 100, "r": 330, "times": [0, 0.15, 0.3, 0.45]},
    "front": {"type": "ag_ring", "part": "front", "text": "بكل الموديلات وكل الألوان", "voices": ["plain", "key", "plain", "key"], "size": 120, "r": 420, "times": [0, 0.15, 0.3, 0.45]},
    "brush": {"type": "ag_brush", "r": 300, "w": 60, "from": 200, "sweep": -170}, "marks": {"type": "ag_marks", "size": 170, "side": 1}, "shards": {"type": "ag_shards", "row": {"text": "SALE", "voice": "shock", "size": 220}, "end": 0.6},
    "tiles": {"type": "ag_tiles", "tiles": [{"x": 300, "y": 400, "w": 360, "h": 260, "t": 0.1, "yaw": 12, "rot": -5, "track": [[0, 120, 160, 80], [2, 130, 160, 80]]}]},
    "neon": {"type": "ag_neon", "text": "M-ONE", "size": 240, "tall": 1.28},
    "tear": {"type": "ag_tear", "y": 960, "gap": 420, "crack": 0.3, "open": 0.6, "rows": [{**ROW, "x": 540, "y": 520}], "below": [{**ROW, "x": 540, "y": 1400, "times": [1.0]}], "band": {"text": "256GB", "voice": "shock", "size": 180, "x": 0, "y": 60}},
    "strip": {"type": "ag_strip", "rows": [{**ROW, "voice": "plain", "x": 540, "y": 250}], "strip": {"text": "تواصلوا", "x": 540, "y": 480, "size": 150, "t": 0.3, "rot": -2}, "tall": {"text": "ويانا", "x": 540, "y": 800, "size": 160, "t": 0.6, "rot": -3}},
    "sheets": {"type": "ag_sheets", "band": [620, 1280], "sheets": [{"x": 250, "y": 500, "w": 300, "t": 0.0, "rot": -12, "text": "السعر", "size": 60}, {"x": 540, "y": 1300, "w": 420, "t": 0.2, "rot": 6, "text": "السعر", "size": 90}]},
    "sign": {"type": "ag_sign", "text": "اسم المحل", "size": 170, "size2": 60, "lines": ["تواصل ويانا"]}}


def drawn(L, t):
    ctx = {"w": W, "h": H, "fps": 30, "asset": None, "footage": lambda: np.random.default_rng(1).integers(0, 255, (480, 270, 3), np.uint8)}
    px = Canvas(W // 4, H // 4, W).draw([{**BASE, "id": "x", **L}], t, ctx)
    return np.zeros((H // 4, W // 4, 4), np.uint8) if px is None else px.copy()


def test_every_kind_of_layer_is_tested_and_the_same_every_time():
    assert {L["type"] for L in LAYERS.values()} == set(agency.LAYERS)
    for L in LAYERS.values():
        assert np.array_equal(drawn(L, 0.5), drawn(L, 0.5))


@pytest.mark.parametrize("name", LAYERS)
def test_a_layer_comes_in_and_its_words_stand_where_the_checks_look(name):
    L = {**BASE, "id": "x", **LAYERS[name]}
    early, rest = drawn(L, 0.12), drawn(L, min(1.9, L["end"] - 0.35))
    assert (rest[..., 3].max() > 200 or name == "front") and np.abs(early.astype(int) - rest).max() > 60
    assert not set(agency.NEEDS[L["type"]]) - set(L)
    for text, box, a, b, tint, ground in agency.words(L, (W, H)):
        a0, b0, c0, d0 = (int(v / 4) for v in box)
        assert 0 <= a < b <= 2.4 and rest[max(0, b0):d0 + 1, max(0, a0):c0 + 1, 3].max() > 200, text
    if name in ("lines", "shock"):
        ys, xs = np.nonzero(rest[..., 3] > 235)
        boxes = np.array([q[1] for q in agency.words(L, (W, H))]) / 4
        turned = 12 if name == "shock" else 0
        assert xs.min() >= boxes[:, 0].min() - 5 - turned and xs.max() <= boxes[:, 2].max() + 7 + turned and ys.min() >= boxes[:, 1].min() - 5 - turned and ys.max() <= boxes[:, 3].max() + 7 + turned


def test_the_mark_in_front_of_a_word_gives_it_its_voice():
    assert [agency.voice_of(w) for w in ("كلمة", "*كلمة", "~كلمة", "!كلمة")] == [("كلمة", v) for v in ("plain", "key", "script", "shock")]
    assert A.bare(["هسه *بأنسب", "!سعر"]) == "هسه بأنسب سعر"


def test_a_word_no_red_can_be_read_on_gets_a_white_face():
    L = {**BASE, "id": "x", "type": "ag_lines", "rows": [ROW]}
    assert agency.words(L, (W, H))[0][4] != "#ffffff"
    pale = {**L, "rows": [{**ROW, "pale": True}]}
    assert agency.words(pale, (W, H))[0][4] == "#ffffff" and (drawn(pale, 1.5)[..., :3].min(-1) > 240).sum() > 500 > (drawn(L, 1.5)[..., :3].min(-1) > 240).sum()


def said(text, step=0.4):
    return [{"w": w, "s": round(i * step, 3), "e": round(i * step + 0.35, 3)} for i, w in enumerate(text.split())]


def test_the_brief_names_its_scenes_and_mistakes_are_explained():
    words = said("بعد كل الأحداث صارت نظرته لإيران مرتبطة بالسياسة")
    rows = A.scripted(words, {"scenes": [{"say": "بعد", "kind": "path", "text": "بعد كل *الأحداث"}, {"say": "صارت", "kind": "box", "word": "لإيران", "until": "بالسياسة"}]}, 5.0)
    assert [r["kind"] for r in rows] == ["path", "box"] and rows[0]["b"] == rows[1]["a"] and rows[1]["b"] == pytest.approx(2.76)
    for scene, why in (({"say": "كتاب", "rows": ["x"]}, "not said"), ({"say": "بعد", "kind": "cube"}, "Unknown kind"), ({"say": "بعد", "kind": "box"}, "needs 'word'"), ({"say": "بعد", "kind": "talk", "cut": "spin"}, "cut must be")):
        with pytest.raises(StudioError, match=why):
            A.scripted(words, {"scenes": [scene]}, 5.0)


def test_without_a_brief_the_strong_words_get_scenes_of_different_kinds():
    words = said("السر الأول هو المحتوى القوي للعلامة التجارية السر الثاني هو التصوير الاحترافي للمنتجات والسر الثالث هو الإعلان الممول")
    rows = A.choose(words, {}, styles()["agency"], 8.0)
    assert rows[0]["kind"] == "stack" and len({r["kind"] for r in rows}) >= 2 and {r["kind"] for r in rows} <= set(A.NEEDS)
    assert all(p["b"] <= q["a"] for p, q in zip(rows, rows[1:])) and all(r[A.NEEDS[r["kind"]]] for r in rows)


PIC = np.dstack([np.tile(np.linspace(0.1, 0.8, 270, dtype=np.float32), (480, 1))] * 3) * np.array([1, 0.9, 0.8], np.float32)


def test_the_person_is_one_flat_shape_then_light_and_the_room_stays():
    alpha = np.zeros((480, 270), np.float32)
    alpha[200:, 90:180] = 1
    fx = {"kind": "silhouette", "start": 1.0, "end": 1.2, "flat": 3, "color": "#c4120a"}
    flat = effects.apply(PIC, fx, 1.0001, 30, alpha=alpha)
    assert np.abs(flat[300:, 110:160] - flat[320, 130]).max() < 0.02 and flat[320, 130, 0] > 3 * flat[320, 130, 1]
    assert np.allclose(flat[:150] / PIC[:150], (flat / PIC)[0, 0], atol=0.02) and 0.7 < (flat / PIC)[0, 0, 0] <= 1  # the room only steps back a little
    assert effects.apply(PIC, fx, 1.11, 30, alpha=alpha)[300:, 110:160].mean() > 0.9
    assert np.allclose(effects.apply(PIC, fx, 1.3, 30, alpha=alpha), PIC)


def test_the_print_is_black_and_white_and_keeps_the_accent():
    pic = PIC.copy()
    pic[100:200, 60:160] = (0.77, 0.07, 0.04)
    out = effects.apply(pic, {"kind": "print", "start": 0.0, "end": 2.0, "keep": "#c4120a"}, 1.0, 30)
    assert np.abs(out[250:, :, 0] - out[250:, :, 2]).max() < 0.05 and (out[120:180, 80:140, 0] - out[120:180, 80:140, 2]).mean() > 0.4


@pytest.mark.parametrize("fx", [{"kind": "defocus", "start": 1.0, "at": 1.1, "end": 1.3}, {"kind": "swing", "start": 1.0, "end": 1.7, "angle": 8, "travel": 0.3}, {"kind": "card", "start": 1.0, "end": 2.0, "size": 0.74, "y": 0.56, "colors": ["#c4120a", "#17090a"]}])
def test_the_other_moves_change_the_picture_only_while_they_last(fx):
    mid = {"defocus": 1.1, "swing": 1.3, "card": 1.6}[fx["kind"]]
    pic = PIC * (0.4 + 0.6 * (np.indices((480, 270)).sum(0) // 6 % 2))[..., None].astype(np.float32)
    assert np.abs(effects.apply(pic, fx, mid, 30) - pic).max() > 0.05
    assert np.allclose(effects.apply(pic, fx, fx["end"] + 0.05, 30), pic)


def test_every_sound_has_its_event_inside_it():
    for f in synth.AGENCY:
        x = f()
        assert x.shape[1] == 2 and 0.6 < np.abs(x).max() <= 0.86 and synth.PEAK.get(f.__name__, 0) < len(x) / synth.SR


def test_a_word_flies_past_the_camera_and_out_of_the_picture():
    q = {**ROW, "y": 300, "drift": 0.05, "fly": [1.0, 1.5]}
    L = {"type": "ag_lines", "rows": [q], "eye": [540, 700]}
    size = [agency.flight(q, t) for t in (0.5, 1.0, 1.25, 1.45)]
    assert all(a[0] < b[0] for a, b in zip(size, size[1:])) and size[0][1] == 0 < size[-1][1]
    low = [np.nonzero(drawn(L, t)[..., 3] > 150)[0].mean() for t in (0.9, 1.25, 1.35)]
    assert low[0] < low[1] < low[2]  # away from where the camera looks
    assert drawn(L, 1.55)[..., 3].max() == 0
    assert agency.words({**BASE, **L}, (W, H))[0][3] < 1.2  # it is checked while it is read


def test_a_client_with_yellow_and_blue_gets_words_that_can_be_read():
    L = {"colors": ["#fdc50a", "#0b3a7a"]}
    assert agency.inks(L)[0] == agency.inks({**L, "dark": True})[0] == "#fdc50a"
    assert agency.paper(L) == agency.print_(L) == "#0b3a7a" and agency.inks({**L, "paper": True})[0] == "#fdc50a"
    assert agency.print_({"colors": ["#fdc50a"]}) != "#fdc50a"
    assert agency.paper(BASE) == agency.print_(BASE) == "#c4120a"
    tear = drawn({**LAYERS["tear"], **L}, 0.2)[20:60, 20:60, :3].reshape(-1, 3).mean(0)
    assert tear[2] > 1.6 * tear[0]  # the paper is blue


@pytest.mark.slow
def test_type_behind_never_meets_the_person_and_every_scene_is_drawn(tmp_path):
    scenes = [{"say": "السر الأول", "kind": "stack", "rows": ["السر", "*المحتوى"], "print": True}, {"say": "السر الثاني", "kind": "card", "rows": ["السر الثاني"], "tall": "التصوير"}]
    p = e2e.fresh(tmp_path, style="agency", scenes=scenes, cta={"headline": "اسم المحل", "button": "راسلنا"})
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    tl, _ = pipeline.edit(p)
    _, report = pipeline.preview(p)
    e2e.keep_mattes(p)
    assert {"ag_lines", "ag_strip", "ag_sign"} <= {x["type"] for x in tl["layers"]} and {"print", "card"} <= {x.get("kind") for x in tl["layers"]}
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    if any(x["type"] == "ag_lines" and x["id"] in T.behind(tl) for x in tl["layers"]):
        assert any(i["check"] == "text apart from person" and i["level"] == "pass" for i in report["items"])
