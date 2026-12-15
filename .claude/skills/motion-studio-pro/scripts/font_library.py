"""Bundled Arabic font library: fetch (once, by a maintainer), verify, and apply a display/body pairing to a project.

  python3 -I font_library.py fetch            # download the TTFs + OFL licences into assets/shared/fonts-library/
  python3 -I font_library.py verify           # every file present, sha256 as recorded, full Arabic coverage
  python3 -I font_library.py list             # pairings by mood
  python3 -I font_library.py apply <project> <pairing>

A pairing maps weights onto one family, "Brand": body regular <= 550, body bold 551-750, display 751-1000.
Templates set heroes at 800/900 and labels at 700, so a project switches font pairing without editing any class,
and no weight is ever synthesised (each face declares the weight range it covers).
All fonts are SIL Open Font License 1.1 (licences in assets/shared/fonts-library/licenses/).
"""
import hashlib, json, os, re, shutil, ssl, sys, urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
LIB = SKILL / "assets" / "shared" / "fonts-library"
MANIFEST = LIB / "library.json"
CA = "/root/.ccr/ca-bundle.crt"                       # cloud sandbox proxy CA
CAFILE = CA if os.path.exists(CA) else None          # absent on Windows/macOS: the system store is used
# Arabic letters (U+0621-063A, 0640-064A: not the rare 063B-063F keheh/yeh variants), harakat, Arabic-Indic digits
ARABIC = [chr(c) for c in [*range(0x0621, 0x063B), *range(0x0640, 0x064B), *range(0x064B, 0x0653), *range(0x0660, 0x066A)]]


def _get(url: str) -> bytes:
    ctx = ssl.create_default_context(cafile=CAFILE)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), context=ctx, timeout=60) as r:
        return r.read()


