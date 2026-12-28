"""Pictures of the 3D app film, drawn once: the app on the phone in parts that come off it, lines and letters of type, glow, steel, drips.

Everything is a premultiplied RGBA array. Colours follow the brand's main colour.
"""
import cv2
import numpy as np
import skia
import uharfbuzz as hb

from mfs_type import fonts
from mfs_type import layout as L

SW, SH = 1000, 2100  # the phone's screen


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def linear(h):
    """Light of a colour, its strongest part brought to 1, and how strong it was."""
    x = rgb(h) ** 2.2
    return x / max(x.max(), 1e-3), float(x.max())


def tone(grey, main, k):
    """A dark grey with a touch of the brand's colour, as #rrggbb. grey: three numbers 0-255."""
    return "#" + "".join(f"{int(min(255, g + m * k * 255)):02x}" for g, m in zip(grey, rgb(main)))


def turned(h, deg, light=1.0):
    """The same colour some degrees round the wheel."""
    x = cv2.cvtColor(np.float32([[rgb(h)]]), cv2.COLOR_RGB2HSV)
    x[0, 0, 0] = (x[0, 0, 0] + deg) % 360
    x[0, 0, 2] = min(1, x[0, 0, 2] * light)
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in cv2.cvtColor(x, cv2.COLOR_HSV2RGB)[0, 0])


def col(h, a=1.):
    return skia.Color4f(*rgb(h).tolist(), a)


