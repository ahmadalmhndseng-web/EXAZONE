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


    def test_pattern_interrupt_4s(self):
        import qa_deep as Q
        pol = Q.load_policy()
        self.assertEqual(pol["interrupt"]["max_gap_s"], 4.0)
        fps = 10

        def pic(spikes, dur=12.0, base=0.3):            # ambient motion (grain, drift) sits above the threshold
            e = [base] * int(dur * fps)
            for t in spikes:
                e[int(t * fps)] = 1.5
            return {"sample_fps": fps, "energy": e, "boundaries": []}
        flat = Q.check_interrupts(pic([2.0]), 12.0, pol)            # one burst, then 8.5 s of the same drift
        self.assertEqual(flat["status"], "warn")
        self.assertEqual(flat["items"][0]["from_s"], 2.0)
        paced = Q.check_interrupts(pic([2.0, 5.0, 8.0]), 12.0, pol)  # a change every 3 s, end card may hold
        self.assertEqual(paced["status"], "pass", paced["summary"])
        self.assertEqual(Q.visual_events(pic([]), pol), [0.0])        # ambient motion alone is no interrupt

    def test_no_linear_reveals(self):
        files = [f for f in forge.REPO.glob("*/index.html")] + list((forge.SKILL / "assets" / "templates").glob("*/index.html"))
        files.append(forge.KIT_JS)
        bad = []
        for f in files:
            src = f.read_text(encoding="utf-8")
            for m in re.finditer(r"\b(?:tl|gsap)\.(?:to|from|fromTo)\(", src):
                i, depth = m.end(), 1
                while depth and i < len(src):
                    depth += {"(": 1, ")": -1}.get(src[i], 0)
                    i += 1
                call = src[m.start():i]
                if not re.search(r'ease:\s*"(none|linear)"', call) or "repeat" in call:
                    continue
                dur = re.search(r"duration:\s*([\d.]+)", call)
                if re.search(r"opacity:\s*0(?![.\d])", call) and (not dur or float(dur.group(1)) > 0.15):
                    bad.append(f"{f.relative_to(forge.REPO)}: {call[:80]}")
        self.assertEqual(bad, [], "a fade in/out runs on linear easing")

    def test_arabic_word_split_only(self):
        self.assertRegex(KIT, r'const byChar = opts\.by === "char" && !ARABIC\.test\(text\);')
        ar = re.search(r"const ARABIC = /\[([^\]]+)\]/", KIT)
        self.assertIsNotNone(ar, "MK ARABIC range not found")
        cls = re.compile("[" + ar.group(1) + "]")
        self.assertTrue(all(cls.match(chr(c)) for c in list(range(0x0621, 0x064B)) + [0x0640, 0x0660, 0x06A4, 0x06AF]))
        self.assertIsNone(cls.match("a"))
        for f in forge.REPO.glob("*/index.html"):                   # no project splits text by character itself
            with self.subTest(f.parent.name):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r'textContent\.split\(""\)|Array\.from\(\w+\.textContent\)|SplitText')

    def test_text_clip_padding(self):
        css = (forge.REPO / "cinematic-headline" / "index.html").read_text(encoding="utf-8")
        rule = re.search(r"\.word \{([^}]*)\}", css).group(1)
        self.assertIn("background-clip: text", rule)
        pad = re.search(r"padding: (\d+)px 0 (\d+)px", rule)
        mar = re.search(r"margin: -(\d+)px \d+px -(\d+)px", rule)
        size = int(re.search(r"\.headline \{[^}]*font-size: (\d+)px", css).group(1))
        self.assertGreaterEqual(int(pad.group(1)), 0.18 * size)     # dots of ق and the hamza rise above the box
        self.assertGreaterEqual(int(pad.group(2)), 0.38 * size)     # dots under ي fall below it
        self.assertEqual((pad.group(1), pad.group(2)), (mar.group(1), mar.group(2)))   # layout unchanged

    def test_true_peak_ceiling(self):
        import json
        pol = json.loads((forge.FORGE / "config" / "qa.json").read_text(encoding="utf-8"))["loudness"]
        self.assertEqual(pol["max_true_peak_dbtp"], -1.0)
        self.assertEqual(pol["target_lufs"], -14.0)
        seen = 0
        for f in (forge.DATA / "projects").glob("*.json"):
            for r in json.loads(f.read_text(encoding="utf-8")).get("renders", []):
                if "true_peak_dbtp" in r:
                    seen += 1
                    self.assertLessEqual(r["true_peak_dbtp"], -1.0, r["path"])   # a peak above 0 dBFS clips on playback
        self.assertGreaterEqual(seen, 10)

if __name__ == "__main__":
    unittest.main()
