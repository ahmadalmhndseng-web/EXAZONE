"""FFmpeg input and output. All frames in the studio are full-range RGB, BT.709."""
import json
import subprocess
import tempfile
from fractions import Fraction

import numpy as np

from .errors import StudioError


def ffmpeg(*args):
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", *map(str, args)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise StudioError(f"ffmpeg failed: {r.stderr.strip()[-1500:]}\ncommand: {' '.join(cmd)}")
    return r


def ffmpeg_log(*args):
    """Run at info level and return stderr: used for measurement filters."""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", *map(str, args)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise StudioError(f"ffmpeg failed: {r.stderr.strip()[-1500:]}")
    return r.stderr


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        raise StudioError(f"Cannot read media file {path}: {r.stderr.strip()}")
    raw = json.loads(r.stdout)
    v = next((s for s in raw["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in raw["streams"] if s["codec_type"] == "audio"), None)
    info = {"duration": float(raw["format"].get("duration", 0)), "has_video": v is not None, "has_audio": a is not None}
    if v:
        rotation = 0
        for sd in v.get("side_data_list", []):
            rotation = int(sd.get("rotation", rotation))
        w, h = v["width"], v["height"]
        if rotation % 180:
            w, h = h, w
        r_fps, avg = Fraction(v["r_frame_rate"]), v.get("avg_frame_rate", "0/0")
        avg = Fraction(avg) if not avg.endswith("/0") else r_fps
        info.update(width=w, height=h, rotation=rotation, codec=v["codec_name"], pix_fmt=v.get("pix_fmt"),
                    fps=float(avg or r_fps), variable_fps=abs(float(avg) - float(r_fps)) > 0.02 * float(r_fps),
                    transfer=v.get("color_transfer"), hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"))
        if v.get("nb_frames"):
            info["frames"] = int(v["nb_frames"])
    if a:
        info.update(sample_rate=int(a["sample_rate"]), channels=a["channels"], audio_codec=a["codec_name"],
                    audio_duration=float(a.get("duration", info["duration"])))
    return info


class FrameReader:
    """Iterate frames [start, end) of a constant-frame-rate file as HxWx3 (or HxW) uint8."""

    def __init__(self, path, start, end, fps, width, height, gray=False):
        self.shape = (height, width) if gray else (height, width, 3)
        self.count = end - start
        seek = max(0.0, (start - 0.5) / fps)
        vf = "format=gray" if gray else "scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=rgb24"
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-ss", f"{seek:.6f}", "-i", str(path),
               "-an", "-vf", vf, "-frames:v", str(self.count), "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
        self.err = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=self.err)
        self.path = path

    def __iter__(self):
        size, last = int(np.prod(self.shape)), None
        try:
            for i in range(self.count):
                buf = self.proc.stdout.read(size)
                if len(buf) < size:
                    # A container can report one more frame than it holds. More than that is a real fault.
                    if last is None or self.count - i > 2:
                        self.err.seek(0)
                        raise StudioError(f"{self.path}: expected {self.count} frames, got {i}. "
                                          f"{self.err.read().decode(errors='replace')[-500:]}")
                    yield last
                    continue
                last = np.frombuffer(buf, np.uint8).reshape(self.shape)
                yield last
        finally:
            self.close()

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.stdout.close()
        self.proc.wait()
        self.err.close()


class ClipReader:
    """Pictures of a finished clip by time, with its transparency (ProRes 4444, VP9) if it has any. Quick when asked in order."""

    def __init__(self, path):
        i = probe(path)
        if not i["has_video"]:
            raise StudioError(f"No picture in {path}")
        self.path, self.fps, self.w, self.h = path, i["fps"], i["width"], i["height"]
        self.count = max(1, i.get("frames") or round(i["duration"] * self.fps))
        # ProRes loses its colour tags on the way; everything here is BT.709 unless it is RGB already
        self.to_rgb = ("scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int," if (i["pix_fmt"] or "").startswith("yuv") else "") + "format=rgba"
        self.vp9, self.proc, self.at, self.last = ["-c:v", "libvpx-vp9"] if i["codec"] == "vp9" else [], None, -1, None

    def _open(self, n):
        self.close()
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", *self.vp9, "-ss", f"{max(0.0, (n - 0.5) / self.fps):.6f}", "-i", str(self.path), "-an",
               "-vf", self.to_rgb, "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
        self.proc, self.at = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL), n - 1
        self.last = None

    def at_time(self, t):
        return self.frame(int(t * self.fps + 1e-3))

    def frame(self, n):
        """Picture n as HxWx4 uint8, straight alpha. The last one stays after the end."""
        n = min(max(int(n), 0), self.count - 1)
        if self.proc is None or n < self.at or n > self.at + 60:
            self._open(n)
        while self.at < n:
            buf, size = self.proc.stdout.read(self.w * self.h * 4), self.w * self.h * 4
            if len(buf) < size:  # a container may promise a picture or two more than it holds
                self.count = n = max(self.at + 1, n if self.last is None else 0)
                if self.last is None and not n:
                    raise StudioError(f"Cannot read {self.path}")
                return self.frame(n - 1)
            self.last, self.at = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 4), self.at + 1
        return self.last

    def close(self):
        if self.proc is not None:
            self.proc.kill()
            self.proc.stdout.close()
            self.proc.wait()
            self.proc = None

    __del__ = close


RGB_TO_709 = "scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int"
TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


class FrameWriter:
    """Pipe raw frames to an encoder. mode: h264, prores422, prores4444 (RGBA in, straight alpha),
    prores4444s (the same, small: for soft light around type), gray (FFV1)."""

    def __init__(self, path, width, height, fps, mode="h264", crf=16, preset="medium", threads=0):
        pix = {"h264": "rgb24", "prores422": "rgb24", "prores4444": "rgba", "prores4444s": "rgba", "gray": "gray"}[mode]
        cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", pix,
               "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-an"]
        if mode == "h264":
            cmd += ["-vf", RGB_TO_709 + ",format=yuv420p", "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
                    "-profile:v", "high", "-threads", str(threads), "-g", str(int(fps * 2)), "-movflags", "+faststart", *TAGS]
        elif mode == "prores422":
            cmd += ["-vf", RGB_TO_709 + ",format=yuv422p10le", "-c:v", "prores_ks", "-profile:v", "hq", "-vendor", "apl0", *TAGS]
        elif mode in ("prores4444", "prores4444s"):
            cmd += ["-vf", RGB_TO_709 + ",format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4444",
                    *(("-alpha_bits", "8", "-qscale:v", "24") if mode == "prores4444s" else ("-alpha_bits", "16")), "-vendor", "apl0", *TAGS]
        else:
            cmd += ["-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "4"]
        self.err = tempfile.TemporaryFile()
        self.proc = subprocess.Popen([*cmd, str(path)], stdin=subprocess.PIPE, stderr=self.err)

    def write(self, frame):
        try:
            self.proc.stdin.write(np.ascontiguousarray(frame).data)
        except BrokenPipeError:
            self.close()

    def close(self):
        if self.err.closed:
            return
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        code = self.proc.wait()
        self.err.seek(0)
        msg = self.err.read().decode(errors="replace")
        self.err.close()
        if code:
            raise StudioError(f"encoder failed: {msg[-1500:]}")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_):
        if exc_type:
            self.proc.kill()
            self.proc.wait()
            self.err.close()
        else:
            self.close()


def read_audio(path, sr, mono=False):
    """Float32 samples, shape (n, 2) or (n,)."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1" if mono else "2",
           "-ar", str(sr), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        raise StudioError(f"Cannot read audio from {path}: {r.stderr.decode(errors='replace')[-500:]}")
    a = np.frombuffer(r.stdout, np.float32)
    return a.copy() if mono else a.reshape(-1, 2).copy()
