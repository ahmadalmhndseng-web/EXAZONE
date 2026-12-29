#!/usr/bin/env bash
# Style 26, the screen: hands a studio project's tidied speech to the screen tool and makes its work folder ready. Safe to run again.
# Usage: screen.sh <project>
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: screen.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" screen "$project"
MFS_HOME="${mfs%/.venv/bin/mfs}" bash "$here/../screen/cloud/setup.sh" "$project/screen"
echo "READY. Go on in: cd $project/screen"
echo "Words of this film:  film/transcript.txt      Cut:  node montage.mjs cut film --words A-B --keep-pauses --color"
