# 07 Smart Video Editing  (stages: edit-plan, edit)

Applies to footage the user supplied (talking head, restaurant clips, product shots). Output of `edit-plan` is a written plan; nothing is cut until it is APPROVED.

## edit-plan stage (analysis only, cheap)
1. `mf_probe.mjs` + `mf_keyframes.mjs` on each clip; rate shots by looking at keyframes only. Reject shaky/dark/blurry shots with a reason.
2. Talking footage: transcript first (`npx --yes hyperframes@0.10.35 transcribe <file>` or ElevenLabs transcribe, which spends credits: ask first). Then dry-run: `cut-silences.mjs <transcript.json>` and `find-cut-candidates.mjs <transcript.json>` list proposed cuts, they do not render.
3. Write `EDIT-PLAN.md`: shot order with in/out times, cuts to remove (with reason), overlays/captions from the storyboard, zooms/punch-ins, music + SFX points, target length. `submit --artifact EDIT-PLAN.md`, STOP.

## edit stage (after APPROVE; first run `guard final-edit`)
- Silences: `node .claude/skills/cut-silences/scripts/cut-silences.mjs <transcript.json> --video <in> --out-dir <dir>`.
- Mistakes: review-gated by design. Present candidates, apply only the approved list: `apply-cuts.mjs <transcript.json> --cuts approved.json --video <in> --output <out> --apply`.
- Short-form polish: `.claude/skills/short-form-edit/SKILL.md`; validate with its `scripts/validate-plan.mjs` / `validate-footage.mjs`.
- Arabic captions: HyperFrames `references/captions.md` (RTL, word timing); majed-video:video-ad-editor is a fallback reference.
- Compose overlays in HyperFrames (see 05); final mux with FFmpeg: H.264, yuv420p, AAC, `-movflags +faststart`.
- Keep the source file untouched; write only into the project folder.
Close: `submit --artifact <edit.mp4>`.
