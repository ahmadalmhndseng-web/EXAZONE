"""MOTIONFORGE provider layer: what can make each kind of media here, and which one to use.

- The registry lists every known provider per capability, in the order of config/providers.json.
- probe() verifies a provider before it is used (never assumed): package / binary / key presence,
  and with online=True a free network call (no generation, no cost).
- route() picks the first verified provider. Paid providers are skipped unless allow_paid=True,
  and agent-side providers (called by Claude through a connector, not by Python) are reported, not run.
- log_usage() writes a provider_usage record for every real run. Credentials are never read out.
"""
from __future__ import annotations

import json, os, shutil, ssl, subprocess, urllib.error, urllib.request
from dataclasses import dataclass, field
from pathlib import Path

FORGE = Path(__file__).resolve().parent
POLICY = FORGE / "config" / "providers.json"
CA = "/root/.ccr/ca-bundle.crt"          # cloud sandbox proxy CA; absent elsewhere (Windows uses the system store)


@dataclass
class Probe:
    status: str                          # provider_usage status enum
    detail: str = ""
    online: bool = False


@dataclass
class Choice:
    capability: str
    provider: str | None
    candidates: list = field(default_factory=list)   # [{provider, status, paid, side, reason}]

    @property
    def ok(self) -> bool:
        return self.provider is not None


def load_policy(path: Path = POLICY) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _pkg(name: str) -> bool:
    from importlib import metadata
    try:
        metadata.version(name)
        return True
    except metadata.PackageNotFoundError:
        return False


def _env(*names: str) -> bool:
    return any(os.environ.get(n) for n in names)     # presence only


def _ssl_ctx():
    return ssl.create_default_context(cafile=CA if os.path.exists(CA) else None)


def http_reachable(host: str, timeout: float = 8.0) -> tuple[bool, str]:
    """True if the host answers at all (any HTTP status). Blocked hosts fail at the proxy or DNS."""
    try:
        req = urllib.request.Request(f"https://{host}/", method="HEAD", headers={"User-Agent": "forge-probe"})
        urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx())
        return True, "200"
    except urllib.error.HTTPError as e:
        # a 403 from the sandbox proxy means "not allowed"; any other HTTP status came from the site itself
        if e.code == 403 and "proxy" in str(e.headers).lower():
            return False, "blocked by network policy"
        return True, f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001
        msg = str(getattr(e, "reason", e))
        return False, ("blocked by network policy" if "403" in msg or "Tunnel" in msg else msg[:120])


# ------------------------------------------------------------------ probes (one per provider id)
def _probe_edge_tts(online: bool, policy: dict) -> Probe:
    if not _pkg("edge-tts"):
        return Probe("not_installed", "pip install edge-tts")
    if not online:
        return Probe("available", "package installed (network not probed)")
    voice = policy.get("defaults", {}).get("voice", "ar-IQ-BasselNeural")
    code = ("import asyncio,json,os,sys\n"
            f"CA={CA!r}\n"
            "if os.path.exists(CA):\n import certifi; certifi.where=lambda: CA\n"
            "import edge_tts\n"
            "v=asyncio.run(edge_tts.list_voices())\n"
            f"print(json.dumps(any(x['ShortName']=={voice!r} for x in v)))\n")
    import sys
    try:
        r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return Probe("unavailable", "voice list timed out", True)
    if r.returncode:
        err = (r.stderr.strip().splitlines() or ["error"])[-1][:160]
        return Probe("blocked_network" if "403" in err or "Tunnel" in err else "unavailable", err, True)
    return Probe("available", f"voice list fetched, {voice} present", True) if r.stdout.strip() == "true" \
        else Probe("unavailable", f"{voice} missing from voice list", True)


def _probe_numpy(online, policy) -> Probe:
    return Probe("available", "numpy installed") if _pkg("numpy") else Probe("not_installed", "pip install numpy")


