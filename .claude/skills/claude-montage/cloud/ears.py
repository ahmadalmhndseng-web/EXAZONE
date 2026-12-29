"""What is said in a sound file, every word with its time, with MotionForge Studio's own listener:
ears.py <in.wav> <out.json> <model, not used> <ar|en|auto>"""
import json
import sys

from mfs_core.media import read_audio
from mfs_footage import speech


def segments(words, pause=0.55, most=16):
    """Sentences: a new one after a pause, after a full stop, or when a line grows too long to read."""
    out = []
    for w in words:
        last = out[-1] if out else None
        if last is None or w[1] - last[-1][2] > pause or len(last) >= most or last[-1][0][-1] in ".!?؟":
            out.append([w])
        else:
            last.append(w)
    return out


def main(wav, out, _model, lang):
    r = speech.transcribe(read_audio(wav, speech.SR, mono=True), language=lang)
    words = [[w["w"], round(float(w["s"]), 2), round(float(w["e"]), 2)] for w in r["words"]]
    heard = lang if lang != "auto" else "ar" if r["language"] == "ar" else "en"
    with open(out, "w", encoding="utf8") as f:
        json.dump({"lang": heard, "segments": segments(words)}, f, ensure_ascii=False)


if __name__ == "__main__":
    main(*sys.argv[1:5])
