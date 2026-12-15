"""Iraqi voiceover via Microsoft neural TTS (edge-tts), free fallback when
ElevenLabs is unavailable.  Reads <project>/vo_script.json:
  {"voice": "ar-IQ-BasselNeural" | "ar-IQ-RanaNeural",
   "lines": {"vo1": {"text": "...", "rate": "+10%", "pitch": "+2Hz"}, ...}}
Writes <project>/audio/vo/<key>.wav (48 kHz mono, leading/trailing silence
trimmed) and prints each clip's duration so it can be fitted to its slot.
Needs: pip install edge-tts ; ffmpeg.  Host: speech.platform.bing.com.
Usage: python3 -I make_vo.py <project> [key ...]   (keys = only regenerate those)
"""
import asyncio, json, os, subprocess, sys
from pathlib import Path

# The sandbox proxy re-signs TLS; edge-tts pins certifi, so point it at the proxy CA.
CA = "/root/.ccr/ca-bundle.crt"
if os.path.exists(CA):
    import certifi
    certifi.where = lambda: CA
import edge_tts

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
only = set(sys.argv[2:])
cfg = json.loads((root / "vo_script.json").read_text())
out = root / "audio" / "vo"; out.mkdir(parents=True, exist_ok=True)
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse")

async def main():
    for k, ln in cfg["lines"].items():
        if only and k not in only:
            continue
        mp3 = out / f"{k}.mp3"
        await edge_tts.Communicate(ln["text"], ln.get("voice", cfg.get("voice", "ar-IQ-BasselNeural")),
                                   rate=ln.get("rate", "+0%"), pitch=ln.get("pitch", "+0Hz")).save(str(mp3))
        wav = out / f"{k}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af", TRIM, "-ar", "48000", "-ac", "1", str(wav)], check=True)
        mp3.unlink()
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)]))
        print(f"{k}\t{d:.2f}s\t{ln['text']}")

asyncio.run(main())
