---
name: kinetic-app-ad
description: Analyse a reference reel/ad the user uploads, then build an app/brand ad or a short story video (e.g. a family story told through a group chat) in a kinetic style (red/white scene flips, brush strokes drawing, pills, phone UI, delivery map, word-on-beat slams) as HTML+GSAP rendered by Playwright, with Iraqi ElevenLabs VO, music on the beat and one whoosh per cut. Use for حلل فيديو / نفس الستايل / إعلان تطبيق / موشن كلمة بكلمة / MANO style.
---

# Kinetic app ad (reference → storyboard → render)

Working projects (all **approved**):
- `ads/talabati-mano/` (B: 15 s full-screen app ad).
- `ads/talabati-mano-c/` (C: 10 s words-on-beat).
- `ads/vaya/` (30 s restaurant story told in a family group chat).

## 1. Analysing a reference video (حلل فيديو)
Run these, then give the answer as an Arabic table of time, scene, text/VO, plus style, strengths, weaknesses and how we'd use it:
- `ffprobe` (size/fps/duration); cuts: `select='gt(scene,0.12)',showinfo` (0.3 misses soft cuts).
- Contact sheet: `fps=1,scale=232:-1,drawtext=…pts…,tile=5x4`; crop the area of interest at full res for detail.
- Loudness: `ebur128=peak=true`; spectrogram `showspectrumpic` (speech harmonics = VO present).
- VO text: faster-whisper large-v3 is cached. Decode to `f32le` 16 kHz with ffmpeg first, because passing the mp4 path fails (av `metadata_errors` error):
  `python3 -I -c "…WhisperModel('large-v3',device='cpu',compute_type='int8').transcribe(np.fromfile('a.raw',np.float32))"`.
- instagram.com is blocked by the proxy, so ask for an upload.

## 2. Storyboard gate
Use the `storyboard` skill with 3 styles, each with a free key still. The keys come from one HTML file with `#A/#B/#C` sections, screenshotted at deviceScaleFactor 0.5. Wait for the pick. The final is done only on «اعتمد».

## 3. Build
1. **VO:** `creative_generate_speech`, eleven_v4, voice from the preferred voices table below (default narrator `27t8HdkwF7812XrcB2Ua`), `generations_count:1`, with a `[energetic, fast-paced ad read]` tag. Use the returned word timings; the first 4 "words" are the tag. A 15 s ad needs ≈11 s of VO; a 10 s ad ≈6.5 s.
2. Copy a template from `templates/` to `ads/<client>/index.html`. Copy `scripts/render.cjs` and `templates/gitignore` to `.gitignore`. Assets: `gsap.min.js` and the Cairo 700/900 woff2 (from `ads/talabati-mano/assets/`).
3. Set the scene `cut=[…]` array and the word times:
   - **Full ad (B):** whole VO delayed by 1 s after a logo-draw intro, and every word pops at its VO time + 1.
   - **Words-on-beat (C):** cut the VO into phrases and place each on a music beat. City Groove from 60.3 s has beats at 0.499 + n·0.545 s (`ads/talabati-motion/assets/music.beats.json`).
4. Quick stills: `AT=0.7,2.2,… node render.cjs check`. Full: `node render.cjs frames` (≈15 s for 450 frames).
5. **Audio and encode:** write `mix.json` (format in the header of `scripts/mix.py`), then run `python3 -I .claude/skills/kinetic-app-ad/scripts/mix.py mix.json` from the project folder. It cuts the VO segments, adds a whoosh 0.22 s before each cut, mixes in the music at 0.22, runs loudnorm in its own pass, encodes at crf 20 / maxrate 10M, then prints per-segment levels, LUFS and silences.
6. Verify with a contact sheet and **the mix.py checks** before SendUserFile. No segment may be SILENT, and there must be no unexpected silences.

## Story videos (قصة قصيرة → فيديو), e.g. restaurant Vaya
- **Flow:**
  1. Brief: type, cuisine, feeling, duration.
  2. Write the story as `story.md`: a table of shot, narrator line; about 8 lines for 30 s.
  3. Run the storyboard with 3 styles: A realistic AI photos (costly, max 3 photos a day), B group-chat story, C warm words on embers (free).
- **Chat story template:** `templates/chat-story-30s.html`.
  - Scenes: chat bubbles that pop at the VO times; the dad's message «الليلة… بڤَيا» shakes; then embers + a skewer sliding in; a tray photo posted, then «🔕 آخر ظهور» and the screen dims to «سكتت التلفونات».
  - Then laugh words floating on a warm background; «عزيمة» struck through and turned into «لمّة»; a photo card plus the Lalezar gold logo on embers.
  - It's generic chat UI, not WhatsApp branding.
  - The chat `.feed` needs `overflow:hidden`, or old messages climb over the header.
