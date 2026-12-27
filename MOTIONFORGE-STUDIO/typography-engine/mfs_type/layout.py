"""Text -> positioned vector outlines, with correct Arabic joining and right-to-left order."""
import functools
import unicodedata
from dataclasses import dataclass, field

import skia
import uharfbuzz as hb

from . import fonts
from .fonts import EM, is_arabic_char


@dataclass
class Unit:
    """The smallest thing that animates on its own: a word, or a letter of a Latin word."""
    path: skia.Path       # at final size, with its baseline origin at 0,0
    x: float
    y: float
    w: float
    word: int
    line: int
    rtl: bool
    ink: skia.Rect = None


@dataclass
class Layout:
    units: list
    lines: list = field(default_factory=list)     # (left, top, right, bottom) of each line
    bounds: tuple = (0, 0, 0, 0)                  # ink box of everything
    rtl: bool = False


def direction(text):
    for c in text:
        if is_arabic_char(c) and c.isalpha():
            return "rtl"
        if c.isalpha():
            return "ltr"
    return "rtl" if any(is_arabic_char(c) for c in text) else "ltr"


def _strong(c):
    if is_arabic_char(c) and not c.isdigit():
        return "rtl"
    if c.isalnum() or c in "@#%$+&_/":
        return "ltr"
    return None


def _runs(word, faces, base):
    """Split a word into (text, face, direction) runs, in reading order."""
    dirs = [_strong(c) for c in word]
    if not any(dirs):
        dirs = [base] * len(word)
    n = len(dirs)
    for i in range(n):  # neutral marks: between two equal directions take that one, otherwise the base
        if dirs[i] is None:
            left = next((d for d in reversed(dirs[:i]) if d), None)
            right = next((_strong(c) for c in word[i + 1:] if _strong(c)), None)
            dirs[i] = left if left and left == right else base
    out, cur = [], None
    for c, d in zip(word, dirs):
        cur = fonts.pick(faces, c, cur if out and out[-1][2] == d else None)
        if out and out[-1][1] is cur and out[-1][2] == d:
            out[-1][0] += c
        else:
            out.append([c, cur, d])
    return out


ENDS = set("اأإآٱدذرزوؤىةء")  # Arabic letters that never join the next one: a joined part of a word ends after them


def _part(text):
    """For every character, the number of the joined part of the word it is in."""
    out, n = [], 0
    for i, c in enumerate(text):
        if i and unicodedata.combining(c) == 0 and next((q for q in reversed(text[:i]) if not unicodedata.combining(q)), "") in ENDS:
            n += 1
        out.append(n)
    return out


@functools.lru_cache(maxsize=4096)
def shape_word(word, spec, base, parts=False):
    """[(path, x, advance)] per letter, plus total advance, in 1000-unit em. Arabic runs stay whole, or with `parts` are split where letters do not join."""
    faces = fonts.stack(spec)
    runs = _runs(word, faces, base)
    if base == "rtl":
        runs = runs[::-1]
    pieces, x = [], 0.0
    for text, face, d in runs:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.direction = d
        buf.guess_segment_properties()
        buf.direction = d
        hb.shape(face.hb, buf, {"kern": True, "liga": True})
        groups, part = {}, _part(text)
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            key = (part[info.cluster] if parts else 0) if d == "rtl" else info.cluster
            p, x0, _ = groups.setdefault(key, [skia.Path(), x, 0.0])
            g = face.glyph(info.codepoint)
            if g is not None:
                p.addPath(g, x - x0 + pos.x_offset * face.k, -pos.y_offset * face.k)
            x += pos.x_advance * face.k
            groups[key][2] = x - x0
        pieces += [tuple(g) for g in groups.values()]
    return pieces, x


def _visual_order(words, base):
    """Indexes of a line's words from left to right. Runs of the opposite direction keep their own order."""
    kinds = []
    for w in words:
        s = {_strong(c) for c in w} - {None}
        kinds.append("rtl" if "rtl" in s else "ltr" if any(c.isalpha() for c in w) else None)
    other = "ltr" if base == "rtl" else "rtl"
    for i, k in enumerate(kinds):
        if k is None:  # numbers and symbols join a foreign run only when enclosed by it
            left = next((x for x in reversed(kinds[:i]) if x), base)
            right = next((x for x in kinds[i + 1:] if x), base)
            kinds[i] = other if left == right == other else base
    # "256GB 512GB" inside Arabic is a spoken list, so its items flow with the Arabic; "MacBook Pro" stays one phrase.
    amount = [w[:1].isdigit() and any(c.isalpha() for c in w) for w in words]
    groups = []
    for i, k in enumerate(kinds):
        if groups and groups[-1][0] == k == other and not (amount[i] and amount[i - 1]):
            groups[-1][1].append(i)
        else:
            groups.append((k, [i]))
    seq = [g for _, g in groups]
    if base == "rtl":
        return [i for (k, g) in reversed(groups) for i in g]
    return [i for (k, g) in groups for i in (reversed(g) if k == other else g)] if seq else []


