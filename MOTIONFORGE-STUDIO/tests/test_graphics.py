import numpy as np
import pytest
import skia

from mfs_motion import agency, inserts, space
from mfs_motion.graphics import GRAPHICS, draw_layer
from test_type_motion import render

W, H, F = 540, 960, "cairo:900 / anton:400"
LAYERS = {
    "shape": {"kind": "rect", "x": 270, "y": 480, "w": 200, "h": 100, "color": "#ff0000"},
    "lower_third": {"x": 40, "y": 700, "title": "أحمد علي", "subtitle": "Marketing", "font": F, "size": 44, "accent": "#ff8800", "color": "#ffffff", "panel": "#101010"},
    "progress_bar": {"x": 0, "y": 0, "h": 12, "color": "#ff0000"},
    "counter": {"x": 270, "y": 480, "to": 90, "suffix": "%", "label": "من الميزانية", "font": F, "size": 160, "color": "#ffffff"},
    "bars": {"x": 270, "y": 480, "w": 400, "h": 300, "font": F, "color": "#888888", "accent": "#ff8800", "text": "#ffffff",
             "items": [{"label": "يناير", "value": 20}, {"label": "فبراير", "value": 55}]},
    "badge": {"x": 270, "y": 480, "text": "خصم 50%", "font": F, "size": 60, "fill": "#e00020", "color": "#ffffff", "tilt": -6},
    "burst": {"x": 270, "y": 480, "color": "#ffffff"},
    "image": {"x": 270, "y": 480, "asset": "logo", "w": 200},
    "waveform": {"x": 270, "y": 480, "w": 400, "h": 100, "color": "#ffffff", "rate": 30, "levels": [[0.2, 0.8, 0.5]] * 60},
    "particles": {"kind": "confetti", "colors": ["#ff0000", "#00ff00"]},
    "end_card": {"headline": "ابدأ اليوم", "button": "تواصل معنا", "handle": "@brand", "font": F, "bg": "#101830", "color": "#ffffff", "accent": "#ff8800"},
    "frame": {"color": "#ffffff"},
    "light_leak": {"colors": ["#ff8040", "#ff2060"]},
    "transition": {"kind": "flash"},
    "clip": {"asset": "logo", "w": 300},
    "cards": {"x": 270, "y": 480, "w": 150, "rx": 180, "ry": 160, "turns": [0.9], "items": [{"body": "#d9dce1", "screen": ["#2a5bd7", "#e9d5ff"]}, {"asset": "logo"}, {"body": "#2c3447", "screen": ["#1c1f4a", "#d58be8"]}]},
    "steps": {"x": 270, "y": 480, "font": F, "size": 120, "color": "#ffffff", "done": "#80e07b", "label": "ذاكرة",
              "items": [{"t": 0.0, "n": 256, "unit": "GB"}, {"t": 0.5, "n": 512, "unit": "GB"}, {"t": 0.95, "n": 1, "unit": "TB"}]},
    "pill": {"x": 270, "y": 480, "text": "16GB", "font": F, "size": 60, "open": 0.5},
    "call_bar": {"x": 270, "y": 200, "w": 460, "title": "زبون يتصل", "subtitle": "M-ONE", "font": F},
    "trend": {"x": 270, "y": 480, "w": 400, "h": 300, "colors": ["#fdf04a", "#eb7a1e"], "points": [[0, 0.1], [0.5, 0.4], [1, 0.95]]},
    "neon": {"x": 270, "y": 480, "text": "M-ONE", "font": F, "size": 120, "colors": ["#fdf04a", "#eb7a1e"]},
}


def ctx():
    s = skia.Surface(100, 100)
    s.getCanvas().clear(skia.ColorCYAN)
    return {"w": W, "h": H, "fps": 30, "asset": lambda name: s.makeImageSnapshot(), "clip": lambda L, t: skia.Image.fromarray(np.full((40, 80, 4), int(100 * t) + 50, np.uint8))}


def frame(L, t, n=2.0):
    return render(lambda cv: draw_layer(cv, L, t, n, ctx()), W, H)


