#!/usr/bin/env bash
# Starts a film:  bash new.sh <new folder>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; to="${1:?usage: new.sh <new folder>}"
[ -e "$to" ] && { echo "$to exists already; give a new folder" >&2; exit 1; }
mkdir -p "$to"; cp -r "$here/theme" "$here/sfx" "$here/gsap.min.js" "$to/"; cp "$here/film.html" "$to/index.html"
echo "ready: $to/index.html"
