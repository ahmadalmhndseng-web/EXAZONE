"""MOTIONFORGE knowledge lifecycle: candidate -> three checks -> the USER approves -> approved knowledge.

Checks (all automatic, all must pass before a candidate can even be offered for approval):
  quality        the statement is specific (a number, a function or a file it applies to), sized for one
                 rule, in a known category, and not a near-duplicate of another candidate or approved item
  provenance     every evidence item resolves to something that exists: a project record, a reference,
                 an analysis or QA record, a file or a test in this repo
  executability  the candidate names an executable check (a unittest id) and that check passes now

Approval is the user's act. `approve` requires the user's own words (`--said`), stores them, and is run by
Claude only after the user approved that candidate in the conversation (DECISIONS D-022). An approved item
whose check later fails is suspended, not deleted.
"""
from __future__ import annotations

import difflib, re, subprocess, sys
from pathlib import Path

import forge as F

DOC = F.SKILL / "references" / "approved-knowledge.md"
TESTS = F.FORGE / "tests"
TEST_RE = re.compile(r"^(tests/[\w/]+\.py)::(\w+)::(\w+)$")


def _cand_dir() -> Path:
    return F.DATA / "knowledge" / "candidates"


def _appr_dir() -> Path:
    return F.DATA / "knowledge" / "approved"


def candidates() -> list[tuple[Path, dict]]:
    d = _cand_dir()
    return list(F.iter_records(d)) if d.exists() else []


def approved() -> list[tuple[Path, dict]]:
    d = _appr_dir()
    return list(F.iter_records(d)) if d.exists() else []


# ------------------------------------------------------------------ checks
def check_quality(c: dict) -> tuple[str, str]:
    s = c["statement"]
    problems = []
    if not 40 <= len(s) <= 600:
        problems.append(f"statement length {len(s)} (40-600)")
    if not re.search(r"\d|MK\.\w+|\w+\.(py|js|html|md)\b|`[^`]+`", s):
        problems.append("not specific: name a number, a function or a file")
    if re.search(r"(?i)\b(always be good|best practice|make it nice|looks better)\b", s):
        problems.append("vague wording")
    others = [r["statement"] for _, r in candidates() if r["id"] != c["id"] and r["status"] != "rejected"]
    others += [r["statement"] for _, r in approved() if r["candidate_id"] != c["id"]]
    for o in others:
        ratio = difflib.SequenceMatcher(None, s.lower(), o.lower()).ratio()
        if ratio > 0.85:
            problems.append(f"near-duplicate ({ratio:.2f}) of: {o[:60]}")
    return ("fail", "; ".join(problems)) if problems else ("pass", "specific, single rule, no duplicate")


def _resolve(ev: dict) -> tuple[bool, str]:
    kind, ref = ev["kind"], ev["ref"].strip()
    if kind == "project":
        return (F.project_record_path(ref).exists() or (F.REPO / ref / "hyperframes.json").exists(), f"project {ref}")
    if kind == "test":
        m = TEST_RE.match(ref)
        if m:
            src = F.FORGE / m.group(1)
            ok = src.exists() and re.search(rf"class {m.group(2)}\b[\s\S]*def {m.group(3)}\(", src.read_text(encoding="utf-8"))
            return bool(ok), f"test {ref}"
        return False, f"test ref must be tests/<file>.py::<Class>::<method>, got {ref!r}"
    if kind in ("render", "reference"):
        p = F.REPO / ref
        if p.exists():
            return True, f"file {ref}"
        rec = F.DATA / "references" / f"{ref}.json"
        return rec.exists(), f"{kind} {ref}"
    if kind == "qa_report":
        return (F.DATA / "quality_reports" / f"{ref}.json").exists(), f"qa report {ref}"
    return False, f"unknown evidence kind {kind}"


def check_provenance(c: dict) -> tuple[str, str]:
    res = [_resolve(e) for e in c["evidence"]]
    bad = [why for ok, why in res if not ok]
    if bad:
        return "fail", "unresolved: " + "; ".join(bad)
    if c["provenance"]["source"].strip() == "":
        return "fail", "no source"
    return "pass", f"{len(res)} evidence item(s) resolve"


def run_test(ref: str) -> tuple[bool, str]:
    m = TEST_RE.match(ref or "")
    if not m:
        return False, f"bad test id {ref!r}"
    module = Path(m.group(1)).stem
    r = subprocess.run([sys.executable, "-m", "unittest", f"{module}.{m.group(2)}.{m.group(3)}"],
                       cwd=TESTS, capture_output=True, text=True)
    tail = (r.stderr or r.stdout).strip().splitlines()
    if r.returncode == 0 and tail and "skipped" in tail[-1]:
        return False, "check was skipped here (missing tool), so it is not proven"
    return r.returncode == 0, (tail[-1] if tail else "")


