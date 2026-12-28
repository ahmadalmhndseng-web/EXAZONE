"""The film of the missing dot (layer type "dot"): one shape from the first picture to the last."""
import numpy as np
import pytest
import skia
from mfs_motion import dot, scenes

PAL = {"light": "#e6f1ee", "main": "#087f79", "deep": "#04403f", "hot": "#ff5a3c", "ink": "#0d3a40", "mint": "#b9f3e6"}
BEATS = {"fall": 1.5, "seat": 2.8, "name": 2.9, "leave": 4.5, "drop": 5.1, "plus": 5.5, "goods": 5.7, "turn": 7.2, "near": 8.2, "ask": 9.2, "press": 10.0, "tick": 10.4, "end": 11.1, "stand": 11.6}
SIZE = (1080, 1920)


def film(**kw):
    return {"id": "film", "type": "dot", "kind": "film", "start": 0.0, "end": 15.0, "font": "almarai:800", "small": "almarai:400", "colors": PAL, "name": "نون", "beats": BEATS,
            "things": [{"asset": "box", "t": 5.7, "w": 300}], "stand": [{"asset": "box", "x": 0, "y": 700, "w": 300}], "button": {"t": 13.5, "y": 200, "w": 500, "h": 150},
            "words": [{"text": "ناقص", "font": "almarai:800", "size": 200, "x": 0, "y": -450, "t": 0.4, "end": 1.6}], **kw}


@pytest.fixture(scope="module")
def image():
    im = skia.Image.fromarray(np.full((1560, 2080, 4), 160, np.uint8), skia.kRGBA_8888_ColorType)
    return lambda name: im


def test_registered_and_valid():
    assert scenes.of({"type": "dot"}) is dot
    assert dot.problems(film()) == []
    assert "box" in dot.assets(film())


def test_problems_in_words():
    assert "no 'mint'" in dot.problems(film(colors={k: v for k, v in PAL.items() if k != "mint"}))[0]
    assert "comes before" in dot.problems(film(beats={**BEATS, "press": 8.0}))[0]
    assert "no dot" in " ".join(dot.problems(film(name="سلام")))


def test_letters_are_taken_apart():
    G = dot.letters("نون", "almarai:800")
    assert len(G["dots"]) == 2 and G["dots"][0][0] < G["dots"][1][0]  # the last letter stands on the left
    assert G["last"].computeTightBounds().right() < G["rest"].computeTightBounds().right()


def test_dot_never_jumps():
    L, last = film(), None
    for t in np.arange(1.7, 15, 1 / 120):
        x, y, r = dot.dot(L, t)[:3]
        if last:
            assert max(abs(x - last[0]), abs(y - last[1])) < 95 and abs(r - last[2]) < 60, f"jump at {t:.2f}s"
        last = (x, y, r)


def test_dot_takes_its_place_when_the_name_is_said():
    L = film()
    for t in (BEATS["seat"] + 0.01, BEATS["end"] + 0.5):
        assert np.allclose(dot.dot(L, t)[:2], dot.seat(L, t)[:2], atol=3)


def test_every_scene_draws(image):
    seen = [dot.frame(film(), t, SIZE, 0.2, None, image) for t in (0, 2, 2.9, 4, 4.7, 6.5, 8.5, 9.6, 10.1, 10.8, 11.3, 14)]
    assert all(p.shape == (384, 216, 3) and p.std() > 5 for p in seen)
    assert all(np.abs(a.astype(int) - b).mean() > 1 for a, b in zip(seen, seen[1:]))


def test_words_are_a_layer_of_their_own(image):
    a, b = (dot.frame(film(), 1.0, SIZE, 0.2, None, image, words=w).astype(int) for w in (True, False))
    assert np.abs(a - b).max() > 100
