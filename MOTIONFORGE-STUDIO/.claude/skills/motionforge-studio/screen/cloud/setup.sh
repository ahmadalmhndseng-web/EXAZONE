#!/usr/bin/env bash
# Makes a work folder that runs without downloading anything, where a browser and FFmpeg are already installed (a Claude Code cloud session):
#   bash setup.sh <work folder>
# With MotionForge Studio beside it, listening and lifting the speaker off his background work on Linux too (engine/ears, engine/person).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"; work="${1:?usage: setup.sh <work folder>}"
mkdir -p "$work"; work="$(cd "$work" && pwd)"
cp -r "$skill/engine" "$skill/montage.mjs" "$skill/package.json" "$work/"
[ -d "$work/example" ] || cp -r "$skill/template" "$work/example"

mods="$work/node_modules"; mkdir -p "$mods"
global="$(npm root -g 2>/dev/null || true)"
if [ ! -e "$mods/playwright" ] && [ -d "$global/playwright" ]; then ln -s "$global/playwright" "$mods/playwright"; fi
mine="$HOME/.cache/reel-maker/node_modules/playwright"
if [ ! -e "$mods/playwright" ] && [ -d "$mine" ]; then ln -s "$mine" "$mods/playwright"; fi
if [ ! -e "$mods/ffmpeg-static" ] && ff="$(command -v ffmpeg)"; then
  mkdir -p "$mods/ffmpeg-static"; echo '{"name":"ffmpeg-static","version":"0.0.0","main":"index.js"}' > "$mods/ffmpeg-static/package.json"
  echo "module.exports = '$ff';" > "$mods/ffmpeg-static/index.js"
fi

# the studio: named in MFS_HOME, in a folder above this one, or where the packed skill puts it
studio="${MFS_HOME:-}"; d="$(cd "$here" && pwd -P)"
while [ -z "$studio" ] && [ "$d" != / ]; do [ -d "$d/MOTIONFORGE-STUDIO" ] && studio="$d/MOTIONFORGE-STUDIO"; d="$(dirname "$d")"; done
[ -n "$studio" ] || [ ! -d "$HOME/motionforge-studio/studio-core" ] || studio="$HOME/motionforge-studio"
py="$studio/.venv/bin/python"
if [ -n "$studio" ] && [ -x "$py" ]; then
  for n in ears person; do
    printf '#!/bin/sh\nexec "%s" "%s/%s.py" "$@"\n' "$py" "$here" "$n" > "$work/engine/$n"; chmod +x "$work/engine/$n"
  done
elif [ -n "$studio" ]; then echo "The studio is at $studio but is not set up yet: bash $studio/setup.sh, then this again."
else echo "MotionForge Studio was not found: the speaker will be shown inside a frame, and listening needs Whisper."; fi
cd "$work" && node montage.mjs setup
