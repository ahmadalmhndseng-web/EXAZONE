"""Person matte v2 for the 'text behind the speaker' layer: Robust Video Matting (RVM).
Replaces tools/make_matte.py (MediaPipe selfie segmenter), which dropped hands and feet and left stray blobs.
RVM is a video matting model with a recurrent state, so the edge stays steady from frame to frame.
Model: https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.onnx (GPL-3.0, used as a tool,
not shipped). Reads media/bg.mp4, writes media/person.webm: the same frames with alpha = person (VP9 yuva420p).
The recurrent state is reset at each camera cut, so the previous shot never leaks into the next one.
Stray pieces (a chair edge, the burned-in caption) are dropped: each separate piece of the RVM matte is kept only if
MediaPipe's selfie_multiclass person mask (the v1 model) covers at least 30% of it.
Usage: python3 tools/make_matte_rvm.py <rvm.onnx> <selfie_multiclass.tflite> [frames]
"""
import subprocess, sys
import numpy as np, cv2, onnxruntime as ort, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

W, H = 1080, 1920
IW, IH = 576, 1024          # inference size (the source footage is 464x832, so more adds nothing)
DSR = 0.375                 # coarse pass at 216x384, refiner at IW x IH
CUTS = [6.1, 8.4, 12.8, 16.7, 19.3, 21.7, 22.6, 28.8, 34.5, 38.8, 41.8, 43.9, 56.0, 59.7]
FPS = 30
cut_frames = {round(t * FPS) for t in CUTS}
limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
seg = vision.ImageSegmenter.create_from_options(
    vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=sys.argv[2]), output_confidence_masks=True))
GROW = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))


def person_only(a, rgb):
    """Drop matte pieces that MediaPipe does not see as a person."""
    small = np.ascontiguousarray(cv2.resize(rgb, (464, 832), interpolation=cv2.INTER_AREA))
    p = 1 - np.squeeze(seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small)).confidence_masks[0].numpy_view())
    p = cv2.dilate((cv2.resize(p, (IW, IH)) > 0.5).astype(np.uint8), GROW)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.05).astype(np.uint8), 8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        keep[i] = p[lab == i].mean() >= 0.3
    return a * keep[lab]

so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
zero = np.zeros([1, 1, 1, 1], np.float32)
dsr = np.array([DSR], np.float32)

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "media/bg.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "22", "-deadline", "realtime",
                        "-cpu-used", "8", "-row-mt", "1", "-g", "30", "-auto-alt-ref", "0", "media/person.webm"], stdin=subprocess.PIPE)
rec, n = [zero] * 4, 0
while limit is None or n < limit:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    if n in cut_frames:
        rec = [zero] * 4                                    # new shot: forget the previous one
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    src = cv2.resize(rgb, (IW, IH), interpolation=cv2.INTER_AREA).astype(np.float32).transpose(2, 0, 1)[None] / 255
    _, pha, *rec = sess.run(None, {"src": src, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": dsr})
    a = np.clip((pha[0, 0] - 0.08) / 0.84, 0, 1)            # solid body inside, no faint haze outside
    a = person_only(a, rgb)
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
    rgba = np.dstack([rgb, (np.clip(a, 0, 1) * 255).astype(np.uint8)])
    enc.stdin.write(rgba.tobytes())
    n += 1
    if n % 150 == 0:
        print("frame", n, flush=True)
enc.stdin.close(); enc.wait(); dec.terminate()
print("frames", n)
