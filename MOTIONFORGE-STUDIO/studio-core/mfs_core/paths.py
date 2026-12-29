import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "studio.json"
FONTS = ROOT / "shared-assets" / "fonts"
STYLES = ROOT / "shared-assets" / "styles"
PROPS = ROOT / "shared-assets" / "props"
SCENES = ROOT / "shared-assets" / "scenes"
MODELS = Path(os.environ.get("MFS_MODELS", ROOT / "shared-assets" / "models"))
CACHE = Path(os.environ.get("MFS_CACHE", ROOT / ".cache"))
BLENDER = ROOT / ".blender"  # its own Python, apart from the studio's (mfs setup --blender)
