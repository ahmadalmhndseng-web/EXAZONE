"""Checks on a finished film as a viewer meets it: is the voice on time, do words come when they are said, are they spelled as said,
are the transitions clean, does the music leave the voice alone.

Works on any MP4. The words, the speech and the sounds come from a timeline (`of_timeline`) or from the folder of a drawn film
(`of_folder`, styles 29 to 36), and every finding carries the second to look at.
"""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

SR = 16000
EARLY, LATE = 0.45, 0.35      # seconds a word may stand before it is said, or come after it
OFF, FAR_OFF = 0.06, 0.12     # seconds between voice and picture: to be looked at, not to be sent
LEFT, COVERED = 18, 2.0       # grey levels that make a cut; decibels the voice must be over everything else
PLACEHOLDER = re.compile(r"(?:07[x٠X.]{2,}|x{4,}|lorem|@(?:handle|name|account)\b|(?:اسم|رقم) (?:المحل|الشركة|الكافيه|الهاتف|الزبون)|^حسابك$)", re.I)
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def item(check, level, message, t=None, more=()):
    """t: the second to look at; more: further seconds of the same finding."""
    return {"check": check, "level": level, "message": message, **({} if t is None else {"t": round(float(t), 2)}), **({"more": [round(float(x), 2) for x in more]} if more else {})}


def _list(times):
    return ", ".join(f"{t:.2f}" for t in times)


def norm(w):
    w = re.sub(r"[\u064b-\u0652\u0640]", "", w.translate(DIGITS).lower())
    w = re.sub("[أإآٱ]", "ا", w).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    return re.sub(r"[^\w%]+", "", w)


def bare(w):
    """Without the small words that Arabic writes on to the front: والسعر, بالسعر and السعر are one word."""
    return re.sub(r"^(?:[وفبكل]?ال|لل|[وبفل])(?=\w{3})", "", w)


def tokens(text):
    return [n for x in re.split(r"[\s|/\\*\-–،؛:]+", text) if (n := norm(x))]


# ---------- the picture

