"""Take render noise out of finished frames with Open Image Denoise.
python clean.py in.png out.png [in out ...]     stills
python clean.py --video in.mp4 out.mp4          a rendered piece
"""
import ctypes as C, os, pathlib, subprocess, sys, time
import numpy as np

DIR = os.environ.get("OIDN_DIR") or sys.exit("Set OIDN_DIR to the folder with the Open Image Denoise library")
if hasattr(os, "add_dll_directory"): os.add_dll_directory(DIR)
LIB = next(str(f) for n in ("OpenImageDenoise.dll", "libOpenImageDenoise.so*", "libOpenImageDenoise*.dylib") for f in sorted(pathlib.Path(DIR).glob(n)))
o = C.CDLL(LIB)
P, S = C.c_void_p, C.c_size_t
for name, res, args in [
    ("oidnNewDevice", P, [C.c_int]), ("oidnCommitDevice", None, [P]), ("oidnNewBuffer", P, [P, S]),
    ("oidnNewFilter", P, [P, C.c_char_p]), ("oidnCommitFilter", None, [P]), ("oidnExecuteFilter", None, [P]),
    ("oidnSetFilterImage", None, [P, C.c_char_p, P, C.c_int, S, S, S, S, S]),
    ("oidnSetFilterBool", None, [P, C.c_char_p, C.c_bool]), ("oidnGetDeviceError", C.c_int, [P, C.POINTER(C.c_char_p)]),
    ("oidnWriteBuffer", None, [P, S, S, P]), ("oidnReadBuffer", None, [P, S, S, P]), ("oidnGetDeviceInt", C.c_int, [P, C.c_char_p]),
]:
    f = getattr(o, name); f.restype = res; f.argtypes = args


class Cleaner:
    def __init__(s, w, h):
        s.w, s.h, s.n = w, h, w * h * 12
        for kind in (3, 1, 0):  # CUDA, CPU, default
            s.dev = o.oidnNewDevice(kind)
            if s.dev:
                o.oidnCommitDevice(s.dev)
                if not o.oidnGetDeviceError(s.dev, None): break
        s.src, s.dst = o.oidnNewBuffer(s.dev, s.n), o.oidnNewBuffer(s.dev, s.n)
        s.f = o.oidnNewFilter(s.dev, b"RT")
        o.oidnSetFilterImage(s.f, b"color", s.src, 3, w, h, 0, 0, 0)
        o.oidnSetFilterImage(s.f, b"output", s.dst, 3, w, h, 0, 0, 0)
        o.oidnSetFilterBool(s.f, b"srgb", True)
        o.oidnCommitFilter(s.f)
        s.check()
        print("denoiser on", {1: "cpu", 3: "cuda"}.get(o.oidnGetDeviceInt(s.dev, b"type"), "?"), flush=True)

    def check(s):
        m = C.c_char_p()
        if o.oidnGetDeviceError(s.dev, C.byref(m)): raise RuntimeError(m.value)

    def __call__(s, img, top):
        a = np.ascontiguousarray(img, np.float32) / top
        o.oidnWriteBuffer(s.src, 0, s.n, a.ctypes.data)
        o.oidnExecuteFilter(s.f); s.check()
        b = np.empty_like(a)
        o.oidnReadBuffer(s.dst, 0, s.n, b.ctypes.data)
        return np.clip(b * top + 0.5, 0, top)


def video(src, dst):
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", src], text=True).strip().split(",")[:2])
    tags = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", *tags, dst], stdin=subprocess.PIPE)
    clean, n = Cleaner(w, h), 0
    while True:
        raw = rd.stdout.read(w * h * 6)
        if len(raw) < w * h * 6: break
        wr.stdin.write(clean(np.frombuffer(raw, "<u2").reshape(h, w, 3), 65535.0).astype("<u2").tobytes()); n += 1
    wr.stdin.close()
    if wr.wait() or rd.wait(): sys.exit("ffmpeg failed")
    print(n, "frames")


if sys.argv[1] == "--video":
    video(*sys.argv[2:4])
else:
    from PIL import Image
    c = None
    for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
        im = np.asarray(Image.open(a).convert("RGB"))
        c = c or Cleaner(im.shape[1], im.shape[0])
        t = time.time(); out = c(im, 255.0); print(os.path.basename(a), round(time.time() - t, 2), "s")
        Image.fromarray(out.astype(np.uint8)).save(b)
