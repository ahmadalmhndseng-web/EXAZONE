"""The Quran for style 23: its text comes only from the mushaf in shared-assets/quran, never from what was recognised.

What is recognised in a recitation serves to find the verses and the second of every word. Words are compared by their consonants: long vowels, hamzas and marks
are written differently in the mushaf and in everyday spelling.
"""
import functools
import gzip
import json
import re

import numpy as np

from .errors import StudioError
from .paths import ROOT

FONT = "kfgqpc-hafs:400"
SURE = .62  # below this the verses are not named
STOPS = "ۖۗۚۙۘۛ"  # where the mushaf lets the reader stop
DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
SEEK = ["اعوذ", "بالله", "من", "الشيطان", "الرجيم"]


@functools.lru_cache(1)
def book():
    return json.loads(gzip.decompress((ROOT / "shared-assets" / "quran" / "hafs.json.gz").read_bytes()))


def bones(w):
    """The consonants of a word."""
    w = re.sub("[^\u0621-\u064a]", "", w)
    return re.sub("[اأإآٱءؤئىويـ]", "", w).replace("ة", "ه") or re.sub("[^\u0621-\u064a]", "", w)[:1]


def plain(i):
    """Word i in everyday spelling, or as the mushaf writes it where the source gives none."""
    return book()["rasm_imlai"][i] or book()["words"][i]


@functools.lru_cache(1)
def _signs():
    b, out = book(), {}
    for i, k in b["marks"]:
        out.setdefault(i, []).append((b["mark_types"][k]["side"], b["mark_types"][k]["sign"]))
    return out


def word(i):
    """Word i as the mushaf writes it, with its signs."""
    s = _signs().get(i, [])
    return "".join(q for side, q in s if side == "before") + book()["words"][i] + "".join(q for side, q in s if side == "after")


def place(i):
    """(surah, verse, is it the verse's last word) of word i."""
    b = book()
    a = int(np.searchsorted(b["ayah_starts"], i, "right")) - 1
    s = int(np.searchsorted(b["surah_starts"], i, "right")) - 1
    first = int(np.searchsorted(b["ayah_starts"], b["surah_starts"][s]))
    end = b["ayah_starts"][a + 1] if a + 1 < len(b["ayah_starts"]) else len(b["words"])
    return s + 1, a - first + 1, i == end - 1


def name(s): return book()["surahs"][s - 1]["name_ar"]


