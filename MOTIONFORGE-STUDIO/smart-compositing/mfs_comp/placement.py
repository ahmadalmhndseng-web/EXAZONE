"""Where to put type so that a person covers part of it but it can still be read."""
import cv2
import numpy as np
import skia

from mfs_type.draw import text_layout
from mfs_type.layout import fit_size

# Interface-free area of a vertical post: clear of the caption, buttons and top bar of the big apps.
SAFE = {"top": 0.10, "bottom": 0.20, "left": 0.06, "right": 0.06}


def coverage_of(layer, w, h, k=0.25):
    """Rasterise a text layer at rest -> float mask at k scale, and how it splits into words."""
    W, H = round(w * k), round(h * k)
    lay = text_layout(layer)
    out = []
    for u in lay.units:
        px = np.zeros((H, W, 4), np.uint8)
        s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), px, W * 4)
        cv = s.getCanvas()
        cv.scale(k, k)
        cv.translate(layer["x"] + u.x, layer["y"] + u.y)
        cv.drawPath(u.path, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
        s.flushAndSubmit()
        out.append(px[..., 3].astype(np.float32) / 255)
    return out


def visibility(layer, mattes, w, h):
    """How much of the type stays visible behind the person: overall, and for the worst-hidden word."""
    words = coverage_of(layer, w, h)
    H, W = words[0].shape
    a = np.mean([cv2.resize(np.asarray(m, np.float32), (W, H), interpolation=cv2.INTER_AREA) for m in mattes], 0)
    vis = [float((c * (1 - a)).sum() / max(c.sum(), 1e-6)) for c in words]
    total = sum(c.sum() for c in words)
    return float(sum((c * (1 - a)).sum() for c in words) / total), min(vis)


def place_behind(text, spec, mattes, w, h, line_height=1.0, want=(0.76, 0.96), top=SAFE["top"], bottom=0.62):
    """Find size and position for type behind the person.

    Returns {"size", "x", "y", "width", "visible", "worst_word"} or None if no position is readable.
    Good: big, 4-24% hidden, no word more than 30% hidden (Arabic stops being readable soon after that,
    because the covered part is the middle of a joined word). None means: do not put it behind.
    """
    best = None
    box_w = round(w * (1 - SAFE["left"] - SAFE["right"]), 1)
    for frac in (0.42, 0.34, 0.27, 0.21, 0.16, 0.12, 0.09):
        size = fit_size(text, spec, box_w, h * frac, line_height)
        L = {"text": text, "font": spec, "size": size, "width": box_w, "line_height": line_height, "x": w / 2, "y": 0}
        b = text_layout(L).bounds
        half = (b[3] - b[1]) / 2
        mid = (b[1] + b[3]) / 2
        for y in np.linspace(top * h + half, bottom * h - half, 12) if bottom * h - top * h > 2 * half else []:
            L["y"] = round(float(y - mid), 1)
            vis, worst = visibility(L, mattes, w, h)
            if vis < want[0] or worst < 0.70:
                continue
            hidden = 1 - vis
            depth = 1.0 if hidden >= 1 - want[1] else 0.35 + 0.65 * hidden / (1 - want[1])  # must touch the person to read as "behind"
            score = depth * (0.4 + (b[3] - b[1]) / h * 1.5 + (b[2] - b[0]) / w * 0.4) * (0.6 + 0.4 * worst)
            if best is None or score > best[0]:
                best = (score, {"size": size, "x": w / 2, "y": L["y"], "width": box_w,
                                "visible": round(vis, 3), "worst_word": round(worst, 3)})
    return best[1] if best else None


def person_mask(mattes, w, h, k=0.25):
    """Everywhere the person is at any moment, as a boolean picture at k scale. Specks of the matte are ignored."""
    size = (round(w * k), round(h * k))
    u = np.max([cv2.resize(np.asarray(m, np.float32), size, interpolation=cv2.INTER_AREA) for m in mattes], 0) > 0.2
    n, lab, stats, _ = cv2.connectedComponentsWithStats(u.astype(np.uint8))
    if n < 2:
        return u
    area = stats[1:, cv2.CC_STAT_AREA]
    return np.isin(lab, 1 + np.flatnonzero(area >= 0.03 * area.max()))


def place_clear(text, spec, mattes, w, h, line_height=1.0, stroke=0.0, gap=0.03, top=SAFE["top"], bottom=0.62):
    """Size and position for type on the layer behind the person that the person never touches.

    mattes: every frame of the moment. gap: free space around the type, as a part of the short side.
    Returns {"size", "x", "y", "width"} or None if only small type would fit.
    """
    k, u = 0.25, min(w, h)
    busy = person_mask(mattes, w, h, k)
    total = np.pad(busy.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def taken(a, b, c, d):
        a, c = (int(np.clip(v * k, 0, busy.shape[1])) for v in (a, c + 1 / k))
        b, d = (int(np.clip(v * k, 0, busy.shape[0])) for v in (b, d + 1 / k))
        return total[d, c] - total[b, c] - total[d, a] + total[b, a] > 0
    left, right = SAFE["left"] * w, w * (1 - SAFE["right"])
    def search(sides):
        best = None
        for part in (1.0, 0.8, 0.62, 0.48):
            room = round((right - left) * part, 1)
            for frac in (0.36, 0.31, 0.27, 0.23, 0.19, 0.16, 0.13, 0.10):
                size = fit_size(text, spec, room, h * frac, line_height)
                lay = text_layout({"text": text, "font": spec, "size": size, "width": room, "line_height": line_height})
                a, b, c, d = lay.bounds
                if (d - b) < 0.05 * u or best and size <= best["size"]:
                    continue
                pad = gap * u + stroke * size / 2
                rows = []
                for i in range(len(lay.lines)):
                    v = [(q.x + q.ink.left(), q.y + q.ink.top(), q.x + q.ink.right(), q.y + q.ink.bottom()) for q in lay.units if q.line == i and not q.ink.isEmpty()]
                    if v:
                        rows.append((min(q[0] for q in v), min(q[1] for q in v), max(q[2] for q in v), max(q[3] for q in v)))
                for x in (left - a, right - c) if sides else (w / 2,):
                    ys = np.linspace(top * h - b, bottom * h - d, 24) if bottom * h - d > top * h - b else []
                    free = [y for y in ys if not any(taken(x + p - pad, y + q - pad, x + s + pad, y + t + pad) for p, q, s, t in rows)]
                    if free:  # the lowest free place: closest to the person, so the depth still reads
                        best = {"size": size, "x": round(float(x), 1), "y": round(float(max(free)), 1), "width": room}
                        break
        return best
    middle, side = search(False), search(True)
    return side if side and (not middle or side["size"] > 1.3 * middle["size"]) else middle


def touching(layer_alpha, matte):
    """How much of a drawn layer (0-1) the person covers, as a part of the layer."""
    a = np.asarray(layer_alpha, np.float32)
    m = cv2.resize(np.asarray(matte, np.float32), a.shape[::-1], interpolation=cv2.INTER_AREA)
    return float((a * (m > 0.2)).sum() / max(a.sum(), 1e-6))


def place_front(text, spec, w, h, avoid, line_height=1.0, top=SAFE["top"], bottom=1 - SAFE["bottom"]):
    """Largest spot in front that keeps clear of every box in `avoid` ([left, top, right, bottom] pixels), or None."""
    for frac in (0.15, 0.12, 0.095, 0.075):
        size = min(fit_size(text, spec, round(w * 0.86, 1), h * frac, line_height), round(w * 0.22, 1))
        L = {"text": text, "font": spec, "size": size, "width": round(w * 0.86, 1), "line_height": line_height}
        a, b, c, d = text_layout(L).bounds
        for y in np.linspace(top * h, bottom * h - (d - b), 24):
            box = (w / 2 + a, y, w / 2 + c, y + d - b)
            if all(min(box[2], q[2]) <= max(box[0], q[0]) or min(box[3], q[3]) <= max(box[1], q[1]) for q in avoid):
                return {"size": size, "x": w / 2, "y": round(float(y - b), 1), "width": L["width"]}
    return None
