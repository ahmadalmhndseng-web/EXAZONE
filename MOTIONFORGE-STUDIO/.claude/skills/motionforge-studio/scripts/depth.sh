#!/usr/bin/env bash
# Style 31, documentary in depth: hands a studio project's voice and pictures to the depth tool and makes its folder ready. Safe to run again.
# Usage: depth.sh <project> [options of mfs depth, such as --brief brief.json or --colors "#ff7426,#1d3f8c"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: depth.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
command -v node >/dev/null || { echo "Node is missing. It draws the pictures: nodejs.org" >&2; exit 1; }
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" depth "$project" "$@"
F="$project/depth"
mkdir -p "$F/engine" "$F/sounds"
cp -R "$here/../reel/engine/." "$F/engine/"        # the fonts are shared with style 29
cp -R "$here/../clippings/engine/fonts/." "$F/engine/fonts/"
rm -f "$F/engine/kit.js"
cp -R "$here/../depth/engine/." "$F/engine/"
mv "$F/engine/index.html" "$F/index.html"
cp -n "$here/../clippings/sounds/"*.wav "$F/sounds/" 2>/dev/null || true
echo "READY.
PY=$(dirname "$mfs")/python
REEL=$(cd "$here/../reel" && pwd -P)
CLIP=$(cd "$here/../clippings" && pwd -P)
F=$F
Pictures: \$PY \$CLIP/scripts/archive.py \$F find \"octopus engraving\"    then    \$PY \$CLIP/scripts/archive.py \$F get octopus \"Exact file name.jpg\"
          or things on white: \$PY \$REEL/scripts/photos.py \$F find \"wall clock\"    then    get clock=<id>    then    \$PY \$REEL/scripts/cutout.py \$F
Look:     node \$REEL/scripts/render.mjs \$F sheet 0 6
Preview:  node \$REEL/scripts/render.mjs \$F info && node \$REEL/scripts/render.mjs \$F preview && \$PY \$REEL/scripts/mix.py \$F preview && \$PY \$CLIP/scripts/check.py \$F"
