# MOTIONFORGE: decisions log

Every architectural decision and change is recorded here, newest last. Format is parsed by
`forge.py validate` / `db build` (schema `decision/1`): `## D-### — title`, then `- **Field:** value`
lines (Date, Status, Context, Decision, Consequences, optional Supersedes). Never rewrite an old entry:
add a new one that supersedes it.

## D-001 — MOTIONFORGE is the existing motion-studio-pro system
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The master directive names a "MOTIONFORGE" system. The read-only audit found no folder, repo or code by that name; the real working system is the motion-studio-pro skill plus the HyperFrames projects in the EXAZONE repo. The user approved this mapping ("1-اعتمد").
- **Decision:** MOTIONFORGE = `.claude/skills/motion-studio-pro` inside EXAZONE. New layers are added under `motion-studio-pro/forge/`; nothing is rebuilt from scratch and the EXAZONE Vite/Gemini app is left untouched.
- **Consequences:** One home for the system; the skill keeps working exactly as before because forge/ is additive.

## D-002 — Two environments: cloud Linux now, Windows 11 compatible
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user chose "both": production runs in the cloud Linux container, but scripts must also run on Windows 11.
- **Decision:** New tooling is Python with pathlib and list-form subprocess calls only (no bash, no shell=True). Every text read/write names `encoding="utf-8"` (Windows defaults to cp1252, which breaks Arabic). Records store repo-relative POSIX paths. Linux-only helpers (`fc-list`, `/root/.ccr` CA bundle) are guarded. `scripts/qa.sh` is kept; `forge.py qa` is its cross-platform equivalent.
- **Consequences:** Tested on Linux here; Windows behaviour is covered by static tests (encoding, paths, no shell) but not yet run on a real Windows machine.

## D-003 — Reference library deferred
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user answered "later" for supplying reference videos.
- **Decision:** Build the data layer and test it on the repo's own projects and renders. Reference, video-analysis, motion/camera signature schemas exist now but hold no reference data yet.
- **Consequences:** Phase 4 (reference batch) waits for the user's material. References are `study_only` by default: no brand, character or look is copied.

## D-004 — Duplicated audio engines are frozen as pinned legacy engines, not redirected
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** `make_audio.py` exists in four versions (motion-ad = talabatey-ad, talabatey-family, skill). A parity test showed the canonical skill engine produces different audio for the old projects (it grew new moods/SFX), while each old engine still reproduces its delivered `audio/mix.wav` bit-for-bit. Redirecting old projects to the canonical engine would silently change delivered work.
- **Decision:** Old `tools/*.py` files stay byte-identical. Each project record pins its engine (`kind: legacy`, path, sha256, golden output hash); `forge.py audio` runs the pinned engine and refuses if the script changed; `forge.py verify-engines` regenerates in a temp copy and compares hashes. New projects use the canonical `scripts/` engines. The duplication is now documented and guarded instead of deleted.
- **Consequences:** No deletion, no behaviour change. The talabatey-family `make_vo.py`/`mix_vo.py` are recorded as legacy and superseded by `scripts/make_vo.py`/`mix_vo.py`.

## D-005 — Canonical scripts made Windows-safe without changing output
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** `scripts/*.py` read and wrote text with the platform default encoding, and `new_project.py` crashed where `fc-list` is missing.
- **Decision:** Added `encoding="utf-8"` to every `read_text`/`write_text` in `scripts/`, and guarded the `fc-list` call. Verified that `make_audio.py` output for ac-filter is bit-identical before and after (sha256 bdcc5b55…).
- **Consequences:** Same output on Linux; Arabic files no longer break on Windows.

## D-006 — Data layer: versioned JSON Schemas + JSON records + derived SQLite index
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Knowledge and project state lived only in markdown and folder layout; the directive asks for schemas, a database and a decision log.
- **Decision:** 16 JSON Schemas (draft 2020-12) in `forge/schemas/`, one shared `common` file. Every record carries `"schema": "<kind>/1"` as kind + version. Source of truth is one JSON file per record under `forge/data/<kind>/` (diff-able in git). `forge/db/forge.sqlite` is rebuilt from those files by `forge.py db build` and is not committed; `db export` writes one JSON bundle.
- **Consequences:** Schema changes bump the version (`project/2`) and keep the old file. Validation needs `jsonschema` (see forge/requirements.txt).

## D-007 — Safety rules enforced by schema, not by convention
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Directive: never expose credentials; never approve unverified knowledge; never auto-publish, purchase or delete sources.
- **Decision:** `approved_knowledge` requires quality, provenance and executability all `pass` and `approved_by: "user"`; a `knowledge_candidate` cannot be `approved` unless its three checks pass. `provider_usage` rejects credential-like keys, and the validator rejects them in any record. `agent` records fix `may_publish`, `may_spend` and `may_delete_sources` to `false`. `doctor` reports only whether a key variable is set, never its value.
- **Consequences:** A record that breaks a rule fails `forge.py validate` and the test suite.

## D-008 — Existing projects registered from what is already on disk
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Six HyperFrames projects exist in the repo with renders.
- **Decision:** `forge.py scan` creates a record only for projects without one (never overwrites), reading size from index.html, duration/mood from events.js, render fps/duration/loudness from ffprobe/ffmpeg, and hashes of renders and engines. Placeholders and credits are added by hand from facts the user gave.
- **Consequences:** Records describe the repo as it is at registration; later renders append history records.

## D-009 — Leftover arabic-chat-ad folder documented, not removed
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** `.claude/skills/arabic-chat-ad/assets/template/{assets,audio}` remains on disk as empty, untracked folders from the skill that motion-studio-pro replaced. Git does not track empty folders, so it exists only in this container.
- **Decision:** Leave it in place (no deletion without the user's say-so). It holds no files and nothing reads it.
- **Consequences:** None for other machines. The user may delete it at any time.