def check_executability(c: dict) -> tuple[str, str]:
    ex = c.get("executable")
    if not ex:
        return "fail", "no executable check named (executable.test)"
    ok, msg = run_test(ex["test"])
    return ("pass" if ok else "fail"), f"{ex['test']}: {msg}"


def check(c: dict) -> dict:
    """Run the three checks; returns the updated candidate (status stays pending/rejected; never approves)."""
    out = dict(c)
    notes = {}
    for name, fn in (("quality", check_quality), ("provenance", check_provenance), ("executability", check_executability)):
        st, note = fn(c)
        out["checks"][name] = st
        notes[name] = note
    out["check_notes"] = notes
    out["checked_at"] = F.now()
    return out


# ------------------------------------------------------------------ lifecycle
def propose(cid: str, statement: str, category: str, evidence: list, test: str | None, source: str) -> dict:
    rec = {"schema": "knowledge_candidate/1", "id": cid, "statement": statement, "category": category, "evidence": evidence,
           "provenance": {"source": source, "author": "agent", "created_at": F.now()},
           "checks": {"quality": "pending", "provenance": "pending", "executability": "pending"}, "status": "pending"}
    if test:
        rec["executable"] = {"test": test}
    errs = F.validate_record(rec)
    if errs:
        raise SystemExit(errs)
    p = _cand_dir() / f"{cid}.json"
    if p.exists():
        raise SystemExit(f"candidate {cid} already exists")
    F.write_json(p, rec)
    return rec


def approve(cid: str, said: str) -> dict:
    p = _cand_dir() / f"{cid}.json"
    if not p.exists():
        raise SystemExit(f"no candidate {cid}")
    if len(said.strip()) < 2:
        raise SystemExit("--said must quote the user's approval")
    c = check(F.read_json(p))              # re-check right before approval: nothing stale gets in
    F.write_json(p, c)
    failed = [k for k, v in c["checks"].items() if v != "pass"]
    if failed:
        raise SystemExit(f"cannot approve {cid}: {', '.join(failed)} not passing ({c['check_notes']})")
    t = F.now()
    a = {"schema": "approved_knowledge/1", "id": cid, "candidate_id": cid, "statement": c["statement"], "category": c["category"],
         "verification": {k: "pass" for k in ("quality", "provenance", "executability")}, "approved_by": "user",
         "approved_at": t, "approval_note": said.strip()[:500], "executable": c["executable"], "status": "active",
         "last_verified": t, "evidence": c["evidence"]}
    if c.get("applies_to"):
        a["applies_to"] = c["applies_to"]
    errs = F.validate_record(a)
    if errs:
        raise SystemExit(errs)
    F.write_json(_appr_dir() / f"{cid}.json", a)
    c["status"] = "approved"
    F.write_json(p, c)
    render_doc()
    return a


def reject(cid: str, reason: str, by: str = "user") -> dict:
    p = _cand_dir() / f"{cid}.json"
    c = F.read_json(p)
    if c["status"] == "approved":
        raise SystemExit("already approved; suspend the approved item instead")
    c["status"] = "rejected"
    c["rejection"] = {"by": by, "at": F.now(), "reason": reason.strip()[:500]}
    F.write_json(p, c)
    return c


def revalidate() -> list[tuple[str, str, str]]:
    """Re-run every approved item's check. Failing items are suspended (kept, marked), passing ones refreshed."""
    out = []
    for p, a in approved():
        ok, msg = run_test(a["executable"]["test"])
        new = "active" if ok else "suspended"
        if new != a["status"] or ok:
            a["status"] = new
            if ok:
                a["last_verified"] = F.now()
                a.pop("suspended_reason", None)
            else:
                a["suspended_reason"] = msg[:300]
            F.write_json(p, a)
        out.append((a["id"], new, msg))
    render_doc()
    return out


def render_doc() -> Path:
    """references/approved-knowledge.md: what the skill reads. Generated; only active, user-approved items."""
    items = sorted((a for _, a in approved() if a["status"] == "active"), key=lambda a: (a["category"], a["id"]))
    lines = ["# Approved knowledge", "",
             "Generated by `forge.py knowledge` from user-approved records. Do not edit by hand.",
             "Each rule passed quality, provenance and executability checks and was approved by the user.", ""]
    if not items:
        lines.append("_No approved knowledge yet._")
    cat = None
    for a in items:
        if a["category"] != cat:
            cat = a["category"]
            lines += ["", f"## {cat}", ""]
        lines.append(f"- **{a['id']}**: {a['statement']}  ")
        lines.append(f"  _check: `{a['executable']['test']}` · approved {a['approved_at'][:10]}_")
    DOC.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return DOC
