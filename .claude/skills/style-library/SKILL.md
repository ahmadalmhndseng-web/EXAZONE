---
name: style-library
description: Choose a visual style (palette, type, motion feel) for a HyperFrames video from the local MOTIONFORGE style presets. Use for picking or extending a style. The upstream card catalog is NOT installed in this repo.
---

# Style library (local edition)

**Status:** the original upstream version of this skill needed `GUIDE.md`, `registry.json`, `style-templates/` and `scripts/style-library/*` from the herk-edit-kit repository. Those files were never copied here (see `.claude/HERK-EDIT-KIT-SKILLS.md`), so the card catalog and templates are unavailable. This file was rewritten so the skill no longer points at missing paths. The upstream LICENSE in this folder still applies to the original work.

## What to use instead
Search the MOTIONFORGE library (small, indexed, never load it whole):

```
node .claude/skills/motionforge/scripts/mf_library.mjs search --type style --q "<mood words>" --limit 3
node .claude/skills/motionforge/scripts/mf_library.mjs show <id>
```

Available now: 9 palette styles (bold-energetic, clean-corporate, dark-premium, jewel-rich, monochrome, nature-earth, neon-electric, pastel-soft, warm-editorial) plus motion/transition/camera/typography/sound presets. Copy the chosen palette tokens into the project's `DESIGN.md`, declare fonts with `@font-face` from local files, then build with the `hyperframes` skill. Add your own with `mf_library.mjs add --type style ...` (duplicates are refused unless `--update`).

## Restoring the upstream card catalog (needs the user's approval)
Clone herk-edit-kit and copy its `style-library/`, `style-templates/` and `scripts/style-library/` into the repo. Do not download anything without asking. Cards are draft resources: lint, render and inspect each at real resolution before use.
