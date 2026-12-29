"""Style 22, magazine: pages that slide by, words that become sharp, solid things that do their act on the word."""
import numpy as np
import pytest
import skia

import media as M
from mfs_audio import synth
from mfs_core import magazine_director as D
from mfs_core import pipeline
from mfs_core.director import styles
from mfs_core.errors import StudioError
from mfs_motion import magazine as S
from mfs_motion import props3d, scenes
from mfs_project.project import Project
from mfs_qc.checks import _rgb, contrast

ST, SIZE, U = styles()["magazine"], (1080, 1920), 0.15
F, PAL = ST["fonts"], D.colours(ST, {})
SHAPES = ((1080, 1920), (1080, 1350), (1080, 1080), (1920, 1080))


def film(pages, words=(), end=None, **kw):
    return {"id": "film", "type": "magazine", "kind": "film", "start": 0.0, "end": end or pages[-1]["t"] + 3.0, "font": F["display"], "small": F["body"], "colors": PAL, "rtl": True, "pages": list(pages), "words": list(words), **kw}


def page(t=0, ground="paper", show="none", **kw): return {"t": t, "ground": ground, "show": show, **kw}
def word(text, t=0.2, page=0, **kw): return {"text": text, "font": F["display"], "size": 200, "x": 0, "y": -500, "t": t, "page": page, "tone": "big", **kw}


def spoken(text, t=.3):
    """Words half a second apart; | is a pause."""
    out = []
    for w in text.split():
        if w == "|":
            t += 1.2
        else:
            out.append({"w": w, "s": round(t, 2), "e": round(t + .4, 2)})
            t += .5
    return out


def test_registered_and_valid():
    L = film([page(show="picture", asset="a"), page(2, "night", "podium", items=[{"thing": "mic", "t": 2.4}, {"asset": "b", "t": 2.6}]), page(4, "main", "end", mark={"asset": "logo"})])
    assert scenes.of(L) is S and S.problems(L) == [] and sorted(S.assets(L)) == ["a", "b", "logo"]


def test_problems_in_words():
    say = lambda pages, words=(), **kw: " ".join(S.problems(film(pages, words, **kw)))
    assert "unknown show 'moon'" in say([page(show="moon")]) and "unknown ground" in say([page(ground="blue")]) and "unknown move" in say([page(), page(1, "night", move="up left")])
    assert "not in order" in say([page(), page(.1, "night")]) and "needs an asset" in say([page(show="picture")]) and "needs a t, and a thing" in say([page(show="podium", items=[{"thing": "moon", "t": 1}])])
    assert "no page 3" in say([page()], [word("x", page=3)]) and "has no 'hot'" in say([page()], colors={k: v for k, v in PAL.items() if k != "hot"}) and "(view)" in say([page(show="player")])
    assert "(box)" in say([page(show="person")], who={"rect": {}})


def test_type_can_be_read_on_every_page_whatever_the_brand():
    for asked in ("#c8102e", "#ffd400", "#0b5cff", "#111111", "#8fd3ff,#0a2a66", "#ffffff"):
        c = D.colours(ST, {"colors": asked})
        read = lambda a, b: contrast(_rgb(c[a]), _rgb(c[b]))
        assert read("hot", "paper") >= 3.5 and read("on", "main") >= 3 and read("spark", "night") >= 4.5 and read("ink", "paper") > 7, asked
    with pytest.raises(StudioError, match="not a colour"):
        D.colours(ST, {"colors": "red"})


@pytest.mark.parametrize("name", sorted(set(props3d.THINGS) - {"pillars"}))
def test_every_thing_is_drawn_whole_and_moves(name):
    rock = props3d.THINGS[name][2][0]
    for yaw in (-rock, .6 * rock):
        im = props3d.draw(name, 160, "#c8102e", yaw, k=1.0)
        a = im[..., 3] > 60
        edge = [a[:, 0], a[:, -1], *([] if name in ("tag", "hook") else [a[0]]), *([] if name == "mic" else [a[-1]])]  # threads and the mic's stand go on
        assert im.shape == (160, 160, 4) and .04 < a.mean() < .8 and not any(e.any() for e in edge)
    L = film([page(ground="night", show=name, cue=.9)])
    x, y = (S.frame(L, t, SIZE, U).astype(int) for t in (.6, 1.12))
    assert x.shape == (288, 162, 3) and np.abs(x - y).mean() > .15


