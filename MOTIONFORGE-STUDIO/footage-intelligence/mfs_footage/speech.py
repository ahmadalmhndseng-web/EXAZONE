"""Speech ranges, transcript and word timing.

Whisper gives the words. Its exports carry no word times, so each word is then located in the audio by
forced alignment: a Viterbi path through the frame probabilities of a multilingual CTC model.
"""
import os
import re
import unicodedata

import numpy as np

from mfs_core import models

SR = 16000
STAR = -1
# CTC marks a letter once it has been heard, so raw starts run late. Measured in tests/test_speech.py.
START_BIAS = 0.09


def speech_ranges(audio, min_silence=0.25):
    """Voice activity as [[start, end], ...] seconds. audio: mono float32 at 16 kHz."""
    import sherpa_onnx
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = str(models.get("silero_vad"))
    cfg.silero_vad.threshold = 0.5
    cfg.silero_vad.min_silence_duration = min_silence
    cfg.silero_vad.min_speech_duration = 0.15
    cfg.silero_vad.max_speech_duration = 20
    cfg.sample_rate = SR
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)
    out, win = [], cfg.silero_vad.window_size

    def drain():
        while not vad.empty():
            s = vad.front
            out.append([s.start / SR, (s.start + len(s.samples)) / SR])
            vad.pop()
    for i in range(0, len(audio) - win + 1, win):
        vad.accept_waveform(audio[i:i + win])
        drain()
    vad.flush()
    drain()
    return [[round(a, 3), round(b, 3)] for a, b in out]


def _split(audio, ranges, limit=26.0):
    """Cut ranges longer than the recogniser can take (it drops everything after 30 s) at their quietest moments."""
    out = []
    for a, b in ranges:
        while b - a > limit:
            i = int((a + limit * 0.6) * SR)
            x = audio[i:int((a + limit) * SR)] ** 2
            win = int(0.12 * SR)
            level = np.convolve(x, np.ones(win) / win, "valid")
            cut = round((i + int(level.argmin()) + win / 2) / SR, 3)
            out.append([a, cut])
            a = cut
        out.append([a, b])
    return out


def _chunks(ranges, limit=26.0, gap=1.5):
    out = []
    for a, b in ranges:
        if out and b - out[-1][0] <= limit and a - out[-1][1] <= gap:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


