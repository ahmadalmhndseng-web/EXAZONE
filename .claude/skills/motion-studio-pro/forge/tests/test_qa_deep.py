"""Phase 8: deep QA. Pure checks on synthetic data, ffmpeg detectors on clips with known defects,
and the layout probe on a tiny HyperFrames-shaped page with known text placement and timing."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, qa_deep as Q  # noqa: E402

POL = Q.load_policy()
HAVE_FFMPEG = bool(shutil.which("ffmpeg"))


def _have_playwright() -> bool:
    node = shutil.which("node")
    return bool(node) and subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode == 0


def layout(samples):
    return {"ok": True, "duration": samples[-1]["t"], "samples": samples}


def blk(i, x, y, w, h, words=2, o=1.0, text="نص"):
    return {"id": i, "text": text, "words": words, "x": x, "y": y, "w": w, "h": h, "o": o}


class Policy(unittest.TestCase):
    def test_policy_valid(self):
        self.assertEqual(forge.validate_record(POL), [])

    def test_policy_uses_approved_caption_rule(self):
        rule = json.loads((forge.DATA / "knowledge" / "approved" / "caption-readability-floor.json").read_text(encoding="utf-8"))
        self.assertEqual(POL["readability"]["rule"], rule["id"])
        self.assertEqual((POL["readability"]["base_s"], POL["readability"]["per_word_s"]), (0.4, 0.25))

    def test_bad_policy_rejected(self):
        bad = json.loads(json.dumps(POL)); bad["safe_zones"]["9:16"]["top"] = 0.9
        self.assertTrue(forge.validate_record(bad))


class PureChecks(unittest.TestCase):
    def test_safe_zone(self):
        W, H = 1080, 1920
        lay = layout([{"t": 0.0, "blocks": [blk("ok", 200, 600, 600, 100), blk("top", 200, 50, 600, 100),
                                             blk("btm", 200, 1700, 600, 100), blk("faint", 200, 50, 600, 100, o=0.2),
                                             blk("edge", -50, 50, 600, 100)]}])
        c = Q.check_safe_zone(lay, W, H, POL)
        self.assertEqual(c["status"], "warn")
        self.assertEqual({(i["block"], i["zone"]) for i in c["items"]}, {("top", "top"), ("btm", "bottom")})

    def test_safe_zone_clean(self):
        lay = layout([{"t": 0.0, "blocks": [blk("ok", 200, 600, 600, 100)]}])
        self.assertEqual(Q.check_safe_zone(lay, 1080, 1920, POL)["status"], "pass")

    def test_readability(self):
        step = POL["layout"]["step_s"]
        samples = []
        for i in range(31):                                  # 0..3 s
            t = round(i * step, 3); bl = []
            if 0.5 <= t < 0.8: bl.append(blk("short", 100, 600, 400, 80, words=3))    # 0.3 s for 3 words: too short
            if 1.0 <= t < 2.2: bl.append(blk("long", 100, 600, 400, 80, words=3))     # 1.2 s: enough (needs 1.15)
            if t >= 2.8: bl.append(blk("end", 100, 600, 400, 80, words=9))            # still on at the end: not judged
            samples.append({"t": t, "blocks": bl})
        c = Q.check_readability(layout(samples), POL)
        self.assertEqual(c["status"], "warn")
        self.assertEqual([i["block"] for i in c["items"]], ["short"])
        self.assertAlmostEqual(c["items"][0]["need_s"], 1.15)

    def test_black(self):
        self.assertEqual(Q.check_black([], 10, POL)["status"], "pass")
        self.assertEqual(Q.check_black([(9.9, 10.0)], 10, POL)["status"], "pass")      # fade out
        self.assertEqual(Q.check_black([(0.0, 0.5)], 10, POL)["status"], "fail")       # black opening
        self.assertEqual(Q.check_black([(4.0, 4.15)], 10, POL)["status"], "warn")      # dip inside a transition
        self.assertEqual(Q.check_black([(4.0, 5.0)], 10, POL)["status"], "fail")

    def test_freeze_and_silence(self):
        self.assertEqual(Q.check_freeze([(7.0, None)], 10, POL)["status"], "pass")      # end card hold
        self.assertEqual(Q.check_freeze([(3.0, 6.0)], 10, POL)["status"], "warn")
        self.assertEqual(Q.check_silence([(8.5, None)], 10, POL, True)["status"], "pass")
        self.assertEqual(Q.check_silence([(3.0, 4.5)], 10, POL, True)["status"], "warn")
        self.assertEqual(Q.check_silence([], 10, POL, False)["status"], "fail")

    def test_hook(self):
        import numpy as np
        moving = {"frame0_contrast": 0.2, "energy": np.r_[0, 0, 0.3, 0.3], "boundaries": [], "sample_fps": 10}
        self.assertEqual(Q.check_hook(moving, POL, {})[1], 10)
        blank = dict(moving, frame0_contrast=0.0)
        self.assertEqual(Q.check_hook(blank, POL, {})[0]["status"], "fail")
        still = {"frame0_contrast": 0.2, "energy": np.zeros(40), "boundaries": [{"t": 3.0}], "sample_fps": 10}
        c, s = Q.check_hook(still, POL, {})
        self.assertEqual((c["status"], s), ("warn", 4))

    def test_rhythm(self):
        import numpy as np
        pic = {"boundaries": [{"t": t} for t in (1.0, 2.0, 3.0, 4.0, 5.0)]}
        on = [1.0, 2.02, 3.0, 4.05, 5.0, 8.0]
        self.assertEqual(Q.check_rhythm(pic, on, 10, POL)["status"], "pass")
        self.assertEqual(Q.check_rhythm(pic, [0.5, 6.5, 8.5], 10, POL)["status"], "warn")
        dense = list(np.arange(0, 10, 0.2))
        self.assertEqual(Q.check_rhythm(pic, dense, 10, POL)["status"], "skipped")

    def test_placeholders(self):
        html = ('<html><head><title>07XX</title><style>.a{}</style></head><body><div>شركة الصيانة</div>'
                '<p>اتصل 07XX XXX XXXX</p><script>var x="@yourhandle"</script></body></html>')
        c = Q.check_placeholders(html, [], POL)
        self.assertEqual(c["status"], "fail")                      # nothing declared
        self.assertEqual({i["text"] for i in c["items"]}, {"شركة الصيانة", "07XX XXX XXXX"})   # longest match, no script/title
        c = Q.check_placeholders(html, ["شركة الصيانة", "07XX XXX XXXX"], POL)
        self.assertEqual(c["status"], "warn")                      # known: still reported, not blocking a review
        self.assertEqual(Q.check_placeholders("<p>اطلب من طلباتي</p>", [], POL)["status"], "pass")

    def test_delivered_projects_declare_their_placeholders(self):
        for pid in ("ac-filter", "ac-filter-3d", "motion-ad", "dar-coffee-demo", "talabatey-ad", "talabatey-family"):
            html = (forge.REPO / pid / "index.html").read_text(encoding="utf-8")
            decl = (forge.load_project(pid) or {}).get("placeholders", [])
            self.assertNotEqual(Q.check_placeholders(html, decl, POL)["status"], "fail", pid)

    def test_report_md(self):
        rep = {"project_id": "x", "render_path": "x/r.mp4", "created_at": "2026-12-15T00:00:00Z", "verdict": "needs_review",
               "rubric": {"hook": 10}, "rubric_pending": ["concept"],
               "checks": {"black": Q._check("fail", "1 black", items=[{"start": 1}])}}
        md = Q.report_md(rep)
        self.assertIn("❌", md); self.assertIn("start=1", md)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg missing")
class Detectors(unittest.TestCase):
    def test_black_mid_video_and_silence(self):
        with tempfile.TemporaryDirectory() as td:
            v = Path(td) / "c.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=2",
                            "-f", "lavfi", "-i", "color=c=black:s=180x320:r=30:d=1", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=2",
                            "-f", "lavfi", "-i", "sine=f=440:d=2", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1.5",
                            "-f", "lavfi", "-i", "sine=f=440:d=1.5",
                            "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];[3:a][4:a][5:a]concat=n=3:v=0:a=1[a]",
                            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(v)], check=True)
            det = Q.detect(v, POL, True)
            self.assertTrue(any(abs(s - 2.0) < 0.1 and abs(e - 3.0) < 0.1 for s, e in det["black"]), det["black"])
            self.assertEqual(Q.check_black(det["black"], 5.0, POL)["status"], "fail")
            self.assertEqual(Q.check_silence(det["silence"], 5.0, POL, True)["status"], "warn")


@unittest.skipUnless(_have_playwright(), "node + playwright missing")
class LayoutProbe(unittest.TestCase):
    PAGE = """<!doctype html><html><body style="margin:0">
