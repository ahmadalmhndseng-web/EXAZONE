"""The final in 4K: twice the size with type and drawings drawn anew, not enlarged."""
import cv2
import numpy as np
import pytest

import e2e
from mfs_core import pipeline
from mfs_core.media import FrameReader, probe
from mfs_qc import checks
from mfs_render import render as R
from mfs_review import review
from mfs_timeline import timeline as T


def test_the_short_side_of_a_4k_final_is_2160():
    at = lambda w, h, size: R.final_width({"w": w, "h": h}, size)
    assert at(1080, 1920, "hd") == 1080 and at(1080, 1920, "4k") == 2160
    assert at(1920, 1080, "4k") == 3840 and at(1080, 1080, "4k") == 2160 and at(1080, 1350, "4k") == 2160
    assert at(2160, 3840, "4k") == 2160  # never smaller than the film itself


@pytest.mark.slow
def test_a_4k_final_is_drawn_at_that_size(tmp_path):
    p = e2e.fresh(tmp_path, style="minimal", headline="سر التسويق", max_duration=1)
    pipeline.edit(p)
    pipeline.preview(p)
    review.approve(p, "Test Reviewer", "approved for the test")
    facts, report = pipeline.export(p, package=False, size="4k")
    e2e.keep_mattes(p)
    i = probe(facts["file"])
    assert report["ok"] and (i["width"], i["height"], i["codec"]) == (2160, 3840, "h264")
    tl = T.Document(p).load()
    assert not checks.run(p, tl, facts["file"], final=True)["ok"]  # the normal size was expected
    n = tl["duration_frames"] // 2
    big = next(iter(FrameReader(facts["file"], n, n + 1, 30, 2160, 3840)))
    hd = R.Renderer(p, tl).still(n)
    small = cv2.resize(big, (1080, 1920), interpolation=cv2.INTER_AREA)
    assert np.abs(cv2.GaussianBlur(small.astype(np.float32) - hd, (0, 0), 6)).mean() < 2  # the same picture
    bite = lambda px: np.abs(cv2.Laplacian(cv2.cvtColor(px, cv2.COLOR_RGB2GRAY), cv2.CV_32F)).mean()
    assert bite(big) > 1.15 * bite(cv2.resize(hd, (2160, 3840), interpolation=cv2.INTER_CUBIC))  # finer than the enlarged one
