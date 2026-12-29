"""Arabic and Latin words as outlines for the miniature sets of style 24: every part of a word that stands by itself is one piece, so that it can rise by itself."""
import functools

import cv2
import numpy as np

from . import journey as Y

FINE = 4
rtl = Y.rtl


@functools.lru_cache(maxsize=256)
def pieces(text, font):
    """{"box": (left, foot, right, top), "pieces": [{"at": (middle, foot), "lines": [[(x, y), ...], ...]}]} in the order the word is read; a letter is 1 high, its line is y = 0."""
    a, base, mid, _ = Y.ink(text, font)
    a = cv2.GaussianBlur(cv2.resize(np.asarray(a, np.float32), None, fx=FINE, fy=FINE, interpolation=cv2.INTER_CUBIC), (0, 0), 2.5)
    em = Y.EM * FINE
    full = (a > a.max() * .5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(full)
    parts = [i for i in range(1, n) if st[i, 4] > em * em * 2e-4]
    big = [i for i in parts if st[i, 4] > em * em * .035 or st[i, 3] > em * .38] or parts
    own = {i: [i] for i in big}
    for i in parts:  # dots and signs go with the letter they stand over
        if i not in own:
            x = st[i, 0] + st[i, 2] / 2
            own[min(big, key=lambda j: max(0, st[j, 0] - x, x - st[j, 0] - st[j, 2]) + .05 * abs(st[j, 0] + st[j, 2] / 2 - x))].append(i)
    out = []
    for ids in own.values():
        lines = []
        for c in cv2.findContours(np.isin(lab, ids).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
            c = c[:, 0].astype(float)
            if len(c) < 40:
                continue
            g = np.exp(-.5 * (np.arange(-9, 10) / 3.5) ** 2); g /= g.sum()
            c = np.stack([np.convolve(np.r_[c[-9:, i], c[:, i], c[:9, i]], g, "valid") for i in (0, 1)], 1)
            q = np.stack([(c[:, 0] - mid * FINE) / em, (base * FINE - c[:, 1]) / em], 1)
            q = cv2.approxPolyDP((q * 4096).astype(np.float32)[:, None], 1.6, True)[:, 0] / 4096
            lines.append(np.round(q, 4).tolist())
        if lines:
            p = np.concatenate([np.array(l) for l in lines])
            out.append({"at": [round(float((p[:, 0].min() + p[:, 0].max()) / 2), 4), round(float(p[:, 1].min()), 4)], "lines": lines, "_x": float(p[:, 0].max() if Y.rtl(text) else -p[:, 0].min())})
    out.sort(key=lambda q: -q.pop("_x"))
    p = np.concatenate([np.array(l) for q in out for l in q["lines"]])
    return {"box": [round(float(v), 4) for v in (*p.min(0), *p.max(0))], "pieces": out}
