"""Take a reference video apart, frame by frame, so its rhythm and moves can be understood (never its footage or music).

Measures what can be measured and lays out every single frame, numbered, for a person or Claude to look at:
  frames-NN.jpg   every frame, in order         sound-NN.png   spectrogram with the words
  study.json      all measurements              study.md       the same, readable
"""
import re
import subprocess

import cv2
import numpy as np

from mfs_audio import beats
from mfs_footage import visual

from . import jsonio
from .errors import StudioError
from .media import probe, read_audio

LIMIT = 180  # seconds
WORK, THUMB, COLS, ROWS = 320, 240, 8, 5
SIFT = cv2.SIFT_create(1200)


def _affine(a, b):
    """Movement of the picture from grey frame a to the next one, b: (zoom, degrees, dx, dy, share of points that agree)."""
    p = cv2.goodFeaturesToTrack(a, 400, 0.01, 6)
    if p is None or len(p) < 12:
        return None
    q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(21, 21), maxLevel=4)
    ok = ok.ravel() == 1
    if ok.sum() < 12:
        return None
    m, inl = cv2.estimateAffinePartial2D(p[ok], q[ok], ransacReprojThreshold=1.0)
    if m is None:
        return None
    h, w = a.shape
    z = float(np.hypot(m[0, 0], m[1, 0]))
    c = m @ np.array([w / 2, h / 2, 1.0])
    return z, float(np.degrees(np.arctan2(m[1, 0], m[0, 0]))), float((c[0] - w / 2) / w), float((c[1] - h / 2) / h), float(inl.sum() / len(p)), m


