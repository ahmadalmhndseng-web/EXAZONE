# Module 47 - Reference Video Analysis Engine: integration manifest

**Host system:** NEXAD MOTION MASTER V3
**Module version:** 47.1.0 (`scripts/nexad_common.py: MODULE_VERSION`)
**Integration type:** additive, drop-in. No earlier module is removed, renamed or replaced.

## Repository state found at integration time
The `EXAZONE` repository contains a Vite/React app (`App.tsx`, `components/`, `services/`) and no earlier NEXAD MOTION MASTER V3 module files (modules 1-46 were not present in this repository). Module 47 therefore lives in its own folder, `NEXAD_MOTION_INTELLIGENCE/`. It touches no existing file outside its folder and the new `.claude/` entries. When the V3 skill folder is added, either:
- place `NEXAD_MOTION_INTELLIGENCE/` beside the other modules and add one line to the V3 master SKILL.md: `Module 47 - Reference Video Analysis: see NEXAD_MOTION_INTELLIGENCE/SKILL.md (/reference ... /build-library)`; or
- keep it as a separate skill (already registered as `.claude/skills/nexad-motion-intelligence`).

## Interfaces other modules can use
| Output | Consumer |
|---|---|
| `motion_dna.json` (schema: `templates/motion_dna.json`) | creative or ad modules: principles with implementation + limitations |
| `production_translation.md` (`/apply-dna`) | production modules: brief, exclusion checklist, timing grid, easing tokens, empty original storyboard |
| `timeline.json` / `sync.json` | edit/animation modules: event times on the source clock |
| `knowledge/*_library/` | any module: seed technique cards + user-approved principles |
| `scripts/curve_fit.py` | any module: fits sampled motion to CSS/GSAP easing |

## Added files
- `SKILL.md`, `README.md`, `MODULE_47.md`, `requirements.txt`, `.gitignore`
- `scripts/` (15): `nexad_reference.py` (command runner), `video_probe.py`, `extract_frames.py`, `detect_scenes.py`, `analyze_motion.py`, `analyze_typography.py`, `extract_audio.py`, `generate_contact_sheet.py`, `curve_fit.py`, `build_report.py`, `validate_analysis.py`, `apply_dna.py`, `compare_references.py`, `build_library.py`, `nexad_common.py`
- `references/` (8 method documents), `templates/` (4), `knowledge/` (6 libraries + staging, seed cards)
- `tests/` (generator, runner, TEST_REPORT.md, sample evidence)
- `../.claude/commands/` (12 slash commands), `../.claude/skills/nexad-motion-intelligence` (symlink)
