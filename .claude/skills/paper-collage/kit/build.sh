#!/bin/bash
# bash build.sh          -> video.mp4
# bash build.sh check 0,2.5,6   -> check.jpg, a contact sheet of those seconds (fast, use it often)
set -e
if [ "$1" = check ]; then node render.mjs "$2"; python3 sheet.py; exit; fi
python3 make_art.py; python3 make_voice.py; python3 make_sound.py; node render.mjs all; python3 encode.py
