# 05 Motion Design  (stage: motion)

Gate first: `node .claude/skills/motionforge/scripts/mf_state.mjs guard animate --project <dir>` (exit 2 = stop).
Engine: HyperFrames (HTML + GSAP -> MP4). Build only what STORYBOARD.md approved; no new scenes.

## Steps
1. Read: approved STORYBOARD.md, then ONLY these as needed: `.claude/skills/hyperframes/SKILL.md` (authoring rules), `references/motion-principles.md`, `references/typography.md`, `references/transitions.md` (+ one `transitions/css-*.md`), `references/captions.md`, `.claude/skills/gsap/SKILL.md`.
2. Scaffold: `npx --yes hyperframes@0.10.35 init <dir>/comp --non-interactive`; starting structure from `.claude/skills/make-a-video/references/composition-scaffold.md`.
3. One scene file per beat, one persistent background. Tokens (colors, fonts, easing) in one place, from the approved style.
4. Type: max 2 font families; Arabic needs an RTL-capable font and `dir="rtl"` (check glyph shaping in a still). Text must sit inside platform safe zones.
5. Motion rules: ease out for entrances, ease in for exits, 0.25-0.6s per move, stagger 0.04-0.08s, overlap transitions with the next beat, no more than 2 simultaneous focal motions.
6. Verify loop: `npx --yes hyperframes@0.10.35 lint` -> fix -> low-res preview/still of the hook and CTA -> `node .claude/skills/hyperframes/scripts/contrast-report.mjs` when text sits on imagery.
7. Preview render only (540p, low fps) for the review; full render happens in `edit`/`export`.

Close: `submit --artifact <preview.mp4>` + 5-line summary. STOP.
