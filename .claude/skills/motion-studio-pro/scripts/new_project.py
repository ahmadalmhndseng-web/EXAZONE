"""Scaffold a HyperFrames ad project from a skill template.
Usage: python3 -I new_project.py <dest> --template kinetic-promo|chat-story|vo-explainer [--name my-ad] [--fonts <pairing>]
Pairings (scripts/font_library.py list): modern (default Cairo), friendly, street, premium, heritage, corporate, playful.
Copies the template + shared fonts/vendor, the colour-emoji font, writes meta.json/package.json.
"""
import json, shutil, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
args = sys.argv[1:]
dest = Path(args[0]).resolve()
tpl = args[args.index("--template") + 1] if "--template" in args else "kinetic-promo"
name = args[args.index("--name") + 1] if "--name" in args else dest.name
src = SKILL / "assets" / "templates" / tpl
if not src.exists():
    sys.exit(f"unknown template {tpl}: " + ", ".join(p.name for p in (SKILL / 'assets' / 'templates').iterdir()))
if dest.exists() and any(dest.iterdir()):
    sys.exit(f"{dest} is not empty")
shutil.copytree(src, dest, dirs_exist_ok=True)
shared = SKILL / "assets" / "shared"
shutil.copytree(shared / "fonts", dest / "fonts", dirs_exist_ok=True)
shutil.copytree(shared / "vendor", dest / "vendor", dirs_exist_ok=True)
for p in ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"]:
    if Path(p).exists():
        shutil.copy(p, dest / "fonts" / "NotoColorEmoji.ttf"); break
else:
    try:                                  # fc-list is Linux/macOS only; on Windows just warn
        out = subprocess.run(["fc-list"], capture_output=True, text=True).stdout
    except (FileNotFoundError, OSError):
        out = ""
    hit = [l.split(":")[0] for l in out.splitlines() if "ColorEmoji" in l]
    if hit: shutil.copy(hit[0], dest / "fonts" / "NotoColorEmoji.ttf")
    else: print("!! no colour-emoji font found; avoid emoji or install fonts-noto-color-emoji")
(dest / "meta.json").write_text(json.dumps({"id": name, "name": name}, indent=2), encoding="utf-8")
pk = dest / "package.json"
d = json.loads(pk.read_text(encoding="utf-8")); d["name"] = name; pk.write_text(json.dumps(d, indent=2), encoding="utf-8")
for sub in ["assets", "audio/vo", "renders"]:
    (dest / sub).mkdir(parents=True, exist_ok=True)
if "--fonts" in args and args[args.index("--fonts") + 1] != "modern":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import font_library
    font_library.apply(dest, args[args.index("--fonts") + 1])
print(f"scaffolded {tpl} -> {dest}")
