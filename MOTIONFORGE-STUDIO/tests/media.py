"""Test media with known answers. Nothing here is committed as binary; it is built or fetched into .cache/."""
import asyncio
import json
import os
import urllib.request

import numpy as np
import pytest

from mfs_core import paths
from mfs_core.media import FrameWriter, ffmpeg

CACHE = paths.CACHE / "test-media"
FOOTAGE = "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/"  # CC BY 4.0
AR = "أهلاً وسهلاً بكم. اليوم راح نحكي عن أسرار التسويق الناجح. السر الأول هو المحتوى القوي."
EN = "Most brands waste ninety percent of their budget. Here is the secret. Tell one clear story."


def footage(name):
    p = CACHE / name
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        try:
            urllib.request.urlretrieve(FOOTAGE + name, p.with_suffix(".part"))
            p.with_suffix(".part").replace(p)
        except OSError as e:
            pytest.skip(f"sample footage unavailable: {e}")
    return p


def voice(key, text, name):
    """Synthetic speech with the true start and end of every word."""
    wav, meta = CACHE / f"{key}.wav", CACHE / f"{key}.json"
    if not (wav.exists() and meta.exists()):
        CACHE.mkdir(parents=True, exist_ok=True)
        import edge_tts

        async def go():
            words, audio = [], b""
            c = edge_tts.Communicate(text, name, boundary="WordBoundary", proxy=os.environ.get("HTTPS_PROXY"))
            async for x in c.stream():
                if x["type"] == "audio":
                    audio += x["data"]
                elif x["type"] == "WordBoundary":
                    words.append([x["text"], x["offset"] / 1e7, (x["offset"] + x["duration"]) / 1e7])
            return words, audio
        try:
            words, audio = asyncio.run(go())
        except Exception as e:
            pytest.skip(f"speech service unavailable: {e}")
        mp3 = CACHE / f"{key}.mp3"
        mp3.write_bytes(audio)
        ffmpeg("-i", mp3, "-ar", 48000, "-ac", 1, wav)
        meta.write_text(json.dumps(words, ensure_ascii=False))
    return wav, json.loads(meta.read_text())


def disc(f, w, h):
    """True alpha of a soft-edged disc moving left to right."""
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot(x - (w * 0.3 + 3 * f), y - h * 0.55)
    return np.clip((h * 0.3 - r) / 4 + 0.5, 0, 1).astype(np.float32)


def synthetic_clip(path, w=320, h=180, frames=30, fps=30, tone=True):
    """Coloured scene with a moving disc, a hard cut at the midpoint, and a tone."""
    tmp = path.with_suffix(".v.mp4")
    with FrameWriter(tmp, w, h, fps, crf=8, preset="veryfast") as wr:
        for f in range(frames):
            a = disc(f, w, h)[..., None]
            bg = np.array([40, 90, 160] if f < frames // 2 else [190, 120, 40], np.float32)
            wr.write((a * [230, 200, 170] + (1 - a) * bg).astype(np.uint8))
    if tone:
        ffmpeg("-i", tmp, "-f", "lavfi", "-i", f"sine=440:r=48000:d={frames / fps}", "-map", 0, "-map", 1, "-c:v", "copy",
               "-c:a", "aac", "-shortest", path)
        tmp.unlink()
    else:
        tmp.replace(path)
    return path
