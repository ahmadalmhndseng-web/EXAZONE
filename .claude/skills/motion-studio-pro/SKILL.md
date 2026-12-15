---
name: motion-studio-pro
description: Studio-grade motion-graphics ads and brand videos (Reels/TikTok/Shorts 9:16, also 1:1, 4:5, 16:9) in Arabic or English, built with HyperFrames and GSAP and rendered to 60fps MP4 with original music, synced sound design, an Arabic-dialect voiceover (Iraqi by default) and -14 LUFS loudness, following the workflow of global motion studios (concept, beat sheet, design system, a tested motion kit, QA rubric, delivery). Use this for ANY request to make a motion graphic, موشن كرافيك، إعلان موشن، ريل إعلاني، فيديو ترويجي، إعلان لتطبيق أو مطعم أو كافيه أو متجر أو عيادة أو صالون، لوگو انترو، kinetic typography, a product launch or offer video, a chat-story ad (قروب العائلة), adding voiceover or music to such a video, or reviewing and improving an ad, even if the user does not mention HyperFrames or skills.
---

# Motion Studio Pro

Work like a top motion studio: decide the idea before pixels, design a system, animate with restraint and rhythm, and check everything before delivery. This skill bundles the tools to do that offline and deterministically.

`SKILL_DIR` = this file's folder. Reply to the user in their language (Arabic for this user), keep code/commands in English.

## The pipeline

### 1. Brief (2 minutes, don't skip)
Collect or assume: client & product, goal (awareness / offer / download / booking), audience & dialect, platform & format, length (15–30s), brand assets (logo, photos, screenshots, colours), offer facts, CTA, handle/URL.
- **Use only facts the user gave.** Never invent prices, discounts, URLs, phone numbers or claims; placeholders must look like placeholders and be listed in your reply for the user to confirm.
- If the user says "ابدأ" / gives little, choose defaults and state them in one line.

### 2. Concept + beat sheet
Read `references/concepts.md`, pick the concept that serves the goal (offer → kinetic promo with a big S4; app → chat story or phone walkthrough; luxury → slow kinetic with `luxury` mood). Write a beat sheet (time · on screen · sound) on the 120 BPM grid (beat 0.5s, bar 2s): hook on frame 0, product on the drop, offer on a bar line, end card ≥ 2.5s. For bigger jobs, show the beat sheet to the user before building.

### 2b. Direction (what separates studio work from "AI-looking" motion)
Cheap motion is a thousand safe defaults: linear moves, everything equally lit, silence. Before building, decide three things per beat:
- **Movement** — eased, never linear; big moves get *anticipation* (pull back before they go, `MK.anticipate`) and *follow-through* (parts keep moving after the body stops, `MK.follow`).
- **Light** — the eye goes to the brightest, sharpest thing. Pick ONE focus per moment and dim/blur the rest (`MK.spotlight`, `MK.focus`).
- **Sound** — every accent has a sound, placed on the word or frame it belongs to (`"@word"` refs in events.js). Sound is half the experience.

### 3. Design system
Read `references/design-system.md`. Set the `:root` tokens (dark/light/accent/accent-ink/ink, fonts), choose a type pairing (download with `scripts/get_fonts.py`), keep text inside the safe column. Plan light/dark scene rhythm.

