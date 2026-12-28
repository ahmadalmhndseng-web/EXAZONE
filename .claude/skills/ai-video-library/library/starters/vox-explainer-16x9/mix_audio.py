"""Mix the starter's music, sound effects and voice into one file for render.py --audio.

  python mix_audio.py index.html mix.wav

Reads the <audio> elements that VX.compose made from CONFIG. Needs Playwright and FFmpeg, like render.py.
"""
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from playwright.sync_api import sync_playwright

if len(sys.argv) != 3:
    sys.exit(__doc__)
page_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--allow-file-access-from-files"])
    page = browser.new_page()
    page.goto(page_file.as_uri() + "#play=0", wait_until="load")
    total, clips = page.evaluate(
        """() => { const s = document.querySelector('[data-composition-id]');
          return [+s.dataset.duration, [...s.querySelectorAll('audio')].map((a) => [a.src, +a.dataset.start, +a.dataset.volume])]; }"""
    )
    browser.close()

cmd, chain = ["ffmpeg", "-y", "-v", "error"], []
for i, (src, start, volume) in enumerate(clips):
    cmd += ["-i", url2pathname(unquote(urlparse(src).path))]
    chain.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={volume},adelay={round(start * 1000)}:all=1[a{i}]")
joined = "".join(f"[a{i}]" for i in range(len(clips)))
chain.append(f"{joined}amix=inputs={len(clips)}:normalize=0:duration=longest,apad,atrim=0:{total},afade=t=out:st={max(0, total - 1.2)}:d=1.2,alimiter=limit=0.95[out]")
subprocess.run(cmd + ["-filter_complex", ";".join(chain), "-map", "[out]", str(out)], check=True)
print(f"Saved {out} ({len(clips)} clips, {total}s)")
