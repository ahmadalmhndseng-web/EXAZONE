import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ad  # noqa: E402
from validate_project import validate  # noqa: E402


def passed():
    p = json.loads((ROOT / "examples/project.json").read_text(encoding="utf-8"))
    p["approvals"] = dict.fromkeys(("G1", "G2", "G3", "G4", "G5"), "approved")
    return p


class Validator(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/project.json").read_text(encoding="utf-8"))

    def has(self, text, **kw):
        errors = validate(self.p, **kw)
        self.assertTrue(any(text in e for e in errors), errors)

    def test_example_is_valid(self):
        self.assertEqual(validate(self.p), [])

    def test_bad_values_are_reported_not_crashed_on(self):
        for bad in ([], {}, None, 3, "magic"):
            self.p["status"] = bad
            self.has("status must be one of")
        self.assertTrue(validate([]))
        self.assertTrue(validate(None))

    def test_bad_config(self):
        self.p["config"].update(production_mode="magic", depth="deep")
        self.has("production_mode")
        self.has("depth")

    def test_pending_gates_block_editing_and_export(self):
        self.has("needs G2", status="editing")
        self.p["approvals"] = {}
        self.has("needs G5", status="exported")

    def test_g4_only_may_be_not_required(self):
        self.p = passed()
        self.p["approvals"]["G4"] = "not_required"
        self.assertEqual(validate(self.p, status="editing"), [])
        self.p["approvals"]["G2"] = "not_required"
        self.has("needs G2", status="editing")

    def test_auto_approval_needs_autonomous_mode_and_never_covers_g2(self):
        self.p = passed()
        self.p["approvals"]["G3"] = "auto_approved"
        self.has("needs G3", status="editing")
        self.p["config"]["automation"] = "autonomous"
        self.assertEqual(validate(self.p, status="editing"), [])
        self.p["approvals"]["G2"] = "auto_approved"
        self.has("needs G2", status="editing")

    def test_files_and_locks(self):
        self.p = passed()
        self.p["assets"] = [{"asset_id": "m", "path": "no.png", "role": "model_reference"}]
        self.has("file not found", root=ROOT)
        self.has("identity_locks.model", status="editing")

    def test_export_needs_a_real_file(self):
        self.p = passed()
        self.has("at least one deliverable", status="exported")
        self.p["deliverables"] = ["renders/none.mp4"]
        self.has("deliverable not found", status="exported", root=ROOT)

    def test_schema_matches_validator(self):
        import validate_project as v
        s = json.loads((ROOT / "schemas/project.schema.json").read_text())["properties"]
        self.assertEqual(set(s["status"]["enum"]), set(v.STATUS_GATES))
        self.assertEqual(set(s["assets"]["items"]["properties"]["role"]["enum"]), v.ROLES)
        self.assertEqual(set(s["approvals"]["additionalProperties"]["enum"]), v.APPROVALS)
        for key, allowed in v.ENUMS.items():
            self.assertEqual(set(s["config"]["properties"][key]["enum"]), allowed)


class Words(unittest.TestCase):
    def test_latin_words_stay_together(self):
        self.assertEqual([u[0] for u in ad.split_words("عطر Rose Oud بحجم 100 ml")], ["عطر", "Rose Oud", "بحجم", "100 ml"])

    def test_accent_may_cover_several_words(self):
        self.assertEqual([u[1] for u in ad.split_words("قبل *كلمة ثانية* بعد")], [False, True, True, False])

    def test_accent_before_punctuation_ends(self):
        self.assertEqual([u[1] for u in ad.split_words("*هسه*، بعد")], [True, False])

    def test_text_is_escaped(self):
        self.assertNotIn("<b>", ad.words_html("<b>"))


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class Edit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "assets").mkdir()
        self.ff("-f", "lavfi", "-i", "testsrc=s=108x192:d=3", "assets/v.mp4")
        self.ff("-f", "lavfi", "-i", "color=red:s=60x60:d=1", "-frames:v", "1", "assets/p.png")
        self.ff("-f", "lavfi", "-i", "sine=300:d=1", "assets/voice.wav")
        self.ff("-f", "lavfi", "-i", "sine=100:d=1", "assets/music.wav")
        self.edit = {"style": "luxury", "shots": [
            {"id": "a", "src": "assets/v.mp4", "duration": 2, "headline": "نص"},
            {"id": "b", "src": "assets/p.png", "duration": 2, "transition": "wipe"}],
            "end_card": {"duration": 2, "product": "assets/p.png", "headline": "اسم", "cta": "اطلب"}}

    def ff(self, *a):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *a[:-1], str(self.root / a[-1])], check=True)

    def plan(self):
        (self.root / "edit.json").write_text(json.dumps(self.edit), encoding="utf-8")
        return ad.plan(self.root)

    def test_times_add_up(self):
        e, _ = self.plan()
        self.assertEqual((e["shots"][1]["start"], e["end_card"]["start"], e["total"]), (2.0, 4.0, 6.0))
        self.assertEqual(e["shots"][0]["tail"], ad.TRANSITIONS["wipe"])

    def test_no_spare_footage_becomes_a_cut(self):
        self.edit["shots"][0]["duration"] = 3
        e, notes = self.plan()
        self.assertEqual(e["shots"][1]["transition"], "cut")
        self.assertTrue(any("no spare footage" in n for n in notes))

    def test_errors_are_clear(self):
        for change, text in (({"duration": 9}, "too short"), ({"src": "assets/x.mp4"}, "not found"),
                             ({"src": "../x.mp4"}, "outside"), ({"move": "fly"}, "move must")):
            keep = dict(self.edit["shots"][0])
            self.edit["shots"][0].update(change)
            with self.assertRaisesRegex(ad.AdError, text):
                self.plan()
            self.edit["shots"][0] = keep

    def test_dark_brand_accent_is_not_used_over_footage(self):
        self.edit["colors"] = {"accent": "#101010"}
        e, _ = self.plan()
        with mock.patch.object(ad, "font_css", return_value=""):
            page = ad.compose(self.root, e)
        self.assertIn(".a{color:#ffffff}", page)

    def test_hand_edits_are_protected(self):
        self.plan()
        with mock.patch.object(ad, "font_css", return_value=""):
            self.assertEqual(ad.main(["build", str(self.root)]), 0)
            self.assertEqual(ad.main(["build", str(self.root)]), 0)
            page = self.root / "index.html"
            page.write_text(page.read_text(encoding="utf-8").replace("اسم", "غير"), encoding="utf-8")
            self.assertEqual(ad.main(["build", str(self.root)]), 1)
            self.assertEqual(ad.main(["build", str(self.root), "--force"]), 0)

    def test_final_render_is_refused_before_approval(self):
        self.plan()
        shutil.copy(ROOT / "examples/project.json", self.root)
        self.assertEqual(ad.main(["render", str(self.root)]), 1)
        self.assertFalse((self.root / "renders").exists())

    def test_every_sound_combination_fills_the_video(self):
        for audio in ({"voiceover": "assets/voice.wav"}, {"music": "assets/music.wav"},
                      {"voiceover": "assets/voice.wav", "music": "assets/music.wav", "sfx": [{"src": "assets/voice.wav", "at": 3}]},
                      {"sfx": [{"src": "assets/voice.wav", "at": 1}]}):
            with self.subTest(audio=list(audio)):
                self.edit["audio"] = audio
                e, _ = self.plan()
                self.assertTrue(ad.mix(self.root, e, self.root / "mix.wav"))
                self.assertAlmostEqual(float(ad.probe(self.root / "mix.wav")["format"]["duration"]), 6, places=1)
        self.edit["audio"] = {}
        self.assertFalse(ad.mix(self.root, self.plan()[0], self.root / "none.wav"))


class Skill(unittest.TestCase):
    def test_linked_files_exist_and_every_engine_is_linked(self):
        import re
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        links = set(re.findall(r"\]\(([^)]+)\)", text))
        self.assertTrue(all((ROOT / x).is_file() for x in links))
        self.assertEqual({x for x in links if x.startswith("engines/")}, {f"engines/{p.name}" for p in (ROOT / "engines").glob("*.md")})


if __name__ == "__main__":
    unittest.main()
