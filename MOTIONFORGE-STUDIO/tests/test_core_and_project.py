import os
import shutil

import numpy as np
import pytest

import media as M
from mfs_core import jsonio, media, models, paths
from mfs_core.errors import SourceTampered, StudioError
from mfs_project.project import Project


def test_colour_survives_encode_and_decode(tmp_path):
    img = np.zeros((64, 192, 3), np.uint8)
    img[:, :64], img[:, 64:128], img[:, 128:] = (200, 40, 40), (40, 180, 60), (50, 60, 210)
    with media.FrameWriter(tmp_path / "c.mp4", 192, 64, 30, crf=4) as w:
        for _ in range(5):
            w.write(img)
    out = list(media.FrameReader(tmp_path / "c.mp4", 2, 4, 30, 192, 64))
    assert len(out) == 2
    for x in (32, 96, 160):
        assert np.abs(out[0][32, x].astype(int) - img[32, x]).max() <= 3


def test_reader_returns_exactly_the_requested_frames(tmp_path):
    with media.FrameWriter(tmp_path / "n.mp4", 64, 64, 30, crf=4) as w:
        for i in range(40):
            w.write(np.full((64, 64, 3), 20 + i * 5, np.uint8))
    got = [int(round((f.mean() - 20) / 5)) for f in media.FrameReader(tmp_path / "n.mp4", 17, 23, 30, 64, 64)]
    assert got == list(range(17, 23))


def test_reader_reports_missing_frames(tmp_path):
    M.synthetic_clip(tmp_path / "a.mp4", frames=10)
    with pytest.raises(StudioError, match="expected"):
        list(media.FrameReader(tmp_path / "a.mp4", 0, 30, 30, 320, 180))


def test_source_vault_is_a_verified_read_only_copy(tmp_path):
    src = M.synthetic_clip(tmp_path / "my clip.mp4", frames=10)
    before = (jsonio.file_sha256(src), src.stat().st_mtime_ns)
    p = Project.create(tmp_path / "p")
    sid = p.add_source(src)
    vault = p.path(p.source(sid)["file"])
    assert jsonio.file_sha256(vault) == before[0]
    assert not vault.stat().st_mode & 0o222
    assert (jsonio.file_sha256(src), src.stat().st_mtime_ns) == before
    assert p.verify_sources()[0]["original"] == "unchanged"


def test_tampering_with_the_vault_or_original_is_detected(tmp_path):
    src = M.synthetic_clip(tmp_path / "a.mp4", frames=10)
    p = Project.create(tmp_path / "p")
    vault = p.path(p.source(p.add_source(src))["file"])
    os.chmod(vault, 0o644)
    good = vault.read_bytes()
    vault.write_bytes(good + b"x")
    with pytest.raises(SourceTampered, match="Vault"):
        p.verify_sources()
    vault.write_bytes(good)
    with open(src, "ab") as f:
        f.write(b"x")
    with pytest.raises(SourceTampered, match="Original"):
        p.verify_sources()


def test_state_machine_and_path_guard(tmp_path):
    p = Project.create(tmp_path / "p")
    with pytest.raises(StudioError):
        p.advance("exported")
    with pytest.raises(StudioError):
        p.path("..", "x")
    with pytest.raises(StudioError):
        Project.create(tmp_path / "p")
    p.advance("analyzed")
    assert Project(tmp_path / "p").state == "analyzed"


def test_corrupt_model_download_is_rejected(tmp_path, monkeypatch):
    fake = tmp_path / "bad.onnx"
    fake.write_bytes(b"not a model")
    monkeypatch.setattr(paths, "MODELS", tmp_path / "models")
    monkeypatch.setitem(models.REGISTRY, "blazeface", {**models.REGISTRY["blazeface"], "url": fake.as_uri()})
    with pytest.raises(StudioError, match="checksum"):
        models.get("blazeface")
    assert not models.is_installed("blazeface")
    shutil.rmtree(tmp_path / "models")


def test_a_saved_project_opens_as_it_was(tmp_path):
    from mfs_core import pipeline
    from mfs_footage.analyze import working_copy
    p = Project.create(tmp_path / "p")
    p.add_source(M.synthetic_clip(tmp_path / "a.mp4"))
    working_copy(p, "s1")
    jsonio.save(p.path("analysis", "s1.json"), {"words": ["مرحبا"]})
    jsonio.save(p.path("timeline.json"), {"x": 1})
    p.path("renders", "big.mp4").write_bytes(b"0" * 1000)
    file = pipeline.save(p)
    with pytest.raises(StudioError, match="already exists"):
        pipeline.save(p)
    q = pipeline.open_saved(file, tmp_path / "q")
    assert q.data == p.data and not q.path("renders", "big.mp4").exists()
    for f in ("timeline.json", "analysis/s1.json", "work/s1.mp4", "work/s1.wav", q.data["sources"][0]["file"]):
        assert q.path(f).read_bytes() == p.path(f).read_bytes(), f
    assert not os.stat(q.path(q.data["sources"][0]["file"])).st_mode & 0o222
    with pytest.raises(StudioError, match="not empty"):
        pipeline.open_saved(file, tmp_path / "q")


def test_a_damaged_or_foreign_file_is_not_opened(tmp_path):
    import zipfile

    from mfs_core import pipeline
    p = Project.create(tmp_path / "p")
    p.add_source(M.synthetic_clip(tmp_path / "a.mp4"))
    good = pipeline.save(p)
    bad = tmp_path / "bad.mfs"
    with zipfile.ZipFile(good) as a, zipfile.ZipFile(bad, "w") as b:
        for n in a.namelist():
            b.writestr(n, a.read(n)[:-9] if n.startswith("sources/") else a.read(n))
    with pytest.raises(StudioError, match="damaged"):
        pipeline.open_saved(bad, tmp_path / "q")
    for name in ("sources/../../out.txt", "/out.txt", "run.sh"):
        with zipfile.ZipFile(bad, "w") as b:
            b.writestr("project.json", "{}")
            b.writestr(name, "x")
        with pytest.raises(StudioError, match="not a saved project"):
            pipeline.open_saved(bad, tmp_path / "q")
    (tmp_path / "text.mfs").write_text("hello")
    with pytest.raises(StudioError, match="not a saved project"):
        pipeline.open_saved(tmp_path / "text.mfs", tmp_path / "q")
    assert not (tmp_path / "q").exists() and not (tmp_path / "out.txt").exists()
