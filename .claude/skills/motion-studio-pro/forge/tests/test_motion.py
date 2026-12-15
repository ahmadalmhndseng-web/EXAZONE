"""Phase 5: motion library. Every move in motion-kit.js has a record, and every record's call really runs:
verified in headless Chromium (node + playwright). The verifier itself is tested to fail on bad moves."""
import copy, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge  # noqa: E402


def have_browser() -> bool:
    node = shutil.which("node")
    return bool(node) and subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode == 0


BROWSER = have_browser()


def lib():
    return {r["id"]: r for _, r in forge.motion_records()}


class Library(unittest.TestCase):
    def test_every_kit_move_has_a_record(self):
        used = {r.get("implementation", {}).get("fn", "").replace("MK.", "") for r in lib().values()}
        self.assertEqual(forge.kit_functions() - used, set())

    def test_every_record_points_at_real_code(self):
        kit = forge.kit_functions() | forge.MK_UTILITIES
        for r in lib().values():
            fn = r["implementation"]["fn"]
            with self.subTest(r["id"]):
                if fn.startswith("MK."):
                    self.assertIn(fn[3:], kit)
                    self.assertTrue(r["implementation"]["call"].startswith(fn + "("))
                else:
                    self.assertIn(fn, (forge.REPO / r["implementation"]["file"]).read_text(encoding="utf-8"))

    def test_committed_library_is_verified(self):
        for r in lib().values():
            with self.subTest(r["id"]):
                self.assertTrue(r.get("verified", {}).get("pass"), r.get("verified"))

    def test_build_matches_spec(self):
        import motion_library as ML
        spec = {r["id"]: r for r in ML.build_records("2026-12-15T00:00:00Z")}
        have = lib()
        self.assertEqual(set(spec), set(have))
        for k, r in spec.items():
            self.assertEqual(r["implementation"], have[k]["implementation"], k)

    def test_ids_unique_across_kinds(self):
        ids = [r["id"] for _, r in forge.motion_records()]
        self.assertEqual(len(ids), len(set(ids)))


class Styles(unittest.TestCase):
    def test_styles_are_measured_not_invented(self):
        d = forge.DATA / "creative_styles"
        recs = [forge.read_json(p) for p in d.glob("*.json")]
        self.assertEqual(len(recs), len(forge.project_dirs()))
        for st in recs:
            with self.subTest(st["id"]):
                va = forge.read_json(forge.DATA / "video_analysis" / f"{st['source_analysis']}.json")
                self.assertEqual(list(st["palette"].values()), va["palette"][:6])
                pid = st["id"][len("style-"):]
                declared = forge._fonts_of(forge.REPO / pid)
                self.assertTrue(set(st.get("fonts", {}).values()) <= set(declared))


@unittest.skipUnless(BROWSER, "needs node + playwright (Chromium)")
class Verifier(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(forge, "DATA", Path(self.td.name) / "data")
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.td.cleanup()

    def put(self, rid, call, probe):
        rec = {"schema": "motion_signature/1", "id": rid, "name": rid, "category": "emphasis",
               "implementation": {"fn": call.split("(")[0], "call": call, "probe": probe},
               "provenance": {"source": "test", "author": "agent", "created_at": "2026-12-15T00:00:00Z"}}
        forge.write_json(forge.DATA / "motion_signatures" / f"{rid}.json", rec)

    def test_good_bad_and_noop_moves(self):
        self.put("good", 'MK.flash(tl,1)', "#fx *")
        self.put("rise", 'MK.textIn(tl,"#t",1,{style:"rise"})', "#t,#t *")
        self.put("throws", 'MK.nope(tl,1)', "#fx *")
        self.put("noop", 'MK.punch(tl,"#box",[])', "#box")
        self.put("nothing-probed", 'MK.flash(tl,1)', "#does-not-exist")
        res = forge.motion_verify()
        self.assertTrue(res["good"]["pass"])
        self.assertAlmostEqual(res["good"]["measured_duration_s"], 0.35, places=2)
        self.assertAlmostEqual(res["rise"]["measured_duration_s"], 2 * 0.07 + 0.7, places=2)   # 3 words, stagger 0.07, dur 0.7
        self.assertFalse(res["throws"]["pass"]); self.assertIn("threw", res["throws"]["notes"])
        self.assertFalse(res["noop"]["pass"])
        self.assertFalse(res["nothing-probed"]["pass"])
        self.assertTrue(all(v["deterministic"] for k, v in res.items() if k != "throws"))

    def test_build_keeps_verification_only_for_unchanged_calls(self):
        forge.motion_build()
        forge.motion_verify(["flash-hit", "text-rise"])
        recs = lib()
        self.assertTrue(recs["flash-hit"]["verified"]["pass"])
        changed = forge.DATA / "motion_signatures" / "text-rise.json"
        r = forge.read_json(changed); r["implementation"]["call"] += " "; forge.write_json(changed, r)
        forge.motion_build()
        recs = lib()
        self.assertIn("verified", recs["flash-hit"])
        self.assertNotIn("verified", recs["text-rise"])


if __name__ == "__main__":
    unittest.main()
