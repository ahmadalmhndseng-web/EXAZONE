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

## D-010 — Provider registry and routing policy
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 3. Directive rule 7: never assume an API or AI provider is available without verification. The audit found edge-tts working, ElevenLabs without credits, Gemini without a key, and no image/video generator.
- **Decision:** `forge/config/providers.json` (schema `provider_policy/1`) lists every provider with `paid`, `side` (local script or agent-side connector) and the hosts it needs, plus a preference order per capability. `forge/providers.py` verifies each provider with a probe before use and `route()` picks the first verified, allowed one; every skipped candidate carries its reason.
- **Consequences:** Adding a provider = one policy entry + one probe + (for local providers) one adapter. Capabilities with no provider (image, video, llm here) return "none available" instead of failing later.

## D-011 — No paid provider without explicit permission; agent-side providers are never run by scripts
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Directive: do not purchase services. ElevenLabs charges per generation and must never be retried.
- **Decision:** `route()` skips paid providers unless `--allow-paid` is passed for that run. Connectors that only Claude can call (ElevenLabs MCP) are listed for visibility but never chosen by a script; Claude uses them only with the user's go-ahead, generations_count 1, no retries. A key in the environment is not enough: a provider also needs an implemented, verified adapter (ElevenLabs API and Gemini have none yet, and api.elevenlabs.io is blocked by the cloud network policy).
- **Consequences:** The default Iraqi voice path is edge-tts; it is verified online before every voice run.

## D-012 — Voice generation goes through the router and is logged
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Usage tracking was manual.
- **Decision:** `forge.py voice <project> [keys] [--dry-run] [--allow-paid]` routes TTS, runs the provider's adapter (edge-tts -> scripts/make_vo.py), and writes a `provider_usage` record (calls, cost 0 for free providers, the fallback trail) plus a `production_history` event. `forge.py audio` logs history too. Projects voiced by a frozen legacy script (talabatey-family) are refused, so delivered voice is never overwritten.
- **Consequences:** Additive optional fields `project_id` and `fallback_from` on `provider_usage/1` (compatible, so no version bump).

## D-013 — Environment snapshots replace per-provider doctor records
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** `doctor --record` wrote one provider record each (phase 2); a machine's state is better kept as one record, comparable across Linux and Windows.
- **Decision:** New schema `environment_snapshot/1` in `data/environment/<platform>-<date>.json`: tools, packages, every provider's probe, optional network check of the policy's own hosts (`--online`), and missing pieces with per-OS install hints (forge never installs anything). The phase-2 provider records stay as history.
- **Consequences:** Running `doctor --online --record` on the Windows 11 machine gives a side-by-side comparison with the cloud snapshot.

## D-014 — Phase 4 runs on our own renders until the user supplies references
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user asked to continue while references are deferred (D-003). An analysis engine is only trustworthy if its errors are measured, and our renders come with exact ground truth (events.js: hits, SFX moments, bpm; QA: loudness).
- **Decision:** Build intake + analysis now, calibrate it on the six projects (seven renders) and on a synthetic ffmpeg clip with known cuts, colours and tempo. Real references go through the same commands when they arrive.
- **Consequences:** Accuracy is stated in tests, not assumed. Measured: transition precision 1.0 and recall 0.78-0.88 on motion-ad, talabatey-ad and talabatey-family; dar-coffee 0.67/0.75; tempo exact on every drum-driven bed.

## D-015 — Reference intake copies, hashes and never commits third-party media
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Directive: do not delete source material; keep provenance. References are usually other people's work.
- **Decision:** `forge.py ref add <file> [--usage study_only|reusable_with_credit|owned_by_user]` copies the file into `forge/refs/files/` (git-ignored), never moves or edits the original, dedupes by sha256 and records the original name, size, usage and provenance. Default usage is `study_only`. Only the JSON record is committed.
- **Consequences:** A fresh clone has the records but not the media; re-add the files to re-analyse. Analyses store measurements, never frames, logos or text from the reference, so nothing can be copied by accident.

