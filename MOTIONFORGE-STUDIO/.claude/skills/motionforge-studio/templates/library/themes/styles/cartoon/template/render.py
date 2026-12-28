"""python render.py              -> out/<folder>.mp4, needs ffmpeg and: pip install playwright pillow (1080x1920, or 1920x1080 for a wide scene; 24 fps, voice + sounds)
python render.py --sheet      -> out/sheet.png, one labelled frame for every pose change, line, prop and shot
python render.py 0 24 96      -> only those frames, as out/check/NNN.png"""
import json, subprocess, sys, pathlib
from io import BytesIO
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
out = here / "out"
out.mkdir(exist_ok=True)
sheet = "--sheet" in sys.argv
picks = [int(a) for a in sys.argv[1:] if a.isdigit()]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        errs = []
        pg.on("pageerror", lambda e: errs.append(e.message))
        pg.goto((here / "index.html").as_uri() + "#render")
        if errs:
            sys.exit("scene error: " + "; ".join(errs))
        pg.evaluate("document.fonts.load('60px Marker')")
        info = pg.evaluate("INFO")
        side = 1080 / min(info["W"], info["H"])
        pg.set_viewport_size({"width": round(info["W"] * side), "height": round(info["H"] * side)})
        if sheet:
            make_sheet(pg, info)
        elif picks:
            (out / "check").mkdir(exist_ok=True)
            for n in picks:
                pg.evaluate(f"show({n})")
                pg.screenshot(path=str(out / "check" / f"{n:03d}.png"))
        else:
            render(pg, info)
        b.close()
        print("page errors:", errs or "none")


def make_sheet(pg, info):
    from PIL import Image, ImageDraw, ImageFont
    marks, frames = info["marks"], info["frames"]
    cols = 6 if info["H"] > info["W"] else 4
    w = 1944 // cols
    h = w * info["H"] // info["W"]
    img = Image.new("RGB", (w * cols, h * -(-len(marks) // cols)))
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22) if sys.platform == "win32" else ImageFont.load_default(22)
    for i, n in enumerate(marks):
        pg.evaluate(f"show({n})")
        im = Image.open(BytesIO(pg.screenshot())).convert("RGB").resize((w - 4, h - 4))
        ImageDraw.Draw(im).text((8, h - 34), f"{n}  {n / 24:.2f}s", fill=(0, 60, 220), font=font)
        img.paste(im, (i % cols * w, i // cols * h))
    img.save(out / "sheet.png")
    print("out/sheet.png", len(marks), "frames of", frames)


def render(pg, info):
    secs, name = info["frames"] / 24, out / f"{here.name}.mp4"
    voice = here / "audio.m4a"  # a film without voices has none
    inputs = ["-i", str(voice)] if voice.exists() else ["-f", "lavfi", "-t", str(secs), "-i", "anullsrc=r=48000:cl=stereo"]
    mix = ["[1:a]apad[v]"]
    for i, s in enumerate(info["sounds"]):
        inputs += ["-i", str(here / s["file"])]
        mix.append(f"[{i + 2}:a]aresample=48000,volume={s.get('vol', .5)},adelay={int(s['at'] * 1000)}:all=1[s{i}]")
    labels = "[v]" + "".join(f"[s{i}]" for i in range(len(info["sounds"])))
    mix.append(f"{labels}amix=inputs={len(info['sounds']) + 1}:duration=first:normalize=0,alimiter=limit=.89:level=0[a]")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "24", "-c:v", "mjpeg", "-i", "-", *inputs,
        "-filter_complex", "[0:v]scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p[p];" + ";".join(mix),
        "-map", "[p]", "-map", "[a]", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{secs:.3f}", "-movflags", "+faststart", str(name)], stdin=subprocess.PIPE)
    for n in range(info["frames"]):
        pg.evaluate(f"show({n})")
        ff.stdin.write(pg.screenshot(type="jpeg", quality=98))
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print(name, f"{secs:.2f}s")


main()
