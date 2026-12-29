import cv2
import numpy as np
import pytest
import skia

import media as M
from mfs_comp import grade, placement, stack

W, H = 320, 180


def scene():
    a = M.disc(0, W, H)
    fg, bg = np.array([.9, .8, .7], np.float32), np.array([.2, .4, .6], np.float32)
    return a, fg, bg, a[..., None] * fg + (1 - a[..., None]) * bg


def solid(color, box):
    px = np.zeros((H, W, 4), np.uint8)
    px[box] = [*color, 255]
    return px


def test_text_behind_is_hidden_by_the_person_and_visible_beside_them():
    a, fg, bg, plate = scene()
    text = solid((255, 0, 0), np.s_[70:110, :])
    out = stack.compose(plate.copy(), a, text, None, subject={"shadow": 0})
    ideal = a[..., None] * fg + (1 - a[..., None]) * np.array([1, 0, 0])
    assert np.abs(out - ideal)[70:110].mean() < 0.004   # soft edge included: no halo of the old background
    assert np.abs(out[90, 100] - fg).max() < 0.01
    assert np.abs(out[90, 300] - [1, 0, 0]).max() < 0.01


def test_pixels_without_text_are_untouched_even_with_a_bad_matte():
    _, _, _, plate = scene()
    junk = np.random.default_rng(0).random((H, W)).astype(np.float32)
    text = solid((255, 0, 0), np.s_[0:20, 0:40])
    out = stack.compose(plate.copy(), junk, text, None, subject={"shadow": 0})
    assert np.abs(out[21:] - plate[21:]).max() < 1e-6


def test_foreground_text_covers_the_person():
    a, _, _, plate = scene()
    out = stack.compose(plate.copy(), a, None, solid((0, 255, 0), np.s_[70:110, :]))
    assert np.allclose(out[90, 100], [0, 1, 0]) and np.array_equal(out[:60], plate[:60])


def test_background_effect_leaves_the_person_alone():
    a, fg, _, plate = scene()
    out = stack.compose(plate.copy(), a, None, None, video={"background_fx": {"darken": 0.5}})
    assert np.abs(out[a > 0.999] - fg).max() < 0.01
    assert np.abs(out[a == 0] - plate[a == 0] * 0.5).max() < 0.01


def test_outline_surrounds_the_person():
    a, _, _, plate = scene()
    out = stack.compose(plate.copy(), a, None, None, subject={"outline": {"width": 6, "color": "#ffffff"}})
    x = np.flatnonzero(a[99] > 0.02)[-1] + 3
    assert out[99, x].min() > 0.95 and np.abs(out[99, x + 12] - plate[99, x + 12]).max() < 0.01


@pytest.mark.parametrize("out_w,out_h", [(540, 960), (90, 160)])
def test_crop_puts_the_right_source_point_at_the_centre(out_w, out_h):
    """The picture and its matte go through the same transform, enlarged or reduced."""
    img = np.zeros((432, 768), np.uint8)
    cv2.circle(img, (500, 216), 12, 255, -1)
    seg = {"in": 0, "out": 30, "frame_keys": [[0, 500, 216]], "crop": [243, 432], "zoom": [1.0, 1.0]}
    m, s = stack.crop_matrix(seg, 0, 768, 432, out_w, out_h)
    out = stack.warp(img, m, s, out_w, out_h)
    ys, xs = np.nonzero(out > 127)
    assert abs(xs.mean() - out_w / 2) < 0.02 * out_w and abs(ys.mean() - out_h / 2) < 0.02 * out_w


def test_zoom_never_shows_outside_the_picture():
    for z in (1.0, 1.3):
        for x in (0, 768):
            seg = {"in": 0, "out": 30, "frame_keys": [[0, x, 0]], "crop": [243, 432], "zoom": [z, z], "punch": 0.1}
            for f in (0, 5, 29):
                m, s = stack.crop_matrix(seg, f, 768, 432, 1080, 1920)
                l, t = -m[0, 2] / s, -m[1, 2] / s
                assert l >= -0.01 and t >= -0.01 and l + 1080 / s <= 768.01 and t + 1920 / s <= 432.01


@pytest.mark.parametrize("look", sorted(grade.LOOKS))
def test_looks_stay_in_range_and_keep_order(look):
    ramp = np.repeat(np.linspace(0, 255, W).astype(np.uint8)[None, :, None], H, 0).repeat(3, 2)
    out = grade.Grader({**grade.LOOKS[look], "grain": 0, "vignette": 0}, W, H)(ramp)
    assert out.min() >= 0 and out.max() <= 1
    assert np.diff(out.mean(2)[90]).min() > -1e-4  # brighter in, brighter out


