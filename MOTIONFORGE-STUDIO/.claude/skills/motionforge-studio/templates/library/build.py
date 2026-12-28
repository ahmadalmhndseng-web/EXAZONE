"""AI Video Library catalog builder.

Indexes self-contained live HTML/CSS/GSAP building blocks inside this repo:
  captions/               animated caption styles (caption.html + meta.json + poster.jpg)
  animations/components/  reusable animation packs (manifest.json + *.html + posters/)
  themes/styles/          complete visual themes (meta.json + THEME.md + theme.css + preview.html + previews/)
  backgrounds/            pure-code static & animated backgrounds (bg.html + meta.json + poster.jpg)
  assets/                 shared fonts/vendor + transparent graphic asset packs
  sfx/                    original code-synthesized sound effects (MP3 + generator script)
  music/                  AI-generated instrumental music tracks (MP3 + manifest.json)
  starters/<slug>/        complete runnable films with sound (index.html + meta.json + poster.jpg)
  skills/skills.json      list of agent skills that make videos (links only, the skills live in other repos)

Writes:
  catalog.json            machine-readable index (100% relative paths)
  data.js                 browser bundle for index.html (works over file:// and HTTPS)

Usage:
  python build.py
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import time
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
BARS = 96
OWN_SKILLS_REPO = "https://github.com/Aaryan6/skills"

SFX_CATEGORIES = [
    ("whoosh", ["whoosh", "woosh", "swoosh", "swish", "swipe", "zoom", "fade"]),
    ("pop", ["pop", "bubble", "boop"]),
    ("mouse-click", ["click", "tap", "glass-tap"]),
    ("typing", ["typing", "keyboard"]),
    ("notification", ["ding", "chime", "bling", "sparkle", "success", "nope"]),
    ("impact", ["impact", "hit", "thud", "slam", "boom"]),
    ("riser", ["riser", "reverse", "swell", "cymbal"]),
    ("glitch", ["glitch", "error"]),
    ("camera", ["shutter", "camera", "flash"]),
    ("paper", ["paper", "tape", "marker", "rip"]),
    ("ui", ["tick", "count"]),
    ("money", ["ka-ching", "cash", "coin"]),
    ("record-scratch", ["scratch", "rewind"]),
]


def categorize_sfx(stem: str) -> str:
    n = stem.lower()
    for cat, words in SFX_CATEGORIES:
        if any(w in n for w in words):
            return cat
    return "other"


def analyse_audio(p: Path, long: bool = False) -> dict:
    rate = 2000 if long else 16000
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True, timeout=60).stdout
    except Exception:
        return {"dur": 0, "peak": None, "wave": []}
    a = array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    n = len(a)
    if not n:
        return {"dur": 0, "peak": None, "wave": []}
    step = max(1, n // BARS)
    wave = []
    top = 0
    for i in range(0, min(n, step * BARS), step):
        m = max(abs(x) for x in a[i : i + step])
        wave.append(m)
        top = max(top, m)
    peak = round(20 * math.log10(top / 32768), 1) if top else -96.0
    wave = [round(v / top * 100) if top else 0 for v in wave]
    return {"dur": round(n / rate, 2), "peak": peak, "wave": wave}


def rel(p: Path) -> str:
    return p.resolve().relative_to(ROOT).as_posix()


def rel_url(p: Path | str) -> str:
    s = rel(p) if isinstance(p, Path) else p.replace("\\", "/")
    return quote(s, safe="/")


def made(p: Path) -> str:
    st = p.stat()
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(min(getattr(st, "st_birthtime", st.st_ctime), st.st_mtime)))


def nice(stem: str) -> str:
    s = re.sub(r"[_-]+", " ", stem)
    return re.sub(r"\s+", " ", s).strip()[:80]


def frame(html: Path) -> dict:
    """Canvas size of a piece, read from data-width / data-height on its stage (1080x1920 when absent)."""
    text = html.read_text(encoding="utf-8", errors="ignore")
    tag = re.search(r"<[^>]*\bdata-composition-id\b[^>]*>", text)
    size = {k: re.search(rf'\bdata-{k}=["\']?(\d+)', tag[0]) if tag else None for k in ("width", "height")}
    w = int(size["width"][1]) if size["width"] else 1080
    h = int(size["height"][1]) if size["height"] else 1920
    g = math.gcd(w, h) or 1
    return {"aspect": f"{w // g}:{h // g}", "width": w, "height": h}


def anim_types() -> dict:
    p = ROOT / "animations" / "types.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"types": [], "items": {}}


def caption_types() -> dict:
    p = ROOT / "captions" / "types.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"types": []}


def build_captions() -> list[dict]:
    cap_dir = ROOT / "captions"
    if not cap_dir.is_dir():
        return []
    items: list[dict] = []
    for mf in sorted(cap_dir.glob("*/meta.json")):
        cdir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        slug = m.get("slug") or cdir.name
        html_path = cdir / m.get("file", "caption.html")
        if not html_path.is_file():
            continue
        html_rel = rel(html_path)
        poster_p = cdir / m.get("poster", "poster.jpg")
        poster_rel = rel(poster_p) if poster_p.is_file() else None
        dur = float(m.get("duration", 3.2))
        items.append({
            "id": m.get("id") or ("cap-" + slug),
            "section": "captions",
            "slug": slug,
            "title": m.get("title") or nice(slug),
            "style": m.get("style", "word-pop"),
            "motion": m.get("motion", ""),
            "where": m.get("where", "speaker"),
            "theme": m.get("theme"),
            "from": m.get("from", "Standalone"),
            "path": html_rel,
            "url": rel_url(html_rel),
            "poster": rel_url(poster_rel) if poster_rel else None,
            **frame(html_path),
            "dur": dur,
            "palette": m.get("palette", []),
            "fonts": m.get("fonts", []),
            "bestFor": m.get("bestFor", ""),
            "desc": m.get("desc") or m.get("bestFor", ""),
            "tags": m.get("tags", []),
            "added": m.get("added") or min(made(p) for p in cdir.rglob("*") if p.is_file()),
            "live": {"page": rel_url(html_rel), "a": 0, "b": dur, "via": "caption"},
        })
    return items


def build_animations() -> list[dict]:
    comp_root = ROOT / "animations" / "components"
    if not comp_root.is_dir():
        return []
    items: list[dict] = []
    cfg = anim_types()
    for mf in sorted(comp_root.glob("*/manifest.json")):
        pack_dir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        pack_name = m.get("pack", nice(pack_dir.name))
        pack_theme = m.get("theme")
        for c in m.get("components", []):
            html_path = pack_dir / c["file"]
            if not html_path.is_file():
                continue
            html_rel = rel(html_path)
            poster_p = pack_dir / "posters" / f"{c['slug']}.jpg"
            poster_rel = rel(poster_p) if poster_p.is_file() else None
            dur = float(c.get("duration", 3.0))
            slug = c["slug"]
            known = cfg.get("items", {}).get(slug, [None, None])
            tags = [t.lower() for t in c.get("tags", [])]
            words = tags + slug.lower().split("-")
            guess = next((t["id"] for w in words for t in cfg.get("types", []) if w in t.get("words", [])), "object")
            speaker = {"talking-head", "behind-subject", "speaker", "pip", "side-panel"} & set(tags)
            items.append({
                "id": "anim-" + slug,
                "section": "animations",
                "slug": slug,
                "title": c["title"],
                "from": pack_name,
                "theme": pack_theme,
                "path": html_rel,
                "url": rel_url(html_rel),
                "poster": rel_url(poster_rel) if poster_rel else None,
                **frame(html_path),
                "dur": dur,
                "desc": c.get("whenToUse", ""),
                "tags": c.get("tags", []),
                "type": c.get("type") or known[0] or guess,
                "where": c.get("where") or known[1] or ("speaker" if speaker else "full"),
                "added": made(html_path),
                "live": {"page": rel_url(html_rel), "a": 0, "b": dur, "via": "component"},
            })
    return items


def build_themes() -> list[dict]:
    themes_dir = ROOT / "themes" / "styles"
    if not themes_dir.is_dir():
        return []
    items: list[dict] = []
    for mf in sorted(themes_dir.glob("*/meta.json")):
        tdir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        pdir = tdir / "previews"
        prevs = [rel(p) for p in sorted(pdir.iterdir()) if p.is_file() and p.suffix.lower() in IMAGE_EXT] if pdir.is_dir() else []
        ph = tdir / "preview.html"
        preview_rel = rel(ph) if ph.is_file() else None
        css_rel = rel(tdir / "theme.css") if (tdir / "theme.css").is_file() else None
        spec_p = tdir / "THEME.md"
        spec_rel = rel(spec_p) if spec_p.is_file() else None
        spec_text = spec_p.read_text(encoding="utf-8", errors="ignore").strip() if spec_p.is_file() else ""
        theme_files = []
        for f in sorted(tdir.iterdir()):
            if f.is_file() and f.name not in ("preview.html", "meta.json"):
                theme_files.append(rel(f))
            elif f.is_dir() and f.name == "assets":
                for af in sorted(f.rglob("*")):
                    if af.is_file():
                        theme_files.append(rel(af))
        items.append({
            "id": m["id"],
            "section": "themes",
            "slug": m.get("slug") or tdir.name,
            "title": m["title"],
            "bestFor": m.get("bestFor", ""),
            "desc": m.get("desc", ""),
            "palette": m.get("palette", []),
            **(frame(ph) if preview_rel else {k: m[k] for k in ("aspect", "width", "height") if k in m}),
            # Coming-soon themes ("pro" in meta.json): only the facts, stills and a hosted film are here. The code is not in this repo.
            **({"pro": True, "video": m["video"], "includes": m.get("includes", []), "dur": m.get("duration", 0)} if m.get("pro") else {}),
            "path": preview_rel or spec_rel,
            "spec": spec_rel,
            "specText": spec_text,
            "css": css_rel,
            "files": theme_files,
            "live": {"page": rel_url(preview_rel), "a": 0, "b": 0, "via": "theme"} if preview_rel else None,
            "previews": [rel_url(p) for p in prevs],
            "how": m.get("how", ""),
            "tags": m.get("tags", []),
            "added": m.get("added") or min(made(p) for p in tdir.rglob("*") if p.is_file()),
        })
    return items


def build_backgrounds() -> list[dict]:
    bg_dir = ROOT / "backgrounds"
    if not bg_dir.is_dir():
        return []
    items: list[dict] = []
    for mf in sorted(bg_dir.glob("*/meta.json")):
        bdir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        slug = m.get("slug") or bdir.name
        html_path = bdir / m.get("file", "bg.html")
        if not html_path.is_file():
            continue
        html_rel = rel(html_path)
        poster_p = bdir / m.get("poster", "poster.jpg")
        poster_rel = rel(poster_p) if poster_p.is_file() else None
        items.append({
            "id": m.get("id") or ("bg-" + slug),
            "section": "backgrounds",
            "slug": slug,
            "title": m.get("title") or nice(slug),
            "kind": m.get("kind", "static"),
            "aspect": m.get("aspect", "9:16 (responsive)"),
            "path": html_rel,
            "url": rel_url(html_rel),
            "poster": rel_url(poster_rel) if poster_rel else None,
            "bestFor": m.get("bestFor", ""),
            "desc": m.get("desc", ""),
            "palette": m.get("palette", []),
            "tags": m.get("tags", []),
            "added": m.get("added") or min(made(p) for p in bdir.rglob("*") if p.is_file()),
            "live": {"page": rel_url(html_rel), "a": 0, "b": 0, "via": "background"},
        })
    return items


def build_assets() -> list[dict]:
    asset_dir = ROOT / "assets"
    if not asset_dir.is_dir():
        return []
    items: list[dict] = []
    for mf in sorted(asset_dir.glob("*/manifest.json")):
        pdir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        pack_label = m.get("pack") or nice(pdir.name)
        for entry in m.get("items", []):
            fpath = pdir / entry["file"]
            if not fpath.is_file():
                continue
            slug = entry.get("slug") or fpath.stem
            file_rel = rel(fpath)
            items.append({
                "id": entry.get("id") or ("asset-" + slug),
                "section": "assets",
                "slug": slug,
                "pack": pack_label,
                "from": pack_label,
                "title": entry.get("title") or nice(slug),
                "path": file_rel,
                "url": rel_url(file_rel),
                "poster": rel_url(file_rel),
                "bestFor": entry.get("bestFor", ""),
                "desc": entry.get("desc", ""),
                "tags": entry.get("tags", []),
                "added": entry.get("added") or made(fpath),
            })
    return items


def build_sfx() -> list[dict]:
    sfx_dir = ROOT / "sfx"
    if not sfx_dir.is_dir():
        return []
    files = sorted(p for p in sfx_dir.rglob("*") if p.is_file() and p.suffix.lower() in AUDIO_EXT)
    if not files:
        return []
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        infos = list(ex.map(analyse_audio, files))
    items: list[dict] = []
    for p, a in zip(files, infos):
        rp = rel(p)
        pack = nice(p.parent.name) if p.parent != sfx_dir else "Synth"
        slug = p.stem.lower()
        cat = categorize_sfx(slug)
        items.append({
            "id": "sfx-" + slug,
            "section": "sfx",
            "slug": slug,
            "title": nice(p.stem).title(),
            "category": cat,
            "pack": "Synthesized (" + pack + ")",
            "from": "Synthesized",
            "path": rp,
            "url": rel_url(rp),
            "dur": a["dur"],
            "peak": a["peak"],
            "wave": a["wave"],
            "desc": "Original code-synthesized sound effect (zero external samples).",
            "tags": ["sfx", "synthesized", cat],
            "added": made(p),
        })
    return items


def build_music() -> list[dict]:
    music_dir = ROOT / "music"
    if not music_dir.is_dir():
        return []
    mf_path = music_dir / "manifest.json"
    manifest = json.loads(mf_path.read_text(encoding="utf-8")) if mf_path.is_file() else {}
    files = sorted(p for p in music_dir.rglob("*") if p.is_file() and p.suffix.lower() in AUDIO_EXT)
    if not files:
        return []
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        infos = list(ex.map(lambda p: analyse_audio(p, long=True), files))
    items: list[dict] = []
    for p, a in zip(files, infos):
        rp = rel(p)
        m = manifest.get(rp, {})
        slug = m.get("slug") or p.stem.lower()
        mood = m.get("mood") or "instrumental"
        items.append({
            "id": m.get("id") or ("mus-" + slug),
            "section": "music",
            "slug": slug,
            "title": m.get("title") or nice(p.stem).title(),
            "category": mood,
            "pack": "AI Instrumental",
            "from": "AI Instrumental",
            "path": rp,
            "url": rel_url(rp),
            "dur": a["dur"],
            "peak": a["peak"],
            "wave": a["wave"],
            "prompt": m.get("prompt", ""),
            "desc": "AI-generated instrumental music bed ready for short-form edits.",
            "tags": m.get("tags") or ["ai-generated", mood],
            "added": made(p),
        })
    return items


def build_starters() -> list[dict]:
    """Complete films: every scene, cut and sound in one page with one CONFIG."""
    items: list[dict] = []
    for mf in sorted((ROOT / "starters").glob("*/meta.json")):
        sdir = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        slug = m.get("slug") or sdir.name
        html_path = sdir / m.get("file", "index.html")
        if not html_path.is_file():
            continue
        html_rel = rel(html_path)
        poster_p = sdir / m.get("poster", "poster.jpg")
        dur = float(m["duration"])
        items.append({
            "id": m.get("id") or ("starter-" + slug),
            "section": "starters",
            "slug": slug,
            "title": m.get("title") or nice(slug),
            "from": "Starter film",
            "theme": m.get("theme"),
            "path": html_rel,
            "url": rel_url(html_rel),
            "poster": rel_url(poster_p) if poster_p.is_file() else None,
            **frame(html_path),
            "dur": dur,
            "audio": m.get("audio", bool(re.search(r"<audio\b", html_path.read_text(encoding="utf-8")))),  # set it when a script adds the sound
            "ask": m.get("ask"),
            "bestFor": m.get("bestFor", ""),
            "desc": m.get("desc", ""),
            "palette": m.get("palette", []),
            "tags": m.get("tags", []),
            "added": m.get("added") or made(html_path),
            "live": {"page": rel_url(html_rel), "a": 0, "b": dur, "via": "starter"},
        })
    return items


def skill_types() -> list[dict]:
    p = ROOT / "skills" / "skills.json"
    return json.loads(p.read_text(encoding="utf-8")).get("types", []) if p.exists() else []


def build_skills() -> list[dict]:
    """Agent skills shown on the site. They live in other repos, so they are links, not library pieces."""
    p = ROOT / "skills" / "skills.json"
    if not p.is_file():
        return []
    listed = json.loads(p.read_text(encoding="utf-8"))
    known = {t["id"] for t in skill_types()}
    items: list[dict] = []
    for group in ("own", "community"):
        for s in listed.get(group, []):
            if group == "own":
                s = {"author": "Aaryan", "repo": OWN_SKILLS_REPO, "folder": s["slug"], "license": "MIT", **s}
            missing = [k for k in ("slug", "title", "author", "repo", "desc", "needs", "license", "try", "types") if not s.get(k)]
            if group == "community" and not s.get("tested"):
                missing.append("tested")
            if missing:
                raise SystemExit(f"skills/skills.json: {s.get('slug', '?')} is missing {', '.join(missing)}")
            unknown = [t for t in s["types"] if t not in known]
            if unknown:
                raise SystemExit(f"skills/skills.json: {s['slug']} has unknown types: {', '.join(unknown)}")
            if not s["repo"].startswith("https://"):
                raise SystemExit(f"skills/skills.json: {s['slug']} needs an https:// repo link")
            preview = s.get("preview")
            if preview and not (ROOT / preview).is_file():
                raise SystemExit(f"skills/skills.json: {s['slug']} preview not found: {preview}")
            folder = s.get("folder", "")
            items.append({
                "id": "skill-" + s["slug"],
                "section": "skills",
                "group": group,
                "slug": s["slug"],
                "title": s["title"],
                "author": s["author"],
                "repo": s["repo"],
                "folder": folder,
                "url": f"{s['repo']}/tree/{s.get('branch', 'main')}/{folder}" if folder else s["repo"],
                "poster": rel_url(preview) if preview else None,
                "desc": s["desc"],
                "needs": s["needs"],
                "license": s["license"],
                "try": s["try"],
                "tested": s.get("tested"),
                "theme": s.get("theme"),
                "types": s["types"],
                "tags": s.get("tags", []),
            })
    return items


def main() -> None:
    t0 = time.time()
    sections = {
        "captions": build_captions(),
        "animations": build_animations(),
        "themes": build_themes(),
        "backgrounds": build_backgrounds(),
        "assets": build_assets(),
        "sfx": build_sfx(),
        "music": build_music(),
        "starters": build_starters(),
    }
    catalog = {
        "name": "AI Video Library",
        "built": time.strftime("%Y-%m-%d %H:%M"),
        "types": [{k: t.get(k, "") for k in ("id", "label", "hint", "search")} for t in anim_types().get("types", [])],
        "captionStyles": [{k: t.get(k, "") for k in ("id", "label", "hint", "search")} for t in caption_types().get("types", [])],
        "skillTypes": skill_types(),
        "sections": sections,
        "skills": build_skills(),
    }
    total = sum(len(v) for v in sections.values())
    (ROOT / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    (ROOT / "data.js").write_text("window.AI_VIDEO_LIBRARY = " + json.dumps(catalog, ensure_ascii=False) + ";\n", encoding="utf-8")
    counts = ", ".join(f"{len(v)} {k}" for k, v in sections.items())
    print(f"AI Video Library built: {total} items ({counts}) + {len(catalog['skills'])} linked skills in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
