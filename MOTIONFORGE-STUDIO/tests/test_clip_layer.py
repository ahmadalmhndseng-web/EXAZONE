"""A finished clip as a layer: its transparency, its timing, and a sound from a file."""
import subprocess

import numpy as np
import pytest

from mfs_audio import mix
from mfs_core.errors import StudioError
from mfs_core.media import ClipReader
from mfs_timeline import timeline as T


def moving(path, *codec, n=30, w=96, h=64):
    """Red on nothing: the band of picture k is 2(k + 1) wide, half see-through on its lower half."""
    px = np.zeros((n, h, w, 4), np.uint8)
    for k in range(n):
        px[k, :, :2 * (k + 1)] = (200, 40, 30, 255)
        px[k, h // 2:, :2 * (k + 1), 3] = 128
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", "30", "-i", "-", *codec, str(path)],
                   input=px.tobytes(), check=True)
    return path


CODECS = {"prores": ("a.mov", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4444", "-colorspace", "bt709"),
          "vp9": ("a.webm", "-vf", "scale=out_color_matrix=bt709,format=yuva420p", "-c:v", "libvpx-vp9", "-crf", "10", "-b:v", "0", "-colorspace", "bt709")}
wide = lambda px: int((px[10, :, 3] > 128).sum())


@pytest.mark.parametrize("kind", CODECS)
def test_reads_any_picture_with_its_transparency_and_colour(tmp_path, kind):
    name, *codec = CODECS[kind]
    c = ClipReader(moving(tmp_path / name, *codec))
    for n in (0, 1, 2, 9, 20, 5, 29):  # in order, a jump, and back
        px = c.frame(n)
        assert abs(wide(px) - 2 * (n + 1)) <= 1, n
    assert np.abs(px[10, 20].astype(int) - (200, 40, 30, 255)).max() <= 6
    assert abs(int(px[50, 20, 3]) - 128) <= 6
    assert np.array_equal(c.frame(400), c.frame(29))  # the last picture stays
    c.close()


def test_a_clip_of_another_speed_keeps_its_length(tmp_path):
    name, *codec = CODECS["prores"]
    c = ClipReader(moving(tmp_path / name, *codec))
    for k in (0, 13, 40, 59):  # a film at 60 pictures a second
        assert abs(wide(c.at_time(k / 60)) - 2 * (k // 2 + 1)) <= 1
    assert abs(wide(ClipReader(tmp_path / name).at_time(59 / 60)) - 60) <= 1  # opened at its last picture


def film(**audio):
    tl = {**T.new(320, 180, 30, "x"), "duration_frames": 30,
          "segments": [{"source": "s1", "in": 0, "out": 30, "start": 0, "crop": [320, 180], "frame_keys": [[0, 160, 90]]}],
          "layers": [{"id": "v", "type": "video"}, {"id": "c", "type": "clip", "asset": "scene", "start": 0, "end": 1}]}
    tl["audio"].update(audio)
    return tl


def test_a_missing_file_is_named_before_rendering():
    T.validate(film(sfx=[{"t": 0.2, "asset": "ding"}]), {"s1": 30}, {"scene": {}, "ding": {}})
    with pytest.raises(StudioError, match="layer c: unknown asset 'scene'(.|\n)*unknown asset 'ding'"):
        T.validate(film(sfx=[{"t": 0.2, "asset": "ding"}]), {"s1": 30}, {})


def test_a_sound_file_starts_at_its_second(tmp_path):
    f = tmp_path / "ding.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=880:d=0.2", str(f)], check=True)
    out = mix.sfx_stem(film(sfx=[{"t": 0.5, "asset": "ding", "gain_db": 0}]), mix.SR, lambda n: f)
    loud = np.flatnonzero(np.abs(out).max(1) > 0.01)
    assert abs(loud[0] / mix.SR - 0.5) < 0.01 and abs(loud[-1] / mix.SR - 0.7) < 0.02