def test_placement_goes_behind_but_stays_readable():
    w, h = 1080, 1920
    y, x = np.mgrid[0:h // 4, 0:w // 4] * 4.0
    person = ((np.hypot(x - 540, (y - 800) / 1.25) < 210) | ((y > 1050) & (abs(x - 540) < 420))).astype(np.float32)
    p = placement.place_behind("سر النجاح", "cairo:900", [person], w, h)
    assert p and 0.76 <= p["visible"] < 0.99 and p["worst_word"] >= 0.7
    assert placement.place_behind("سر النجاح", "cairo:900", [np.ones_like(person)], w, h) is None


@pytest.mark.parametrize("spec,stroke", [("cairo:900 / anton:400", 0.08), ("amiri:700 / playfair-display:700", 0)])
@pytest.mark.parametrize("text", ["ماك بوك\nبأنسب سعر", "36GB RAM", "كل الموديلات"])
def test_clear_placement_is_never_touched_even_while_arriving(spec, stroke, text):
    from mfs_type import animate, draw
    w, h = 1080, 1920
    y, x = np.mgrid[0:h // 4, 0:w // 4] * 4.0
    people = [((np.hypot(x - cx, (y - 900) / 1.25) < 130) | ((y > 1080) & (abs(x - cx) < 330))).astype(np.float32) for cx in (560, 620, 690)]
    p = placement.place_clear(text, spec, people, w, h, stroke=stroke)
    assert p and p["x"] == w / 2
    for name in set(animate.CONTAINED.values()):
        L = {"id": "a", "type": "text", "text": text, "font": spec, "line_height": 1.0, "color": "#ffffff", "anim_in": name, "anim_out": name, "clear": True, **p}
        if stroke:
            L["stroke"] = {"width": stroke, "color": "#000000"}
        for t in np.linspace(0.01, 1.99, 40):
            px = np.zeros((h // 4, w // 4, 4), np.uint8)
            s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w // 4, h // 4, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, w)
            s.getCanvas().scale(0.25, 0.25)
            draw.draw_text(s.getCanvas(), L, t, 2.0)
            s.flushAndSubmit()
            assert all(placement.touching(px[..., 3] / 255, m) == 0 for m in people), (name, t)
    assert placement.place_clear(text, spec, [np.ones_like(people[0])], w, h) is None


def test_nothing_of_the_old_background_shows_over_type_behind_the_head():
    """Regression: bright lines of the old background showed as specks on the type along the hair."""
    from mfs_roto.refine import CLEAN_EDGE, Refiner
    h, w = 240, 240
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot(x - 120, y - 150)
    matte = np.clip((74 - d) / 8, 0, 1).astype(np.float32)  # a loose edge, 8 px wide
    bg = np.where(((x // 6 + y // 6) % 2)[..., None] == 1, 0.95, 0.1).astype(np.float32) * np.ones(3, np.float32)
    hair = np.full((h, w, 3), 0.08, np.float32)
    true = np.clip((72 - d) / 2, 0, 1)[..., None].astype(np.float32)
    plate = hair * true + bg * (1 - true)
    back = np.zeros((h, w, 4), np.uint8)
    back[:] = (255, 212, 0, 255)
    out = stack.compose(plate, Refiner(**CLEAN_EDGE)(matte), back, None, {}, {"shadow": 0})
    outside = d > 76
    assert np.abs(out[outside] - np.array([1, 212 / 255, 0])).max() < 0.01
    assert out[(d > 60) & (d < 80)][:, 2].max() < 0.3  # the type and the hair have almost no blue; the old background has


def test_model_works_at_more_detail_when_the_person_is_small():
    from mfs_isolation.matting import working_side
    tall = {"width": 576, "height": 1072}
    assert working_side({**tall, "face": 95}) > 1000
    assert working_side({**tall, "face": 260}) == 512 == working_side(tall)
    assert working_side({"width": 3840, "height": 2160, "face": 60}) == 1280


def test_front_placement_keeps_clear_of_faces_or_gives_up():
    from mfs_type.draw import text_layout
    face = [250, 200, 830, 1000]
    p = placement.place_front("المحتوى", "cairo:900", 1080, 1920, [face, [0, 1250, 1080, 1920]])
    b = text_layout({"text": "المحتوى", "font": "cairo:900", "line_height": 1.0, **p}).bounds
    assert p["y"] + b[1] >= 1000 and p["y"] + b[3] <= 1250
    assert placement.place_front("المحتوى", "cairo:900", 1080, 1920, [[0, 0, 1080, 1920]]) is None


@pytest.mark.parametrize("spec", ["aref-ruqaa:700 / playfair-display:700", "cairo:900 / anton:400", "amiri:700 / playfair-display:700", "rakkas:400 / anton:400"])
@pytest.mark.parametrize("text", ["سر التسويق", "New Collection", "السر الأول هو المحتوى"])
def test_stored_placement_shows_exactly_what_was_measured(spec, text):
    """Regression: rounding the size after fitting made text wrap onto a second line, behind the head."""
    y, x = np.mgrid[0:480, 0:270] * 4.0
    person = ((np.hypot(x - 540, (y - 900) / 1.2) < 230) | ((y > 1150) & (abs(x - 540) < 430))).astype(np.float32)
    p = placement.place_behind(text, spec, [person], 1080, 1920)
    assert p
    stored = {"text": text, "font": spec, "line_height": 1.0, **{k: p[k] for k in ("size", "x", "y", "width")}}
    vis, worst = placement.visibility(stored, [person], 1080, 1920)
    assert abs(vis - p["visible"]) < 0.002 and abs(worst - p["worst_word"]) < 0.002


def test_a_grey_film_keeps_one_strong_colour_on_a_large_thing():
    from mfs_comp.grade import Grader, one_colour
    px = np.full((960, 540, 3), 120, np.uint8)
    px[600:900, 100:350] = (205, 30, 65)     # a red book
    px[640:700, 120:200] = (225, 150, 170)   # light falling on it
    px[300:320, 240:280] = (200, 45, 70)     # lips
    px[100:300, 0:200] = (205, 150, 125)     # skin
    m = one_colour(px, 350)
    assert m[800, 300] > .9 and m[670, 160] > .5 and m[310, 260] < .05 and m[200, 100] < .05
    out = Grader({"sat": 0, "keep": {"hue": 350}}, 540, 960)(px)
    assert np.ptp(out[800, 300]) > .4 and np.ptp(out[310, 260]) < .05 and np.ptp(out[200, 100]) < .02
    assert np.ptp(Grader("mono", 540, 960)(px), axis=2).max() < .02
