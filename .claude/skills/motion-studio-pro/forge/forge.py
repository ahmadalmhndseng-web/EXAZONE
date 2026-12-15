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
            "provider_usage": "provider_usage", "production_history": "history"}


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


def doctor() -> dict:
    env_set = lambda *names: any(os.environ.get(n) for n in names)   # presence only, value never read out
    tools = {"python": platform.python_version(), "ffmpeg": _ver(["ffmpeg", "-version"]),
             "ffprobe": _ver(["ffprobe", "-version"]), "node": _ver(["node", "--version"]),
             "npx": "present" if shutil.which("npx") else None}
    pkgs = {n: _pkg(n) for n in ["numpy", "edge-tts", "jsonschema", "referencing", "pillow", "certifi", "scipy",
                                 "opencv-python", "faster-whisper"]}
    t = now()
    providers = [
        {"provider": "edge-tts", "capability": "tts", "status": "available" if pkgs["edge-tts"] else "not_installed",
         "method": "package import check (network not probed)"},
        {"provider": "local-numpy-synth", "capability": "music", "status": "available" if pkgs["numpy"] else "not_installed",
         "method": "package import check"},
        {"provider": "hyperframes", "capability": "render", "status": "available" if tools["npx"] else "not_installed",
         "method": "npx on PATH (version pinned in skill: 0.10.46)"},
        {"provider": "gemini", "capability": "llm", "status": "available" if env_set("GEMINI_API_KEY", "API_KEY") else "no_key",
         "method": "environment variable presence only"},
        {"provider": "elevenlabs-api", "capability": "tts", "status": "available" if env_set("ELEVENLABS_API_KEY") else "no_key",
         "method": "environment variable presence only (the ElevenLabs MCP connector is checked inside Claude, not here)"},
    ]
    for p in providers:
        p.update({"schema": "provider_usage/1", "id": f"{p['provider']}-{t[:10]}", "checked_at": t})
    return {"os": f"{platform.system()} {platform.release()}", "repo": str(REPO), "tools": tools, "packages": pkgs,
            "providers": providers}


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


# ---------------------------------------------------------------- QA (port of scripts/qa.sh)
def qa(pdir: Path, video: Path, cols: int = 6, every: float = 0.5) -> dict:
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
    return rep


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
    d = sub.add_parser("doctor"); d.add_argument("--record", action="store_true")
    sub.add_parser("scan")
    sub.add_parser("validate")
    db = sub.add_parser("db"); db.add_argument("action", choices=["build", "export"]); db.add_argument("--out")
    a = sub.add_parser("audio"); a.add_argument("project")
    ve = sub.add_parser("verify-engines"); ve.add_argument("ids", nargs="*")
    q = sub.add_parser("qa"); q.add_argument("project"); q.add_argument("video")
    q.add_argument("--cols", type=int, default=6); q.add_argument("--every", type=float, default=0.5); q.add_argument("--record", action="store_true")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")       # Arabic output on a Windows console

    if args.cmd == "doctor":
        rep = doctor()
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        if args.record:
            for p in rep["providers"]:
                write_json(DATA / "provider_usage" / f"{p['id']}.json", p)
        return 0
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
        return run_audio(load_project(pdir.name) or {"engines": {}}, pdir)
    if args.cmd == "verify-engines":
        fails = 0
        for p, rec in iter_records(DATA / "projects"):
            if args.ids and rec["id"] not in args.ids:
                continue
            status, msg = verify_engine(rec)
            fails += status == "fail"
            print(f"{status:5} {rec['id']}: {msg}")
        return 1 if fails else 0
    if args.cmd == "qa":
        pdir = find_project(args.project)
        rep = qa(pdir, Path(args.video).resolve(), args.cols, args.every)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        if args.record:
            write_json(DATA / "quality_reports" / f"{rep['id']}.json", rep)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
