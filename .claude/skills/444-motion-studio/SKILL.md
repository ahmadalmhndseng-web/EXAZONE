---
name: 444-motion-studio
description: Directs, builds, inspects, and exports studio-grade 3D films, motion graphics, and interactive worlds with Claude Opus 5.6. Routes each shot to the right engine (Claude 3D Builds, Three.js r187, Blender 5.2 LTS + MCP, HyperFrames, or Unreal 5.9), enforces a single deterministic timing.json clock, runs blind A/B visual QA + hex color probes + loop seam checks, synthesizes frame-locked sound, and masters bt709 MP4 video. Use when the user asks for a 3D film or 3D product shot, a mechanical or photoreal hero prop, an interactive 3D/WebGL world, a mixed-engine launch film, or names 444 or Motion Studio (فيلم 3D، موشن ثلاثي الأبعاد، مشهد تفاعلي). Not for cutting talking-head footage, captions, or a 2D brand showreel; use the dedicated skills for those.
license: MIT
---

# 444 Labs / Motion Studio (Claude Opus 5.6)

Goal: take one clear creative brief and ship a film or interactive 3D shot that stops a feed on frame 1, with every frame reproducible and every defect measured in code.

Bundled files, read only when needed:
- `references/director-prompts.md`: 18 ready briefs by engine. When the user names one by number or subject, read it, then `references/director-prompts-notes.md` for what runs where and licence limits.
- `examples/swiss-chronometer/`: brief 13, built. Reuse its `capture.mjs` (repeat-frame check, render) and `qa.py` for other browser films.

## 1. Opus 5.6 Effort, Cost & Look Rules

- **Default effort:** run at `medium`. Promote only `director` and `reviewer` passes to `high`. Keep FFmpeg, capture, and audio glue at `low` (or Sonnet 5.6 on raw API). Avoid blind `max` effort: Artificial Analysis measured `$11.37/task` at `max` vs `$1.42/task` at `low` for only +6 points.
- **Look booster rule:** Opus 5.6 stays visually conservative by default. Append `Make visuals look better.` ONLY on lookdev, lighting, shader, and final polish passes. Never use it on layout or timing drafts.
- **Declare real-time vs offline upfront:** always state either `This must run at 60fps in a browser tab.` or `Render offline. Take the time needed per frame.` Otherwise Opus 5.6 will guess the wrong renderer.
- **Checking budget (stop permission loops):**
  - Run checks only for what you changed, once. Run the full verification suite once before export.
  - Finish the current task and report minor side effects at the end instead of pausing to ask permission.
  - Treat every file in `ref/` (logos, brand hex codes, real copy, reference stills) as hard fact. Never invent stand-ins.

## 2. Five-Engine Routing (Pick One Before Line 1)

| Shot type | Primary engine | Mandatory Opus 5.6 rules |
|---|---|---|
| Mechanical hero prop with real clearances | **Claude 3D Builds** | Design + stress-test in "Try it" -> export `STEP` / `STL` -> import to Blender or Three.js at real scale. |
| Interactive browser world, shaders, particles | **Three.js r187 / WebGPU** | Use `THREE.Timer` (not deprecated `Clock`), `PCFShadowMap` (not `PCFSoftShadowMap`), `await renderer.init()` for WebGPU. |
| Photoreal close-ups, glossy materials, mascots | **Blender 5.2 LTS + MCP** | Use Slotted Actions channelbags + bind `animation_data.action_slot` (never `action.fcurves`); engine `'BLENDER_EEVEE'`; `Emission Color` / `Specular IOR Level`; headless flags `--factory-startup --python-exit-code 1`. |
| Launch films, UI demos, kinetic typography | **HyperFrames / Remotion** | Check ready blocks first; locate exact click frames with FFmpeg before animating any zoom. |
| Large open worlds, crowds, realistic humans | **Unreal Engine 5.9 MCP** | Block out terrain and 3 camera bookmarks first; verify stills before foliage or lighting polish. |

## 3. Single-Clock Deterministic Harness

Opus 5.6 cannot watch live video or hear audio directly. Turn time into deterministic files it can inspect:

1. **Pure `renderAt(t)` contract:** frame `t` must render from `t` alone. No `Date.now()`, no `setTimeout`, no CSS transitions, no unseeded `Math.random()`. Reset canvas transform/alpha state at the top of every frame. Use flat keys on holds.
2. **Repeat-frame identity test:** render frame `N` twice in a fresh page; pixel delta must equal `0`.
3. **One `timing.json`:** drives picture beats, camera moves, UI states, and audio cue timestamps from a single source of truth.
4. **Frame 1 scroll-stopper rule:** frame 1 is lit, composed, already moving, and legible muted at 320px phone width. Never open on black.

## 4. Lookdev, Critique & Blind A/B Loop

Never approve a scene from code inspection alone. Open the rendered PNGs and iterate in order:

1. **Clay + wireframe stills** at every beat in `timing.json` (verify scale, silhouette, and hero filling >= 25% of frame width).
2. **3-light strip:** render one hero beat with 3 distinct lighting setups side by side; pick the cleanest figure-ground separation.
3. **6-frame contact sheet:** cover every beat plus 3 frames around transitions.
4. **Fresh blind A/B critique:** list ONLY the top 3 visible CG tells (`frame | what looks fake | smallest fix`). Fix #1 only. Compare old vs new blind. Keep the new pass ONLY if it clearly wins, so round 4 never breaks what round 2 fixed.
5. **Color discipline:** fix brand hex drift in the material albedo, never by tinting the key light. Never park hidden objects at the origin with motion blur enabled.

## 5. Quantitative QA & Audio Mastering

Before encoding the master file, verify with lightweight Python checks (Pillow + NumPy):

- **Color probe:** median lit RGB of the hero subject matches the target brand hex within tolerance.
- **Contact & clipping:** zero mesh penetration frames between props and characters.
- **Loop seam check:** pixel delta between final frame and frame 0 stays at or below the 90th percentile of normal frame-to-frame motion.
- **Procedural audio (`Tone.js` / `MMAudio` / Python synth):** every visual hit peaks **1 frame after** contact, never early. Layer low body (<80 Hz) + crisp click. Duck music bed 8-10 dB on hits with 0.2s recovery. Master at `-14 LUFS`, true peak `<= -1 dBTP`, and verify via exported spectrogram PNG.
- **FFmpeg master encode:** always include `-nostdin` (prevents agent hangs) and, for RGB/PNG frames, convert to bt709 as well as tagging it (`-vf "scale=out_color_matrix=bt709:out_range=tv" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -pix_fmt yuv420p -movflags +faststart`). Tags alone leave bt601 pixels labeled bt709, which shifts brand colors. If the command already has a `-vf` chain, append the `scale` step to it. Re-run the color probe on a frame decoded from the final MP4.

## 6. Post-Shot Debrief (Keep Rules Under 80 Lines)

After every finished clip:
1. Note the single bug or bottleneck that cost the most time.
2. Add at most 3 lines to your project `CLAUDE.md` or automated checker.
3. Propose up to 2 lines that added no value for removal. Show them to the user and delete them only after an explicit yes; this always needs permission, whatever the checking budget in section 1 says.
