#!/usr/bin/env bash
# Rebuilds media/ from the client's source clip (not stored in git: client footage of real people).
# Usage: tools/make_media.sh <source.mp4> <selfie_multiclass_256x256.tflite> <rvm_resnet50_fp32.onnx>
set -euo pipefail
src="$1"; model="$2"; rvm="$3"
mkdir -p media audio
# picture: 464x832 -> 1080x1920, light sharpen and grade, a keyframe every second (HyperFrames seeks)
ffmpeg -v error -y -i "$src" -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,eq=contrast=1.04:saturation=1.06" \
  -c:v libx264 -crf 18 -preset medium -g 30 -pix_fmt yuv420p -an -r 30 media/bg.mp4
# person cutout with alpha: Robust Video Matting, stray pieces checked against MediaPipe (D-046)
python3 tools/make_matte_rvm.py "$rvm" "$model"
# sound: the clip's own audio, two-pass loudnorm to -14 LUFS / -1.5 dBTP
m=$(ffmpeg -nostats -i "$src" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p' |
  python3 -c "import json,sys;d=json.load(sys.stdin);print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
ffmpeg -v error -y -i "$src" -vn -af "loudnorm=I=-14:TP=-1.5:LRA=11:$m:linear=true,aresample=48000" -ac 2 -c:a pcm_s16le audio/final.wav