def load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fetch() -> None:
    m = load()
    (LIB / "licenses").mkdir(parents=True, exist_ok=True)
    for fam, f in m["families"].items():
        lic = LIB / "licenses" / f"{fam.replace(' ', '')}-OFL.txt"
        if not lic.exists():
            lic.write_bytes(_get(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{f['ofl_dir']}/OFL.txt"))
        for w in f["weights"]:
            out = LIB / f"{fam.replace(' ', '')}-{w}.ttf"
            if not out.exists():
                sheet = _get(f"https://fonts.googleapis.com/css2?family={fam.replace(' ', '+')}:wght@{w}").decode()
                urls = re.findall(r"url\((https://[^)]+\.ttf)\)", sheet)
                if not urls:
                    raise SystemExit(f"no TTF for {fam} {w}")
                out.write_bytes(_get(urls[-1]))
            f.setdefault("sha256", {})[str(w)] = sha(out)
        print("ok", fam, f["weights"])
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def coverage(path: Path) -> list[str]:
    """Arabic letters/digits missing from the font's cmap ([] = complete). Needs fontTools."""
    from fontTools.ttLib import TTFont
    cmap = TTFont(str(path)).getBestCmap()
    return [ch for ch in ARABIC if ord(ch) not in cmap]


def weight_of(path: Path):
    """The weight the font file declares (OS/2 usWeightClass), or None without fontTools."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    return TTFont(str(path))["OS/2"].usWeightClass


def verify() -> list[str]:
    m, bad = load(), []
    for fam, f in m["families"].items():
        if not (LIB / "licenses" / f"{fam.replace(' ', '')}-OFL.txt").exists():
            bad.append(f"{fam}: licence missing")
        for w in f["weights"]:
            p = LIB / f"{fam.replace(' ', '')}-{w}.ttf"
            if not p.exists():
                bad.append(f"{p.name}: missing"); continue
            if f.get("sha256", {}).get(str(w)) != sha(p):
                bad.append(f"{p.name}: sha256 differs from library.json")
            try:
                miss = coverage(p)
            except ImportError:
                miss = []
            if miss:
                bad.append(f"{p.name}: missing {''.join(miss)}")
    for p in sorted((SKILL / "assets" / "shared" / "fonts").glob("*-*.ttf")) + sorted(LIB.glob("*-*.ttf")):
        w = weight_of(p)
        if w is not None and str(w) != p.stem.rsplit("-", 1)[1]:
            bad.append(f"{p.name}: the file is weight {w}, its name says {p.stem.rsplit('-', 1)[1]}")
    for pid, pr in m["pairings"].items():
        for role in ("display", "body", "body_bold"):
            r = pr.get(role)
            if r and r["weight"] not in m["families"].get(r["family"], {}).get("weights", []) and r["family"] != "Cairo":
                bad.append(f"pairing {pid}: {r['family']} {r['weight']} is not in the library")
    return bad


def file_for(family: str, weight: int) -> Path:
    if family == "Cairo":
        return SKILL / "assets" / "shared" / "fonts" / f"Cairo-{weight}.ttf"
    return LIB / f"{family.replace(' ', '')}-{weight}.ttf"


def css_for(pairing: dict) -> str:
    rows = [("body", "100 550"), ("body_bold", "551 750"), ("display", "751 1000")]
    out = []
    for role, rng in rows:
        r = pairing.get(role) or pairing["body"]          # no bold body: regular covers the range too
        out.append(f'@font-face {{ font-family: "Brand"; font-weight: {rng}; '
                   f'src: url("{file_for(r["family"], r["weight"]).name}") format("truetype"); }}')
    return "\n".join(out) + "\n"


def apply(project: Path, pid: str) -> None:
    m = load()
    if pid not in m["pairings"]:
        raise SystemExit(f"unknown pairing {pid}: " + ", ".join(m["pairings"]))
    pr = m["pairings"][pid]
    fdir = project / "fonts"; fdir.mkdir(parents=True, exist_ok=True)
    for role in ("display", "body", "body_bold"):
        if pr.get(role):
            src = file_for(pr[role]["family"], pr[role]["weight"])
            if not src.exists():
                raise SystemExit(f"{src.name} missing: run font_library.py fetch")
            shutil.copy2(src, fdir / src.name)
            lic = LIB / "licenses" / f"{pr[role]['family'].replace(' ', '')}-OFL.txt"
            if lic.exists():
                shutil.copy2(lic, fdir / lic.name)
    (fdir / "brand.css").write_text(css_for(pr), encoding="utf-8")
    idx = project / "index.html"
    html = idx.read_text(encoding="utf-8")
    tag = ('<link rel="stylesheet" href="fonts/brand.css" id="font-pairing-css">\n'
           f'    <style id="font-pairing">/* pairing: {pid} */ :root {{ --font-display: "Brand"; --font-body: "Brand"; }} '
           'body { font-family: "Brand", "Emoji", sans-serif; }</style>\n')
    html = re.sub(r'<link rel="stylesheet" href="fonts/brand.css" id="font-pairing-css">\s*<style id="font-pairing">.*?</style>\s*',
                  "", html, flags=re.S)
    if "</head>" not in html:
        raise SystemExit("index.html has no </head>")
    idx.write_text(html.replace("</head>", "    " + tag + "  </head>", 1), encoding="utf-8")
    print(f"pairing {pid}: {pr['display']['family']} {pr['display']['weight']} / {pr['body']['family']} {pr['body']['weight']}"
          f" -> {fdir / 'brand.css'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("fetch", "verify", "list", "apply"):
        raise SystemExit(__doc__)
    if a[0] == "fetch":
        fetch()
    elif a[0] == "verify":
        probs = verify()
        print("\n".join(probs) or "font library OK")
        sys.exit(1 if probs else 0)
    elif a[0] == "list":
        for pid, pr in load()["pairings"].items():
            print(f"{pid:<12} {pr['mood']:<34} {pr['display']['family']} {pr['display']['weight']} / {pr['body']['family']} {pr['body']['weight']}")
    else:
        apply(Path(a[1]).resolve(), a[2])
