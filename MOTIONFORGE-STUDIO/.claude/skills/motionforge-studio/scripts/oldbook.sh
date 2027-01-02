#!/usr/bin/env bash
# Style 37, paper collage: hands a studio project's voice and pictures to the kit and makes its folder ready. Safe to run again.
# Usage: oldbook.sh <project> [options of mfs oldbook, such as --brief brief.json or --colors "#7b3aec,#f6b01e"]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[ -f "${1:-}/project.json" ] || { echo "usage: oldbook.sh <project>   (a project made with mfs new)" >&2; exit 1; }
project="$(cd "$1" && pwd)"; shift
command -v node >/dev/null || { echo "Node is missing. It draws the pictures: nodejs.org" >&2; exit 1; }
mfs="$(bash "$here/studio.sh" | sed -n 's/^MFS=//p')"
"$mfs" oldbook "$project" "$@"
F="$project/oldbook"; kit="$(cd "$here/../oldbook" && pwd -P)"
for f in make_art.py find_art.py sheet.py index.html; do cp "$kit/kit/$f" "$F/"; done
for f in engine.js render.mjs encode.py make_voice.py make_sound.py build.sh setup.sh; do cp "$kit/kit-ar/$f" "$F/"; done
mkdir -p "$F/sounds"; cp -R "$kit/sounds/." "$F/sounds/"
track="$(sed -n 's/^ *"music": "\([^"]*\)".*/\1/p' "$F/script.json" | head -1)"
[ -f "$F/sounds/$track.mp3" ] || cp "$here/../templates/library/music/$track.mp3" "$F/sounds/" 2>/dev/null || true   # otherwise it is brought when first used
(cd "$F" && PIP=no bash setup.sh)
echo "READY.
cd $F
export PY=$(dirname "$mfs")/python
Plan:     script.json (lines, captions, panel, sounds), art.json (pictures), video.js (a scene for each line)
Pictures: \$PY find_art.py book \"Latin name\"   or   \$PY find_art.py museum \"word\"    then into art.json
Look:     \$PY make_art.py && \$PY make_voice.py && \$PY make_sound.py && bash build.sh check 0,2,4      (check.jpg)
Preview:  bash build.sh        -> out/preview.mp4     about 4 seconds of work for each second of film
Final:    bash build.sh 4k     -> out/final.mp4       2160x3840, after their yes"