class Pad:
    """A small canvas, k times as fine as its units."""

    def __init__(self, w, h, k=1.):
        self.s = skia.Surface(max(1, int(round(w * k))), max(1, int(round(h * k))))
        self.c = self.s.getCanvas()
        self.c.scale(k, k)
        self.c.clear(0)

    def paint(self, c, a=1., **kw):
        return skia.Paint(AntiAlias=True, Color4f=col(c, a), **kw)

    def rr(self, x, y, w, h, r, c, a=1., **kw):
        self.c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, self.paint(c, a, **kw))

    def text(self, s, spec, size, x, y, c="#ffffff", align="center", wide=None):
        """One line whose middle sits on y, smaller when it would be wider than `wide`."""
        if not s:
            return
        lay = L.layout(s, spec, size, None, align)
        if wide and (w := lay.lines[0][2] - lay.lines[0][0]) > wide:
            return self.text(s, spec, size * wide / w, x, y, c, align)
        for u in lay.units:
            self.c.save()
            self.c.translate(x + u.x, y + u.y)
            self.c.drawPath(u.path, self.paint(c))
            self.c.restore()

    def image(self, im, x, y, w, h=None, r=0.):
        """The picture w wide; with h it fills the box and what is too much is cut off."""
        k = max(w / im.width(), h / im.height()) if h else w / im.width()
        iw, ih = im.width() * k, im.height() * k
        h = h or ih
        self.c.save()
        if r or iw > w + .5 or ih > h + .5:
            self.c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r), True)
        self.c.drawImageRect(im, skia.Rect.MakeXYWH(x - (iw - w) / 2, y - (ih - h) / 2, iw, ih), skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True))
        self.c.restore()

    def read(self):
        i = self.s.makeImageSnapshot()
        a = np.zeros((i.height(), i.width(), 4), np.uint8)
        i.readPixels(skia.ImageInfo.Make(i.width(), i.height(), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a, a.strides[0])
        return a


def picture(a):
    return skia.Image.fromarray(np.ascontiguousarray(a), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)


def pixels(im):
    """A client's picture as straight RGBA."""
    return im.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


def cut_out(im):
    """Is the picture an object without a ground?"""
    a = pixels(im)[:, :, 3]
    return float((a[[0, -1]].mean() + a[:, [0, -1]].mean()) / 510) < .5


# --- type ---------------------------------------------------------------------------------------------------

def line(s, spec, size=400, pad=60, stroke=0.):
    """One line of white type: (picture, width, height, baseline from its top, middle), measured in parts of the size."""
    lay = L.layout(s, spec, size, None, "center")
    l, t, r, b = lay.bounds
    p = Pad(r - l + 2 * pad, b - t + 2 * pad)
    pen = p.paint("#ffffff", Style=skia.Paint.kStroke_Style, StrokeWidth=stroke, StrokeJoin=skia.Paint.kRound_Join) if stroke else p.paint("#ffffff")
    for u in lay.units:
        p.c.save()
        p.c.translate(u.x - l + pad, u.y - t + pad)
        p.c.drawPath(u.path, pen)
        p.c.restore()
    return p.read(), (r - l + 2 * pad) / size, (b - t + 2 * pad) / size, (lay.units[0].y - t + pad) / size, (l + r) / 2 / size


def glyphs(word, spec):
    """Every letter of a joined word on its own, in the shape it has in the word: [path] in reading order, and the width (1000 to the em)."""
    face = fonts.pick(fonts.stack(spec), next((c for c in word if not c.isspace()), word[0]))
    out, x = {}, 0.
    b = hb.Buffer()
    b.add_str(word)
    b.guess_segment_properties()
    hb.shape(face.hb, b, {"kern": True, "liga": True})
    blank = sum(p.x_advance for i, p in zip(b.glyph_infos, b.glyph_positions) if i.codepoint == 0) * face.k
    rtl = b.direction == "rtl"
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        path = out.setdefault(i.cluster, skia.Path())
        if i.codepoint:
            path.addPath(face.glyph(i.codepoint), x + p.x_offset * face.k, -p.y_offset * face.k)
        x += p.x_advance * face.k
    for i, c in enumerate(word):  # a mark that this font lacks comes from the next one, at the end of the word
        if c.isspace() or face.has(c):
            continue
        f = fonts.pick(fonts.stack(spec), c)
        b = hb.Buffer()
        b.add_str(c)
        b.guess_segment_properties()
        hb.shape(f.hb, b)
        path = f.glyph(b.glyph_infos[0].codepoint) if b.glyph_infos[0].codepoint else skia.Path()
        adv, new = b.glyph_positions[0].x_advance * f.k, skia.Path()
        if rtl:
            for j in out:
                moved = skia.Path()
                moved.addPath(out[j], adv - blank, 0)
                out[j] = moved
            new.addPath(path)
        else:
            new.addPath(path, x - blank, 0)
        out[i], x, blank = new, x + adv - blank, 0.
    return [out[k] for k in sorted(out)], x


def letters(word, spec, size=400, pad=50):
    """[(picture, middle x, middle y, w, h)] of every letter, in parts of the size, from the middle of the word and up from its baseline; and its width."""
    paths, w = glyphs(word, spec)
    out = []
    for q in paths:
        q = L._path_scaled(q, size / 1000)
        b = q.computeTightBounds()
        if b.isEmpty():
            continue
        p = Pad(b.width() + 2 * pad, b.height() + 2 * pad)
        p.c.translate(pad - b.left(), pad - b.top())
        p.c.drawPath(q, p.paint("#ffffff"))
        out.append((p.read(), (b.centerX() - w * size / 2000) / size, -b.centerY() / size, (b.width() + 2 * pad) / size, (b.height() + 2 * pad) / size))
    return out, w / 1000


def bevelled(a, depth=11):
    """The front of a solid letter: a dim face with a bright upper edge."""
    al = a[:, :, 3].astype(np.float32) / 255
    d = np.minimum(cv2.distanceTransform((al > .5).astype(np.uint8), cv2.DIST_L2, 5), depth) / depth
    d = cv2.GaussianBlur(d, (0, 0), 1.2)
    gx, gy = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3) * depth / 8, cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3) * depth / 8
    l = np.clip(gx * .5 + gy * .85, -1, 1)
    h = np.linspace(1, 0, len(a), dtype=np.float32)[:, None]
    v = np.clip(.40 + .10 * h + np.where(l > 0, l * .62, l * .22), .1, 1.) * al
    return (np.dstack([v, v, v, al]) * 255).astype(np.uint8)


# --- the brand's mark ----------------------------------------------------------------------------------------

