"""Find photos of things, look at the candidates, save the chosen ones.

  python photos.py <reel folder> find "wall clock" [12]                    real photos of one object on white: a sheet with names -> photos/_candidates.jpg
  python photos.py <reel folder> get clock=B07XYZ cup=https://... ...      saves photos/<name>.jpg, up to 3000 px. A name from the sheet, or a direct link
  python photos.py <reel folder> sheet cup1=https://... cup2=https://...   a sheet of links from elsewhere, for example the Unsplash connector

`find` searches the Amazon Berkeley Objects (amazon-berkeley-objects.s3.amazonaws.com): 57,000 things, photographed by the
shop, free for any use when the film's caption names them: CC BY 4.0. Its list (94 MB) is brought once. Every photo taken from it is noted in
photos/credits.txt.
"""
import csv
import gzip
import io
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

SITE = "https://amazon-berkeley-objects.s3.amazonaws.com"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "motionforge-studio" / "objects.json.gz"
CREDIT = "Photos of objects: Amazon Berkeley Objects, CC BY 4.0 (creativecommons.org/licenses/by/4.0), cut out and relit"
SKIP = {"CELLULAR_PHONE_CASE", "PORTABLE_ELECTRONIC_DEVICE_COVER", "SCREEN_PROTECTOR"}  # half the list, and all alike


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
        return r.read()


def picture(url):
    im = cv2.imdecode(np.frombuffer(fetch(url), np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError("this is not a picture")
    return im


def objects():
    """[[id, kind, name, path, longest side], ..]"""
    if not CACHE.exists():
        print("Bringing the list of objects once (94 MB) ...", flush=True)
        with ThreadPoolExecutor(6) as ex:
            files = list(ex.map(fetch, [f"{SITE}/images/metadata/images.csv.gz"] + [f"{SITE}/listings/metadata/listings_{i:x}.json.gz" for i in range(16)]))
        seen = {r["image_id"]: (r["path"], max(int(r["height"]), int(r["width"]))) for r in csv.DictReader(io.StringIO(gzip.decompress(files[0]).decode()))}
        rows = {}
        for f in files[1:]:
            for line in gzip.decompress(f).splitlines():
                d = json.loads(line)
                name = next((q["value"] for q in d.get("item_name", []) if q["language_tag"].startswith("en")), None)
                kind = (d.get("product_type") or [{}])[0].get("value", "")
                if name and kind not in SKIP and d.get("main_image_id") in seen:
                    rows[d["item_id"]] = [d["item_id"], kind, name, *seen[d["main_image_id"]]]
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        part = CACHE.with_suffix(".part")
        part.write_bytes(gzip.compress(json.dumps(list(rows.values()), ensure_ascii=False).encode()))
        part.replace(CACHE)
    return json.loads(gzip.decompress(CACHE.read_bytes()))


def search(rows, words, most=12):
    """The things named by all the words, what the name begins with first, large photos before small ones, and no two of nearly one name."""
    ask = [re.compile(rf"\b{re.escape(q)}(s|es)?\b", re.I) for q in words.split()]
    hits = []
    for r in rows:
        name = r[2]
        if all(a.search(name) or a.search(r[1].replace("_", " ")) for a in ask):
            at = min((m.start() for a in ask if (m := a.search(name))), default=99)
            hits.append((-all(a.search(r[1].replace("_", " ")) for a in ask), r[4] < 1000, at + len(name) / 4, r))
    out, names = [], set()
    for *_, r in sorted(hits, key=lambda q: q[:3]):
        k = " ".join(r[2].lower().split()[:5])
        if k not in names:
            names.add(k)
            out.append(r)
    return out[:most]


def sheet(got, out):
    c = min(6, len(got))
    s = np.full((-(-len(got) // c) * 340, c * 300, 3), 34, np.uint8)
    for i, (n, im) in enumerate(got):
        f = min(284 / im.shape[1], 290 / im.shape[0]); q = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        y, x = i // c * 340, i % c * 300
        s[y + 6:y + 6 + q.shape[0], x + (300 - q.shape[1]) // 2:][:, :q.shape[1]] = q
        cv2.putText(s, n, (x + 10, y + 326), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(out), s, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"Look at {out}")


def main(root, what, items):
    here = Path(root) / "photos"
    here.mkdir(parents=True, exist_ok=True)
    if what == "find":
        rows = search(objects(), items[0], int(items[1]) if len(items) > 1 else 12)
        if not rows:
            sys.exit(f"Nothing is called '{items[0]}'. Use fewer or other words, in English")
        jobs = [(r[0], f"{SITE}/images/small/{r[3]}") for r in rows]
        print("\n".join(f"{r[0]}  {r[4]} px  {r[2][:90]}" for r in rows))
    else:
        jobs, known = [], None
        for q in items:
            n, _, u = q.partition("=")
            if not re.fullmatch(r"[\w-]+", n) or not u:
                sys.exit(f"Write it as name=link or name=id. Problem: {q}")
            if not u.startswith("https://"):
                known = known or {r[0]: r for r in objects()}
                if u not in known:
                    sys.exit(f"{u} is neither a https link nor a name from the sheet of 'find'")
                u = f"{SITE}/images/{'small' if what == 'sheet' else 'original'}/{known[u][3]}"
            jobs.append((n, u))

    def grab(job):
        try:
            return *job, picture(job[1]), ""
        except Exception as e:  # one lost link must not lose the others
            return *job, None, str(e)
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(grab, jobs))
    good = [(n, im) for n, _, im, _ in got if im is not None]
    if what == "get":
        for n, u, im, _ in got:
            if im is None:
                continue
            f = min(1, 3000 / max(im.shape[:2])); im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else im
            cv2.imwrite(str(here / f"{n}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 94])
            if u.startswith(SITE):
                notes = here / "credits.txt"
                old = notes.read_text(encoding="utf-8") if notes.exists() else CREDIT + "\n"
                notes.write_text(old + f"{n}: {u}\n", encoding="utf-8")
            print(f"{n}: {im.shape[1]}x{im.shape[0]}" + ("  NOTE: small, use it only as a small object" if max(im.shape[:2]) < 1000 else ""))
    elif good:
        sheet(good, here / "_candidates.jpg")
    for n, _, im, e in got:
        if im is None:
            print(f"{n}: could not be brought ({e}). If the site is blocked, the person can allow it in the settings of the environment")
    return 1 if len(good) < len(got) else 0


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[2] not in ("find", "sheet", "get"):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