def test_the_camera_slides_over_both_pages_in_the_way_it_is_told():
    red = lambda px: (px[..., 0] > 150) & (px[..., 2] < 90)
    for way in S.MOVES:
        L = film([page(), page(2, "main", move=way)])
        m = red(S.frame(L, 2 + S.SLIDE * 6 / 13, SIZE, U).astype(int))
        h, w = m.shape
        new = {"left": m[:, :w // 5], "right": m[:, -w // 5:], "up": m[:h // 5], "down": m[-h // 5:]}[way]
        old = {"left": m[:, -w // 5:], "right": m[:, :w // 5], "up": m[-h // 5:], "down": m[:h // 5]}[way]
        assert new.mean() > .9 and old.mean() < .1, way
        assert not red(S.frame(L, 1.9, SIZE, U).astype(int)).any() and red(S.frame(L, 2.6, SIZE, U).astype(int)).mean() > .95


def test_a_word_becomes_sharp_and_then_stands():
    L = film([page()], [word("كلمة", 1.0)])
    clean = S.frame(L, 2, SIZE, .25, words=False).astype(int)
    seen = lambda t: np.abs(S.frame(L, t, SIZE, .25).astype(int) - clean).max(2)
    box = [round(v * .25) for v in S.on_screen(L, L["words"][0], SIZE)[0]]
    cut = lambda m: m[box[1]:box[3], box[0]:box[2]]
    assert seen(.95).max() < 12 and cut(seen(1.08)).max() < cut(seen(2)).max() and (cut(seen(2)) > 90).mean() > .25
    outside = seen(2).copy()
    outside[box[1] - 2:box[3] + 2, box[0] - 2:box[2] + 2] = 0
    assert outside.max() < 25


def test_two_pages_keep_their_words_apart():
    L = film([page(), page(2, "night")], [word("اول"), word("ثاني", 2.3, 1)])
    a, b = (S.on_screen(L, q, SIZE) for q in L["words"])
    assert abs(a[1][0] - b[1][0]) > 9e4 and S.at_rest(L, L["words"][0]) < 2 and S.at_rest(L, L["words"][1]) >= 2 + S.SLIDE


def footage(show, **kw):
    """Somebody before a green wall: a grey head and body."""
    import cv2
    rgb, a = np.full((400, 300, 3), (40, 160, 60), np.uint8), np.zeros((400, 300), np.uint8)
    cv2.circle(a, (150, 110), 55, 255, -1)
    cv2.rectangle(a, (50, 175), (250, 400), 255, -1)
    rgb[a > 0] = (170, 120, 100)
    L = film([page(show=show, circle=True, **kw)], who={"rect": {"s1": [-500, -100, 500, 960]}, "face": {"s1": [0, 0]}, "fine": True}, box={"s1": [0, .1, 1, 1]}, view={"s1": [0, .1, 1, .85]}, tone=[.05, .9])
    return lambda t: S.frame(L, t, SIZE, .2, S.person(L, ("s1", rgb, a), .2, SIZE)).astype(int)


def test_the_speaker_loses_colour_and_background_before_the_circle():
    px = footage("person")(1.5)
    green = (px[..., 1] > px[..., 0] + 40)
    body = px[250:300, 90:126]
    assert not green.any() and np.ptp(body, 2).max() < 25 and ((px[..., 0] > 150) & (px[..., 2] < 90)).mean() > .05


def test_the_player_goes_off_at_its_word_and_the_frame_is_crossed_out():
    f = footage("player", cue=1.5)
    green = lambda px: ((px[..., 1] > px[..., 0] + 40) & (px[..., 1] > px[..., 2] + 40)).mean()
    assert green(f(1.4)) > .06 > 20 * green(f(1.9)) and np.abs(f(1.9) - f(2.3)).mean() < 1.5
    g = footage("frame", cue=1.0, strike=1.6)
    red = lambda px: ((px[..., 0] > 150) & (px[..., 2] < 90)).mean()
    assert green(g(.9)) > .05 and green(g(2.4)) < .01 and red(g(1.5)) < .002 < red(g(2.4))


def test_things_stand_on_the_pillars_in_reading_order():
    assert [S.slot(i, 3, True) for i in range(3)] == [2, 1, 0] and [S.slot(i, 3, False) for i in range(3)] == [0, 1, 2] and S.slot(0, 1, True) == 1
    two = [{"thing": "clapper", "t": .8}, {"thing": "mic", "t": 1.6}, {"thing": "bulb", "t": 2.2}]
    seen = [S.frame(film([page(show="podium", items=[*two[:n], *({**q, "t": 9} for q in two[n:])])], end=5), 3.5, SIZE, U).astype(int) for n in range(4)]
    third = [np.argmax([np.abs(a - b)[:, i:i + 54].mean() for i in (0, 54, 108)]) for a, b in zip(seen, seen[1:])]
    assert third == [2, 1, 0]  # right, middle, left


def test_words_bring_things_and_the_same_thing_comes_once():
    say = lambda t, used=(): (D.thing_for(spoken(t), used) or (None,))[0]
    assert [say(t) for t in ("ليش السعر عالي", "عندي فكره جديده", "وبالمونتاج", "القلب يحس", "عنواننا بالكراده", "The campaign", "شكو ماكو")] == ["tag", "bulb", "clapper", "heart", "pin", "megaphone", None]
    assert say("السعر والفكرة", {"tag"}) == "bulb"
    assert set(D.THINGS) <= set(props3d.THINGS)


def test_type_stays_in_its_place_in_every_shape_and_reads_from_the_right():
    rows = [D._marked(x) for x in ("بكل +المستشفيات والمؤسسات", "*وبالاستثمارات الكبيرة", "512GB وحتى 1TB")]
    for size in SHAPES:
        st = S.stage(*size)
        for ground in S.GROUNDS:
            for alone in (True, False):
                ws = D.set_type(rows, [.1 * i for i in range(8)], F, st, ground, alone, 0)
                box = [S.on_screen(None, q, size)[0] for q in ws]
                assert all(.02 * size[0] < b[0] and b[2] < .98 * size[0] and .04 * size[1] < b[1] and b[3] < .87 * size[1] for b in box), (size, ground)
                assert box[0][0] > box[1][2] and box[5][0] > box[6][2] > box[7][2] and box[3][1] > box[0][3] - 2
                assert ws[3]["tone"] == "big" and ws[1]["tone"] == "bold" and ws[3]["size"] > ws[0]["size"]


def scripted(tmp_path, said, brief, size=SIZE, end=None):
    """The director on a voice alone."""
    ws = spoken(said)
    n = ws[-1]["e"] + .6
    a = {"id": "s1", "info": {"duration": n, "frames": int(n * 30), "width": 1080, "height": 1920, "fps": 30}, "speech": {"words": ws}, "faces": [], "scan": []}
    p = Project.create(tmp_path / f"p{len(list(tmp_path.iterdir()))}")
    p.data["brief"], notes = brief, []
    type(p).blank = property(lambda self: True)
    try:
        return D.direct(p, [a], ST, "magazine", size, None, notes, lambda m: None)
    finally:
        del type(p).blank


@pytest.fixture(autouse=True)
def keep_blank():
    was = Project.__dict__.get("blank")
    yield
    if was is not None:
        Project.blank = was


def test_pages_come_from_the_brief(tmp_path):
    said = "ليش الزبون يكول غالي | لان ما شاف القيمه | فكره مونتاج نتيجه"
    brief = {"brand": "مثال", "scenes": [{"show": "tag", "lines": ["ليش +الزبون", "*يكول غالي؟"], "cue": "غالي"}, {"say": "لان", "show": "scale", "cue": "القيمه"},
                                         {"say": "فكره", "show": "podium", "items": [{"thing": "bulb", "say": "فكره", "text": "فكرة"}, {"thing": "clapper", "say": "مونتاج"}, {"thing": "chart", "say": "نتيجه"}], "lines": ["*3 عناصر"]}],
             "cta": {"headline": "مثال", "handle": "0000"}}
    tl, notes = scripted(tmp_path, said, brief)
    L = tl["layers"][-1]
    assert S.problems(L) == [] and [p["show"] for p in L["pages"]] == ["tag", "scale", "podium", "end"] and all(a["ground"] != b["ground"] for a, b in zip(L["pages"], L["pages"][1:]))
    ws = {w["w"]: w["s"] for w in spoken(said)}
    late = next(q["t"] for q in L["words"] if q["text"] == "يكول") + D.EARLY - ws["يكول"]  # the silence before the first word is cut
    assert abs(L["pages"][0]["cue"] - late - ws["غالي"]) < .05 and L["pages"][1]["t"] < ws["لان"] + late
    items = L["pages"][2]["items"]
    assert [q["thing"] for q in items] == ["bulb", "clapper", "chart"] and all(b["t"] - a["t"] > .4 for a, b in zip(items, items[1:]))
    assert {"مثال", "0000", "فكرة"} <= {q["text"] for q in L["words"]} and {e["name"] for e in tl["audio"]["sfx"]} <= set(synth.SFX)
    for wrong, text in (({"say": "قمر", "show": "none"}, "not said"), ({"say": "لان", "show": "moon"}, "unknown show"), ({"say": "لان", "show": "bulb", "cue": "قمر"}, "not said on the page"), ({"say": "لان", "show": "picture"}, "needs 'asset'")):
        with pytest.raises(StudioError, match=text):
            scripted(tmp_path, said, {"scenes": [{"show": "none"}, wrong]})


def test_pages_come_from_the_words_alone_and_show_all_of_them(tmp_path):
    said = "ليش بعض المحلات تبيع هواي | عندهم فكرة واضحة | والسعر مناسب للناس | والزبون يرجع"
    for size in SHAPES:
        tl, notes = scripted(tmp_path, said, {"cta": {"headline": "مثال"}}, size)
        L = tl["layers"][-1]
        shows = [p["show"] for p in L["pages"]]
        assert S.problems(L) == [] and {"bulb", "tag"} <= set(shows) and L["pages"][0]["ground"] == "main" and set(said.replace("|", "").split()) <= {q["text"] for q in L["words"]}
        assert all(a["ground"] != b["ground"] for a, b in zip(L["pages"], L["pages"][1:]))
        for q in L["words"]:
            b = S.on_screen(L, q, size)[0]
            assert .02 * size[0] < b[0] and b[2] < .98 * size[0] and .04 * size[1] < b[1] and b[3] < .87 * size[1], (size, q["text"])


def test_no_words_at_all_is_said_plainly(tmp_path):
    a = {"id": "s1", "info": {"duration": 4., "frames": 120, "width": 1080, "height": 1920, "fps": 30}, "speech": {"words": []}, "faces": [], "scan": {"cuts": [0], "motion": [], "motion_step": 5}}
    p = Project.create(tmp_path / "p")
    p.data["brief"] = {}
    with pytest.raises(StudioError, match="made of words"):
        D.direct(p, [a], ST, "magazine", SIZE, None, [], lambda m: None)


def test_its_sounds():
    for f in synth.MAGAZINE:
        x = f()
        assert x.shape[1] == 2 and .5 < np.abs(x).max() <= 1 and np.abs(x[-200:]).max() < .05 and f.__name__ in synth.SFX
    spec = lambda x: np.abs(np.fft.rfft(x.mean(1), 1 << 16))
    assert np.argmax(spec(synth.heartbeat())) * synth.SR / (1 << 16) < 90


def test_a_drawn_place_plays_where_there_is_no_footage_and_things_stay_whole():
    before = props3d.draw("clapper", 200, "#c8102e", k=1.0)
    L = film([page(show="player", scene="river", ground="night", cue=2.0), page(3, "paper", "tag", strike=4.2, on_it="السعر"), page(5, "night", "phone", scene="city")])
    assert S.problems(L) == [] and "unknown scene" in " ".join(S.problems(film([page(show="player", scene="moon")])))
    a, b, off = (S.frame(L, t, SIZE, U).astype(int) for t in (.5, 1.8, 2.9))
    assert a[130:200, 40:120].std() > 25 and 0 < np.abs(a - b)[130:200, 40:120].mean() and off[130:200, 40:120].std() < 12
    assert np.array_equal(before, props3d.draw("clapper", 200, "#c8102e", k=1.0))  # two drawing engines do not touch each other
    x, y = (S.frame(L, t, SIZE, U).astype(int) for t in (4.15, 4.7))
    dark = lambda px: (px[150:240].max(2) < 60).mean()
    assert dark(y) > dark(x) + .01 and S.frame(L, 6, SIZE, U)[130:220, 60:100].std() > 20


def test_a_whole_phrase_is_found_before_the_same_first_word():
    ws = spoken("مو لأن سعرك غالي لأن ما شاف القيمه")
    assert D._said(ws, "لأن ما")[0] == ws[4]["s"] and D._said(ws, "لأن")[0] == ws[1]["s"] and D._said(ws, "قمر") is None


def test_latin_words_keep_their_direction_on_an_arabic_page():
    row = lambda text: [(w, "big") for w in text.split()]
    assert D.reading(row("North studio"), True) == [1, 0] and D.reading(row("North studio"), False) == [0, 1]
    assert D.reading(row("ويه North studio هسه"), True) == [0, 2, 1, 3] and D.reading(row("3 أشياء"), True) == [0, 1]


@pytest.mark.parametrize("colour", ["#7c3aec", "#c8102e", "#0a8f5a"])
def test_a_thing_has_the_colour_of_the_brand(colour):
    px = props3d.draw("heart", 200, colour, 0, 0, 0)[125, 100, :3].astype(int)
    assert np.abs(px - [int(colour[i:i + 2], 16) for i in (1, 3, 5)]).max() < 26


def test_a_logo_on_its_own_colour_stands_free_and_elsewhere_is_a_tile(tmp_path):
    import cv2
    px = np.full((300, 300, 3), (236, 58, 124), np.uint8)
    cv2.circle(px, (150, 150), 80, (255, 255, 255), -1)
    cv2.imwrite(str(tmp_path / "a.png"), px)
    cv2.imwrite(str(tmp_path / "white.png"), np.full((300, 300, 3), 255, np.uint8))
    assert S.own_ground(tmp_path / "a.png") == "#7c3aec" and S.own_ground(tmp_path / "white.png") is None
    im = skia.Image.fromarray(np.dstack([px[..., ::-1], np.full(px.shape[:2], 255, np.uint8)]).copy(), skia.kRGBA_8888_ColorType)
    for how in ("bare", "tile", "disc"):
        L = film([page(0, "main", "end", mark={"asset": "logo", "as": how, "x": 0, "y": 0, "r": 200, "t": .1})])
        a = S.frame(L, 1.5, SIZE, U, image=lambda _: im).astype(int)
        h, w = a.shape[:2]
        assert a[h // 2, w // 2].min() > 240 and np.abs(a[h // 2 - int(195 * U), w // 2 - int(195 * U)] - a[h // 2 - int(195 * U), 3]).max() < 60


def test_the_brief_sets_the_paper_and_the_night():
    st = styles()["magazine"]
    pal = D.colours(st, {"colors": "#7c3aec", "magazine": {"paper": "#f6f3fd", "night": "#170934", "ink": "#1d0c42"}})
    assert pal["paper"] == "#f6f3fd" and pal["ink"] == "#1d0c42" and contrast(_rgb("#ffffff"), _rgb(pal["night"])) > 7
    for wrong in ({"paper": "white"}, {"paper": "#222222"}, {"night": "#eeeeee"}):
        with pytest.raises(StudioError):
            D.colours(st, {"magazine": wrong})
