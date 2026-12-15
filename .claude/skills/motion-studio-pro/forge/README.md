# MOTIONFORGE: data and control layer for motion-studio-pro

`forge/` sits beside the skill's `scripts/` and does not change how the skill works. It adds:

| What | Where |
|---|---|
| Decisions log (every architectural change) | `DECISIONS.md` |
| 16 versioned JSON Schemas (draft 2020-12) | `schemas/` |
| Records: one JSON file per record, the source of truth | `data/<kind>/` |
| SQLite index, rebuilt from the records (not committed) | `db/forge.sqlite` |
| Cross-platform CLI (Linux / Windows 11 / macOS) | `forge.py` |
| Tests (unittest, standard library) | `tests/` |

## Setup (both OSes)
```
python -m pip install -r .claude/skills/motion-studio-pro/forge/requirements.txt
```
On Linux use `python3`; on Windows use `py` or `python`. Also needed on PATH: ffmpeg/ffprobe (QA, voice), git (pinned engines), Node/npx (render).

## Commands (run from the repo root)
```
python forge/forge.py doctor [--record]     # tools, packages, providers (key presence only, never values)
python forge/forge.py scan                  # register new projects; existing records are never overwritten
python forge/forge.py validate              # all records + DECISIONS.md
python forge/forge.py db build | db export [--out f.json]
python forge/forge.py audio <project>       # runs the project's PINNED audio engine
python forge/forge.py verify-engines        # regenerate in a temp copy, compare with the golden hash
python forge/forge.py qa <project> <video> [--record]   # contact sheet + loudness (port of scripts/qa.sh)
python -m unittest discover -s .claude/skills/motion-studio-pro/forge/tests -v    # FORGE_FAST=1 skips slow tests
```
(`forge/forge.py` is shorthand for `.claude/skills/motion-studio-pro/forge/forge.py`.)

## Audio engines (see D-004)
Each project record pins the engine that made its sound:
- `legacy`: the project's own frozen `tools/make_audio.py` (sha256-pinned; refused if edited).
- `canonical_at_commit`: the skill's `scripts/make_audio.py` read from git at a fixed commit.
- `canonical`: the current skill script. Use this for new projects.

`verify-engines` must stay green. If a change to `scripts/make_audio.py` makes a `canonical` project fail,
pin that project to the previous commit (`canonical_at_commit`) and add a decision entry.

## Rules the schemas enforce (D-007)
- Knowledge needs quality, provenance and executability checks to all pass, plus `approved_by: "user"`.
- No credential-like keys anywhere in a record.
- Agents can never publish, spend or delete sources.
- Paths are repo-relative POSIX paths, so they mean the same thing on every OS.
