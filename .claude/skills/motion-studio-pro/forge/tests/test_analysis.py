"""Phase 4: reference intake + video analysis, checked against videos whose truth we know.

1. A synthetic clip made by ffmpeg (known cuts, colours, 120 BPM click) - exact, platform independent.
2. Our own renders, whose hits/SFX/bpm are in events.js (slow; FORGE_FAST=1 skips).
"""
import io, os, shutil, subprocess, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, analysis as A  # noqa: E402

SLOW = not os.environ.get("FORGE_FAST")
HAVE_FFMPEG = bool(shutil.which("ffmpeg"))
COLOURS = [("red", "#FF0000", 2.0), ("0x1E40AF", "#1E40AF", 1.5), ("white", "#FFFFFF", 2.5), ("0x16A34A", "#16A34A", 2.0)]


def make_clip(path: Path) -> list[float]:
    """Four flat colour shots + a 120 BPM click track. Returns the cut times."""
    ins, cuts, t = [], [], 0.0
    for c, _, d in COLOURS:
        ins += ["-f", "lavfi", "-i", f"color=c={c}:s=180x320:r=30:d={d}"]
        t += d; cuts.append(round(t, 2))
    dur = t
    ins += ["-f", "lavfi", "-i", f"aevalsrc='0.8*sin(2*PI*90*t)*exp(-40*mod(t,0.5))':s=44100:d={dur}"]
    n = len(COLOURS)
    fc = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-map", f"{n}:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)], check=True)
    return cuts[:-1]


def hex_dist(a: str, b: str) -> int:
    return max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5))


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
class Synthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory(dir=forge.REPO)      # inside the repo so paths are repo-relative
        cls.clip = Path(cls.td.name) / "synthetic.mp4"
        cls.cuts = make_clip(cls.clip)
        cls.rec = A.analyse(cls.clip, rid="va-synthetic", subject={"kind": "reference", "id": "synthetic"},
                            out_dir=Path(cls.td.name) / "out", rel=forge.rel, now=forge.now())

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_record_is_valid(self):
        self.assertEqual(forge.validate_record(self.rec), [])

    def test_hard_cuts_found_exactly(self):
        found = [s["start"] for s in self.rec["shots"][1:]]
        self.assertEqual(len(found), len(self.cuts), found)
        for want, got in zip(self.cuts, found):
            self.assertLessEqual(abs(want - got), 0.15, (want, got))
        self.assertTrue(all(s.get("boundary") == "cut" for s in self.rec["shots"][1:]))

    def test_palette_recovers_the_colours(self):
        for _, hx, _ in COLOURS:
            self.assertTrue(any(hex_dist(hx, p) <= 12 for p in self.rec["palette"]), (hx, self.rec["palette"]))

    def test_palette_shares_follow_durations(self):
        share = dict(zip(self.rec["palette"], self.rec["palette_share"]))
        white = max((s for p, s in share.items() if hex_dist(p, "#FFFFFF") <= 12), default=0)
        self.assertAlmostEqual(white, 2.5 / 8.0, delta=0.05)

    def test_tempo(self):
        self.assertEqual(self.rec["audio"].get("bpm"), 120.0)

    def test_flat_shots_have_no_motion(self):
        self.assertLess(self.rec["motion"]["mean"], 1.0)

    def test_artifacts_written(self):
        out = Path(self.td.name) / "out"
        self.assertTrue((out / "keyframes.png").stat().st_size > 500)
        self.assertTrue((out / "curves.json").exists())


