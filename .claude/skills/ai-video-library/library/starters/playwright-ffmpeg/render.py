"""Render any AI Video Library HTML/GSAP component to MP4 (or transparent WebM/MOV)
with Playwright + FFmpeg. No video framework required.

Usage:
  python render.py path/to/caption.html out.mp4 [--fps 30] [--duration 3.6] [--audio voice.mp3] [--transparent] [--jpeg]
  python render.py path/to/film/index.html mix.wav      sound only: the page's own <audio> elements mixed to one file

Pages can carry their own sound: every <audio data-start data-duration data-media-start data-volume> element inside
the stage is mixed into the video. Pass --audio to use one finished track instead, or --silent for no sound.
--jpeg captures frames as JPEG (quality 100), several times faster on grainy or photographic pages (no alpha).
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from playwright.sync_api import sync_playwright


AUDIO_OUT = {".wav", ".mp3", ".m4a", ".flac"}


def mix_audio(cues: list[dict], duration: float, out: Path) -> None:
    """Place every cue at its start time, add them up and catch peaks at -1 dB."""
    cmd = ["ffmpeg", "-y", "-v", "error"]
    chains = []
    for i, c in enumerate(cues):
        cmd += ["-ss", str(c["mediaStart"])]
        if c["duration"]:
            cmd += ["-t", str(c["duration"])]
        cmd += ["-i", c["file"]]
        ms = round(c["start"] * 1000)
        chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c['volume']},adelay={ms}:all=1[a{i}]")
    chains.append("".join(f"[a{i}]" for i in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0:duration=longest,"
                  f"alimiter=limit=0.89:level=false:latency=true,apad,atrim=0:{duration}[out]")
    cmd += ["-filter_complex", ";".join(chains), "-map", "[out]", "-ar", "48000", str(out)]
    subprocess.run(cmd, check=True)


def launch(pw):
    args = ["--allow-file-access-from-files"]
    try:
        return pw.chromium.launch(args=args)
    except Exception:  # Playwright's own Chromium is not installed: use the Chrome on this computer
        return pw.chromium.launch(channel="chrome", args=args)


def render(
    html_file: Path,
    out_file: Path,
    fps: int = 30,
    duration_override: float | None = None,
    audio_file: Path | None = None,
    transparent: bool = False,
    silent: bool = False,
    jpeg: bool = False,
) -> None:
    if jpeg and transparent:
        sys.exit("--jpeg has no alpha channel; drop it when using --transparent")
    html_file = html_file.resolve()
    if not html_file.is_file():
        sys.exit(f"HTML file not found: {html_file}")

    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(html_file.as_uri() + "#play=0", wait_until="load")

        # Read stage dimensions and wait for the GSAP timeline + web fonts
        meta = page.evaluate(
            """async () => {
              const stage = document.querySelector('[data-composition-id]');
              const id = stage?.dataset.compositionId || '';
              const w = +(stage?.dataset.width || 1080);
              const h = +(stage?.dataset.height || 1920);
              const attrDur = +(stage?.dataset.duration || 0);
              for (let i = 0; i < 300; i++) {
                const tls = window.__timelines || {};
                const tl = (id && tls[id]) || Object.values(tls)[0];
                if (tl) {
                  tl.pause();
                  await document.fonts.ready;
                  window.__renderTl = tl;
                  const audio = [...stage.querySelectorAll('audio[data-start]')].map(a => ({
                    src: a.src || a.querySelector('source')?.src, start: +a.dataset.start || 0, duration: +(a.dataset.duration || 0),
                    mediaStart: +(a.dataset.mediaStart || 0), volume: +(a.dataset.volume ?? 1) }));
                  return { width: w, height: h, duration: attrDur || tl.duration() || 3.0, audio };
                }
                await new Promise(r => setTimeout(r, 50));
              }
              throw new Error('No GSAP timeline found on window.__timelines');
            }"""
        )

        width = int(meta["width"])
        height = int(meta["height"])
        duration = float(duration_override or meta["duration"])
        total_frames = max(1, math.ceil(duration * fps - 1e-6))

        cues = [{**c, "file": url2pathname(urlparse(c["src"]).path)} for c in meta["audio"] if (c["src"] or "").startswith("file:")]
        if out_file.suffix.lower() in AUDIO_OUT:
            browser.close()
            if not cues:
                sys.exit("This page has no <audio data-start> elements to mix.")
            mix_audio(cues, duration, out_file)
            print(f"Saved {out_file} ({len(cues)} sounds, {duration:.2f}s)")
            return
        mixdown: Path | None = None
        if cues and not audio_file and not silent and not transparent:
            mixdown = Path(tempfile.mkdtemp(prefix="avl-mix-")) / "mix.wav"
            mix_audio(cues, duration, mixdown)
            audio_file = mixdown
            print(f"Mixed {len(cues)} sounds from the page")

        if (width, height) != (1080, 1920):
            page.set_viewport_size({"width": width, "height": height})

        if transparent:
            page.add_style_tag(content="html, body, #stage { background: transparent !important; }")

        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg" if jpeg else "png", "-framerate", str(fps), "-i", "-",
        ]
        if audio_file:
            cmd += ["-i", str(audio_file.resolve())]

        if transparent and out_file.suffix.lower() == ".webm":
            cmd += ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24"]
        elif transparent and out_file.suffix.lower() == ".mov":
            cmd += ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
        else:
            if jpeg:  # JPEG frames are full range; players expect limited range
                cmd += ["-vf", "scale=in_range=pc:out_range=tv,format=yuv420p"]
            cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"]

        if audio_file:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd.append(str(out_file))

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        for frame in range(total_frames):
            t = frame / fps
            page.evaluate("(t) => { window.__renderTl.seek(t, false); }", t)
            shot = page.screenshot(type="jpeg", quality=100) if jpeg else page.screenshot(type="png", omit_background=transparent)
            proc.stdin.write(shot)
            if (frame + 1) % fps == 0 or frame == total_frames - 1:
                print(f"\rRendered {frame + 1}/{total_frames} frames ({t:.2f}s / {duration:.2f}s)", end="", flush=True)

        proc.stdin.close()
        ret = proc.wait()
        browser.close()
        if mixdown:
            mixdown.unlink(missing_ok=True)
            mixdown.parent.rmdir()
        print()
        if ret != 0:
            sys.exit(f"ffmpeg exited with code {ret}")
        print(f"Saved {out_file} ({width}x{height}, {fps}fps, {duration:.2f}s)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Render an AI Video Library HTML component with Playwright + FFmpeg.")
    ap.add_argument("html", type=Path, help="Path to component HTML file")
    ap.add_argument("output", type=Path, help="Output path: .mp4, .webm or .mov for video, .wav, .mp3 or .m4a for the sound alone")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=None, help="Override duration in seconds")
    ap.add_argument("--audio", type=Path, default=None, help="Optional audio track to mux")
    ap.add_argument("--silent", action="store_true", help="Ignore the sound placed on the page")
    ap.add_argument("--transparent", action="store_true", help="Render with alpha channel (.webm or .mov)")
    ap.add_argument("--jpeg", action="store_true", help="Capture frames as JPEG: much faster, no alpha")
    args = ap.parse_args()
    render(args.html, args.output, args.fps, args.duration, args.audio, args.transparent, args.silent, args.jpeg)


if __name__ == "__main__":
    main()
