#!/usr/bin/env bash
# Style 29, the cinematic reel: hands a studio project's voice and pictures to the reel tool and makes its folder ready. Safe to run again.
# Usage: reel.sh <project> [options of mfs reel, such as --brief brief.json or --colors "#7c3aec"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: reel.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
command -v node >/dev/null || { echo "Node is missing. It draws the pictures: nodejs.org" >&2; exit 1; }
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" reel "$project" "$@"
mkdir -p "$project/reel/engine"
cp -R "$here/../reel/engine/." "$project/reel/engine/"
mv "$project/reel/engine/index.html" "$project/reel/index.html"
echo "READY.
PY=$(dirname "$mfs")/python
REEL=$(cd "$here/../reel" && pwd -P)
F=$project/reel
Photos:   \$PY \$REEL/scripts/photos.py \$F find \"wall clock\"    then    \$PY \$REEL/scripts/photos.py \$F get clock=<id>    then    \$PY \$REEL/scripts/cutout.py \$F
Look:     node \$REEL/scripts/render.mjs \$F sheet 0 6
Preview:  node \$REEL/scripts/render.mjs \$F info && node \$REEL/scripts/render.mjs \$F preview && \$PY \$REEL/scripts/mix.py \$F preview && \$PY \$REEL/scripts/check.py \$F"
