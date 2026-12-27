"""Cut a drawing or a product out of a plain green ground, with its soft shadow left behind."""
import cv2
import numpy as np

from mfs_core.errors import StudioError


def _biggest(m):
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        raise StudioError("Nothing stands out from the ground in this picture")
    return (l == 1 + st[1:, 4].argmax()).astype(np.uint8)


def cutout(im, several=False):
    """BGR picture on green -> BGRA, cropped. several: many small things, thin or see-through, instead of one solid figure.

    The key is how green a pixel is, whatever its brightness; a shadow on the ground is as green as the ground.
    """
    up = 2 if im.shape[0] < 2000 else 1
    if up > 1:
        im = cv2.resize(im, None, fx=up, fy=up, interpolation=cv2.INTER_LANCZOS4)
    scale = im.shape[0] / 1344
    x = im.astype(np.float32) / 255
    b, g, r = cv2.split(x)
    k = cv2.bilateralFilter((g - np.maximum(r, b)) / np.maximum(g, 0.08), 7, 0.08, 2.5)
    h, w = k.shape
    bg = float(np.median(np.concatenate([k[:h // 8].ravel(), k[-h // 10:].ravel(), k[:, :w // 25].ravel()])))
    if bg < 0.07:
        raise StudioError("The ground of this picture is not green: ask for a plain green one, or use a picture with a transparent background")
    a = 1 - np.clip((k - 0.12 * bg) / (0.62 * bg), 0, 1)
    m = (a > 0.5).astype(np.uint8)
    if several:
        n, l, st, _ = cv2.connectedComponentsWithStats(m)
        good = np.isin(l, [i for i in range(1, n) if st[i, 4] > 60 * up * up]).astype(np.uint8)
        a = np.where(cv2.dilate(good, np.ones((5, 5))) > 0, a, 0).astype(np.float32)
        a = np.clip((cv2.GaussianBlur(a, (0, 0), 0.6 * up) - 0.12) / 0.80, 0, 1)
    else:
        m = _biggest(m)
        n, l, st, _ = cv2.connectedComponentsWithStats(1 - m)
        for i in range(1, n):  # holes that are truly ground stay open
            if st[i, 4] < 0.0006 * h * w or np.median(k[l == i]) < 0.6 * bg:
                m[l == i] = 1
        # settle the outline in a narrow band, then make it as smooth as a drawing is: the colour of a JPEG is coarse
        e = int(7 * up / 2) * 2 + 1
        K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (e, e))
        tri = np.where(cv2.erode(m, K) > 0, 1, np.where(cv2.dilate(m, K) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
        f = np.dstack([k / bg * 170 + 40, cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) * 255, (r - b) * 400 + 100]).clip(0, 255).astype(np.uint8)
        cv2.grabCut(f, tri, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
        m = _biggest(((tri == 1) | (tri == 3)).astype(np.uint8)).astype(np.float32)
        s = max(3.6 * scale, 1.9)  # less would leave the inside of a small picture see-through
        a = np.clip((cv2.GaussianBlur(m, (0, 0), s) - 0.5) * s * 1.56 - 0.45, 0, 1)  # an edge of a pixel or two, just inside
        a *= 1 - np.clip((cv2.GaussianBlur(k, (0, 0), 0.7 * up) / bg - 0.62) / 0.2, 0, 1)  # ground between fingers and spokes
        a = cv2.GaussianBlur(a, (0, 0), 0.5 * up)
    away = (1 - m).astype(np.float32)
    ground = cv2.GaussianBlur(x * away[..., None], (0, 0), 25) / np.maximum(cv2.GaussianBlur(away, (0, 0), 25), 1e-3)[..., None]
    c = np.clip((x - (1 - a[..., None]) * ground) / np.maximum(a, 0.25)[..., None], 0, 1)
    c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + (0.02 if several else 0))
    if not several:  # the rim takes its colour from just inside, so that no green light stays on it
        far = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        inside = (far > 4.5 * up).astype(np.float32)
        near = cv2.GaussianBlur(inside, (0, 0), 3.0 * up)
        mix = np.where(near > 2e-3, np.clip((4.5 * up - far) / (3 * up), 0, 1), 0)[..., None]
        c = c * (1 - mix) + mix * cv2.GaussianBlur(c * inside[..., None], (0, 0), 3.0 * up) / np.maximum(near, 1e-4)[..., None]
    out = (np.dstack([c, a]) * 255).round().clip(0, 255).astype(np.uint8)
    ys, xs = np.where(out[..., 3] > 10)
    return out[max(0, ys.min() - 6):ys.max() + 7, max(0, xs.min() - 6):xs.max() + 7]
