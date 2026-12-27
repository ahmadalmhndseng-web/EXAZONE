"""The style whose type stands in the room with the speaker."""
import numpy as np
import pytest

import e2e
from mfs_audio import synth
from mfs_comp import effects, placement
from mfs_comp.stack import Canvas
from mfs_core import pipeline
from mfs_core import space_director as S
from mfs_core.director import cut, styles
from mfs_core.errors import StudioError
from mfs_footage import speech
from mfs_motion import space
from mfs_timeline import timeline as T
from mfs_type.layout import layout

W, H, C = 1080, 1920, ["#ffc31f", "#f28a12"]
BASE = {"start": 0.0, "end": 2.0, "x": 540, "y": 700, "colors": C, "font": "cairo:900", "size": 150}
LAYERS = {
    "box": {"type": "space_big", "text": "إيران", "enter": "box", "sweeps": [0.4]}, "turn": {"type": "space_big", "text": "جسورات", "enter": "turn"},
    "chain": {"type": "space_big", "text": "تاريخ بلد", "enter": "chain"}, "letters": {"type": "space_big", "text": "أحلامهم", "enter": "letters"}, "slide": {"type": "space_big", "text": "SALE", "enter": "slide", "rtl": False},
    "blocks": {"type": "space_blocks", "text": "بس شقد نعرف", "size": 80, "times": [0, 0.2, 0.4]}, "arc": {"type": "space_arc", "text": "منو وصل للحكم", "size": 90, "r": 420, "times": [0, 0.2, 0.4], "line": C[0]},
    "low": {"type": "space_arc", "text": "منو وصل للحكم", "size": 90, "r": 420, "low": True, "times": [0, 0.2, 0.4]},
    "pile": {"type": "space_pile", "rows": [{"text": "بعد كل", "size": 100, "y": -90, "t": 0}, {"text": "الأحداث", "size": 170, "y": 90, "t": 0.3, "tint": C[0]}]},
    "star": {"type": "space_star", "text": "اقرأ", "r": 130, "size": 90, "dx": 200, "dy": 60, "roll": 0.7}, "stroke": {"type": "space_stroke", "points": [[300, 0], [0, 20], [-300, 0]], "color": C[0], "w": 12},
    "beam": {"type": "space_beam", "x": 950, "text": "تاريخ إيران", "size": 60, "angle": 172, "spread": 8, "length": 900, "dot": 36, "times": [0.2, 0.5]},
    "wall": {"type": "space_wall", "size": 60, "w": 300, "h": 240, "cards": [{"text": "شنو", "x": 170, "y": 0, "open": 0.4}, {"text": "شلون", "x": -170, "y": 0, "open": 0.8}]},
    "sign": {"type": "space_sign", "text": "اسم المحل", "font2": "cairo:700", "size2": 60, "lines": ["تواصل ويانا"]}}


