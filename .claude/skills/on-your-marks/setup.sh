#!/usr/bin/env bash
# Checks what the skill needs, and brings Playwright with its browser when it is not there. Safe to run again.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
for c in node ffmpeg python3; do command -v $c >/dev/null || { echo "$c is missing: install it first" >&2; exit 1; }; done
t="$(mktemp -d)"
echo '<div data-composition-id="a" data-width="64" data-height="64" data-duration="1"></div><script>window.__timelines={a:{pause(){},seek(){},duration(){return 1}}}</script>' > "$t/a.html"
try() { node "$here/render.cjs" "$t/a.html" "$t/a.png" --still 0; }
if ! try >/dev/null 2>&1; then
  mkdir -p ~/.cache/reel-maker; (cd ~/.cache/reel-maker && npm init -y >/dev/null && npm install --no-fund --no-audit playwright && npx playwright install chromium)
  try >/dev/null
fi
echo "ready"
