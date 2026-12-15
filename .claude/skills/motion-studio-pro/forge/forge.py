"""MOTIONFORGE: the data + control layer of the motion-studio-pro skill.

One cross-platform entry point (Linux, macOS, Windows 11). Only pathlib and list-form
subprocess calls; no shell, no bash. Run with any Python 3.10+:

    python  forge/forge.py doctor [--record]          # tools, packages, providers (never prints secrets)
    python  forge/forge.py scan                       # register projects that have no record yet (never overwrites)
    python  forge/forge.py validate                   # every record + DECISIONS.md against the schemas
    python  forge/forge.py db build [--out PATH]      # rebuild the SQLite index from the JSON records
    python  forge/forge.py db export [--out PATH]     # one JSON bundle of everything
    python  forge/forge.py audio <project>            # run the project's pinned audio engine
    python  forge/forge.py verify-engines [ids...]    # regenerate audio in a temp copy, compare to the golden hash
    python  forge/forge.py qa <project> <video> [--record] [--cols 6] [--every 0.5]

Source of truth: forge/data/**/*.json (one record per file, kind given by its "schema" field)
and forge/DECISIONS.md. forge/db/forge.sqlite is a derived index (rebuilt, not committed).
"""
from __future__ import annotations

import argparse, datetime as dt, hashlib, json, math, os, platform, re, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

FORGE = Path(__file__).resolve().parent
SKILL = FORGE.parent
REPO = Path(os.environ.get("FORGE_REPO") or SKILL.parents[2]).resolve()
SCHEMAS = FORGE / "schemas"
DATA = FORGE / "data"
DECISIONS = FORGE / "DECISIONS.md"
DB_DEFAULT = FORGE / "db" / "forge.sqlite"
SECRET_RE = re.compile(r"(?i)(api[_-]?key|token|secret|password|credential|authorization)")
KIND_DIR = {"project": "projects", "task": "tasks", "agent": "agents", "reference": "references",
            "video_analysis": "video_analysis", "motion_signature": "motion_signatures", "keyframe_spec": "keyframe_specs",
            "camera_signature": "camera_signatures", "transition_preset": "transition_presets",
            "creative_style": "creative_styles", "knowledge_candidate": "knowledge/candidates",
            "approved_knowledge": "knowledge/approved", "quality_report": "quality_reports",
            "provider_usage": "provider_usage", "production_history": "history",
            "environment_snapshot": "environment", "generated_asset": "assets"}
REFS = FORGE / "refs" / "files"        # copies of user-supplied references (git-ignored: third-party media is never committed)
ANALYSIS = FORGE / "analysis"          # keyframe sheets + curves per analysis (git-ignored, rebuildable)
EXT_KIND = {**{e: "video" for e in (".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi")},
            **{e: "image" for e in (".png", ".jpg", ".jpeg", ".webp", ".gif")},
            **{e: "audio" for e in (".mp3", ".wav", ".m4a", ".aac", ".ogg")}, ".pdf": "pdf"}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def rel(p: Path) -> str:
    """Repo-relative POSIX path: the same string on Linux and Windows."""
    return Path(p).resolve().relative_to(REPO).as_posix()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- schemas
def schema_store() -> dict:
    return {read_json(p)["$id"]: read_json(p) for p in sorted(SCHEMAS.glob("*.schema.json"))}


def validator_for(kind: str):
    from jsonschema import Draft202012Validator, FormatChecker
    from referencing import Registry, Resource
    store = schema_store()
    reg = Registry().with_resources([(k, Resource.from_contents(v)) for k, v in store.items()])
    sch = read_json(SCHEMAS / f"{kind}.schema.json")
    return Draft202012Validator(sch, registry=reg, format_checker=FormatChecker())


_VCACHE: dict = {}


def validate_record(rec: dict) -> list[str]:
    tag = rec.get("schema", "") if isinstance(rec, dict) else ""
    kind = tag.split("/")[0]
    if not (SCHEMAS / f"{kind}.schema.json").exists():
        return [f"unknown or missing schema tag {tag!r}"]
    v = _VCACHE.get(kind) or _VCACHE.setdefault(kind, validator_for(kind))
    errs = [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in v.iter_errors(rec)]
    errs += [f"credential-like key {k!r}" for k in _walk_keys(rec) if SECRET_RE.search(k)]
    return errs


def _walk_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk_keys(v)


def iter_records(root: Path = DATA):
    for p in sorted(root.rglob("*.json")):
        yield p, read_json(p)


# ---------------------------------------------------------------- decisions log
FIELD = re.compile(r"^- \*\*(\w+):\*\*\s*(.*)$")


def parse_decisions(text: str | None = None) -> list[dict]:
    text = DECISIONS.read_text(encoding="utf-8") if text is None else text
    out = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        head, *lines = block.strip().splitlines()
        m = re.match(r"(D-\d{3})\s+[—-]\s+(.+)$", head.strip())
        if not m:
            continue
        rec = {"schema": "decision/1", "id": m.group(1), "title": m.group(2).strip()}
        key = None
        for ln in lines:
            f = FIELD.match(ln)
            if f:
                key = f.group(1).lower()
                rec[key] = f.group(2).strip()
            elif key and ln.strip() and not ln.startswith("#"):
                rec[key] += " " + ln.strip()
        out.append(rec)
    return out


# ---------------------------------------------------------------- doctor
def _ver(cmd: list[str]) -> str | None:
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=60)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else "present"
    except Exception as e:  # noqa: BLE001
        return f"present (error: {type(e).__name__})"


def _pkg(name: str) -> str | None:
    from importlib import metadata
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


HINTS = {   # install hints only; forge never installs anything by itself
    "ffmpeg": {"windows": "winget install Gyan.FFmpeg", "linux": "sudo apt install ffmpeg", "macos": "brew install ffmpeg"},
    "ffprobe": {"windows": "comes with Gyan.FFmpeg", "linux": "comes with ffmpeg", "macos": "comes with ffmpeg"},
    "node": {"windows": "winget install OpenJS.NodeJS.LTS", "linux": "install Node.js 20+ (nodesource or nvm)", "macos": "brew install node"},
    "git": {"windows": "winget install Git.Git", "linux": "sudo apt install git", "macos": "xcode-select --install"},
}


def platform_name() -> str:
    return {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}.get(platform.system(), "other")


def doctor(online: bool = False) -> dict:
    """environment_snapshot/1 record: tools, packages, every provider's verified status, missing pieces."""
    import providers as P
    pol = P.load_policy()
    tools = {"python": platform.python_version(), "ffmpeg": _ver(["ffmpeg", "-version"]),
             "ffprobe": _ver(["ffprobe", "-version"]), "node": _ver(["node", "--version"]),
             "npx": "present" if shutil.which("npx") else None, "git": _ver(["git", "--version"])}
    pkgs = {n: _pkg(n) for n in ["numpy", "edge-tts", "jsonschema", "referencing", "pillow", "certifi", "scipy",
                                 "opencv-python", "faster-whisper"]}
    t = now(); plat = platform_name()
    snap = {"schema": "environment_snapshot/1", "id": f"{plat}-{t[:10]}", "os": f"{platform.system()} {platform.release()}",
            "platform": plat, "checked_at": t, "tools": tools, "packages": pkgs,
            "providers": {}, "missing": []}
    for pid in pol["providers"]:
        pr = P.probe(pid, online, pol)
        snap["providers"][pid] = {"status": pr.status, "detail": pr.detail, "online": pr.online}
    if online:
        hosts = sorted({h for m in pol["providers"].values() for h in m.get("hosts", [])})
        snap["network"] = {"probed": True, "hosts": {}}
        for h in hosts:
            ok, why = P.http_reachable(h)
            snap["network"]["hosts"][h] = {"reachable": ok, "detail": why}
    for k in ("ffmpeg", "ffprobe", "node", "git"):
        if not tools[k]:
            snap["missing"].append(f"{k}: {HINTS[k].get(plat, '')}")
    for k in ("numpy", "edge-tts", "jsonschema", "referencing"):
        if not pkgs[k]:
            snap["missing"].append(f"{k}: python -m pip install {k}")
    return snap


