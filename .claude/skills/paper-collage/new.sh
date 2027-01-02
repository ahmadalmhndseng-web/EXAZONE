#!/bin/bash
# bash new.sh <work folder> [ar]   copies the kit to a new folder; "ar" gives the Arabic 9:16 version
set -e
here=$(cd "$(dirname "$0")" && pwd); [ -n "$1" ] || { echo "bash new.sh <work folder> [ar]"; exit 1; }
[ ! -e "$1/engine.js" ] || { echo "$1 already holds a kit"; exit 1; }
mkdir -p "$1"; cp -r "$here/kit/." "$1/"
if [ "$2" = ar ]; then cp -r "$here/kit-ar/." "$1/"; echo "$here/../ai-video-library" > "$1/library.path"; fi
cd "$1"; bash setup.sh; echo "ready: $PWD"
