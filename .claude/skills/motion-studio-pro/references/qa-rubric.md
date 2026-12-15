# Studio QA rubric — score before delivering

Score each criterion 0–10 from the contact sheet (`scripts/qa.sh`), targeted snapshots and the numbers. Deliver at ≥ 80/100 with no criterion below 6. Below that, fix the lowest criterion first and re-render. Give the user the scores honestly.

| # | criterion | 10 looks like | common failures |
|---|---|---|---|
| 1 | **Hook (0–1.5s)** | frame 0 already shows the hook; a hard move on/before 1s | empty first frame, slow fade-in, logo first |
| 2 | **Concept & story** | one clear idea, problem→payoff, product is the hero | list of features with no tension |
| 3 | **Composition & hierarchy** | one focal point per frame, aligned to the column, breathing room, no dead half-frames | text clutter, empty lower half, things off-axis |
| 4 | **Typography** | ≤2 sizes per frame, short lines, display weight for heroes, clean Arabic shaping | broken letters (char split), mixed fonts, tiny text |
| 5 | **Motion craft** | named eases, one hero move per scene, stagger, nothing static >1.5s, no early-visible elements | linear eases, everything moving at once, pops before their time |
| 6 | **Transitions** | motivated, on the beat, ≤5 types with a signature | random transitions, crossfades everywhere |
| 7 | **Colour & contrast** | brand palette 60/30/10, contrast ≥3:1, light/dark rhythm | washed text on bright bg, too many colours |
| 8 | **Sound design** | cuts on beat, SFX for every accent, riser→drop on reveal, VO clear | silent accents, SFX off-sync, music masking voice |
| 9 | **Brand & CTA** | logo respected, end card ≥2.5s, one clear CTA, handle/URL correct | invented URLs/claims, CTA <1s, logo distorted |
| 10 | **Technical** | 1080×1920 60fps h264+aac, −14 LUFS, check: 0 errors, safe areas respected | wrong size, clipping audio, text in UI zones |

## Mechanical checks (must all pass)
- `forge.py qa` measures most of these (and scores hook + technical); its `report.md` lists what it found.
- `npx hyperframes check`: 0 errors. Acceptable warnings: nested_structure, emoji contrast false positives, decoration marked `data-layout-ignore`.
- ffprobe: expected size/fps/duration, audio stream present.
- Loudness −15…−13 LUFS, true peak ≤ −1 dBTP.
- Contact sheet every 0.5s: look for elements visible before their entrance, overlapping text, blank frames, cropped words.
- Facts: every claim (discount %, price, "بدون اشتراك") came from the user; list anything to verify.