def span(ref):
    """Words of "112", "112:1-4" or "2:255": (first, one after the last)."""
    m = re.fullmatch(r"\s*(\d+)\s*(?::\s*(\d+)\s*(?:-\s*(\d+))?)?\s*", str(ref).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
    b = book()
    if not m or not 1 <= int(m[1]) <= 114:
        raise StudioError(f"'{ref}' names no verses. Write them as 112, 112:1-4 or 2:255")
    s = int(m[1]) - 1
    n = b["surahs"][s]["ayah_count"]
    a, z = int(m[2] or 1), int(m[3] or m[2] or n)
    if not 1 <= a <= z <= n:
        raise StudioError(f"Surah {name(s + 1)} has {n} verses; '{ref}' is not among them")
    starts = [*b["ayah_starts"], len(b["words"])]
    first = b["ayah_starts"].index(b["surah_starts"][s])
    return starts[first + a - 1], starts[first + z]


@functools.lru_cache(1)
def _letters():
    """(all the words' consonants in one line, the word each letter belongs to, {five letters: where})."""
    parts = [bones(plain(i)) for i in range(len(book()["words"]))]
    line = "".join(parts)
    own = np.repeat(np.arange(len(parts)), [len(p) for p in parts])
    at = {}
    for i in range(len(line) - 4):
        at.setdefault(line[i:i + 5], []).append(i)
    return line, own, at


def like(a, b):
    """How much two words are alike, 0 to 1."""
    if a == b:
        return 1.
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return 1 - d[-1] / max(len(a), len(b), 1)


def match(heard, first, last, whole=False):
    """Pairs (heard word, word of the mushaf) between first and last. whole: every word of the mushaf counts, otherwise its ends may stay unheard."""
    H, M = [bones(w) for w in heard], [bones(plain(i)) for i in range(first, last)]
    n, m = len(H), len(M)
    D, B = np.zeros((n + 1, m + 1)), np.zeros((n + 1, m + 1), int)
    D[1:, 0] = np.arange(1, n + 1) * .6
    if whole:
        D[0, 1:] = np.arange(1, m + 1) * .6
    B[1:, 0], B[0, 1:] = 1, 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            c = (D[i - 1, j - 1] + 1 - like(H[i - 1], M[j - 1]), D[i - 1, j] + .6, D[i, j - 1] + .6)
            B[i, j] = int(np.argmin(c)); D[i, j] = c[B[i, j]]
    i, j = n, m if whole else int(np.argmin(D[n]))
    out = []
    while i and j:
        if B[i, j] == 0:
            i, j = i - 1, j - 1
            if like(H[i], M[j]) >= .5:
                out.append((i, first + j))
        elif B[i, j] == 1:
            i -= 1
        else:
            j -= 1
    return out[::-1]


def find(heard):
    """(first word, one after the last, how sure 0..1) of the verses these words come from, or None."""
    line, own, at = _letters()
    q = "".join(bones(w) for w in heard)
    votes = {}
    for i in range(len(q) - 4):
        for p in at.get(q[i:i + 5], ())[:400]:
            k = (p - i) // 24
            for b in (k, k + 1):
                votes[b] = votes.get(b, 0) + 1
    best = None
    for k in sorted(votes, key=votes.get, reverse=True)[:12]:
        a, b = max(0, k * 24 - 40), min(len(line) - 1, k * 24 + int(len(q) * 1.15) + 40)
        got = match(heard, int(own[a]), int(own[b]) + 1)
        if not got:
            continue
        i0, i1 = got[0][1], got[-1][1] + 1
        letters = sum(len(bones(heard[h])) * like(bones(heard[h]), bones(plain(m))) for h, m in got)
        sure = letters / max(len(q), sum(len(bones(plain(i))) for i in range(i0, i1)))
        if best is None or sure > best[2] + 1e-6:
            best = i0, i1, sure
    return best


def verses(words, ref=None):
    """What was recited, as the mushaf has it: ([{"text", "s", "e", "i", "last": number of the verse that ends here or None}], how sure), or None when it is not from the Quran."""
    said = [w for w in words if re.search("[\u0621-\u064a]", w["w"])]
    base = [bones(w) for w in SEEK]
    if len(said) > 5 and sum(like(bones(a["w"]), b) for a, b in zip(said[:5], base)) > 3.6:
        said = said[5:]  # seeking refuge before the recitation is no verse
    text = lambda q: [w["w"] for w in q]
    lead = []
    if ref:
        first, last = span(ref)
        if first in book()["surah_starts"] and place(first)[0] not in (1, 9) and len(said) > 4 and len(match(text(said[:4]), 0, 4)) >= 3:
            lead, said = said[:4], said[4:]
        got, sure = match(text(said), first, last, True), 1.
    else:
        if len(said) > 6 and len(match(text(said[:4]), 0, 4)) >= 3:
            rest = find(text(said[4:]))
            if rest and rest[0] in book()["surah_starts"] and place(rest[0])[0] not in (1, 9):
                lead, said = said[:4], said[4:]
        hit = find(text(said)) if len(said) >= 3 else None
        if not hit or hit[2] < SURE:
            return None
        first, last, sure = hit
        while first and not place(first - 1)[2] and first > hit[0] - 3:  # a word or two at the edge of a verse that were not heard
            first -= 1
        if first and not place(first - 1)[2]:
            first = hit[0]
        z = last
        while not place(z - 1)[2] and z < last + 3:
            z += 1
        last = z if place(z - 1)[2] else last
        got = match(text(said), first, last, True)
    out = []
    for q, a, b in ((lead, 0, 4), (said, first, last)):
        if not q:
            continue
        pairs = match(text(q), a, b, True) if q is lead else got
        t = {m: (q[h]["s"], q[h]["e"]) for h, m in pairs}
        if not t:
            raise StudioError(f"Nothing of '{ref}' was heard in the recording. Check the verses' numbers")
        known = sorted(t)
        lo, hi = q[0]["s"], q[-1]["e"]
        for i in range(a, b):
            if i not in t:  # a word that was not recognised stands between its neighbours
                p, n = max((k for k in known if k < i), default=None), min((k for k in known if k > i), default=None)
                x, y = t[p][1] if p is not None else lo, t[n][0] if n is not None else hi
                l, r = (p if p is not None else a - 1), (n if n is not None else b)
                w = max(0., y - x) / max(1, r - l - 1)
                t[i] = x + (i - l - 1) * w, x + (i - l) * w
        for i in range(a, b):
            s, v, end = place(i)
            out.append({"text": word(i), "s": float(t[i][0]), "e": float(t[i][1]), "i": i, "surah": s, "last": v if end and q is not lead else None, "lead": q is lead, "heard": i in known})
    if not out:
        raise StudioError(f"Nothing of '{ref}' was heard in the recording. Check the verses' numbers")
    for x, y in zip(out, out[1:]):
        y["s"] = max(y["s"], x["s"] + .05)
    return out, sure


def number(n): return str(n).translate(DIGITS)
