"""Arabic (or any) voiceover via Microsoft neural TTS (edge-tts) WITH word timings.

Reads <project>/vo_script.json:
  {"voice": "ar-IQ-BasselNeural",
   "lines": {"vo1": {"text": "إعلانك *حلو*، بس ما *يبيع*؟", "rate": "+8%", "pitch": "+0Hz"}, ...}}
Wrap keywords in *stars*: they are spoken normally and flagged (k: true) in the word list,
so captions can highlight them and the timeline can hit on them.

Writes per line: audio/vo/<key>.wav (48 kHz mono, starts on the first word, tail trimmed)
                 audio/vo/<key>.words.json  [{"w": "إعلانك", "t": 0.00, "d": 0.60, "k": false}, ...]
                 (t = seconds from the start of the clip)
mix_vo.py then places the clips and writes words.js with absolute times for the page.

Needs: pip install edge-tts ; ffmpeg.  Host: speech.platform.bing.com.
Usage: python3 -I make_vo.py <project> [key ...]   (keys = only regenerate those)
"""
import asyncio, json, os, re, subprocess, sys
from pathlib import Path

CA = "/root/.ccr/ca-bundle.crt"          # sandbox proxy re-signs TLS; edge-tts pins certifi
if os.path.exists(CA):
    import certifi
    certifi.where = lambda: CA
import edge_tts

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
only = set(sys.argv[2:])
cfg = json.loads((root / "vo_script.json").read_text(encoding="utf-8"))
out = root / "audio" / "vo"; out.mkdir(parents=True, exist_ok=True)
TAIL = "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
PUNCT = "،,.!?؟؛:…\"'«»()"


def tokens(marked):
    """[(clean_word, is_keyword)] from text with *keyword* marks."""
    res = []
    for raw in marked.split():
        k = "*" in raw
        w = raw.replace("*", "").strip(PUNCT)
        if w:
            res.append((w, k))
    return res


async def one(key, ln):
    text = ln["text"]
    clean = text.replace("*", "")
    com = edge_tts.Communicate(clean, ln.get("voice", cfg.get("voice", "ar-IQ-BasselNeural")),
                               rate=ln.get("rate", "+0%"), pitch=ln.get("pitch", "+0Hz"), boundary="WordBoundary")
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
    mp3 = out / f"{key}.mp3"; mp3.write_bytes(bytes(audio))
    start = max(0.0, (words[0]["t"] if words else 0.0) - 0.04)
    wav = out / f"{key}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", str(mp3), "-af", TAIL,
                    "-ar", "48000", "-ac", "1", str(wav)], check=True)
    mp3.unlink()
    # keyword flags: match by order when counts agree, else by text
    toks = tokens(text)
    kws = {w for w, k in toks if k}
    same = len(toks) == len(words)
    for i, w in enumerate(words):
        w["t"] = round(w["t"] - start, 3); w["d"] = round(w["d"], 3)
        w["k"] = toks[i][1] if same else (w["w"].strip(PUNCT) in kws)
    (out / f"{key}.words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)]))
    print(f"{key}\t{d:.2f}s\t{len(words)} words\t{clean}")


async def main():
    for k, ln in cfg["lines"].items():
        if not only or k in only:
            await one(k, ln)


def place():
    """Resolve events.js "vo" placement ("auto" = previous line end + vo_gap) -> audio/vo/placement.json + words.js"""
    evp = root / "events.js"
    if not evp.exists():
        return
    ev = json.loads(re.search(r"\{.*\}", evp.read_text(encoding="utf-8"), re.S).group(0))
    gap = ev.get("vo_gap", 0.35)
    placed, words, end = {}, [], None
    for k, v in ev.get("vo", {}).items():
        wav = out / f"{k}.wav"
        if not wav.exists():
            continue
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)]))
        t = float(v) if not isinstance(v, str) else (end + gap if end is not None else 0.3)
        placed[k] = round(t, 3); end = t + d
        wj = out / f"{k}.words.json"
        if wj.exists():
            for i, w in enumerate(json.loads(wj.read_text(encoding="utf-8"))):
                words.append({"w": w["w"], "t": round(t + w["t"], 3), "d": w["d"], "k": w.get("k", False), "line": k, "i": i})
        print(f"  {k} at {t:6.2f}s -> {end:6.2f}s")
    (out / "placement.json").write_text(json.dumps(placed), encoding="utf-8")
    (root / "words.js").write_text("window.WORDS = " + json.dumps(words, ensure_ascii=False) + ";\n", encoding="utf-8")
    if end is not None:
        print(f"VO ends at {end:.2f}s -> set duration >= {end + 2.5:.1f}s (end card hold) in events.js and index.html")


asyncio.run(main())
place()
