# 04 Visual Storyboard  (stage: storyboard)

Goal: `STORYBOARD.md`, a blueprint precise enough to build without further questions. Nothing is animated or rendered until APPROVE (`guard animate`).

## Steps
1. Read the approved BRIEF.md and SCRIPT.md only (not other files).
2. Pick the visual style: library match first (`10-learning.md`), else one of `.claude/skills/hyperframes/palettes/*.md` + `.claude/skills/hyperframes/visual-styles.md`. Do not use `style-library` (broken).
3. Write the timing table and per-beat blocks using the format in `.claude/skills/make-a-video/references/storyboard-template.md` (header, act structure, timing table, per-beat: visual elements, motion, text, sound, transition).
4. For each beat also state: camera move, transition in, caption style, and which module supplies it (`05`, `06`, `08`).
5. Shot length rule: reels 1-2s, ads 1.5-3s, corporate 3-6s, final hold 2-4s. Scene count = duration / average shot length.
6. Quick sanity: total timing equals script; hook within 2s; CTA readable for >= 2s; text safe-zones for the platform (9:16: keep key text out of top 12% and bottom 20%).

## Optional preview
At most one low-res still per key beat (HyperFrames still render) only if the user wants visuals; otherwise a text board is enough and cheaper.

## Close
`submit --artifact STORYBOARD.md`, 5-line summary (beats, style, music mood, risks), then STOP.
Only after APPROVE: stage `motion` begins.
