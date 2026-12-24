#!/usr/bin/env bash
# ./build.sh <folder of rendered clip PNGs>
set -e; cd "$(dirname "$0")"
python3 footage/grade.py "$1"; python3 sound.py
node capture.mjs render
ffmpeg -nostdin -v error -y -i out/silent.mp4 -i out/mix.wav -c:v copy -c:a aac -b:a 320k -t 15 -movflags +faststart out/ahmed-edit-reel.mp4
python3 qa.py
