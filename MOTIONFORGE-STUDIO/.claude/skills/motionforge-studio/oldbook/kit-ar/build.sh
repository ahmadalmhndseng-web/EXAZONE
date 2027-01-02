#!/bin/bash
# bash build.sh                 -> video.mp4, 1080x1920, the preview
# bash build.sh check 0,2.5,6   -> check.jpg, a contact sheet of those seconds (fast, use it often)
# bash build.sh 4k              -> video-4k.mp4, 2160x3840, same voice and sound, after the preview is approved
# In a folder made by the studio (said.json) the films are out/preview.mp4 and out/final.mp4, and the voice is the project's own.
set -e
P=${PY:-python3}; A=video.mp4; B=video-4k.mp4; [ ! -f said.json ] || { mkdir -p out; A=out/preview.mp4; B=out/final.mp4; }
if [ "$1" = check ]; then node render.mjs "$2"; $P sheet.py; exit; fi
if [ "$1" = 4k ]; then SCALE=2 node render.mjs all; $P encode.py $B; rm -rf frames; exit; fi
$P make_art.py & a=$!; $P make_voice.py; $P make_sound.py; wait $a
node render.mjs all; $P encode.py $A; rm -rf frames
