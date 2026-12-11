# 06 Camera & Music Direction  (used inside: storyboard, motion, edit-plan)

## Camera recipes (pick per beat, write the name in the storyboard)
| Recipe | Use | Implement |
|---|---|---|
| push-in (slow) | emphasis, luxury, product reveal | scale 1.0->1.08 over the beat, ease-in-out |
| pull-out reveal | context, ending | scale 1.12->1.0 |
| whip pan | energetic cut between scenes | x translate + motion blur, 6-10 frames |
| parallax drift | depth on layered art | layers move at 0.3x/0.6x/1x |
| punch-in on beat | reels, kinetic | scale 1.0->1.06 for 6 frames on the beat |
| orbit / tilt | tech, product | rotateY/rotateX +-6 deg |
Keep ONE camera idea per video (consistency beats variety). Full camera grammar: `.claude/skills/video-storytelling/SKILL.md` (read only if the project is a "persistent world" style).

## Music
1. Mood from BRIEF (tempo guide: food/reel 110-128 BPM, corporate 90-110, cinematic 60-90 or build).
2. Only use music the user provided or licensed. Never download. If none: ask, or deliver a silent cut with a marked music slot.
3. Beat grid: `node .claude/skills/motion-showreel/scripts/music-grid.mjs <take.mp3> [--bpm N] [--beats] [--json grid.json]`; cuts and punch-ins snap to beats; hold the logo on a downbeat.
4. Chapter timing from BPM: `beatgrid.mjs --bpm N --length S --chapters "..."`; trim/loop music: `splice-music.mjs`.
5. Audio-reactive visuals: `.claude/skills/hyperframes/references/audio-reactive.md`.