# ---------------------------------------------------------------- projects
def project_dirs() -> list[Path]:
    return sorted(p.parent for p in REPO.glob("*/hyperframes.json"))


def git_tracked(path: Path) -> bool:
    if not shutil.which("git"):
        return False
    r = subprocess.run(["git", "ls-files", "--error-unmatch", rel(path)], cwd=REPO, capture_output=True)
    return r.returncode == 0


def probe(video: Path) -> dict:
    if not shutil.which("ffprobe"):
        return {}
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True)
    if r.returncode:
        return {}
    j = json.loads(r.stdout)
    out = {"duration_s": round(float(j.get("format", {}).get("duration", 0)), 3)}
    for s in j.get("streams", []):
        if s.get("codec_type") == "video":
            n, d = (s.get("r_frame_rate") or "0/1").split("/")
            out.update(width=s.get("width"), height=s.get("height"), fps=round(int(n) / max(int(d), 1), 3),
                       video_codec=s.get("codec_name"))
        elif s.get("codec_type") == "audio":
            out["audio_codec"] = s.get("codec_name")
    return out


def loudness(video: Path) -> dict:
    if not shutil.which("ffmpeg"):
        return {}
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return {}
    j = json.loads(m.group(0))
    return {"integrated_lufs": float(j["input_i"]), "true_peak_dbtp": float(j["input_tp"]), "lra": float(j["input_lra"])}


def events(pdir: Path) -> dict:
    p = pdir / "events.js"
    if not p.exists():
        return {}
    m = re.search(r"\{.*\}", p.read_text(encoding="utf-8"), re.S)
    return json.loads(m.group(0)) if m else {}


def project_record_path(pid: str) -> Path:
    return DATA / "projects" / f"{pid}.json"


def load_project(pid: str) -> dict | None:
    p = project_record_path(pid)
    return read_json(p) if p.exists() else None


def build_project_record(pdir: Path) -> dict:
    ev = events(pdir)
    html = (pdir / "index.html").read_text(encoding="utf-8") if (pdir / "index.html").exists() else ""
    w = re.search(r'data-width="(\d+)"', html); h = re.search(r'data-height="(\d+)"', html)
    W, H = (int(w.group(1)), int(h.group(1))) if w and h else (1080, 1920)
    g = math.gcd(W, H); aspect = f"{W // g}:{H // g}"
    rec = {"schema": "project/1", "id": pdir.name, "name": pdir.name, "path": rel(pdir),
           "status": "delivered" if list((pdir / "renders").glob("*.mp4")) else "draft",
           "aspect": aspect if aspect in ("9:16", "1:1", "4:5", "16:9") else "9:16", "width": W, "height": H,
           "language": "ar", "dimension": "3d" if (pdir / "lib" / "three").exists() else "2d",
           "engines": {}, "renders": [], "created_at": now()}
    if "duration" in ev:
        rec["duration_s"] = ev["duration"]
    if ev.get("mood"):
        rec["mood"] = ev["mood"]
    legacy = pdir / "tools" / "make_audio.py"
    mix = pdir / "audio" / "mix.wav"
    if legacy.exists():
        eng = {"kind": "legacy", "path": rel(legacy), "sha256": sha256(legacy),
               "note": "Frozen original engine: reproduces the delivered audio bit-for-bit. Do not edit; new work uses the canonical engine."}
        if mix.exists() and git_tracked(mix):
            eng.update(golden_output=rel(mix), golden_sha256=sha256(mix))
        rec["engines"]["audio"] = eng
    elif (pdir / "events.js").exists():
        rec["engines"]["audio"] = {"kind": "canonical", "path": rel(SKILL / "scripts" / "make_audio.py")}
    for k, f in (("voice", "make_vo.py"), ("mix", "mix_vo.py")):
        lp = pdir / "tools" / f
        if lp.exists():
            rec["engines"][k] = {"kind": "legacy", "path": rel(lp), "sha256": sha256(lp),
                                 "note": "Frozen original; superseded by the skill's scripts/" + f}
        elif (pdir / "vo_script.json").exists():
            rec["engines"][k] = {"kind": "canonical", "path": rel(SKILL / "scripts" / f)}
    for v in sorted((pdir / "renders").glob("*.mp4")):
        r = {"path": rel(v), "sha256": sha256(v), "tracked_in_git": git_tracked(v)}
        r.update({k: v2 for k, v2 in probe(v).items() if k in ("fps", "duration_s", "width", "height")})
        r.update({k: v2 for k, v2 in loudness(v).items() if k in ("integrated_lufs", "true_peak_dbtp")})
        rec["renders"].append(r)
    return rec


# ---------------------------------------------------------------- audio engines
def materialize(eng: dict, workdir: Path) -> Path:
    """Path of the exact engine script to run. canonical_at_commit is read from git into workdir."""
    if eng["kind"] == "canonical_at_commit":
        if not shutil.which("git"):
            raise SystemExit("git is needed to run an engine pinned at a commit")
        r = subprocess.run(["git", "show", f"{eng['commit']}:{eng['path']}"], cwd=REPO, capture_output=True)
        if r.returncode:
            raise SystemExit(f"cannot read {eng['path']} at {eng['commit']}: {r.stderr.decode(errors='replace')}")
        out = workdir / f"engine_{eng['commit'][:10]}_{Path(eng['path']).name}"
        out.write_bytes(r.stdout)
        return out
    script = REPO / eng["path"] if eng.get("path") else SKILL / "scripts" / "make_audio.py"
    if eng["kind"] == "legacy" and sha256(script) != eng["sha256"]:
        raise SystemExit(f"legacy engine {eng['path']} changed since it was pinned (sha256 mismatch); refusing to run")
    return script


def run_audio(rec: dict, pdir: Path) -> int:
    eng = rec.get("engines", {}).get("audio", {"kind": "canonical"})
    with tempfile.TemporaryDirectory() as td:
        script = materialize(eng, Path(td))
        # legacy engines locate the project from their own path (tools/..); the others take it as an argument
        cmd = [sys.executable, "-I", str(script)] + ([] if eng["kind"] == "legacy" else [str(pdir)])
        print(f"engine: {eng['kind']} {eng.get('commit', '')}".rstrip())
        return subprocess.run(cmd).returncode


