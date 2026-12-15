"""MOTIONFORGE orchestrator: where a project stands in the pipeline, what comes next, and running the
stages a machine may run.

State is content-based, not date-based: when a stage completes, the sha256 of its inputs is stored in a
task record (data/tasks/<project>.<stage>.json). A stage is
  done        recorded and its inputs are unchanged
  stale       recorded, but an input changed since (re-run it)
  unverified  its outputs exist but the stage was never recorded (run it, or `adopt` a delivered project)
  todo        not started; blocked = an earlier stage is not done; skip = not applicable to this project
Claude is the orchestrator. Agents are roles with fixed permissions (data/agents/). Creative stages are
completed by Claude with the user, human stages only with the user's own words, and nothing publishes.
"""
from __future__ import annotations

import hashlib, json, shutil, subprocess, sys
from pathlib import Path

import forge as F

PIPELINE = F.FORGE / "config" / "pipeline.json"
DONE_LIKE = ("done", "skip")


def pipeline() -> dict:
    return F.read_json(PIPELINE)


def stages() -> list[dict]:
    return pipeline()["stages"]


def _files(pdir: Path, patterns: list[str]) -> list[Path]:
    out = set()
    for pat in patterns:
        out.update(p for p in pdir.glob(pat) if p.is_file() and ".hyperframes" not in p.parts)
    return sorted(out)


def inputs_sha(pdir: Path, st: dict) -> str:
    h = hashlib.sha256()
    for p in _files(pdir, st["inputs"]):
        h.update(p.relative_to(pdir).as_posix().encode("utf-8") + b"\0" + F.sha256(p).encode() + b"\n")
    return h.hexdigest()


def applies(pdir: Path, st: dict) -> bool:
    return not st.get("when") or (pdir / st["when"]).exists()


def task_path(pid: str, sid: str) -> Path:
    return F.DATA / "tasks" / f"{pid}.{sid}.json"


def load_task(pid: str, sid: str) -> dict | None:
    p = task_path(pid, sid)
    return F.read_json(p) if p.exists() else None


def status(pdir: Path) -> list[dict]:
    pid, rows, by = pdir.name, [], {}
    for st in stages():
        row = {"stage": st["id"], "title": st["title"], "kind": st["kind"], "agent": st["agent"]}
        if not applies(pdir, st):
            row.update(status="skip", reason=f"no {st['when']}")
        else:
            waiting = [n for n in st["needs"] if by.get(n, "skip") not in DONE_LIKE]
            t = load_task(pid, st["id"])
            cur = inputs_sha(pdir, st)
            if t and t["status"] == "done" and t.get("inputs_sha") == cur:
                row.update(status="done", reason=("adopted" if t.get("adopted") else t.get("gate", {}).get("summary", "")))
            elif t and t["status"] == "done":
                row.update(status="stale", reason="inputs changed since it was done")
            elif t and t["status"] == "failed":
                row.update(status="failed", reason=t.get("gate", {}).get("summary", t.get("notes", "")))
            elif st["outputs"] and _files(pdir, st["outputs"]):
                row.update(status="unverified", reason="outputs exist, stage never recorded")
            else:
                row.update(status="todo", reason="")
            if waiting and row["status"] != "done":
                row.update(status="blocked", reason="waiting for " + ", ".join(waiting))
        by[st["id"]] = row["status"]
        rows.append(row)
    return rows


def next_stage(pdir: Path) -> dict | None:
    for row in status(pdir):
        if row["status"] in ("todo", "stale", "unverified", "failed"):
            st = next(s for s in stages() if s["id"] == row["stage"])
            return {**row, "instruction": st.get("instruction"), "command": render_cmd(pdir, st) if st["kind"] == "auto" else None}
    return None


def _fps(pid: str) -> str:
    rec = F.load_project(pid) or {}
    fps = [r.get("fps") for r in rec.get("renders", []) if r.get("fps")]
    return str(int(fps[0])) if fps else "60"


def render_cmd(pdir: Path, st: dict) -> list[str]:
    renders = sorted(_files(pdir, ["renders/*.mp4"]), key=lambda p: p.stat().st_mtime)
    sub = {"{py}": sys.executable, "{forge}": str(F.FORGE / "forge.py"), "{skill}": str(F.SKILL), "{project}": str(pdir),
           "{npx}": shutil.which("npx") or "npx", "{fps}": _fps(pdir.name), "{name}": pdir.name,
           "{latest_render}": str(renders[-1]) if renders else ""}
    out = []
    for a in st["command"]:
        for k, v in sub.items():
            a = a.replace(k, v)
        out.append(a)
    return out


def _gate(st: dict, pdir: Path, proc: subprocess.CompletedProcess) -> tuple[bool, str]:
    g = st["gate"]["type"]
    if proc.returncode != 0 and g != "hf_check":
        return False, f"command exited {proc.returncode}: {(proc.stderr or proc.stdout or '').strip()[-200:]}"
    if g == "outputs_exist":
        missing = [o for o in st["outputs"] if not _files(pdir, [o])]
        return (not missing), ("outputs present" if not missing else "missing " + ", ".join(missing))
    if g == "hf_check":
        try:
            j = json.loads(proc.stdout[proc.stdout.index("{"):])
        except (ValueError, json.JSONDecodeError):
            return False, "check produced no JSON"
        parts = [k for k in ("lint", "runtime", "layout", "motion", "contrast", "craft", "audio") if isinstance(j.get(k), dict)]
        errs = sum(j[k].get("errorCount", 0) for k in parts)
        warns = sum(j[k].get("warningCount", 0) for k in parts)
        return (bool(j.get("ok")) and errs == 0), f"check ok={j.get('ok')} errors={errs} warnings={warns}"
    if g == "qa_verdict":
        try:
            rep = json.loads(proc.stdout[proc.stdout.index("{"):])
        except (ValueError, json.JSONDecodeError):
            return False, "qa produced no report"
        lo = rep.get("loudness", {})
        return rep.get("verdict") != "fail", f"verdict {rep.get('verdict')}, {lo.get('integrated_lufs')} LUFS, TP {lo.get('true_peak_dbtp')}"
    return False, f"unknown gate {g}"


