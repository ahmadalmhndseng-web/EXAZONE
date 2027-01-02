#!/bin/bash
# Installs everything once. All free. Needs python3, node and internet (GitHub, PyPI, npm, amazonaws.com).
set -e
python3 -m pip install -q numpy scipy opencv-python-headless soundfile kokoro-onnx imageio-ffmpeg 2>&1 | grep -iE "^error" || true
mkdir -p models fonts art tex vo
M=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s models/kokoro-v1.0.onnx ] || curl -fL --progress-bar -o models/kokoro-v1.0.onnx $M/kokoro-v1.0.onnx
[ -s models/voices-v1.0.bin ] || curl -fL --progress-bar -o models/voices-v1.0.bin $M/voices-v1.0.bin
F=https://raw.githubusercontent.com/google/fonts/main
get(){ [ -s "fonts/$1.ttf" ] || curl -fsSL -o "fonts/$1.ttf" "$F/$2"; }
get Anton ofl/anton/Anton-Regular.ttf; get AbrilFatface ofl/abrilfatface/AbrilFatface-Regular.ttf
get AlfaSlabOne ofl/alfaslabone/AlfaSlabOne-Regular.ttf; get Rye ofl/rye/Rye-Regular.ttf
get BowlbyOne ofl/bowlbyone/BowlbyOne-Regular.ttf; get Ultra apache/ultra/Ultra-Regular.ttf
get Bevan ofl/bevan/Bevan-Regular.ttf; get SpecialElite apache/specialelite/SpecialElite-Regular.ttf
get Inter "ofl/inter/Inter%5Bopsz,wght%5D.ttf"; get JetBrainsMono "ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf"
[ -d node_modules/playwright ] || npm i --silent --no-fund --no-audit playwright
echo "setup ok"
