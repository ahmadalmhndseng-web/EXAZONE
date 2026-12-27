"""Taking a reference video apart: shots, transitions, camera and what appears, on a video whose edit is known."""
import cv2
import numpy as np
import pytest

from mfs_core import study as S
from mfs_core.media import FrameWriter

W, H, FPS = 360, 640, 30


def place(seed):
    """A detailed picture larger than the frame, different for every seed."""
    r = np.random.default_rng(seed)
    x = cv2.resize(r.integers(0, 255, (24, 16, 3), np.uint8), (900, 1400), interpolation=cv2.INTER_CUBIC)
    for _ in range(260):
        a, b = r.integers(0, 860), r.integers(0, 1360)
        cv2.rectangle(x, (int(a), int(b)), (int(a + r.integers(8, 60)), int(b + r.integers(8, 60))), tuple(int(v) for v in r.integers(0, 255, 3)), -1)
    return x


def shoot(img, zoom=1.0, x=450, y=700):
    m = np.float32([[zoom, 0, W / 2 - zoom * x], [0, zoom, H / 2 - zoom * y]])
    return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_AREA)


@pytest.fixture(scope="module")
def known(tmp_path_factory):
    """0-39 still, then a 1.5x zoom in frames 15-25; 40 hard cut, a card appears at 55; 80 white flash to a new place; 120 whip to another."""
    d = tmp_path_factory.mktemp("study")
    a, b, c, e = (place(i) for i in range(4))
    with FrameWriter(d / "ref.mp4", W, H, FPS) as out:
        for i in range(160):
            if i < 40:
                f = shoot(a, 1.5 ** np.clip((i - 15) / 10, 0, 1))
            elif i < 80:
                f = shoot(b)
                if i >= 55:
                    f[60:200, 40:320] = (250, 210, 40)
                f = np.clip(f + max(0, i - 74) * 45.0, 0, 255).astype(np.uint8)
            elif i < 120:
                f = shoot(c)
                f = np.clip(f + max(0, 84 - i) * 45.0, 0, 255).astype(np.uint8)
            else:
                f = shoot(e)
            if abs(i - 119.5) < 4:
                f = cv2.blur(f, (121, 1))
            out.write(f)
    return d, S.study(d / "ref.mp4", d / "out")


def test_shots_and_transitions_are_found(known):
    r = known[1]
    assert [x["from"] for x in r["shots"]] == pytest.approx([0, 40, 80, 120], abs=2) and len(r["shots"]) == 4
    assert [x["enters_by"]["kind"] for x in r["shots"][1:]] == ["hard cut", "burn to white", "sideways whip"]


def test_the_zoom_is_measured(known):
    first, second = known[1]["shots"][:2]
    zoom = [m for m in first["camera"] if m["move"] == "zoom"]
    assert len(zoom) == 1 and zoom[0]["amount"] == pytest.approx(1.5, abs=0.05)
    assert abs(zoom[0]["from"] - 16) <= 2 and abs(zoom[0]["to"] - 25) <= 2
    assert not [m for m in second["camera"] if m["to"] < 74]


def test_what_appears_is_timed_and_placed(known):
    hit = [c for c in known[1]["changes"] if abs(c["from"] - 55) <= 1]
    assert hit and hit[0]["box"] == pytest.approx([40 / W, 60 / H, 320 / W, 200 / H], abs=0.13)


def test_every_frame_is_laid_out(known):
    d, r = known
    assert r["frames"] == 160 and r["sheets"] == 4 and len(list((d / "out").glob("frames-*.jpg"))) == 4
    assert "Shot 4" in (d / "out" / "study.md").read_text()