### 4. Scaffold & build
```bash
python3 -I SKILL_DIR/scripts/new_project.py <dest> --template kinetic-promo   # or chat-story / vo-explainer
python3 -I SKILL_DIR/scripts/get_fonts.py <dest> "Lalezar:400" "Tajawal:500,800"   # optional
```
- `kinetic-promo`: 5 scenes (hook → hero → features → offer → end card), one hero move each, five different transitions, grain + vignette. Replace copy, tokens, product art, times (`T` object). Delete or duplicate scenes as the beat sheet requires.
- `chat-story`: the family-group chat ad (see `references/concept-chat-story.md`).
- `vo-explainer`: **voice-led** ad — the voiceover is the spine. Write `vo_script.json` (mark keywords with `*word*`), run `make_vo.py`, and every move, caption and SFX is placed on spoken words (`MK.at("word")`, `MK.captions`, `"@word"` in events.js). Change the script → re-run → the picture follows. Order for this template: make_vo → make_audio → mix_vo.
- Animate with `vendor/motion-kit.js` (`references/motion-kit.md`): `MK.textIn` (mask/rise/slam/pop), `MK.panelWipe/whip/zoomThrough/push/irisIn`, `MK.count`, `MK.burst/ring/flash/shake/shine/underline`, `MK.camera/drift/parallax`, `MK.grain`. Read `references/motion-language.md` for the eases, timing table and restraint rules — they are what makes it look expensive.
- **3D version** (real room/object, x-ray, macro dive, scanned head): read `references/three-d.md` — three.js canvas driven by `hf-seek`, HTML overlay for text, camera keyed on spoken words. Example: `ac-filter-3d/`.
- Need something the kit lacks (phone UI flows, notification stacks, number wheels, shader transitions)? See `references/registry.md` (448 HyperFrames blocks; mind the offline GSAP caveat).
- Product art: client photos/logo in `assets/`; never redraw a client logo. Without assets, build clean vector shapes in CSS/SVG (the demo coffee cup) rather than clip-art.

### 5. Sound
Edit `events.js` (`mood`, `bpm`, `drop`, `end`, SFX times matching every visual accent; any time may be `"@word"`, `"@word#1"` (2nd occurrence) or `"@word+0.1"` once words.js exists), then:
```bash
python3 -I SKILL_DIR/scripts/make_vo.py <dest>         # optional Arabic VO (edge-tts) → audio/vo/*.wav + word timings → words.js
python3 -I SKILL_DIR/scripts/make_audio.py <dest>      # original music + SFX (resolves @word refs) → audio/mix.wav
python3 -I SKILL_DIR/scripts/mix_vo.py <dest>          # ducking + -14 LUFS → audio/final.wav (always run)
```
Voiceover options (ElevenLabs first if it has credits, free neural voices as fallback), dialect writing rules and slot fitting: `references/audio-and-voice.md`.

### 6. Check → look → fix (loop until clean)
```bash
cd <dest>
npx --yes hyperframes@0.10.46 check                              # 0 errors; review warnings
npx --yes hyperframes@0.10.46 snapshot --at 0,0.7,2.1,4,6.2,8,10,11.1,13.8,17   # every scene + each transition midpoint
```
Read the contact sheet image the snapshot prints. Look for: elements visible before their entrance, cropped/overlapping text, empty half-frames, contrast, the first frame. Fix and re-snapshot.

### 7. Render & QA
```bash
npx --yes hyperframes@0.10.46 render --fps 60 --quality high --output renders/<name>-60fps.mp4   # ~3 min for 20s
bash SKILL_DIR/scripts/qa.sh <dest> renders/<name>-60fps.mp4      # contact sheet every 0.5s + streams + loudness
```
Run `python SKILL_DIR/forge/forge.py qa <dest> renders/<name>-60fps.mp4 --record` for the measured checks (black/frozen frames, silence, hook, text under the app UI, reading time, cuts vs sound; report in `renders/qa/report.md`, worst safe-zone frames in `renders/qa/safe-zone-N.png`). Fix every ❌, look at every ⚠️. Read `renders/qa/contact.png`, then score with `references/qa-rubric.md` (10 criteria × 10). Ship at ≥ 80 with no criterion < 6; otherwise fix the weakest criterion and re-render.

### 8. Deliver
Send the MP4 (SendUserFile, display render). In the reply: what the ad does scene by scene (short), the rubric score with the one or two weakest points, the facts/placeholders the user must confirm, which voice/music was used, and 2–3 concrete next options (another concept, other formats, per-character voices, captions version). Commit the project if working in a repo.

