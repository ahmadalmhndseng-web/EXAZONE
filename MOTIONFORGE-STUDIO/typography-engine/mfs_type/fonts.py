"""The studio's own font library. Families are split into an Arabic and a Latin file; this module picks per character."""
import functools
import hashlib
import os
import re
import tempfile

import skia
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from mfs_core import paths
from mfs_core.errors import StudioError

EM = 1000.0


def is_arabic_char(c):
    o = ord(c)
    return 0x600 <= o <= 0x6FF or 0x750 <= o <= 0x77F or 0x8A0 <= o <= 0x8FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def _ttf(woff2):
    if woff2.suffix == ".ttf":  # the font of the Quran is kept as its makers sign it
        return woff2
    data = woff2.read_bytes()
    out = paths.CACHE / "fonts" / f"{woff2.parent.name}-{woff2.stem}-{hashlib.sha256(data).hexdigest()[:12]}.ttf"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        f = TTFont(woff2)
        f.flavor = None
        fd, tmp = tempfile.mkstemp(dir=out.parent)
        os.close(fd)
        f.save(tmp)
        os.replace(tmp, out)  # several render processes may convert at once
    return out


class Face:
    """One font file. Outlines are in units of a 1000-unit em, y down."""

    def __init__(self, path):
        self.path = path
        self.hb_face = hb.Face(hb.Blob.from_file_path(str(path)))
        self.hb = hb.Font(self.hb_face)
        self.k = EM / self.hb_face.upem
        self.skia = skia.Font(skia.Typeface.MakeFromFile(str(path)), EM)
        self.skia.setHinting(skia.FontHinting.kNone)
        self.skia.setSubpixel(True)
        tt = TTFont(path, lazy=True)
        self.cmap = set(tt.getBestCmap())
        self.ascent, self.descent = tt["hhea"].ascent * self.k, -tt["hhea"].descent * self.k
        self._glyphs = {}

    def has(self, ch):
        return ord(ch) in self.cmap

    def glyph(self, gid):
        if gid not in self._glyphs:
            self._glyphs[gid] = self.skia.getPath(gid)
        return self._glyphs[gid]


@functools.lru_cache(maxsize=None)
def _face(path):
    return Face(path)


def families():
    out = {}
    for d in sorted(p for p in paths.FONTS.iterdir() if p.is_dir()):
        w = {"arabic": [], "latin": []}
        for f in [*d.glob("*.woff2"), *d.glob("*.ttf")]:
            script, weight = f.stem.split("-")
            w[script].append(int(weight))
        out[d.name] = {k: sorted(v) for k, v in w.items() if v}
    return out


@functools.lru_cache(maxsize=None)
def face(family, script, weight):
    d = paths.FONTS / family
    have = {int(m[1]): f for f in [*d.glob(f"{script}-*.woff2"), *d.glob(f"{script}-*.ttf")] if (m := re.fullmatch(rf"{script}-(\d+)", f.stem))} if d.is_dir() else {}
    if not have:
        return None
    return _face(_ttf(have[min(have, key=lambda w: abs(w - weight))]))


@functools.lru_cache(maxsize=None)
def stack(spec):
    """spec: "arabic-family:weight / latin-family:weight" or a single "family:weight". Cairo is the last resort."""
    parts = [p.strip() for p in spec.split("/")]
    out = []
    for i, p in enumerate(parts):
        fam, _, w = p.partition(":")
        weight = int(w or 700)
        if not (paths.FONTS / fam).is_dir():
            raise StudioError(f"Unknown font '{fam}'. Available: {', '.join(families())}")
        order = ("arabic", "latin") if i == 0 else ("latin", "arabic")
        out += [f for s in order if (f := face(fam, s, weight))]
        last = weight
    return tuple(out + [face("cairo", "arabic", last), face("cairo", "latin", last)])


def pick(faces, ch, current=None):
    """The face for a character. Stay with the current one when it can draw it, to keep words in one style."""
    arabic = is_arabic_char(ch)
    if current is not None and current.has(ch) and (arabic or not ch.isalnum()):
        return current
    if not arabic:
        # Digits and Latin letters come from a Latin file when there is one.
        body = [f for f in faces[:-2] if f.has(ch) and f.has("A") and not f.has("\u0628")]
        if body:
            return body[-1]  # in "arabic-family / latin-family" the named Latin family comes last and wins
    for f in faces:
        if f.has(ch):
            return f
    return current or faces[0]

