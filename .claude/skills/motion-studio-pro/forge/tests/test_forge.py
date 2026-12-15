"""MOTIONFORGE test suite. Standard library unittest only (works the same on Linux and Windows):

    python -m unittest discover -s .claude/skills/motion-studio-pro/forge/tests -v

Slow tests (audio regeneration, ffmpeg QA) run by default; set FORGE_FAST=1 to skip them.
Nothing here writes into a project folder: regeneration happens in temporary copies.
"""
import copy, io, json, os, re, shutil, sqlite3, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORGE_DIR = HERE.parent
sys.path.insert(0, str(FORGE_DIR))
import forge  # noqa: E402

SLOW = not os.environ.get("FORGE_FAST")
T = "2026-12-15T12:00:00Z"
PROV = {"source": "unit test", "author": "agent", "created_at": T}

# one minimal valid record per kind
VALID = {
    "project": {"schema": "project/1", "id": "demo-ad", "name": "Demo", "path": "demo-ad", "status": "draft", "aspect": "9:16",
                "engines": {"audio": {"kind": "canonical", "path": ".claude/skills/motion-studio-pro/scripts/make_audio.py"}}},
    "task": {"schema": "task/1", "id": "demo-ad.render", "project_id": "demo-ad", "stage": "render", "status": "todo"},
    "agent": {"schema": "agent/1", "id": "sound-designer", "name": "Sound designer", "role": "music bed + SFX from events.js",
              "status": "planned", "may_publish": False, "may_spend": False, "may_delete_sources": False},
    "reference": {"schema": "reference/1", "id": "ref-001", "kind": "video", "path": "refs/ref-001.mp4",
                  "license": {"usage": "study_only"}, "status": "pending", "provenance": {**PROV, "author": "user"}},
    "video_analysis": {"schema": "video_analysis/1", "id": "va-001", "subject": {"kind": "project", "id": "ac-filter"},
                       "shots": [{"start": 0, "end": 2.5, "description": "hook"}], "palette": ["#0B1020"],
                       "method": {"tool": "ffprobe"}, "created_at": T},
    "motion_signature": {"schema": "motion_signature/1", "id": "text-rise", "name": "Text rise", "category": "text",
                         "duration_s": 0.6, "ease": "power3.out", "implementation": {"fn": "MK.textIn"}, "provenance": PROV},
    "keyframe_spec": {"schema": "keyframe_spec/1", "id": "cam-1", "target": "#world",
                      "keys": [{"t": 0, "props": {"scale": 1}}, {"t": 2, "anchor": "@بس#1-0.1", "props": {"scale": 1.2}, "ease": "power2.inOut"}]},
    "camera_signature": {"schema": "camera_signature/1", "id": "snap-zoom", "name": "Snap zoom", "dimension": "3d", "move": "snap_zoom",
                         "fov": 48, "keys": [{"t": 0, "position": [0, 120, 260], "target": [0, 80, 0]}], "provenance": PROV},
    "transition_preset": {"schema": "transition_preset/1", "id": "iris-out", "name": "Iris", "kind": "iris", "duration_s": 0.5,
                          "implementation": {"fn": "MK.iris"}, "sfx": ["whoosh"], "provenance": PROV},
    "creative_style": {"schema": "creative_style/1", "id": "night-tension", "name": "Night tension",
                       "palette": {"bg": "#070B16", "accent": "#F59E0B"}, "provenance": PROV},
    "knowledge_candidate": {"schema": "knowledge_candidate/1", "id": "k1", "statement": "x", "category": "camera",
                            "evidence": [{"kind": "project", "ref": "ac-filter-3d"}], "provenance": PROV,
                            "checks": {"quality": "pending", "provenance": "pass", "executability": "pending"}, "status": "pending"},
    "approved_knowledge": {"schema": "approved_knowledge/1", "id": "ak1", "candidate_id": "k1", "statement": "x",
                           "verification": {"quality": "pass", "provenance": "pass", "executability": "pass"},
                           "approved_by": "user", "approved_at": T, "approval_note": "اعتمد",
                           "executable": {"test": "tests/test_knowledge_rules.py::Rules::test_caption_floor"}, "status": "active"},
    "quality_report": {"schema": "quality_report/1", "id": "qr1", "project_id": "ac-filter", "render_path": "ac-filter/renders/a.mp4",
                       "created_at": T, "loudness": {"integrated_lufs": -14.5, "true_peak_dbtp": -1.3, "pass": True}, "verdict": "needs_review"},
    "provider_usage": {"schema": "provider_usage/1", "id": "edge-tts-x", "provider": "edge-tts", "capability": "tts",
                       "status": "available", "checked_at": T},
    "production_history": {"schema": "production_history/1", "id": "h1", "project_id": "ac-filter", "event": "rendered", "at": T,
                           "commit": "5c22cf6"},
    "provider_policy": {"schema": "provider_policy/1", "id": "test-policy", "providers": {"edge-tts": {"paid": False, "side": "local"}},
                        "capabilities": {"tts": {"order": ["edge-tts"]}}},
    "environment_snapshot": {"schema": "environment_snapshot/1", "id": "linux-2026-12-15", "os": "Linux", "platform": "linux",
                             "checked_at": T, "tools": {"ffmpeg": None}, "packages": {"numpy": "2.0"}},
    "generated_asset": {"schema": "generated_asset/1", "id": "demo-bg", "project_id": "demo", "kind": "image",
                        "purpose": "background", "recipe": {"name": "bokeh", "params": {}}, "provider": "local-procedural",
                        "paid": False, "side": "local", "status": "planned", "created_at": "2026-12-15T00:00:00Z"},
    "qa_policy": json.loads((FORGE_DIR / "config" / "qa.json").read_text(encoding="utf-8")),
    "pipeline": {"schema": "pipeline/1", "id": "mini", "stages": [
        {"id": "sound", "title": "Sound", "kind": "auto", "agent": "sound-designer", "needs": [], "inputs": ["events.js"],
         "outputs": ["audio/mix.wav"], "command": ["{py}", "{forge}", "audio", "{project}"], "gate": {"type": "outputs_exist"}},
        {"id": "review", "title": "Review", "kind": "human", "agent": "user", "needs": ["sound"], "inputs": [], "outputs": [],
         "instruction": "the user approves"}]},
    "decision": {"schema": "decision/1", "id": "D-001", "title": "t", "date": "2026-12-15", "status": "accepted",
                 "context": "c", "decision": "d"},
}


