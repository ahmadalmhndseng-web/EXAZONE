"""Download Google Fonts as local TTFs + write fonts/fonts.css (no CDN at render time).
Usage: python3 -I get_fonts.py <project> "Tajawal:400,800" "Lalezar:400" ...
Good Arabic display/body pairs: see references/design-system.md.
Requests go to fonts.googleapis.com / fonts.gstatic.com (sandbox proxy CA used if present).
"""
import os, re, ssl, sys, urllib.request
from pathlib import Path

CA = "/root/.ccr/ca-bundle.crt"
ctx = ssl.create_default_context(cafile=CA if os.path.exists(CA) else None)
root = Path(sys.argv[1]).resolve(); fdir = root / "fonts"; fdir.mkdir(parents=True, exist_ok=True)
css_path = fdir / "fonts.css"
css = css_path.read_text(encoding="utf-8") if css_path.exists() else ""

def get(url):
    # no browser UA on purpose: Google then serves one plain TTF per weight
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), context=ctx) as r:
        return r.read()

for spec in sys.argv[2:]:
    fam, _, ws = spec.partition(":")
    for w in (ws or "400").split(","):
        q = fam.strip().replace(" ", "+")
        sheet = get(f"https://fonts.googleapis.com/css2?family={q}:wght@{w}").decode()
        urls = re.findall(r"url\((https://[^)]+\.ttf)\)", sheet)
        if not urls:
            print("!! no ttf for", fam, w); continue
        name = f"{fam.strip().replace(' ', '')}-{w}.ttf"
        (fdir / name).write_bytes(get(urls[-1]))
        rule = f'@font-face {{ font-family: "{fam.strip()}"; font-weight: {w}; src: url("{name}") format("truetype"); }}'
        if rule not in css:
            css += rule + "\n"
        print("ok", name)
css_path.write_text(css, encoding="utf-8")
print("wrote", css_path)
