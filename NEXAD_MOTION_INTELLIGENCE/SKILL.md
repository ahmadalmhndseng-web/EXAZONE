---
name: nexad-motion-intelligence
description: NEXAD MOTION MASTER V3 - Module 47 reference video analysis engine. Use when the user shares a reference video (MP4/MOV/MKV/AVI/WEBM) or asks to analyse, reverse-engineer, break down or learn from an ad, reel, motion-graphics piece or edit - camera moves, easing curves, transitions, kinetic typography, motion blur, composition, audio sync - or to extract Motion DNA, apply it to a new brief, compare references, or build the motion knowledge library. Commands /reference, /reference-deep, /reference-camera, /reference-motion, /reference-transition, /reference-type, /reference-blur, /reference-audio, /extract-dna, /apply-dna, /compare-references, /build-library.
---

# NEXAD Motion Intelligence - Module 47 (Reference Video Analysis Engine)

Module 47 of NEXAD MOTION MASTER V3. It is additive: it does not remove or replace any earlier module. It measures a reference video frame by frame and turns it into reusable, *original* motion knowledge.

**Study techniques, not identities.**

## Non-negotiable rules
1. **Access.** Analyse only files that `video_probe.py` can open. If a video can't be accessed (a link you cannot download, a corrupt file, a missing path), say so. Never describe footage you have not decoded.
2. **Source preserved.** Scripts read sources and never modify them. The SHA-256 is recorded and re-checked. Outputs go to `analysis/<stem>/`.
3. **Measured vs estimated.** Label every claim. Camera move names, easing families, blur origin and reveal units are *estimated*. Timestamps, frame indices, displacements and onset times are *measured*.
4. **Never claim:**
   - exact camera parameters (focal length, sensor, lens, distances);
   - a shutter angle from appearance;
   - a font name, unless it is verifiable;
   - a sound inferred from visuals;
   - accuracy percentages.
5. **Sampled ≠ all.** Say how many frames were inspected out of how many exist. That count comes from `frames_manifest.json`.
6. **Visual review.** Before presenting findings, open the contact sheets and the frames listed in section O with the Read tool. Then fill in the `VISUAL REVIEW` blocks. If you cannot see the frames, say that the blocks are unfilled.
7. **Library approval.** Never add anything to `knowledge/` without the user's explicit approval. `stage` is allowed. `approve` runs only when the user says to, and with their name in `--by`.
8. **Originality.** Never reproduce:
   - brand identity, logos or product design;
   - distinctive artwork or exact scene design;
   - copy or music;
   - a shot-for-shot sequence, unless the user documents rights.

   Adaptations go through `/apply-dna`, which produces an exclusion checklist and an empty ORIGINAL EXECUTION storyboard.

## Commands
Run everything through `python3 scripts/nexad_reference.py <command> ...` (paths are relative to this skill folder).

| Command | Runs | Typical use |
|---|---|---|
| `/reference VIDEO` | full standard pipeline | default breakdown |
| `/reference-deep VIDEO` | 480 px + Farneback flow + dense frames | frame-accurate study |
| `/reference-camera VIDEO` | probe, scenes, motion, refine | camera choreography |
| `/reference-motion VIDEO [--track X Y W H T]` | probe, scenes, motion | element motion + easing |
| `/reference-transition VIDEO` | probe, scenes, motion, refine | transition recipes |
| `/reference-type VIDEO` | probe, scenes, typography | kinetic type |
| `/reference-blur VIDEO` | probe, scenes, motion | blur usage |
| `/reference-audio VIDEO` | + audio + sync | rhythm and sound sync |
| `/extract-dna --workdir DIR` | build_report | (re)build `motion_dna.json` |
| `/apply-dna --dna F --brief F [--analysis DIR] --out F` | apply_dna | production translation for a new brief |
| `/compare-references DIR DIR ...` | compare_references | side-by-side motion language |
| `/build-library stage\|list\|approve\|reject` | build_library | approval-gated library |

Common options:
- `--workdir DIR`
- `--segment START END` (analyse part of a long video; timecodes stay global)
- `--integrity full|quick|skip` (default quick)
- Level comes from the command (`reference` = standard, `reference-deep` = deep). The individual scripts also accept `--level quick|standard|deep`.

Each run ends with `validate_analysis.py`. If validation fails, fix the cause or report it. Never hide a failure.