def broken(kind, mutate):
    r = copy.deepcopy(VALID[kind]); mutate(r); return r


# (name, record, substring expected in some error) - each encodes a rule from the directive
INVALID = [
    ("knowledge approved without passing checks",
     broken("knowledge_candidate", lambda r: r.update(status="approved")), "'pass' was expected"),
    ("approved knowledge with a failed check",
     broken("approved_knowledge", lambda r: r["verification"].update(executability="fail")), "'pass' was expected"),
    ("approved knowledge not approved by the user",
     broken("approved_knowledge", lambda r: r.update(approved_by="agent")), "'user' was expected"),
    ("provider record carrying a key",
     broken("provider_usage", lambda r: r.update(api_key="x")), "api_key"),
    ("credential nested anywhere",
     broken("video_analysis", lambda r: r["method"].update(Authorization="y")), "credential-like key"),
    ("agent allowed to publish", broken("agent", lambda r: r.update(may_publish=True)), "False was expected"),
    ("windows absolute path", broken("project", lambda r: r.update(path="C:\\work\\demo")), "does not match"),
    ("backslash path", broken("project", lambda r: r.update(path="work\\demo")), "does not match"),
    ("legacy engine without pin",
     broken("project", lambda r: r["engines"].update(audio={"kind": "legacy", "path": "x/tools/make_audio.py"})), "'sha256' is a required"),
    ("pinned-commit engine without commit",
     broken("project", lambda r: r["engines"].update(audio={"kind": "canonical_at_commit", "path": "a.py"})), "'commit' is a required"),
    ("reference with neither path nor url", broken("reference", lambda r: r.pop("path")), "is not valid under any"),
    ("unknown field", broken("project", lambda r: r.update(colour="red")), "Additional properties"),
    ("bad timestamp", broken("task", lambda r: r.update(started_at="yesterday")), "does not match"),
    ("unknown schema tag", {"schema": "banana/1", "id": "x"}, "unknown or missing schema"),
    ("human stage run by an agent",
     broken("pipeline", lambda r: r["stages"][1].update(agent="qa-reviewer")), "'user' was expected"),
    ("human stage with a command",
     broken("pipeline", lambda r: r["stages"][1].update(command=["x"])), "should not be valid"),
]