def verify_engine(rec: dict) -> tuple[str, str]:
    """Regenerate the project's music bed in a temporary copy; the project folder is never written."""
    eng = rec.get("engines", {}).get("audio")
    if not eng or not eng.get("golden_sha256"):
        return "skip", "no golden hash pinned"
    pdir = REPO / rec["path"]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / rec["id"]
        (tmp / "audio").mkdir(parents=True)
        for f in ("events.js", "words.js"):
            if (pdir / f).exists():
                shutil.copy2(pdir / f, tmp / f)
        try:
            if eng["kind"] == "legacy":       # run a copy at tools/ so it resolves the temp project, not the real one
                src = materialize(eng, Path(td))
                (tmp / "tools").mkdir()
                shutil.copy2(src, tmp / "tools" / src.name)
                cmd = [sys.executable, "-I", str(tmp / "tools" / src.name)]
            else:
                cmd = [sys.executable, "-I", str(materialize(eng, Path(td))), str(tmp)]
        except SystemExit as e:
            return "fail", str(e)
        r = subprocess.run(cmd, capture_output=True, text=True)
        out = tmp / "audio" / "mix.wav"
        if r.returncode or not out.exists():
            return "fail", (r.stderr or r.stdout).strip()[-400:]
        got = sha256(out)
        if got == eng["golden_sha256"]:
            return "pass", "bit-identical"
        if eng.get("golden_output") and (REPO / eng["golden_output"]).exists():
            d = max_sample_diff(out, REPO / eng["golden_output"])
            if d is not None and d <= 2:
                return "pass", f"max sample diff {d} LSB (platform float rounding)"
            return "fail", f"output differs (max sample diff {d})"
        return "fail", f"sha256 differs: {got[:12]}"


def max_sample_diff(a: Path, b: Path):
    import wave
    import numpy as np
    def rd(p):
        with wave.open(str(p)) as w:
            return w.getparams()[:3], np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.int32)
    (pa, xa), (pb, xb) = rd(a), rd(b)
    if pa != pb or len(xa) != len(xb):
        return None
    return int(np.abs(xa - xb).max()) if len(xa) else 0


# ---------------------------------------------------------------- voice (routed)
VOICE_ADAPTERS = {"edge-tts": SKILL / "scripts" / "make_vo.py"}   # provider -> script that implements it


def add_history(pid: str, event: str, details: str, artifacts: list | None = None) -> Path:
    t = now()
    rec = {"schema": "production_history/1", "id": f"{pid}-{event}-{t.replace('-', '').replace(':', '').lower()}"[:80],
           "project_id": pid, "event": event, "at": t, "details": details}
    if artifacts:
        rec["artifacts"] = artifacts
    p = DATA / "history" / f"{rec['id']}.json"
    write_json(p, rec)
    return p


def run_voice(pdir: Path, keys: list, allow_paid: bool = False, dry_run: bool = False) -> int:
    """Route TTS to a verified provider (online check first), run its adapter, log usage + history."""
    import providers as P
    rec = load_project(pdir.name)
    eng = (rec or {}).get("engines", {}).get("voice")
    if eng and eng["kind"] == "legacy":
        print(f"{pdir.name} was voiced by a frozen legacy script ({eng['path']}). Regenerating would change delivered audio; "
              "convert it to vo_script.json first (new decision entry).")
        return 4
    if not (pdir / "vo_script.json").exists():
        print("no vo_script.json in the project"); return 4
    ch = P.route("tts", allow_paid=allow_paid, online=True)
    tried = []                                  # providers ranked above the chosen one (the fallback trail)
    for c in ch.candidates:
        if c.get("chosen"):
            break
        tried.append(c["provider"])
    print(json.dumps({"chosen": ch.provider, "candidates": ch.candidates}, ensure_ascii=False, indent=2))
    if not ch.ok:
        print("no verified TTS provider; nothing was generated"); return 3
    if ch.provider not in VOICE_ADAPTERS:
        print(f"{ch.provider} has no adapter yet"); return 3
    cfg = json.loads((pdir / "vo_script.json").read_text(encoding="utf-8"))
    lines = [k for k in cfg["lines"] if not keys or k in keys]
    if dry_run:
        print(f"dry run: would synthesise {len(lines)} line(s) with {ch.provider}"); return 0
    r = subprocess.run([sys.executable, "-I", str(VOICE_ADAPTERS[ch.provider]), str(pdir), *keys])
    status = "available" if r.returncode == 0 else "unavailable"
    meta = P.load_policy()["providers"][ch.provider]
    u = P.usage_record(ch.provider, "tts", status, now(), pdir.name, calls=len(lines) if r.returncode == 0 else 0,
                       notes="" if r.returncode == 0 else f"adapter exited {r.returncode}", fallback_from=tried or None,
                       paid=meta["paid"])
    write_json(DATA / "provider_usage" / f"{u['id']}.json", u)
    if r.returncode == 0 and rec:
        add_history(pdir.name, "voice_generated", f"{len(lines)} line(s) via {ch.provider}", [rel(pdir / "audio" / "vo")])
    return r.returncode


# ---------------------------------------------------------------- references + analysis (phase 4)
def _slug(text: str) -> str:
    t = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return t[:40] or "ref"


def ref_add(src: Path, usage: str = "study_only", attribution: str = "", notes: str = "") -> tuple[dict, bool]:
    """Register a reference: hash it, COPY it into forge/refs/files (the original is never moved or deleted).
    Returns (record, created). The same file twice returns the existing record."""
    src = Path(src).resolve()
    if not src.is_file():
        raise SystemExit(f"not a file: {src}")
    kind = EXT_KIND.get(src.suffix.lower())
    if not kind:
        raise SystemExit(f"unsupported reference type {src.suffix}")
    digest = sha256(src)
    for _, r in iter_records(DATA / "references") if (DATA / "references").exists() else []:
        if r.get("sha256") == digest:
            return r, False
    rid = f"{_slug(src.stem)}-{digest[:8]}"
    dest = REFS / f"{rid}{src.suffix.lower()}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    rec = {"schema": "reference/1", "id": rid, "kind": kind, "path": rel(dest), "sha256": digest,
           "original_name": src.name, "size_bytes": src.stat().st_size,
           "license": {"usage": usage, **({"attribution": attribution} if attribution else {})},
           "status": "pending", "provenance": {"source": "supplied by the user", "author": "user", "created_at": now()}}
    if notes:
        rec["notes"] = notes
    errs = validate_record(rec)
    if errs:
        dest.unlink()
        raise SystemExit(f"invalid reference record: {errs}")
    write_json(DATA / "references" / f"{rid}.json", rec)
    return rec, True


def _analysis_id(*parts: str) -> str:
    return ("va-" + "--".join(_slug(p) for p in parts))[:80].rstrip("-")


def analyse_video(video: Path, subject: dict, aid: str) -> dict:
    import analysis as A
    rec = A.analyse(video, rid=aid, subject=subject, out_dir=ANALYSIS / aid, rel=rel, now=now(),
                    loudness=loudness(video), sha=sha256(video))
    errs = validate_record(rec)
    if errs:
        raise SystemExit(f"analysis record invalid: {errs}")
    write_json(DATA / "video_analysis" / f"{aid}.json", rec)   # derived: re-running replaces it (D-016)
    return rec


def analyse_target(target: str) -> list[dict]:
    """A project id (all its renders), a reference id, or a render file inside a project."""
    out = []
    ref = DATA / "references" / f"{target}.json"
    if ref.exists():
        r = read_json(ref)
        if r["kind"] != "video":
            raise SystemExit(f"{target} is a {r['kind']}; only video references are analysed")
        rec = analyse_video(REPO / r["path"], {"kind": "reference", "id": r["id"]}, _analysis_id(r["id"]))
        r.update(status="analysed", analysis_id=rec["id"])
        write_json(ref, r)
        return [rec]
    p = Path(target)
    if p.is_file():
        p = p.resolve()
        pdir = next((d for d in project_dirs() if d in p.parents), None)
        if not pdir:
            raise SystemExit("files outside a project must be registered first: forge.py ref add <file>")
        return [analyse_video(p, {"kind": "project", "id": pdir.name}, _analysis_id(pdir.name, p.stem))]
    pdir = find_project(target)
    for v in sorted((pdir / "renders").glob("*.mp4")):
        out.append(analyse_video(v, {"kind": "project", "id": pdir.name}, _analysis_id(pdir.name, v.stem)))
    return out


