# 10 Project Learning Library  (all stages)

This is documentation the skill reads back, NOT model training. It only helps if records are accurate and the user's feedback is captured in their own words.

## Location (project-independent, local)
`video-projects/_library/` : `index.json` (one line per entry: id, type, tags, rating, path), `projects/`, `styles/`, `presets/{motion,transitions,camera,typography,sound}/`, `templates/`, `feedback.jsonl`, `lessons.md`.
All access goes through `node .claude/skills/motionforge/scripts/mf_library.mjs` (add `--lib <dir>` to override). First use: `init` then `seed` (36 starter entries: camera recipes, 9 palettes, 13 transition families, sound/type/motion rules, 5 templates). Seeds are UNRATED = untested in a real project.

## Read (start of brief / storyboard)
1. `lessons.md` if it exists (capped at 20 lines).
2. `search --type preset --kind camera --tags reel,beat --limit 3` (also `--q "words"`, `--min-rating 4`; rated entries rank above unrated). Open a hit with `show <id>` only if its summary is not enough. Never read `index.json` directly.
3. Say in one line what you reused.

## Write (after export, only with the user's OK)
Commands: `add --type project|style|preset|template --name .. --summary .. --tags a,b [--kind ..] [--rating N] [--ref path]`, `rate <id> <1-5> --note "user's words"`, `feedback "text" --project slug`, `lesson "text"` (refuses past 20 lines: consolidate first).
Propose a short record: project summary, final style/presets used, what the user approved/rejected (quote their words), what worked, what to avoid next time, rating if given. Save approved reusable pieces as presets (name, parameters, one-line use case). Never save client private data beyond what the user allows; never store credentials or API keys.

## Project card (close of every project, after export, with the user's OK)
`mf_library.mjs card --project <slug> --summary "<one line>" --worked "<what worked>" --failed "<what did not>" --styles a,b --rating N --minutes N` (`--update` to revise). Read back at the next brief: `search --type project --q "<words>" --limit 3` and `feedback-list --project <slug> --limit 5`. `add` refuses duplicates (same type+kind+name) unless `--update`; `feedback.jsonl` keeps only the newest 200 lines.
