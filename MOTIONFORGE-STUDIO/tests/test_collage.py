import cv2
import numpy as np
import pytest

from mfs_motion import collage as C


def ramp(w=300, h=240):
    im = np.ones((h, w, 4), np.float32)
    im[..., :3] = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    im[:20, :, 3] = 0
    return im


@pytest.mark.parametrize("fn", [C.halftone, C.engrave])
def test_print_keeps_shape_and_shading(fn):
    im = ramp()
    out = fn(im)
    assert np.array_equal(out[..., 3], im[..., 3])
    l = C.lum(out)[30:]
    assert l[:, 220:].mean() - l[:, :80].mean() > 0.4
    assert l[:, 120:180].std() > 0.1  # a pattern, not a flat grey


def test_text_opens_from_the_right_in_arabic_and_from_the_left_in_latin():
    for s, first in (("بأنسب سعر", 1), ("STORAGE", 0)):
        a = C.text(s, "changa:800", 120, reveal=0.4)[..., 3]
        half = a.shape[1] // 2
        sides = a[:, :half].sum(), a[:, half:].sum()
        assert sides[first] > 5 * sides[1 - first]
    whole = C.text("سعر", "changa:800", 120)[..., 3].sum()
    assert C.text("سعر", "changa:800", 120, reveal=1.0)[..., 3].sum() == whole


def test_rip_halves_make_the_whole():
    im = ramp()
    top, low, line = C.rip(im, 0.5, 0)
    assert np.allclose(top[..., 3] + low[..., 3], im[..., 3], atol=1e-5)
    assert top[:40, :, 3].sum() and not low[:40, :, 3].any() and line.shape == (300,)


@pytest.mark.parametrize("yaw,lit", [(-24, True), (150, False)])
def test_laptop_shows_its_screen_only_from_the_front(yaw, lit):
    body, glass = C.laptop(C.View(500, 440, 300, yaw=yaw, cy=300))
    assert body[..., 3].sum() > 20000
    assert bool(glass[..., 3].sum() > 5000) is lit


def test_camera_moves_near_things_more_than_far_ones():
    dot = np.ones((20, 20, 4), np.float32)

    def where(z, cam):
        w = C.World(400, 600, cam=cam, deep="#000000", lit="#000000").add(dot, z=z)
        return np.average(np.arange(400), weights=w.px.sum((0, 2)))
    near, far = (where(z, (0, 0, 1)) - where(z, (60, 0, 1)) for z in (-0.4, 1.0))
    assert near == pytest.approx(100, abs=1.5) and far == pytest.approx(30, abs=1.5)


def test_finish_darkens_corners_and_negative_inverts():
    w = C.World(200, 320, deep="#808080", lit="#808080")
    a, b = C.finish(w, grain=0), C.finish(w, grain=0, negative=True)
    assert a.dtype == np.uint8 and a[160, 100].mean() > 3 * a[2, 2].mean()
    assert np.abs(a.astype(int) + b - 255).max() <= 1
    assert cv2.absdiff(C.sketch([(10, 10), (60, 40), (90, 90)], 100, 100, seed=1), C.sketch([(10, 10), (60, 40), (90, 90)], 100, 100, seed=2)).max() > 0.2
