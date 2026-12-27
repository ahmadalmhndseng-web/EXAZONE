"""Matte refinement and hand-drawn roto shapes."""
import cv2
import numpy as np

DEFAULTS = {"smooth": 0.0, "black": 0.04, "white": 0.96, "choke": 0.0, "feather": 0.0, "stabilize": 0.5, "fill_holes": True, "min_area": 0.0008}

# For type right behind the head: half-transparent rims, which show the old background over the type, become clean edges.
CLEAN_EDGE = {"smooth": 0.9, "black": 0.36, "white": 0.82}


class Refiner:
    """Clean one shot's mattes in frame order. reset() at every cut."""

    def __init__(self, **settings):
        unknown = set(settings) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"Unknown matte settings: {sorted(unknown)}")
        self.s = {**DEFAULTS, **settings}
        self.reset()

    def reset(self):
        self.prev = None

    def __call__(self, alpha):
        """uint8 or float matte -> float32 0..1"""
        s = self.s
        a = alpha.astype(np.float32) / (255 if alpha.dtype == np.uint8 else 1)
        if s["smooth"]:  # before the levels: rounds the ragged edge that compressed footage gives, without softening it
            a = cv2.GaussianBlur(a, (0, 0), s["smooth"])
        a = np.clip((a - s["black"]) / (s["white"] - s["black"]), 0, 1)
        a = self._islands(a)
        if s["choke"]:
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(np.ceil(abs(s["choke"]))) + 1,) * 2)
            a = cv2.erode(a, k) if s["choke"] > 0 else cv2.dilate(a, k)
        if s["feather"]:
            a = cv2.GaussianBlur(a, (0, 0), s["feather"])
        if s["stabilize"] and self.prev is not None:
            # Damp small frame-to-frame flicker; let real movement through.
            d = np.abs(a - self.prev)
            hold = s["stabilize"] * np.clip(1 - d / 0.25, 0, 1)
            a = a * (1 - hold) + self.prev * hold
        self.prev = a
        return a

    def _islands(self, a):
        s, total = self.s, a.size
        solid = (a > 0.5).astype(np.uint8)
        limit = s["min_area"] * total
        if limit:
            n, lab, st, _ = cv2.connectedComponentsWithStats(solid)
            for i in range(1, n):
                if st[i, cv2.CC_STAT_AREA] < limit:
                    x, y, w, h = st[i, :4]
                    p = 4
                    sl = np.s_[max(0, y - p):y + h + p, max(0, x - p):x + w + p]
                    grown = cv2.dilate((lab[sl] == i).astype(np.uint8), np.ones((9, 9), np.uint8))
                    other = (lab[sl] > 0) & (lab[sl] != i)
                    a[sl] = np.where((grown > 0) & ~other, 0, a[sl])
        if s["fill_holes"]:
            n, lab, st, _ = cv2.connectedComponentsWithStats(1 - solid, connectivity=4)
            H, W = a.shape
            for i in range(1, n):
                x, y, w, h, area = st[i]
                # Only small enclosed holes. A gap between arm and body is large and real.
                if area < limit and x > 0 and y > 0 and x + w < W and y + h < H:
                    a[lab == i] = 1
        return a


