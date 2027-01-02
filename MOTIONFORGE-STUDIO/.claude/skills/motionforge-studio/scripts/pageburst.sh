#!/usr/bin/env bash
# Style 38, the page bursts: hands a studio project's works, logo and music to the engine and makes its folder ready. Safe to run again, and needed after every change of a word or a work in film.json.
# Usage: pageburst.sh <project> [options of mfs pageburst, such as --brief brief.json or --colors "#7b3aec"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: pageburst.sh <project>   (made with mfs new P --post, or from footage)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
command -v node >/dev/null || { echo "Node is missing. It draws the pictures: nodejs.org" >&2; exit 1; }
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"; py="$(dirname "$mfs")/python"
library="$here/../templates/library/music"
# a packed skill leaves the music out: bring the one piece that is asked for
track="$("$py" - "$project/project.json" "$@" <<'PY'
import json, sys
from mfs_core.pageburst import TRACK
d = json.load(open(sys.argv[1], encoding="utf-8"))
b = {**d["brief"], **(json.load(open(sys.argv[sys.argv.index("--brief") + 1], encoding="utf-8")) if "--brief" in sys.argv else {})}
print("" if "music" in d["assets"] else (b.get("pageburst") or {}).get("track") or TRACK)
PY
)"
if [ -n "$track" ] && [ ! -f "$library/$track.mp3" ]; then "$py" "$here/../templates/scripts/avl.py" fetch "mus-$track" >/dev/null || { echo "The track $track could not be fetched" >&2; exit 1; }; fi
"$mfs" pageburst "$project" --library "$library" "$@"
F="$project/pageburst"; cp "$here/../pageburst/engine/"* "$F/"
render="$(cd "$here/../reel/scripts" && pwd -P)"
echo "READY.
cd $F; export NODE_PATH=\$(npm root -g); R=$render; PY=$py
Plan:     film.json (words, works, colours, seconds). After a change: pageburst.sh P again
Look:     node \$R/render.mjs . sheet 0 $("$py" -c "import json;print(json.load(open('$F/film.json'))['time']['end']-.1)") 18        -> out/sheet.jpg
Preview:  node \$R/render.mjs . info && node \$R/render.mjs . preview && \$PY \$R/mix.py . preview      (about 7 seconds of work for a second of film)
Final:    \$PY -m mfs_core.pageburst . 1440 && node \$R/render.mjs . final 2 30 && \$PY \$R/mix.py . final      2160 x 3840, after their yes"
