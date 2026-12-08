---
description: Design, render and verify an original motion shot (NEXAD Motion Render)
argument-hint: BRIEF (e.g. "wide shot, push in, orbit the product, 8 s")
---

Follow `.claude/skills/nexad-motion-render/SKILL.md`.

Brief: $ARGUMENTS

1. Turn the brief into a shot plan with measurable success criteria.
2. Write the shot from `templates/new_shot.js`, reusing techniques from `references/techniques.md`.
3. Draft with `--w 960 --h 540 --samples 4 --stills ...` and look at the stills.
4. Render the final 1080p MP4. Run long renders in the background.
5. Run `check.py`. Add `--module47 NEXAD_MOTION_INTELLIGENCE/scripts/nexad_reference.py` for the blind analysis.
6. Send the video with its measured results and any limitations.