def pictures(path, w=90, h=160):
    """Every picture of the film, small and grey, and its rate."""
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", str(path)],
                                  capture_output=True, text=True).stdout)["streams"][0]
    a, b = map(int, q["r_frame_rate"].split("/"))
    if q["width"] > q["height"]:
        w, h = h, w
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}:flags=area,format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8)[:len(raw) // (w * h) * w * h].reshape(-1, h, w), a / b


def transitions(v, fps):
    """Pictures that do not belong, scraps of a shot between two cuts, empty moments and flashing."""
    out, x = [], v.astype(np.int16)
    if len(x) < 4:
        return [item("transitions", "warn", "the film is too short to look at")], []
    d = np.abs(np.diff(x, axis=0)).mean((1, 2))
    d2 = np.abs(x[2:] - x[:-2]).mean((1, 2))
    odd = [i for i in range(len(d2)) if min(d[i], d[i + 1]) > LEFT and d2[i] < 0.55 * min(d[i], d[i + 1])]
    out += [item("transitions", "warn", "one single picture does not belong here", (i + 1) / fps) for i in odd]
    scraps = []
    around = lambda i: float(np.median(np.r_[d[max(0, i - 5):max(0, i - 1)], d[i + 2:i + 6], 0]))
    cuts = [i for i in range(len(d)) if d[i] > LEFT and d[i] > 2.5 * around(i)]
    for a, b in zip(cuts, cuts[1:]):
        n = b - a
        if 1 < n <= max(2, round(fps * 0.1)) and d[a + 1:b].max(initial=0) < 0.4 * min(d[a], d[b]) and a not in odd:
            scraps.append((a + 1) / fps)
    if scraps:
        out.append(item("transitions", "warn", f"pictures that stand for a tenth of a second or less, at {_list(scraps)}: right for a planned flash or shutter (styles 17, 30, 34), wrong for a scrap of another shot", scraps[0], scraps[1:]))
    empty = np.r_[False, v.std((1, 2)) < 5, False]
    edges = np.flatnonzero(np.diff(empty.astype(int)))
    for a, b in zip(edges[::2], edges[1::2]):
        if (b - a) / fps > 0.25 and b < len(v):     # fading out at the very end is an ending
            out.append(item("transitions", "warn", f"an almost empty picture for {(b - a) / fps:.2f}s", a / fps))
    # opposite changes of light over a quarter of the picture; more than three flashes (six changes) in a second can harm people
    L, turns = (v[:, ::2, ::2] / 255.0) ** 2.2, []
    ext, s = L[0].copy(), np.zeros_like(L[0])
    for i in range(1, len(L)):
        up, dn = (L[i] - ext > 0.1) & (ext < 0.8), (ext - L[i] > 0.1) & (L[i] < 0.8)
        if ((up & (s <= 0)) | (dn & (s >= 0))).mean() > 0.25:
            turns.append(i / fps)
        ext = np.where(up | dn, L[i], np.where(s > 0, np.maximum(ext, L[i]), np.where(s < 0, np.minimum(ext, L[i]), ext)))
        s = np.where(up, 1, np.where(dn, -1, s))
    most, at = max([(sum(a <= y < a + 1 for y in turns), a) for a in turns], default=(0, 0))
    if most > 6:
        out.append(item("flashing", "warn", f"{most} changes of light in one second; six is the limit, more can harm people", at))
    return out or [item("transitions", "pass", f"{len(cuts)} cuts, none with a stray or empty picture")], [(i + 1) / fps for i in cuts]


# ---------- the sound

def sound(path, start=None, length=None):
    c = ["ffmpeg", "-v", "error", *(["-ss", f"{start:.3f}"] if start else []), "-i", str(path), *(["-t", f"{length:.3f}"] if length else []), "-vn", "-af", "aresample=async=1:first_pts=0",
         "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]    # a sound track that begins late in the file is late for the viewer too
    return np.frombuffer(subprocess.run(c, capture_output=True).stdout, "f4")


def _band(x):
    """300 to 3400 Hz, where speech is understood."""
    from scipy.signal import butter, sosfiltfilt
    return sosfiltfilt(butter(3, [300, 3400], "band", fs=SR, output="sos"), x) if len(x) > 100 else x


def voice(path, spoken):
    """Is the recording where its words are, from beginning to end, and can it be heard over the rest? spoken: the voice alone, on the film's clock."""
    mix, spoken = _band(sound(path)), _band(np.asarray(spoken, float))
    n = min(len(mix), len(spoken))
    mix, spoken = mix[:n], spoken[:n]
    if n < SR or np.abs(spoken).max(initial=0) < 1e-4:
        return []
    out, win, reach = [], 4 * SR, SR // 2
    loud = np.sqrt((spoken ** 2).mean())
    offs = []
    for a in range(0, max(1, n - win // 2), win):
        c = spoken[a:a + win]
        if np.sqrt((c ** 2).mean()) < 0.3 * loud:
            continue
        lo = max(0, a - reach)
        m = np.pad(mix[lo:a + len(c) + reach], (0, max(0, a + len(c) + reach - n)))
        N = 1 << int(np.ceil(np.log2(len(m) + len(c))))
        r = np.fft.irfft(np.fft.rfft(m, N) * np.conj(np.fft.rfft(c, N)), N)[:len(m) - len(c) + 1]
        fit = lambda k: abs(r[k]) / (np.linalg.norm(c) * np.linalg.norm(m[k:k + len(c)]) + 1e-9)
        k, home = int(np.abs(r).argmax()), a - lo
        near = max(0, home - int(OFF * SR))
        here = near + int(np.abs(r[near:home + int(OFF * SR) + 1]).argmax())
        if fit(here) > 0.85 * fit(k):   # a beat or a tone repeats itself: it fits a little later nearly as well as where it is
            k = here
        sure = fit(k)
        offs.append((a / SR, (lo + k - a) / SR, sure))
    known = [o for o in offs if o[2] > 0.35]
    if not known:
        return [item("voice in time", "warn", "the recording can hardly be recognised in the film: listen to it")]
    t, off, _ = max(known, key=lambda o: abs(o[1]))
    if abs(off) > OFF:
        out.append(item("voice in time", "fail" if abs(off) > FAR_OFF else "warn", f"the voice is {abs(off) * 1000:.0f} ms {'late' if off > 0 else 'early'}", t))
    else:
        out.append(item("voice in time", "pass", f"within {abs(off) * 1000:.0f} ms of its words from beginning to end"))
    shift = round(float(np.median([o[1] for o in known])) * SR)
    v = np.roll(spoken, shift)
    low = []
    for a in range(0, n - SR, SR // 2):
        s, m = v[a:a + SR], mix[a:a + SR]
        e = float(s @ s)
        if e < 0.15 * loud ** 2 * SR:
            continue
        g = float(m @ s) / e
        low.append((a / SR, 10 * np.log10(g * g * e / (float(((m - g * s) ** 2).sum()) + 1e-12) + 1e-12)))
    weak, run = [], []
    for t, db in [*low, (1e9, 99)]:
        if db < COVERED and (not run or t - run[-1] < 0.6):
            run.append(t)
            continue
        if len(run) >= 3:
            weak.append((run[0], run[-1] + 1))
        run = [t] if db < COVERED else []
    out += [item("voice over music", "warn", f"music or effects are as loud as the voice until {b:.1f}s", a) for a, b in weak]
    if low and not weak:
        out.append(item("voice over music", "pass", f"the voice is {np.median([x[1] for x in low]):.0f} dB over the rest"))
    return out


# ---------- the words

def _near(a, b):
    """One letter changed, missing or added."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    long, short = (a, b) if len(a) > len(b) else (b, a)
    if long[:-1] == short and long[-1] in "كهيانوت":    # سعر and سعرك: an ending, not a slip
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:]


def words(shown, said, known="", length=None):
    """shown: [(text, second)], said: [(word, from, to)], known: whatever else the person gave (brief, name)."""
    out, shown = [], [(s, t) for s, t in shown if tokens(s)]
    heard = [(norm(w), a) for w, a, *_ in said if norm(w)]
    vocabulary = {w for w, _ in heard}
    stems = {bare(w) for w in vocabulary}
    given = set(tokens(known))
    seen = set()
    if heard:
        timed, late, over = 0, {}, max(x[2] if len(x) > 2 else x[1] for x in said)
        for text, t in shown:
            if t is None or t > over - 0.2:     # what comes when all is said is a closing card
                continue
            t = max(t, 0)
            gaps = [min((t - a for w, a in heard if w == k or (len(k) > 3 and bare(w) == bare(k))), key=abs, default=None) for k in tokens(text)]
            gaps = [g for g in gaps if g is not None]
            if not gaps:
                continue
            timed += 1
            g = min(gaps, key=abs)
            # far from every time it is said, it is no caption but a title or a closing card
            if -2.5 < g < -EARLY or LATE < g < 2.5:
                late.setdefault(text, []).append((t, g))
        for text, x in late.items():
            t, g = max(x, key=lambda y: abs(y[1]))
            out.append(item("words in time", "warn", f"'{text}' comes {abs(g):.2f}s {'before' if g < 0 else 'after'} it is said", t))
        if not late and (timed or shown):
            out.append(item("words in time", "pass", f"{timed} texts come with their word" if timed else "the words take their time from the voice itself"))
        odd = len(out)
        for text, t in shown:
            nearby = {w for w, a in heard if t is not None and abs(a - t) < 1}
            for k in tokens(text):
                if k in seen or k in vocabulary or k in given or bare(k) in stems:
                    continue
                seen.add(k)
                if len(k) > 2 and not re.search(r"\d", k) and (w := next((w for w in (vocabulary if len(k) > 3 else nearby) if len(w) > min(3, len(k) - 1) and _near(bare(k), bare(w))), None)):
                    out.append(item("spelling", "warn", f"the film writes '{k}', the voice says '{w}'", t))
        if len(out) == odd:
            out.append(item("spelling", "pass", "no word is one letter away from what is said"))
    numbers = set(re.findall(r"\d+", " ".join([*vocabulary, *given])))
    loose = {}
    for text, t in shown:
        for m in re.findall(r"\d[\d,.]*\s*[%٪]?", text.translate(DIGITS)):
            n = re.sub(r"\D", "", m)
            if len(n) > 1 and n not in numbers and not any(n in x or x in n for x in numbers if len(x) > 1):
                loose.setdefault(n, (text, t))
    for n, (text, t) in loose.items():
        out.append(item("numbers", "warn", f"'{text}': nobody said or gave the number {n}. Is it right?", t))
    for text, t in shown:
        if PLACEHOLDER.search(text.strip()):
            out.append(item("stand-in", "warn", f"'{text}' is a stand-in: ask for the real one", t))
    first = min([t for _, t in shown if t is not None] + [a for text, t in shown if t is None for w, a in heard if w in tokens(text)], default=None)
    if first is not None and first > 1.5:
        out.append(item("first two seconds", "warn", f"the first words come at {first:.1f}s: with the sound off nobody knows what this is about", 0))
    elif first is not None:
        out.append(item("first two seconds", "pass", f"words from {max(first, 0):.1f}s on"))
    return out


def sounds(cuts, hits, music, plain=False):
    """Do the transitions have a sound, and does music come out of the library? hits: seconds of effects."""
    out = []
    if music == "none":
        out.append(item("music", "warn", "no music: take a track from the library, unless this is the Quran or the person wants none"))
    elif plain:
        out.append(item("music", "warn", "this is the plain bed the studio draws by itself: take a track from the library"))
    else:
        out.append(item("music", "pass", "a track of its own"))
    bare_ = [t for t in cuts if not any(abs(t - h) < 0.4 for h in hits)]
    if cuts and len(bare_) > max(2, len(cuts) / 2):
        out.append(item("sound of transitions", "warn", f"{len(bare_)} of {len(cuts)} cuts have no sound", bare_[0]))
    elif cuts:
        out.append(item("sound of transitions", "pass", f"{len(cuts) - len(bare_)} of {len(cuts)} cuts have a sound"))
    return out


# ---------- where the words of a film are written down

def of_timeline(tl):
    """[(text, second)] of every layer that shows words."""
    out = []

    def walk(x, base):
        if isinstance(x, list):
            for v in x:
                walk(v, base)
        elif isinstance(x, dict):
            text = x.get("text") or x.get("headline")
            if isinstance(text, str):
                own = x["times"][0] if isinstance(x.get("times"), list) and x["times"] else x.get("t")
                out.append((text.replace("\n", " "), None if own is None and "start" not in x else round(base + (own or 0), 3)))
            for k, v in x.items():
                if k not in ("fonts", "colors", "say", "ghost", "header"):
                    walk(v, base)

    for layer in tl["layers"]:
        if not layer.get("enabled", True) or layer["type"] in ("video", "subject"):
            continue
        if layer["type"] == "captions":
            out += [(" ".join(w["w"] for w in g["words"]), g["s"]) for g in layer["groups"]]
        elif layer["type"] == "end_card":
            out += [(layer[k], None) for k in ("headline", "button", "handle") if layer.get(k)]
        else:
            walk(layer, layer.get("start", 0))
    return out


def said_in(tl, analyses):
    """What is said, on the film's clock."""
    fps, by, out = tl["canvas"]["fps"], {a["id"]: a["speech"]["words"] for a in analyses}, []
    for s in tl["segments"]:
        a, b, at = s["in"] / fps, s["out"] / fps, s["start"] / fps
        out += [(w["w"], w["s"] - a + at, w["e"] - a + at) for w in by.get(s["source"], []) if a <= (w["s"] + w["e"]) / 2 < b]
    return out


def of_folder(folder):
    """The same for the folder of a drawn film (styles 29 to 36)."""
    folder = Path(folder)
    info = json.loads((folder / "out" / "info.json").read_text())
    said = [(w, a, b) for line in json.loads((folder / "said.json").read_text())["lines"] for w, a, b in line]
    shown = [(s, t) for s, t in info.get("texts", [])]
    hits = [c[1] for c in info["CUES"]]
    if (f := folder / "sounds.json").exists():
        hits += [x[1] for x in json.loads(f.read_text())]
    voices = [(at, f) for n, at in enumerate(info["LINES"]) if n for f in (folder / "voice").glob(f"{n}.*")]
    if whole := next((folder / "voice").glob("all.*"), None):
        voices = [(0, whole)]
    spoken = np.zeros(int(info["END"] * SR))
    for at, f in voices:
        a, x = max(0, int(at * SR)), sound(f)
        x = x[:max(0, len(spoken) - a)]
        spoken[a:a + len(x)] += x
    return {"spoken": spoken if voices else None, "shown": shown, "said": said, "hits": hits, "music": any(folder.glob("music.*")), "notes": info.get("notes", []), "drawn": "texts" in info}


def check(path, shown=(), said=(), spoken=None, known="", hits=(), music=None, plain=False, notes=()):
    """Everything that can be told from the film and its words."""
    v, fps = pictures(path)
    out, cuts = transitions(v, fps)
    if spoken is not None:
        out += voice(path, spoken)
    out += words(list(shown), list(said), known)
    if music is not None:
        out += sounds(cuts, list(hits), music, plain)
    out += [item("the drawing says", "warn", n) for n in notes]
    return out


def sheet(path, items, out, most=16):
    """Three pictures for every finding that has a second: just before, then, just after."""
    import cv2
    rows, times = [], []
    for i in items:
        for x in [i["t"], *i.get("more", [])] if i["level"] != "pass" and "t" in i else []:
            if not any(abs(x - t) < 0.15 for t in times):
                times.append(x)
    for t in sorted(times)[:most]:
        cells = []
        for k in (-0.12, 0.04, 0.4):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t + k):.3f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=-2:420", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True).stdout
            im = cv2.imdecode(np.frombuffer(raw, np.uint8), 1) if raw else None
            if im is not None:
                cells.append(im)
        if cells:
            r = np.hstack(cells)
            head = np.full((30, r.shape[1], 3), 32, np.uint8)
            cv2.putText(head, f"{t:.2f} s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 220, 255), 2, cv2.LINE_AA)
            rows.append(np.vstack([head, r]))
    if not rows:
        return None
    w = max(r.shape[1] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, 8, 0, w - r.shape[1] + 10, cv2.BORDER_CONSTANT, value=(32, 32, 32)) for r in rows]
    if len(rows) % 2:
        rows.append(np.full_like(rows[0], 32))
    cv2.imwrite(str(out), np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, len(rows), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return out
