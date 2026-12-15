"""Bundled font library: licences, real weights, full Arabic coverage, and pairings applied without synthesised weights."""
import re, shutil, sys, tempfile, unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
import font_library as F  # noqa: E402

try:
    import fontTools  # noqa: F401
    HAVE_FT = True
except ImportError:
    HAVE_FT = False


class Library(unittest.TestCase):
    def test_every_pairing_resolves(self):
        m = F.load()
        self.assertGreaterEqual(len(m["pairings"]), 7)
        for pid, pr in m["pairings"].items():
            for role in ("display", "body", "body_bold"):
                self.assertTrue(F.file_for(pr[role]["family"], pr[role]["weight"]).exists(), (pid, role))

    def test_licences(self):
        for fam in F.load()["families"]:
            lic = F.LIB / "licenses" / f"{fam.replace(' ', '')}-OFL.txt"
            self.assertIn("SIL OPEN FONT LICENSE", lic.read_text(encoding="utf-8").upper(), fam)

    @unittest.skipUnless(HAVE_FT, "fontTools missing")
    def test_verify_clean(self):
        self.assertEqual(F.verify(), [])

    @unittest.skipUnless(HAVE_FT, "fontTools missing")
    def test_cairo_files_carry_their_names_weight(self):
        # regression: Cairo-400.ttf and Cairo-700.ttf were swapped in the skill's assets (D-034)
        for w in (400, 700, 900):
            self.assertEqual(F.weight_of(SKILL / "assets" / "shared" / "fonts" / f"Cairo-{w}.ttf"), w)

    def test_css_ranges_cover_every_weight_once(self):
        css = F.css_for(F.load()["pairings"]["street"])
        ranges = [tuple(map(int, r)) for r in re.findall(r"font-weight: (\d+) (\d+)", css)]
        self.assertEqual(ranges, [(100, 550), (551, 750), (751, 1000)])
        self.assertIn("Lalezar-400.ttf", css.splitlines()[2])          # display at 751-1000

    def test_apply_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "index.html").write_text("<html><head><style>body{}</style></head><body></body></html>", encoding="utf-8")
            F.apply(p, "premium"); F.apply(p, "friendly")
            html = (p / "index.html").read_text(encoding="utf-8")
            self.assertEqual(html.count('id="font-pairing"'), 1)
            self.assertIn("pairing: friendly", html)
            self.assertTrue((p / "fonts" / "Tajawal-800.ttf").exists())
            self.assertTrue((p / "fonts" / "Tajawal-OFL.txt").exists())
            with self.assertRaises(SystemExit):
                F.apply(p, "nope")


if __name__ == "__main__":
    unittest.main()