## Workflow
1. **Probe.** Run the command, then read `probe.json` for format, FPS, CFR/VFR and integrity. Check the VFR warnings.
2. **Read results.** Read `report.md` (sections A–O plus the timeline) and `validation.json`.
3. **Look.** Open `scenes_sheet.jpg`, `contact_sheet_*.jpg` and key frames from `frames/`. The frame filenames give the original index and timestamp.
4. **Fill VISUAL REVIEW.** For each scene, note:
   - subject;
   - story role;
   - the actual text content (no font names);
   - identity elements to exclude;
   - anything the measurements got wrong (for example a false text track on a window grid).
5. **Present.** Show the timeline table in 47.10 columns, the camera, easing and transition findings with confidence, and the limitations.
6. **Offer next steps.** `/extract-dna` (already written as `motion_dna.json`), `/apply-dna` with a brief, `/compare-references`, `/build-library stage`.

## Outputs (per analysis folder)

| File | Contents |
|---|---|
| `probe.json` | format and stream metadata from `video_probe.py` |
| `scenes.json` | scenes, cuts and transitions |
| `motion.json` | camera segments, layers, object events, blur, per-frame series |
| `typography.json` | text tracks |
| `audio.json` | onsets, tempo, impacts, whooshes, silences, loudness |
| `sync.json` | audio–visual alignment |
| `timeline.md` / `.json` | 47.10 timeline |
| `motion_dna.json` | 11 categories; each principle has description, evidence timestamps, interpretation, confidence, reusability, implementation and limitations |
| `report.md` | sections A–O |
| `frames/` | extracted frames |
| `frames_manifest.json` | which frames were extracted, out of how many |
| `contact_sheet_*.jpg`, `scenes_sheet.jpg` | contact sheets |
| `validation.json` | validator results |

## Method references (read when you need detail)
- `references/reference-analysis-method.md`: pipeline, levels, timecodes, agent workflow.
- `references/camera-reconstruction.md`: how pan, truck, dolly, zoom, parallax, roll and orbit are told apart.
- `references/motion-curve-reconstruction.md`: easing family and Bézier fitting.
- `references/transition-forensics.md`: detectors and recipes.
- `references/typography-forensics.md`: text tracks, reveal units, Arabic notes.
- `references/motion-blur-analysis.md`: blur measurement and its limits.
- `references/audio-visual-synchronization.md`: onsets, beats, impacts, the AAC offset, sync scoring.
- `references/creative-adaptation.md`: originality process and red flags.

## Templates and knowledge
- `templates/video_analysis_report.md`: report structure.
- `templates/motion_dna.json`: DNA schema.
- `templates/storyboard_template.md`: original shots, used by apply-dna.
- `templates/production_translation.md`: production translation.
- `knowledge/*_library/`:
  - `seed_*.json` holds generic technique cards and easing presets;
  - `ref_*.json` holds user-approved reference principles;
  - `_staging/` holds candidates.

## Dependencies
| Dependency | Needed for | Install |
|---|---|---|
| ffmpeg + ffprobe (≥ 4.4) | everything | `apt-get install ffmpeg` / `brew install ffmpeg` / `winget install ffmpeg` |
| Python ≥ 3.9, numpy | everything | `pip install numpy` |
| opencv-python-headless | optical flow, RANSAC camera model, typography, contact sheets (a numpy phase-correlation fallback covers basic camera motion without it) | `pip install opencv-python-headless` |
| pillow | contact-sheet labels (ffmpeg tile fallback without it) | `pip install pillow` |
| tesseract + pytesseract (optional) | OCR of on-screen text | `apt-get install tesseract-ocr tesseract-ocr-ara && pip install pytesseract` |
| openai-whisper (optional) | speech transcription (otherwise speech-like regions only) | `pip install openai-whisper` |

Use `pip install -r requirements.txt`. If a dependency is missing, the scripts report it and continue with what they can do. Pass that message on to the user, together with the install command.

## Tests
`python3 tests/make_test_videos.py OUT && python3 tests/run_tests.py OUT` renders five synthetic clips with known ground truth, one per test case:
- A: product commercial;
- B: luxury spot;
- C: kinetic typography;
- D: 2.5D parallax;
- E: continuous camera.

It runs the real pipeline and writes `tests/TEST_REPORT.md`, with measured errors and pass/miss counts. No accuracy percentages are reported.