def ground_truth(pdir: Path) -> dict:
    """Visual events we placed ourselves. Recall is measured on the main beats ('hit', drop, end);
    precision on every scheduled on-screen event (hits, SFX-marked moments, whoosh landings)."""
    ev = events(pdir)
    num = lambda xs: [float(x) for x in xs if isinstance(x, (int, float))]
    hits = num(ev.get("hit", [])) + num([ev[k] for k in ("drop", "end") if k in ev])
    shown = []                       # every SFX we scheduled sits on an on-screen event (bubble pop, ding, stamp...)
    for k in ("pop", "ding", "snip", "boom", "click", "chime", "thump", "glitch", "shimmer", "swish"):
        shown += num(ev.get(k, []))
    return {"hits": sorted(set(round(h, 2) for h in hits)), "whoosh": num(ev.get("whoosh", [])), "shown": shown,
            "bpm": ev.get("bpm"), "duration": ev.get("duration")}


def calibration(rec: dict, gt: dict, tol: float = 0.3) -> dict:
    det = [s["start"] for s in rec["shots"][1:]]
    hits = [h for h in gt["hits"] if h < rec["duration_s"] - 0.2]
    near = lambda t, xs, w=tol: any(abs(t - x) <= w for x in xs)
    explained = hits + gt.get("shown", []) + [w + 0.25 for w in gt["whoosh"]]   # a whoosh leads into the change it sells
    out = {"hits": len(hits), "detected": len(det),
           "recall": round(sum(near(h, det) for h in hits) / len(hits), 3) if hits else None,
           "precision": round(sum(near(d, explained, 0.35) for d in det) / len(det), 3) if det else None}
    bpm = rec.get("audio", {}).get("bpm")
    if gt.get("bpm") and bpm:
        out["bpm_error"] = round(min(abs(bpm - gt["bpm"] * m) for m in (0.5, 1, 2)), 1)
    return out


# ---------------------------------------------------------------- motion library (phase 5)
KIT_JS = SKILL / "assets" / "shared" / "vendor" / "motion-kit.js"
GSAP_JS = SKILL / "assets" / "shared" / "vendor" / "gsap.min.js"
MK_UTILITIES = {"ease", "rand", "split", "at", "lineStart", "lineEnd"}   # helpers, not moves
MOTION_KINDS = ("motion_signature", "transition_preset", "camera_signature")


def kit_functions() -> set[str]:
    return set(re.findall(r"MK\.([A-Za-z]+)\s*=", KIT_JS.read_text(encoding="utf-8"))) - MK_UTILITIES


def motion_records(kinds=MOTION_KINDS):
    for k in kinds:
        d = DATA / KIND_DIR[k]
        if d.exists():
            yield from iter_records(d)


def motion_build() -> dict:
    """Write library records from motion_library.py. A record keeps its `verified` block only if its call is unchanged."""
    import motion_library as ML
    counts: dict = {}
    for rec in ML.build_records(now()):
        kind = rec["schema"].split("/")[0]
        dest = DATA / KIND_DIR[kind] / f"{rec['id']}.json"
        if dest.exists():
            old = read_json(dest)
            if old.get("verified") and old.get("implementation") == rec.get("implementation"):
                rec["verified"] = old["verified"]
                rec["provenance"] = old["provenance"]
        errs = validate_record(rec)
        if errs:
            raise SystemExit(f"{rec['id']}: {errs}")
        write_json(dest, rec)
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def motion_verify(ids: list | None = None) -> dict:
    """Run each call in headless Chromium (node + playwright), store what was measured. Returns {id: verified}."""
    node = shutil.which("node")
    if not node:
        raise SystemExit("node is needed for motion verify")
    items, recs = [], {}
    for p, r in motion_records():
        impl = r.get("implementation", {})
        if impl.get("call") and (not ids or r["id"] in ids):
            items.append({"id": r["id"], "call": impl["call"], "probe": impl.get("probe", "body *")})
            recs[r["id"]] = (p, r)
    with tempfile.TemporaryDirectory() as td:
        job, out = Path(td) / "job.json", Path(td) / "out.json"
        job.write_text(json.dumps({"gsap": str(GSAP_JS), "kit": str(KIT_JS), "items": items}), encoding="utf-8")
        r = subprocess.run([node, str(FORGE / "tools" / "verify_motion.cjs"), str(job), str(out)], capture_output=True, text=True)
        if r.returncode == 3:
            raise SystemExit("playwright is not available to node (npm i -g playwright && npx playwright install chromium)")
        if r.returncode:
            raise SystemExit(f"verify_motion.cjs failed: {(r.stderr or r.stdout)[-400:]}")
        res = json.loads(out.read_text(encoding="utf-8"))
    t, done = now(), {}
    for rid, m in res.items():
        p, rec = recs[rid]
        v = {"at": t, "method": "headless Chromium via forge/tools/verify_motion.cjs (GSAP + motion-kit on a fixture page, run twice)"}
        if not m["ok"]:
            v.update({"pass": False, "notes": f"threw: {m['error'][:200]}"})
        else:
            start = 0.0 if rec["implementation"]["fn"] in ("MK.float", "MK.grain") else 1.0   # library calls start at 1 s
            dur = round(max(0.0, m["duration"] - start), 3)                  # the timeline's real length, not the return value
            v.update({"pass": bool(m["changed"] and m["deterministic"] and m["nodes"] > 0), "measured_duration_s": dur,
                      "deterministic": m["deterministic"], "changed": m["changed"]})
            if not m["nodes"]:
                v["notes"] = "probe matched no element"
            elif not m["changed"]:
                v["notes"] = "nothing on the probe changed while the timeline played"
        rec["verified"] = v
        if v.get("measured_duration_s") and rec["schema"].startswith(("motion_signature", "transition_preset")):
            rec["duration_s"] = v["measured_duration_s"]
        write_json(p, rec)
        done[rid] = v
    # 3D camera moves: evidence is the delivered render they were used in
    for p, rec in motion_records(("camera_signature",)):
        if rec["dimension"] == "3d" and (not ids or rec["id"] in ids):
            prj = load_project("ac-filter-3d") or {}
            ok = any((REPO / x["path"]).exists() for x in prj.get("renders", []))
            rec["verified"] = {"at": t, "method": "used in the delivered render of ac-filter-3d (camAt + KEYS)", "pass": ok,
                               "notes": "" if ok else "render missing"}
            if not rec["verified"]["notes"]:
                del rec["verified"]["notes"]
            write_json(p, rec)
            done[rec["id"]] = rec["verified"]
    return done


def _fonts_of(pdir: Path) -> list[str]:
    """Font families the project declares with @font-face (fonts/fonts.css or index.html), in order."""
    fams = []
    for f in (pdir / "fonts" / "fonts.css", pdir / "index.html"):
        if f.exists():
            for block in re.findall(r"@font-face\s*\{[^}]*\}", f.read_text(encoding="utf-8")):
                m = re.search(r"font-family:\s*['\"]?([^;'\"]+)", block)
                if m:
                    fams.append(m.group(1).strip())
    return list(dict.fromkeys(x for x in fams if "Emoji" not in x))