def test_every_graphic_type_has_a_test_layer():
    assert set(LAYERS) | set(space.LAYERS) | set(agency.LAYERS) | set(inserts.LAYERS) == set(GRAPHICS)  # those of space.py, agency.py and inserts.py have their own tests


@pytest.mark.parametrize("kind", sorted(set(GRAPHICS) - set(space.LAYERS) - set(agency.LAYERS) - set(inserts.LAYERS)))
def test_graphic_draws_and_is_deterministic(kind):
    L = {"type": kind, **LAYERS[kind]}
    t = 0.12 if kind == "burst" else 1.0
    a, b = frame(L, t), frame(L, t)
    assert a[..., 3].any() and np.array_equal(a, b)
    assert not np.array_equal(a, frame(L, t + 0.08 if kind == "burst" else 0.1)) or kind == "waveform"


@pytest.mark.parametrize("kind", ["flash", "dip", "wipe", "bars", "iris"])
def test_transition_hides_the_cut_completely_and_clears(kind):
    L = {"type": "transition", "kind": kind}
    assert frame(L, 1.0)[..., 3].min() == 255
    assert frame(L, 0.0)[..., 3].max() == 0 and frame(L, 2.0)[..., 3].max() == 0


@pytest.mark.parametrize("kind", ["circle", "ring", "line", "arrow"])
def test_shapes(kind):
    assert frame({"type": "shape", "x": 270, "y": 480, "kind": kind, "color": "#ffffff"}, 1.0)[..., 3].any()


@pytest.mark.parametrize("kind", ["dust", "sparks"])
def test_particles(kind):
    assert frame({"type": "particles", "kind": kind, "colors": ["#ffffff"]}, 0.2)[..., 3].any()


def _ink(px, rgb, near=40):
    return (np.abs(px[..., :3].astype(int) - rgb).max(-1) < near) & (px[..., 3] > 200)


def test_pill_waits_as_a_ring_and_opens_on_its_word():
    wide = lambda t: np.ptp(np.flatnonzero((frame({"type": "pill", **LAYERS["pill"]}, t)[..., 3] > 200).any(0)))
    assert wide(0.4) < 70 and wide(0.8) > 150
    assert wide(0.45) == wide(0.40)


def test_amounts_run_from_one_to_the_next_and_the_last_lands_in_its_colour():
    from mfs_motion import graphics
    said, real = [], graphics._outline
    graphics._outline = lambda text, font, size: said.append(text) or real(text, font, size)
    try:
        for t in (0.4, 0.6, 0.9, 1.0, 1.4):
            px = frame({"type": "steps", **{**LAYERS["steps"], "label": None}}, t)
    finally:
        graphics._outline = real
    assert said[0] == "256GB" and said[2] == "512GB" and said[-1] == "1TB"
    assert 256 < int(said[1][:-2]) < 512 and 512 < int(said[3][:-2]) <= 999 and said[3].endswith("GB")
    assert _ink(px, (128, 224, 123)).sum() > 1000


def test_shorter_amounts_stay_on_the_side_they_are_told():
    L = {"type": "steps", **LAYERS["steps"], "label": None}
    mid = lambda align: np.flatnonzero((frame({**L, "align": align}, 1.4)[..., 3] > 200).any(0)).mean()
    assert mid("left") < mid("center") - 20 < mid("right") - 40


def test_products_leave_from_one_point_and_the_ring_turns():
    L = {"type": "cards", **LAYERS["cards"]}
    wide = lambda t: np.ptp(np.flatnonzero((frame(L, t)[..., 3] > 250).any(0)))
    assert wide(0.06) < 0.5 * wide(0.8)
    assert not np.array_equal(frame({**L, "turns": []}, 1.4), frame(L, 1.4))


def test_neon_is_dark_then_lit():
    L = {"type": "neon", **LAYERS["neon"]}
    lit = lambda t: (frame(L, t)[..., 0].astype(int) - frame(L, t)[..., 2] > 120).sum()
    assert lit(0.1) == 0 and lit(1.0) > 3000


def test_progress_bar_measures_time():
    a = frame({"type": "progress_bar", **LAYERS["progress_bar"]}, 0.5)
    assert abs((a[5, :, 3] > 0).sum() - W / 4) <= 1