def _path_scaled(path, k):
    p = skia.Path()
    p.addPath(path, skia.Matrix.Scale(k, k))
    return p


def layout(text, spec, size, width=None, align="center", line_height=1.12, tracking=0.0, letters=False, base=None, word_space=0.26):
    """Lay text out around the origin: x is centred (or starts/ends) at 0, and y=0 is the middle of the block."""
    base = base or direction(text)
    k = size / EM
    paras = [p.split() for p in text.split("\n")]
    space = word_space * EM * (1 + tracking)
    shaped, lines, idx = [], [], 0
    for para in paras:
        cur, cur_w = [], 0.0
        for w in para:
            pieces, adv = shape_word(w, spec, base, letters == "parts")
            if tracking and len(pieces) > 1:
                pieces = [(p, x + i * tracking * EM, a) for i, (p, x, a) in enumerate(pieces)]
                adv += tracking * EM * (len(pieces) - 1)
            shaped.append((w, pieces, adv))
            need = adv if not cur else cur_w + space + adv
            if cur and width and need * k > width:
                lines.append((cur, cur_w))
                cur, cur_w = [idx], adv
            else:
                cur.append(idx)
                cur_w = need
            idx += 1
        if cur:
            lines.append((cur, cur_w))
    step = size * line_height
    faces = fonts.stack(spec)
    primary = faces[0] if base == "rtl" else fonts.pick(faces, "A")
    asc, desc = primary.ascent * k, primary.descent * k
    out = Layout([], rtl=base == "rtl")
    top0 = -(step * (len(lines) - 1) + asc + desc) / 2
    for ln, (ids, w) in enumerate(lines):
        w *= k
        left = {"center": -w / 2, "left": 0.0, "right": -w}[align]
        base_y = top0 + asc + ln * step
        out.lines.append((left, base_y - asc, left + w, base_y + desc))
        x = left
        for i in _visual_order([shaped[j][0] for j in ids], base):
            j = ids[i]
            word, pieces, adv = shaped[j]
            if letters and (letters == "parts" or not any(is_arabic_char(c) for c in word)):
                for p, px, pa in pieces:
                    out.units.append(Unit(_path_scaled(p, k), x + px * k, base_y, pa * k, j, ln, any(is_arabic_char(c) for c in word)))
            else:
                whole = skia.Path()
                for p, px, _ in pieces:
                    whole.addPath(p, px, 0)
                out.units.append(Unit(_path_scaled(whole, k), x, base_y, adv * k, j, ln, base == "rtl"))
            x += (adv + space) * k
    # Reading order drives the stagger, whatever the direction.
    out.units.sort(key=lambda u: (u.line, u.word, -u.x if u.rtl and letters else u.x))
    boxes = []
    for u in out.units:
        u.ink = u.path.computeTightBounds()
        if not u.ink.isEmpty():
            boxes.append((u.x + u.ink.left(), u.y + u.ink.top(), u.x + u.ink.right(), u.y + u.ink.bottom()))
    if boxes:
        a, b, c, d = zip(*boxes)
        out.bounds = (min(a), min(b), max(c), max(d))
    return out


@functools.lru_cache(maxsize=512)
def cached(*args, **kw):
    return layout(*args, **kw)


def fit_size(text, spec, width, height, line_height=1.12, tracking=0.0, wrap=True, limit=2000):
    """Largest size, to one decimal, whose ink fits the box. Line breaks written in the text are kept as the only ones."""
    own = sum(bool(p.strip()) for p in text.split("\n")) if "\n" in text else None
    lo, hi = 4.0, float(limit)
    for _ in range(18):
        mid = (lo + hi) / 2
        lay = layout(text, spec, mid, width if wrap else None, line_height=line_height, tracking=tracking)
        b = lay.bounds
        if b[2] - b[0] <= width and b[3] - b[1] <= height and own in (None, len(lay.lines)):
            lo = mid
        else:
            hi = mid
    # Stored sizes have one decimal. Round down, or the text can wrap differently from what was measured.
    return int(lo * 10) / 10
