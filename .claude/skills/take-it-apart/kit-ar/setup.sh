#!/bin/bash
# Installs everything once. Needs node, python3, Chrome and internet.
set -e
[ -f package.json ] || npm init -y >/dev/null
npm i --silent three@0.188.0 esbuild puppeteer-core
python3 -m pip install -q fonttools brotli 2>/dev/null || python3 -m pip install -q --break-system-packages fonttools brotli
mkdir -p fonts out
F=https://raw.githubusercontent.com/google/fonts/main/ofl
curl -fsSL -o fonts/Changa.ttf "$F/changa/Changa%5Bwght%5D.ttf"
for w in Regular Medium SemiBold; do curl -fsSL -o fonts/PlexAr-$w.ttf "$F/ibmplexsansarabic/IBMPlexSansArabic-$w.ttf"; done
curl -fsSL -o fonts/BigShouldersStencil.ttf "$F/bigshouldersstencil/BigShouldersStencil%5Bopsz,wght%5D.ttf"