def still_background(pairs, least=4):
    """What is behind the person in a shot from a fixed camera, seen at the moments when they do not cover it.

    pairs: [(rgb uint8, matte float)] over the whole shot, both at the footage's size. Returns (picture uint8, known bool), or None if the camera moved.
    """
    pics = np.stack([p for p, _ in pairs])
    free = np.stack([cv2.dilate((a > 0.04).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0 for _, a in pairs])
    known = free.sum(0) >= least
    if known.mean() < 0.05:
        return None
    out = np.zeros(pics.shape[1:], np.uint8)
    for y in range(0, len(out), 64):  # in strips, to keep the memory small
        rows = np.ma.masked_array(pics[:, y:y + 64], np.repeat(~free[:, y:y + 64, :, None], 3, 3))
        out[y:y + 64] = np.ma.median(rows, 0).filled(0)
    off = [np.abs(p.astype(np.int16) - out).max(-1)[f & known].mean() for p, f in zip(pics, free) if (f & known).any()]
    return (out, known) if np.median(off) < 7 else None


def clean_rim(rgb, alpha, still, reach=0.045, limit=(26, 64)):
    """Give the rim of the person the colour of what lies next to it further in, where the rim still shows the known background.

    A red book beside the hair is easily cut out with the hair. Cutting it away would leave bites in the outline, so
    the outline stays and only the foreign colour goes. rgb uint8 and alpha of the same size -> rgb uint8.
    """
    pic, known = still
    see = (alpha < 0.02) & known
    if see.sum() < 500:
        return rgb
    h, w = alpha.shape
    solid = (alpha > 0.03).astype(np.uint8)
    inside = cv2.distanceTransform(solid, cv2.DIST_L2, 3)
    soft, then = cv2.GaussianBlur(rgb, (0, 0), 1.2), cv2.GaussianBlur(pic, (0, 0), 1.2)
    gain = np.array(cv2.mean(soft, see.astype(np.uint8))[:3]) / np.maximum(cv2.mean(then, see.astype(np.uint8))[:3], 1)
    then = np.clip(then * gain.astype(np.float32), 0, 255).astype(np.uint8)  # a phone changes its exposure while it films
    # the best fit within a pixel, because a compressed picture never sits still exactly
    d = np.full((h, w), 255, np.uint8)
    for s in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)):
        c = cv2.absdiff(soft, np.roll(then, s, (0, 1)))
        d = cv2.min(d, cv2.max(cv2.max(c[..., 0], c[..., 1]), c[..., 2]))
    like = np.clip((limit[1] - d.astype(np.float32)) / (limit[1] - limit[0]), 0, 1) * known * solid * np.clip((reach * w - inside) / (0.3 * reach * w), 0, 1)
    like = cv2.GaussianBlur(like.astype(np.float32), (0, 0), 1.5) * solid
    # colour from deeper inside, spread outwards; it is smooth, so it is made small
    q, small = 0.25, (max(1, w // 4), max(1, h // 4))
    core = cv2.resize(((inside > reach * w) & (inside < 3.5 * reach * w)).astype(np.float32), small, interpolation=cv2.INTER_AREA)
    tiny = cv2.resize(rgb, small, interpolation=cv2.INTER_AREA).astype(np.float32)
    n = cv2.GaussianBlur(core, (0, 0), 0.6 * reach * w * q)
    near = cv2.GaussianBlur(tiny * core[..., None], (0, 0), 0.6 * reach * w * q) / np.maximum(n, 1e-4)[..., None]
    near, n = cv2.resize(near, (w, h)), cv2.resize(n, (w, h))
    k = like * np.clip(n / 0.02, 0, 1)
    at = k > 0.004
    luma, now, near = np.array([0.299, 0.587, 0.114], np.float32), rgb[at].astype(np.float32), near[at]
    a, b, k, out = now @ luma, near @ luma, k[at][:, None], rgb.copy()
    fill = near * ((0.45 * b + 0.55 * np.minimum(a, 1.6 * b)) / np.maximum(b, 1))[:, None]
    out[at] = np.clip(now * (1 - k) + fill * k, 0, 255)
    return out


def _at(keys, f):
    """Interpolate keyframed point lists [[frame, [[x, y], ...]], ...]"""
    if f <= keys[0][0]:
        return np.array(keys[0][1], np.float32)
    for (f0, p0), (f1, p1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            return (1 - t) * np.array(p0, np.float32) + t * np.array(p1, np.float32)
    return np.array(keys[-1][1], np.float32)


def _curve(p, n=16):
    """Closed Catmull-Rom spline through the points."""
    a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0)
    t = np.linspace(0, 1, n, endpoint=False)[None, :, None]
    a, b, c, d = (v[:, None] for v in (a, b, c, d))
    q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
    return q.reshape(-1, 2)


def draw_shape(shape, frame, width, height):
    """Rasterise a roto shape at a source frame -> float32 0..1.

    shape: {"mode": "add"|"subtract"|"intersect", "smooth": bool, "feather": px,
            "keys": [[frame, [[x, y], ...]], ...]} with points in 0..1 of the frame.
    """
    counts = {len(k[1]) for k in shape["keys"]}
    if len(counts) != 1 or min(counts) < 3:
        raise ValueError("Every keyframe of a roto shape needs the same number of points, at least 3")
    p = _at(shape["keys"], frame) * [width, height]
    if shape.get("smooth", True):
        p = _curve(p)
    m = np.zeros((height, width), np.uint8)
    cv2.fillPoly(m, [np.rint(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), shape["feather"]) if shape.get("feather") else m


def apply_shapes(alpha, shapes, frame):
    h, w = alpha.shape
    for sh in shapes or []:
        m = draw_shape(sh, frame, w, h)
        mode = sh.get("mode", "add")
        if mode == "add":
            alpha = np.maximum(alpha, m)
        elif mode == "subtract":
            alpha = alpha * (1 - m)
        elif mode == "intersect":
            alpha = alpha * m
        else:
            raise ValueError(f"Unknown roto mode '{mode}'")
    return alpha


def clean_background(rgb, alpha, radius):
    """Estimate what is behind the person, by spreading background colour inwards across the matte edge.

    rgb float32 0..1. Used to remove the old background's colour from hair and soft edges.
    """
    small = 4
    h, w = alpha.shape
    size = (max(1, w // small), max(1, h // small))
    # Weight before shrinking, and trust only near-pure background, or the person's colour leaks in.
    full = np.clip(1 - alpha / 0.05, 0, 1)
    wt = cv2.resize(full, size, interpolation=cv2.INTER_AREA)
    c = cv2.resize(rgb * full[..., None], size, interpolation=cv2.INTER_AREA)
    out, seen = np.zeros_like(c), np.zeros_like(wt)
    s = max(1.0, radius / small)
    while True:  # widen until every pixel has a value
        n, d = cv2.GaussianBlur(c, (0, 0), s), cv2.GaussianBlur(wt, (0, 0), s)
        ok = np.clip(d / 0.02, 0, 1) * (1 - seen)
        out += (n / np.maximum(d, 1e-6)[..., None]) * ok[..., None]
        seen += ok
        if seen.min() > 0.999 or s > max(size):
            break
        s *= 3
    out /= np.maximum(seen, 1e-6)[..., None]
    b = cv2.resize(out, (w, h), interpolation=cv2.INTER_LINEAR)
    # Where the plate is pure background, use it directly.
    keep = np.clip(1 - alpha / 0.03, 0, 1)[..., None]
    return rgb * keep + b * (1 - keep)


def cut_out(rgb, alpha, background):
    """Foreground colour with the old background removed from soft edges."""
    a = alpha[..., None]
    f = (rgb - (1 - a) * background) / np.maximum(a, 0.05)
    return np.where(a > 0.995, rgb, np.clip(f, 0, 1))


def matte_report(alphas):
    """Quality numbers for a run of mattes (iterable of 0..1 arrays)."""
    cover, flick, soft, prev, prev2 = [], [], [], None, None
    for a in alphas:
        a = cv2.resize(np.asarray(a, np.float32), (320, max(2, round(320 * a.shape[0] / a.shape[1]))), interpolation=cv2.INTER_AREA)
        cover.append(float(a.mean()))
        soft.append(float(((a > 0.1) & (a < 0.9)).mean() / max(a.mean(), 1e-3)))
        if prev2 is not None:
            # Movement goes one way; flicker goes out and back. Only the second is counted.
            back = np.minimum(np.abs(prev - prev2), np.abs(a - prev)) * (np.sign(prev - prev2) == -np.sign(a - prev))
            flick.append(float(back.sum() / max(a.sum(), 1.0)))
        prev2, prev = prev, a
    return {"coverage": round(float(np.mean(cover)), 4) if cover else 0.0,
            "coverage_min": round(min(cover), 4) if cover else 0.0,
            "flicker": round(float(np.mean(flick)), 4) if flick else 0.0,
            "soft_edge": round(float(np.mean(soft)), 4) if soft else 0.0}
