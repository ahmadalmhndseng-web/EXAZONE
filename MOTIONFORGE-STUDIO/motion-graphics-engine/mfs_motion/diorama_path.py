"""The smooth way of a camera through its keys. Read by the studio and, inside Blender, by diorama_shoot."""
import math

import numpy as np


def slopes(T, V):
    """The slope at every key of a smooth way that never swings past a key (Fritsch and Carlson); it depends on the neighbours only."""
    h, d = np.diff(T), np.diff(V, axis=0) / np.diff(T)[:, None]
    m = np.zeros_like(V)
    for k in range(1, len(T) - 1):
        a, b = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
        same = d[k - 1] * d[k] > 0
        m[k][same] = (a + b) / (a / d[k - 1][same] + b / d[k][same])
    return m


def along(T, V, M, t):
    k = int(np.clip(np.searchsorted(T, t, "right") - 1, 0, len(T) - 2))
    h = T[k + 1] - T[k]
    s = min(1., max(0., (t - T[k]) / h))
    return (2 * s ** 3 - 3 * s * s + 1) * V[k] + (s ** 3 - 2 * s * s + s) * h * M[k] + (3 * s * s - 2 * s ** 3) * V[k + 1] + (s ** 3 - s * s) * h * M[k + 1]


def way(keys, sets):
    """(times, values, slopes): the eye, what it looks at, the logarithm of the size of the set, roll and lens, all in the world of the first set."""
    T, V = [], []
    for k in keys:
        at, n = np.array(sets[k["set"]]["at"], float), sets[k["set"]]["size"]
        T.append(k["t"]); V.append([*(at + np.array(k["eye"]) * n), *(at + np.array(k["look"]) * n), math.log(n), k.get("roll", 0.), k.get("lens", 40.)])
    T, V = np.array(T), np.array(V)
    return T, V, slopes(T, V)