def mark(im, name, spec):
    """The brand's mark in white on nothing: the logo without its ground, or the name when there is no logo."""
    if im is None:
        a = line(name, spec, 300, 8)[0]
        return a
    x = pixels(im)
    k = min(1., 1600 / max(x.shape[:2]))
    x = cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(np.float32)
    al = x[:, :, 3] / 255
    ys, xs = np.where(al > .5)
    if not len(ys):
        return line(name, spec, 300, 8)[0]
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    if al[y0:y1, x0:x1].mean() > .72:  # a filled tile: what differs from its ground is the mark
        c, n = x[y0:y1, x0:x1], max(2, (y1 - y0) // 12)
        m = max(2, (x1 - x0) // 12)
        inside = al[y0:y1, x0:x1] > .9
        rim = np.ones(inside.shape, bool)
        rim[n:-n, m:-m] = False
        ground = np.median(c[rim & inside][:, :3] if (rim & inside).any() else c.reshape(-1, 4)[:, :3], 0)
        d = np.linalg.norm(c[:, :, :3] - ground, axis=2)
        part = d[n // 2:-(n // 2) or None, m // 2:-(m // 2) or None]
        top = max(40., float(np.percentile(part, 99)))
        al = np.zeros_like(d)
        al[n // 2:-(n // 2) or None, m // 2:-(m // 2) or None] = np.clip((part / top - .35) / .5, 0, 1)
    else:
        al = al[y0:y1, x0:x1]
    ys, xs = np.where(al > .5)
    if not len(ys):
        return line(name, spec, 300, 8)[0]
    al = np.pad(al, 6)[ys.min():ys.max() + 13, xs.min():xs.max() + 13]
    g = 900 / max(al.shape)
    al = cv2.resize(al, None, fx=g, fy=g, interpolation=cv2.INTER_CUBIC if g > 1 else cv2.INTER_AREA).clip(0, 1)
    return (np.dstack([al] * 4) * 255).astype(np.uint8)


def fitted(m, w, h=None):
    """Size of the mark inside w by h (h: half of w): (width, height)."""
    r = m.shape[0] / m.shape[1]
    w = min(w, (h or w * .5) / r)
    return w, w * r


def tile(m, main, size=600):
    """The app's icon: the mark on the brand's colour with a white rim."""
    p = Pad(size, size)
    k = size / 600
    p.rr(0, 0, size, size, 138 * k, "#ffffff")
    p.rr(22 * k, 22 * k, 556 * k, 556 * k, 120 * k, main)
    w, h = fitted(m, 420 * k, 330 * k)
    p.image(picture(m), (size - w) / 2, (size - h) / 2, w)
    return p.read()


# --- the app --------------------------------------------------------------------------------------------------

def icon(p, kind, x, y, r=24, c="#ffffff", w=5.):
    q = p.paint(c, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    k = skia.Path()
    if kind == "home":
        k.moveTo(x - r, y - r * .05)
        for a, b in ((0, -1), (1, -.05), (1, 1), (-1, 1)):
            k.lineTo(x + a * r, y + b * r)
        k.close()
        k.moveTo(x, y + r)
        k.lineTo(x, y + r * .3)
    elif kind == "search":
        k.addCircle(x - r * .15, y - r * .15, r * .75)
        k.moveTo(x + r * .4, y + r * .4)
        k.lineTo(x + r, y + r)
    elif kind == "plus":
        k.moveTo(x - r, y)
        k.lineTo(x + r, y)
        k.moveTo(x, y - r)
        k.lineTo(x, y + r)
    elif kind == "bag":
        k.addRoundRect(skia.Rect.MakeLTRB(x - r, y - r * .5, x + r, y + r), r * .3, r * .3)
        k.addArc(skia.Rect.MakeLTRB(x - r * .5, y - r * 1.1, x + r * .5, y), 180, 180)
    elif kind == "wallet":
        k.addRoundRect(skia.Rect.MakeLTRB(x - r, y - r * .75, x + r, y + r * .8), r * .3, r * .3)
        k.moveTo(x - r, y - r * .2)
        k.lineTo(x + r, y - r * .2)
        k.moveTo(x + r * .4, y + r * .3)
        k.lineTo(x + r * .55, y + r * .3)
    elif kind == "bell":
        k.moveTo(x - r * .9, y + r * .5)
        k.quadTo(x - r * .6, y + r * .2, x - r * .6, y - r * .3)
        k.arcTo(skia.Rect.MakeLTRB(x - r * .6, y - r * .95, x + r * .6, y + r * .25), 180, 180, False)
        k.quadTo(x + r * .6, y + r * .2, x + r * .9, y + r * .5)
        k.close()
        k.moveTo(x - r * .2, y + r * .85)
        k.lineTo(x + r * .2, y + r * .85)
    p.c.drawPath(k, q)


def _glow(p, w, h, x, y, r, c1, c2):
    p.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), r, [col(c1).toColor(), col(c2).toColor()])))


def item_colours(q, i, main):
    """Light and dark of an item's card."""
    c = q.get("color") or turned(main, (32, 0, -28)[i % 3], 1.0)
    if isinstance(c, str):
        c = [turned(c, 0, 1.25), turned(c, -6, .62)]
    return c


def screen(L_, image, m, K=1.6):
    """The app, dark, in the brand's colours: {name: (picture, x, y, w, h)} in screen pixels. "base" is the screen, the rest are parts that come off it."""
    main, ui, bold, big = L_["colors"]["main"], L_["small"], L_["ui"], L_["font"]
    panel, white, soft = tone((30, 28, 29), main, .055), "#ffffff", "#c9b9bb"
    items, circles, get = L_["items"], L_["circles"], lambda part: next((q["text"] for q in L_["words"] if q.get("part") == part), "")
    b = Pad(SW, SH, K)
    b.c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeWH(SW, SH), 150, 150), True)
    b.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, SH)], [col(tone((13, 12, 13), main, .06)).toColor(), col(tone((6, 7, 7), main, .027)).toColor()])))
    b.text("9:41", "inter-tight:700", 40, 850, 62)
    b.rr(110, 48, 62, 30, 9, white)
    b.rr(176, 57, 6, 12, 3, white)
    for i in range(4):
        b.rr(206 + i * 13, 72 - i * 7, 8, 8 + i * 7, 3, white)
    b.rr(385, 30, 230, 62, 31, "#000000")
    icon(b, "bell", 120, 165, 30, w=6)
    icon(b, "plus", 880, 165, 26, w=7)
    b.text(L_["brand"], bold, 60, 500, 165, wide=520)
    b.text(L_["brand"], bold, 46, 690, 262, align="right", wide=560)
    for i, q in enumerate(L_["sections"][:3]):
        b.text(q[0], bold, 42, 690 - i * 205, 350, align="right", wide=185)
        b.text(q[1] if len(q) > 1 else "", ui, 27, 690 - i * 205, 398, soft, align="right", wide=190)
    b.text(L_["hello"][0], ui, 40, 940, 490, "#f1e6e7", align="right", wide=860)
    b.text(L_["hello"][1], bold, 44, 940, 556, align="right", wide=860)

    def square(q, i, x, y):  # one of the pictures at the foot
        im = image(q["asset"]) if q.get("asset") else None
        if im is not None and not cut_out(im):
            b.image(im, x, y, 322, 322, 52)
            return
        b.c.save()
        b.c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, 322, 322), 52, 52), True)
        _glow(b, 322, 322, x + 161, y + 130, 250, *item_colours(q, i, main))
        if im is not None:
            k = min(250 / im.width(), 230 / im.height())
            b.image(im, x + 161 - im.width() * k / 2, y + 161 - im.height() * k / 2, im.width() * k)
        b.c.restore()
    tiles = L_["tiles"] or items or [{}]
    for n in range(6):
        i = (n if n < 3 else (n - 3) * 2) % len(tiles)
        square(tiles[i], i, 677 - n % 3 * 333, 1650 + n // 3 * 333)
    out = {"base": (b.read(), 0, 0, SW, SH)}

    def part(name, x, y, w, h, draw, k=K):
        p = Pad(w, h, k)
        draw(p)
        out[name] = (p.read(), x, y, w, h)

    def logo(p):
        p.c.drawCircle(115, 115, 113, p.paint(main))
        w, h = fitted(m, 170, 140)
        p.image(picture(m), 115 - w / 2, 115 - h / 2, w)
    part("logo", 725, 215, 230, 230, logo, 3.2)

    def note(p):
        p.rr(0, 0, 940, 130, 26, panel)
        p.text(L_["note"][0], bold, 46, 900, 46, align="right", wide=860)
        p.text(L_["note"][1], ui, 33, 900, 96, soft, align="right", wide=860)
    part("panel", 30, 612, 940, 130, note)
    for n, x, c, s in (("btn1", 505, main, L_["buttons"][0]), ("btn2", 30, panel, L_["buttons"][1])):
        part(n, x, 762, 465, 92, lambda p, c=c, s=s: (p.rr(0, 0, 465, 92, 24, c), p.text(s, bold, 42, 232, 46, wide=420)))

    def ring(q):
        def f(p):
            p.c.drawCircle(90, 90, 87, p.paint(tone((76, 67, 70), main, .055), Style=skia.Paint.kStroke_Style, StrokeWidth=6))
            if not q:
                p.c.drawCircle(90, 90, 77, p.paint(tone((8, 8, 8), main, .03)))
                icon(p, "plus", 90, 90, 24, w=6)
                return
            p.c.save()
            c = skia.Path()
            c.addCircle(90, 90, 76)
            p.c.clipPath(c, True)
            p.c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(90, 60), 110, [skia.Color(255, 214, 200), col(turned(main, 0, 1.0)).toColor()])))
            if q.get("asset"):
                im = image(q["asset"])
                if q.get("box"):  # middle x, top and width of the face, in parts of the picture
                    x, y, w = q["box"]
                    k = 160 / (w * im.width())
                    p.image(im, 90 - x * im.width() * k, 90 - y * im.height() * k, im.width() * k)
                elif cut_out(im):
                    k = min(132 / im.width(), 120 / im.height())
                    p.image(im, 90 - im.width() * k / 2, 90 - im.height() * k / 2, im.width() * k)
                else:
                    p.image(im, 14, 14, 152, 152)
            p.c.restore()
        return f
    for i in range(4):
        q = circles[i] if i < len(circles) else None
        if i > len(circles):
            break
        x = 880 - i * 232
        n, s = f"circle{i}" if q else "new", get(f"circle{i}") if q else L_.get("more", "")
        part(n, x - 90, 895, 180, 180, ring(q), 3.4)
        part(n + "-t", x - 90 - 20, 1078, 220, 60, lambda p, s=s: p.text(s, bold, 38, 110, 28, wide=215), 3.)
    for i, q in enumerate(items[:3]):
        c1, c2 = item_colours(q, i, main)
        im = image(q["asset"]) if q.get("asset") else None

        def card(p, c1=c1, c2=c2, s=get(f"item{i}"), im=im):
            p.c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeWH(322, 412), 12, 12), True)
            _glow(p, 322, 412, 161, 170, 300, c1, c2)
            if im is not None:
                p.c.drawOval(skia.Rect.MakeXYWH(50, 245, 222, 46), p.paint("#000000", .3, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
            p.text(s, big, 74, 161, 356 if im is not None else 206, wide=290)
        part(f"item{i}", 677 - i * 333, 1228, 322, 412, card, 3.)
        if im is not None:
            w = min(292, 280 * im.width() / im.height())
            h = w * im.height() / im.width()
            r = 0 if cut_out(im) else 26
            part(f"item{i}-f", 677 - i * 333 + 161 - w / 2, 1228 + 158 - h / 2, w, h, lambda p, im=im, w=w, h=h, r=r: p.image(im, 0, 0, w, h if r else None, r), 1.7)

    def tab(p):
        p.rr(0, 0, 900, 140, 70, tone((16, 18, 19), main, .055), .93)
        p.rr(700, 14, 186, 112, 56, tone((36, 36, 39), main, .17))
        for i, k in enumerate(("home", "wallet", "bag", "search")):
            icon(p, k, 793 - i * 215, 70, 30, tone((60, 60, 60), main, .77) if i == 0 else white, 6)
    part("tab", 50, 1920, 900, 140, tab)
    return out


# --- light and matter ------------------------------------------------------------------------------------------

def shade(w, h, r, blur, a=1., k=1.):
    p = Pad(w + 4 * blur, h + 4 * blur, k)
    p.rr(2 * blur, 2 * blur, w, h, r, "#ffffff", a, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p.read()


def rod(w=96, h=2048, seed=3):
    """A steel rod: light from the left, a warm edge on the right, fine wear along it."""
    r = np.random.default_rng(seed)
    x = np.linspace(-1, 1, w, dtype=np.float32)[None]
    n = np.sqrt(np.clip(1 - x * x, 0, 1))
    l = .07 + .34 * np.exp(-((x + .36) / .34) ** 2) + .10 * np.exp(-((x - .72) / .2) ** 2) + .12 * n
    noise = lambda s: cv2.GaussianBlur(r.normal(size=(h, w)).astype(np.float32), (0, 0), s)
    g = noise(2.2) * 2.2 + noise(9) * 7
    v = np.clip(l * (1 + .30 * np.clip(g, -1.5, 1.5)), 0, 1)
    c = np.dstack([v, v * .93, v * .92])
    c[:, :, 0] += .07 * np.exp(-((x - .74) / .2) ** 2)
    al = np.clip((1 - np.abs(x)) * w / 3, 0, 1) * np.ones((h, 1), np.float32)
    return (np.dstack([np.clip(c, 0, 1) * al[..., None], al]) * 255).astype(np.uint8)


def drip(n=64, h=512):
    p, k, m = Pad(n, h), skia.Path(), n / 2
    k.moveTo(0, 0)
    k.cubicTo(m * .55, 10, m * .62, 60, m * .62, 120)
    k.lineTo(m * .5, h - 90)
    k.cubicTo(m * .3, h - 20, m * .7, h - 4, m, h - 4)
    k.cubicTo(m * 1.3, h - 4, m * 1.7, h - 20, m * 1.5, h - 90)
    k.lineTo(m * 1.38, 120)
    k.cubicTo(m * 1.38, 60, m * 1.45, 10, n, 0)
    k.close()
    p.c.drawPath(k, p.paint("#ffffff"))
    return p.read()
