"""Phase 7: pipeline + agents + orchestrator. Uses a throwaway project folder and data folder."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, orchestrator as O  # noqa: E402


class Definition(unittest.TestCase):
    def test_pipeline_validates(self):
        self.assertEqual(forge.validate_record(O.pipeline()), [])

    def test_needs_point_backwards_and_agents_exist(self):
        agents = {r["id"] for _, r in forge.iter_records(forge.DATA / "agents")} | {"user"}
        seen = set()
        for st in O.stages():
            with self.subTest(st["id"]):
                self.assertTrue(set(st["needs"]) <= seen, st["needs"])
                self.assertIn(st["agent"], agents)
            seen.add(st["id"])

    def test_people_own_the_last_word(self):
        kinds = {st["id"]: st["kind"] for st in O.stages()}
        self.assertEqual((kinds["review"], kinds["deliver"]), ("human", "human"))
        for st in O.stages():
            self.assertNotIn("publish", " ".join(st.get("command", [])).lower())

    def test_every_agent_is_powerless_to_publish_spend_or_delete(self):
        for _, a in forge.iter_records(forge.DATA / "agents"):
            self.assertEqual((a["may_publish"], a["may_spend"], a["may_delete_sources"]), (False, False, False))


class Flow(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(dir=forge.REPO)
        root = Path(self.td.name)
        self.p = mock.patch.object(forge, "DATA", root / "data"); self.p.start()
        self.pd = root / "flow-test"; self.pd.mkdir()
        (self.pd / "hyperframes.json").write_text("{}", encoding="utf-8")

    def tearDown(self):
        self.p.stop(); self.td.cleanup()

    def st(self):
        return {r["stage"]: r["status"] for r in O.status(self.pd)}

    def write(self, name, text):
        p = self.pd / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")

    def test_fresh_project(self):
        s = self.st()
        self.assertEqual(s["brief"], "todo")
        self.assertEqual((s["voice"], s["mix"]), ("skip", "skip"))      # no vo_script.json
        self.assertTrue(all(v in ("blocked", "skip") for k, v in s.items() if k != "brief"))
        self.assertEqual(O.next_stage(self.pd)["stage"], "brief")

    def test_creative_stage_needs_its_output_and_goes_stale(self):
        with self.assertRaises(SystemExit):
            O.complete(self.pd, "brief")                                    # no brief.md yet
        self.write("brief.md", "offer: 20% off")
        O.complete(self.pd, "brief")
        self.assertEqual(self.st()["brief"], "done")
        self.write("index.html", "<html></html>"); self.write("events.js", 'window.EV = {"bpm": 120, "duration": 3};')
        O.complete(self.pd, "design")
        self.assertEqual(self.st()["design"], "done")
        self.write("brief.md", "offer: 30% off")                           # brief changed -> design must be redone
        s = self.st()
        self.assertEqual((s["brief"], s["design"]), ("done", "stale"))       # brief.md is an input of design

    def test_auto_stage_runs_for_real_and_records_its_inputs(self):
        self.write("brief.md", "b"); O.complete(self.pd, "brief")
        self.write("index.html", "<html></html>"); self.write("events.js", 'window.EV = {"bpm": 120, "duration": 3};')
        O.complete(self.pd, "design")
        res = O.run(self.pd)                                                # next auto stage = sound
        self.assertEqual((res["stage"], res["ok"]), ("sound", True), res)
        self.assertTrue((self.pd / "audio" / "mix.wav").exists())
        t = O.load_task("flow-test", "sound")
        self.assertEqual(forge.validate_record(t), [])
        self.assertEqual(t["inputs_sha"], O.inputs_sha(self.pd, next(s for s in O.stages() if s["id"] == "sound")))
        self.write("events.js", 'window.EV = {"bpm": 100, "duration": 3};')
        self.assertEqual(self.st()["sound"], "stale")

    def test_blocked_and_wrong_kind_are_refused(self):
        with self.assertRaises(SystemExit):
            O.run(self.pd, "render")                                        # blocked
        with self.assertRaises(SystemExit):
            O.run(self.pd, "review")                                        # human stage is never run
        with self.assertRaises(SystemExit):
            O.complete(self.pd, "sound")                                    # auto stage must pass its gate

    def test_human_stages_need_the_users_words(self):
        for sid in ("brief", "design", "sound", "check", "render", "qa"):
            st = next(s for s in O.stages() if s["id"] == sid)
            O.record(self.pd, st, True, "test")
        with self.assertRaises(SystemExit):
            O.complete(self.pd, "review")
        O.complete(self.pd, "review", said="تمام، معتمد")
        self.assertEqual(O.load_task("flow-test", "review")["said"], "تمام، معتمد")
        O.complete(self.pd, "deliver", said="نزلته")
        self.assertIsNone(O.next_stage(self.pd))

    def test_adopt_never_claims_gates_or_people(self):
        for f, txt in (("index.html", "<html></html>"), ("events.js", 'window.EV = {"duration": 3};'), ("audio/mix.wav", "x"),
                       ("renders/flow-test-60fps.mp4", "x")):
            self.write(f, txt)
        done = O.adopt(self.pd)
        self.assertEqual(done, ["brief", "design", "sound"])
        s = self.st()
        self.assertEqual((s["check"], s["render"], s["review"]), ("todo", "blocked", "blocked"))
        self.assertTrue(O.load_task("flow-test", "sound")["adopted"])


class Gates(unittest.TestCase):
    ST = {"check": {"gate": {"type": "hf_check"}, "outputs": []}, "qa": {"gate": {"type": "qa_verdict"}, "outputs": []}}

    def cp(self, out, rc=0):
        return subprocess.CompletedProcess([], rc, out, "")

    def test_hf_check_gate(self):
        good = {"ok": True, "lint": {"errorCount": 0, "warningCount": 1}, "layout": {"errorCount": 0, "warningCount": 0}}
        bad = {"ok": False, "lint": {"errorCount": 2, "warningCount": 0}}
        self.assertTrue(O._gate(self.ST["check"], Path("."), self.cp("noise\n" + json.dumps(good)))[0])
        self.assertFalse(O._gate(self.ST["check"], Path("."), self.cp(json.dumps(bad), 1))[0])
        self.assertFalse(O._gate(self.ST["check"], Path("."), self.cp("no json at all"))[0])

    def test_qa_gate(self):
        self.assertTrue(O._gate(self.ST["qa"], Path("."), self.cp(json.dumps({"verdict": "needs_review"})))[0])
        self.assertFalse(O._gate(self.ST["qa"], Path("."), self.cp(json.dumps({"verdict": "fail"})))[0])


if __name__ == "__main__":
    unittest.main()
