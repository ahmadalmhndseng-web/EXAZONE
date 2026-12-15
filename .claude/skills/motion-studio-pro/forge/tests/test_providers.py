"""Phase 3: provider registry, verification, routing, usage logging.
Network-free by default. FORGE_ONLINE=1 adds real free calls (edge-tts voice list + one short line)."""
import io, json, os, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, providers as P  # noqa: E402

ONLINE = bool(os.environ.get("FORGE_ONLINE"))
A, NK, NI = P.Probe("available"), P.Probe("no_key"), P.Probe("not_installed")


def policy(order, **prov):
    return {"schema": "provider_policy/1", "id": "t", "providers": prov, "capabilities": {"tts": {"order": order}}}


class Policy(unittest.TestCase):
    def test_policy_file_validates(self):
        self.assertEqual(forge.validate_record(P.load_policy()), [])

    def test_every_routed_provider_is_declared_and_probed(self):
        pol = P.load_policy()
        for cap, c in pol["capabilities"].items():
            for pid in c["order"]:
                with self.subTest(cap=cap, provider=pid):
                    self.assertIn(pid, pol["providers"])
                    self.assertIn(pid, P.PROBES)

    def test_paid_providers_are_flagged(self):
        pol = P.load_policy()["providers"]
        for pid in ("elevenlabs-api", "elevenlabs-mcp", "gemini"):
            self.assertTrue(pol[pid]["paid"], pid)


class Routing(unittest.TestCase):
    def test_paid_is_skipped_without_permission(self):
        pol = policy(["pay", "free"], pay={"paid": True, "side": "local"}, free={"paid": False, "side": "local"})
        ch = P.route("tts", policy=pol, probes={"pay": A, "free": A})
        self.assertEqual(ch.provider, "free")
        self.assertIn("paid", ch.candidates[0]["skipped"])

    def test_paid_is_used_only_with_permission(self):
        pol = policy(["pay", "free"], pay={"paid": True, "side": "local"}, free={"paid": False, "side": "local"})
        self.assertEqual(P.route("tts", allow_paid=True, policy=pol, probes={"pay": A, "free": A}).provider, "pay")

    def test_unverified_provider_falls_back(self):
        pol = policy(["a", "b", "c"], a={"paid": False, "side": "local"}, b={"paid": False, "side": "local"},
                     c={"paid": False, "side": "local"})
        ch = P.route("tts", policy=pol, probes={"a": NK, "b": NI, "c": A})
        self.assertEqual(ch.provider, "c")
        self.assertEqual([x.get("skipped") for x in ch.candidates[:2]], ["not verified available"] * 2)

    def test_agent_side_is_never_run_by_scripts(self):
        pol = policy(["mcp"], mcp={"paid": False, "side": "agent"})
        ch = P.route("tts", allow_paid=True, policy=pol, probes={"mcp": A})
        self.assertFalse(ch.ok)
        self.assertIn("agent-side", ch.candidates[0]["skipped"])

    def test_nothing_available_is_reported_not_raised(self):
        none = {"local-procedural": P.Probe("not_installed"), "elevenlabs-mcp": P.Probe("unavailable")}
        self.assertFalse(P.route("image", probes=none).ok)        # image had no provider until phase 9 (D-032)
        self.assertFalse(P.route("tts", policy=policy([]), probes={}).ok)

    def test_unknown_capability_raises(self):
        with self.assertRaises(KeyError):
            P.route("teleport")

    def test_crashing_probe_reads_as_unavailable(self):
        def boom(online, policy):
            raise RuntimeError("x")
        with mock.patch.dict(P.PROBES, {"edge-tts": boom}):
            self.assertEqual(P.probe("edge-tts").status, "unavailable")

    def test_current_machine_routes(self):
        # facts verified in this environment; on another machine these may legitimately differ
        self.assertEqual(P.route("music").provider, "local-numpy-synth")


class Secrets(unittest.TestCase):
    FAKE = "sk-forge-test-NOT-A-REAL-KEY-5f1c"

    def test_doctor_never_prints_key_values(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": self.FAKE, "GEMINI_API_KEY": self.FAKE}):
            snap = forge.doctor(online=False)
        text = json.dumps(snap)
        self.assertNotIn(self.FAKE, text)
        self.assertEqual(snap["providers"]["elevenlabs-api"]["status"], "unavailable")   # key alone is not enough
        self.assertEqual(forge.validate_record(snap), [])

    def test_key_absent_reads_no_key(self):
        env = {k: v for k, v in os.environ.items() if k not in ("ELEVENLABS_API_KEY", "GEMINI_API_KEY", "API_KEY")}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(P.probe("gemini").status, "no_key")


class Usage(unittest.TestCase):
    def test_usage_record_is_valid_and_free_runs_cost_zero(self):
        r = P.usage_record("edge-tts", "tts", "available", "2026-12-15T12:00:00Z", "ac-filter", calls=8, fallback_from=["elevenlabs-api"])
        self.assertEqual(forge.validate_record(r), [])
        self.assertEqual(r["cost"]["amount"], 0)

    def test_long_ids_stay_valid(self):
        r = P.usage_record("edge-tts", "tts", "available", "2026-12-15T12:00:00Z", "a" * 70)
        self.assertEqual(forge.validate_record(r), [])

    def test_paid_runs_do_not_claim_zero_cost(self):
        self.assertNotIn("cost", P.usage_record("x", "tts", "available", "2026-12-15T12:00:00Z", paid=True))


class Voice(unittest.TestCase):
    def test_legacy_voiced_project_is_refused_without_network(self):
        with mock.patch.object(P, "route", side_effect=AssertionError("must not route")), redirect_stdout(io.StringIO()):
            self.assertEqual(forge.run_voice(forge.REPO / "talabatey-family", []), 4)

    @unittest.skipUnless(ONLINE, "set FORGE_ONLINE=1 for real (free) network calls")
    def test_real_line_in_temp_copy(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(forge, "DATA", Path(td) / "data"), redirect_stdout(io.StringIO()):
            p = Path(td) / "voice-test"; p.mkdir()
            for f in ("vo_script.json", "events.js", "hyperframes.json"):
                shutil.copy(forge.REPO / "ac-filter" / f, p / f)
            self.assertEqual(forge.run_voice(p, ["vo2"]), 0)
            words = json.loads((p / "audio" / "vo" / "vo2.words.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(words), 4)
            self.assertTrue(any(w["k"] for w in words))
            recs = list((forge.DATA / "provider_usage").glob("*.json"))
            self.assertEqual(len(recs), 1)
            self.assertEqual(forge.validate_record(json.loads(recs[0].read_text(encoding="utf-8"))), [])


if __name__ == "__main__":
    unittest.main()
