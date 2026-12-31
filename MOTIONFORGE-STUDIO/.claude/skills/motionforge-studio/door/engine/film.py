"""Style 36, the two worlds: reads film.json, has Blender draw both worlds and lays one behind the other. Run it with the studio's Python.

  film.py <film's folder> info               check film.json, write out/info.json and music.json
  film.py <film's folder> look [seconds ..]   a few pictures on one sheet, out/look.jpg (without seconds: one for every event)
  film.py <film's folder> draft | preview | final [width]   the pictures; then reel/scripts/mix.py joins them with the sound
What is finished stays: a run that was stopped goes on where it was, and only the world that was changed is drawn again.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from mfs_motion import diorama, diorama_type as DT

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shapes import THINGS  # noqa: E402

FPS, FONT = 30, "cairo:900"
SPECIAL = {"film"}                                                      # only the solid world has these
DOES = ("falls", "crossed", "cut", "pile", "shakes", "shrinks", "leaves", "stands")
QUALITY = {"look": (540, 8), "draft": (270, 6), "preview": (540, 12), "final": (1440, 16)}  # width it is drawn in, rays for a point
SIZE = {"draft": 540, "preview": 1080, "final": 2160}                   # width of the film
PUNCT = " .,،؛:!?؟…\"'«»()"


def plain(w):
    import re
    w = re.sub("[\u064b-\u065f\u0640]", "", w.strip(PUNCT)).lower()
    return re.sub("[أإآ]", "ا", w).replace("ة", "ه").replace("ى", "ي")


def shade(c, k):
    c = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
    return "#" + "".join(f"{int(round(v)):02x}" for v in (c * (1 + k) if k < 0 else c + (255 - c) * k))


class Speech:
    """The words as they are said, taken one after the other."""

    def __init__(self, lines):
        self.words, self.at = [(w, a, b) for l in lines for w, a, b in l], 0

    def take(self, text):
        out = []
        for w in text.split():
            k = next((i for i in range(self.at, min(len(self.words), self.at + 16)) if plain(self.words[i][0]) == plain(w)), None)
            if k is None:
                sys.exit(f'NOT SAID: "{w}" in "{text}". Write the rows in the order of the speech, as in script.txt; to show another spelling: {{"text": "what is shown", "for": "what is said"}}')
            out.append(self.words[k])
            self.at = k + 1
        return out


def split(text, font, seconds):
    """The second of every piece of a text: each word brings its own."""
    words = text.split()
    n, all_ = [len(DT.pieces(w, font)["pieces"]) for w in words], len(DT.pieces(text, font)["pieces"])
    if sum(n) != all_:  # pieces that touch across a gap: share them out
        n = [round(all_ * (i + 1) / len(words)) - round(all_ * i / len(words)) for i in range(len(words))]
    seconds = [seconds[min(len(seconds) - 1, i * len(seconds) // len(words))] for i in range(len(words))]
    return [round(s + .03 * j, 3) for s, k in zip(seconds, n) for j in range(k)]


def plan(folder):
    """film.json with the second of everything in it, ready for Blender."""
    film = json.loads((folder / "film.json").read_text(encoding="utf-8"))
    said = json.loads((folder / "said.json").read_text(encoding="utf-8"))
    sp, letters, texts, notes = Speech(said["lines"]), {}, [], []
    font = film.get("font", FONT)

    def rows(q, most):
        out = []
        for r in q or []:
            text, for_ = (r["text"], r["for"]) if isinstance(r, dict) else (r, r)
            w = sp.take(for_)
            f = "montserrat:800" if text.isascii() and font == FONT else font
            letters[text] = {**DT.pieces(text, f)}
            out.append({"text": text, "when": split(text, f, [x[1] for x in w]), "words": w})
            texts.append([text, w[0][1]])
        if len(out) > most:
            sys.exit(f'TOO MUCH: {len(out)} rows in one picture ("{out[0]["text"]}" ..), {most} at the most')
        return out

    def thing(name):
        kind, _, what = name.partition(":")
        if kind == "sign" and what:
            letters[what] = {**DT.pieces(what, "montserrat:800" if what.isascii() else font)}
        elif kind == "photo":
            f = next((f for d in ("photos", "img") for f in sorted((folder / d).glob(what + ".*")) if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")), None)
            if f is None:
                sys.exit(f'NO PICTURE "{what}" in photos/. There are: {", ".join(sorted(x.stem for x in (folder / "photos").glob("*.*"))) or "none"}')
            photos[what] = picture(f, folder)
        elif name not in THINGS and name not in SPECIAL:
            sys.exit(f'UNKNOWN THING "{name}". There are: {", ".join([*THINGS, *SPECIAL])}, sign:<text>, photo:<name>')
        return name

    def when(on, got, default):
        if on is None:
            return default
        if isinstance(on, (int, float)):
            return float(on)
        t = next((w[1] for r in got for w in r["words"] if plain(w[0]) == plain(on)), None)
        if t is None:
            sys.exit(f'"on": "{on}" is no word of its own picture')
        return t
    photos, paper, world = {}, [], []
    for q in film["paper"]:
        r = rows(q.get("rows"), 3)
        if not r:
            sys.exit("EMPTY: every picture of the paper world needs at least one row of words")
        w = [x for y in r for x in y["words"]]
        does = q.get("does", "stands")
        if does not in DOES:
            sys.exit(f'UNKNOWN "does": "{does}". There are: {", ".join(DOES)}')
        name = "film" if does == "cut" else thing(q["thing"])
        if name in SPECIAL and does != "cut":
            sys.exit(f'"{name}" stands in the other world only; in the paper world: "does": "cut", or "clip"')
        b = [w[0][1], w[len(w) // 2][1], w[-1][1]]
        if len(w) < 3:
            b = [w[0][1], w[0][1] + .22, w[0][1] + .44]
        paper.append({"start": round(w[0][1] - .08, 3), "thing": name, "does": does, "on": round(when(q.get("on"), r, w[-1][1]), 3), "beats": b, "rows": r})
    above = rows(film.get("above"), 2)
    word = film["door"]
    d = sp.take(word if isinstance(word, str) else word["for"])
    text = word if isinstance(word, str) else word["text"]
    letters[text] = {**DT.pieces(text, font)}
    texts.append([text, d[0][1]])
    live = d[0][1]
    before = paper[-1]["rows"][-1]["words"][-1][1] + .25 if paper else 0
    door = {"text": text, "at": round(live - .01, 3), "rows": above, "start": round(above[0]["words"][0][1] - .08 if above else max(before, live - .9), 3)}
    if live < 1.2:
        sys.exit("TOO EARLY: the door opens before the paper world has been seen. Take a later word")
    if live - door["start"] < .35:
        notes.append(f"SHORT: the sheet with the door is there for only {live - door['start']:.2f} s before it opens. Put the words before it into \"above\"")
    for q in film["world"]:
        r = rows(q.get("rows"), 3)
        world.append({"start": round((r[0]["words"][0][1] if r else live) - .0, 3), "thing": thing(q["thing"]), "rows": r})
    if not world:
        sys.exit("EMPTY: the other world needs at least one thing")
    mark, m = None, film.get("mark")
    if m:
        r = rows(m.get("rows"), 2)
        f = next((folder / "img").glob("logo.*"), None)
        mark = {"start": round(r[0]["words"][0][1] if r else m.get("at", said["lines"][-1][-1][2] + .3), 3), "rows": r, "logo": picture(f, folder, True) if f else None, "thing": thing(m.get("thing", "star"))}
    last = said["lines"][-1][-1][2]
    left = [w[0] for w in sp.words[sp.at:]]
    if left:
        notes.append("NOT SHOWN: " + " ".join(left))
    for a, b in zip(paper, [*paper[1:], {"start": door["start"]}]):
        if b["start"] - a["start"] < .8:
            notes.append(f"SHORT: \"{a['rows'][0]['text']}\" is seen for {b['start'] - a['start']:.2f} s. Join it with its neighbour")
    first = next((x["words"][0][1] for q in [*world, *([mark] if mark else [])] for x in q["rows"]), live + 2)
    main = film.get("colors", {}).get("main", "#7b3aec")
    J = {"fps": FPS, "kit": str(Path(diorama.__file__).parent), "colors": {"main": main, "light": film.get("colors", {}).get("light") or shade(main, .42), "dark": film.get("colors", {}).get("dark") or shade(main, -.62)},
         "paper": paper, "door": door, "world": world, "mark": mark, "around": [thing(n) for n in film.get("around", [])][:3], "thread": film.get("thread", True), "letters": letters, "photos": photos,
         "through": round(min(.46, max(.30, first - live - .28)), 3), "seconds": round(max(last + (1.5 if mark else 1.2), (mark["start"] + 2.1) if mark else 0), 2)}
    return film, said, J, texts, notes


def picture(f, folder, logo=False):
    """A client's picture as a body with its own face; a newspaper copy of it for the paper world."""
    px = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
    own = folder / "out" / "faces"
    own.mkdir(parents=True, exist_ok=True)
    cut_out = px.ndim == 3 and px.shape[2] == 4 and px[..., 3].min() < 128
    if logo and not cut_out:  # it stands on a ground of its own: a square of that ground
        px = cv2.cvtColor(px, cv2.COLOR_GRAY2BGR) if px.ndim == 2 else px[..., :3]
        h, w = px.shape[:2]
        n, ground = max(h, w), tuple(int(v) for v in px[2, 2])
        px = cv2.copyMakeBorder(px, (n - h) // 2, n - h - (n - h) // 2, (n - w) // 2, n - w - (n - w) // 2, cv2.BORDER_CONSTANT, value=ground)
        cv2.imwrite(str(own / f"{f.stem}.png"), px)
        return {"file": str(own / f"{f.stem}.png"), "ground": "#%02x%02x%02x" % ground[::-1]}
    if not cut_out:
        px = np.dstack([cv2.cvtColor(px, cv2.COLOR_GRAY2BGR) if px.ndim == 2 else px[..., :3], np.full(px.shape[:2], 255, np.uint8)])
    a = px[..., 3]
    body = a > 127
    blur = cv2.GaussianBlur(px[..., :3].astype(np.float32) * body[..., None], (0, 0), 6) / np.maximum(cv2.GaussianBlur(body.astype(np.float32), (0, 0), 6), 1e-3)[..., None]
    px[..., :3] = np.where(body[..., None], px[..., :3], np.clip(blur, 0, 255))  # its colours run on under the edge
    file, grey = own / f"{f.stem}.png", own / f"{f.stem}-grey.png"
    cv2.imwrite(str(file), px[..., :3])
    g = cv2.cvtColor(px[..., :3], cv2.COLOR_BGR2GRAY)
    cv2.imwrite(str(grey), np.clip(40 + g * .80, 0, 255).astype(np.uint8))
    if logo:  # every part of it, not only the largest
        ys, xs = np.where(body)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        tall, mid, (h, w), parts = y1 - y0, (x0 + x1) / 2, a.shape, []
        c, tree = cv2.findContours(body.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        for i, q in enumerate(c):
            if tree[0][i][3] >= 0 or cv2.contourArea(q) < tall * tall * 2e-4:
                continue
            holes = [c[j] for j in range(len(c)) if tree[0][j][3] == i and cv2.contourArea(c[j]) > tall * tall * 1e-4]
            parts.append([[[(float(x) + .5 - mid) / tall, (y1 - float(y) - .5) / tall] for x, y in cv2.approxPolyDP(p, max(.7, tall / 900), True)[:, 0]] for p in (q, *holes)])
        return {"file": str(file), "grey": str(grey), "ground": None, "lines": parts, "wide": float((x1 - x0) / tall), "dark": bool(g[body].mean() < 170), "map": [tall / w, tall / h, mid / w, 1 - y1 / h]}
    tmp = own / f"{f.stem}-cut.png"
    cv2.imwrite(str(tmp), px)
    q = diorama.outline(str(tmp))
    xs = [x for l in q["lines"] for x, _ in l]
    return {"file": str(file), "grey": str(grey), "lines": q["lines"], "map": q["map"], "wide": max(xs) - min(xs)}


# ---- the sound: what is seen is heard, from the library
def cues(J):
    c, P, live = [], J["paper"], J["door"]["at"]
    add = lambda n, t, db, pan=0: c.append(["lib:" + n, round(t, 3), db, pan])  # noqa: E731
    for i, q in enumerate(P):
        if i:
            add("paper-slide", q["start"], -15)
        on = q["on"]
        for r in q["rows"]:
            for w in r["words"][:3]:
                if abs(w[1] - on) > .12:
                    add("paper-flick", w[1] + .02, -17)
        if q["does"] == "falls":
            add("stone-hit", on + .27, -11)
        elif q["does"] == "crossed":
            add("tape-rip", on + .01, -13); add("tape-rip", on + .14, -14, .3)
        elif q["does"] == "cut":
            add("shutter", on + .06, -14); add("paper-slide", on + .24, -17)
        elif q["does"] == "pile":
            for j, t in enumerate(q["beats"]):
                add("pop", t + .02, -20, (-.4, .4, 0)[j])
        elif q["does"] == "leaves":
            add("whoosh-fast", on + .25, -15, .4)
        elif q["does"] == "shrinks":
            add("reverse-swell", on + .3, -17)
        else:
            add("pop", on + .02, -18)
    add("paper-slide", J["door"]["start"], -15)
    for n, t, db in (("reverse-swell", -.01, -14), ("riser", -.03, -18), ("tape-rip", .02, -11), ("hit", .01, -9), ("whoosh-big", .19 + J["through"] * .55, -12), ("sparkle", 1.0, -20)):
        add(n, live + t, db)
    for i, q in enumerate(J["world"]):
        if i:
            add("whoosh-fast", q["start"] - .10, -14)
        for j, r in enumerate(q["rows"]):
            add("pop-up", r["when"][0] + .02, -16.5, (0, .3, -.3)[j])
    if J["mark"]:
        t = J["mark"]["start"]
        add("whoosh-fast", t - .10, -14); add("whoosh-hit", t + .04, -13); add("hit", t + .46, -14); add("chime-up", t + .6, -18)
    return [q for q in c if q[1] >= 0]


def music(film, J):
    """One track in both worlds: muffled in the paper one, open from the door on, its drop on the word."""
    m = film.get("music")
    if not m:
        return None
    live, P = J["door"]["at"], J["paper"]
    keys = [[0, 0]]
    if P and P[0]["does"] == "falls":  # it dies with the first thing, and is back with the second picture
        t, back = P[0]["on"] + .02, (P[1]["start"] if len(P) > 1 else J["door"]["start"]) - .05
        keys += [[t, 0], [t + .06, -40], [max(back, t + .1), -40], [max(back, t + .1) + .15, 0]]
    if live - .25 > keys[-1][0]:
        keys += [[live - .25, 2], [live - .07, -30]]
    keys += [[live, 3], [live + .6, 3], [live + .8, 0], [J["seconds"] - 1.4, 0], [J["seconds"] - 1.1, 4], [J["seconds"], 2]]
    a = m["drop"] - live
    part = {"file": m["file"], "at": max(0, round(-a, 3)), "to": live, "from": max(0, round(a, 3)), "low": 520, "db": -2.5}
    return {"auto": True, "parts": [part, {"file": m["file"], "at": live, "from": m["drop"], "to": J["seconds"] + 1}], "duck": .38, "level": -29, "keys": [[round(a, 3), b] for a, b in keys]}


def info(folder):
    film, said, J, texts, notes = plan(folder)
    (folder / "out").mkdir(exist_ok=True)
    L = [0] + [l[0][1] for l in said["lines"]]
    (folder / "out" / "info.json").write_text(json.dumps({"END": J["seconds"], "FPS": FPS, "whole": True, "LINES": L, "CUES": cues(J), "texts": texts, "notes": notes}, ensure_ascii=False), encoding="utf-8")
    old = folder / "music.json"
    if (new := music(film, J)) and (not old.exists() or json.loads(old.read_text()).get("auto")):
        old.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    elif not new and old.exists() and json.loads(old.read_text()).get("auto"):
        old.unlink()
    return film, J, notes


# ---- the pictures
def needs(J, n):
    """Which worlds the n-th picture shows: (paper, other)."""
    t, live = n / FPS, J["door"]["at"]
    return t < live + .19 + J["through"] + .03, t >= live - .04


def draw(folder, J, frames, width, rays, say=print):
    """Have Blender make what is missing. Returns the folders of the two worlds."""
    base, jobs, dirs = {**J, "width": width, "rays": rays}, [], []
    cpus = os.cpu_count() or 2
    code = "".join((HERE / f).read_text(encoding="utf-8") for f in ("shapes.py", "common.py"))
    for i, (kind, keys) in enumerate((("paper", ("paper", "door", "through", "thread")), ("world", ("door", "world", "mark", "around", "colors", "thread", "seconds")))):
        what = {k: base[k] for k in keys}
        if kind == "world":
            what["door"] = J["door"]["at"]
        used = json.dumps(what, ensure_ascii=False)
        key = hashlib.sha1((used + str((width, rays)) + code + (HERE / f"{kind}.py").read_text(encoding="utf-8")).encode()).hexdigest()[:10]
        d = folder / "out" / "drawn" / f"{kind}-{width}-{key}"
        d.mkdir(parents=True, exist_ok=True)
        dirs.append(d)
        ext = "png" if kind == "paper" else "jpg"
        want = [n for n in frames if needs(J, n)[i] and not (d / f"{n:05d}.{ext}").exists()]
        part = 90 if len(frames) > 60 else 30
        jobs += [(kind, d, want[a:a + part]) for a in range(0, len(want), part)]
    total, t0, py = sum(len(q[2]) for q in jobs), time.time(), diorama.blender() if jobs else None
    hands = min(2 if cpus < 12 else cpus // 6, len(jobs)) or 1
    done = [0]

    def run(q):
        kind, d, F = q
        f = d / f"job-{F[0]}.json"
        f.write_text(json.dumps({**base, "frames": F, "out": str(d), "threads": max(1, cpus // hands)}, ensure_ascii=False), encoding="utf-8")
        p, tail = subprocess.Popen([py, "-I", str(HERE / f"{kind}.py"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), []
        for line in p.stdout:
            tail = [*tail[-25:], line]
            if line.startswith("FRAME"):
                done[0] += 1
                if done[0] % 25 == 0 or done[0] == total:
                    say(f"{done[0]} of {total} pictures, about {(time.time() - t0) / done[0] * (total - done[0]) / 60:.0f} min left", flush=True)
        if p.wait():
            raise RuntimeError("Blender stopped:\n" + "".join(tail))
        f.unlink()
    with ThreadPoolExecutor(hands) as ex:
        list(ex.map(run, jobs))
    return dirs


def lay(J, dirs, n, W, rng):
    """One picture of the film: the other world shines out of the hole in the paper."""
    H, t, live = W * 16 // 9, n / FPS, J["door"]["at"]
    fit = lambda a: a if a.shape[1] == W else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC if a.shape[1] < W else cv2.INTER_AREA)  # noqa: E731
    p, w = needs(J, n)
    im = None
    if w:
        k = min(1, max(0, (t - live) / .30))
        im = fit(cv2.imread(str(dirs[1] / f"{n:05d}.jpg"))).astype(np.float32) * (1 + .20 * np.exp(-max(0, t - live) * 2.2))
    if p:
        a = fit(cv2.imread(str(dirs[0] / f"{n:05d}.png"), cv2.IMREAD_UNCHANGED)).astype(np.float32)
        al, a = np.clip(a[..., 3:] / 255, 0, 1), np.clip(a[..., :3], 0, 255)
        if im is None:
            im = a * al + 40 * (1 - al)
        else:
            hole = np.clip(im, 0, 255) * (1 - al)
            s, q = W / 720, cv2.resize(hole, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
            g = cv2.resize(cv2.GaussianBlur(q, (0, 0), 9 * s) * 1.3 + cv2.GaussianBlur(q, (0, 0), 30 * s) * 1.6, (W, H))
            im = a * al * (1 - .20 * k) + hole + g * k * al * .50
    return np.clip(im + rng.normal(0, 1.6, (H, W, 1)).astype(np.float32), 0, 255).astype(np.uint8)


def events(J):
    t = [x for q in J["paper"] for x in (q["on"] + .06, q["on"] + .6)] + [J["door"]["at"] - .1, J["door"]["at"] + .15, J["door"]["at"] + .4, J["door"]["at"] + .9]
    t += [x for q in J["world"] for x in ((q["rows"][-1]["when"][-1] if q["rows"] else q["start"]) + .4,)] + ([J["mark"]["start"] + .1, J["seconds"] - .2] if J["mark"] else [])
    return sorted(min(max(0, x), J["seconds"] - .05) for x in t)


def main():
    folder, what, rest = Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "info", sys.argv[3:]
    film, J, notes = info(folder)
    print("\n".join([*notes, f"{len(J['paper'])} pictures of paper, the door \"{J['door']['text']}\" at {J['door']['at']:.2f} s, {len(J['world'])} in the other world, {J['seconds']:.1f} s in all"]))
    if what == "info":
        return
    if what not in QUALITY:
        sys.exit("Say info, look, draft, preview or final")
    width, rays = QUALITY[what]
    rng, last = np.random.default_rng(1), round(J["seconds"] * FPS)
    if what == "look":
        F = sorted({min(last - 1, round(float(x) * FPS)) for x in rest or events(J)})
        dirs = draw(folder, J, F, width, rays)
        ims = []
        for n in F:
            im = cv2.resize(lay(J, dirs, n, width, rng), (360, 640), interpolation=cv2.INTER_AREA)
            cv2.putText(im, f"{n / FPS:.2f}", (8, 632), 0, .7, (0, 0, 0), 4); cv2.putText(im, f"{n / FPS:.2f}", (8, 632), 0, .7, (255, 255, 255), 2)
            ims.append(im)
        k = min(6, len(ims))
        ims += [np.zeros_like(ims[0])] * (-len(ims) % k)
        cv2.imwrite(str(folder / "out" / "look.jpg"), np.vstack([np.hstack(ims[i:i + k]) for i in range(0, len(ims), k)]), [1, 88])
        return print("Look at", folder / "out" / "look.jpg")
    width = int(rest[0]) // 2 * 2 if rest else width
    dirs = draw(folder, J, range(last), width, rays)
    out = folder / "out" / f"frames-{what}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    W = SIZE[what]
    for n in range(last):
        im = lay(J, dirs, n, width, rng)
        cv2.imwrite(str(out / f"f{n:05d}.jpg"), im if width == W else cv2.resize(im, (W, W * 16 // 9), interpolation=cv2.INTER_LANCZOS4), [1, 95])
    (out / "fps.txt").write_text(str(FPS))
    for d in (folder / "out" / "drawn").iterdir():  # the pictures of earlier versions of this size
        if d not in dirs and d.name.split("-")[1] == str(width):
            shutil.rmtree(d)
    print(f"The pictures are ready. Now the sound: mix.py {folder} {what}")


if __name__ == "__main__":
    main()