def style_from_project(pid: str) -> dict | None:
    """creative_style measured from a delivered project: its palette, fonts, sound and pacing. Nothing invented."""
    rec = load_project(pid)
    vas = [r for _, r in iter_records(DATA / "video_analysis") if r["subject"] == {"kind": "project", "id": pid}] \
        if (DATA / "video_analysis").exists() else []
    if not rec or not vas:
        return None
    va = sorted(vas, key=lambda r: r["id"])[0]
    pdir = REPO / rec["path"]
    ev = events(pdir)
    fonts = _fonts_of(pdir)
    st = {"schema": "creative_style/1", "id": f"style-{pid}", "name": f"{pid} (measured)",
          "palette": {f"c{i + 1}": h for i, h in enumerate(va["palette"][:6])}, "source_analysis": va["id"],
          "measured": {"changes_per_min": va["pacing"]["changes_per_min"], "hook_s": va["pacing"]["hook_s"],
                       "motion_energy": va["motion"]["mean"], **va["look"]},
          "tags": rec.get("tags", []) + [rec.get("dimension", "2d")],
          "provenance": {"source": f"project {pid}: {va['id']} + fonts/fonts.css + events.js", "author": "agent", "created_at": now()}}
    if fonts:
        st["fonts"] = {"display": fonts[0], **({"body": fonts[1]} if len(fonts) > 1 else {})}
    snd = {k: v for k, v in (("mood", ev.get("mood", "groove") if ev else None), ("bpm", ev.get("bpm"))) if v}
    if snd:
        st["sound"] = snd
    return st


# ---------------------------------------------------------------- QA (port of scripts/qa.sh)
def qa(pdir: Path, video: Path, cols: int = 6, every: float = 0.5, deep: bool = True, layout: bool = True) -> dict:
    out = pdir / "renders" / "qa"; out.mkdir(parents=True, exist_ok=True)
    info = probe(video)
    n = max(1, math.ceil(info.get("duration_s", 1) / every)); rows = (n + cols - 1) // cols
    vf = (f"fps=1/{every},scale=270:-1,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=18:fontcolor=white:"
          f"box=1:boxcolor=black@0.6,tile={cols}x{rows}:padding=4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", vf, "-frames:v", "1", str(out / "contact.png")], check=True)
    loud = loudness(video)
    if loud:
        loud.update(target_lufs=-14.0, **{"pass": abs(loud["integrated_lufs"] + 14) <= 1.0 and loud["true_peak_dbtp"] <= -1.0})
    issues = []
    if loud and not loud["pass"]:
        issues.append(f"loudness {loud['integrated_lufs']} LUFS / TP {loud['true_peak_dbtp']} dBTP (target -14 LUFS, TP <= -1)")
    rep = {"schema": "quality_report/1", "id": f"{pdir.name}-{video.stem}-{now()[:10]}".lower(), "project_id": pdir.name,
           "render_path": rel(video), "created_at": now(), "media": {k: v for k, v in info.items() if v is not None},
           "loudness": loud, "contact_sheet": rel(out / "contact.png"), "issues": issues,
           "verdict": "needs_review" if not issues else "fail"}   # a human/visual pass decides "pass"
    if deep:                                                   # phase 8: measured checks (forge/qa_deep.py)
        import qa_deep as Q
        pol = Q.load_policy()
        d = Q.run(pdir, video, info, rep["loudness"] or {}, pol, layout=layout,
                  declared=(load_project(pdir.name) or {}).get("placeholders", []))
        rep.update(policy=pol["id"], checks=d["checks"], rubric=d["rubric"], rubric_pending=d["rubric_pending"],
                   issues=d["issues"], warnings=d["warnings"], verdict="fail" if d["issues"] else "needs_review")
        if d["evidence"]:
            rep["evidence"] = [rel(p) for p in d["evidence"]]
        md = out / "report.md"
        rep["report"] = rel(md)
        md.write_text(Q.report_md(rep), encoding="utf-8")
    return rep


# ---------------------------------------------------------------- generation (phase 9: generation.py + cost gate)
def _assets() -> Path:
    return DATA / "assets"          # looked up at call time (tests point DATA elsewhere)


def asset_path(aid: str) -> Path:
    return _assets() / f"{aid}.json"


def load_asset(aid: str) -> dict:
    p = asset_path(aid)
    if not p.exists():
        raise SystemExit(f"no generated asset {aid!r}")
    return read_json(p)


def save_asset(rec: dict) -> None:
    errs = validate_record(rec)
    if errs:
        raise SystemExit(f"asset record invalid: {errs}")
    write_json(asset_path(rec["id"]), rec)


def gen_plan(pid: str, kind: str, purpose: str, recipe: str | None = None, params: dict | None = None,
             prompt: str | None = None, provider: str | None = None, aid: str | None = None) -> dict:
    """A planned asset. Recipes run locally for free; a prompt goes to a paid agent-side provider and waits for approval."""
    import generation as G, providers as P
    if not load_project(pid):
        raise SystemExit(f"unknown project {pid!r} (forge scan registers it)")
    if bool(recipe) == bool(prompt):
        raise SystemExit("give either --recipe (local, free) or --prompt (a paid provider)")
    pol = P.load_policy()
    if recipe:
        p = G.params_for(recipe, params or {})
        if G.RECIPES[recipe]["kind"] != kind:
            raise SystemExit(f"{recipe} makes a {G.RECIPES[recipe]['kind']}, not a {kind}")
        provider = provider or "local-procedural"
    else:
        order = pol["capabilities"][kind]["order"]
        provider = provider or next((x for x in order if pol["providers"][x]["paid"]), None)
        if not provider:
            raise SystemExit(f"no prompt-based {kind} provider is registered")
    meta = pol["providers"].get(provider)
    if not meta or provider not in pol["capabilities"][kind]["order"]:
        raise SystemExit(f"{provider!r} is not a registered {kind} provider")
    if recipe and provider != "local-procedural":
        raise SystemExit("recipes run on local-procedural only")
    t = now()
    aid = aid or f"{pid}-{kind}-{(recipe or 'prompt')}-{t[:19].replace('-', '').replace(':', '').lower()}"
    if asset_path(aid).exists():
        raise SystemExit(f"{aid} exists")
    rec = {"schema": "generated_asset/1", "id": aid, "project_id": pid, "kind": kind, "purpose": purpose,
           "provider": provider, "paid": meta["paid"], "side": meta["side"], "status": "planned", "created_at": t}
    if recipe:
        rec["recipe"] = {"name": recipe, "params": p}
        rec["cost"] = {"amount": 0, "unit": "usd", "note": "local, free"}
    else:
        rec["prompt"] = prompt
        rec["cost"] = {"unit": "provider credits",
                       "note": "unknown until Claude reads the provider's estimate; the user approves it before any call"}
    save_asset(rec)
    return rec


def gen_approve(aid: str, said: str) -> dict:
    rec = load_asset(aid)
    if not said.strip():
        raise SystemExit("approval needs the user's own words: --said \"...\"")
    if rec["status"] != "planned":
        raise SystemExit(f"{aid} is {rec['status']}, only planned assets are approved")
    rec.update(status="approved", approval={"by": "user", "said": said, "at": now()}, updated_at=now())
    save_asset(rec)
    return rec


def gen_reject(aid: str, reason: str) -> dict:
    rec = load_asset(aid)
    if rec["status"] == "generated":
        raise SystemExit(f"{aid} is already generated; its file is never deleted by forge")
    rec.update(status="rejected", notes=reason or "rejected", updated_at=now())
    save_asset(rec)
    return rec


def _project_size(pid: str) -> tuple[int, int]:
    html = (REPO / load_project(pid)["path"] / "index.html")
    m = re.search(r'data-width="(\d+)"[^>]*data-height="(\d+)"', html.read_text(encoding="utf-8")) if html.exists() else None
    return (int(m.group(1)), int(m.group(2))) if m else (1080, 1920)


def _out_file(rec: dict, ext: str) -> Path:
    return REPO / load_project(rec["project_id"])["path"] / "assets" / "generated" / f"{rec['id']}{ext}"


