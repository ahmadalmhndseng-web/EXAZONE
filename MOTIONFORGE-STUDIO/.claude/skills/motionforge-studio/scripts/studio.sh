#!/usr/bin/env bash
# Find or install MotionForge Studio, make sure it runs, and say where it is. Safe to run again: seconds when it is ready.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
start="$PWD"
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "On Windows the studio runs inside WSL. In PowerShell: wsl --install, then the install.ps1 that came with the skill. After that: wsl bash <this script>" >&2; exit 1 ;; esac
if [ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = x86_64 ]; then echo "This Mac has an Intel processor, and the parts that recognise speech and cut people out are only made for Apple processors." >&2; exit 1; fi
pack="$here/../assets/studio.tar.gz"
mark() { cksum < "$pack" | tr -d ' ' > "$studio/.from-skill"; }
is_studio() { [ -f "$1/pyproject.toml" ] && [ -d "$1/studio-core/mfs_core" ]; }

studio=""
for d in "${MFS_HOME:-}" "$here/../../../.." "$start" "$start/MOTIONFORGE-STUDIO" "$start/../MOTIONFORGE-STUDIO" "$HOME/motionforge-studio"; do
  if [ -n "$d" ] && is_studio "$d"; then studio="$(cd "$d" && pwd)"; break; fi
done
if [ -z "$studio" ]; then
  studio="${MFS_HOME:-$HOME/motionforge-studio}"
  [ -f "$pack" ] || { echo "The studio is not here and this copy of the skill does not carry it." >&2; exit 1; }
  echo "Installing the studio in $studio"
  mkdir -p "$studio" && tar -xzf "$pack" -C "$studio" && mark
elif [ -f "$studio/.from-skill" ] && [ -f "$pack" ] && [ "$(cat "$studio/.from-skill")" != "$(cksum < "$pack" | tr -d ' ')" ]; then
  echo "Bringing the studio in $studio to the version of this skill; projects stay as they are"
  tar -xzf "$pack" -C "$studio" && bash "$studio/setup.sh" >&2 && mark
fi

if ! "$studio/.venv/bin/mfs" doctor >/dev/null 2>&1; then
  echo "First-time set-up: about 1.2 GB of models, a few minutes."
  if ! command -v ffmpeg >/dev/null || ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
    if command -v apt-get >/dev/null && [ "$(id -u)" = 0 ]; then
      apt-get update -qq && apt-get install -y -qq ffmpeg libegl1 libgl1 >/dev/null
    elif command -v apt-get >/dev/null; then
      echo "Needed first, in a terminal, with the person's password: sudo bash $here/prepare-linux.sh" >&2; exit 1
    elif ! command -v ffmpeg >/dev/null; then echo "Needed first: brew install ffmpeg node python@3.13" >&2; exit 1
    fi
  fi
  bash "$studio/setup.sh"
fi

# The browser that draws styles 26, 29 and 30 and the templates: found where it is, otherwise put in one place that all of them look in.
browser="$HOME/.cache/reel-maker"
if ! command -v node >/dev/null; then echo "note: Node 20 or newer is missing (nodejs.org). Styles 26, 29 and 30 and the templates need it, the others do not."
else
  seen() { (cd "$1" 2>/dev/null && node -e "require('playwright')" 2>/dev/null); }
  everywhere="$(npm root -g 2>/dev/null || true)/playwright"
  if ! seen "$browser" && [ -d "$everywhere" ]; then mkdir -p "$browser/node_modules" && ln -sfn "$everywhere" "$browser/node_modules/playwright"; fi
  draws() { (cd "$browser" && node -e "require('playwright').chromium.launch().then(b => b.close(), () => process.exit(1))" 2>/dev/null); }
  if ! seen "$browser" || ! draws; then
    echo "Bringing the browser that draws the pictures, about 200 MB"
    mkdir -p "$browser" && (cd "$browser" && { seen . || npm install --silent --no-fund --no-audit playwright@1.63.0; } && node node_modules/playwright/cli.js install chromium) >/dev/null 2>&1 || true
    draws || echo "note: the browser is missing or does not start, so styles 26, 29 and 30 and the templates cannot be made yet. On Linux and WSL: sudo bash $here/prepare-linux.sh, then this again. Otherwise the network refuses cdn.playwright.dev."
  fi
fi

# Client footage must never end up in a commit.
case "$start/" in "$studio"/*) projects="$studio/projects" ;; *) [ -d "$start/MOTIONFORGE-STUDIO/projects" ] && projects="$start/MOTIONFORGE-STUDIO/projects" || projects="$start/studio-projects" ;; esac
mkdir -p "$projects"
[ -f "$projects/.gitignore" ] || echo '*' > "$projects/.gitignore"
"$studio/.venv/bin/mfs" doctor 2>/dev/null | grep MISSING && exit 1
echo "READY"
echo "MFS=$studio/.venv/bin/mfs"
echo "PROJECTS=$projects"