## D-016 — Analysis engine: window-based change detection, measured palette/look/motion, comb-filter tempo
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Motion-graphics transitions are animated (wipes, pushes, pops), so frame-to-frame difference misses most of them (only 4 of 9 found in motion-ad in the first prototype). A single autocorrelation peak returned half tempo (60 for 120).
- **Decision:** `forge/analysis.py` (ffmpeg + numpy only) samples 10 fps, scores change between the 0.4 s before and after each point (pixel + colour-histogram distance), keeps peaks above max(0.45, 2x median) at least 0.8 s apart, and labels them cut (score >= 1) or soft. Motion energy excludes the jump at hard cuts. Palette = deterministic k-means with shares. Tempo = comb over the onset autocorrelation, reported only when confidence >= 0.9; otherwise left blank. Re-running an analysis replaces its record (derived data).
- **Consequences:** Known limits: no boundary can be found in the first 0.4 s; tempo is blank for voice-led beds (ac-filter, true 96) and was wrong (78.5 for 100) on the sparse "luxury" bed of the vo-explainer demo, so tempo is an estimate on non-drum music. Chat-bubble pops register as soft changes, which is correct for pacing.

## D-017 — Schema additions for analysis and intake are optional fields on version 1
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The engine measures more than the phase-2 schema described.
- **Decision:** Added optional fields: video_analysis `source`, `source_sha256`, `palette_share`, `look`, `motion`, `keyframe_sheet`, shot `energy`/`boundary`, pacing `changes_per_min`, audio `onsets_per_min`/`bpm_confidence`, method `params`; reference `original_name`, `size_bytes`, `analysis_id`. Existing records stay valid, so the versions stay `/1` (same rule as D-012).
- **Consequences:** Any field that becomes required, or changes meaning, needs `/2`.

## D-018 — Motion library = records describing the moves the studio already owns
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 5. The working moves live in `assets/shared/vendor/motion-kit.js` (35 public functions) and in the delivered 3D film. Directive rules 1, 2 and 5: preserve, don't rebuild, no duplicate modules.
- **Decision:** `forge/motion_library.py` describes the existing moves; it does not re-implement them. `forge.py motion build` writes 32 motion_signature, 7 transition_preset and 11 camera_signature records (4 2D from the kit, 7 3D from ac-filter-3d), each with the function it calls, an example call, when to use it, tags and the SFX that sells it. Coverage is enforced: every kit move has a record and every record points at code that exists.
- **Consequences:** motion-kit.js stays the single implementation. A new move = code in the kit + one entry in motion_library.py.

## D-019 — A move counts as verified only after it ran in a browser and measurably moved
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Directive: executability verification before anything is trusted.
- **Decision:** `forge.py motion verify` runs every call twice in headless Chromium (node + Playwright, `tools/verify_motion.cjs`) on a fixture page with GSAP + motion-kit, samples the probed elements 13 times along the timeline, and passes only if it did not throw, the probe matched elements, something changed, and both runs are identical (deterministic). The measured timeline length becomes `duration_s`. Rebuilding drops a record's verification if its call changed. 3D camera moves are verified by evidence: the delivered render they were used in.
- **Consequences:** 50/50 verified. Tests prove the verifier fails a throwing call, a no-op and a probe that matches nothing. Needs node + Playwright; on Windows: `npm i -g playwright` and `npx playwright install chromium`.

## D-020 — Creative styles are measured from delivered projects, not invented
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The schema needs styles; inventing palettes or rules would be unverified knowledge.
- **Decision:** `forge.py motion styles` builds one creative_style per project from its video analysis (palette, pacing, motion energy, look), its declared @font-face families and its events.js mood/bpm. `do`/`dont` stay empty until the user approves rules (phase 6).
- **Consequences:** Finding: all six projects use Cairo as their only font; typographic variety is the clearest gap in the current style range.

## D-021 — motion-kit return-time bug recorded, not silently fixed
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Verification measured `MK.textIn(..., {style:"slam"})` at 0.50 s for 3 words, while its return value implies 0.88 s (it uses dur 0.7 instead of 0.32).
- **Decision:** Leave motion-kit.js unchanged (changing it alters the timing of any delivered project that chains on the return value if re-rendered). Recorded as knowledge candidate `textin-slam-return-time`, pending the user's decision.
- **Consequences:** If approved, fix the kit, re-run `motion verify` and re-check the projects that use slam.

