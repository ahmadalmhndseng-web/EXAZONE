#!/usr/bin/env bash
# Find or install MotionForge Studio, make sure it runs, and say where it is. Safe to run again: seconds when it is ready.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
start="$PWD"
is_studio() { [ -f "$1/pyproject.toml" ] && [ -d "$1/studio-core/mfs_core" ]; }

studio=""
for d in "${MFS_HOME:-}" "$here/../../../.." "$start" "$start/MOTIONFORGE-STUDIO" "$start/../MOTIONFORGE-STUDIO" "$HOME/motionforge-studio"; do
  if [ -n "$d" ] && is_studio "$d"; then studio="$(cd "$d" && pwd)"; break; fi
done
if [ -z "$studio" ]; then
  studio="${MFS_HOME:-$HOME/motionforge-studio}"
  [ -f "$here/../assets/studio.tar.gz" ] || { echo "The studio is not here and this copy of the skill does not carry it." >&2; exit 1; }
  echo "Installing the studio in $studio"
  mkdir -p "$studio" && tar -xzf "$here/../assets/studio.tar.gz" -C "$studio"
fi

if ! "$studio/.venv/bin/mfs" doctor >/dev/null 2>&1; then
  echo "First-time set-up: about 1.2 GB of models, a few minutes."
  if ! command -v ffmpeg >/dev/null || ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
    if command -v apt-get >/dev/null && [ "$(id -u)" = 0 ]; then
      apt-get update -qq && apt-get install -y -qq ffmpeg libegl1 libgl1 >/dev/null
    fi
  fi
  bash "$studio/setup.sh"
fi

# Client footage must never end up in a commit.
case "$start/" in "$studio"/*) projects="$studio/projects" ;; *) [ -d "$start/MOTIONFORGE-STUDIO/projects" ] && projects="$start/MOTIONFORGE-STUDIO/projects" || projects="$start/studio-projects" ;; esac
mkdir -p "$projects"
[ -f "$projects/.gitignore" ] || echo '*' > "$projects/.gitignore"
"$studio/.venv/bin/mfs" doctor 2>/dev/null | grep MISSING && exit 1
echo "READY"
echo "MFS=$studio/.venv/bin/mfs"
echo "PROJECTS=$projects"