def record(pdir: Path, st: dict, ok: bool, summary: str, said: str = "", adopted: bool = False) -> dict:
    t = {"schema": "task/1", "id": f"{pdir.name}.{st['id']}", "project_id": pdir.name, "stage": st["id"],
         "status": "done" if ok else "failed", "agent_id": st["agent"], "inputs_sha": inputs_sha(pdir, st),
         "outputs": [F.rel(p) for p in _files(pdir, st["outputs"])][:50], "finished_at": F.now(),
         "gate": {"type": st.get("gate", {}).get("type", st["kind"]), "pass": ok, "summary": summary[:300]}}
    if said:
        t["said"] = said[:500]
    if adopted:
        t["adopted"] = True
    errs = F.validate_record(t)
    if errs:
        raise SystemExit(f"task record invalid: {errs}")
    F.write_json(task_path(pdir.name, st["id"]), t)
    return t


def run(pdir: Path, sid: str | None = None, force: bool = False) -> dict:
    rows = {r["stage"]: r for r in status(pdir)}
    if sid is None:
        nx = next_stage(pdir)
        if not nx:
            return {"stage": None, "ok": True, "summary": "nothing to run: every stage is done"}
        sid = nx["stage"]
    st = next((s for s in stages() if s["id"] == sid), None)
    if not st:
        raise SystemExit(f"unknown stage {sid}")
    if st["kind"] != "auto":
        who = "the user's own words (forge.py stage ... --said)" if st["kind"] == "human" else "Claude with the user"
        raise SystemExit(f"'{sid}' is a {st['kind']} stage: it is completed by {who}, not run. {st.get('instruction', '')}")
    if rows[sid]["status"] == "skip":
        raise SystemExit(f"'{sid}' does not apply to this project ({rows[sid]['reason']})")
    if rows[sid]["status"] == "blocked" and not force:
        raise SystemExit(f"'{sid}' is blocked: {rows[sid]['reason']} (use --force to run anyway)")
    cmd = render_cmd(pdir, st)
    proc = subprocess.run(cmd, cwd=pdir, capture_output=True, text=True)
    ok, summary = _gate(st, pdir, proc)
    t = record(pdir, st, ok, summary)
    if ok and F.load_project(pdir.name):
        F.add_history(pdir.name, "checked" if sid == "check" else ("qa" if sid == "qa" else "revised"),
                      f"stage {sid}: {summary}", t["outputs"][:10] or None)
    return {"stage": sid, "ok": ok, "summary": summary}


def complete(pdir: Path, sid: str, said: str = "", note: str = "") -> dict:
    """Mark a creative stage (Claude + user) or a human stage (needs the user's words) as done."""
    st = next((s for s in stages() if s["id"] == sid), None)
    if not st:
        raise SystemExit(f"unknown stage {sid}")
    if st["kind"] == "auto":
        raise SystemExit(f"'{sid}' is automatic: use forge.py run so its gate is checked")
    if st["kind"] == "human" and len(said.strip()) < 2:
        raise SystemExit(f"'{sid}' is the user's stage: pass --said with the user's own words")
    rows = {r["stage"]: r for r in status(pdir)}
    if rows[sid]["status"] == "blocked":
        raise SystemExit(f"'{sid}' is blocked: {rows[sid]['reason']}")
    missing = [o for o in st["outputs"] if not _files(pdir, [o])]
    if missing:
        raise SystemExit(f"'{sid}' is missing its outputs: {', '.join(missing)}")
    t = record(pdir, st, True, note or ("approved by the user" if said else "completed"), said=said)
    if sid == "deliver" and F.load_project(pdir.name):
        F.add_history(pdir.name, "delivered", f"user: {said[:200]}")
    return t


def adopt(pdir: Path) -> list[str]:
    """Record a project made before the orchestrator existed. Only stages whose outputs already exist are
    marked done (creative ones too); gates that need running (check, qa) and the user's stages are left open."""
    done, by = [], {}
    for st in stages():
        if not applies(pdir, st):
            by[st["id"]] = "skip"
            continue
        if load_task(pdir.name, st["id"]):
            by[st["id"]] = "known"
            continue
        ready = all(by.get(n, "skip") in ("skip", "done", "known") for n in st["needs"])
        has_out = bool(st["outputs"]) and all(_files(pdir, [o]) for o in st["outputs"])
        if st["kind"] == "creative" and st["id"] == "brief" and ready:
            has_out = True                        # projects predating brief.md: the brief lives in the conversation
        if ready and has_out and st["kind"] != "human" and st.get("gate", {}).get("type") in (None, "outputs_exist"):
            record(pdir, st, True, "adopted: artifact existed before the orchestrator; gate not re-run", adopted=True)
            by[st["id"]] = "done"; done.append(st["id"])
        else:
            by[st["id"]] = "open"
    return done
