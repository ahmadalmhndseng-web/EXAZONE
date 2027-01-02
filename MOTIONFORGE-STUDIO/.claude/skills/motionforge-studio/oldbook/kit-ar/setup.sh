#!/bin/bash
# Installs everything once. All free. Needs python3, node, ffmpeg and internet (GitHub, PyPI, npm, amazonaws.com, speech.platform.bing.com).
set -e
[ "${PIP:-}" = no ] || python3 -m pip install -q numpy scipy opencv-python-headless soundfile edge-tts imageio-ffmpeg 2>&1 | grep -iE "^error" || true
mkdir -p models fonts art tex vo my_voice
F=https://raw.githubusercontent.com/google/fonts/main/ofl
get(){ [ -s "fonts/$1.ttf" ] || curl -fsSL -o "fonts/$1.ttf" "$F/$2"; }
get Cairo "cairo/Cairo%5Bslnt,wght%5D.ttf"; get Changa "changa/Changa%5Bwght%5D.ttf"
get ElMessiri "elmessiri/ElMessiri%5Bwght%5D.ttf"; get Lemonada "lemonada/Lemonada%5Bwght%5D.ttf"
get Lalezar lalezar/Lalezar-Regular.ttf; get Rakkas rakkas/Rakkas-Regular.ttf
get ArefRuqaa arefruqaa/ArefRuqaa-Bold.ttf; get Amiri amiri/Amiri-Bold.ttf
# a Playwright that is there already is used
for d in "$HOME/.cache/reel-maker/node_modules" "$(npm root -g 2>/dev/null)"; do [ -e node_modules ] || [ ! -d "$d/playwright" ] || ln -s "$d" node_modules; done
[ -d node_modules/playwright ] || npm i --silent --no-fund --no-audit playwright
echo "setup ok"
