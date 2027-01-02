"""Turn a video clip into numbered frames for On Your Marks, with the person cut out if you want.

  python frames.py talk.mp4 talk                       photos for src or room:   talk/0000.webp, ...
  python frames.py talk.mp4 talk-cut --cut             the person only, transparent background
  options: --start 12.5  --seconds 6  --fps 30  --width 1920

Needs ffmpeg, and `pip install pillow`. --cut also needs `pip install "rembg[cpu]"`. It downloads a model once and takes
about a second per frame, so cut only the seconds you use. Check the edges of a few frames before you build the film.
It prints the line to paste into CONFIG.media.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("video"); p.add_argument("out")
p.add_argument("--cut", action="store_true"); p.add_argument("--start", type=float, default=0); p.add_argument("--seconds", type=float)
p.add_argument("--fps", type=float, default=30); p.add_argument("--width", type=int, default=1920)
a = p.parse_args()

out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    length = ["-t", str(a.seconds)] if a.seconds else []
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.start), *length, "-i", a.video, "-vf", f"fps={a.fps},scale={a.width}:-2", str(Path(tmp) / "%05d.png")], check=True)
    files = sorted(Path(tmp).glob("*.png"))
    if a.cut:
        from rembg import new_session, remove
        session = new_session("isnet-general-use")
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        if a.cut:
            im = remove(im, session=session)
        im.save(out / f"{i:04d}.webp", quality=86)
        if i % 30 == 0:
            print(f"{i + 1}/{len(files)}", flush=True)
print(f'\n{out.name}: {{ src: "{out.as_posix()}/####.webp", count: {len(files)}, fps: {a.fps:g} }},')
