#!/bin/bash
# bash new.sh <work folder> [ar]   copies the kit to a new folder and builds the example; "ar" gives the Arabic version
set -e
here=$(cd "$(dirname "$0")" && pwd); [ -n "$1" ] || { echo "bash new.sh <work folder> [ar]"; exit 1; }
[ ! -e "$1/src" ] || { echo "$1 already holds a kit"; exit 1; }
mkdir -p "$1"; cp -r "$here/kit/." "$1/"; if [ "$2" = ar ]; then cp -r "$here/kit-ar/." "$1/"; fi
cd "$1"; bash setup.sh; python3 build.py; echo "ready: $PWD"
