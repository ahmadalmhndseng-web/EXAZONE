"""Style 19, halftone: a speaker on a clean set, from a brief that names the scenes and from the words alone."""
import json

import cv2
import numpy as np
import pytest
import skia

import e2e
from mfs_core import pipeline
from mfs_core import halftone_director as D
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import halftone as H
from mfs_qc.checks import _rgb, contrast

ST = styles()["halftone"]
F = ST["fonts"]
PAL = D.colours(ST, {})
SIZE = (540, 960)


def film_layer(**kw):
    return {"kind": "film", "start": 0, "end": 4, "colors": PAL, "font": F["display"], "small": F["body"], "words": [], "pose": [[0, 0, 1, 0]], **kw}


def word(text, **kw): return {"text": text, "font": F["display"], "size": 200, "x": 0, "y": -300, "t": 0.2, **kw}


def ink_of(L, t):
    return np.abs(H.frame(L, t, SIZE, 0.5).astype(int) - H.frame({**L, "words": []}, t, SIZE, 0.5).astype(int)).max(2) > 30


def test_the_colour_that_can_be_read_is_used_for_type():
    a, b = D.colours(ST, {"colors": "#fdc50a,#0b3a7a"}), D.colours(ST, {"colors": "#0b3a7a,#fdc50a"})
    assert a == b and a["spark"] == "#fdc50a"
    for asked in ("#fdc50a,#0b3a7a", "#ff0000", "#ffee00", "#101010,#151515", "#8fd3ff", ""):
        c = D.colours(ST, {"colors": asked} if asked else {})
        assert contrast(_rgb(c["hot"]), _rgb(c["ground"])) >= 3.9 and contrast(_rgb(c["deep"]), _rgb(c["ground"])) > contrast(_rgb(c["hot"]), _rgb(c["ground"])), asked
    with pytest.raises(StudioError):
        D.colours(ST, {"colors": "red"})


@pytest.mark.parametrize("text,first", [("الموديلات", "right"), ("M-ONE", "left")])
def test_a_word_is_made_from_its_first_letter_on_and_then_stands_whole(text, first):
    L = film_layer(words=[word(text)])
    early, late = ink_of(L, 0.38), ink_of(L, 2.0)
    half = early.shape[1] // 2
    a, b = early[:, :half].sum(), early[:, half:].sum()
    assert (b > 2 * a) if first == "right" else (a > 2 * b)
    assert late.sum() > 1.5 * early.sum() and not ink_of(L, 0.1).any()


def test_a_word_goes_and_a_price_runs_up_to_its_amount():
    L = film_layer(words=[word("سعر", end=1.0)])
    assert ink_of(L, 0.95).any() and not ink_of(L, 1.0 + H.GONE + 0.04).any()
    q = {"text": "7,000 AED", "t": 1.0, "count": [840, 7000], "digits": "7,000", "run": 0.8}
    seen = [int(H.number(q, t).split()[0].replace(",", "")) for t in np.linspace(1, 2, 20)]
    assert seen == sorted(seen) and seen[0] == 840 and H.number(q, 1.9) == "7,000 AED"


def person(L):
    """A cut-out: a grey head and body."""
    rgb, a = np.full((400, 300, 3), 120, np.uint8), np.zeros((400, 300), np.uint8)
    cv2.circle(a, (150, 90), 60, 255, -1)
    cv2.rectangle(a, (40, 170), (260, 400), 255, -1)
    return H.person(L, ("s1", rgb, a), 0.5, SIZE)


def test_a_negative_turns_the_whole_picture_and_only_for_a_moment():
    L = film_layer(who={"rect": {"s1": [-450, -100, 450, 1100]}, "full": False}, box={"s1": [0, 0, 1, 1]}, words=[word("سعر", t=-1)])
    who = person(L)
    plain, neg = H.frame(L, 0.01, SIZE, 0.5, who), H.frame({**L, "flashes": [0.0]}, 0.01, SIZE, 0.5, who)
    assert plain[:40].mean() > 200 and neg[:40].mean() < 40
    y, x = 420, 135  # the middle of the body
    assert np.abs(255 - plain[y, x].astype(int) - neg[y, x]).max() < 45
    assert np.array_equal(H.frame({**L, "flashes": [0.0]}, 0.5, SIZE, 0.5, who), H.frame(L, 0.5, SIZE, 0.5, who))