def drawn(L, t):
    px = Canvas(W // 4, H // 4, W).draw([{**BASE, "id": "x", **L}], t, {"w": W, "h": H, "fps": 30, "asset": None})
    return np.zeros((H // 4, W // 4, 4), np.uint8) if px is None else px.copy()


@pytest.mark.parametrize("name", LAYERS)
def test_a_layer_moves_in_stands_where_it_says_and_leaves(name):
    L = {**BASE, "id": "x", **LAYERS[name]}
    early, rest, later = drawn(L, 0.12), drawn(L, 1.55), drawn(L, 1.62)
    assert rest[..., 3].max() > 200 and np.abs(early.astype(int) - rest).max() > 60
    if name not in ("beam",):  # its dots keep breathing
        assert np.abs(rest.astype(int) - later).mean() < 1.5
    assert not set(space.NEEDS[L["type"]]) - set(L)
    for text, box, a, b, tint in space.words(L, (W, H)):
        a0, b0, c0, d0 = (int(v / 4) for v in box)
        assert 0 <= a < b <= 2.0 and rest[max(0, b0):d0 + 1, max(0, a0):c0 + 1, 3].max() > 200, text
    if name != "sign":
        assert drawn(L, 1.999)[..., 3].mean() < 0.5 * rest[..., 3].mean() + 1


def test_words_of_a_layer_lie_inside_the_box_that_the_checks_use():
    for name in ("turn", "blocks", "arc", "low", "pile"):
        L = {**BASE, "id": "x", **LAYERS[name], "line": None}
        ys, xs = np.nonzero(drawn(L, 1.5)[..., 3] > 210)
        boxes = np.array([q[1] for q in space.words(L, (W, H))]) / 4
        assert xs.min() >= boxes[:, 0].min() - 3 and xs.max() <= boxes[:, 2].max() + 5 and ys.min() >= boxes[:, 1].min() - 3 and ys.max() <= boxes[:, 3].max() + 5, name


def test_an_arabic_word_comes_apart_only_where_its_letters_do_not_join():
    parts = lambda t: len(layout(t, "cairo:900", 100, letters="parts").units)
    assert [parts(t) for t in ("محل", "إيران", "الناس", "جسورات", "مُدَرِّس")] == [1, 4, 3, 4, 3]
    whole, split = layout("جسورات طهران", "cairo:900", 100), layout("جسورات طهران", "cairo:900", 100, letters="parts")
    assert whole.bounds == pytest.approx(split.bounds, abs=0.5)
    xs = [u.x for u in split.units if u.word == 0]
    assert xs == sorted(xs, reverse=True)  # they come in the order they are read


def said(text, step=0.4):
    return [{"w": w, "s": round(i * step, 3), "e": round(i * step + 0.35, 3)} for i, w in enumerate(text.split())]


def test_words_are_found_as_they_are_said():
    words = said("صارت نظرته لإيران ولشعبها مرتبطة بالسياسة وبقصص الناس راح تعرف شنو صار بأحلامهم من وصل للحكم")
    assert S.find(words, "إيران") == 2 and S.find(words, "قصص الناس") == 6 and S.find(words, "غير موجودة") is None
    assert S.times("شنو صار", words, 2.4, 7) == [4.0, 4.4]
    assert S.times("بأحلامهم؟", words, 2.4, 7) == [4.8]  # also when it is far from where the scene opens
    t = S.times("شنو يعني صار", words, 2.4, 7)  # a word that is not said comes in between
    assert t[0] < t[1] < t[2]


def test_the_brief_names_its_scenes_and_mistakes_are_explained():
    words = said("بعد كل الأحداث صارت نظرته لإيران مرتبطة بالسياسة")
    rows = S.scripted(words, {"scenes": [{"say": "بعد", "kind": "pile", "rows": ["بعد كل", "*الأحداث"]}, {"say": "صارت", "word": "لإيران", "until": "بالسياسة"}]}, 5.0)
    assert [r["kind"] for r in rows] == ["pile", "big"] and rows[0]["b"] == rows[1]["a"] and rows[1]["b"] == pytest.approx(2.76)
    for scene, why in (({"say": "كتاب", "word": "x"}, "not said"), ({"say": "بعد", "kind": "cube"}, "Unknown kind"), ({"say": "بعد", "kind": "wall"}, "needs 'cards'")):
        with pytest.raises(StudioError, match=why):
            S.scripted(words, {"scenes": [scene]}, 5.0)


def test_without_a_brief_the_strong_words_are_chosen():
    words = said("السر الأول هو المحتوى القوي للعلامة التجارية السر الثاني هو التصوير الاحترافي للمنتجات")
    rows = S.choose(words, {}, styles()["space"], 7.0)
    assert rows[0]["kind"] == "pile" and any(r["kind"] == "big" for r in rows)
    assert all(p["b"] <= q["a"] for p, q in zip(rows, rows[1:]))


def test_only_the_wanted_parts_of_the_footage_are_used():
    a = {"id": "s1", "info": {"width": 1080, "height": 1920, "duration": 12.0, "frames": 360}, "faces": [], "scan": {}, "speech": {"words": said("كلام " * 25), "vad": [[0.0, 10.4]]}}
    segs = cut([a], styles()["space"], {"parts": [[1, 3], [6, 8]]}, (1080, 1920), 30, None)
    assert all(29 <= s["in"] and s["out"] <= 91 or 179 <= s["in"] and s["out"] <= 241 for s in segs)
    assert sum(T.length(s) for s in segs) == pytest.approx(120, abs=6)


def test_long_speech_without_a_pause_is_split_at_its_quietest_moment():
    sr = 16000
    audio = np.random.default_rng(1).normal(size=60 * sr).astype(np.float32) * 0.2
    audio[int(20.0 * sr):int(20.3 * sr)] *= 0.01
    parts = speech._split(audio, [(0.0, 60.0)])
    assert parts[0][0] == 0.0 and parts[-1][1] == 60.0 and all(b - a <= 26.01 for a, b in parts)
    assert 20.0 <= parts[0][1] <= 20.3 and all(p[1] == q[0] for p, q in zip(parts, parts[1:]))


def test_the_white_cut_breaks_the_picture_and_ends():
    pic = np.tile(np.linspace(0, 0.6, 270, dtype=np.float32)[None, :, None], (480, 1, 3))
    fx = {"kind": "glitch", "start": 1.0, "at": 1.1, "end": 1.23}
    assert effects.apply(pic, fx, 1.099, 30).mean() > 0.8 and np.abs(effects.apply(pic, fx, 1.17, 30) - pic).max() > 0.1
    assert np.allclose(effects.apply(pic, fx, 1.3, 30), pic)
    clear = np.zeros((480, 270, 4), np.float32)
    assert not effects.apply(clear, fx, 1.09, 30).any()  # a layer exported on its own stays empty where it is empty


def test_every_sound_has_its_event_inside_it():
    for f in synth.SPACE:
        x = f()
        assert x.shape[1] == 2 and 0.6 < np.abs(x).max() <= 0.85 and synth.PEAK.get(f.__name__, 0) < len(x) / synth.SR


@pytest.mark.slow
def test_type_behind_never_meets_the_person_and_every_scene_is_drawn(tmp_path):
    scenes = [{"say": "السر الأول", "kind": "big", "lead": "السر", "word": "المحتوى", "enter": "box", "follow": "القوي"},
              {"say": "السر الثاني", "kind": "wall", "cards": [{"say": "الثاني", "text": "السر"}, {"say": "التصوير", "text": "التصوير"}]}]
    p = e2e.fresh(tmp_path, style="space", behind="clear", scenes=scenes, cta={"headline": "اسم المحل", "button": "راسلنا"})
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    tl, _ = pipeline.edit(p)
    _, report = pipeline.preview(p)
    e2e.keep_mattes(p)
    kinds = {x["type"] for x in tl["layers"]}
    assert {"space_wall", "space_sign", "space_big"} <= kinds and report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    hero = next(x for x in tl["layers"] if x["type"] == "space_big")
    if hero["id"] in T.behind(tl):
        assert any(i["check"] == "text apart from person" and i["level"] == "pass" for i in report["items"])


def test_every_kind_of_layer_is_tested_and_the_same_every_time():
    assert {L["type"] for L in LAYERS.values()} == set(space.LAYERS)
    for L in LAYERS.values():
        assert np.array_equal(drawn(L, 1.0), drawn(L, 1.0))


def test_the_light_leaves_the_speaker_as_filmed_and_makes_no_edge():
    from mfs_comp.stack import compose, lit
    r = np.random.default_rng(1)
    plate = r.random((480, 270, 3)).astype(np.float32)
    alpha = np.zeros((480, 270), np.float32)
    alpha[180:, 80:190] = 1
    fx = {"darken": 0.7, "blur": 8, "light_x": 540, "light_y": 1050, "light_r": 600}
    out = compose(plate, alpha, None, None, {"background_fx": fx}, {}, 0.25)
    assert np.allclose(out[230:300, 110:160], plate[230:300, 110:160], atol=1e-3)  # the face
    assert out[:40].mean() < 0.4 * plate[:40].mean()
    even = lit(np.ones((480, 270, 3), np.float32), alpha, fx, 0.25)[..., 0]
    assert max(np.abs(np.diff(even, axis=0)).max(), np.abs(np.diff(even, axis=1)).max()) < 0.03  # nothing shows where the person ends
    assert lit(plate, alpha, {**fx, "darken": 0, "blur": 0}, 0.25) is plate


def test_a_burned_in_title_comes_off_and_the_shelf_is_back():
    import cv2
    from mfs_roto import clean
    room = np.zeros((300, 400, 3), np.uint8)
    for x in range(0, 400, 20):  # books standing on a shelf
        room[:150, x:x + 20] = np.random.default_rng(x).integers(70, 200, 3)
    room[150:] = (190, 150, 90)
    film = room.copy()
    ink = cv2.putText(np.zeros((300, 400), np.uint8), "TITLE", (90, 146), cv2.FONT_HERSHEY_SIMPLEX, 1.6, 255, 2)
    film[cv2.dilate(ink, np.ones((7, 7), np.uint8)) > 100] = 0  # white with a black outline, as the apps write it
    film[ink > 100] = 255
    box = [70, 90, 330, 170]
    patch = clean.restore([film] * 5, box, [[70, 150], [330, 150]])
    out = clean.put((film * 0.9).astype(np.uint8), patch, box)
    miss = np.abs(out.astype(int) - room * 0.9).max(-1)
    assert np.abs(film.astype(int) - room).max(-1).max() > 120 and np.percentile(miss[90:170, 70:330], 97) < 45 and miss[:, :60].max() < 2
    person = np.zeros((300, 400), np.float32)
    person[:, 200:] = 1
    assert np.array_equal(clean.put(film, patch, box, person)[:, 205:], film[:, 205:])