class Aligner:
    def __init__(self, name="omnilingual-ctc"):
        import onnxruntime as ort
        d = models.get(name)
        so = ort.SessionOptions()
        so.intra_op_num_threads = os.cpu_count() or 1
        self.net = ort.InferenceSession(str(d / "model.int8.onnx"), so, providers=["CPUExecutionProvider"])
        self.ids = {}
        with open(d / "tokens.txt", encoding="utf-8") as f:
            for line in f:
                tok, i = line.rstrip("\n").rsplit(" ", 1)
                self.ids[tok] = int(i)
        self.space = self.ids[" "]

    def _targets(self, words):
        seq, owner = [], []
        for w, word in enumerate(words):
            if w:
                seq.append(self.space)
                owner.append(None)
            # Tashkeel is not spoken separately; digits are spoken as words the model spells out.
            text = "".join(c for c in unicodedata.normalize("NFC", spoken(word).lower()) if not unicodedata.combining(c))
            chars = [self.ids[c] for c in text if c.isalpha() and c in self.ids]
            if not chars or re.search(r"\d", text):
                chars = [STAR]
            seq += chars
            owner += [w] * len(chars)
        return seq, owner

    def align(self, audio, words):
        """[(start, end, confidence)] in seconds for each word."""
        if not words:
            return []
        x = (audio - audio.mean()) / np.sqrt(audio.var() + 1e-5)
        logits = self.net.run(None, {"x": x[None].astype(np.float32)})[0][0]
        logp = logits - np.logaddexp.reduce(logits, axis=1, keepdims=True)
        seq, owner = self._targets(words)
        T, hop = len(logp), len(audio) / SR / len(logp)
        n = 2 * len(seq) + 1
        emit = np.empty((T, n), np.float32)
        emit[:, 0::2] = logp[:, :1]
        # A wildcard for words whose letters differ from what is said ("90%" is spoken "ninety percent").
        # The small penalty makes it cover speech but not the silence around it.
        star = logp.max(1) - 0.1
        for i, s in enumerate(seq):
            emit[:, 2 * i + 1] = star if s == STAR else logp[:, s]
        skip = np.zeros(n, bool)  # a state may be entered from two back unless it repeats the same letter
        for i in range(1, len(seq)):
            skip[2 * i + 1] = seq[i] != seq[i - 1]
        score = np.full(n, -np.inf, np.float32)
        score[:2] = emit[0, :2]
        back = np.zeros((T, n), np.int8)
        for t in range(1, T):
            one = np.concatenate([[-np.inf], score[:-1]])
            two = np.where(skip, np.concatenate([[-np.inf, -np.inf], score[:-2]]), -np.inf)
            opts = np.stack([score, one, two])
            back[t] = opts.argmax(0)
            score = opts.max(0) + emit[t]
        s = n - 1 if score[-1] >= score[-2] else n - 2
        path = np.empty(T, int)
        for t in range(T - 1, -1, -1):
            path[t] = s
            s -= int(back[t, s])
        spans = [[None, None, []] for _ in words]
        for t, s in enumerate(path):
            if s % 2 and owner[s // 2] is not None:
                sp = spans[owner[s // 2]]
                sp[0] = t if sp[0] is None else sp[0]
                sp[1] = t + 1
                sp[2].append(emit[t, s])
        out, prev = [], 0.0
        for a, b, c in spans:
            if a is None:  # fewer frames than letters: keep order, mark as unreliable
                out.append((prev, prev, 0.0))
            else:
                out.append((a * hop, b * hop, float(np.exp(np.mean(c)))))
                prev = b * hop
        return out


def tokens(text):
    """Words of a corrected transcript. "256GB{two hundred fifty six gigabytes}" shows the first part and is timed by the second."""
    return [t for t in re.findall(r"[^\s{}]+(?:\{[^{}]*\})?", text) if re.search(r"\w", t)]


def shown(token):
    return token.split("{")[0]


def spoken(token):
    return re.sub(r"\s+", "", token[token.index("{") + 1:-1]) if token.endswith("}") else token


def _tidy(words, length):
    """Bias-corrected starts, ends that do not run into the next word."""
    for i, w in enumerate(words):
        nxt = words[i + 1]["s"] if i + 1 < len(words) else length
        w["e"] = max(w["s"] + 0.06, min(w["e"] + 0.04, nxt))
        w["s"], w["e"] = round(w["s"], 3), round(w["e"], 3)
    return words


def _place(aligner, audio, a, b, toks):
    """Time words inside [a, b] seconds, with a little room on both sides."""
    a, b = max(0, a - 0.2), min(len(audio) / SR, b + 0.2)
    return [{"w": shown(t), "s": a + max(0, s - START_BIAS), "e": a + e, "p": round(c, 3)}
            for t, (s, e, c) in zip(toks, aligner.align(audio[int(a * SR):int(b * SR)], toks))]


def retime(audio, lines, aligner="omnilingual-ctc"):
    """Words with times from a corrected transcript: [(start, end, text)]."""
    ali, words = Aligner(aligner), []
    for a, b, text in lines:
        if toks := tokens(text):
            words += _place(ali, audio, a, b, toks)
    return _tidy(words, len(audio) / SR)


def _recognizer(name, language):
    import sherpa_onnx
    d, m = models.get(name), name.split("-")[1]
    return sherpa_onnx.OfflineRecognizer.from_whisper(
        str(d / f"{m}-encoder.int8.onnx"), str(d / f"{m}-decoder.int8.onnx"), str(d / f"{m}-tokens.txt"),
        language="" if language == "auto" else language, num_threads=os.cpu_count() or 1)


def transcribe(audio, model="whisper-small", aligner="omnilingual-ctc", language="auto"):
    vad = speech_ranges(audio)
    words = []
    if vad:
        rec, ali = _recognizer(model, language), Aligner(aligner)
        for a, b in _chunks(_split(audio, vad)):
            clip = audio[int(max(0, a - 0.2) * SR):int((b + 0.2) * SR)]
            st = rec.create_stream()
            # The default of 6 tokens per second cuts off fast Arabic, which needs more tokens per word than English.
            st.set_option("max_tokens_per_second", "14")
            st.accept_waveform(SR, clip)
            rec.decode_stream(st)
            text = re.sub(r"[\[(][^\])]*[\])]|♪", " ", st.result.text)
            toks = [w for w in text.split() if re.search(r"\w", w)]
            words += _place(ali, audio, a, b, toks)
    _tidy(words, len(audio) / SR)
    return {"language": guess_language(words), "vad": vad, "words": words}


def is_arabic(text):
    return bool(re.search(r"[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]", text))


def guess_language(words):
    if not words:
        return None
    return "ar" if sum(is_arabic(w["w"]) for w in words) * 2 > len(words) else "other"
