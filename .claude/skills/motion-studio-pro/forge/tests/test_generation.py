"""Phase 9: generation behind a cost gate. Local recipes are deterministic and free; paid, agent-side
providers cannot be run by Python and cannot be recorded without the user's words."""
import io, json, shutil, subprocess, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

FORGE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FORGE_DIR))
import forge, generation as G, providers as P  # noqa: E402

HAVE_FFMPEG = bool(shutil.which("ffmpeg"))


class Recipes(unittest.TestCase):
    def test_params(self):
        self.assertEqual(G.params_for("gradient", {"angle": 0})["angle"], 0)
        with self.assertRaises(KeyError):
            G.params_for("gradient", {"nope": 1})
        with self.assertRaises(KeyError):
            G.params_for("photoreal", {})
        self.assertEqual(G.parse_params(["count=5", "colors=[\"#fff\",\"#000\"]", "bg=#123456"]),
                         {"count": 5, "colors": ["#fff", "#000"], "bg": "#123456"})

    def test_pixels(self):
        g = G.gradient(40, 80, G.params_for("gradient", {"colors": ["#000000", "#ffffff"], "angle": 90}))
        self.assertLess(g[0].mean(), 0.01); self.assertGreater(g[-1].mean(), 0.99)        # top dark, bottom light
        b1 = G.bokeh(60, 100, G.params_for("bokeh", {})); b2 = G.bokeh(60, 100, G.params_for("bokeh", {}))
        self.assertTrue((b1 == b2).all())                                                  # seeded
        self.assertFalse((b1 == G.bokeh(60, 100, G.params_for("bokeh", {"seed": 8}))).all())
        self.assertGreater(b1.max(), G._rgb("#0b1220").max() + 0.1)                        # discs are there
        gr = G.grain(50, 50, G.params_for("grain", {}))
        self.assertAlmostEqual(float(gr.mean()), 0.5, delta=0.02)

    def test_drift_loops(self):
        p = G.params_for("bokeh-drift", {"duration_s": 1.0, "fps": 10})
        frames = list(G.bokeh_drift_frames(40, 70, p))
        self.assertEqual(len(frames), 10)
        step = abs(frames[1] - frames[0]).mean()
        seam = abs(frames[0] - frames[-1]).mean()
        self.assertLess(seam, step * 1.5)                 # last frame -> first is one ordinary step: no jump
        self.assertGreater(abs(frames[5] - frames[0]).mean(), step)                       # it does move

    @unittest.skipUnless(HAVE_FFMPEG, "ffmpeg missing")
    def test_render_files(self):
        with tempfile.TemporaryDirectory() as td:
            a = G.render("bokeh", {}, 108, 192, Path(td) / "a.png")
            b = G.render("bokeh", {}, 108, 192, Path(td) / "b.png")
            self.assertEqual(a, {"width": 108, "height": 192})
            self.assertEqual(forge.sha256(Path(td) / "a.png"), forge.sha256(Path(td) / "b.png"))
            v = G.render("bokeh-drift", {"duration_s": 1.0, "fps": 10}, 108, 192, Path(td) / "v.mp4")
            self.assertEqual(v["duration_s"], 1.0)
            info = forge.probe(Path(td) / "v.mp4")
            self.assertEqual((info["width"], info["height"]), (108, 192))