class Schemas(unittest.TestCase):
    def test_every_schema_is_valid_draft_2020_12_with_unique_id(self):
        from jsonschema import Draft202012Validator
        ids = []
        for p in forge.SCHEMAS.glob("*.schema.json"):
            s = forge.read_json(p)
            Draft202012Validator.check_schema(s)
            ids.append(s["$id"])
            self.assertTrue(s["$id"].endswith(p.name), p.name)
        self.assertEqual(len(ids), len(set(ids)))

    def test_required_kinds_exist(self):
        have = {p.name.split(".")[0] for p in forge.SCHEMAS.glob("*.schema.json")}
        self.assertEqual(set(VALID) | {"common"}, have)

    def test_valid_examples_pass(self):
        for kind, rec in VALID.items():
            with self.subTest(kind):
                self.assertEqual(forge.validate_record(rec), [])

    def test_rule_violations_are_rejected(self):
        for name, rec, needle in INVALID:
            with self.subTest(name):
                errs = forge.validate_record(rec)
                self.assertTrue(errs, f"{name}: accepted but should fail")
                self.assertTrue(any(needle in e for e in errs), f"{name}: {errs}")


class Records(unittest.TestCase):
    def test_all_repo_records_validate(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = forge.main(["validate"])
        self.assertEqual(rc, 0, buf.getvalue())

    def test_no_approved_knowledge_without_user(self):
        # approvals come only from the user, on a candidate that passed all three checks
        d = forge.DATA / "knowledge" / "approved"
        for p in (d.glob("*.json") if d.exists() else []):
            a = forge.read_json(p)
            with self.subTest(a["id"]):
                self.assertEqual(a["approved_by"], "user")
                self.assertTrue(a["approval_note"].strip())
                c = forge.read_json(forge.DATA / "knowledge" / "candidates" / f"{a['candidate_id']}.json")
                self.assertEqual(c["status"], "approved")
                self.assertEqual(set(c["checks"].values()), {"pass"})

    def test_every_project_folder_is_registered_and_paths_exist(self):
        recs = {r["id"]: r for _, r in forge.iter_records(forge.DATA / "projects")}
        for pdir in forge.project_dirs():
            self.assertIn(pdir.name, recs)
        for r in recs.values():
            self.assertTrue((forge.REPO / r["path"]).is_dir(), r["path"])
            for e in r["engines"].values():
                if e["kind"] in ("legacy", "canonical"):
                    self.assertTrue((forge.REPO / e["path"]).exists(), e["path"])
            for v in r["renders"]:
                if v.get("tracked_in_git"):
                    self.assertTrue((forge.REPO / v["path"]).exists(), v["path"])

    def test_legacy_engines_untouched(self):
        for _, r in forge.iter_records(forge.DATA / "projects"):
            for e in r["engines"].values():
                if e["kind"] == "legacy":
                    self.assertEqual(forge.sha256(forge.REPO / e["path"]), e["sha256"], e["path"])


class Decisions(unittest.TestCase):
    def test_log_parses_in_order(self):
        ds = forge.parse_decisions()
        self.assertGreaterEqual(len(ds), 8)
        self.assertEqual([d["id"] for d in ds], [f"D-{i:03d}" for i in range(1, len(ds) + 1)])
        for d in ds:
            self.assertEqual(forge.validate_record(d), [], d["id"])

    def test_parser_handles_wrapped_lines(self):
        ds = forge.parse_decisions("## D-001 — T\n- **Date:** 2026-01-01\n- **Status:** accepted\n- **Context:** a\n  b\n- **Decision:** c\n")
        self.assertEqual(ds[0]["context"], "a b")


class Database(unittest.TestCase):
    def test_build_matches_records(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "f.sqlite"
            counts = forge.db_build(out)
            con = sqlite3.connect(out)
            n = con.execute("select count(*) from records").fetchone()[0]
            self.assertEqual(n, sum(1 for _ in forge.iter_records()))
            self.assertEqual(con.execute("select count(*) from decisions").fetchone()[0], counts["decision"])
            self.assertEqual(con.execute("select count(*) from projects").fetchone()[0], len(forge.project_dirs()))
            row = con.execute("select audio_engine from projects where id='dar-coffee-demo'").fetchone()
            self.assertEqual(row[0], "canonical_at_commit")
            con.close()
            forge.db_build(out)   # rebuild is idempotent
            con = sqlite3.connect(out)
            self.assertEqual(con.execute("select count(*) from records").fetchone()[0], n)
            con.close()

    def test_export_bundle_roundtrips(self):
        b = json.loads(json.dumps(forge.export_bundle(), ensure_ascii=False))
        for kind, recs in b["records"].items():
            for r in recs:
                self.assertEqual(forge.validate_record(r), [])


class Portability(unittest.TestCase):
    """Windows 11 compatibility, checked statically on any OS."""
    FILES = sorted((forge.SKILL / "scripts").glob("*.py")) + [FORGE_DIR / "forge.py"]

    def test_text_io_names_utf8(self):
        for p in self.FILES:
            src = p.read_text(encoding="utf-8")
            for m in re.finditer(r"\.(read_text|write_text)\(([^\n]*)", src):
                with self.subTest(file=p.name, call=m.group(0)[:60]):
                    self.assertIn("encoding", m.group(2))

    def test_no_shell_and_no_bash(self):
        for p in self.FILES:
            src = p.read_text(encoding="utf-8")
            self.assertNotIn("shell=True", src, p.name)
            self.assertNotIn("os.system(", src, p.name)
            self.assertNotRegex(src, r"\[\s*[\"'](bash|sh)[\"']", p.name)

    def test_linux_only_paths_are_guarded(self):
        for p in self.FILES:
            src = p.read_text(encoding="utf-8")
            for m in re.finditer(r"[\"'](/root/|/usr/)[^\"']*[\"']", src):
                line = src[src.rfind("\n", 0, m.start()) + 1: src.find("\n", m.end())]
                nxt = src[m.end(): m.end() + 200]
                with self.subTest(file=p.name, path=m.group(0)):
                    self.assertTrue("exists" in line or "exists" in nxt, line)

    def test_records_use_posix_relative_paths(self):
        for p, r in forge.iter_records():
            for v in re.findall(r'"(?:path|render_path|golden_output|contact_sheet)": "([^"]+)"', json.dumps(r, ensure_ascii=False)):
                self.assertFalse("\\" in v or re.match(r"^[A-Za-z]:|^/", v), f"{p.name}: {v}")


@unittest.skipUnless(SLOW, "FORGE_FAST set")
class Engines(unittest.TestCase):
    def test_every_pinned_engine_reproduces_its_golden_audio(self):
        for _, r in forge.iter_records(forge.DATA / "projects"):
            if (r.get("engines", {}).get("audio") or {}).get("kind") == "none":
                continue                                   # footage projects keep their own sound: nothing to regenerate
            with self.subTest(r["id"]):
                status, msg = forge.verify_engine(r)
                self.assertEqual(status, "pass", msg)

    def test_verification_does_not_touch_projects(self):
        r = forge.load_project("motion-ad")
        mix = forge.REPO / "motion-ad" / "audio" / "mix.wav"
        before = (mix.stat().st_mtime_ns, forge.sha256(mix))
        forge.verify_engine(r)
        self.assertEqual(before, (mix.stat().st_mtime_ns, forge.sha256(mix)))

    def test_changed_legacy_engine_is_refused(self):
        r = copy.deepcopy(forge.load_project("motion-ad"))
        r["engines"]["audio"]["sha256"] = "0" * 64
        status, msg = forge.verify_engine(r)
        self.assertEqual(status, "fail")
        self.assertIn("changed", msg)


@unittest.skipUnless(SLOW and shutil.which("ffmpeg"), "needs ffmpeg")
class QA(unittest.TestCase):
    def test_qa_on_a_temp_project_writes_a_valid_report(self):
        src = forge.REPO / "dar-coffee-demo" / "renders" / "dar-coffee-demo-60fps.mp4"
        with tempfile.TemporaryDirectory(dir=forge.REPO) as td:   # inside the repo so paths are repo-relative
            pdir = Path(td) / "qa-proj"; (pdir / "renders").mkdir(parents=True)
            (pdir / "hyperframes.json").write_text("{}", encoding="utf-8")
            rep = forge.qa(pdir, src, cols=6, every=2.0)
            self.assertTrue((pdir / "renders" / "qa" / "contact.png").stat().st_size > 1000)
            self.assertEqual(forge.validate_record(rep), [])
            self.assertAlmostEqual(rep["media"]["duration_s"], 18, delta=0.2)
            self.assertIn("integrated_lufs", rep["loudness"])


if __name__ == "__main__":
    unittest.main()