## D-022 — Knowledge is approved only by the user, in their own words, after three checks pass
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 6. Directive: "Knowledge Approval: Quality, provenance, and executability verification required" and "do not approve unverified permanent knowledge".
- **Decision:** `forge/knowledge.py` runs three automatic checks on every candidate. **Quality:** specific (a number, a function or a file), one rule, 40-600 characters, no near-duplicate (similarity above 0.85). **Provenance:** every evidence item resolves to a project, file, reference, QA report or test that exists. **Executability:** the candidate names one unittest (`tests/<file>.py::<Class>::<method>`) and it passes now; a skipped check counts as not proven. `knowledge approve <id> --said "<the user's words>"` re-runs the checks, refuses if any fails, and stores the user's words. Claude runs it only after the user approves that candidate in the conversation; checks never approve anything by themselves.
- **Consequences:** Tests prove that a vague statement, a duplicate, unresolvable evidence, a failing check and a skipped check all block approval, and that approval without the user's words is refused.

## D-023 — Approved knowledge reaches the skill through a generated document; failing rules are suspended
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Approved rules must change how work is done, and must not silently rot.
- **Decision:** Approval writes `data/knowledge/approved/<id>.json` and regenerates `references/approved-knowledge.md`, which SKILL.md tells Claude to read. `knowledge revalidate` re-runs every approved rule's check: a failing rule is marked `suspended` with the reason and dropped from the document (the record is kept); it returns to `active` when its check passes again. Rejections keep the record with who, when and why.
- **Consequences:** The document only ever lists active, user-approved, currently-passing rules.

## D-024 — The first four candidates got executable checks against real code and delivered projects
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The phase-2 candidates had prose evidence only.
- **Decision:** `tests/test_knowledge_rules.py` proves each rule: the portrait FOV maths plus the FOVs used in ac-filter-3d; `MK.captions` need(n) = 0.4 + 0.25n against the HyperFrames floor; the world layer hidden under the end card in the vo-explainer template and ac-filter; the `slam` return-time gap measured in Chromium. Evidence was rewritten to resolvable references. All four pass the three checks and wait for the user.
- **Consequences:** Conflict found while doing this: SKILL.md's gotcha says captions need 0.5 s + 0.3 s/word, while the code (and the candidate) use 0.4 + 0.25. If the user approves the candidate, the SKILL.md line is corrected to match.

## D-025 — Claude is the orchestrator; agents are roles with fixed powers
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 7. The directive asks for an orchestrator and agents. A separate autonomous runtime would duplicate the skill and act without the user.
- **Decision:** Seven agent records in `data/agents/` (director, animator, voice-producer, sound-designer, qa-reviewer, analyst, librarian) define each role's stages, skills and tools. Claude takes these roles (or hands one to a subagent when the user asks). Every agent has `may_publish`, `may_spend` and `may_delete_sources` fixed to false by the schema.
- **Consequences:** No background process acts on its own; every action happens in a session the user can see.

## D-026 — Pipeline as data, project state by content hash
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The pipeline lived only as prose in SKILL.md. File dates are useless for "is this up to date?" because every clone and checkout resets them, on Linux and Windows alike.
- **Decision:** `config/pipeline.json` (schema `pipeline/1`) lists 10 stages with kind (creative / auto / human), agent, dependencies, input and output globs, the command of each automatic stage and its gate (outputs exist; HyperFrames check `ok` with 0 errors; QA verdict not `fail`). `forge/orchestrator.py` stores the sha256 of a stage's inputs when it completes (`data/tasks/<project>.<stage>.json`), so status is done, stale (an input changed), unverified, todo, blocked or skip. `forge.py status | next | run | stage | adopt`.
- **Consequences:** `next` always names the next stage, its agent and its exact command or instruction. Voice and mix apply only when `vo_script.json` exists.

