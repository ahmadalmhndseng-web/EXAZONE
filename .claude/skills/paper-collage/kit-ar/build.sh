#!/bin/bash
# bash build.sh                 -> video.mp4, 1080x1920, the preview
# bash build.sh check 0,2.5,6   -> check.jpg, a contact sheet of those seconds (fast, use it often)
# bash build.sh 4k              -> video-4k.mp4, 2160x3840, same voice and sound, after the preview is approved
set -e
if [ "$1" = check ]; then node render.mjs "$2"; python3 sheet.py; exit; fi
if [ "$1" = 4k ]; then SCALE=2 node render.mjs all; python3 encode.py video-4k.mp4; exit; fi
python3 make_art.py & a=$!; python3 make_voice.py; python3 make_sound.py; wait $a
node render.mjs all; python3 encode.py video.mp4