- **Narrator:** eleven_v4 with `[warm, nostalgic storytelling, gentle smile]` and a `[laughs softly]` tag mid-story. A 30 s film needs ≈27 s of VO; delay it 0.5 s (`"voice_at":0.5` in mix.json, no `segs`).
- **Warm music:** huashu library `gentle-story` (piano, 84 bpm). Fetch it once with `.claude/skills/huashu-motion/bin/om music build gentle-story` into `~/.cache/huashu-motion/music/tracks/`, copy it to `assets/music.mp3`, and use `music_vol` 0.18. Other moods: `om music` lists them (warm-luminance, bright-step, playful-spark…).
- **Image limit hit (429 `free_tier_image_limit_reached`):** don't retry. Draw the photo in SVG (tray, skewers, tomatoes, bread) or use an emoji card, deliver the draft, and offer the real photo the next day.

## Voices and credits
- **Preferred voices (always first; full rules in `VOICES.md` here and in the `preferred-voices` skill):**

  | Voice | voice_id | Use for |
  |---|---|---|
  | مؤمل العباس (male narrator) | `27t8HdkwF7812XrcB2Ua` | Default narrator for ads and stories |
  | البزاز علي (Iraqi male) | `7GuGTyc18I5wWanLbbNq` | Iraqi storytelling and ads; second male |
  | أسامة Osama (young male) | `EHjxqqpt8CoDmTRHAP7P` | Young character or actor lines |
  | زهراء نزار Zahraa Nazar (Iraqi female) | `lyCai1IuK6JS9oyYHRWs` | Any female voice; first-person stories |

  Settings: eleven_v4, `generations_count:1`, direction tag first. Use no other voice unless the user asks. The notes below are history.
- **Swapping a voice on a finished video:** keep the animation, add a time-warp (`WN`/`WO` anchor arrays mapping new word starts to old, with `seek=t=>tl.seek(warp(t))`), and move the whoosh cuts with the same map. See `ads/dina/index.html`.
- **Female voices:** the ElevenLabs library has no Iraqi female voice. Leen `AHbaqQt1RVWdzjGu18Q4` is soft and warm but closer to MSA. A designed Iraqi young female voice is saved as «Dina - Iraqi young female» `hOMjkgNMHVterwRVXO1D` (designed with eleven_ttv_v3). Male narrator: `27t8HdkwF7812XrcB2Ua`.
- **Credits:** a 30 s narration costs ≈380–400 credits on eleven_v4. Check the balance before a full re-voice: a failed run reports «X credits remaining».
- **One-word fix without re-voicing:** generate only that word (≈6 credits, no tag), trim it with `silenceremove` both ends, then splice it over the old word's window (word timings ±0.03 s). Pad with silence so later timings don't move. Confirm with faster-whisper on the region.
- **Blueprint style** (`ads/dina/`, template `templates/blueprint-story-32s.html`): a grid background plus SVG strokes drawn with dashoffset; a column cracks (red path + shake), is erased and redrawn; a bridge builds over the river; a title block and a stamp. Good for engineering, education and any project «built step by step».

## Gotchas (all hit for real)
- **Silent VO:** `-ss` after `-i` (output seeking) keeps the original timestamps, so `afade=out:st=…` silences every later segment. Always seek before `-i` and add `asetpts=PTS-STARTPTS`. The user got a video with no voice because of this. The levels check in mix.py exists for this reason.
- **asplit deadlock:** one big filtergraph with `asplit` plus long `adelay`s hung ffmpeg for over 5 minutes. Write the segments to files and mix them as separate inputs (as mix.py does).
- **Brush stroke dot:** a round linecap with full dashoffset still shows a dot. Set the path `opacity:0` and turn it on at draw time (done in `draw()` in the templates).
- **Hook on frame 0:** the first word must slam in at about 0.05 s, not 0.5 s. A blank first frame loses the scroll.
- GSAP: always use `immediateRender:false` on fromTo calls placed later in the timeline. Hide pop targets with `gsap.set(…,{opacity:0})` at load.
- Latin text (App Store and similar) isn't in the Cairo Arabic subset, so it falls back to the system font. That is fine for badges.
- Claims: «أسعار أرخص», «بدقايق», price or offer tags, and store badges must be confirmed by the user. The logo is a placeholder bag icon until the real logo arrives.