## D-027 — Machines run only automatic stages; people close review and delivery
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Directive: do not automatically publish. A render is not finished until a person has watched it.
- **Decision:** `run` executes only `auto` stages, refuses blocked ones unless `--force`, and records the gate's result even on failure. Creative stages are marked done by Claude only when their output files exist. Review and delivery are `human` stages: the schema forces their agent to be `user` and forbids a command, and `stage <id> --said "<the user's words>"` is the only way to close them. Delivery records that the user delivered; MOTIONFORGE never uploads anything. `adopt` records projects made before the orchestrator: only stages whose outputs exist and whose gate is "outputs exist", never check, QA, review or delivery.
- **Consequences:** Tried on ac-filter: adopted to mix, check ran (0 errors, 2 warnings; HyperFrames served its cached result for the unchanged project), render adopted, QA ran (-14.49 LUFS, TP -1.34); it now waits for the user's review.

## D-028 — The user approved the first four knowledge rules
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The four candidates of D-024 passed quality, provenance and executability. The user replied "1234 اعتمد".
- **Decision:** Approved portrait-fov-3d, caption-readability-floor, hide-world-under-endcard and textin-slam-return-time (`knowledge approve ... --said "1234 اعتمد"`, which re-ran all checks first). As announced in D-024, the SKILL.md caption gotcha now matches the approved rule (0.4 s + 0.25 s per word instead of 0.5 + 0.3). Approving the slam rule records the known gap; motion-kit.js is NOT changed, because fixing it is a separate decision (it could shift the timing of delivered projects on re-render).
- **Consequences:** `references/approved-knowledge.md` lists the four rules and the skill reads it before designing. `knowledge revalidate` re-runs their checks.

## D-029 — Deep QA measures what the rubric asks a person to spot
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 8. `forge qa` only made a contact sheet and measured loudness; the rubric's mechanical items (blank frames, frozen picture, hook, text under the app UI, captions too short to read, cuts off the sound) were left to the eye.
- **Decision:** `forge/qa_deep.py`, run by `forge qa` (and so by the pipeline's qa stage): ffmpeg blackdetect / freezedetect / silencedetect in one decode; hook and rhythm from the existing analysis engine (`analysis.onset_times` was split out of `audio_features`, whose output is unchanged); safe zones and reading time from `tools/probe_layout.cjs`, which plays the project's own `window.__timelines` in headless Chromium every 0.1 s and records where readable text is. Thresholds live in `config/qa.json` (schema `qa_policy/1`); the reading-time floor is the approved rule `caption-readability-floor` (0.4 s + 0.25 s/word). Results go into the quality report as optional fields (`checks`, `warnings`, `rubric`, `rubric_pending`, `evidence`, `report`), so older reports stay valid; `renders/qa/report.md` is the human-readable version and `safe-zone-N.png` frames show the worst offenders. `--quick` keeps the old behaviour; `--no-layout` skips Chromium.
- **Consequences:** Only two rubric criteria are scored by machine (hook, technical); the other eight stay `rubric_pending` for a person. The verdict is still `fail` or `needs_review`, never `pass` (D-027).

## D-030 — QA thresholds were calibrated on the seven delivered renders
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** First runs flagged things that are design, not defects.
- **Decision:** Motion threshold for the hook 0.15 (slow camera pushes measure 0.2–0.3, a still frame ~0.03–0.1). Silence or a frozen picture that runs to the end is the end card (pass, noted). Black under 0.3 s mid-video is a dip inside a transition (warn); longer, or at the start, fails. Text cut by the frame edge (scrolling out, marquees, giant background type) is not judged. Rhythm is judged against chance (share of the timeline within ±0.15 s of an onset) and skipped when chance is above 60 %, which is the case for every delivered render with a dense SFX/drum bed — so on those projects the check honestly says it cannot tell. Safe zones (top 12 %, bottom 20 %, left 5 %, right 11 % for 9:16) are a conservative guide, not measured from the apps.
- **Consequences:** Findings on delivered work, left for the user to decide (nothing was changed): talabatey-family-vo is -15.03 LUFS (fail); dar-coffee-demo has a 0.15 s dip to black at 6.2 s; talabatey-family's chat scrolls under the top UI zone and its typing indicators/member line change faster than the reading floor; ac-filter and ac-filter-3d show "مو عادي" for 0.7 s (floor 0.9 s); ac-filter-3d puts labels near the top-left corner; talabatey-ad shows "✓ وصل طلبك!" for 0.3 s.

## D-031 — QA output folders are not committed
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Contact sheets are ~4 MB each and rebuilt by every QA run; ac-filter and ac-filter-3d already ignored their `renders/`.
- **Decision:** The root `.gitignore` ignores `*/renders/qa/`. The quality report JSON (in `forge/data/quality_reports/`) is the committed record; it holds every measured value.
- **Consequences:** Paths to contact sheets and evidence frames in a report point at files that exist only where QA ran; re-run `forge qa` to rebuild them.

## D-032 — Image and video generation sit behind a cost gate, with a free local generator first
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Phase 9 of the roadmap ("image and video generation: when a provider and credits exist, after the user approves the cost"). Checked without spending (ElevenLabs `account_get_usage`, read-only): the connector can make images and video, but the account has 2 of 30,104 credits left until 2027-01-03. No other image/video provider is verified (Gemini has no key; api.elevenlabs.io is not on the network allowlist).
- **Decision:** New record kind `generated_asset/1` (`data/assets/`). Lifecycle `plan -> [approve --said, paid only] -> run | register -> generated`, or `reject`. The schema refuses a paid asset that is approved or generated without `approval.by = user` and the user's words, and a generated asset without its output (path + sha256) and rights. `gen run` only runs local recipes; agent-side providers are never called from Python: Claude calls the connector once after approval and records the file with `gen register`. A generated file is never re-made over or deleted by forge. Capability order for image and video: `local-procedural`, then `elevenlabs-mcp`.
- **Consequences:** Nothing can spend money without the user's words in the record. Two provider_usage records note the checked balance (the account's subscription link is deliberately not stored).

