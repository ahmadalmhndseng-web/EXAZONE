# 01 Creative Director  (stage: brief)

Goal: a one-page `BRIEF.md` with the fewest questions possible. Reply in the user's language.

## Intake
1. Check what exists first (`video-projects/<slug>/assets`, files the user attached). Never ask for what you can see.
2. Ask ONE message with at most 6 short questions, skipping any already answered:
   goal + call to action | audience | video type (table below) | duration + platform | brand (colors, logo, fonts, tone) | assets and music/voice available.
3. Anything unanswered: choose the default from the table and mark it `(assumed)`. Do not interrogate.
4. For deeper style choice only: `.claude/skills/make-a-video/references/style-intake.md`. Library hits: see `10-learning.md`.

## Type defaults
| Type | Aspect | Length | Pace | Structure |
|---|---|---|---|---|
| Restaurant / food ad | 9:16 | 15-25s | fast, close-ups, warm | hook dish -> prep -> hero shot -> offer + CTA |
| Cinematic ad | 16:9 or 9:16 | 20-45s | slow-to-fast, camera-led | mood -> reveal -> payoff -> logo hold |
| Corporate | 16:9 | 45-120s | steady, clean | problem -> solution -> proof -> CTA |
| Reel / short | 9:16 | 15-45s | cut every 1-2s | hook (<=2s) -> value -> payoff -> CTA |
| Kinetic typography | 9:16 or 16:9 | 15-60s | on-beat | text driven by VO or music |
| Raw footage edit | as source | as source | cleaned | route to `07-editing.md` |

## Output `BRIEF.md` (max ~25 lines)
Goal, audience, type, platform/aspect/duration, tone, brand tokens, assets list, music/VO plan, constraints, assumptions, success check.
Then `submit --artifact BRIEF.md` and stop for APPROVE.
