"""Person matte for the 'text behind the speaker' layer.
Reads media/bg.mp4 (the upscaled source), segments people with MediaPipe's selfie_multiclass_256x256 model
(https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite),
and writes media/person.webm: the same frames with alpha = person (VP9, yuva420p). Composited over bg.mp4 it is
invisible except where text sits between the two layers.
Usage: python3 tools/make_matte.py <model.tflite>
"""
import subprocess, sys
import numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

W, H, SW, SH = 1080, 1920, 464, 832
model = sys.argv[1]
seg = vision.ImageSegmenter.create_from_options(
    vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=model), output_confidence_masks=True))
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "media/bg.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24", "-deadline", "realtime",
                        "-cpu-used", "8", "-row-mt", "1", "-g", "30", "-auto-alt-ref", "0", "media/person.webm"], stdin=subprocess.PIPE)
prev, n = None, 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    small = np.ascontiguousarray(cv2.resize(rgb, (SW, SH), interpolation=cv2.INTER_AREA))
    m = 1 - np.squeeze(seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small)).confidence_masks[0].numpy_view())
    m = m if prev is None else 0.6 * m + 0.4 * prev          # temporal smoothing: less edge flicker
    prev = m
    a = np.clip((m - 0.4) / 0.3, 0, 1)                      # soft threshold
    a = cv2.GaussianBlur(cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 2.0)
    rgba = np.dstack([rgb, (a * 255).astype(np.uint8)])
    enc.stdin.write(rgba.tobytes())
    n += 1
enc.stdin.close(); enc.wait(); dec.wait()
print("frames", n)
