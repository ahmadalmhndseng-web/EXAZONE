"""Give a drawn character a mouth that opens and eyes that close. For drawings only: a real person's face is never changed."""
import cv2
import numpy as np
import skia

OPEN = (0, 0.3, 0.62, 1.0)


def _paint(hex_, a=1.0, blur=0, stroke=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(hex_[1:3], 16), int(hex_[3:5], 16), int(hex_[5:7], 16), int(255 * a)))
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def _draw(im, go):
    h, w = im.shape[:2]
    px = np.zeros((h, w, 4), np.uint8)
    s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px)
    go(s.getCanvas())
    s.flushAndSubmit()
    im[..., :3] = np.clip(im[..., :3] * (1 - px[..., 3:] / 255.0) + px[..., 2::-1], 0, 255)


def _cover(im, box, grow, u):
    """Skin over whatever is darker than its surroundings inside a box."""
    x0, y0, x1, y1 = (int(max(0, v)) for v in box)
    p = im[y0:y1, x0:x1, :3]
    v = p.max(2).astype(np.float32)
    m = (v < cv2.GaussianBlur(v, (0, 0), 60 * u) - 18).astype(np.uint8)
    odd = lambda n: max(3, int(n * u) // 2 * 2 + 1)
    m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((odd(25), odd(25)))), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (odd(grow), odd(grow))))
    m[:3] = m[-3:] = 0
    m[:, :3] = m[:, -3:] = 0
    q, on = p.astype(np.float32), m[..., None] > 0
    r = cv2.inpaint(p.copy(), m, 9, cv2.INPAINT_NS).astype(np.float32)
    for s in (40, 25, 14, 8):
        r = np.where(on, cv2.GaussianBlur(np.where(on, r, q), (0, 0), s * u), q)
    f = np.maximum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3 * u), m)[..., None]
    im[y0:y1, x0:x1, :3] = np.clip(r * f + q * (1 - f), 0, 255)


def _mouth(c, x, y, w, o, sad):
    """o: how far open, 0 to 1. Drawn for a half width of about 72."""
    u = w / 74
    c.save()
    c.translate(x, y)
    c.scale(u, u)
    w = 74 * (1 - (0.16 if sad else 0.04) * o)
    y = 28 if sad else -16
    top, low = -30 if sad else 30 * (1 - 0.75 * o), (-30 if sad else 30) + 12 + (118 if sad else 84) * o
    p = skia.Path()
    p.moveTo(-w, y)
    p.quadTo(0, y + 2 * top, w, y)
    p.cubicTo(w * 0.92, y + low * 1.32, -w * 0.92, y + low * 1.32, -w, y)
    p.close()
    c.drawPath(p, _paint("#8a5a48", 0.55, 7, 14))
    light = skia.Path(p)
    light.offset(0, 9)
    c.drawPath(light, _paint("#fff6ea", 0.55, 6, 7))
    b = p.computeTightBounds()
    ink = _paint("#34100e")
    ink.setShader(skia.GradientShader.MakeLinear([skia.Point(0, b.top()), skia.Point(0, b.bottom())], [_paint("#34100e").getColor(), _paint("#7d2a24").getColor()]))
    c.drawPath(p, ink)
    if o > 0.25:  # the tongue
        c.save()
        c.clipPath(p, True)
        r = w * 0.62
        c.drawOval(skia.Rect.MakeXYWH(-r, b.bottom() - 46 * o, 2 * r, 95), _paint("#d8615c", 1, 3))
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.55, b.bottom() - 36 * o, 1.1 * r, 22), _paint("#f09a90", 0.7, 6))
        c.restore()
    c.drawPath(p, _paint("#5a231d", 0.9, 0, 6))
    c.restore()


def _lid(c, x, y, w, sad):
    p = skia.Path()
    p.moveTo(x - w, y)
    p.quadTo(x, y + 2 * w * (0.35 if sad else -0.56), x + w, y)
    under = skia.Path(p)
    under.offset(0, 0.11 * w)
    c.drawPath(under, _paint("#8a5a48", 0.35, 0.13 * w, 0.3 * w))
    c.drawPath(p, _paint("#2c1a17", 1, 0, 0.26 * w))


def whiter(im):
    """The same drawing, clean and white; red cheeks and dark eyes keep their colour."""
    im = im.copy()
    x = im[..., :3].astype(np.float32) / 255
    y = 1 - (1 - np.minimum(x * np.array([1.17, 1.075, 1.005]), 1.0)) ** 1.12
    red = np.clip((y[..., 2] - y[..., 1] - 0.035) / 0.06, 0, 1)[..., None]
    y = y * red + y.max(2, keepdims=True) * np.array([1.0, 0.992, 0.985]) * (1 - red)
    k = np.clip((x.max(2, keepdims=True) - 0.35) / 0.25, 0, 1)
    im[..., :3] = np.clip((x * (1 - k) + y * k) * 255, 0, 255)
    return im


def faces(im, mouth, eyes, sad=False):
    """(open mouths, the same with closed eyes): four pictures each. mouth: (x, y, half its width); eyes: [(x, y, radius)], in pixels of `im`."""
    x, y, w = mouth
    u = w / 74
    bare = im.copy()
    _cover(bare, (x - 120 * u, y - 75 * u, x + 120 * u, y + 85 * u), 23, u)
    shut = bare.copy()
    for ex, ey, r in eyes:
        _cover(shut, (ex - 1.7 * r, ey - 1.7 * r, ex + 1.7 * r, ey + 1.63 * r), 17, r / 54)
    out = ([], [])
    for i, o in enumerate(OPEN):
        for pics, src in zip(out, (im if i == 0 else bare, shut)):
            p = src.copy()
            if src is not im:
                _draw(p, lambda c: _mouth(c, x, y, w, o, sad))
            if src is shut:
                _draw(p, lambda c: [_lid(c, ex, ey + 0.18 * r, 0.85 * r, sad) for ex, ey, r in eyes])
            pics.append(p)
    return out
