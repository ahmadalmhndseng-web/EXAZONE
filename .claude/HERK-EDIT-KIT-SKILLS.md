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
