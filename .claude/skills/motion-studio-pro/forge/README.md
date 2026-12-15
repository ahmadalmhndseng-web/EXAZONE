# MOTIONFORGE: data and control layer for motion-studio-pro

`forge/` sits beside the skill's `scripts/` and does not change how the skill works. It adds:

| What | Where |
|---|---|
| Decisions log (every architectural change) | `DECISIONS.md` |
| 16 versioned JSON Schemas (draft 2020-12) | `schemas/` |
| Records: one JSON file per record, the source of truth | `data/<kind>/` |
| SQLite index, rebuilt from the records (not committed) | `db/forge.sqlite` |
| Cross-platform CLI (Linux / Windows 11 / macOS) | `forge.py` |
| Provider registry + routing policy | `config/providers.json`, `providers.py` |
| Video analysis engine (ffmpeg + numpy) | `analysis.py` |
| Motion library spec + browser verifier | `motion_library.py`, `tools/verify_motion.cjs` |
| Orchestrator + pipeline + agents | `orchestrator.py`, `config/pipeline.json`, `data/agents/` |
| Knowledge lifecycle (checks, approval, revalidation) | `knowledge.py`, `../references/approved-knowledge.md` |
| Reference copies / analysis sheets (git-ignored) | `refs/files/`, `analysis/<id>/` |
| Tests (unittest, standard library) | `tests/` |

## Setup (both OSes)
```
python -m pip install -r .claude/skills/motion-studio-pro/forge/requirements.txt
```
On Linux use `python3`; on Windows use `py` or `python`. Also needed on PATH: ffmpeg/ffprobe (QA, voice), git (pinned engines), Node/npx (render).

## Commands (run from the repo root)
```
python forge/forge.py doctor [--online] [--record]   # environment snapshot: tools, packages, verified providers
python forge/forge.py route <capability> [--allow-paid] [--online]   # which provider would be used, and why
python forge/forge.py voice <project> [keys] [--dry-run] [--allow-paid]   # routed TTS + usage log
python forge/forge.py scan                  # register new projects; existing records are never overwritten
python forge/forge.py validate              # all records + DECISIONS.md
python forge/forge.py db build | db export [--out f.json]
python forge/forge.py audio <project>       # runs the project's PINNED audio engine
python forge/forge.py verify-engines        # regenerate in a temp copy, compare with the golden hash
python forge/forge.py ref add <files...> [--usage study_only|reusable_with_credit|owned_by_user] [--attribution ..]
python forge/forge.py ref list
python forge/forge.py batch [--refs] [--projects]  # analyse pending references (and/or all our renders)
python forge/forge.py analyse <project|ref-id|render-file>
python forge/forge.py compare                      # pacing / energy / tempo / loudness / palette side by side
python forge/forge.py calibrate                    # accuracy of the analysis on our renders vs events.js
python forge/forge.py motion list [--tag impact] [--category text]   # ✓ = verified in a browser
python forge/forge.py motion show <id...>         # full record: call, use, sfx, measured duration
python forge/forge.py motion build | verify | coverage | styles
python forge/forge.py knowledge list | check [ids]  # candidates, their three checks, approved items
python forge/forge.py knowledge approve <id> --said "<the user's words>"   # ONLY after the user approved it
python forge/forge.py knowledge reject <id> --reason ".."  |  revalidate  |  doc
python forge/forge.py pipeline | agents
python forge/forge.py status [project]            # every stage: done / stale / unverified / todo / blocked / skip
python forge/forge.py next <project>               # next stage, its agent, exact command or instruction
python forge/forge.py run <project> [stage] [--force]   # automatic stages only, gate checked and recorded
python forge/forge.py stage <project> <stage> [--said "<the user's words>"]   # creative / human stages
python forge/forge.py adopt [project]              # record a project made before the orchestrator
python forge/forge.py gen recipes | list [project] | plan <project> --kind image|video --purpose "..." (--recipe R [--param k=v] | --prompt "...")
python forge/forge.py gen approve <id> --said "<user's words>" | run <id> | register <id> <file> | reject <id> --reason "..."
python forge/forge.py qa <project> <video> [--record] [--quick] [--no-layout]   # contact sheet, loudness + deep checks (qa_deep.py, config/qa.json)
python -m unittest discover -s .claude/skills/motion-studio-pro/forge/tests -v    # FORGE_FAST=1 skips slow tests, FORGE_ONLINE=1 adds real free network calls
```
(`forge/forge.py` is shorthand for `.claude/skills/motion-studio-pro/forge/forge.py`.)

## Providers (D-010 to D-013)
Capabilities: tts, music, sfx, render, llm, transcription, image, video. Each has an order in `config/providers.json`.
A provider is used only if its probe verifies it now. Paid ones need `--allow-paid` for that run.
Connector-only ones (ElevenLabs MCP) are never run by scripts. Current cloud state: tts = edge-tts,
music/sfx = local synth, render = hyperframes, transcription = edge-tts word timings (own voice only);
llm, image and video have no provider.

## References and analysis (D-014 to D-017)
Add a reference with `ref add`: the file is copied (never moved), hashed and marked `study_only` by default.
The media stays out of git; only the record is committed. `batch` measures each pending video into a
`video_analysis` record: shots and transitions, pacing, motion energy, palette, brightness/contrast/saturation,
tempo (only when confident), loudness, and a keyframe sheet to look at. Measurements only: no frames,
logos or text from a reference go into a record.

Accuracy on our renders: transition precision 1.0, recall 0.78-0.88 (drum-driven ads); tempo exact on drum
beds, blank on voice-led beds. Blind spot: the first 0.4 s.

## Motion library (D-018 to D-021)
50 records describe the moves already in motion-kit.js and the 3D film: 32 motions (text, entrances, emphasis,
loops), 7 transitions, 11 camera moves. Each names its function, an example call, when to use it and its SFX.
`motion verify` runs every call twice in headless Chromium and keeps only what threw nothing, moved, and
moved identically both times. Creative styles are measured from delivered projects (palette, pacing, fonts, sound).

## Orchestration (D-025 to D-027)
brief -> design -> voice -> sound -> mix -> check -> render -> qa -> review -> deliver. Claude orchestrates and
plays the seven agent roles; none may publish, spend or delete. A stage is done when its recorded input hashes
match the files now, so editing events.js makes sound (and what follows) stale. Review and delivery close only
with the user's words, and delivery means the user delivered: nothing is uploaded.

## Knowledge (D-022 to D-024)
Candidate -> quality + provenance + executability checks (each must pass; the executability check is a real
unittest) -> the user approves in their own words -> `references/approved-knowledge.md`, which the skill reads.
`revalidate` suspends any approved rule whose check starts failing. Nothing is ever approved automatically.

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
