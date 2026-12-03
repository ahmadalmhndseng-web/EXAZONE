# EXAZONE: Arabic video ads & reels

User writes in Arabic (Iraqi dialect). Reply in short Arabic and send finished videos with SendUserFile.

## Where things are
- `ads/<client>/`: one folder per ad (`ad.config.js` + engine, or HTML + `render.cjs`). Talabati brand: red `#CE1126`, green `#007A3D`.
- `.claude/skills/`: active skills: `arabic-reel-studio` (speaker reels), `ai-actor-ad` (talking AI actors), `short-form-edit`, `ffmpeg-skill`, `cut-silences`, `cut-mistakes`, official GSAP skills (`gsap-core`, `gsap-timeline`, `gsap-plugins`, `gsap-performance`), iart motion skills (`kinetic-typography`, `animation-principles`, `beat-sync-editing`, `logo-animation`, `motion-art-direction`, `shot-composition`, `caption-animation`, `ad-creative-video`; their `scripts/seek-shot.sh`/`contact-sheet.sh` are not installed: use our `render.cjs AT=` and ffmpeg contact sheets), `preferred-voices` (pinned ElevenLabs voices), `kinetic-app-ad` (reference-video analysis, MANO-style app ads, chat-story videos, `scripts/mix.py` for VO/music/whoosh mix with silence checks), `huashu-motion` (pinned 0.6.1, guide in its `EXAZONE-GUIDE.md`), `motionmaxxing` (commit 8c8ec0f, needs ELEVENLABS_API_KEY for VO/music; set it via the environment, never in chat). Unused HyperFrames/Herk skills are parked in `video-kits/skills-archive/` (move one back into `.claude/skills/` only when needed).
- Scratch work (raw uploads, frames) goes in the session scratchpad, never in git.

## Preferred voices (user's favourites: always pick from these first)
| Voice | voice_id | Use for |
|---|---|---|
| مؤمل العباس (male narrator) | `27t8HdkwF7812XrcB2Ua` | Default ad/story narrator, warm or energetic |
| البزاز علي (Iraqi male, narration + ads) | `7GuGTyc18I5wWanLbbNq` | Iraqi stories, audiobooks, ads; second male option |
| Osama (young male) | `EHjxqqpt8CoDmTRHAP7P` | Young actor or character lines |
| Zahraa Nazar - Friendly (Iraqi female) | `lyCai1IuK6JS9oyYHRWs` | Any female voice: first-person stories, female narrator |
- Model eleven_v4, `generations_count:1`, direction tags such as `[warm, nostalgic storytelling]` or `[energetic, fast-paced ad read]`.
- Use another voice only if the user asks. Retired: Leen (MSA) and the designed «Dina» voice.

## Approval gate (user's standing rule)
Every new project starts with the brief questions (`video-brief` skill: up to 2 AskUserQuestion rounds, skip what is already known), then a storyboard in 2–3 styles (`storyboard` skill), and no final render happens before the user picks a style. A project is finished only when the user explicitly approves the final video. Until then, send drafts and keep iterating.

## Rules
- Never commit videos or frames of a real person the user uploaded; keep them in the scratchpad. AI-generated assets are fine.
- Final MP4s under 100 MB (GitHub limit): use `-crf 20 -maxrate 10M`.
- Audio: loudnorm in a separate pass from the video graph; target ≈-14/-15 LUFS, peak ≤ -1 dBFS; one soft whoosh per cut only.
- ElevenLabs (free plan): no video/avatar models; ~3 images/day; always `generations_count: 1`; never repeat a call to retry. Get an estimate before more than a few images.
- Playwright render scripts must be `.cjs` (repo is `"type":"module"`).
- Verify with a contact sheet + `ebur128` before sending, and check every VO segment is audible (`silencedetect`/`volumedetect`); never ship a video without hearing-level checks.

## Saving tokens
- Read only the part of a file you need; don't re-read files after editing them.
- Reuse existing scripts (`render.cjs`, `compose*.sh`, skill scripts) rather than rewriting pipelines.