<div id="root" data-composition-id="main" data-start="0" data-duration="3" data-width="1080" data-height="1920"
     style="position:relative;width:1080px;height:1920px;background:#000">
 <div id="safe" style="position:absolute;left:200px;top:800px;font-size:60px;color:#fff">نص آمن</div>
 <div id="high" style="position:absolute;left:200px;top:40px;font-size:60px;color:#fff">فوق</div>
 <div id="flash" style="position:absolute;left:200px;top:1000px;font-size:60px;color:#fff;opacity:0">سريع جدا هنا</div>
</div>
<script>
 const tl = {t: 0, pause() {}, duration() { return 3; }, seek(t) { this.t = t;
   document.getElementById("flash").style.opacity = (t >= 1 && t < 1.3) ? 1 : 0; }};
 window.__timelines = {main: tl};
</script></body></html>"""

    def test_probe_finds_zone_and_flash(self):
        with tempfile.TemporaryDirectory() as td:
            idx = Path(td) / "index.html"; idx.write_text(self.PAGE, encoding="utf-8")
            lay = Q.probe_layout(idx, 1080, 1920, 0.1)
            self.assertTrue(lay["ok"], lay)
            sz = Q.check_safe_zone(lay, 1080, 1920, POL)
            self.assertEqual({i["block"] for i in sz["items"]}, {"high"})
            rd = Q.check_readability(lay, POL, 1080, 1920)
            self.assertEqual([i["block"] for i in rd["items"]], ["flash"])


if __name__ == "__main__":
    unittest.main()
