"""Executable checks behind knowledge candidates. Each test proves one rule against real code or a real
delivered project; a candidate's executability check is exactly one of these tests."""
import json, math, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge  # noqa: E402

KIT = forge.KIT_JS.read_text(encoding="utf-8")


def hfov(vfov_deg: float, aspect: float = 9 / 16) -> float:
    return math.degrees(2 * math.atan(math.tan(math.radians(vfov_deg) / 2) * aspect))


def browser() -> bool:
    node = shutil.which("node")
    return bool(node) and subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode == 0


class Rules(unittest.TestCase):
    def test_portrait_fov_3d(self):
        self.assertAlmostEqual(hfov(40), 23.1, delta=0.1)    # fov 40 in 9:16 leaves ~23 deg horizontally
        self.assertAlmostEqual(hfov(50), 29.4, delta=0.1)    # 45-50 buys 13-27 % more width
        html = (forge.REPO / "ac-filter-3d" / "index.html").read_text(encoding="utf-8")
        fovs = [int(m) for m in re.findall(r"K\([^\n]*?\[[^\]]*\],\s*\[[^\]]*\],\s*(\d+)", html)]
        self.assertGreaterEqual(len(fovs), 8)
        self.assertTrue(45 <= fovs[0] <= 50, fovs[0])       # the establishing wide follows the rule
        self.assertTrue(all(36 <= f <= 50 for f in fovs), fovs)

    def test_caption_floor(self):
        m = re.search(r"const need = \(n\) => ([\d.]+) \+ ([\d.]+) \* n;", KIT)
        self.assertIsNotNone(m, "MK.captions readability floor not found")
        a, b = float(m.group(1)), float(m.group(2))
        self.assertEqual((a, b), (0.4, 0.25))
        for n in range(1, 9):                                 # always clears the HyperFrames line_unread floor
            self.assertGreaterEqual(a + b * n, 0.375 + 0.225 * n)

    def test_hide_world_under_endcard(self):
        for f in (forge.SKILL / "assets" / "templates" / "vo-explainer" / "index.html", forge.REPO / "ac-filter" / "index.html"):
            with self.subTest(f.parent.name):
                src = f.read_text(encoding="utf-8")
                self.assertRegex(src, r'tl\.set\("#world[^"]*",\s*\{\s*visibility:\s*"hidden"\s*\},\s*tE')

    @unittest.skipUnless(browser(), "needs node + playwright")
    def test_textin_slam_return_time(self):
        with tempfile.TemporaryDirectory() as td:
            job, out = Path(td) / "j.json", Path(td) / "o.json"
            job.write_text(json.dumps({"gsap": str(forge.GSAP_JS), "kit": str(forge.KIT_JS), "items": [
                {"id": "slam", "call": 'MK.textIn(tl,"#t",1,{style:"slam"})', "probe": "#t *"}]}), encoding="utf-8")
            subprocess.run([shutil.which("node"), str(FORGE_DIR / "tools" / "verify_motion.cjs"), str(job), str(out)], check=True)
            r = json.loads(out.read_text(encoding="utf-8"))["slam"]
        actual, claimed = r["duration"] - 1, r["end"] - 1
        self.assertAlmostEqual(actual, 0.5, delta=0.02)       # 3 words: 2 x 0.09 + 0.32
        self.assertAlmostEqual(claimed - actual, 0.38, delta=0.02)


if __name__ == "__main__":
    unittest.main()
