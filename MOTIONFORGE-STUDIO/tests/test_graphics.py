import numpy as np
import pytest
import skia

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
}


def ctx():
    s = skia.Surface(100, 100)
    s.getCanvas().clear(skia.ColorCYAN)
    return {"w": W, "h": H, "fps": 30, "asset": lambda name: s.makeImageSnapshot()}


def frame(L, t, n=2.0):
    return render(lambda cv: draw_layer(cv, L, t, n, ctx()), W, H)


def test_every_graphic_type_has_a_test_layer():
    assert set(LAYERS) == set(GRAPHICS)


@pytest.mark.parametrize("kind", sorted(GRAPHICS))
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


def test_progress_bar_measures_time():
    a = frame({"type": "progress_bar", **LAYERS["progress_bar"]}, 0.5)
    assert abs((a[5, :, 3] > 0).sum() - W / 4) <= 1
