import cv2
import numpy as np
import pytest

import media as M
from mfs_core import config
from mfs_core.media import FrameReader, FrameWriter, ffmpeg
from mfs_footage.conform import conform
from mfs_isolation import room
from mfs_isolation.matting import FineStore, Matter, MatteStore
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


def shop(n=16, shake=0):
    """Someone who sways before a shelf: the room, the frames and the true mattes."""
    rng = np.random.default_rng(3)
    back = np.full((270, 200, 3), 200, np.float32)
    back[60:75], back[150:160], back[:, 90:96] = (120, 80, 40), (60, 60, 70), (150, 190, 230)
    if shake:  # a shelf full of goods
        back = cv2.resize(rng.uniform(20, 230, (27, 20, 3)).astype(np.float32), (200, 270), interpolation=cv2.INTER_NEAREST)
    frames, true = [], []
    for i in range(n):
        x, a = 100 + round(45 * np.sin(i * 1.3)), np.zeros((270, 200), np.float32)
        cv2.circle(a, (x, 90), 28, 1.0, -1)
        cv2.rectangle(a, (x - 34, 125), (x + 34, 270), 1.0, -1)
        a = cv2.GaussianBlur(a, (0, 0), 1.0)
        b = np.roll(back, rng.integers(-shake, shake + 1, 2) if shake else (0, 0), (0, 1))
        frames.append(np.clip(b * (1 - a[..., None]) + np.float32([50, 35, 40]) * a[..., None] + rng.normal(0, 1.5, b.shape), 0, 255).astype(np.uint8))
        true.append((a * 255).astype(np.uint8))
    return back, frames, true


def test_the_empty_room_is_found_behind_someone_who_sways_and_not_with_a_moving_camera():
    back, frames, true = shop()
    pic, sure = room.empty(frames, true)
    assert (sure > 0.5).mean() > 0.6 and np.abs(pic - back)[sure > 0.5].mean() < 3
    assert room.empty(frames[:6], true[:6]) is None
    assert room.empty(shop(shake=25)[1], true) is None


def test_what_looks_like_the_room_is_taken_off_the_edge_and_the_person_stays():
    back, frames, true = shop()
    got = room.empty(frames, true)
    halo = np.maximum(true[3], (cv2.dilate(true[3], np.ones((15, 15), np.uint8)) * 0.55).astype(np.uint8))  # a wide half-transparent rim of the shop
    out = room.clean(frames[3], halo, got)
    solid, rim = true[3] > 250, (true[3] == 0) & (halo > 100)
    assert rim.sum() > 1000 and out[rim].mean() < 0.12 * halo[rim].mean() and out[solid].min() > 240


def test_scraps_and_single_frame_flicker_go_and_a_hand_stays():
    a = np.zeros((1080, 600), np.uint8)
    cv2.circle(a, (300, 500), 180, 255, -1)
    cv2.circle(a, (80, 300), 45, 255, -1)  # a hand held away from the body
    b = a.copy()
    cv2.circle(b, (550, 900), 6, 255, -1)  # a speck, in one frame only
    cv2.line(b, (300, 320), (300, 200), 255, 3)
    out = room.tidy([a, b, a], 1080)[1]
    assert out[900, 550] == 0 and out[230, 300] == 0 and out[500, 300] == 255 and out[300, 80] == 255
    scrap = a.copy()
    cv2.line(scrap, (480, 500), (590, 500), 255, 3)
    assert room.tidy([scrap] * 3, 1080)[1][500, 560] == 0


@pytest.mark.slow
def test_the_fine_mattes_agree_with_the_usual_ones_and_are_kept(person, tmp_path):
    d, info = person
    st = FineStore(tmp_path / "m", config.load()["matting"])
    assert st.ensure("s1", d / "s1.mp4", info, 5, 25) == 20 and st.ensure("s1", d / "s1.mp4", info, 8, 20) == 0
    fine, usual = (np.stack(list(q.read("s1", 5, 25, info))) > 127 for q in (st, st.coarse))
    assert (tmp_path / "m-fine" / "room_s1.npz").exists()
    assert (fine & usual).sum() / (fine | usual).sum() > 0.93
