# 02 Reference Analyzer  (supports: brief, storyboard)

Run only when the user supplies a reference video or link. Learn structure and principles; never copy protected footage, music or branding.

## Order (cheapest first, all cached)
1. `node .claude/skills/motionforge/scripts/mf_probe.mjs <ref>` : duration, aspect, fps.
2. `node .claude/skills/motionforge/scripts/mf_keyframes.mjs <ref> --max 12` : view the JPGs, not the video.
3. Only if pace/rhythm matters: `node .claude/skills/motion-showreel/scripts/analyze-reference.mjs <ref> <outdir> --fps 4 [--bpm N]`
   (contact sheets + cut list + audio onsets in report.txt). Read report.txt, then at most 1-2 sheets.
4. For reels/ads specifically, the rubric in `.claude/skills/short-form-edit/references/reference-analysis.md`.
If a link cannot be downloaded, ask for the file; do not guess its content.

## Extract (numbers, not adjectives)
cuts per minute and average shot length | hook (what happens in 0-2s) | text style (font feel, size, position, animation) | palette (3-5 hex from keyframes) | camera moves | transitions used | music tempo and where cuts sit on the beat | sound design moments | CTA treatment.

## Output `REFERENCE.md` (<= 15 lines)
One line per item above + "Borrow:" 3 principles + "Avoid:" anything too specific to copy. Save reusable findings as presets only after approval (see `10-learning.md`).
