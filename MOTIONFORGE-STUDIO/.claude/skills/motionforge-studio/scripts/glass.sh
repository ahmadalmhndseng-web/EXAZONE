#!/usr/bin/env bash
# Style 34, glass and neon: hands a studio project's voice, speaker and pictures to the glass tool and makes its folder ready. Safe to run again.
# Usage: glass.sh <project> [options of mfs glass, such as --brief brief.json or --colors "#ff7426,#1d3f8c"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: glass.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
command -v node >/dev/null || { echo "Node is missing. It draws the pictures: nodejs.org" >&2; exit 1; }
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" glass "$project" "$@"
F="$project/glass"
mkdir -p "$F/engine" "$F/sounds"
cp "$here/../neon/engine/room.jpg" "$here/../neon/engine/icons.js" "$F/engine/"   # the studio for a voice alone and the icons, as in style 33
cp -R "$here/../glass/engine/." "$F/engine/"
mv "$F/engine/index.html" "$F/index.html"
mkdir -p "$F/img"
cp -n "$here/../clippings/sounds/"*.wav "$F/sounds/" 2>/dev/null || true
echo "READY.
PY=$(dirname "$mfs")/python
REEL=$(cd "$here/../reel" && pwd -P)
CLIP=$(cd "$here/../clippings" && pwd -P)
F=$F
Pictures: \$PY \$CLIP/scripts/archive.py \$F find \"old map\"    then    \$PY \$CLIP/scripts/archive.py \$F get map \"Exact file name.jpg\"
          or things on white: \$PY \$REEL/scripts/photos.py \$F find \"wall clock\"    then    get clock=<id>    then    \$PY \$REEL/scripts/cutout.py \$F
Look:     node \$REEL/scripts/render.mjs \$F sheet 0 6
Preview:  node \$REEL/scripts/render.mjs \$F info && node \$REEL/scripts/render.mjs \$F preview && \$PY \$REEL/scripts/mix.py \$F preview && \$PY \$CLIP/scripts/check.py \$F"
