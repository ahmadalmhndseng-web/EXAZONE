"""Old paintings, engravings, maps and museum photos that belong to everyone, from Wikimedia Commons (public domain and CC0 only).

  python archive.py <film's folder> find "octopus engraving" ["moon photograph" ...]     names, licences and sizes, and a sheet -> photos/_candidates.jpg
  python archive.py <film's folder> get <short name> "Exact file name.jpg" [width]       saves photos/<short name>.jpg and notes licence and link

Search in English, in the words of the picture's own century: "chromolithograph octopus", "Canaletto". Choose 2000 px or more.
The site limits fast requests, so there is a pause between them. It must be allowed in the network settings: commons.wikimedia.org, upload.wikimedia.org
"""
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np

API, AGENT = "https://commons.wikimedia.org/w/api.php?", {"User-Agent": "image-search-script/1.0"}
FREE = re.compile(r"public domain|\bcc0\b|\bpdm?\b|no restrictions", re.I)


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
        return r.read()


def ask(**q):
    url = API + urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist", **q})
    err = None
    for wait in (0, 10, 30):
        time.sleep(wait)
        try:
            r = json.loads(fetch(url))
            if "error" not in r:
                return r
            err = r["error"].get("info")
        except urllib.error.HTTPError as e:
            err = e
            if e.code not in (429, 500, 502, 503, 504):
                break
        except urllib.error.URLError as e:  # blocked, or no network: waiting does not help
            err = e
            break
    sys.exit(f"Wikimedia Commons did not answer: {err}\nIf the site is blocked, the person can allow commons.wikimedia.org and upload.wikimedia.org in the settings of the environment")


def value(i, k):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(i.get("extmetadata", {}).get(k, {}).get("value", ""))))).strip()


def free(i):
    """Only what may be used without conditions: public domain and CC0. CC BY and CC BY-SA are not."""
    lic = value(i, "LicenseShortName")
    return bool(FREE.search(lic)) and not re.search(r"\bby\b|\bsa\b|\bnc\b", lic, re.I)


def find(root, asked):
    pics = []
    for n, q in enumerate(asked):
        time.sleep(6 if n else 0)
        r = ask(generator="search", gsrsearch=f"filetype:bitmap haslicense:unrestricted {q}", gsrnamespace=6, gsrlimit=40, iiurlwidth=320)
        pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"])
        hits = [(p["title"][5:], p["imageinfo"][0]) for p in pages if p.get("imageinfo") and free(p["imageinfo"][0])]
        print(f"## {q}" + ("" if hits else "\n  nothing free found, try fewer or other words"))
        for t, i in hits:
            print(f"  {t} | {value(i, 'LicenseShortName')} | {i['width']}x{i['height']}")
        pics += [(t, i["thumburl"]) for t, i in hits[:12] if i.get("thumburl")]
    got = []
    for t, u in pics[:24]:
        try:
            im = cv2.imdecode(np.frombuffer(fetch(u), np.uint8), cv2.IMREAD_COLOR)
        except urllib.error.URLError:
            continue
        if im is not None:
            got.append((t, im))
        time.sleep(.3)
    if got:
        c = min(6, len(got))
        s = np.full((-(-len(got) // c) * 340, c * 300, 3), 34, np.uint8)
        for k, (t, im) in enumerate(got):
            f = min(284 / im.shape[1], 290 / im.shape[0])
            q = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            y, x = k // c * 340, k % c * 300
            s[y + 6:y + 6 + q.shape[0], x + (300 - q.shape[1]) // 2:][:, :q.shape[1]] = q
            cv2.putText(s, t.encode("ascii", "replace").decode()[:34], (x + 8, y + 326), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
        out = Path(root) / "photos" / "_candidates.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out), s, [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(f"Look at {out}")


def get(root, name, title, width=None):
    if not re.fullmatch(r"[\w-]+", name):
        sys.exit("Use a short name of letters and numbers")
    size = {"iiurlwidth": width} if width else {}
    p = next(iter(ask(titles="File:" + title, **size)["query"]["pages"].values()))
    if "imageinfo" not in p:
        sys.exit(f"There is no file called {title}")
    i = p["imageinfo"][0]
    if not free(i):
        sys.exit(f"{title} is '{value(i, 'LicenseShortName')}': it may not be used without conditions. Choose another picture")
    im = cv2.imdecode(np.frombuffer(fetch(i["thumburl"] if width and int(width) < i["width"] else i["url"]), np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f"{title} could not be read as a picture")
    f = min(1, 4000 / max(im.shape[:2]))
    im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else im
    here = Path(root) / "photos"
    here.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(here / f"{name}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 94])
    with open(here / "credits.txt", "a", encoding="utf-8") as c:
        c.write(f"{name}: {title} | {value(i, 'Artist')} | {value(i, 'LicenseShortName')} | https://commons.wikimedia.org/wiki/File:{urllib.parse.quote(title.replace(' ', '_'))}\n")
    print(f"{name}: {im.shape[1]}x{im.shape[0]}, {value(i, 'LicenseShortName')}" + ("  NOTE: small, use it only as a small thing" if max(im.shape[:2]) < 1200 else ""))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[1] == "find":
        find(a[0], a[2:])
    elif len(a) in (4, 5) and a[1] == "get":
        get(a[0], *a[2:])
    else:
        sys.exit(__doc__)
