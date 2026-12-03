---
name: storyboard
description: Mandatory approval gate for every video/ad/reel project in this repo. Before building or rendering the final, show the user a storyboard in 2–3 different styles and wait for their explicit approval (ستوري بورد / ستايلات / موافقة). Use at the start of any new ad, reel or video edit.
---

# Storyboard gate (user rule: a project is not complete until the user approves)

## Flow
0. **Brief first:** run the `video-brief` skill (questions) unless `ads/<client>/brief.md` already exists for this job.
1. **Brief → 2–3 styles.** Same story, clearly different looks (e.g. سينمائي واقعي / موشن جرافيك ملوّن / بسيط فاخر). For each: name, one-line feel, palette, font, music mood, pacing.
2. **Frames (4–6 per style)**: time, shot, on-screen text, voice line.
   - Spend no credits before approval: use placeholders, or cheap stills from our own engines (`AT=1,4,8 node render.cjs check`). Paid AI images only after the user picks a style, unless they asked otherwise.
3. **Render the boards:** write `board.json` (format in the script header), then
   `node .claude/skills/storyboard/scripts/storyboard.cjs board.json storyboard/`
   and send every `storyboard_N.png` with SendUserFile.
4. **Ask** (AskUserQuestion, one option per style plus «تعديلات»), then STOP. Don't generate, render or deliver the final until they approve.
5. After the final video: send it as a **draft** and ask for approval. Apply any requested changes and ask again. Call the project done only after an explicit approval («موافق»، «تمام»، «اعتمد»).
   - An unclear reply (e.g. «Yas») is not approval of the final. Ask once more, briefly.
6. Keep `board.json` and the PNGs in the project folder (`ads/<client>/storyboard/`).
