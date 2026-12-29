import numpy as np
import pytest
import skia

from mfs_core import paths
from mfs_core.errors import StudioError
from mfs_motion import ease
from mfs_type import animate, draw, fonts
from mfs_type.layout import fit_size, layout

SPEC = "cairo:900 / anton:400"


def render(fn, w=800, h=300):
    px = np.zeros((h, w, 4), np.uint8)
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w * 4)
    fn(s.getCanvas())
    s.flushAndSubmit()
    return px


def test_every_font_loads_and_draws_its_scripts():
    fams = fonts.families()
    assert len(fams) >= 14
    for name, scripts in fams.items():
        for text, script in (("التسويق", "arabic"), ("Story", "latin")):
            if script in scripts:
                f = fonts.face(name, script, scripts[script][0])
                assert all(f.has(c) for c in text), (name, script)
                b = layout(text, f"{name}:{scripts[script][0]}", 100).bounds
                assert b[2] - b[0] > 80
    with pytest.raises(StudioError):
        fonts.stack("comic-sans:400")


def test_arabic_letters_join():
    """Joined, a word is narrower than its letters drawn alone, and is one connected drawing per joined group."""
    import cv2
    whole = layout("سيد", SPEC, 200)
    apart = sum(layout(c, SPEC, 200).units[0].w for c in "سيد")
    assert whole.units[0].w < 0.85 * apart
    px = render(lambda cv: (cv.translate(400, 150), cv.drawPath(whole.units[0].path, skia.Paint(Color=skia.ColorWHITE))))
    n, _, stats, _ = cv2.connectedComponentsWithStats((px[..., 3] > 128).astype(np.uint8))
    assert n - 1 == 3  # one joined body and the two dots of yeh
    ink = whole.units[0].ink
    assert stats[1:, cv2.CC_STAT_WIDTH].max() > 0.97 * ink.width()


def test_word_order_right_to_left_with_latin_inside():
    lay = layout("تعلم Claude Code اليوم", SPEC, 60)
    x = {u.word: u.x for u in lay.units}
    assert x[0] > x[1] and x[2] > x[1] and x[3] < x[1]  # Arabic flows left, "Claude Code" keeps its own order
    lay = layout("Learn التسويق الناجح now", SPEC, 60)
    x = {u.word: u.x for u in lay.units}
    assert x[0] < x[2] < x[1] < x[3]


def test_a_spoken_list_of_amounts_flows_with_the_arabic():
    lay = layout("بذاكرة 256GB 512GB 1TB", SPEC, 60)
    x = {u.word: u.x for u in lay.units}
    assert x[0] > x[1] > x[2] > x[3]
    x = {u.word: u.x for u in layout("16GB 24GB و36GB", SPEC, 60, base="rtl").units}
    assert x[0] > x[1] > x[2]
    x = {u.word: u.x for u in layout("سعة 16GB RAM", SPEC, 60).units}
    assert x[0] > x[2] > x[1]  # an amount and its unit name stay one phrase


def test_written_line_breaks_are_kept_when_fitting():
    text = "ماك بوك\nبأنسب سعر"
    assert len(layout(text, SPEC, fit_size(text, SPEC, 950, 800), 950).lines) == 2


def test_numbers_and_percent_read_correctly_in_arabic():
    lay = layout("خصم 50% اليوم", SPEC, 60)
    x = {u.word: u.x for u in lay.units}
    assert x[0] > x[1] > x[2]
    a, b = layout("50%", SPEC, 60, letters=True, base="rtl").units, layout("50%", SPEC, 60, letters=True).units
    assert [round(p.x - a[0].x) for p in a] == [round(p.x - b[0].x) for p in b]


def test_wrap_and_fit():
    lay = layout("one two three four five six", SPEC, 80, width=300)
    assert len(lay.lines) > 1 and all(r - l <= 300 for l, _, r, _ in lay.lines)
    s = fit_size("السر الأول", SPEC, 900, 400)
    b = layout("السر الأول", SPEC, s, 900).bounds
    assert b[2] - b[0] <= 900 and b[3] - b[1] <= 400
    b = layout("السر الأول", SPEC, s * 1.05, 900).bounds
    assert b[2] - b[0] > 900 or b[3] - b[1] > 400