## Project records and audio engines (forge/)
Drive every project through the orchestrator: `python forge/forge.py next <project>` names the next stage, its agent and the
exact command; `run` executes automatic stages with their gate; review and delivery close only with the user's words
(`stage <project> review --said "..."`). Never publish for the user.
`forge/` holds the system's data layer: schemas, one JSON record per project, the decisions log and tests (`forge/README.md`).
- After delivering a new project: `python forge/forge.py scan`, then `python forge/forge.py validate`.
- Voice: `python forge/forge.py voice <project>` checks the TTS providers first, uses the best verified free one, and logs the use. ElevenLabs only with the user's explicit OK.
- Read `references/approved-knowledge.md` before designing: those rules were approved by the user and are checked by tests. New lessons go in as candidates (`forge/data/knowledge/candidates/`, with an executable check); run `knowledge check`, then show the user and approve only with their words (`knowledge approve <id> --said "..."`). Never approve on your own.
- Picking moves: `python forge/forge.py motion list --tag <mood>` lists the verified moves with their use and SFX; `motion show <id>` gives the exact call. Added a move to motion-kit.js? Add it to `forge/motion_library.py`, then `motion build` and `motion verify`.
- References from the user: `python forge/forge.py ref add <file>` then `batch`. Read the analysis (pacing, energy, palette, keyframe sheet) to set the brief's rhythm, but never copy a reference's brand, characters or look.
- Fonts: choose a pairing by mood (`python3 -I scripts/font_library.py list`) and scaffold with `--fonts <pairing>`; don't default to Cairo when the brand's mood is different.
- Placeholders: list every stand-in (company name, phone, handle) in the project record's `placeholders`; `forge qa` fails on any undeclared one and warns on declared ones until they are replaced.
- Style study of three talking-head reels with kinetic type: `references/style-study-talking-head-reels.md` (ideas to test, not rules; third-party work, never copy).
- Pacing: `forge qa` warns when more than 4 s pass without a cut or a new motion burst (pattern interrupt; ambient drift does not count, the end card may hold).
- Gradient-filled text (`background-clip: text`) needs vertical padding cancelled by negative margins, or Arabic dots (ي، ق) get clipped.
- Images and video loops: `python forge/forge.py gen recipes` lists the free local generators (gradient, bokeh, grain, a seamless bokeh-drift loop); `gen plan <project> --kind image|video --purpose "..." --recipe <name> [--param k=v]` then `gen run <id>` writes `assets/generated/<id>.png|mp4` with its record. Paid generation (ElevenLabs image/video through Claude's connector): `gen plan ... --prompt "..."`, check the balance with `account_get_usage`, tell the user the cost, `gen approve <id> --said "<their words>"`, call the connector once (generations_count 1, never a retry), then `gen register <id> <file>`. Never generate a real person, brand, logo or product look that the user did not supply.
- Regenerate an old project's music with `python forge/forge.py audio <project>`, not by calling a script directly: it runs the engine pinned to that project, so delivered audio never changes by accident.
- Changed `scripts/make_audio.py`? Run `python forge/forge.py verify-engines`. Every project must still pass.
- Record any architectural change as a new entry in `forge/DECISIONS.md`.

## Known gotchas (each cost a re-render once)
- Entrance `fromTo` must keep `immediateRender:true` (default) or the element shows early.
- Arabic is split by words only; `…` in TTS = long silence; ZWJ emoji break; numbers in RTL need `unicode-bidi:isolate`.
- A caption chunk must stay ≥ 0.4s + 0.25s/word (`MK.captions` need(n); clears the `line_unread` floor of ~0.375s + 0.225s/word); `MK.captions` merges short chunks automatically. Approved rule: `caption-readability-floor`.
- Full-frame end card covering the world: hide the world once covered (`tl.set("#world",{visibility:"hidden"})`) or check reports every hidden text as occluded.
- Frame 0 must already show the hook (check flags `first_frame_empty`).
- White text on saturated orange/red fails contrast — darken the bg or use dark text.
- CDNs may be blocked: fonts and GSAP are local; registry blocks need their GSAP src replaced.
- ElevenLabs: `generations_count: 1`, never retry a charged call; on quota errors switch to `make_vo.py` and tell the user.
