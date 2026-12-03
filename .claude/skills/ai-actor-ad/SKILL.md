---
name: ai-actor-ad
description: Make a 15 s vertical (9:16) agency-style ad where photorealistic AI "actors" speak on camera (lip-synced, Iraqi/Arabic voice) under motion graphics, captions and an end card, on a free ElevenLabs plan. Use for اعلان بممثلين / ممثلين يتكلمون / شخصيات واقعية / إعلان وكالة / talking actors ad.
---

# AI actor ad (photo → talking actor → motion graphics)

Working reference project: `ads/talabati-actors/` (copy it as the starting point).

## Free-plan facts (don't rediscover)
- ElevenLabs free plan: every video/avatar model (Kling, Seedance, OmniHuman, Aurora, HeyGen, VEED) is locked. Images work but the **daily image limit is ~3 images**; plan scenes around 3 photos.
- Image node default aspect is 16:9: create nodes with `creative_add_flow_node` + `model_parameters {"aspect_ratio":"9:16","resolution":"2K","quality":"high"}`, then `creative_run_flow_nodes` with `generations_count:1`. 2K ≈ 275 credits/image (1152×2048).
- Keep the character identical across prompts: repeat the same full description (age, hair, beard, skin, clothes, room, light). End every prompt with "No text, no logos, no watermark."
- Speech: eleven_v4, `generations_count:1`. Narrator `27t8HdkwF7812XrcB2Ua` (مؤمل العباس) or `7GuGTyc18I5wWanLbbNq` (البزاز علي, Iraqi); young actor `EHjxqqpt8CoDmTRHAP7P` (Osama); female actor `lyCai1IuK6JS9oyYHRWs` (Zahraa Nazar, Iraqi). See the preferred voices table in CLAUDE.md. Results include word timings: use them for captions and cuts.
- Tell the user the actors are AI-generated, not real people. Confirm before spending credits on more than the agreed images.

## Pipeline
1. Script (≈15 s): 2 actor lines (≤4 s each) + narrator for map/food/CTA. One flow for everything.
2. 3 photos: actor facing camera (talk shot 1), actor with phone (talk shot 2), group eating (B-roll).
3. Lip-sync locally: `bash scripts/setup_sadtalker.sh` once (~4 GB, user approval needed the first time), then per line:
   `python inference.py --driven_audio l1.wav --source_image s1.png --result_dir out1 --preprocess full --still --enhancer gfpgan --cpu`
   (16 kHz mono wav, image 1080×1920; ~6 min per 4 s clip on 4 CPUs; output is 2160×3840 at 25 fps). Run both clips in one background command.
4. Overlay: `scripts/template.html` + `scripts/timeline.js`. Talking scenes have class `hole` (transparent); edit the `W` scene windows and caption times from the word timings. Render with `PNG=1 node render.cjs frames_png` (`AT=1,5,9` for quick stills; check on grey).
5. Composite: `scripts/compose_talk.sh`: audio in its own pass (loudnorm never in the video graph), talk clips zoomed from the 2160 source (face push-in), black filler under the motion scenes, overlay, light grain. **Keep `-crf 20 -maxrate 10M`**: heavy grain at crf 18 made a 164 MB file that GitHub rejects.
6. Verify: contact sheet of 7 frames, `ebur128` (≈-15 LUFS, peak ≤ -1 dBFS), then SendUserFile.

## Gotchas
- GSAP `fromTo` renders its start state immediately: use `immediateRender:false` on flashes/ripples placed later in the timeline, otherwise a white haze covers the opening.
- Keep pins and labels above the caption zone (bottom ~600 px).
- Don't claim store availability or delivery times unless the user confirms.

## Approval gate
Before any paid generation or final render, run the `storyboard` skill: 2–3 styles, then wait for the user to pick one. Deliver the final as a draft; the project is complete only after the user explicitly approves.
