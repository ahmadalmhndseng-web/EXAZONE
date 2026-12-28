"""The empty room behind the speaker, and what it tells about the edge of a matte.

When the camera stands still, a person who moves a little shows, over a whole recording, nearly everything that is behind them. With that
picture of the empty room the edge can be checked: a pixel that looks exactly like the room is the room, however much its colour is like
hair.
"""
import warnings

import cv2
import numpy as np

SAMPLES = 110  # frames that are looked at for the room
STILL = 7.0  # grey levels by which the background of a camera on a stand may vary


def _ellipse(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def empty(frames, mattes):
    """(picture of the empty room, how sure it is per pixel 0..1), or None when the camera moves or too little is seen.

    frames: RGB uint8, mattes: uint8 of the same size, both from all over the recording."""
    r = max(3, frames[0].shape[0] // 270)
    free = np.stack([cv2.dilate(m, _ellipse(r)) < 8 for m in mattes])
    n = free.sum(0)
    if len(frames) < 12 or (n >= 4).mean() < 0.5:
        return None
    pic, spread = np.zeros(frames[0].shape, np.float32), np.zeros(n.shape, np.float32)
    for y in range(0, len(n), 64):  # in bands, to stay small in memory
        x = np.stack([f[y:y + 64] for f in frames]).astype(np.float32)
        x[~free[:, y:y + 64]] = np.nan
        with warnings.catch_warnings():  # a pixel that is never free has no median
            warnings.simplefilter("ignore", RuntimeWarning)
            m = np.nanmedian(x, 0)
            spread[y:y + 64] = np.nanmedian(np.abs(x - m).mean(-1), 0)
        pic[y:y + 64] = np.nan_to_num(m)
    if float(np.median(spread[n >= 4])) > STILL:
        return None
    return pic, np.clip((n - 2) / 4, 0, 1).astype(np.float32) * np.clip(3 - np.nan_to_num(spread, nan=99) / STILL, 0, 1)


def clean(rgb, matte, room, height=None):
    """The matte with its edge checked against the empty room. uint8 in, uint8 out. height: of the whole frame, when this is a part of it.

    It only takes away, and only what is certain: a half-transparent rim that looks exactly like the room. Before something as dark as hair
    the model decides, as there both look alike."""
    pic, sure = room
    a, k = matte.astype(np.float32) / 255, (height or rgb.shape[0]) / 1080
    img, back = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 0.8 * k), cv2.GaussianBlur(pic, (0, 0), 0.8 * k)
    off = np.min([np.sqrt(((img - np.roll(back, s, (0, 1))) ** 2).sum(-1)) for s in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))], 0)  # a camera on a stand trembles too
    same = (1 - np.clip((cv2.GaussianBlur(off, (0, 0), k) - 9) / 9, 0, 1)) * sure
    light = np.clip((cv2.erode(back.max(-1), _ellipse(max(1, round(k)))) - 80) / 40, 0, 1)
    most = 0.45 + 0.45 * light  # how sure the model may be and still be overruled
    out = a * (1 - same * np.clip((most - a) / 0.12, 0, 1))
    return (np.clip((out - 0.30) / 0.55, 0, 1) * 255 + 0.5).astype(np.uint8)


def tidy(mattes, height):
    """Mattes of frames that follow each other, without what is there for one frame only and without thin scraps along the outline."""
    k = height / 1080
    r = lambda v: max(1, round(v * k))
    out = []
    for i, m in enumerate(mattes):
        a = np.median(np.stack([mattes[max(0, i - 1)], m, mattes[min(len(mattes) - 1, i + 1)]]), 0).astype(np.uint8)
        solid = (cv2.GaussianBlur(a, (0, 0), 0.8 * k) > 118).astype(np.uint8)
        body = cv2.morphologyEx(solid, cv2.MORPH_OPEN, _ellipse(r(5)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(body)
        if n > 2:  # loose pieces go, unless they are as large as a hand
            keep = np.array([False] + [q[cv2.CC_STAT_AREA] > 0.006 * height ** 2 * 0.25 or q[cv2.CC_STAT_AREA] == st[1:, cv2.CC_STAT_AREA].max() for q in st[1:]])
            body = keep[lab].astype(np.uint8)
        near = cv2.GaussianBlur(cv2.dilate(body, _ellipse(r(3))).astype(np.float32), (0, 0), 0.8 * k)
        out.append((a * np.clip(near * 1.2, 0, 1)).astype(np.uint8))
    return out
