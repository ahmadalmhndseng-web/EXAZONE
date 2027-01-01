#!/usr/bin/env bash
# Blender as a Python module (about 1 GB unpacked) in its own environment. Once per machine; does nothing if it is there.
set -e
V="${STAGE3D_HOME:-$HOME/.cache/stage-3d-posts}"
[ -x "$V/bin/python" ] && "$V/bin/python" -c "import bpy,fontTools,brotli" >/dev/null 2>&1 && { echo "ready: $V"; exit 0; }
command -v uv >/dev/null || python3 -m pip install -q uv
uv venv -q --clear -p 3.11 "$V"
uv pip install -q -p "$V/bin/python" "bpy==4.5.18" fonttools brotli
"$V/bin/python" -c "import bpy;print('ready: Blender',bpy.app.version_string)" | tail -1
