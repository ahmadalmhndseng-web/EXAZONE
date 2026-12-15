#!/usr/bin/env bash
# Studio QA pass on a rendered ad.
# Usage: qa.sh <project> <video.mp4> [cols=6] [every=0.5]
# Writes <project>/renders/qa/: contact sheet (one frame every N s), stream info, loudness.
set -e
P=$(cd "$1" && pwd); V="$2"; COLS=${3:-6}; EVERY=${4:-0.5}
OUT="$P/renders/qa"; mkdir -p "$OUT"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
N=$(python3 -c "import math;print(math.ceil($DUR/$EVERY))"); ROWS=$(( (N + COLS - 1) / COLS ))
ffmpeg -v error -y -i "$V" -vf "fps=1/$EVERY,scale=270:-1,drawtext=text='%{pts\:hms}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,tile=${COLS}x${ROWS}:padding=4" -frames:v 1 "$OUT/contact.png"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact "$V" | tee "$OUT/streams.txt"
ffmpeg -v info -i "$V" -vn -af loudnorm=print_format=summary -f null - 2>&1 | grep -E "Input (Integrated|True Peak|LRA)" | tee "$OUT/loudness.txt"
echo "contact sheet: $OUT/contact.png  (target: -14 LUFS integrated, true peak <= -1 dBTP)"
