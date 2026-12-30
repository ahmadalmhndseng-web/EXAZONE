#!/usr/bin/env bash
# Install MotionForge Studio into its own virtual environment. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"
new() { "$1" -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; }  # 3.12 or newer, able to make an environment
if [ ! -x .venv/bin/python ]; then
  PY=""
  for p in "${PYTHON:-python3}" python3.13 python3.12 python3.14 /opt/homebrew/bin/python3; do if command -v "$p" >/dev/null && new "$p"; then PY="$p"; break; fi; done
  [ -n "$PY" ] || { echo "Python 3.12 or newer is needed. Ubuntu 24.04: sudo apt install python3 python3-venv   macOS: brew install python@3.13" >&2; exit 1; }
  "$PY" -m venv .venv
fi
.venv/bin/python -m pip install -q -r requirements.lock
.venv/bin/python -m pip install -q --no-deps -e .
command -v ffmpeg >/dev/null || echo "FFmpeg is missing. Debian/Ubuntu: apt install ffmpeg   macOS: brew install ffmpeg"
.venv/bin/python -c "import skia" 2>/dev/null || echo "Skia needs system graphics libraries. Debian/Ubuntu: apt install libegl1 libgl1"
.venv/bin/mfs setup
.venv/bin/mfs doctor
