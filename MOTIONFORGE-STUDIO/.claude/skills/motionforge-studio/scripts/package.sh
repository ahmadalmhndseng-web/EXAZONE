#!/usr/bin/env bash
# Pack this skill together with the committed studio code into one motionforge-studio.skill file.
# The 177 MB of template files that are unchanged from their source stay out; templates/scripts/avl.py brings them the first time.
# --full also makes motionforge-studio-full.zip, for a computer, with every template and all the music inside (about 200 MB).
# Usage: package.sh <output folder> [--full]
set -euo pipefail
skill="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
studio="$(cd "$skill/../../.." && pwd -P)"
out="$(mkdir -p "$1" && cd "$1" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/motionforge-studio/assets"
cp -r "$skill/SKILL.md" "$skill/references" "$skill/scripts" "$tmp/motionforge-studio/"
rm "$tmp/motionforge-studio/scripts/package.sh"
python3 -I - "$skill/templates" "$tmp/motionforge-studio/templates" <<'PY'
import json, pathlib, shutil, sys
a, b = map(pathlib.Path, sys.argv[1:])
away = json.loads((a / "upstream.json").read_text(encoding="utf-8"))["files"]
for f in a.rglob("*"):
    rel = f.relative_to(a)
    if f.is_file() and "__pycache__" not in rel.parts and not (rel.parts[0] == "library" and rel.relative_to("library").as_posix() in away):
        (b / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, b / rel)
(b / "SKILL.md").rename(b / "GUIDE.md")  # a .skill file holds one SKILL.md
PY
cp -r "$skill/screen" "$tmp/motionforge-studio/screen"
(cd "$tmp/motionforge-studio/screen" && rm -rf .claude-plugin README.md node_modules && mv SKILL.md GUIDE.md && sed -i 's/`SKILL\.md`/`GUIDE.md`/g' cloud/CLOUD.md)
cp -r "$skill/reel" "$tmp/motionforge-studio/reel"
cp -r "$skill/clippings" "$tmp/motionforge-studio/clippings"
cp -r "$skill/depth" "$tmp/motionforge-studio/depth"
cp -r "$skill/room" "$tmp/motionforge-studio/room"
cp -r "$skill/neon" "$tmp/motionforge-studio/neon"
cp -r "$skill/glass" "$tmp/motionforge-studio/glass"
cp -r "$skill/rope" "$tmp/motionforge-studio/rope"
cp -r "$skill/door" "$tmp/motionforge-studio/door"
cp -r "$skill/oldbook" "$tmp/motionforge-studio/oldbook"
cp -r "$skill/pageburst" "$tmp/motionforge-studio/pageburst"
mv "$tmp/motionforge-studio/oldbook/SKILL.md" "$tmp/motionforge-studio/oldbook/GUIDE.md"
find "$tmp/motionforge-studio" -name __pycache__ -prune -exec rm -rf {} +
(cd "$studio" && git archive --format=tar HEAD . ':(exclude).claude') | gzip -9 > "$tmp/motionforge-studio/assets/studio.tar.gz"
rm -f "$out/motionforge-studio.skill"
(cd "$tmp" && python3 -m zipfile -c "$out/motionforge-studio.skill" motionforge-studio)
echo "$out/motionforge-studio.skill"
# The same skill for a computer: one zip with installers that put it in Claude Code and in Google Antigravity
cp "$skill/install/"* "$tmp/"
rm -f "$out/motionforge-studio-claude-antigravity.zip"
(cd "$tmp" && python3 -m zipfile -c "$out/motionforge-studio-claude-antigravity.zip" motionforge-studio $(cd "$skill/install" && ls))
echo "$out/motionforge-studio-claude-antigravity.zip"
if [ "${2:-}" = --full ]; then
  rsync -a --exclude __pycache__ --exclude SKILL.md "$skill/templates/" "$tmp/motionforge-studio/templates/" 2>/dev/null || {
    (cd "$skill/templates" && tar -cf - --exclude=__pycache__ --exclude=./SKILL.md .) | tar -xf - -C "$tmp/motionforge-studio/templates"; }
  rm -f "$out/motionforge-studio-full.zip"
  (cd "$tmp" && python3 -m zipfile -c "$out/motionforge-studio-full.zip" motionforge-studio $(cd "$skill/install" && ls))
  echo "$out/motionforge-studio-full.zip"
fi