## D-033 — The local generator is procedural, seeded and original
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Most ads need backgrounds, light and texture, not photoreal images; those can be made here for free.
- **Decision:** `forge/generation.py` recipes: `gradient` (dithered, no 8-bit banding), `bokeh` (soft discs, screen blend), `grain` (overlay tile), `bokeh-drift` (discs moving on closed loops: the clip loops without a jump). numpy draws, ffmpeg encodes (video drawn at half size and scaled up; 4 s at 1080x1920 takes ~2.5 s). Same parameters and seed give the same file. Output goes to `<project>/assets/generated/<id>.png|mp4`; rights `original_procedural`.
- **Consequences:** No model, no samples, no third-party look. Photoreal or product images still need a paid provider (or the user's own photos).

## D-034 — The bundled Cairo 400 and 700 files were swapped; fixed in the skill, delivered projects left as delivered
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Building the font library, a specimen showed Cairo 700 thinner than 400. The files' own OS/2 weight: `Cairo-400.ttf` = 700, `Cairo-700.ttf` = 400, since the first commit that added them. Every project copied them, so body text was rendered bold and "bold" labels regular in all six delivered videos.
- **Decision:** Swapped the two files in `assets/shared/fonts/` (new projects get the right weights). `font_library.py verify` and `tests/test_fonts.py` now check that every bundled file's weight matches its name. The three templates pass `hyperframes check` with the corrected fonts (layout 0 errors; their remaining errors are the expected missing `audio/final.wav` of a bare template and a contrast error that exists with the old fonts too). Delivered projects keep their copies: correcting them changes text width and needs a re-render and a review per project, which is the user's call.
- **Consequences:** New projects look as designed; old ones look as delivered until the user decides.

## D-035 — A bundled Arabic font library with mood pairings
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Every delivered project used Cairo only; the design-system pairings needed a network download per project.
- **Decision:** `assets/shared/fonts-library/` holds Tajawal, Lalezar, El Messiri, IBM Plex Sans Arabic, Aref Ruqaa, Noto Naskh Arabic and Changa (14 files, 1.9 MB, SIL OFL 1.1, licences beside them, sha256 in `library.json`). Seven pairings (modern, friendly, street, premium, heritage, corporate, playful). `scripts/font_library.py apply` (and `new_project.py --fonts`) writes `fonts/brand.css`, mapping weight ranges onto one family "Brand" (≤550 body, 551–750 bold body, ≥751 display) and points `--font-display/--font-body` at it, so templates switch fonts without class edits and no weight is synthesised. Coverage check: Arabic letters, harakat and Arabic-Indic digits (the rare U+063B–063F letters are not required).
- **Consequences:** Fonts are local at render time on Linux and Windows; adding a family means listing it in `library.json` and running `fetch` then `verify`.

## D-036 — QA fails on undeclared placeholder text
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** Stand-ins such as "شركة الصيانة", 07XX XXX XXXX and @yourhandle must never reach a client or the public.
- **Decision:** `qa_deep.check_placeholders` reads the composition's visible text (not scripts or the page title) against `config/qa.json` patterns plus the project's declared `placeholders`. Undeclared = fail; declared = warn until replaced. The first run found `@yourbrand` on motion-ad's end card, undeclared; it was added to that project's record.
- **Consequences:** A project with stand-ins cannot pass QA silently.

## D-037 — The layout probe runs the page the way HyperFrames does
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** ac-filter-3d reported its 3D labels stuck in the top-left corner: from `file://` the three.js modules never loaded, and the probe did not send the `hf-seek` event the scene listens to.
- **Decision:** `probe_layout.cjs` serves the project over loopback HTTP, waits for `window.__hf.buildReady`, dispatches `hf-seek` after every seek, skips `[data-layout-ignore]` and does not judge `[data-layout-allow-safe-zone]` against the safe zones (HyperFrames' own attributes). Reading time compares with a small epsilon so an exact fit is not flagged.
- **Consequences:** The probe now agrees with the rendered frames (checked at 10.5 s on ac-filter-3d: the "الفلتر" label really is cut at the right edge).

## D-038 — Fixes to delivered videos ship as -v2 files; originals stay
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user approved fixing the QA findings ("ابدي"). Delivered files are evidence of what the client got.
- **Decision:** talabatey-family-vo: the video stream is copied untouched and only the audio is re-normalised (two-pass loudnorm, dynamic because a linear gain would have clipped the -1.0 dBTP peak) to -14.14 LUFS / -1.27 dBTP → `talabatey-family-vo-60fps-v2.mp4`. ac-filter-3d: 3D-anchored labels are clamped inside the safe area in `renderAt`, re-rendered to `ac-filter-3d-30fps-v2.mp4`. Not changed, with reasons: talabatey-ad "✓ وصل طلبك!" (0.3 s) and motion-ad/talabatey-ad "✓ تم الطلب" sit on the scooter-arrival and tap SFX, and lengthening them shifts the synced audio; ac-filter "مو عادي" (0.75 s) is bound to the voice line; dar-coffee-demo's 0.15 s dip is inside a deliberate blur transition; talabatey-family's messages scrolling under the top UI are already-read chat history.
- **Consequences:** Each v2 has its own QA report; the originals' reports remain.

## D-039 — The user's pasted headline became a HyperFrames project
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user pasted an HTML composition ("إيقاع سينمائي متقن": GSAP from a CDN, a global `window.seekTo`) and asked to convert it ("الاثنين، ابدي بتحويل الكود لمشروع HyperFrames").
- **Decision:** `cinematic-headline/` was scaffolded with `new_project.py --template kinetic-promo --fonts corporate` (IBM Plex Sans Arabic). Kept: the headline, the cyan/tungsten lights, the hairline rule, push-in and exit. Changed: GSAP is vendored, the paused timeline is registered in `window.__timelines["main"]` (HyperFrames seeks it; `window.seekTo` is not part of its contract), the shine is a per-word text-clipped gradient (an overlay span hid the words), the title starts at frame 0 as a blurred ghost (hook), the column is centred inside the 9:16 safe area. Added: grain, a vignette grade, original sound (`events.js` → make_audio, -13.97 LUFS). Rendered at 60 fps; `hyperframes check` and `forge qa` clean (hook 10, technical 10). Status `in_production` until the user reviews it.
- **Consequences:** Pasted code is converted, not copied: anything outside the HyperFrames contract is replaced and the change listed in the file's head comment.

## D-040 — Pattern-interrupt check in forge qa
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The pasted director skill asks for a pattern interrupt every 2.5–4 s.
- **Decision:** `qa_deep.check_interrupts` lists visual events (shot boundaries, and motion-energy peaks at least 1.8× the median of the previous 2 s, so ambient grain/drift sets the baseline) and warns when a stretch exceeds 4.0 s, ignoring the last 1.5 s end card and videos under 5 s. A first version that waited for stillness found none (ambient motion never stops) and was replaced. All 7 renders in the repo pass (longest 2.7–4.0 s). Thresholds in `config/qa.json` → `interrupt` (optional in the schema, so older policies still validate).
- **Consequences:** A warn, not a fail: a slow luxury spot may hold on purpose; the person decides.

## D-041 — Rules from the pasted director skill: four candidates, the rest deferred
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The pasted "pro-video-motion-director" skill brings rules from outside MOTIONFORGE. Knowledge needs an executable check and the user's own approval (D-022).
- **Decision:** Four candidates, each with a test in `tests/test_knowledge_rules.py`, all three checks passing, status pending the user: `pattern-interrupt-4s`, `no-linear-reveals` (linear easing stays legal for constant-speed motion, which the repo uses widely — the pasted "no linear easing" was narrowed to fades), `arabic-word-split-only`, `text-clip-padding` (found while building D-039). Not proposed, because nothing here can check them yet: cut on action, J/L cuts, the 180°/30° rules (need a footage-editing pipeline), AI-clip length 1.5–2.5 s and style locks (need a paid video provider, D-033). Conflicts kept as they are, on evidence: `window.seekTo` vs `__timelines` (HyperFrames contract), a symmetric 80 % safe zone vs the per-side zones of `config/qa.json`, a 2 s hook vs our first move ≤ 1 s.
- **Consequences:** Nothing from the paste is "approved knowledge" until the user approves each id by name.

## D-042 — The six delivered projects keep their Cairo files as they were
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The swapped Cairo weights were fixed in the shared font set (D-034), but the six delivered projects carry their own copies. The user was asked whether to fix them and render v2 files and answered "لا اريد تخطى" (skip it).
- **Decision:** No change to those projects and no v2 renders for this reason. New projects get the corrected fonts.
- **Consequences:** Re-rendering an old project from source would still use its old Cairo copies; the delivered MP4s are unaffected.

## D-043 — talabatey-hook-12s: a 12 s hook for «طلباتي» from the research brief
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user asked for web research (Eyecandy, Motionographer, Godly, Ads of the World) for a food-delivery app named «طلباتي», then «ابدي ببناء المشهد كامل بـ HyperFrames». The research could read search results only: the sites' pages were blocked by the session network, so techniques come from search summaries.
- **Decision:** `talabatey-hook-12s/` (kinetic-promo template, friendly pairing Tajawal): argument hook → Whip Transition (1.6 s) → Flash Cut of five foods on one plate (2.4–4.2 s) → Match Cut, the plate becomes the order button (4.2–5.5 s) → phone UI → push to a route map with a constant-speed courier → zoom to the end card. Only the app name was given, so there are no prices, offers, phone numbers or handles; foods and faces are Noto Color Emoji stand-ins for real footage. The end card starts at 9.6 s because HyperFrames wants a closing line on screen 2 s. HyperFrames check: 0 errors, 0 layout/contrast/craft warnings (one nested_structure lint warning, accepted as before). Safe areas follow HyperFrames' own zones (bottom limit about 1280 px, left about 150 px), stricter than `config/qa.json`.
- **QA (forge qa):** hook 10, technical 8, -13.83 LUFS; pattern interrupt passes (longest stretch 1.9 s). Remaining warnings are intended: the emoji bubbles (0.5 s) and flash-cut foods (0.3 s) are not read text, and the safe-zone/pin hits are mid-transition frames of the push (8.5–9.6 s).
- **Consequences:** Status `in_production` until the user reviews it; real footage and the brand's own colours and logo replace the stand-ins.

## D-044 — The reel study is recorded as notes plus one candidate, not as many rules
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user sent three talking-head reels, chose a full analysis ("1"), then "سجل ملاحظاتك" (record your notes).
- **Decision:** The videos are third-party work, so they were not registered or copied into the repo. The notes go to `references/style-study-talking-head-reels.md`, labelled study, not knowledge. Of the observations only one can be proved by a test, so only that became a candidate: `true-peak-ceiling` (a peak at -1.0 dBTP or lower; reel 3 peaks at +0.2 dBFS; all 11 recorded renders pass). Cut cadence is already `pattern-interrupt-4s`; keyword colour, number cards, UI elements and face clearance have no check yet and stay ideas until one exists.
- **Consequences:** The candidate waits for the user's approval; nothing from the study is applied to a project yet.

## D-045 — azamiya-house-tour: text behind the speaker, facts in front, client footage kept out of git
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user sent a 65.8 s house-tour clip (464x832) with «منتج هذا الفيديو», then «معلومات خلف متحدث و امامه معلومات المهمه».
- **Decision:** Layers: the source upscaled to 1080x1920 (`media/bg.mp4`, keyframe every second) → big words behind → `media/person.webm`, the same frames with a person alpha from MediaPipe's selfie_multiclass model (`tools/make_matte.py`; the HyperFrames remove-background model was not used: 168 MB download, about 2 fps) → fact cards in front. Only facts burned into the clip itself are used: «الأعظمية شارع الضباط», «بيت للبيع ٤١٥ متر» (middle digit blurry: to confirm) and «سعر المتر 4 ونص فقط»; room labels are read from the picture. Behind-words were moved until the head covers part, not most, of a word; the closing price card sits above the speaker's face. Punch-ins (bg and cutout together) break the four shots longer than 4 s. Audio: the clip's own sound, from -9.9 LUFS / +1.2 dBTP to -14 LUFS / -2.9 dBTP.
- **Not in git:** the source, `media/`, `audio/` and the renders: client footage of identifiable people. `tools/make_media.sh` rebuilds them from the source.
- **Consequences:** The rooms' sizes, the price unit and any phone number are not shown until the client gives them.

## D-046 — azamiya-house-tour v2: the speaker cut out with Robust Video Matting
- **Date:** 2026-12-15
- **Status:** accepted
- **Context:** The user asked «اعزل المتحدث عن كلمات خلفه بصوره كامله بدون تعارض» (separate the speaker from the words behind her completely, with no clash). The v1 matte (MediaPipe selfie_multiclass at 464x832) dropped hands, an outstretched arm and the feet, and left stray blobs, so a behind-word could be drawn over her hand.
- **Decision:** `tools/make_matte_rvm.py` uses Robust Video Matting (ResNet-50 ONNX, GPL-3.0, run as a tool from the session scratchpad and not shipped) at 576x1024. Its recurrent state is reset at every camera cut so one shot never leaks into the next. Each separate piece of the matte is kept only if MediaPipe's person mask covers 30% of it, which removed a chair edge (53 s) with no person in the shot. `tools/make_matte.py` stays as v1; `make_media.sh` now calls the RVM script. A scan of all 662 frames with a word behind her found partial alpha in the word band at a median of 1%, the worst 8% (hair strands at 16.5 s). Delivered as `renders/azamiya-house-tour-30fps-v2.mp4` (v1 kept). QA hook 10, technical 10, -14.03 LUFS; the pattern-interrupt warning (5.2 s) is unchanged, as the edit is the same.
- **Consequences:** Not fixed here: the burned-in caption at 63–65 s is partly kept in the matte where it touches her legs (far from any behind-word), and the front cards can sit over her body; both are layout choices for the user.
