#!/usr/bin/env bash
# Motion Ad Engine helper.
#   ad.sh new <dir> [example]   scaffold a project (examples: see assets/examples, default burger-swoosh-ar)
#   ad.sh preview <dir>         one still per scene + contact sheet -> <dir>/preview/sheet.png
#   ad.sh render <dir>          full video + soundtrack -> <dir>/ad.mp4
#   ad.sh update <dir>          refresh an existing project's engine files
#   ad.sh styles                list styles and examples
set -euo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cmd="${1:-}"; dir="${2:-}"
case "$cmd" in
  new)
    ex="${3:-burger-swoosh-ar}"; mkdir -p "$dir"; cd "$dir"
    [ -f package.json ] || npm init -y >/dev/null
    [ -d node_modules/@fontsource/alexandria ] || npm i gsap @fontsource/{cairo,tajawal,almarai,alexandria,ibm-plex-sans-arabic,readex-pro,noto-kufi-arabic,vazirmatn,el-messiri,reem-kufi,aref-ruqaa,markazi-text,amiri,marhey,lalezar,changa,poppins,playfair-display} >/dev/null 2>&1
    mkdir -p engine && cp "$SKILL"/assets/engine/{engine.js,engine.css,icons.js,palettes.js} engine/ && cp "$SKILL/assets/engine/index.html" index.html
    [ -f ad.config.js ] || cp "$SKILL/assets/examples/$ex.js" ad.config.js
    echo "project ready: $dir  (edit ad.config.js; open index.html in a browser for a live loop)";;
  update)
    cp "$SKILL"/assets/engine/{engine.js,engine.css,icons.js,palettes.js} "$dir/engine/" && cp "$SKILL/assets/engine/index.html" "$dir/index.html" && echo "engine updated in $dir";;
  preview)
    cd "$dir"; rm -rf preview
    node "$SKILL/scripts/render.js" --html index.html --preview auto --outdir preview
    n=$(ls preview/p_*.png | wc -l)
    ffmpeg -v error -y -pattern_type glob -i 'preview/p_*.png' -vf "scale=240:-1,tile=${n}x1" preview/sheet.png
    echo "sheet -> $dir/preview/sheet.png";;
  render)
    cd "$dir"
    node "$SKILL/scripts/render.js" --html index.html --out video_silent.mp4
    python3 "$SKILL/scripts/soundtrack.py" --cues video_silent.cues.json --out music.wav
    if [ -f voice.mp3 ] || [ -f voice.wav ]; then
      v=$(ls voice.* | head -1); vdelay="${VOICE_DELAY:-0.15}"
      ffmpeg -v error -y -i video_silent.mp4 -i music.wav -i "$v" -filter_complex \
        "[1:a]volume=0.28[m];[2:a]adelay=$(awk "BEGIN{print int($vdelay*1000)}"):all=1,volume=1.6[v];[m][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" \
        -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest ad.mp4
    else
      ffmpeg -v error -y -i video_silent.mp4 -i music.wav -c:v copy -c:a aac -b:a 192k -shortest ad.mp4
    fi
    ffprobe -v error -show_entries format=duration -of csv=p=0 ad.mp4 | xargs -I{} echo "ad -> $dir/ad.mp4 ({}s)";;
  styles)
    echo "styles: swoosh kinetic luxury pop neon minimal gradient editorial blocks heritage"; ls "$SKILL/assets/examples" | sed 's/\.js$//';;
  *) sed -n '2,8p' "$0"; exit 1;;
esac