def _probe_hyperframes(online, policy) -> Probe:
    if not shutil.which("npx"):
        return Probe("not_installed", "install Node.js 20+ (npx)")
    if not shutil.which("ffmpeg"):
        return Probe("not_installed", "ffmpeg is needed for rendering")
    if not online:
        return Probe("available", "npx + ffmpeg on PATH (package not fetched)")
    ver = policy.get("defaults", {}).get("hyperframes", "0.10.46")
    try:
        r = subprocess.run([shutil.which("npx"), "--yes", f"hyperframes@{ver}", "--version"], capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return Probe("unavailable", "npx timed out", True)
    out = (r.stdout or r.stderr).strip().splitlines()
    return Probe("available", f"hyperframes {out[-1] if out else ver}", True) if r.returncode == 0 \
        else Probe("unavailable", (out[-1] if out else "npx failed")[:160], True)


def _probe_key_only(env_names, impl: bool, host: str):
    def f(online, policy) -> Probe:
        if not _env(*env_names):
            return Probe("no_key", f"set {' or '.join(env_names)} (value is never printed)")
        if not impl:
            return Probe("unavailable", "key present, but no Python adapter is implemented yet")
        if online:
            ok, why = http_reachable(host)
            return Probe("available" if ok else "blocked_network", f"{host}: {why}", True)
        return Probe("available", "key present (network not probed)")
    return f


def _probe_agent_side(online, policy) -> Probe:
    return Probe("unavailable", "agent-side connector: Claude checks it in the session; see the latest provider_usage record")


def _probe_pkg(name, hint):
    return lambda online, policy: Probe("available", f"{name} installed") if _pkg(name) else Probe("not_installed", hint)


PROBES = {
    "edge-tts": _probe_edge_tts,
    "local-numpy-synth": _probe_numpy,
    "local-procedural": lambda online, policy: _probe_numpy(online, policy) if shutil.which("ffmpeg") else Probe("not_installed", "ffmpeg is needed"),
    "hyperframes": _probe_hyperframes,
    "elevenlabs-api": _probe_key_only(("ELEVENLABS_API_KEY",), impl=False, host="api.elevenlabs.io"),
    "elevenlabs-mcp": _probe_agent_side,
    "gemini": _probe_key_only(("GEMINI_API_KEY", "API_KEY"), impl=False, host="generativelanguage.googleapis.com"),
    "faster-whisper": _probe_pkg("faster-whisper", "pip install faster-whisper (large model download)"),
    "edge-tts-word-boundary": lambda online, policy: _probe_edge_tts(False, policy) if _pkg("edge-tts") else Probe("not_installed", "pip install edge-tts"),
}


def probe(provider: str, online: bool = False, policy: dict | None = None) -> Probe:
    policy = policy or load_policy()
    fn = PROBES.get(provider)
    if fn is None:
        return Probe("unavailable", "no probe registered for this provider")
    try:
        return fn(online, policy)
    except Exception as e:  # noqa: BLE001  a probe must never crash the router
        return Probe("unavailable", f"probe error: {type(e).__name__}")


def route(capability: str, allow_paid: bool = False, online: bool = False, policy: dict | None = None,
          probes: dict | None = None) -> Choice:
    """First provider in policy order that is verified available, local-runnable and allowed.
    `probes` (provider -> Probe) lets tests and callers inject results instead of probing."""
    policy = policy or load_policy()
    cap = policy["capabilities"].get(capability)
    if cap is None:
        raise KeyError(f"unknown capability {capability!r}")
    choice = Choice(capability, None)
    for pid in cap["order"]:
        meta = policy["providers"][pid]
        pr = (probes or {}).get(pid) or probe(pid, online, policy)
        row = {"provider": pid, "status": pr.status, "paid": meta["paid"], "side": meta["side"], "reason": pr.detail}
        if choice.provider is None:
            if pr.status != "available":
                row["skipped"] = "not verified available"
            elif meta["paid"] and not allow_paid:
                row["skipped"] = "paid: needs explicit permission (--allow-paid)"
            elif meta["side"] != "local":
                row["skipped"] = "agent-side: Claude calls it through its connector, not this script"
            else:
                choice.provider = pid
                row["chosen"] = True
        choice.candidates.append(row)
    return choice


def usage_record(provider: str, capability: str, status: str, checked_at: str, project_id: str | None = None,
                 calls: int = 0, notes: str = "", fallback_from: list | None = None, paid: bool = False) -> dict:
    stamp = checked_at.replace("-", "").replace(":", "").lower()
    rec = {"schema": "provider_usage/1", "id": f"{provider}-{project_id or 'env'}-{stamp}"[:80].rstrip("-."),
           "provider": provider, "capability": capability, "status": status, "checked_at": checked_at,
           "method": "forge run", "calls": calls}
    if project_id:
        rec["project_id"] = project_id
    if not paid:
        rec["cost"] = {"amount": 0, "unit": "USD"}
    if fallback_from:
        rec["fallback_from"] = fallback_from
    if notes:
        rec["notes"] = notes[:500]
    return rec
