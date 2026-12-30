#!/usr/bin/env bash
# Puts the MotionForge Studio skill into Claude Code and Google Antigravity on a Mac or Linux.   bash install.sh [--no-studio]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"; name=motionforge-studio
[ -f "$here/$name/SKILL.md" ] || { echo "The folder $name must lie beside this file: unpack the whole zip first." >&2; exit 1; }
places=("$HOME/.claude/skills" "$HOME/.gemini/config/skills")
[ -d "$HOME/.gemini/antigravity" ] && places+=("$HOME/.gemini/antigravity/skills")   # older versions of Antigravity look here
for d in "${places[@]}"; do
  mkdir -p "$d"
  if [ -e "$d/$name" ] || [ -L "$d/$name" ]; then
    grep -qs "^name: $name" "$d/$name/SKILL.md" || { echo "$d/$name is something else, so it is left alone." >&2; continue; }
    old="$HOME/.$name-before"; mkdir -p "$old"; mv "$d/$name" "$old/$(date +%Y%m%d-%H%M%S)-$(basename "$(dirname "$d")")"
    echo "The version that was there is kept in $old"
  fi
  cp -R "$here/$name" "$d/$name"; echo "Skill: $d/$name"
done
[ "${1:-}" = --no-studio ] || (cd "$HOME" && bash "$HOME/.claude/skills/$name/scripts/studio.sh")
echo "Done. Close Claude Code or Antigravity and open it again, then write: اريد اعمل اعلان"
