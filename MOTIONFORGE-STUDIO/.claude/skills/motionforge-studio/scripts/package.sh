#!/usr/bin/env bash
# Pack this skill together with the committed studio code into one motionforge-studio.skill file.
# Usage: package.sh <output folder>
set -euo pipefail
skill="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
studio="$(cd "$skill/../../.." && pwd -P)"
out="$(mkdir -p "$1" && cd "$1" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/motionforge-studio/assets"
cp -r "$skill/SKILL.md" "$skill/references" "$skill/scripts" "$tmp/motionforge-studio/"
rm "$tmp/motionforge-studio/scripts/package.sh"
(cd "$studio" && git archive --format=tar HEAD . ':(exclude).claude') | gzip -9 > "$tmp/motionforge-studio/assets/studio.tar.gz"
rm -f "$out/motionforge-studio.skill"
(cd "$tmp" && python3 -m zipfile -c "$out/motionforge-studio.skill" motionforge-studio)
echo "$out/motionforge-studio.skill"
