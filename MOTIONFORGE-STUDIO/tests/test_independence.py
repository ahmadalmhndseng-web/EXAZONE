"""The studio must stand alone: no reference to, or use of, any other project."""
import ast
import re
import sys

from mfs_core import paths

# templates/ is a library of web pages with tools of its own that the skill carries; no studio code uses it
CODE = [p for p in paths.ROOT.glob("*/**/*.py") if not {".venv", ".blender", ".cache", "build", "templates"} & set(p.parts)]


def test_no_reference_to_motionforge_ai():
    for p in [*CODE, paths.ROOT / "pyproject.toml", paths.CONFIG]:
        if p.name != "test_independence.py":
            assert not re.search(r"motionforge[\s_-]*ai\b", p.read_text(encoding="utf-8"), re.I), p


def test_imports_come_only_from_the_studio_its_dependencies_or_python():
    allowed = {"numpy", "scipy", "cv2", "skia", "uharfbuzz", "fontTools", "onnxruntime", "moderngl", "ai_edge_litert", "sherpa_onnx", "soundfile",
               "kokoro_onnx", "certifi", "imageio_ffmpeg",  # the paper collage kit when it is used alone, without the studio
               "diorama_kit",  # the studio's own, read by style 36 inside Blender
               "bpy", "bmesh", "mathutils",  # Blender, on request, in an environment and a process of its own
               "pytest", "edge_tts", "media", "e2e", "test_type_motion", "test_collage_style"}
    for p in CODE:
        if p.is_relative_to(paths.ROOT / "projects"):  # one-off scripts of a film, such as models built in Blender, are not the studio
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and not n.level else []
            for m in mods:
                top = m.split(".")[0]
                beside = (p.parent / f"{top}.py").is_file()  # a script may use the file next to it, which is checked too
                assert top in allowed or top.startswith("mfs_") or top in sys.stdlib_module_names or beside, f"{p}: {m}"


def test_engines_do_not_import_the_pipeline():
    for p in CODE:
        if "mfs_core" not in p.parts and "tests" not in p.parts and not p.is_relative_to(paths.ROOT / "projects"):
            assert not re.search(r"mfs_core(\.| import )(pipeline|director|cli)", p.read_text(encoding="utf-8")), p


def test_every_engine_directory_exists():
    for d in ("studio-core footage-intelligence subject-isolation rotoscoping-engine typography-engine motion-graphics-engine smart-compositing "
              "audio-intelligence layer-timeline render-engine review-engine quality-control project-manager shared-assets tests documentation").split():
        assert (paths.ROOT / d).is_dir(), d
