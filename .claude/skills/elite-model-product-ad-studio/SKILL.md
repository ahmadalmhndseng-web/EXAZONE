---
name: elite-model-product-ad-studio
description: Makes premium ads that pair a model or person with a product - script, reference choice, identity locks, storyboard, video-generation prompts, then a real edit to a finished MP4 with Arabic text, voice, music and quality checks. Use when the user wants an ad, commercial or reel for a product with a model, asks for a product ad from photos or footage, or says إعلان منتج, إعلان موديل, إعلان مع منتج, برومبتات لقطات إعلان, or sends a product photo and wants a model prompt or motion prompt for Google Flow (برومبت موديل, برومبت تحريك).
version: 1.2.0
---

# Elite Model + Product Ad Studio

Turn photos or footage of a model and a product into a finished ad. Speak with the user in Arabic. The result is an MP4, not a plan: planning files exist to get there.

`$SKILL` below means the folder that holds this file.

## Rules that always hold
1. Say something was generated, rendered or exported only after a tool did it and you saw the file.
2. Never invent features, ingredients, prices, discounts, certifications, availability or endorsements. Write `[يحتاج تأكيد]` and ask.
3. Keep the model as supplied: face, apparent age, skin tone, hair, body, distinctive features. No silent beautifying.
4. Keep the product as supplied: shape, proportions, colour, material, cap, label, logo. Never make up label text; if it is not legible, avoid the close-up or ask for a better photo.
5. Never promise perfect consistency from generated video. Inspect every generated shot.
6. Do not imitate a real person's voice, and do not put a real person in an ad they did not agree to. Music and fonts must be licensed.
7. Source files are never overwritten; every render gets a new version number.
8. Ask one short question at a time, and only when the answer changes the work.

## Which path
- **A product photo, and prompts for Google Flow wanted** (or a product photo with no other request): follow [engines/product-to-flow.md](engines/product-to-flow.md). First the model image prompt, then, once the user sends back the picture, the motion prompts.
- **A complete ad:** the path below. Its generated shots use the same engine.

## The path
Do the steps in order. Stop at each gate, show the result briefly, and wait for the answer. Record gates in `project.json` (`approved`, `rejected`, or `not_required` for G4 only).

### 1. Two questions
Ask whether there is raw footage or photos. Then ask what kind of ad it is (product, company, offer, launch...). If something is already attached or answered, do not ask it again: look at it first.

### 2. Script → **G1**
Write a creative script for 15, 30 or 45 seconds (ask if no length was given), in the dialect of the audience; Iraqi Arabic for an Iraqi audience. Give the voice text alone in one block, ready to paste into ElevenLabs or Gemini. Directing guidance: [engines/creative-cinematography.md](engines/creative-cinematography.md). If the user asks for ideas, offer 10 distinct ones and wait.

### 3. Keywords and the two options → **G2**
Always before any production, even if voice and pictures are ready. Give search keywords (Arabic and English) for Facebook, Instagram, Pinterest and TikTok, then ask the user to choose:
1. they upload a reference video, or
2. it is made without one.

If they upload one, analyse it frame by frame: cuts, transitions, moves, filming, type, colour, sound, with times. Say what can be recreated and what cannot.

### 4. Workspace and assets
```bash
python3 $SKILL/scripts/ad.py new <folder> --name "اسم المشروع"
```
Put copies of the files in `<folder>/assets/` and list them in `project.json`. Fill `project-brief.md`. Look at every asset and analyse it with [engines/visual-intelligence.md](engines/visual-intelligence.md).

### 5. Locks, storyboard, style → **G3**
- Fill `identity_locks.model` and `identity_locks.product`: [engines/identity-lock.md](engines/identity-lock.md).
- Write the shots in `shot-list.csv`; durations must add up to the agreed length.
- Show a short numbered menu of editing styles and let the user choose: `luxury` (dark, gold, slow), `clean` (light, calm), `bold` (strong colour, fast), or a custom one. Brand colours replace the defaults.

### 6. Shots → **G4**
- **Real footage or photos only:** set G4 to `not_required` and go on.
- **Generated shots needed:** read [engines/flow-generation.md](engines/flow-generation.md). First look for a connected video-generation tool. If there is one, state what it will cost if known and ask before spending. If there is none, say so plainly and give copy-ready prompts; the user generates the shots and uploads them. Check each shot against the locks and let the user choose.

### 7. Edit
Read [engines/editing-motion.md](engines/editing-motion.md) and [engines/sound-qc-campaign.md](engines/sound-qc-campaign.md). Fill `edit.json`, then:
```bash
python3 $SKILL/scripts/ad.py build <folder>
(cd <folder> && npx hyperframes check)
python3 $SKILL/scripts/ad.py render <folder> --draft
python3 $SKILL/scripts/ad.py qc <folder>
```
Open the contact sheet and look at every frame. Fix, repeat, then render without `--draft`. The final render is refused until G1 to G4 are passed.

### 8. Quality → **G5**
Run `qc` on the final render. Its numbers cover size, length, sound and black gaps only. Fill `qc-report.md` from the frames you looked at. A changed face, a changed product or a false claim fails the ad whatever the score. Send the user the MP4, and set G5 when they accept it.

### 9. Versions
On request: other hooks or CTAs, 1:1 and 16:9 (change `size` in `edit.json` and review the framing again), a cover image, and the caption. Then set `status` to `exported`, list the files in `deliverables`, and check:
```bash
python3 $SKILL/scripts/validate_project.py <folder>/project.json
```

## Autonomous mode
Only when the user says to work without stopping: set `automation` to `autonomous` and record G1, G3 and G4 as `auto_approved`. G2 and G5 always need the user. Still stop for missing facts, spending, and anything outside the agreed scope.

## Working with other skills
Raw talking footage goes through `cut-silences` and `cut-mistakes` first. For custom motion beyond `edit.json`, use the `hyperframes` and `gsap` skills and edit the generated `index.html`. If those skills are not installed, this one still works alone.
