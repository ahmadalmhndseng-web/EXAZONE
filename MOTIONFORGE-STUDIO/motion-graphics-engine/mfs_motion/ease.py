"""Easing curves and keyframes. Every curve maps 0..1 to a value that starts at 0 and ends at 1."""
import math


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def linear(t): return t
def in_cubic(t): return t ** 3
def out_cubic(t): return 1 - (1 - t) ** 3
def in_out_cubic(t): return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
def out_expo(t): return 1.0 if t >= 1 else (1 - 2 ** (-10 * t)) / (1 - 2 ** -10)
def out_quint(t): return 1 - (1 - t) ** 5


def out_back(t, s=1.9):
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def out_elastic(t):
    if t <= 0 or t >= 1:
        return clamp(t)
    return 2 ** (-9 * t) * math.sin((t * 9 - 0.75) * 2 * math.pi / 3) + 1


def glide(t): return in_out_cubic(max(t, 0) ** 0.62)  # a heavy camera: starts softly, is fast early, and comes to rest for a long time
def hold(t): return 0.0 if t < 1 else 1.0


CURVES = {f.__name__: f for f in (linear, in_cubic, out_cubic, in_out_cubic, out_expo, out_quint, out_back, out_elastic, glide, hold)}


def progress(t, start, length, curve="out_cubic"):
    """Eased 0..1 progress of an event that starts at `start` and lasts `length` seconds."""
    x = 1.0 if length <= 0 and t >= start else clamp((t - start) / length) if length > 0 else 0.0
    return CURVES[curve](x)


def value(layer, prop, t, default=0.0):
    """Layer property at layer-local time t, honouring keyframes [[time, value, curve], ...].

    A keyframe's curve describes the move that arrives at it.
    """
    keys = (layer.get("keyframes") or {}).get(prop)
    if not keys:
        return layer.get(prop, default)
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            k = CURVES[b[2] if len(b) > 2 else "in_out_cubic"]((t - a[0]) / (b[0] - a[0]))
            return a[1] + (b[1] - a[1]) * k
    return keys[-1][1]
