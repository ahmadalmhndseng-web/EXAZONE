import shutil

import cv2
import numpy as np
import pytest

import e2e
from mfs_core import jsonio, pipeline
from mfs_core.errors import ApprovalRequired, SourceTampered, StudioError
from mfs_core.media import FrameReader, probe
from mfs_render.render import Renderer
from mfs_review import review
from mfs_timeline import timeline as T

pytestmark = pytest.mark.slow


def test_from_footage_to_approved_export(tmp_path):
    p = e2e.fresh(tmp_path, style="viral", headline="سر التسويق", max_duration=4)
    before = {s["file"]: jsonio.file_sha256(p.path(s["file"])) for s in p.data["sources"]}
    with pytest.raises(StudioError):
        pipeline.export(p)
    tl, _ = pipeline.edit(p)
    assert T.behind(tl) and any(x["id"] == "hero-1" for x in tl["layers"] if x["id"] in T.behind(tl))
    with pytest.raises(ApprovalRequired):
        pipeline.export(p)
    d, report = pipeline.preview(p)
    assert report["ok"], report
    assert all((d / f).stat().st_size > 1000 for f in ("preview.mp4", "frames.jpg", "index.html"))
    with pytest.raises(ApprovalRequired):  # a preview is not an approval
        pipeline.export(p)
    with pytest.raises(StudioError, match="person"):
        review.approve(p, "Claude", "looks good")
    review.request_changes(p, "Test Reviewer", "make it orange")
    with pytest.raises(ApprovalRequired, match="orange"):
        pipeline.export(p)
    pipeline.change(p, lambda t: T.set_value(t, "hero-1", "color", "#ff8800"), "orange")
    with pytest.raises(StudioError, match="edited after"):  # cannot approve something that was not shown
        review.approve(p, "Test Reviewer", "ok")
    pipeline.preview(p)
    review.approve(p, "Test Reviewer", "approved for the test")
    facts, report = pipeline.export(p)
    assert report["ok"] and p.state == "exported"
    e2e.keep_mattes(p)

    out = probe(facts["file"])
    assert (out["width"], out["height"], out["fps"], out["codec"]) == (1080, 1920, 30.0, "h264")
    assert {s["file"]: jsonio.file_sha256(p.path(s["file"])) for s in p.data["sources"]} == before
    _check_final_matches_and_layers_restack(p, facts)

    pipeline.change(p, lambda t: T.set_value(t, "hero-1", "size", 90), "smaller")
    with pytest.raises(ApprovalRequired):  # an approval covers one version only
        pipeline.export(p)
    pipeline.change(p, lambda t: T.set_value(t, "hero-1", "size", jsonio.load(p.path("package", "timeline.json"))["layers"][[x["id"] for x in t["layers"]].index("hero-1")]["size"]), "back")
    assert review.require_approval(p, T.Document(p).load())  # the approved version is approved again when restored


def _rgba(path, f, w, h):
    import subprocess
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{f}),scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgba",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 4).astype(np.float32) / 255


def _psnr(a, b):
    return 10 * np.log10(1 / np.mean((a - b) ** 2))


def _check_final_matches_and_layers_restack(p, facts):
    """Stack the exported ProRes layers the way an editor would and compare with the studio's own picture."""
    tl = T.Document(p).load()
    r = Renderer(p, tl)
    for f in (30, tl["duration_frames"] - 6):
        direct = r.still(f).astype(np.float32) / 255
        final = next(iter(FrameReader(facts["file"], f, f + 1, 30, 1080, 1920))).astype(np.float32) / 255
        stacked = None
        for label, file, a, b in facts["package"]["layers"]:
            if a <= f < b:
                x = _rgba(p.path("package", file), f - a, 1080, 1920)
                stacked = x[..., :3] if label == "plate" else stacked * (1 - x[..., 3:]) + x[..., :3] * x[..., 3:]
        print(f"\nframe {f}: final {_psnr(direct, final):.1f} dB, re-stacked layers {_psnr(direct, stacked):.1f} dB")
        assert _psnr(direct, final) > 36 and _psnr(direct, stacked) > 34
    assert (p.path("package", "timeline.xml")).exists()


def test_chunked_rendering_equals_continuous_rendering(tmp_path):
    p = e2e.fresh(tmp_path, style="viral", headline="سر التسويق", max_duration=3)
    tl, _ = pipeline.edit(p)
    r = Renderer(p, tl, 540)
    r.prepare()
    e2e.keep_mattes(p)
    whole = list(r.frames(0, 50))
    late = list(Renderer(p, tl, 540).frames(37, 50))
    assert max(np.abs(a.astype(int) - b).max() for a, b in zip(whole[37:], late, strict=True)) <= 6


def test_moving_text_between_behind_and_front_changes_only_what_the_person_covers(tmp_path):
    p = e2e.fresh(tmp_path, style="minimal", headline="سر التسويق", max_duration=3)
    tl, _ = pipeline.edit(p)
    tl = T.set_value(tl, "person", "shadow", 0)
    behind = Renderer(p, tl, 540)
    behind.prepare()
    a = behind.still(40).astype(int)
    b = Renderer(p, T.reorder(tl, "hero-1", "front"), 540).still(40).astype(int)
    alpha = next(iter(behind.plates(40, 41, force_matte=True)))[2]
    changed = np.abs(a - b).max(2) > 24
    assert changed.sum() > 100
    assert alpha[changed].mean() > 0.6 and changed[alpha < 0.01].mean() < 1e-3


def test_tampered_source_stops_everything(tmp_path):
    p = e2e.fresh(tmp_path, style="minimal", max_duration=2)
    f = p.path(p.data["sources"][0]["file"])
    f.chmod(0o644)
    with open(f, "ab") as h:
        h.write(b"x")
    with pytest.raises(SourceTampered):
        pipeline.analyze(p)


def test_failed_quality_control_blocks_approval(tmp_path):
    p = e2e.fresh(tmp_path, style="minimal", headline="سر التسويق", max_duration=2)
    pipeline.edit(p)
    pipeline.change(p, lambda t: T.set_value(t, "hero-1", "x", 1000), "push text off screen")
    _, report = pipeline.preview(p)
    assert not report["ok"] and report["items"][0]["check"] == "text in frame"
    with pytest.raises(StudioError, match="Quality control failed"):
        review.approve(p, "Test Reviewer", "ok")
    shutil.rmtree(p.root)
    cv2.setNumThreads(0)
