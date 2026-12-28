#!/usr/bin/env python3
"""Dependency-free validator for an ELITE MODEL PRODUCT AD STUDIO project.json.

Usage: python3 validate_project.py <project.json>
Checks structure, that asset and deliverable files exist, and that every
approval gate a status depends on has really been passed.
"""
import json
import sys
from pathlib import Path

GATES = {
    "G1": "script",
    "G2": "reference choice (user uploads a reference, or made without one)",
    "G3": "identity locks + storyboard + editing style",
    "G4": "generated shots selection",
    "G5": "final QC",
}
ENUMS = {
    "production_mode": {"flow_only", "claude_edit", "both"},
    "visual_style": {"adaptive", "luxury", "clean", "bold", "creative"},
    "automation": {"review", "autonomous"},
    "depth": {"standard", "maximum"},
}
OPTIONAL_CONFIG = {"depth"}
# Gates that must be passed before a project may hold each status.
STATUS_GATES = {
    "intake": (),
    "script": (),
    "reference": ("G1",),
    "storyboard": ("G1", "G2"),
    "generation": ("G1", "G2", "G3"),
    "editing": ("G1", "G2", "G3", "G4"),
    "qc": ("G1", "G2", "G3", "G4"),
    "exported": ("G1", "G2", "G3", "G4", "G5"),
    "blocked": (),
}
ROLES = {"model_reference", "product_reference", "reference_video", "footage", "logo", "audio", "other"}
APPROVALS = {"pending", "approved", "auto_approved", "rejected", "not_required"}
REQUIRED = ("project_id", "project_name", "config", "status", "assets", "approvals")


def _in(value, allowed):
    return isinstance(value, str) and value in allowed


def _filled(value):
    return isinstance(value, str) and bool(value.strip())


def gate_errors(data, status):
    """Gates that block `status`. Assumes approvals is an object."""
    errors = []
    approvals = data["approvals"]
    config = data["config"] if isinstance(data["config"], dict) else {}
    for gate in STATUS_GATES.get(status, ()):
        value = approvals.get(gate, "pending")
        passed = value == "approved"
        if value == "auto_approved":
            passed = config.get("automation") == "autonomous" and gate not in ("G2", "G5")
        if value == "not_required":
            passed = gate == "G4"  # only when no shot was generated
        if not passed:
            errors.append(f"status '{status}' needs {gate} ({GATES[gate]}); it is '{value}'")
    return errors


def validate(data, root=None, status=None):
    """Return a list of errors. `root` turns on file checks; `status` checks a status to move to."""
    if not isinstance(data, dict):
        return ["project must be a JSON object"]
    errors = [f"Missing required field: {k}" for k in REQUIRED if k not in data]
    if errors:
        return errors
    for key in ("project_id", "project_name"):
        if not _filled(data[key]):
            errors.append(f"{key} must be a non-empty string")

    config = data["config"]
    if not isinstance(config, dict):
        errors.append("config must be an object")
    else:
        for key, allowed in ENUMS.items():
            if key in OPTIONAL_CONFIG and key not in config:
                continue
            if not _in(config.get(key), allowed):
                errors.append(f"config.{key} must be one of: {', '.join(sorted(allowed))}")

    roles = set()
    if not isinstance(data["assets"], list):
        errors.append("assets must be an array")
    else:
        seen = set()
        for i, asset in enumerate(data["assets"]):
            if not isinstance(asset, dict):
                errors.append(f"assets[{i}] must be an object")
                continue
            for key in ("asset_id", "path", "role"):
                if not _filled(asset.get(key)):
                    errors.append(f"assets[{i}] missing {key}")
            if _in(asset.get("role"), ROLES):
                roles.add(asset["role"])
            else:
                errors.append(f"assets[{i}].role is invalid")
            if _filled(asset.get("asset_id")):
                if asset["asset_id"] in seen:
                    errors.append(f"assets[{i}].asset_id '{asset['asset_id']}' is used twice")
                seen.add(asset["asset_id"])
            if root and _filled(asset.get("path")) and not (Path(root) / asset["path"]).is_file():
                errors.append(f"assets[{i}] file not found: {asset['path']}")

    approvals_ok = isinstance(data["approvals"], dict)
    if not approvals_ok:
        errors.append("approvals must be an object")
    else:
        for gate, value in data["approvals"].items():
            if gate not in GATES:
                errors.append(f"approvals.{gate} is not a known gate")
            if not _in(value, APPROVALS):
                errors.append(f"approvals.{gate} has invalid value")

    if not _in(data["status"], STATUS_GATES):
        errors.append(f"status must be one of: {', '.join(STATUS_GATES)}")
        return errors
    status = status or data["status"]
    if approvals_ok:
        errors += gate_errors(data, status)

    if status in ("generation", "editing", "qc", "exported"):
        locks = data.get("identity_locks")
        locks = locks if isinstance(locks, dict) else {}
        for role, key in (("model_reference", "model"), ("product_reference", "product")):
            if role in roles and not locks.get(key):
                errors.append(f"identity_locks.{key} is empty but a {role} was supplied")
    if status == "exported":
        done = data.get("deliverables")
        if not isinstance(done, list) or not done:
            errors.append("status 'exported' needs at least one deliverable")
        elif root:
            errors += [f"deliverable not found: {d}" for d in done if not (Path(root) / str(d)).is_file()]
    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 validate_project.py <project.json>")
        return 2
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read valid JSON: {exc}")
        return 2
    errors = validate(data, root=path.resolve().parent)
    if errors:
        print("INVALID PROJECT")
        for err in errors:
            print(f"- {err}")
        return 1
    print(f"PROJECT VALID\nProject: {data['project_name']}\nAssets: {len(data['assets'])}\nStatus: {data['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
