# Herk Edit Kit skills

The 15 skills in `.claude/skills/` come from [herk-edit-kit](https://github.com/nateherkai/herk-edit-kit) by Nate Herk.
Each skill folder carries its license: MIT for the kit's own skills, Apache-2.0 for
`hyperframes`, `hyperframes-cli`, `hyperframes-registry` and `gsap` (bundled from HyperFrames).

Several skills (edit-video, cut-silences, cut-mistakes, short-form-edit, short-form-video,
make-a-video, motion-showreel, video-storytelling, hyperframes) run scripts or read docs that live
in the kit itself (`scripts/`, `docs/`, `MOTION_PHILOSOPHY.md`, `style-library/`). For the full
pipeline, clone the kit and work from its root:

```sh
git clone https://github.com/nateherkai/herk-edit-kit.git
cd herk-edit-kit && npm ci && npm run setup
```

Requires Node 22+ and FFmpeg. Paid services (ElevenLabs, Kie.ai) need your own keys in the kit's `.env`.

## ad-studio-keem

`.claude/skills/ad-studio-keem/` is copied from the organization's own Claude skill of the same name.
It builds Arabic or English 9:16 motion-graphics ads in 10 styles from one `ad.config.js`:
`bash .claude/skills/ad-studio-keem/scripts/ad.sh new|preview|render <dir>`.
It needs Node (gsap and fonts are installed by `new`), Playwright with Chromium, ffmpeg, and Python with numpy.