@pytest.mark.parametrize("name", sorted(animate.ANIMATIONS))
def test_every_animation_enters_rests_and_leaves(name):
    layer = {"text": "سر النجاح", "font": SPEC, "size": 90, "x": 400, "y": 150, "anim_in": name, "anim_out": name}
    ink = lambda t: render(lambda cv: draw.draw_text(cv, layer, t, 3.0))[..., 3].sum()
    rest = render(lambda cv: draw.draw_text(cv, {**layer, "anim_in": "none", "anim_out": "none"}, 1.5, 3.0))
    assert np.array_equal(render(lambda cv: draw.draw_text(cv, layer, 1.85, 3.0)), rest)
    assert ink(0.0) < 0.35 * rest[..., 3].sum()
    assert ink(3.0) < 0.35 * rest[..., 3].sum()


def test_caption_highlight_follows_the_spoken_word():
    layer = {"font": SPEC, "size": 60, "x": 400, "y": 150, "color": "#ffffff", "anim_in": "none",
             "highlight": {"mode": "color", "color": "#ff0000"},
             "groups": [{"s": 0, "e": 2, "words": [{"w": "أول", "s": 0, "e": 1}, {"w": "ثاني", "s": 1, "e": 2}]}]}
    red = lambda t: np.nonzero((lambda p: (p[..., 0] > 200) & (p[..., 1] < 60) & (p[..., 3] > 200))(
        render(lambda cv: draw.draw_captions(cv, layer, t, 2.0))))[1].mean()
    assert red(0.5) > 400 > red(1.5)  # first word is on the right
    assert render(lambda cv: draw.draw_captions(cv, layer, 2.0, 2.0)).sum() == 0


def test_caption_words_never_touch_while_popping_in():
    layer = {"font": SPEC, "size": 60, "x": 400, "y": 150, "color": "#ffffff", "anim_in": "pop", "highlight": {"mode": "pop", "color": "#ffe600"},
             "stroke": {"width": 0.16, "color": "#000000"}, "word_space": 0.40,
             "groups": [{"s": 0, "e": 2, "words": [{"w": "المحتوى", "s": 0, "e": 1}, {"w": "القوي", "s": 1, "e": 2}]}]}
    for t in (0.12, 0.2, 0.3, 1.0, 1.1):
        cols = np.flatnonzero(render(lambda cv: draw.draw_captions(cv, layer, t, 2.0))[..., 3].any(0))
        assert np.diff(cols).max() > 3, t


def test_captions_without_a_highlight():
    layer = {"font": SPEC, "size": 60, "x": 400, "y": 150, "color": "#ffffff", "anim_in": "none", "highlight": None,
             "groups": [{"s": 0, "e": 2, "words": [{"w": "أول", "s": 0, "e": 1}]}]}
    px = render(lambda cv: draw.draw_captions(cv, layer, 0.5, 2.0))
    assert px[..., 3].any() and (px[px[..., 3] == 255][:, :3] == 255).all()


def test_keyframes_and_curves():
    for f in ease.CURVES.values():
        assert abs(f(0.0)) < 1e-6 and abs(f(1.0) - 1) < 1e-6
    lay = {"x": 5, "keyframes": {"y": [[0, 10], [1, 20, "linear"], [2, 0, "hold"]]}}
    assert ease.value(lay, "x", 3) == 5
    assert [ease.value(lay, "y", t) for t in (-1, 0.5, 1.5, 9)] == [10, 15, 20, 0]


def test_fonts_ship_with_their_licence():
    for d in paths.FONTS.iterdir():
        said = (d / "LICENSE").read_text()
        # the letters of the mushaf have terms of their own: free to use and to pass on, never changed or sold, so the file is kept as it came
        assert ("rights to Use, Copy, Distribute" in said and (d / "arabic-400.ttf").exists()) if d.name == "kfgqpc-hafs" else "SIL Open Font License" in said
