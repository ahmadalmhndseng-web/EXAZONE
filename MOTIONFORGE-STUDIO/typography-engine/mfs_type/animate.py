"""Kinetic type: how each unit looks at a moment of its entrance or exit."""
import math

from mfs_motion import ease


def _s(**kw):
    return {"dx": 0.0, "dy": 0.0, "sx": 1.0, "sy": 1.0, "rot": 0.0, "alpha": 1.0, "blur": 0.0, "clip": False, "wipe": 1.0, "smear": 0.0, **kw}


# Each takes linear progress p (0..1), the type size and the unit's index. p=1 is always the resting pose.
def fade(p, z, i): return _s(alpha=ease.out_cubic(p))
def rise(p, z, i): return _s(dy=(1 - ease.out_quint(p)) * 0.6 * z, alpha=ease.clamp(p * 2.5))
def drop(p, z, i): return _s(dy=-(1 - ease.out_back(p)) * 0.9 * z, alpha=ease.clamp(p * 3))
def pop(p, z, i):
    k = ease.out_back(p, 2.6)
    return _s(sx=k, sy=k, alpha=ease.clamp(p * 5))
def slam(p, z, i):
    k = 1 + 1.6 * (1 - ease.out_expo(p))
    return _s(sx=k, sy=k, alpha=ease.clamp(p * 4), blur=(1 - ease.out_expo(p)) * 0.12 * z)
def grow(p, z, i):  # like slam and pop, but never larger than the resting word
    k = 0.72 + 0.28 * ease.out_expo(p)
    return _s(sx=k, sy=k, alpha=ease.clamp(p * 4))
def slide_right(p, z, i): return _s(dx=-(1 - ease.out_expo(p)) * 2.2 * z, alpha=ease.clamp(p * 3))
def slide_left(p, z, i): return _s(dx=(1 - ease.out_expo(p)) * 2.2 * z, alpha=ease.clamp(p * 3))
def mask_up(p, z, i): return _s(dy=(1 - ease.out_quint(p)) * 1.25 * z, clip=True, alpha=0.0 if p <= 0 else 1.0)
def mask_down(p, z, i): return _s(dy=-(1 - ease.out_quint(p)) * 1.25 * z, clip=True, alpha=0.0 if p <= 0 else 1.0)
def type_on(p, z, i): return _s(alpha=1.0 if p > 0 else 0.0)
def blur_in(p, z, i):
    e = ease.out_cubic(p)
    return _s(blur=(1 - e) * 0.35 * z, alpha=e, sx=1.12 - 0.12 * e, sy=1.12 - 0.12 * e)
def stretch(p, z, i): return _s(sy=0.05 + 0.95 * ease.out_elastic(p) if p < 1 else 1.0, alpha=ease.clamp(p * 6))
def flip(p, z, i): return _s(sx=math.cos((1 - ease.out_cubic(p)) * math.pi / 2), alpha=ease.clamp(p * 4))
def swing(p, z, i): return _s(rot=(1 - ease.out_elastic(p)) * (14 if i % 2 else -14) if p < 1 else 0.0, dy=(1 - ease.out_cubic(p)) * 0.4 * z, alpha=ease.clamp(p * 4))
def wipe(p, z, i):  # drops a little while it is uncovered in reading direction and comes into focus
    e = ease.out_cubic(p)
    return _s(dy=-(1 - e) * 0.24 * z, blur=(1 - e) * 0.16 * z, wipe=e, alpha=ease.clamp(p * 4))
def whip(p, z, i):  # thrown sideways with motion blur
    e = ease.out_cubic(p)
    return _s(dx=(1 - e) * 2.4 * z, smear=(1 - e) * 0.5 * z, alpha=ease.clamp(p * 2.2))
def none(p, z, i): return _s(alpha=1.0 if p > 0 else 0.0)


ANIMATIONS = {f.__name__: f for f in (none, fade, rise, drop, pop, slam, grow, slide_right, slide_left, mask_up, mask_down,
                                      type_on, blur_in, stretch, flip, swing, wipe, whip)}
DURATION = {"none": 0.001, "type_on": 0.001, "slam": 0.28, "grow": 0.3, "pop": 0.36, "stretch": 0.7, "swing": 0.8, "mask_up": 0.55,
            "mask_down": 0.55, "blur_in": 0.6, "fade": 0.4, "wipe": 0.27, "whip": 0.22}


# What to use instead when a word may not leave its resting place, not even while it arrives.
CONTAINED = {"slam": "grow", "pop": "grow", "drop": "mask_down", "rise": "mask_up", "slide_right": "mask_up", "slide_left": "mask_up",
             "blur_in": "fade", "stretch": "grow", "swing": "grow", "wipe": "mask_down", "whip": "fade"}


def state(layer, i, count, t, length, size):
    """Pose of unit i at layer time t. Entrances and exits use the same poses; exits play them backwards."""
    a_in, a_out = layer.get("anim_in", "fade"), layer.get("anim_out", "fade")
    stag = layer.get("stagger", 0.06)
    d_in = layer.get("in_time", DURATION.get(a_in, 0.45))
    d_out = min(layer.get("out_time", DURATION.get(a_out, 0.45) * 0.6), length / 3)
    # Everything must have landed by 60% of the layer's life, however many units there are.
    room = max(0.0, 0.6 * length - d_in)
    stag = min(stag, room / max(1, count - 1))
    p = (t - i * stag) / d_in if d_in > 0 else 1.0
    if p < 1:
        return ANIMATIONS[a_in](ease.clamp(p), size, i)
    q = (length - t) / d_out if d_out > 0 else 1.0
    if q < 1:
        return ANIMATIONS[a_out](ease.clamp(q), size, i)
    return _s()


def landed_at(layer, count, length):
    d_in = layer.get("in_time", DURATION.get(layer.get("anim_in", "fade"), 0.45))
    room = max(0.0, 0.6 * length - d_in)
    return d_in + min(layer.get("stagger", 0.06), room / max(1, count - 1)) * (count - 1)