def test_someone_who_comes_in_is_larger_first_and_the_cut_of_the_footage_stays_outside():
    L = film_layer(who={"rect": {"s1": [-450, -100, 450, 975]}, "full": False}, box={"s1": [0, 0, 1, 1]}, swaps=[1.0], pose=[[0, 0, 1, 0], [2, 300, 0.7, 0.4]])
    a, b, c = (H.person_at(L, SIZE, t, "s1") for t in (0.9, 1.0, 2.6))
    assert b[2] - b[0] > 1.3 * (a[2] - a[0]) and c[2] - c[0] < 0.75 * (a[2] - a[0])
    assert all(q[3] >= H.stage(*SIZE)["hh"] for q in (a, b, c)) and (c[0] + c[2]) / 2 == pytest.approx(300, abs=1)
    assert H.person_at({**L, "show": [[0, 1.5]]}, SIZE, 2.0, "s1") is None


def test_an_arm_cut_off_by_the_edge_gets_a_round_end_and_the_rest_stays():
    a = np.zeros((1000, 560), np.uint8)
    cv2.ellipse(a, (300, 300), (110, 150), 0, 0, 360, 255, -1)
    cv2.ellipse(a, (280, 700), (330, 330), 0, 0, 360, 255, -1)  # wider than the picture: cut on both sides
    b = H._round_off(a)
    assert a[700, 0] and b[700, 2] > 0.9 and b[np.where(a[:, 0])[0][3], 0] < 0.5  # full in the middle of the cut, round at its ends
    assert np.array_equal(b[:460] > 0.5, a[:460] > 127) and ((a > 127) & (b < 0.5)).sum() < 0.02 * (a > 127).sum()
    whole = np.zeros((1000, 560), np.uint8)
    cv2.circle(whole, (280, 400), 200, 255, -1)
    assert ((H._round_off(whole) > 0.5) != (whole > 127)).sum() <= 12  # a curve is no cut


