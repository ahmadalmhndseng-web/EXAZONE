#!/usr/bin/env bash
# Install MotionForge Studio into its own virtual environment. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q -r requirements.lock
.venv/bin/python -m pip install -q --no-deps -e .
command -v ffmpeg >/dev/null || echo "FFmpeg is missing. Debian/Ubuntu: apt install ffmpeg   macOS: brew install ffmpeg"
.venv/bin/python -c "import skia" 2>/dev/null || echo "Skia needs system graphics libraries. Debian/Ubuntu: apt install libegl1 libgl1"
.venv/bin/mfs setup
.venv/bin/mfs doctor
