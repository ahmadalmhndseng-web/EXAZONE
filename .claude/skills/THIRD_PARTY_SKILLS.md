# Installed third-party video skills

Copied from public GitHub repositories on 2026-12-03 (shallow clone of the default branch), reviewed for unsafe code before install. Each folder keeps its original LICENSE where the upstream skill had one at that level; full licences are in the upstream repos.

| Source | Licence | Skills |
|---|---|---|
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | hyperframes, hyperframes-cli, hyperframes-registry, media-use, reverse-any-video, style-sampling, remotion-to-hyperframes, slideshow, figma, captions-overlay, motion-doctrine |
| [nateherkai/herk-edit-kit](https://github.com/nateherkai/herk-edit-kit) | MIT | edit-video, cut-silences, cut-mistakes, short-form-edit, video-storytelling, hyperframes-video-beats, style-library, motion-showreel, make-a-video, gsap, website-to-hyperframes |
| [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | MIT | ffmpeg-skill |
| [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Apache-2.0 | video-shotcraft |

Own skill: `arabic-reel-studio` (Arabic talking-head reels, forced-aligned captions).

## Notes
- Herk Edit Kit skills call `scripts/...`, `style-library/...`, `docs/...` relative to the kit root: run them from `video-kits/herk-edit-kit/` (copied there without demo videos). `hyperframes`, `hyperframes-cli`, `hyperframes-registry` come from the official HeyGen repo, not the kit's copies.
- HyperFrames CLI runs via `npx hyperframes` (Node 22.19+, FFmpeg). Its skills ask to send a usage note to HeyGen on first use — ask the user first; HeyGen API features are optional and need a key.
- ffmpeg-skill: `python3 .claude/skills/ffmpeg-skill/scripts/<tool>.py`; `scripts/_contract.py doctor` checks the environment.
- video-shotcraft: Remotion template in `template/` (`npm install` there before first render); sound effects in `assets/audio/`. Demo videos, gallery and README images were not copied.
- Updating: re-clone the upstream repo and copy the same folders.

## Archived (2026-12-03)
To cut per-message context, unused skills were moved to `video-kits/skills-archive/`: captions-overlay, edit-video, figma, hyperframes, hyperframes-cli, hyperframes-registry, hyperframes-video-beats, make-a-video, media-use, motion-doctrine, motion-showreel, remotion-to-hyperframes, reverse-any-video, slideshow, style-library, style-sampling, video-shotcraft, video-storytelling, website-to-hyperframes. Restore one with `git mv video-kits/skills-archive/<name> .claude/skills/`.

## huashu-motion (installed 2026-12-03)
Source github.com/alchaincyf/huashu-motion @ f4f38bfe, MIT, npm 0.6.1. Manual review: CAUTION (no exfiltration/credential access; on-demand downloads to ~/.cache/huashu-motion; local memory file ~/.huashu-motion). Only the skill folder is vendored; `bin/om` patched to run the pinned `huashu-motion@0.6.1` instead of an unpinned `npx --yes`.

## motionmaxxing (github.com/Tejashmakwana/motionmaxxing @ 8c8ec0f, Apache-2.0): reviewed 2026-12-03, CAUTION → installed
- install.sh only checks requirements and copies files; nothing system-wide. Installed with `--copy` (docs/media left out, 6 MB).
- voice.py reads the ElevenLabs key from env/.env/~/.elevenlabs and sends it only to api.elevenlabs.io.
- fetch_logo.mjs/brand.mjs fetch from api.svgl.app, cdn.jsdelivr.net and the brand URL you give them.
- imagegen.py shells out to `codex exec -s workspace-write` (optional; codex not installed here).
- The base64-reversed blob in blind_review.py is just the hidden answer key for blind A/B judging, not obfuscated code.
- Overlaps huashu-motion: pick one per project.

## greensock/gsap-skills @ aed9cfd (MIT): reviewed 2026-12-03, APPROVE
- Official, markdown-only references. Installed gsap-core, gsap-timeline, gsap-plugins and gsap-performance (skipped react, frameworks, scrolltrigger and utils). Replaces the HyperFrames `gsap` skill, now archived.

## iart-ai packs (MIT): reviewed 2026-12-03, APPROVE
- Commits: kinetic-typography-skills 2b79c81, motion-design-skills b85e50c, tiktok-video-skills 88e7152, ad-video-skills cc80716. The motion-skills repo is only an index.
- Markdown plus small ffprobe/screenshot scripts. No network calls except `npx playwright` inside seek-shot.sh (not installed); the only references are to Google Fonts and CDNs.
- Installed: kinetic-typography, animation-principles, beat-sync-editing, logo-animation, motion-art-direction, shot-composition, caption-animation, ad-creative-video.
- Skipped: remotion-video, after-effects, motion-background, color-motion, countdown, lower-thirds, short-form-video (overlaps short-form-edit), testimonial, launch-video.
