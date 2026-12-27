import numpy as np
import pytest

import media as M
from mfs_core import config
from mfs_core.media import FrameReader, FrameWriter, ffmpeg
from mfs_footage.conform import conform
from mfs_isolation.matting import Matter, MatteStore
from mfs_roto import refine


def test_refine_removes_specks_fills_holes_and_keeps_shape():
    true = M.disc(0, 320, 180)
    dirty = true.copy()
    dirty[5:9, 300:304] = 1          # speck far from the subject
    dirty[98:101, 95:98] = 0         # pinhole inside it
    out = refine.Refiner(stabilize=0)((dirty * 255).astype(np.uint8))
    assert out[5:9, 300:304].max() == 0 and out[98:101, 95:98].min() == 1
    assert np.abs(out - true).mean() < 0.003


def test_stabiliser_cuts_flicker_without_trailing_behind_movement():
    rng = np.random.default_rng(1)
    noisy = [np.clip(M.disc(f, 320, 180) + rng.normal(0, 0.08, (180, 320)) * (M.disc(f, 320, 180) > 0), 0, 1).astype(np.float32) for f in range(20)]
    r = refine.Refiner(stabilize=0.6)
    out = [r(a) for a in noisy]
    raw, fixed = refine.matte_report(noisy)["flicker"], refine.matte_report(out)["flicker"]
    assert fixed < 0.7 * raw
    assert np.abs(out[-1] - M.disc(19, 320, 180)).mean() < 0.01


def test_roto_shape_moves_between_keyframes_and_combines():
    box = [[0.1, 0.1], [0.3, 0.1], [0.3, 0.5], [0.1, 0.5]]
    keys = [[0, box], [10, [[x + 0.5, y] for x, y in box]]]
    mid = refine.draw_shape({"keys": keys, "smooth": False}, 5, 200, 100)
    ys, xs = np.nonzero(mid > 0.5)
    assert abs(xs.mean() - 90) < 1.5 and abs(ys.mean() - 30) < 1.5
    full = np.ones((100, 200), np.float32)
    assert refine.apply_shapes(full, [{"mode": "subtract", "keys": keys, "smooth": False}], 5)[30, 90] == 0
    assert refine.apply_shapes(full * 0, [{"mode": "add", "keys": keys, "smooth": False}], 5)[30, 90] == 1
    with pytest.raises(ValueError):
        refine.draw_shape({"keys": [[0, box], [5, box[:3]]]}, 1, 10, 10)


def test_cut_out_recovers_the_true_colour_of_soft_edges():
    a = np.repeat(np.clip((np.arange(320) - 150) / 20, 0, 1)[None], 180, 0).astype(np.float32)
    fg, bg = np.array([0.9, 0.2, 0.2], np.float32), np.array([0.1, 0.7, 0.2], np.float32)
    plate = a[..., None] * fg + (1 - a[..., None]) * bg
    b = refine.clean_background(plate, a, 12)
    assert np.abs(b - bg)[:, :172].max() < 0.03
    f = refine.cut_out(plate, a, b)
    edge = (a > 0.3) & (a < 0.99)
    assert np.abs(f[edge] - fg).mean() < 0.03 < np.abs(plate[edge] - fg).mean()


@pytest.fixture(scope="module")
def person(tmp_path_factory):
    d = tmp_path_factory.mktemp("person")
    ffmpeg("-ss", 10, "-i", M.footage("head-pose-face-detection-female.mp4"), "-t", 1.5, "-an", d / "f.mp4")
    return d, conform(d / "f.mp4", d / "s1.mp4", d / "s1.wav", 30, 2160, 48000)


@pytest.mark.slow
def test_matting_accuracy_against_known_alpha(person):
    """Put a real person on a different, busy background with a known alpha, then try to recover it."""
    d, info = person
    m, err, iou = Matter(), [], []
    y, x = np.mgrid[0:432, 0:768]
    bg = np.stack([90 + 60 * np.sin(x / 40), 110 + 50 * np.sin(y / 30), 120 + 40 * np.sin((x + y) / 50)], -1)
    first = [(f, m(f)) for f in FrameReader(d / "s1.mp4", 0, 24, 30, 768, 432)]
    m.reset()
    for i, (f, a) in enumerate(first):
        t = a[..., None] / 255
        got = m((f * t + bg * (1 - t)).astype(np.uint8)) / 255
        if i >= 6:
            err.append(np.abs(got - t[..., 0]).mean())
            iou.append(((got > .5) & (t[..., 0] > .5)).sum() / ((got > .5) | (t[..., 0] > .5)).sum())
    print(f"\nalpha error {np.mean(err):.4f}, IoU {np.mean(iou):.4f}, subject coverage {(first[-1][1] > 127).mean():.3f}")
    assert np.mean(err) < 0.02 and np.mean(iou) > 0.95
    assert 0.1 < (first[-1][1] > 127).mean() < 0.6


@pytest.mark.slow
def test_matte_cache_is_reused_and_frame_accurate(person, tmp_path):
    d, info = person
    st = MatteStore(tmp_path / "m", config.load()["matting"])
    assert st.ensure("s1", d / "s1.mp4", info, 5, 25) == 20
    assert st.ensure("s1", d / "s1.mp4", info, 8, 20) == 0
    whole = list(st.read("s1", 5, 25, info))
    part = list(st.read("s1", 12, 15, info))
    assert all(np.array_equal(p, w) for p, w in zip(part, whole[7:10], strict=True))
    r = refine.Refiner()
    rep = refine.matte_report([r(a) for a in whole])
    print("\n", rep)
    assert rep["flicker"] < 0.01
