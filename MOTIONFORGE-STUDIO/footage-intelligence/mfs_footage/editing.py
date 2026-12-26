"""Decide what to keep and how to frame it."""
import numpy as np


def keep_ranges(speech, duration, max_pause=0.45, lead=0.12, tail=0.18):
    """Speech-driven cut list in seconds: drop pauses longer than max_pause, never cut inside a word."""
    marks = sorted([[w["s"], w["e"]] for w in speech["words"]] or [list(r) for r in speech["vad"]])
    if not marks:
        return []
    groups = [marks[0][:]]
    for s, e in marks[1:]:
        if s - groups[-1][1] <= max_pause:
            groups[-1][1] = max(groups[-1][1], e)
        else:
            groups.append([s, e])
    out = []
    for i, (s, e) in enumerate(groups):
        lo = groups[i - 1][1] if i else 0.0
        hi = groups[i + 1][0] if i + 1 < len(groups) else duration
        out.append([max(0.0, s - min(lead, (s - lo) / 2)), min(duration, e + min(tail, (hi - e) / 2))])
    return out


def silent_ranges(scan, duration, fps, target, shot):
    """No speech: pick the liveliest window of each shot until the target length is filled."""
    cuts = [*scan["cuts"], round(duration * fps)]
    motion, step = np.array(scan["motion"] or [0.0]), scan["motion_step"]
    cands = []
    for a, b in zip(cuts, cuts[1:]):
        # Stay clear of the frames next to a cut.
        a, b = a / fps + 0.05, b / fps - 0.05
        n = max(1, int((b - a) // shot))
        for k in range(n):
            s = a + k * shot
            e = min(b, s + shot)
            if e - s < min(0.5, shot * 0.6):
                continue
            m = motion[int(s * fps / step):max(int(e * fps / step), int(s * fps / step) + 1)]
            cands.append((float(np.clip(m, 0, 25).mean()) if len(m) else 0.0, s, e))
    picked, total = [], 0.0
    for _, s, e in sorted(cands, reverse=True):
        if total >= target:
            break
        picked.append([s, e])
        total += e - s
    return sorted(picked)


def smooth_track(points, start, end, step, radius):
    """Resample sparse (frame, value) points on a grid and smooth them with a wide triangular window."""
    grid = np.arange(start, end + step, step)
    f, v = zip(*points)
    x = np.interp(grid, f, v)
    k = np.bartlett(2 * radius + 3)
    x = np.convolve(np.pad(x, radius + 1, mode="edge"), k / k.sum(), mode="valid")
    return grid, x


def framing(faces, a, b, src_w, src_h, out_w, out_h, fps, headroom=0.40):
    """Crop keyframes for source frames [a, b): list of [frame, centre_x, centre_y] and the crop size.

    The crop is the largest window with the output's shape. It follows the face softly and ignores small
    movements, so a talking head does not make the picture swim.
    """
    ratio = out_w / out_h
    cw, ch = (src_h * ratio, src_h) if src_w / src_h > ratio else (src_w, src_w / ratio)
    near = [f for f in faces if a - fps <= f["f"] < b + fps]
    if not near:
        return [[a, src_w / 2, src_h / 2]], [cw, ch]
    xs = [(f["f"], f["box"][0] + f["box"][2] / 2) for f in near]
    ys = [(f["f"], f["box"][1] + f["box"][3] / 2 + (0.5 - headroom) * ch) for f in near]
    step = max(1, fps // 3)
    g, x = smooth_track(xs, a, b, step, 4)
    _, y = smooth_track(ys, a, b, step, 4)
    if np.ptp(x) < 0.06 * cw:
        x[:] = np.median(x)
    y[:] = np.median(y)
    x = np.clip(x, cw / 2, src_w - cw / 2)
    y = np.clip(y, ch / 2, src_h - ch / 2)
    keys = [[int(f), round(float(cx), 1), round(float(cy), 1)] for f, cx, cy in zip(g, x, y)]
    slim = [k for i, k in enumerate(keys) if i in (0, len(keys) - 1) or k[1:] != keys[i - 1][1:] or k[1:] != keys[i + 1][1:]]
    return ([slim[0]] if all(k[1:] == slim[0][1:] for k in slim) else slim), [cw, ch]