def test_someone_cut_off_at_the_waist_stands_behind_a_desk():
    who = {"rect": {"s1": [-337, -342, 405, 331]}, "full": False}
    L = film_layer(who={**who, "desk": {"w": 770, "h": 380, "x": 9}}, box={"s1": [0, 0, 1, 1]})
    img, bare = H.frame(L, 1.0, SIZE, 0.5, person(L)), H.frame({**L, "who": who}, 1.0, SIZE, 0.5, person({**L, "who": who}))
    y, x = 240 + 520 // 4, 135
    assert np.abs(img[y, x].astype(int) - bare[y, x]).max() > 20
    assert img[240 + 900 // 4, x].mean() > 200  # the floor is seen under the desk


def test_type_stands_clear_of_the_outline_and_inside_the_picture():
    S = H.stage(1080, 1920)
    low = lambda x0, x1: -150 if x0 < 260 and x1 > -260 else 500
    rows = [{"text": "هسه بأنسب", "main": False, "times": [0, 0.2]}, {"text": "الموديلات", "main": True, "times": [0.5]}, {"text": "عدنا", "main": False, "times": [0.9]}]
    out = D.compose(rows, low, F, S, True)
    for q in out:
        x0, y0, x1, y1 = H.word_box(q)
        assert -S["hw"] < x0 and x1 < S["hw"] and y0 > -S["hh"] and y1 < low(x0, x1), q["text"]
    assert max(out, key=lambda q: q["size"])["text"] == "الموديلات"
    lower = D.compose(rows[:2], low, F, S, False)[-1]
    assert H.word_box(lower)[3] > -150  # "overlap" lets the head cover a little


BRIEF = {"style": "halftone", "aspect": "9:16", "brand": "M-ONE", "colors": "#fdc50a,#0b3a7a", "pauses": "keep",
         "cta": {"headline": "M-ONE", "note": "لمدة شهر", "items": ["تصميم", "تصوير", "إدارة الصفحات"], "price": "7000 AED", "button": "تواصلوا ويانا", "handle": "بغداد"}}


@pytest.fixture()
def film(tmp_path):
    p = e2e.fresh(tmp_path)
    for n, c in (("photo1", (40, 90, 200)), ("logo", (20, 20, 20))):
        cv2.imwrite(str(tmp_path / f"{n}.png"), np.full((300, 240, 3), c, np.uint8))
        p.add_asset(n, tmp_path / f"{n}.png")
    p.data["brief"] = json.loads(json.dumps(BRIEF))
    p.data["settings"] = {"render": {"workers": 2, "preview_height": 640}}
    p.save()
    yield p
    e2e.keep_mattes(p)


def scenes(*kinds):
    ws, out = [w.strip("،.") for w in e2e.TEXT.split()], []
    for i, k in enumerate(kinds):
        mine = ws[i * len(ws) // len(kinds):(i + 1) * len(ws) // len(kinds)]
        q = {"say": mine[0], "kind": k, "lines": [mine[0], "*" + max(mine[1:] or mine, key=len)], "enter": D.ENTER[i % 5]}
        q.update({"list": {"items": ["256GB", "1TB"], "lines": [mine[0]]}, "cards": {"items": [{"asset": "photo1"}, {"body": "#d9dce1", "screen": ["#2a5bd7", "#8fb6ff"]}]}, "side": {"items": [{"asset": "photo1", "say": mine[-1]}, {"asset": "photo1"}]},
                  "phone": {"type": "M-ONE", "row": ["M-ONE", "بغداد"], "pin": mine[-1], "sign": "phone"}, "name": {"text": "M-ONE", "lines": [mine[0]]}, "word": {"icon": "chat"}}[k])
        out.append(q)
    return out


def touching(r, tl, f):
    """Pixels where type and the person fall on each other in one frame."""
    got, real = {}, H.frame

    def spy(L, t, size, unit=1.0, who=None, image=None, words=True, before=None, seed=0):
        got.update(L=L, t=t, size=size, unit=unit, who=who, image=image)
        return real(L, t, size, unit, who, image, words, before, seed)
    H.frame = spy
    try:
        r.still(f)
    finally:
        H.frame = real
    if not got or not got["who"]:
        return 0
    L, a = {k: v for k, v in got["L"].items() if k != "flashes"}, (got["t"], got["size"], got["unit"], None, got["image"])
    d = np.abs(real(L, *a).astype(int) - real({**L, "words": []}, *a).astype(int)).max(2) > 40
    s, S = skia.Surface(d.shape[1], d.shape[0]), H.stage(*got["size"])
    c = s.getCanvas()
    c.translate(d.shape[1] / 2, d.shape[0] / 2)
    c.scale(S["zoom"] * got["unit"], S["zoom"] * got["unit"])
    H._figure(c, L, got["t"], S, got["who"])
    return int((d & (s.toarray()[..., 3] > 150)).sum())


@pytest.mark.slow
def test_a_film_from_the_words_alone_passes_and_type_never_touches_the_speaker(film):
    from mfs_render.render import Renderer
    tl, _ = pipeline.edit(film)
    L, end = [x for x in tl["layers"] if x["type"] == "halftone"]
    assert [x["isolation"] for x in tl["layers"] if x["type"] == "subject"] == ["fine"]
    assert (L["kind"], end["kind"]) == ("film", "end") and L["end"] == end["start"] and L["who"]
    said, shown = set(e2e.TEXT.replace("،", " ").replace(".", " ").split()), " ".join(q["text"] for q in L["words"]).split()
    assert len(said & set(shown)) >= 0.8 * len(said)
    assert min(q["t"] + 0.4 for q in L["words"]) <= 0  # the first picture has words
    r = Renderer(film, tl, 180)
    assert max(touching(r, tl, f) for f in range(0, int(L["end"] * film.fps), 7)) <= 3
    _, report = pipeline.preview(film)
    assert report["ok"], [i for i in report["items"] if i["level"] == "fail"]
    assert not [i for i in report["items"] if i["level"] == "warn" and i["check"] in ("contrast", "text in frame", "face covered")], report["items"]


@pytest.mark.slow
@pytest.mark.parametrize("aspect", ["9:16", "1:1", "16:9"])
@pytest.mark.parametrize("kinds", [("word", "cards", "list"), ("name", "side", "phone")])
def test_every_kind_draws_in_every_shape(film, aspect, kinds):
    from mfs_render.render import Renderer
    film.data["brief"].update(aspect=aspect, scenes=scenes(*kinds))
    film.save()
    tl, _ = pipeline.edit(film)
    L, end = [x for x in tl["layers"] if x["type"] == "halftone"]
    r = Renderer(film, tl, 270)
    for t in np.linspace(0.3, end["end"] - 0.1, 12):
        assert r.still(int(t * film.fps)).std() > 4, t
    size = (tl["canvas"]["w"], tl["canvas"]["h"])
    for x in (L, end):
        for q in x["words"]:
            b = H.to_frame(H.word_box(q), size, 1.0)
            assert b[0] > -2 and b[1] > -2 and b[2] < size[0] + 2 and b[3] < size[1] + 2, (q["text"], b)


@pytest.mark.slow
def test_a_wrong_brief_is_explained(film):
    for wrong, said in (([{}, {"say": "سيارة"}], "not said"), ([{"kind": "rocket"}], "Unknown kind"), ([{"kind": "list"}], "needs 'items'"), ([{"enter": "boom"}], "enter must be"), ([{"kind": "cards", "items": [{"asset": "photo9"}]}], "photo9")):
        film.data["brief"]["scenes"] = wrong
        film.save()
        with pytest.raises(StudioError, match=said):
            pipeline.edit(film)