class Routing(unittest.TestCase):
    def test_image_and_video_route_local_first(self):
        pol = P.load_policy()
        for cap in ("image", "video"):
            self.assertEqual(pol["capabilities"][cap]["order"][0], "local-procedural")
            ok = P.Probe("available")
            ch = P.route(cap, probes={"local-procedural": ok, "elevenlabs-mcp": ok})
            self.assertEqual(ch.provider, "local-procedural")
            ch = P.route(cap, allow_paid=True, probes={"local-procedural": P.Probe("not_installed"), "elevenlabs-mcp": ok})
            self.assertIsNone(ch.provider)                # agent-side is never run by a script, even when paid is allowed

    def test_schema_gate(self):
        base = {"schema": "generated_asset/1", "id": "xp-1", "project_id": "xp", "kind": "image", "purpose": "background",
                "prompt": "a calm sky", "provider": "elevenlabs-mcp", "paid": True, "side": "agent",
                "status": "approved", "created_at": "2026-12-15T00:00:00Z"}
        self.assertTrue(forge.validate_record(base))     # paid + approved without the user's words
        base["approval"] = {"by": "user", "said": "موافق", "at": "2026-12-15T00:00:00Z"}
        self.assertEqual(forge.validate_record(base), [])
        bad = dict(base, approval=dict(base["approval"], by="agent"))
        self.assertTrue(forge.validate_record(bad))
        both = dict(base, recipe={"name": "bokeh", "params": {}})
        self.assertTrue(forge.validate_record(both))     # prompt OR recipe
        gen = dict(base, status="generated")
        self.assertTrue(forge.validate_record(gen))      # generated needs output + rights


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg missing")
class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(dir=forge.REPO)          # inside the repo: paths stay repo-relative
        root = Path(self.td.name)
        self.pdir = root / "proj"; self.pdir.mkdir()
        (self.pdir / "index.html").write_text('<div data-composition-id="main" data-width="108" data-height="192"></div>',
                                              encoding="utf-8")
        data = root / "data"; (data / "projects").mkdir(parents=True)
        (data / "projects" / "proj.json").write_text(json.dumps({"id": "proj", "path": forge.rel(self.pdir)}), encoding="utf-8")
        self.p = mock.patch.object(forge, "DATA", data); self.p.start()

    def tearDown(self):
        self.p.stop(); self.td.cleanup()

    def cli(self, *a):
        with redirect_stdout(io.StringIO()):
            return forge.main(list(a))

    def test_local_recipe_end_to_end(self):
        self.cli("gen", "plan", "proj", "--kind", "video", "--purpose", "drifting background", "--recipe", "bokeh-drift",
                 "--param", "duration_s=1.0", "--param", "fps=10", "--id", "proj-bg")
        rec = forge.load_asset("proj-bg")
        self.assertEqual((rec["status"], rec["paid"], rec["cost"]["amount"]), ("planned", False, 0))
        self.cli("gen", "run", "proj-bg")
        rec = forge.load_asset("proj-bg")
        self.assertEqual(rec["status"], "generated")
        out = forge.REPO / rec["output"]["path"]
        self.assertTrue(out.is_file()); self.assertEqual(rec["output"]["sha256"], forge.sha256(out))
        self.assertEqual(rec["rights"], "original_procedural")
        self.assertEqual(forge.validate_record(rec), [])
        self.assertTrue(list((forge.DATA / "history").glob("proj-asset_generated-*.json")))
        with self.assertRaises(SystemExit):
            self.cli("gen", "run", "proj-bg")                       # once generated, never re-run over the file
        with self.assertRaises(SystemExit):
            forge.gen_reject("proj-bg", "x")                        # and never deleted

    def test_recipe_kind_must_match(self):
        with self.assertRaises(SystemExit):
            forge.gen_plan("proj", "video", "x bg", recipe="gradient")

    def test_paid_needs_the_users_words(self):
        rec = forge.gen_plan("proj", "image", "hero product shot", prompt="a bottle on sand", aid="proj-hero")
        self.assertEqual((rec["provider"], rec["paid"], rec["side"]), ("elevenlabs-mcp", True, "agent"))
        f = Path(self.td.name) / "made.png"
        G.render("gradient", {}, 108, 192, f)
        with self.assertRaises(SystemExit):
            forge.gen_run("proj-hero")                               # not approved
        with self.assertRaises(SystemExit):
            forge.gen_register("proj-hero", f)                       # not approved
        with self.assertRaises(SystemExit):
            forge.gen_approve("proj-hero", "  ")                     # no words, no approval
        forge.gen_approve("proj-hero", "اعتمد التكلفة")
        with self.assertRaises(SystemExit):
            forge.gen_run("proj-hero")                               # approved, but Python never calls the connector
        rec = forge.gen_register("proj-hero", f, source="test")
        self.assertEqual((rec["status"], rec["rights"], rec["approval"]["said"]), ("generated", "provider_terms", "اعتمد التكلفة"))
        self.assertEqual(forge.validate_record(rec), [])


if __name__ == "__main__":
    unittest.main()
