"""Scene cuts, motion, sharpness and brightness, plus face tracking."""
import subprocess

import cv2
import numpy as np

from mfs_core import models
from mfs_core.errors import StudioError


def _small(path, w, h, vf=""):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-an", "-vf", f"{vf}scale={w}:{h}:flags=area,format=rgb24",
                        "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode:
        raise StudioError(f"Cannot decode {path}: {r.stderr.decode(errors='replace')[-300:]}")
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)


def scan(path, fps):
    """Per-frame motion plus scene cut positions (frame numbers where a new shot starts)."""
    f = _small(path, 96, 54).astype(np.float32)
    diff = np.zeros(len(f))
    hist = np.zeros(len(f))
    prev = None
    for i, x in enumerate(f):
        h = np.concatenate([np.histogram(x[..., c], 16, (0, 256))[0] for c in range(3)]) / (96 * 54 * 3)
        if i:
            diff[i] = np.abs(x - f[i - 1]).mean()
            hist[i] = np.abs(h - prev).sum() / 2
        prev = h
    cuts, last = [0], 0
    for i in range(1, len(f)):
        a, b = max(1, i - fps // 2), min(len(f), i + fps // 2 + 1)
        around = np.delete(diff[a:b], i - a)
        base = np.median(around) if len(around) else 0
        # A cut is a spike: far above its neighbours, with a change in overall colour or content.
        if diff[i] > 12 and diff[i] > 4 * base + 6 and (hist[i] > 0.12 or diff[i] > 35) and i - last >= fps // 5:
            cuts.append(i)
            last = i
    luma = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return {"cuts": cuts, "motion": [round(float(v), 2) for v in diff[::max(1, fps // 5)]], "motion_step": max(1, fps // 5),
            "luma": round(float(luma.mean()), 1)}


def _anchors():
    out = []
    for grid, n in ((16, 2), (8, 6)):
        for y in range(grid):
            for x in range(grid):
                out += [((x + 0.5) / grid, (y + 0.5) / grid)] * n
    return np.array(out, np.float32)


class FaceDetector:
    def __init__(self):
        from ai_edge_litert.interpreter import Interpreter
        self.net = Interpreter(str(models.get("blazeface")), num_threads=2)
        self.net.allocate_tensors()
        self.inp = self.net.get_input_details()[0]["index"]
        outs = self.net.get_output_details()
        self.reg = next(o["index"] for o in outs if o["shape"][-1] == 16)
        self.cls = next(o["index"] for o in outs if o["shape"][-1] == 1)
        self.anchors = _anchors()

    def detect(self, rgb, threshold=0.55):
        """Boxes [x, y, w, h, score] in pixels, strongest first."""
        h, w = rgb.shape[:2]
        s = max(h, w)
        pad = np.zeros((s, s, 3), np.uint8)
        oy, ox = (s - h) // 2, (s - w) // 2
        pad[oy:oy + h, ox:ox + w] = rgb
        x = cv2.resize(pad, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32) / 127.5 - 1
        self.net.set_tensor(self.inp, x[None])
        self.net.invoke()
        score = 1 / (1 + np.exp(-np.clip(self.net.get_tensor(self.cls)[0, :, 0], -50, 50)))
        keep = score > threshold
        if not keep.any():
            return []
        r, a, score = self.net.get_tensor(self.reg)[0][keep, :4] / 128, self.anchors[keep], score[keep]
        c, wh = r[:, :2] + a, r[:, 2:4]
        boxes = np.concatenate([(c - wh / 2) * s - [ox, oy], wh * s], 1)
        idx = cv2.dnn.NMSBoxes(boxes.tolist(), score.tolist(), threshold, 0.3)
        return [[*map(float, boxes[i]), float(score[i])] for i in np.array(idx).flatten()]


    def points(self, rgb, box):
        """{"left eye", "right eye", "mouth"} as seen in the picture, in its pixels, for the face in `box` [x, y, w, h]. None if it is not found."""
        x, y, w, h = box
        side = int(2.4 * max(w, h))
        x0, y0 = int(x + w / 2 - side / 2), int(y + h / 2 - side / 2)
        near = cv2.copyMakeBorder(rgb, *(max(0, v) for v in (-y0, y0 + side - rgb.shape[0], -x0, x0 + side - rgb.shape[1])), cv2.BORDER_REPLICATE)
        near = near[max(0, y0):max(0, y0) + side, max(0, x0):max(0, x0) + side]
        self.net.set_tensor(self.inp, (cv2.resize(near, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32) / 127.5 - 1)[None])
        self.net.invoke()
        score = self.net.get_tensor(self.cls)[0, :, 0]
        i = int(np.argmax(score))
        if score[i] < 0:
            return None
        k = (self.net.get_tensor(self.reg)[0, i, 4:12].reshape(4, 2) / 128 + self.anchors[i]) * side + [x0, y0]
        return {n: [float(v) for v in k[j]] for n, j in (("left eye", 0), ("right eye", 1), ("mouth", 3))}


def track_faces(path, width, height, fps, step=None):
    """Main face every `step` frames. Missing detections are left out, not invented."""
    step = step or max(1, fps // 5)
    det, out, prev = FaceDetector(), [], None
    w = min(960, width)
    h = round(height * w / width / 2) * 2
    scale = width / w
    frames = _small(path, w, h, f"select='not(mod(n\\,{step}))',")
    for i, f in enumerate(frames):
        boxes = det.detect(f)
        if not boxes and w != h:
            # The model expects close faces; look again in overlapping squares along the longer side.
            side, room = min(w, h), abs(w - h)
            n = 1 + int(np.ceil(room / (side * 0.4)))
            for o in np.linspace(0, room, n).astype(int):
                x0, y0 = (int(o), 0) if w > h else (0, int(o))
                boxes += [[b[0] + x0, b[1] + y0, *b[2:]] for b in det.detect(f[y0:y0 + side, x0:x0 + side])]
        if boxes:
            def rank(b):
                near = 0 if prev is None else np.hypot(b[0] - prev[0], b[1] - prev[1]) / w
                return b[4] * np.sqrt(b[2] * b[3]) / w - 0.5 * near
            prev = max(boxes, key=rank)
            out.append({"f": i * step, "box": [round(v * scale, 1) for v in prev[:4]], "score": round(prev[4], 3)})
    return out