class Intake(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(dir=forge.REPO)
        root = Path(self.td.name)
        self.patches = [mock.patch.object(forge, "DATA", root / "data"), mock.patch.object(forge, "REFS", root / "refs"),
                        mock.patch.object(forge, "ANALYSIS", root / "analysis")]
        for p in self.patches:
            p.start()
        self.src = root / "inbox" / "My Reference.mp4"
        self.src.parent.mkdir()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.td.cleanup()

    def test_add_copies_never_moves_and_dedupes(self):
        self.src.write_bytes(b"not really a video, just bytes")
        before = forge.sha256(self.src)
        rec, created = forge.ref_add(self.src)
        self.assertTrue(created)
        self.assertTrue(self.src.exists())
        self.assertEqual(forge.sha256(self.src), before)                 # source untouched
        self.assertEqual(forge.sha256(forge.REPO / rec["path"]), before)
        self.assertEqual(rec["license"]["usage"], "study_only")          # default: study only
        self.assertEqual(rec["status"], "pending")
        self.assertEqual(forge.validate_record(rec), [])
        rec2, created2 = forge.ref_add(self.src)
        self.assertFalse(created2)
        self.assertEqual(rec2["id"], rec["id"])

    def test_unsupported_type_refused(self):
        bad = self.src.with_suffix(".exe"); bad.write_bytes(b"x")
        with self.assertRaises(SystemExit):
            forge.ref_add(bad)

    @unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg")
    def test_batch_analyses_pending_video_and_marks_it(self):
        make_clip(self.src)
        rec, _ = forge.ref_add(self.src, usage="owned_by_user")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(forge.main(["batch", "--refs"]), 0)
        ref = forge.read_json(forge.DATA / "references" / f"{rec['id']}.json")
        self.assertEqual(ref["status"], "analysed")
        va = forge.read_json(forge.DATA / "video_analysis" / f"{ref['analysis_id']}.json")
        self.assertEqual(va["subject"], {"kind": "reference", "id": rec["id"]})
        self.assertEqual(va["source_sha256"], rec["sha256"])

    def test_reference_media_is_never_committed(self):
        if not shutil.which("git"):
            self.skipTest("git")
        for p in ("refs/files/x.mp4", "analysis/va-x/keyframes.png"):
            r = subprocess.run(["git", "check-ignore", "-q", forge.rel(FORGE_DIR) + "/" + p], cwd=forge.REPO)
            self.assertEqual(r.returncode, 0, p)


@unittest.skipUnless(SLOW and HAVE_FFMPEG, "slow: analyses every render")
class Calibration(unittest.TestCase):
    """Accuracy on our own renders (ground truth = events.js). Thresholds are the measured level minus a margin."""

    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory(dir=forge.REPO)
        cls.rows = {}
        with mock.patch.object(forge, "DATA", Path(cls.td.name) / "data"), \
             mock.patch.object(forge, "ANALYSIS", Path(cls.td.name) / "analysis"):
            for pid in ("motion-ad", "talabatey-ad", "talabatey-family", "dar-coffee-demo", "ac-filter"):
                v = sorted((forge.REPO / pid / "renders").glob("*.mp4"))[0]
                rec = forge.analyse_video(v, {"kind": "project", "id": pid}, forge._analysis_id(pid, v.stem))
                cls.rows[pid] = (rec, forge.calibration(rec, forge.ground_truth(forge.REPO / pid)))

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_transition_recall_and_precision(self):
        for pid in ("motion-ad", "talabatey-ad", "talabatey-family"):
            with self.subTest(pid):
                cal = self.rows[pid][1]
                self.assertGreaterEqual(cal["recall"], 0.75, cal)
                self.assertGreaterEqual(cal["precision"], 0.9, cal)
        cal = self.rows["dar-coffee-demo"][1]          # its first hit (0.62 s) is inside the 0.4 s blind start
        self.assertGreaterEqual(cal["recall"], 0.6, cal)
        self.assertGreaterEqual(cal["precision"], 0.7, cal)

    def test_tempo_exact_on_drum_beds(self):
        for pid in ("motion-ad", "talabatey-ad", "talabatey-family", "dar-coffee-demo"):
            with self.subTest(pid):
                self.assertEqual(self.rows[pid][1].get("bpm_error"), 0.0)

    def test_unknown_rather_than_wrong_on_voice_led_bed(self):
        self.assertNotIn("bpm", self.rows["ac-filter"][0]["audio"])     # true 96 BPM is masked by the voice

    def test_loudness_matches_qa(self):
        lufs = self.rows["ac-filter"][0]["audio"]["integrated_lufs"]
        self.assertAlmostEqual(lufs, -14.5, delta=0.2)


if __name__ == "__main__":
    unittest.main()
