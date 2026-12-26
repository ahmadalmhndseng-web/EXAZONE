from copy import deepcopy

from . import jsonio, paths


def merge(base, extra):
    out = deepcopy(base)
    for k, v in (extra or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else deepcopy(v)
    return out


def load(overrides=None):
    return merge(jsonio.load(paths.CONFIG), overrides)
