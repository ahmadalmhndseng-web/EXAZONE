#!/usr/bin/env python3
"""AI Video Library with Arabic: find a piece, copy it into a project ready for Arabic words, make a video of it.

  avl.py find <words> [--in captions|animations|themes|backgrounds|assets|sfx|music|starters] [--type t] [--where speaker|full] [--ar good|care|no]
  avl.py show <id>
  avl.py use <id> <project-folder> [--mirror] [--latin]
                                                    copies the piece and all it needs, with Arabic switched on (--latin: off);
                                                    --mirror lays a left-hand page out along the right edge
  avl.py fetch <id>|music|all                       only for the small .skill file, which leaves the pieces out: brings them
  avl.py render <page.html> <out.mp4> [...]         see render.cjs
"""
import concurrent.futures, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, urllib.request

SKILL = pathlib.Path(__file__).resolve().parents[1]
LIB, LATER = SKILL / "library", json.loads((SKILL / "upstream.json").read_text(encoding="utf-8"))
REF = re.compile(r"""["'(]((?:\.\.?/)*[\w@%. +-]+(?:/[\w@%. +-]+)*\.(?:css|js|html|woff2|ttf|png|jpe?g|webp|svg|mp3|wav))["')?#]""")


def fetch(rel: str) -> None:
    """One file that is not on disk, from the exact version that was reviewed, checked against its fingerprint."""
    to, (size, sha) = LIB / rel, LATER["files"][rel]
    if to.is_file() and to.stat().st_size == size:
        return
    for go in range(4):
        try:
            with urllib.request.urlopen(LATER["base"] + urllib.request.quote(rel), timeout=120) as r:
                data = r.read()
            break
        except OSError as e:
            if go == 3:
                sys.exit(f"cannot fetch {rel}: {e}")
            time.sleep(2 ** go)
    if hashlib.sha256(data).hexdigest() != sha:
        sys.exit(f"{rel} is not the file that was reviewed; nothing was kept")
    to.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=to.parent, delete=False) as t:
        t.write(data)
    os.replace(t.name, to)


def fetch_all(rels) -> None:
    todo = [r for r in rels if not (LIB / r).is_file()]
    if todo:
        print(f"fetching {len(todo)} files, {sum(LATER['files'][r][0] for r in todo) / 1e6:.0f} MB, once", file=sys.stderr)
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            list(pool.map(fetch, todo))


def needs(start: pathlib.Path) -> None:
    """Fetch every large file that a page, or anything it refers to, uses."""
    seen, todo = set(), [start]
    while todo:
        f = todo.pop()
        if f in seen or f.suffix not in (".html", ".css", ".js") or not f.is_file() or f.stat().st_size > 400_000:
            continue
        seen.add(f)
        for ref in REF.findall(f.read_text(encoding="utf-8", errors="replace")):
            for base in (f.parent, start.parent):
                rel = os.path.relpath((base / ref).resolve(), LIB).replace(os.sep, "/")
                if rel in LATER["files"]:
                    fetch(rel)
                todo.append((base / ref).resolve())


def item(q: str) -> dict:
    cat = json.loads((LIB / "catalog.json").read_text(encoding="utf-8"))
    every = [i for s in cat["sections"].values() for i in s]
    hit = [i for i in every if q in (i["id"], i.get("slug"))]
    return hit[0] if hit else sys.exit(f'no piece called "{q}"; try: avl.py find {q}')


def lib(*args: str, **kw) -> subprocess.CompletedProcess:
    fetch_all(set(LATER["files"]) - set(LATER["heavy"]))  # lib.py asks the internet when the library is not whole
    return subprocess.run([sys.executable, str(SKILL / "scripts/lib.py"), *args], env={**os.environ, "AI_VIDEO_LIBRARY": str(LIB)}, **kw)


def ratings() -> dict:
    f = SKILL / "arabic/ratings.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def bring(i: dict) -> None:
    fetch_all(set(LATER["files"]) - set(LATER["heavy"]))
    rel = (i.get("path") or i.get("url") or "").lstrip("./")
    if rel in LATER["files"]:
        fetch(rel)
    if i["section"] == "themes":
        for r in LATER["files"]:
            if r.startswith(f"themes/styles/{i['slug']}/"):
                fetch(r)
    elif i["section"] in ("captions", "animations", "backgrounds", "starters"):
        needs(LIB / rel if rel.endswith(".html") else LIB / i["live"]["page"])


def arabic(page: pathlib.Path, home: pathlib.Path, mirror: bool = False) -> None:
    """Put the Arabic layer first in <head>."""
    to = home / "lib-assets/arabic/arabic.js"
    to.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SKILL / "arabic/arabic.js", to)
    s = page.read_text(encoding="utf-8")
    if "arabic/arabic.js" not in s:
        s, n = re.subn(r"(<head[^>]*>)", lambda m: f'{m[1]}\n<script src="{os.path.relpath(to, page.parent).replace(os.sep, "/")}"></script>', s, count=1)
        if not n:
            sys.exit(f"{page} has no <head>")
    s = re.sub(r"<html[^>]*>", '<html lang="ar" data-ar-mirror>' if mirror else '<html lang="ar">', s, count=1)
    page.write_text(s, encoding="utf-8")


def main() -> None:
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
    elif a[0] == "find":
        want = None
        if "--ar" in a:
            k = a.index("--ar"); want = a[k + 1]; del a[k:k + 2]
        r, text = ratings(), lib(*a, capture_output=True, text=True, encoding="utf-8").stdout
        notes = {i: v for i, v in r.items()}
        for block in re.split(r"\n(?=\S)", text):
            head = block.split("\n", 1)[0].strip()
            v = notes.get(head)
            if want and (not v or v[0] != want):
                continue
            print(block.rstrip() + (f"\n    Arabic: {v[0]}{' - ' + v[1] if v[1] else ''}" if v else ""))
    elif a[0] == "show":
        lib(*a)
        v = ratings().get(item(a[1])["id"])
        if v:
            print(f"Arabic: {v[0]}{' - ' + v[1] if v[1] else ''}")
    elif a[0] == "use":
        latin, mirror = "--latin" in a, "--mirror" in a
        a = [x for x in a if x not in ("--latin", "--mirror")]
        if len(a) < 3:
            sys.exit(__doc__)
        i = item(a[1])
        bring(i)
        r = lib("use", i["id"], a[2], capture_output=True, text=True, encoding="utf-8")
        print((r.stdout + r.stderr).strip())
        if r.returncode:
            sys.exit(r.returncode)
        to = pathlib.Path(r.stdout.strip().split("copied to", 1)[1].strip().split("\n")[0])
        if not latin and to.suffix == ".html":
            arabic(to, to.parent, mirror)
            v = ratings().get(i["id"], ["", ""])
            print("Arabic is on" + (f" ({v[0]}{': ' + v[1] if v[1] else ''})" if v[0] else ""))
    elif a[0] == "fetch" and len(a) > 1:
        if a[1] in ("music", "all"):
            fetch_all(r for r in LATER["files"] if a[1] == "all" or r.startswith("music/"))
        else:
            bring(item(a[1]))
        print("ready")
    elif a[0] == "render" and len(a) > 2:
        sys.exit(subprocess.run(["node", str(SKILL / "scripts/render.cjs"), *a[1:]]).returncode)
    else:
        lib(*a)


if __name__ == "__main__":
    main()