def gen_run(aid: str) -> dict:
    """Run a local recipe. Paid or agent-side assets are never run by Python."""
    import generation as G, providers as P
    rec = load_asset(aid)
    if rec["status"] in ("rejected", "generated"):
        raise SystemExit(f"{aid} is {rec['status']}")
    if rec["paid"] and rec["status"] != "approved":
        raise SystemExit(f"{aid} uses a paid provider: the user must approve the cost first (gen approve --said)")
    if rec["side"] != "local" or "recipe" not in rec:
        raise SystemExit(f"{aid} is made by Claude through the {rec['provider']} connector (one call, never a retry), "
                         f"then recorded with: forge.py gen register {aid} <file>")
    pr = P.probe(rec["provider"])
    if pr.status != "available":
        raise SystemExit(f"{rec['provider']} is {pr.status}: {pr.detail}")
    w, h = _project_size(rec["project_id"])
    out = _out_file(rec, G.ext_for(rec["kind"]))
    try:
        facts = G.render(rec["recipe"]["name"], rec["recipe"]["params"], w, h, out)
    except Exception as e:  # noqa: BLE001
        rec.update(status="failed", notes=f"{type(e).__name__}: {str(e)[:200]}", updated_at=now())
        save_asset(rec)
        raise SystemExit(rec["notes"])
    rec.update(status="generated", rights="original_procedural", updated_at=now(),
               output={"path": rel(out), "sha256": sha256(out), **facts, "source": f"generation.py recipe {rec['recipe']['name']}"})
    save_asset(rec)
    add_history(rec["project_id"], "asset_generated", f"{aid}: {rec['purpose']} ({rec['recipe']['name']}, local, free)", [rel(out)])
    return rec


def gen_register(aid: str, file: Path, source: str = "") -> dict:
    """Record a file Claude made through an agent-side provider (after approval)."""
    rec = load_asset(aid)
    if rec["status"] in ("rejected", "generated"):
        raise SystemExit(f"{aid} is {rec['status']}")
    if rec["paid"] and rec["status"] != "approved":
        raise SystemExit(f"{aid} was never approved by the user; a paid result cannot be registered")
    if not file.is_file():
        raise SystemExit(f"no file {file}")
    out = _out_file(rec, file.suffix.lower())
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file, out)
    info = probe(out)
    facts = {k: info[k] for k in ("width", "height") if info.get(k)}
    if rec["kind"] == "video" and info.get("duration_s"):
        facts["duration_s"] = info["duration_s"]
    rec.update(status="generated", rights="provider_terms", updated_at=now(),
               output={"path": rel(out), "sha256": sha256(out), **facts, "source": source or rec["provider"]})
    save_asset(rec)
    add_history(rec["project_id"], "asset_generated", f"{aid}: {rec['purpose']} ({rec['provider']}, approved: {rec['approval']['said'] if rec.get('approval') else 'free'})", [rel(out)])
    return rec


# ---------------------------------------------------------------- database
DDL = """
CREATE TABLE records (id TEXT NOT NULL, kind TEXT NOT NULL, schema TEXT NOT NULL, file TEXT NOT NULL, json TEXT NOT NULL,
                      PRIMARY KEY (kind, id));
CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT, status TEXT, aspect TEXT, dimension TEXT, duration_s REAL,
                       path TEXT, audio_engine TEXT, renders INTEGER);
CREATE TABLE renders (project_id TEXT, path TEXT, fps REAL, duration_s REAL, integrated_lufs REAL, true_peak_dbtp REAL, sha256 TEXT);
CREATE TABLE decisions (id TEXT PRIMARY KEY, title TEXT, date TEXT, status TEXT, json TEXT);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX records_kind ON records(kind);
"""


def db_build(out: Path) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()            # derived file: always rebuilt from the JSON source of truth
    con = sqlite3.connect(out)
    con.executescript(DDL)
    counts: dict = {}
    for p, rec in iter_records():
        kind = rec["schema"].split("/")[0]
        con.execute("INSERT INTO records VALUES (?,?,?,?,?)", (rec["id"], kind, rec["schema"], rel(p), json.dumps(rec, ensure_ascii=False)))
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "project":
            con.execute("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)", (
                rec["id"], rec["name"], rec["status"], rec["aspect"], rec.get("dimension"), rec.get("duration_s"), rec["path"],
                rec.get("engines", {}).get("audio", {}).get("kind"), len(rec.get("renders", []))))
            for r in rec.get("renders", []):
                con.execute("INSERT INTO renders VALUES (?,?,?,?,?,?,?)", (rec["id"], r["path"], r.get("fps"), r.get("duration_s"),
                            r.get("integrated_lufs"), r.get("true_peak_dbtp"), r.get("sha256")))
    for d in parse_decisions():
        con.execute("INSERT INTO decisions VALUES (?,?,?,?,?)", (d["id"], d["title"], d.get("date"), d.get("status"), json.dumps(d, ensure_ascii=False)))
    counts["decision"] = len(parse_decisions())
    con.executemany("INSERT INTO meta VALUES (?,?)", [("built_at", now()), ("schema_set", "1")])
    con.commit(); con.close()
    return counts


def export_bundle() -> dict:
    recs: dict = {}
    for _, rec in iter_records():
        recs.setdefault(rec["schema"].split("/")[0], []).append(rec)
    return {"exported_at": now(), "records": recs, "decisions": parse_decisions()}


