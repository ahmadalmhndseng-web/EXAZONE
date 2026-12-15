"""Phase 6: knowledge lifecycle. Candidates earn three checks; only the user's words approve; failing
approved items are suspended, never deleted. Runs on a temporary data folder."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, knowledge as K  # noqa: E402

PASS = "tests/test_knowledge.py::Probe::test_pass"
FLAG = "tests/test_knowledge.py::Probe::test_fails_when_flagged"
SKIP = "tests/test_knowledge.py::Probe::test_skipped_here"
EV = [{"kind": "project", "ref": "ac-filter"}]


class Probe(unittest.TestCase):
    """Stand-in checks for the lifecycle tests below."""
    def test_pass(self):
        pass

    def test_fails_when_flagged(self):
        self.assertNotEqual(os.environ.get("FORGE_PROBE_FAIL"), "1")

    @unittest.skip("simulates a check whose tool is missing on this machine")
    def test_skipped_here(self):
        pass


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        root = Path(self.td.name)
        self.ps = [mock.patch.object(forge, "DATA", root / "data"), mock.patch.object(K, "DOC", root / "approved-knowledge.md")]
        for p in self.ps:
            p.start()

    def tearDown(self):
        for p in self.ps:
            p.stop()
        os.environ.pop("FORGE_PROBE_FAIL", None)
        self.td.cleanup()

    def good(self, cid="rule-a", test=PASS, statement="Hold every caption chunk at least 0.4 s + 0.25 s per word (MK.captions)."):
        K.propose(cid, statement, "typography", EV, test, "unit test")
        return K.check(forge.read_json(forge.DATA / "knowledge" / "candidates" / f"{cid}.json"))

    def test_all_checks_pass_for_a_good_candidate(self):
        c = self.good()
        self.assertEqual(set(c["checks"].values()), {"pass"})
        self.assertEqual(c["status"], "pending")            # checks never approve on their own
        self.assertEqual(forge.validate_record(c), [])

    def test_quality_rejects_vague_statements(self):
        K.propose("vague", "Make the animations look better and more professional overall.", "motion", EV, PASS, "t")
        c = K.check(forge.read_json(forge.DATA / "knowledge" / "candidates" / "vague.json"))
        self.assertEqual(c["checks"]["quality"], "fail")

    def test_quality_rejects_near_duplicates(self):
        forge.write_json(forge.DATA / "knowledge" / "candidates" / "rule-a.json", self.good())
        K.propose("rule-b", "Hold every caption chunk at least 0.4 s + 0.25 s per word (MK.captions)!", "typography", EV, PASS, "t")
        c = K.check(forge.read_json(forge.DATA / "knowledge" / "candidates" / "rule-b.json"))
        self.assertEqual(c["checks"]["quality"], "fail")
        self.assertIn("near-duplicate", c["check_notes"]["quality"])

    def test_provenance_requires_resolvable_evidence(self):
        K.propose("ghost", "Use 37 frames for every wipe in the nonexistent project.", "motion",
                  [{"kind": "project", "ref": "no-such-project"}], PASS, "t")
        c = K.check(forge.read_json(forge.DATA / "knowledge" / "candidates" / "ghost.json"))
        self.assertEqual(c["checks"]["provenance"], "fail")

    def test_executability_fails_on_failing_or_skipped_check(self):
        os.environ["FORGE_PROBE_FAIL"] = "1"
        self.assertEqual(self.good("rule-f", FLAG)["checks"]["executability"], "fail")
        self.assertEqual(self.good("rule-s", SKIP, "Skip-proof rule: 12 frames per beat at 120 BPM.")["checks"]["executability"], "fail")

    def test_approval_needs_the_users_words_and_passing_checks(self):
        self.good()
        with self.assertRaises(SystemExit):
            K.approve("rule-a", "")
        os.environ["FORGE_PROBE_FAIL"] = "1"
        self.good("rule-f", FLAG, "Rule with a failing check: 3 hits per 4 bars.")
        with self.assertRaises(SystemExit):
            K.approve("rule-f", "اعتمد")
        self.assertFalse((forge.DATA / "knowledge" / "approved" / "rule-f.json").exists())

    def test_approve_writes_record_and_doc(self):
        self.good()
        a = K.approve("rule-a", "اعتمد rule-a")
        self.assertEqual(forge.validate_record(a), [])
        self.assertEqual((a["approved_by"], a["status"], a["approval_note"]), ("user", "active", "اعتمد rule-a"))
        self.assertEqual(forge.read_json(forge.DATA / "knowledge" / "candidates" / "rule-a.json")["status"], "approved")
        self.assertIn("rule-a", K.DOC.read_text(encoding="utf-8"))

    def test_reject_records_reason_and_cannot_undo_an_approval(self):
        self.good("rule-r", PASS, "Reject me: 4 pops per second is too many.")
        c = K.reject("rule-r", "not our style")
        self.assertEqual((c["status"], c["rejection"]["reason"]), ("rejected", "not our style"))
        self.assertEqual(forge.validate_record(c), [])
        self.good()
        K.approve("rule-a", "ok")
        with self.assertRaises(SystemExit):
            K.reject("rule-a", "x")

    def test_revalidate_suspends_without_deleting(self):
        self.good("rule-f", FLAG, "Rule that breaks later: 6 frames of hold on each hit.")
        K.approve("rule-f", "ok")
        os.environ["FORGE_PROBE_FAIL"] = "1"
        res = dict((i, st) for i, st, _ in K.revalidate())
        self.assertEqual(res["rule-f"], "suspended")
        a = forge.read_json(forge.DATA / "knowledge" / "approved" / "rule-f.json")
        self.assertEqual(a["status"], "suspended")
        self.assertEqual(forge.validate_record(a), [])
        self.assertNotIn("rule-f", K.DOC.read_text(encoding="utf-8"))   # suspended rules leave the skill's doc
        os.environ.pop("FORGE_PROBE_FAIL")
        self.assertEqual(dict((i, st) for i, st, _ in K.revalidate())["rule-f"], "active")


class RepoKnowledge(unittest.TestCase):
    def test_repo_candidates_are_all_evidence_backed(self):
        for _, c in K.candidates():
            with self.subTest(c["id"]):
                self.assertIn("executable", c)
                self.assertTrue(c["evidence"])

    def test_nothing_is_approved_without_a_user_note(self):
        for _, a in K.approved():
            self.assertEqual(a["approved_by"], "user")
            self.assertTrue(a["approval_note"].strip())


if __name__ == "__main__":
    unittest.main()
