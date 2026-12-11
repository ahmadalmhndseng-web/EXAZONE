# 10 Project Learning Library  (all stages)

This is documentation the skill reads back, NOT model training. It only helps if records are accurate and the user's feedback is captured in their own words.

## Location (project-independent, local)
`video-projects/_library/` : `index.json` (one line per entry: id, type, tags, rating, path), `projects/`, `styles/`, `presets/{motion,transitions,camera,typography,sound}/`, `templates/`, `feedback.jsonl`, `lessons.md`.
Retrieval and writing script: `scripts/mf_library.mjs` (planned, roadmap step 5). Until it exists, do the same by hand and keep entries tiny.

## Read (start of brief / storyboard)
1. Read `lessons.md` only if it exists (kept to ~20 lines).
2. Search `index.json` by type + tags, take the top 3 entries with rating >= 4 and open only those. Never load the whole library.
3. Say in one line what you reused ("reusing approved style X").

## Write (after export, only with the user's OK)
Propose a short record: project summary, final style/presets used, what the user approved/rejected (quote their words), what worked, what to avoid next time, rating if given. Save approved reusable pieces as presets (name, parameters, one-line use case). Never save client private data beyond what the user allows; never store credentials or API keys.