# ---------------------------------------------------------------- CLI
def find_project(arg: str) -> Path:
    p = Path(arg)
    pdir = p.resolve() if p.exists() else (REPO / arg).resolve()
    if not (pdir / "hyperframes.json").exists():
        raise SystemExit(f"not a project folder: {arg}")
    return pdir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="forge", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor"); d.add_argument("--record", action="store_true"); d.add_argument("--online", action="store_true")
    ro = sub.add_parser("route"); ro.add_argument("capability"); ro.add_argument("--allow-paid", action="store_true")
    ro.add_argument("--online", action="store_true")
    vo = sub.add_parser("voice"); vo.add_argument("project"); vo.add_argument("keys", nargs="*")
    vo.add_argument("--allow-paid", action="store_true"); vo.add_argument("--dry-run", action="store_true")
    sub.add_parser("scan")
    sub.add_parser("validate")
    db = sub.add_parser("db"); db.add_argument("action", choices=["build", "export"]); db.add_argument("--out")
    a = sub.add_parser("audio"); a.add_argument("project")
    ve = sub.add_parser("verify-engines"); ve.add_argument("ids", nargs="*")
    rf = sub.add_parser("ref"); rf.add_argument("action", choices=["add", "list"]); rf.add_argument("files", nargs="*")
    rf.add_argument("--usage", default="study_only", choices=["study_only", "reusable_with_credit", "owned_by_user"])
    rf.add_argument("--attribution", default=""); rf.add_argument("--notes", default="")
    an = sub.add_parser("analyse"); an.add_argument("targets", nargs="+")
    ba = sub.add_parser("batch"); ba.add_argument("--projects", action="store_true"); ba.add_argument("--refs", action="store_true")
    sub.add_parser("calibrate")
    sub.add_parser("agents"); sub.add_parser("pipeline")
    stt = sub.add_parser("status"); stt.add_argument("projects", nargs="*")
    nxt = sub.add_parser("next"); nxt.add_argument("project")
    rn = sub.add_parser("run"); rn.add_argument("project"); rn.add_argument("stage", nargs="?"); rn.add_argument("--force", action="store_true")
    sg = sub.add_parser("stage"); sg.add_argument("project"); sg.add_argument("stage"); sg.add_argument("--said", default="")
    sg.add_argument("--note", default="")
    ad = sub.add_parser("adopt"); ad.add_argument("projects", nargs="*")
    ge = sub.add_parser("gen"); ge.add_argument("action", choices=["recipes", "list", "plan", "approve", "run", "register", "reject"])
    ge.add_argument("args", nargs="*"); ge.add_argument("--kind", choices=["image", "video"]); ge.add_argument("--purpose", default="")
    ge.add_argument("--recipe"); ge.add_argument("--param", action="append", default=[]); ge.add_argument("--prompt")
    ge.add_argument("--provider"); ge.add_argument("--id"); ge.add_argument("--said", default=""); ge.add_argument("--reason", default="")
    ge.add_argument("--source", default="")
    kn = sub.add_parser("knowledge"); kn.add_argument("action", choices=["list", "check", "approve", "reject", "revalidate", "doc"])
    kn.add_argument("ids", nargs="*"); kn.add_argument("--said", default="", help="the user's own words approving it")
    kn.add_argument("--reason", default=""); kn.add_argument("--by", default="user", choices=["user", "agent"])
    mo = sub.add_parser("motion"); mo.add_argument("action", choices=["build", "verify", "list", "show", "styles", "coverage"])
    mo.add_argument("ids", nargs="*"); mo.add_argument("--tag"); mo.add_argument("--category")
    sub.add_parser("compare")
    q = sub.add_parser("qa"); q.add_argument("project"); q.add_argument("video")
    q.add_argument("--cols", type=int, default=6); q.add_argument("--every", type=float, default=0.5); q.add_argument("--record", action="store_true")
    q.add_argument("--quick", action="store_true", help="contact sheet + loudness only (the phase-1 checks)")
    q.add_argument("--no-layout", action="store_true", help="skip the Chromium safe-zone/readability probe")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")       # Arabic output on a Windows console

    if args.cmd == "doctor":
        rep = doctor(online=args.online)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        if args.record:
            write_json(DATA / "environment" / f"{rep['id']}.json", rep)
        return 0
    if args.cmd == "route":
        import providers as P
        ch = P.route(args.capability, allow_paid=args.allow_paid, online=args.online)
        print(json.dumps({"capability": ch.capability, "chosen": ch.provider, "candidates": ch.candidates}, ensure_ascii=False, indent=2))
        return 0 if ch.ok else 3
    if args.cmd == "voice":
        return run_voice(find_project(args.project), args.keys, args.allow_paid, args.dry_run)
    if args.cmd == "scan":
        for pdir in project_dirs():
            dest = project_record_path(pdir.name)
            if dest.exists():
                print(f"keep     {rel(dest)} (existing records are never overwritten)")
                continue
            rec = build_project_record(pdir)
            errs = validate_record(rec)
            if errs:
                print(f"INVALID  {pdir.name}: {errs}"); return 1
            write_json(dest, rec); print(f"register {rel(dest)}")
            write_json(DATA / "history" / f"{pdir.name}-registered.json", {"schema": "production_history/1",
                       "id": f"{pdir.name}-registered", "project_id": pdir.name, "event": "registered", "at": now(),
                       "details": "Registered by forge scan from files already in the repo."})
        return 0
    if args.cmd == "validate":
        bad = 0; n = 0
        for p, rec in iter_records():
            n += 1
            for e in validate_record(rec):
                bad += 1; print(f"{rel(p)}: {e}")
            exp = KIND_DIR.get(rec.get("schema", "/").split("/")[0])
            if exp and not rel(p).startswith(rel(DATA) + "/" + exp + "/"):
                bad += 1; print(f"{rel(p)}: should live under data/{exp}/")
        for pol in (FORGE / "config" / "providers.json", FORGE / "config" / "pipeline.json", FORGE / "config" / "qa.json"):
            n += 1
            for e in validate_record(read_json(pol)):
                bad += 1; print(f"{rel(pol)}: {e}")
        ids = []
        for d in parse_decisions():
            n += 1; ids.append(d["id"])
            v = _VCACHE.get("decision") or _VCACHE.setdefault("decision", validator_for("decision"))
            for e in v.iter_errors(d):
                bad += 1; print(f"DECISIONS.md {d['id']}: {e.message}")
        if ids != [f"D-{i:03d}" for i in range(1, len(ids) + 1)]:
            bad += 1; print(f"DECISIONS.md ids must be D-001.. in order, got {ids}")
        print(f"{n} records checked, {bad} problems")
        return 1 if bad else 0
    if args.cmd == "db":
        if args.action == "build":
            out = Path(args.out) if args.out else DB_DEFAULT
            print(json.dumps({"db": str(out), "counts": db_build(out)}, indent=2)); return 0
        b = export_bundle()
        if args.out:
            write_json(Path(args.out), b); print(f"wrote {args.out}")
        else:
            print(json.dumps(b, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "audio":
        pdir = find_project(args.project)
        rc = run_audio(load_project(pdir.name) or {"engines": {}}, pdir)
        if rc == 0 and load_project(pdir.name):
            add_history(pdir.name, "audio_generated", "music bed regenerated with the pinned engine", [rel(pdir / "audio" / "mix.wav")])
        return rc
    if args.cmd == "verify-engines":
        fails = 0
        for p, rec in iter_records(DATA / "projects"):
            if args.ids and rec["id"] not in args.ids:
                continue
            status, msg = verify_engine(rec)
            fails += status == "fail"
            print(f"{status:5} {rec['id']}: {msg}")
        return 1 if fails else 0
    if args.cmd == "ref":
        if args.action == "list":
            for _, r in iter_records(DATA / "references") if (DATA / "references").exists() else []:
                print(f"{r['id']:40} {r['kind']:6} {r['status']:9} {r['license']['usage']:22} {r.get('original_name', '')}")
            return 0
        for f in args.files:
            r, created = ref_add(Path(f), args.usage, args.attribution, args.notes)
            print(("added   " if created else "exists  ") + r["id"])
        return 0
    if args.cmd == "analyse":
        for t in args.targets:
            for r in analyse_target(t):
                print(f"{r['id']}: {len(r['shots'])} shots, {r['pacing']['changes_per_min']} changes/min, "
                      f"bpm {r.get('audio', {}).get('bpm', '-')}, palette {' '.join(r['palette'][:4])}")
        return 0
    if args.cmd == "batch":
        todo = []
        if args.refs or not args.projects:
            todo += [r["id"] for _, r in (iter_records(DATA / "references") if (DATA / "references").exists() else [])
                     if r["status"] == "pending" and r["kind"] == "video"]
        if args.projects:
            todo += [d.name for d in project_dirs()]
        if not todo:
            print("nothing to analyse (no pending video references; use --projects for our own renders)")
        fails = 0
        for t in todo:
            try:
                for r in analyse_target(t):
                    print(f"ok   {r['id']}")
            except (SystemExit, ValueError) as e:      # one bad file never stops the batch
                fails += 1; print(f"FAIL {t}: {e}")
        return 1 if fails else 0
    if args.cmd == "motion":
        if args.action == "build":
            print(json.dumps(motion_build(), indent=2)); return 0
        if args.action == "verify":
            res = motion_verify(args.ids or None)
            bad = [k for k, v in res.items() if not v["pass"]]
            for k, v in sorted(res.items()):
                print(f"{'pass' if v['pass'] else 'FAIL'}  {k:22} {v.get('measured_duration_s', ''):>6}  {v.get('notes', '')}")
            print(f"{len(res) - len(bad)}/{len(res)} verified")
            return 1 if bad else 0
        if args.action == "coverage":
            used = {r.get("implementation", {}).get("fn", "").replace("MK.", "") for _, r in motion_records()}
            missing = sorted(kit_functions() - used)
            print("every motion-kit move has a record" if not missing else f"no record for: {', '.join(missing)}")
            return 1 if missing else 0
        if args.action == "styles":
            for pid in [d.name for d in project_dirs()]:
                st = style_from_project(pid)
                if st:
                    errs = validate_record(st)
                    if errs:
                        raise SystemExit(f"{st['id']}: {errs}")
                    write_json(DATA / "creative_styles" / f"{st['id']}.json", st); print(f"style  {st['id']}")
            return 0
        rows = [r for _, r in motion_records(MOTION_KINDS + ("creative_style",))]
        if args.action == "show":
            for r in rows:
                if r["id"] in args.ids:
                    print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0
        for r in rows:
            cat = r.get("category") or r.get("kind") or r.get("move") or "style"
            if (args.tag and args.tag not in r.get("tags", [])) or (args.category and args.category != cat):
                continue
            v = r.get("verified", {})
            mark = "✓" if v.get("pass") else ("✗" if v else "·")
            print(f"{mark} {r['schema'].split('/')[0][:10]:10} {r['id']:22} {cat:10} {r.get('duration_s', ''):>6}  {r.get('use', r.get('name', ''))[:70]}")
        return 0
    if args.cmd == "gen":
        import generation as G
        a = args.args
        if args.action == "recipes":
            print(json.dumps(G.RECIPES, ensure_ascii=False, indent=2)); return 0
        if args.action == "list":
            for _, r in sorted(iter_records(_assets()), key=lambda x: x[1]["id"]) if _assets().exists() else []:
                if not a or r["project_id"] in a:
                    print(f"{r['id']:<60} {r['status']:<10} {r['provider']:<17} {r['purpose']}")
            return 0
        if args.action == "plan":
            if len(a) != 1 or not args.kind or not args.purpose:
                raise SystemExit("gen plan <project> --kind image|video --purpose \"...\" (--recipe NAME [--param k=v] | --prompt \"...\")")
            rec = gen_plan(a[0], args.kind, args.purpose, args.recipe, G.parse_params(args.param), args.prompt, args.provider, args.id)
        elif args.action == "approve":
            rec = gen_approve(a[0], args.said)
        elif args.action == "reject":
            rec = gen_reject(a[0], args.reason)
        elif args.action == "run":
            rec = gen_run(a[0])
        else:
            if len(a) != 2:
                raise SystemExit("gen register <id> <file>")
            rec = gen_register(a[0], Path(a[1]).resolve(), args.source)
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "knowledge":
        import knowledge as K
        if args.action == "list":
            for _, c in K.candidates():
                ch = c["checks"]
                print(f"{c['status']:9} {c['id']:28} Q:{ch['quality'][:4]:4} P:{ch['provenance'][:4]:4} E:{ch['executability'][:4]:4}  {c['statement'][:70]}")
            for _, a in K.approved():
                print(f"{'APPROVED':9} {a['id']:28} {a['status']:9} since {a['approved_at'][:10]}  ({a['approval_note'][:40]})")
            return 0
        if args.action == "check":
            rc = 0
            for p, c in K.candidates():
                if (args.ids and c["id"] not in args.ids) or c["status"] != "pending":
                    continue
                c = K.check(c); write_json(p, c)
                ok = all(v == "pass" for v in c["checks"].values())
                rc |= 0 if ok else 1
                print(f"{'ready ' if ok else 'BLOCKED'} {c['id']}")
                for k, v in c["check_notes"].items():
                    print(f"         {k:13} {c['checks'][k]:4}  {v}")
            return rc
        if args.action == "approve":
            if not args.said:
                raise SystemExit("approve needs --said \"<the user's words>\": only the user approves knowledge")
            for cid in args.ids:
                a = K.approve(cid, args.said); print(f"approved {a['id']} -> {rel(K.DOC)}")
            return 0
        if args.action == "reject":
            for cid in args.ids:
                K.reject(cid, args.reason or "no reason given", args.by); print(f"rejected {cid}")
            return 0
        if args.action == "revalidate":
            res = K.revalidate()
            for i, st, msg in res:
                print(f"{st:9} {i}  {msg}")
            return 1 if any(st != "active" for _, st, _ in res) else 0
        print(rel(K.render_doc())); return 0
    if args.cmd in ("agents", "pipeline", "status", "next", "run", "stage", "adopt"):
        import orchestrator as O
        if args.cmd == "agents":
            for _, a in iter_records(DATA / "agents"):
                print(f"{a['id']:15} {a['status']:7} stages={','.join(a.get('stages', [])):18} {a['role'][:80]}")
            print("Claude is the orchestrator. No agent may publish, spend or delete sources (enforced by schema).")
            return 0
        if args.cmd == "pipeline":
            for st in O.stages():
                print(f"{st['id']:8} {st['kind']:8} {st['agent']:15} needs={','.join(st['needs']) or '-':12} {st['title']}")
            return 0
        if args.cmd == "status":
            for pid in args.projects or [d.name for d in project_dirs()]:
                pdir = find_project(pid)
                rows = O.status(pdir)
                print(f"== {pdir.name}  " + " ".join(f"{r['stage']}:{r['status']}" for r in rows))
                if args.projects:
                    for r in rows:
                        print(f"   {r['stage']:8} {r['status']:10} {r['agent']:15} {r['reason']}")
            return 0
        if args.cmd == "next":
            nx = O.next_stage(find_project(args.project))
            print(json.dumps(nx or {"stage": None, "summary": "every stage is done"}, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "run":
            res = O.run(find_project(args.project), args.stage, args.force)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0 if res["ok"] else 1
        if args.cmd == "stage":
            t = O.complete(find_project(args.project), args.stage, args.said, args.note)
            print(f"done {t['id']}"); return 0
        for pid in args.projects or [d.name for d in project_dirs()]:
            print(f"{pid}: adopted {', '.join(O.adopt(find_project(pid))) or 'nothing new'}")
        return 0
    if args.cmd == "calibrate":
        rows = []
        for _, r in iter_records(DATA / "video_analysis") if (DATA / "video_analysis").exists() else []:
            if r["subject"]["kind"] != "project":
                continue
            gt = ground_truth(REPO / r["subject"]["id"])
            if gt["hits"]:
                rows.append({"analysis": r["id"], **calibration(r, gt)})
        print(json.dumps(rows, indent=2))
        return 0
    if args.cmd == "compare":
        print(f"{'analysis':52} {'dur':>5} {'shots':>5} {'chg/m':>6} {'hook':>5} {'energy':>6} {'bpm':>5} {'LUFS':>6}  palette")
        for _, r in iter_records(DATA / "video_analysis") if (DATA / "video_analysis").exists() else []:
            a = r.get("audio", {})
            print(f"{r['id']:52} {r['duration_s']:5.1f} {len(r['shots']):5d} {r['pacing']['changes_per_min']:6.1f} "
                  f"{r['pacing']['hook_s']:5.1f} {r['motion']['mean']:6.2f} {str(a.get('bpm', '-')):>5} "
                  f"{str(a.get('integrated_lufs', '-')):>6}  {' '.join(r['palette'][:4])}")
        return 0
    if args.cmd == "qa":
        pdir = find_project(args.project)
        rep = qa(pdir, Path(args.video).resolve(), args.cols, args.every, deep=not args.quick, layout=not args.no_layout)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        if args.record:
            write_json(DATA / "quality_reports" / f"{rep['id']}.json", rep)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
