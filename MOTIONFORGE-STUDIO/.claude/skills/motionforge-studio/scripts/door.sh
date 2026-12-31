#!/usr/bin/env bash
# Style 36, two worlds: hands a studio project's voice and pictures to the tool and makes its folder ready. Safe to run again.
# Usage: door.sh <project> [options of mfs door, such as --brief brief.json or --colors "#7b3aec"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: door.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" door "$project" "$@"
F="$project/door"
studio="$(cd "$(dirname "$mfs")/../.." && pwd -P)"
[ -e "${MFS_BLENDER:-$studio/.blender}" ] || echo "Blender is missing. Ask first (430 MB to load, 1.3 GB on disk), then: $mfs setup --blender"
echo "READY.
PY=$(dirname "$mfs")/python
FILM=$(cd "$here/../door/engine" && pwd -P)/film.py
MIX=$(cd "$here/../reel/scripts" && pwd -P)/mix.py
F=$F
Plan:     \$F/film.json   (door/GUIDE.md says what to do with it)
Look:     \$PY \$FILM \$F look            or at some seconds: look 1.2 3.4
Preview:  \$PY \$FILM \$F preview && \$PY \$MIX \$F preview      (in the background: 2 to 3 minutes for each second of film on 4 processors)
Final:    \$PY \$FILM \$F final && \$PY \$MIX \$F final          (about 9 times as long as the preview)"
