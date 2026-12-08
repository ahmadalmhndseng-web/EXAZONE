---
name: nexad-motion-render
description: NEXAD motion render engine - designs and renders original 3D motion shots to MP4 in code (three.js + headless Chromium + ffmpeg) with true shutter motion blur and per-frame ground truth, then verifies the motion. Use when the user asks to make, render or prototype a camera move (wide shot, push-in, orbit around a product), a seamless multi-scene transition with no cut, kinetic typography (letter-by-letter reveal, word morph), physically correct motion blur, or a damped tracking shot that follows a moving object without shake - or asks for a product/3D motion video, a shot test, a camera previs, or "حركة كاميرا / انتقالات / نص متحرك / موشن بلور / تتبع".
---

# NEXAD Motion Render

This skill writes a shot as code, renders it deterministically to H.264, and checks its motion against the renderer's own ground truth. It companions **nexad-motion-intelligence** (Module 47): Module 47 *analyses* reference videos, and this skill *produces* original shots from what was learned.

## Rules

1. **Original work only.** Use the client's own assets or generic shapes. Never reproduce another brand's identity, logo, product design, distinctive artwork or exact scene. If the user asks for a reference shot recreated shot-for-shot, they need documented rights. Study techniques, not identities.
2. **Report measured facts.** Numbers come from `*.truth.json` (exact, from the renderer) or from `check.py`. Do not invent accuracy percentages, and do not claim a property you did not measure.
3. **Look before you deliver.** Render stills or a contact sheet, open them with Read, and check framing, readability and overlaps. Metrics do not replace eyes.
4. **Name the weak spots.** If a shot has a trade-off (for example, a tracked subject drifting near the edge), say so and offer the fix.
5. **Dependencies.** If one is missing, report it and give its install path (see Setup). Never fake a render.

## Setup (once per machine)

`SKILL_DIR` is the folder containing this file.

```bash
npm i --prefix "$SKILL_DIR"                 # three.js 0.170.0
# playwright + chromium:
#   npm i -g playwright && npx playwright install chromium
# ffmpeg:
#   apt-get install -y ffmpeg   or   brew install ffmpeg
# optional font for type shots:
#   Inter Display; otherwise set `fonts` in the shot and use a font that is installed
```

The renderer checks for all three dependencies and prints the missing one with its install command.

## Workflow

1. **Brief → shot plan.** Write the duration, the camera path (keys or formula), what moves, the motion-blur samples, and what "success" means in measurable terms (for example: no speed jump above 5% of peak; ends at rest; word readable in every frame).
2. **Write the shot.** Copy `templates/new_shot.js` into the user's project (for example `./shots/<brief>.js`) and fill in `build`, `update` and `meta`. Use the techniques in `references/techniques.md`. The five working examples are in `shots/examples.js`: `camera_orbit`, `transitions`, `typography`, `blur` and `tracking`.
3. **Draft fast.** A short, small render catches mistakes cheaply:
   ```bash
   node "$SKILL_DIR/render.mjs" ./shots/x.js my_shot --w 960 --h 540 --samples 4 --stills "0.5,2,4"
   ```
   Open the PNG stills and fix the framing.
4. **Final render.**
   ```bash
   node "$SKILL_DIR/render.mjs" ./shots/x.js my_shot --out ./motion_out
   ```
   The defaults are 1920×1080, 30 fps and CRF 16. The output is `my_shot.mp4` plus `my_shot.truth.json`.
   At 1080p with 8 samples, a software-GL render takes about 4–6 s per frame. Run long renders in the background and tell the user the expected time.
5. **Verify.**
   ```bash
   python3 "$SKILL_DIR/check.py" motion_out/my_shot.truth.json [--module47 <nexad-motion-intelligence>/scripts/nexad_reference.py]
   ```
6. **Deliver.** Send the MP4 together with the measured results and any limitations. Do not commit large MP4s to git.

## Renderer reference

```
node render.mjs [shots.js] [shot ...] [--w 1920] [--h 1080] [--fps 30] [--out ./motion_out]
                [--samples N] [--frames N] [--start F] [--crf 16] [--stills "t1,t2"] [--list]
```

- With no shots file, the built-in examples are used. `--list` prints the shot names.
- A shots file must `export const SHOTS = { name: shot }`.
- Inside a shots file, import helpers from `'/web/world.js'` and three.js from `'three'`. Addons come from `'three/addons/...'`.
- Assets such as `.glb`, `.png` and `.hdr` placed next to the shots file are served at `/user/<file>`.

**Shot object:**

| Field | Meaning |
|---|---|
| `duration` | Length in seconds |
| `samples` | Motion-blur sub-frames: 8 normally, 24–32 for very fast motion |
| `shutter` | Shutter as a fraction of the frame interval; 0.5 = 180° |
| `clear` | Background clear colour |
| `subframeShadows` | Update shadows on every sub-frame (for fast shadow casters) |
| `fonts` | Fonts to load before `build` |
| `build({THREE, scene, camera, R, W, H})` | Builds the scene once |
| `update(t, {camera, ...})` | Must be a **pure function of t**, because sub-frames are evaluated out of order |
| `overlay(g2d, t, W, H)` | Optional 2D layer, motion-blurred together with the scene |
| `meta(t, camera)` | Extra ground truth to record per frame |

Each frame also records `cam` (camera position) and `dir` (view direction) automatically.

**Helpers in `web/world.js`:**

- **Easing:** `clamp`, `lerp`, `smoother`, `ramp(t, a, b)`, `easeOutQuart/Cubic`, `easeInCubic`, `easeInOutCubic`, `easeOutBack`.
- **`keyed(keys, t)`:** C1-continuous Hermite keyframes, with keys of the form `{t, v: [..], k}`.
- **Scene builders:** `floor`, `keyLight`, `product` (a generic placeholder bottle), `pedestal`, `textPlane`.

## Files

| File | Purpose |
|---|---|
| `render.mjs` | Renderer: static server, Playwright, ffmpeg |
| `web/engine.js` | Sub-frame accumulation, Halton anti-aliasing, ground-truth record |
| `web/world.js` | Helpers and original placeholder assets |
| `shots/examples.js` | The five proven production shots |
| `templates/new_shot.js` | Starting point for a new shot |
| `check.py` | Ground-truth motion check, with an optional blind Module 47 analysis |
| `references/techniques.md` | Parameters and lessons for each technique |