def _same_scene(a, b):
    """Do two frames show the same place? Survives zooms, moved graphics and changed light."""
    (ka, da), (kb, db) = (SIFT.detectAndCompute(x, None) for x in (a, b))
    if da is None or db is None or len(ka) < 12 or len(kb) < 12:
        return False
    m = [x[0] for x in cv2.BFMatcher().knnMatch(da, db, k=2) if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    if len(m) < 8:
        return False
    M, inl = cv2.estimateAffinePartial2D(np.float32([ka[x.queryIdx].pt for x in m]), np.float32([kb[x.trainIdx].pt for x in m]), ransacReprojThreshold=3)
    return M is not None and int(inl.sum()) >= 8 and 0.3 < np.hypot(M[0, 0], M[1, 0]) < 3


def find_shots(gray, cuts, trust, white, fps):
    """(first frames of the shots, runs where the picture breaks up but the place stays the same).

    Hard cuts are seen directly. Where a blur, flash or push hides the change, the frames before and after it are compared.
    """
    n, near = len(gray), max(3, round(0.17 * fps))
    cuts = {c for c in cuts if trust[c] < 0.5}  # when the background holds still, something only appeared on top of it
    shots, runs, same = set(cuts), [], []
    for i in range(1, n):
        if trust[i] < 0.35 and all(abs(i - c) > near for c in cuts):
            if runs and i - runs[-1][-1] <= near:
                runs[-1].append(i)
            else:
                runs.append([i])
    for r in runs:
        worst = min(r, key=lambda i: trust[i])
        if _same_scene(gray[max(0, r[0] - near)], gray[min(n - 1, r[-1] + near)]):
            same.append((worst, r[0], r[-1]))
        else:
            shots.add(worst)
    out = []
    for s in sorted(shots - {0}):  # a flash or a whip can fire more than once: two shots need a steady picture between them
        steady = [trust[i] > 0.5 and white[i] < 45 for i in range(out[-1][-1] + 1, s)] if out else [True] * 4
        if len(steady) > 0.3 * fps or any(all(steady[i:i + 4]) for i in range(len(steady) - 3)):
            out.append([s])
        else:
            out[-1].append(s)
    return [0, *(g[0] if len(g) == 1 else (g[0] + g[-1]) // 2 for g in out)], same


def transition(i, light, white, sharp, smear, fps):
    """How the picture gets from one shot to the next, judged from the frames around the change."""
    k = max(2, round(0.2 * fps))
    r = slice(max(0, i - k), min(len(light), i + k + 1))
    base = np.median(sharp[max(0, i - 3 * k):i + 3 * k])
    soft = [j for j in range(r.start, r.stop) if sharp[j] < 0.3 * base]
    kinds = []
    around = lambda v: (np.median(v[max(0, i - 4 * k):max(1, i - k)]), np.median(v[i + k:i + 4 * k]) if i + k < len(v) else v[-1])
    if white[r].max() > 15 + max(around(white)):  # brighter than both shots: a cut to a white page is not a flash
        kinds.append("burn to white")
    if light[r].min() < 12 < min(around(light)):
        kinds.append("dip to black")
    if len(soft) >= 2:
        s = np.median(smear[soft])
        if s < 0.5 or s > 2:
            kinds.append("sideways whip" if s < 0.5 else "vertical push")
        elif not kinds:  # a flash softens the picture anyway
            kinds.append("blur")
    return {"frame": i, "kind": " + ".join(kinds) or "hard cut", "soft_frames": [soft[0], soft[-1]] if len(soft) >= 2 else None}


def camera_moves(steps, a, b, fps):
    """Zoom, slide and turn inside one shot: where each starts and ends, how far, and where it is fastest."""
    z = np.array([np.log(steps[i][0]) if steps[i] and steps[i][4] > 0.35 else 0 for i in range(a, b)])
    x, y, rot = (np.array([steps[i][k] if steps[i] and steps[i][4] > 0.35 else 0 for i in range(a, b)]) for k in (2, 3, 1))
    z[0] = x[0] = y[0] = rot[0] = 0  # the step into the first frame belongs to the cut
    out = []
    for name, v, slow, total in (("zoom", z, 0.0016, 0.03), ("slide x", x, 0.0016, 0.03), ("slide y", y, 0.0016, 0.03), ("turn", rot, 0.05, 1.0)):
        s = np.convolve(v, np.ones(3) / 3, "same")
        i = 0
        while i < len(s):
            if abs(s[i]) < slow:
                i += 1
                continue
            j = i
            while j + 1 < len(s) and s[j + 1] * s[i] > 0 and abs(s[j + 1]) >= slow:
                j += 1
            d = float(v[i:j + 1].sum())
            if abs(d) >= total and j - i >= 2:
                peak = i + int(np.argmax(np.abs(v[i:j + 1])))
                out.append({"move": name, "from": a + i, "to": a + j, "amount": round(float(np.exp(d)) if name == "zoom" else d, 3), "fastest": a + peak,
                            "fast": bool((j - i) / fps < 0.6 and abs(d) > 2 * total)})
            i = j + 1
    return sorted(out, key=lambda m: m["from"])


def appearances(grid, shots, fps):
    """Moments when part of the picture changes by itself, with the camera's own movement taken out: type, cards, gestures."""
    out, starts = [], set(shots)
    busy = grid.reshape(len(grid), -1)
    calm = np.median(busy, 0) + 4 * np.median(np.abs(busy - np.median(busy, 0)), 0) + 6
    hot = (busy > calm).reshape(grid.shape)
    i = 1
    while i < len(grid):
        if hot[i].sum() < 2:
            i += 1
            continue
        j = i
        while j + 1 < len(grid) and j + 1 not in starts and hot[j + 1].sum() >= 2 and j - i < fps:
            j += 1
        ys, xs = np.nonzero(hot[i:j + 1].any(0))
        h, w = grid.shape[1:]
        if not any(s - 2 <= i <= s + 2 for s in starts):
            out.append({"from": i, "to": j, "box": [round(xs.min() / w, 2), round(ys.min() / h, 2), round((xs.max() + 1) / w, 2), round((ys.max() + 1) / h, 2)],
                        "strength": round(float(grid[i:j + 1].max()), 1)})
        i = j + 1
    return out


def palette(small, k=5):
    q = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(1)
    _, l, c = cv2.kmeans(q, k, None, (3, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(l.ravel(), minlength=k) / len(q)
    rgb = cv2.cvtColor(np.uint8(np.clip(c, 0, 255))[None], cv2.COLOR_LAB2RGB)[0]
    return [f"#{r:02x}{g:02x}{b:02x} {share[i]:.0%}" for i in np.argsort(-share) for r, g, b in [rgb[i]]]


BANDS = {"sub 20-80": (20, 80), "low 80-200": (80, 200), "mid 300-3k": (300, 3000), "high 6-10k": (6000, 10000), "air 10-16k": (10000, 16000)}


def listen(path, info, out, words):
    x = read_audio(path, 44100)
    m = x.mean(1)
    win, hop = 2048, 441
    y = np.pad(m, (win // 2, win))
    frames = np.lib.stride_tricks.sliding_window_view(y, win)[::hop]
    P = np.concatenate([np.abs(np.fft.rfft(frames[i:i + 2000] * np.hanning(win), axis=1)) ** 2 for i in range(0, len(frames), 2000)]) / win
    f = np.fft.rfftfreq(win, 1 / 44100)
    hits, level = [], {}
    for name, (lo, hi) in BANDS.items():
        e = 10 * np.log10(P[:, (f >= lo) & (f < hi)].sum(1) + 1e-9)
        level[name] = [round(float(v), 1) for v in e[::25]]
        floor = np.array([e[max(0, i - 12):max(1, i - 1)].mean() for i in range(len(e))])
        rise, last = e - floor, -99
        for i in range(2, len(e) - 1):
            if rise[i] > 14 and rise[i] >= rise[max(0, i - 3):i + 4].max() and e[i] > np.percentile(e, 60) and i - last > 8:
                hits.append({"t": round(i / 100, 2), "band": name, "jump_db": round(float(rise[i]), 1)})
                last = i
    b = beats.detect(m, 44100)
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs, peak = re.findall(r"I:\s+(-?[\d.]+) LUFS", r), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    D = 10 * np.log10(P + 1e-10)
    ys = np.clip((np.geomspace(43, 16000, 420) / f[1]).round().astype(int), 1, len(f) - 1)
    G = (np.clip((D[:, ys].T[::-1] + 80) / 90, 0, 1) * 255).astype(np.uint8)
    page = 1200  # 12 seconds
    for k in range(0, G.shape[1], page):
        g = G[:, k:k + page]
        g = cv2.copyMakeBorder(g, 0, 0, 0, page - g.shape[1], cv2.BORDER_CONSTANT)
        im = cv2.copyMakeBorder(cv2.applyColorMap(cv2.resize(g, (1920, 520)), cv2.COLORMAP_INFERNO), 0, 56, 0, 0, cv2.BORDER_CONSTANT)
        for s in range(0, 25):
            cv2.putText(im, f"{k / 100 + s / 2:.1f}", (s * 80 + 2, 536), 0, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
        for n, w in enumerate(w for w in words if k <= w["s"] * 100 < k + page):
            X = int((w["s"] * 100 - k) * 1.6)
            cv2.line(im, (X, 500), (X, 520), (0, 255, 0), 1)
            if w["w"].isascii():
                cv2.putText(im, w["w"], (X, 550 + 12 * (n % 2) - 2), 0, 0.36, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(str(out / f"sound-{k // page + 1:02d}.png"), im)
    return {"lufs": float(lufs[-1]) if lufs else None, "peak_db": float(peak[-1]) if peak else None, "bpm": b["bpm"], "beat_confidence": b["confidence"],
            "beats": b["beats"], "hits": sorted(hits, key=lambda h: h["t"]), "levels_every_quarter_second": level}


def _size(face):
    return "no face" if face is None else "close-up" if face > 0.36 else "medium close" if face > 0.22 else "medium" if face > 0.12 else "wide"


def study(path, out, language="auto", say=lambda m: None):
    info = probe(path)
    if info["duration"] > LIMIT:
        raise StudioError(f"The reference is {info['duration']:.0f} s long. Study it in parts of up to {LIMIT} s")
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("frames-*.jpg"), *out.glob("sound-*.png")]:
        old.unlink()
    fps = info["fps"]
    say("reading every frame")
    k = WORK / min(info["width"], info["height"])
    w, h = round(info["width"] * k / 2) * 2, round(info["height"] * k / 2) * 2
    tw = THUMB if h >= w else round(THUMB * 4 / 3)
    th = round(h * tw / w)
    gray, small, light, white, sharp, smear, steps, grid, page, sheets = [], [], [], [], [], [], [], [], [], 0
    gw, gh = (9, 16) if h >= w else (16, 9)

    def flush():
        nonlocal sheets
        if page:
            sheets += 1
            rows = page + [np.zeros_like(page[0])] * (-len(page) % COLS)
            cv2.imwrite(str(out / f"frames-{sheets:02d}.jpg"), np.vstack([np.hstack(rows[i:i + COLS]) for i in range(0, len(rows), COLS)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86])
            page.clear()
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-an", "-vf", f"scale={w}:{h}:flags=area,format=rgb24", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    while len(raw := p.stdout.read(w * h * 3)) == w * h * 3:
        rgb = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        g, i = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), len(gray)
        gx, gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)).mean(), np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1)).mean()
        light.append(g.mean())
        white.append((g > 245).mean() * 100)
        sharp.append(cv2.Laplacian(g, cv2.CV_64F).var())
        smear.append(gx / (gy + 1e-6))
        s = _affine(gray[-1], g) if gray else None
        steps.append(s)
        if gray:
            prev = cv2.warpAffine(gray[-1], s[5], (w, h), borderMode=cv2.BORDER_REPLICATE) if s and s[4] > 0.35 else gray[-1]
            grid.append(cv2.resize(cv2.absdiff(cv2.blur(prev, (3, 3)), cv2.blur(g, (3, 3))).astype(np.float32), (gw, gh), interpolation=cv2.INTER_AREA))
        else:
            grid.append(np.zeros((gh, gw), np.float32))
        gray.append(g)
        small.append(cv2.resize(rgb, (48, round(48 * h / w)), interpolation=cv2.INTER_AREA))
        t = cv2.resize(rgb, (tw, th), interpolation=cv2.INTER_AREA)
        tag = f"{i}  {i / fps:.2f}s"
        t[:20, :cv2.getTextSize(tag, 0, 0.5, 1)[0][0] + 8] = 0
        cv2.putText(t, tag, (4, 15), 0, 0.5, (255, 230, 0), 1, cv2.LINE_AA)
        page.append(t)
        if len(page) == COLS * ROWS:
            flush()
    flush()
    if p.wait() or len(gray) < 2:
        raise StudioError(f"Cannot decode {path}")
    light, white, sharp, smear, grid = (np.array(v) for v in (light, white, sharp, smear, grid))
    say("shots, transitions and camera")
    trust = np.array([1.0] + [s[4] if s else 0 for s in steps[1:]])
    shots, same = find_shots(gray, set(visual.scan(path, round(fps))["cuts"]), trust, white, fps)
    breaks = [{**transition(m, light, white, sharp, smear, fps), "from": a, "to": b} for m, a, b in same]
    breaks = [x for x in breaks if x["kind"] != "hard cut"]  # otherwise only a fast move or a gesture
    faces = visual.track_faces(path, info["width"], info["height"], round(fps), step=max(1, round(fps / 5)))
    words, sound = [], None
    if info["has_audio"]:
        say("words and sound")
        from mfs_footage import speech
        words = speech.transcribe(read_audio(path, 16000, mono=True), language=language)["words"]
        sound = listen(path, info, out, words)
    rows = []
    for a, b in zip(shots, [*shots[1:], len(gray)]):
        f = [x["box"][2] / min(info["width"], info["height"]) for x in faces if a <= x["f"] < b]
        rows.append({"from": a, "to": b - 1, "seconds": round((b - a) / fps, 2), "enters_by": transition(a, light, white, sharp, smear, fps) if a else None,
                     "framing": _size(float(np.median(f)) if f else None), "camera": camera_moves(steps, a, b, fps),
                     "light": round(float(light[a:b].mean())), "colours": palette(small[(a + b) // 2]),
                     "words": " ".join(x["w"] for x in words if a <= x["s"] * fps < b)})
    result = {"file": path.name, "width": info["width"], "height": info["height"], "fps": fps, "frames": len(gray), "seconds": round(len(gray) / fps, 2), "sheets": sheets,
              "shots": rows, "breaks": breaks, "changes": appearances(grid, shots, fps), "words": words, "sound": sound}
    jsonio.save(out / "study.json", result)
    (out / "study.md").write_text(readable(result), encoding="utf-8")
    return result


def readable(r):
    s = lambda f: f"{f / r['fps']:.2f}"
    o = [f"# {r['file']}", "", f"{r['width']}x{r['height']}, {r['fps']:g} fps, {r['frames']} frames, {r['seconds']} s, {len(r['shots'])} shots. Every frame is in frames-01 to frames-{r['sheets']:02d}.jpg.", ""]
    for i, x in enumerate(r["shots"], 1):
        o.append(f"## Shot {i}: {s(x['from'])}-{s(x['to'])} s, frames {x['from']}-{x['to']}")
        if e := x["enters_by"]:
            o.append(f"* enters by: {e['kind']}" + (f", soft frames {e['soft_frames'][0]}-{e['soft_frames'][1]}" if e["soft_frames"] else ""))
        o += [f"* framing: {x['framing']}; light {x['light']}/255; colours {', '.join(x['colours'])}"]
        o += [f"* camera: {m['move']} {'x' if m['move'] == 'zoom' else ''}{m['amount']}{' deg' if m['move'] == 'turn' else ''}, {s(m['from'])}-{s(m['to'])} s, fastest at {s(m['fastest'])}{' (fast)' if m['fast'] else ''}" for m in x["camera"]] or ["* camera: still"]
        o += [f"* {b['kind']} inside the same place: {s(b['from'])}-{s(b['to'])} s, frames {b['from']}-{b['to']} (a blurred jump cut or a very fast move; look at the frames)"
              for b in r["breaks"] if x["from"] <= b["frame"] <= x["to"]]
        o += [f"* changes: {s(c['from'])}-{s(c['to'])} s in x {c['box'][0]}-{c['box'][2]}, y {c['box'][1]}-{c['box'][3]} (strength {c['strength']})" for c in r["changes"] if x["from"] <= c["from"] <= x["to"]]
        o += [f"* words: {x['words']}", ""]
    if a := r["sound"]:
        beat = f"{a['bpm']:.0f} BPM (confidence {a['beat_confidence']})" if a["bpm"] else "no steady beat"
        o += ["## Sound", f"* {a['lufs']} LUFS, peak {a['peak_db']} dBFS, {beat}", "* sudden sounds: " + "; ".join(f"{h['t']:.2f} {h['band']} +{h['jump_db']:.0f} dB" for h in a["hits"])]
    return "\n".join(o) + "\n"
