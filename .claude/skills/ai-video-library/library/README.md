# AI Video Library

Open collection of **live HTML, CSS, and GSAP building blocks**, **original code-synthesized sound effects**, and **AI-generated instrumental music** built for AI video workflows — animated captions, reusable motion primitives, full visual themes, pure-code backgrounds, transparent collage assets, synth SFX, and music beds.

Zero MP4 files. Every component runs live in the browser at 1080×1920 (or 1920×1080 for the 16:9 pieces) with a single paused GSAP timeline (`window.__timelines[id]`) and an editable `CONFIG` object at the top of the file.

[![A quick tour: browse captions and animations, then open one, scrub its timeline and copy it](assets/readme-demo.webp)](https://video.byap.dev/)

## One-command install (no full git clone needed)

Install the agent skill directly via [`skills.sh`](https://skills.sh) — works with Claude Code, Codex, Cursor, Windsurf, OpenCode, Antigravity, and 30+ agents without cloning the full repo:

```bash
npx skills add Aaryan6/skills --skill ai-video-library
```

Or pull a single component (plus only the fonts, CSS, and assets it needs) straight into your project with the zero-clone CLI:

```bash
npx github:Aaryan6/ai-video-library find pill --in captions
npx github:Aaryan6/ai-video-library add cap-amber-skewed-glow ./my-video
```

### Or paste a setup prompt into your AI coding agent

> Set up AI Video Library so you can use its 531 captions, animations, themes, backgrounds, synthesized SFX, and AI music in my videos (zero-clone mode):
> 1. Fastest: run `npx skills add Aaryan6/skills --skill ai-video-library` (auto-installs the skill in ~2 seconds without cloning the media repo).
> 2. Or copy `skill/` from https://github.com/Aaryan6/ai-video-library into your agent's skills folder:
>    - Claude Code: `~/.claude/skills/ai-video-library/`
>    - Codex / ChatGPT CLI: `~/.codex/skills/ai-video-library/`
>    - Cursor: `~/.cursor/skills/ai-video-library/`
>    - Windsurf: `~/.codeium/windsurf/skills/ai-video-library/`
>    - OpenCode: `~/.config/opencode/skills/ai-video-library/`
>    - Antigravity: `~/.gemini/config/skills/ai-video-library/`
>    - Claude Desktop: zip `skill/` and upload it in Settings -> Capabilities -> Skills
> 3. Run `python <installed-skill>/scripts/lib.py find pill --in captions` to verify remote mode works, then read `SKILL.md` and `DESIGN-TIPS.md`.

*(Cloning the full repo to `~/ai-video-library` is optional — only needed for offline browsing or contributing new items.)*

## Browse online or locally

- **Live showcase:** https://video.byap.dev/
- **Setup & usage guide:** https://video.byap.dev/#sec=guide
- **Locally:** double-click [`index.html`](index.html) in any browser — no build step or server required. Hover any card to preview its live animation, or click to open it in the visualizer: scrub its timeline, slow it down, swap the backdrop, check safe zones, and copy its palette, fonts, code, or CLI command.

## What's inside

| Section | Count | Folder |
|---|---:|---|
| **Captions** | 31 | `captions/<slug>/` |
| **Animations** | 267 | `animations/components/<pack>/` (235 upright 9:16, 32 wide 16:9) |
| **Themes** | 32 | `themes/styles/<slug>/` (29 ready to use, 3 coming soon: film and stills only, code not included) |
| **Backgrounds** | 10 | `backgrounds/<slug>/` |
| **Assets** | 100 | `assets/<pack>/` (collage cutouts, cartoon people, 84 round photos for match cuts) |
| **Sound effects** | 43 | `sfx/synth/` (+ `make_sfx.py` generator) |
| **Music** | 45 | `music/` (AI-generated instrumentals + prompts) |
| **Starters** | 3 | `starters/<slug>/` (whole 16:9 films with music and sound: a 30-second SaaS launch video, a 38-second collage explainer and a 28-second 3D launch film with no voice) |
| **AI Skill** | 1 | `skill/` (`SKILL.md`, `DESIGN-TIPS.md` + `scripts/lib.py` CLI) |
| **Skills that make videos** | 25 | 7 by Aaryan in [Aaryan6/skills](https://github.com/Aaryan6/skills) + 18 community skills linked in `skills/skills.json` |

All presenters shown in previews are **generated fictional stand-ins** — replace their image paths with your own footage or cutout plates.

## Use with AI agents (Claude Code, Codex, Cursor, Windsurf, OpenCode, Antigravity)

This repo includes a portable agent skill in [`skill/`](skill/SKILL.md) with a zero-dependency Python CLI ([`skill/scripts/lib.py`](skill/scripts/lib.py)) and a zero-dependency Node CLI ([`bin/cli.mjs`](bin/cli.mjs)). Both work **without cloning the full repository** (fetching `catalog.json` over HTTP and downloading only the files each component references), and `lib.py` automatically uses a local clone if one exists.

```bash
# Search and install on demand (Python skill CLI — works locally or zero-clone)
python skill/scripts/lib.py find --in captions
python skill/scripts/lib.py find --in animations --type transition --where full
python skill/scripts/lib.py find --in animations --aspect 16:9
python skill/scripts/lib.py find whoosh --in sfx
python skill/scripts/lib.py use cap-amber-skewed-glow ./my-video-project
python skill/scripts/lib.py update --preview
python skill/scripts/lib.py update

# Or with Node (no clone required)
npx github:Aaryan6/ai-video-library find pill --in captions
npx github:Aaryan6/ai-video-library add cap-amber-skewed-glow ./my-video-project
```

1. `lib.py use` (and `cli.mjs add`) automatically copies or downloads only the component HTML plus every font, stylesheet, script, and image it references into your project (and strips the preview-only `embed.js` player).
2. **Staying up to date:** In local clone mode, `lib.py find` checks GitHub at most once every 24 hours without changing anything automatically. In remote mode, `catalog.json` caches for 1 hour and pins both the catalog and component downloads to the same commit SHA (so a renamed file on `main` can't break a download). Run `python skill/scripts/lib.py update --preview` to inspect incoming updates and any diff to `SKILL.md` or `lib.py`, then `update` to refresh assets/cache (it leaves your installed skill untouched unless you explicitly pass `--refresh-skill`).

## Render your first MP4 in 2 minutes

Every component exposes a single paused GSAP timeline on `window.__timelines[id]` and a `CONFIG` object at the top. See [`starters/README.md`](starters/README.md) for three minimal copy-paste recipes:

- **HyperFrames** — native single-command render (`npx hyperframes render caption.html -o out.mp4`)
- **Remotion** — drop-in [`starters/remotion/LibraryComponent.tsx`](starters/remotion/LibraryComponent.tsx) wrapper that seeks `window.__timelines[id]` per frame
- **Playwright + FFmpeg** — standalone [`starters/playwright-ffmpeg/render.py`](starters/playwright-ffmpeg/render.py) script (supports `--audio` and `--transparent` overlays for CapCut, Premiere, and DaVinci)
- **16:9 long-form starter** — [`starters/vox-explainer-16x9/`](starters/vox-explainer-16x9/index.html), a 38-second sample explainer driven by one `CONFIG` that you extend to 8 to 15 minutes

## Start from a whole video

[`starters/saas-launch-16x9`](starters/saas-launch-16x9/index.html) is a finished 30-second product launch film at 1920x1080: eleven scenes, cuts on the beat, music and synced sound effects, all driven by one `CONFIG` block. Put in your product name, colours, copy, screens and numbers, then render it:

```bash
python skill/scripts/lib.py use starter-saas-launch-16x9 ./my-launch
python starters/playwright-ffmpeg/render.py ./my-launch/starters/saas-launch-16x9/index.html launch.mp4
```

The same scenes are also 13 separate pieces (`find --in animations --aspect 16:9`), and the look is the [SaaS Launch theme](themes/styles/saas-launch/THEME.md). The brand, people, quotes and numbers in it are made up, so replace all of them before you publish.

## Skills that make videos

These are agent skills that make a whole video, or a part of one. They live in [Aaryan6/skills](https://github.com/Aaryan6/skills), so you can install one without cloning this library. The [Skills page](https://video.byap.dev/#sec=skills) has a ready install prompt for each.

| Skill | What it makes |
|---|---|
| [stickman](https://github.com/Aaryan6/skills/tree/main/stickman) | Stick-figure films on any topic, with music and sound |
| [whiteboard](https://github.com/Aaryan6/skills/tree/main/whiteboard) | A hand draws any topic on a whiteboard while a voice explains |
| [mannequin-3d](https://github.com/Aaryan6/skills/tree/main/mannequin-3d) | 3D exercise and body videos where the working muscles glow |
| [stop-motion-explainer](https://github.com/Aaryan6/skills/tree/main/stop-motion-explainer) | Vertical explainer reels in a paper stop-motion look |
| [omni-flow](https://github.com/Aaryan6/skills/tree/main/omni-flow) | AI video clips and images on Google Flow |
| [codex-image](https://github.com/Aaryan6/skills/tree/main/codex-image) | Images and transparent cut-outs with your ChatGPT login |
| [gemini-tts](https://github.com/Aaryan6/skills/tree/main/gemini-tts) | Voiceovers from a script |

### Community video skills

Curated open-source skills for video engines, editing, 3D, math animation, and audio (linked in [`skills/skills.json`](skills/skills.json), never copied here):

| Skill | Author | What it does |
|---|---|---|
| [hyperframes](https://github.com/heygen-com/hyperframes/tree/main/skills/hyperframes), [reverse-any-video](https://github.com/heygen-com/hyperframes/tree/main/skills/reverse-any-video), [media-use](https://github.com/heygen-com/hyperframes/tree/main/skills/media-use) | HeyGen | Render HTML/CSS/GSAP videos to MP4, remake reference videos frame-by-frame, and source/grade media |
| [video-use](https://github.com/browser-use/video-use), [manim-video](https://github.com/browser-use/video-use/tree/main/skills/manim-video) | Browser Use | Edit real footage by conversation (silence removal, captions, overlays) + Manim explainers |
| [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/tree/main/skills/ffmpeg-skill) | kajisho5 | Natural-language local FFmpeg editing (cut, face-track 9:16 crop, subtitles, loudness, compress) |
| [remotion-best-practices](https://github.com/remotion-dev/skills/tree/main/skills/remotion-best-practices), [remotion-captions](https://github.com/remotion-dev/skills/tree/main/skills/remotion-captions) | Remotion | Official React programmatic video and word-timed caption skills |
| [fframes-video](https://github.com/dmtrKovalenko/fframes/tree/main/skills/fframes-video) | Dmitriy Kovalenko | Fast Rust/SVG programmatic video rendering |
| [gemini-api-cli](https://github.com/google-gemini/gemini-skills/tree/main/skills/gemini-api-cli) | Google Gemini | Images (Nano Banana), video (Veo/Omni), TTS, music (Lyria) and video analysis from the shell |
| [text-to-speech](https://github.com/elevenlabs/skills/tree/main/text-to-speech), [sound-effects](https://github.com/elevenlabs/skills/tree/main/sound-effects), [music](https://github.com/elevenlabs/skills/tree/main/music), [speech-to-text](https://github.com/elevenlabs/skills/tree/main/speech-to-text) | ElevenLabs | Voiceovers, custom SFX, instrumental music and word-level transcription |
| [blender-animation](https://github.com/EL4CTEO/blender-skills/tree/main/skills/blender-animation) | EL4CTEO | 3D animation, camera moves and rigging in Blender |
| [manim-composer](https://github.com/adithya-s-k/manim_skill/tree/main/skills/manim-composer) | Adithya S Kolavi | 3Blue1Brown-style math and science explainer planning and animation |
| [code-video-showcase](https://github.com/Moessif/code-video-showcase) | Moessif | Beat-synced multi-style showcase reels in HTML/Canvas/SVG/Three.js |
| [short-editing](https://github.com/Melvynx/video-agent-skills/tree/main/skills/short-editing) | Melvyn Malherbe | End-to-end vertical talking-head editing for Shorts, Reels and TikTok |

**Suggest a skill:** know a good one for making or editing video, yours or someone else's? [Open an issue](https://github.com/Aaryan6/ai-video-library/issues/new) or add it to the `community` list in [`skills/skills.json`](skills/skills.json) and send a PR. Community skills are linked, never copied here, and are tested before they are listed. An entry looks like this:

```json
{
  "slug": "skill-name",
  "title": "Skill name",
  "author": "Author's name",
  "repo": "https://github.com/author/repo",
  "folder": "path/to/skill-name",
  "desc": "What it makes, in one sentence.",
  "needs": "ffmpeg, an API key, ...",
  "license": "MIT",
  "try": "/skill-name an example request",
  "tested": "2026-12-26",
  "tags": ["captions"]
}
```

Leave out `folder` if the skill is the whole repo. Add `"branch"` if the default branch is not `main`, and `"preview"` for an image stored in `skills/previews/`.

## Using a component manually

1. Open any `captions/<slug>/caption.html` or `animations/components/<pack>/<slug>.html`.
2. Edit the `CONFIG` block at the top (words, timestamps, numbers, accent colors, or footage path).
3. Render with [HyperFrames](https://github.com/hyperframes/hyperframes) or any Chromium/GSAP frame-capture renderer using `window.__timelines["<composition-id>"].seek(t)`.

## Rebuilding the index

After adding or editing any component, run:

```bash
python build.py
```

This regenerates `catalog.json` and `data.js` in under a second.

## License

Released under the [MIT License](LICENSE). The MIT License covers the original code, HTML/CSS/GSAP templates, themes, captions, CLI, synthesized SFX, and AI-generated assets in this repository. The coming-soon themes (Living Atlas, Bright Science, Screenlife) are shown as films and stills only and are not covered by the MIT License. Bundled third-party files (such as GSAP in `assets/vendor/`, fonts in `assets/fonts/` and theme `template/` folders, and brand icons in `assets/icons/`) remain under their respective licenses. The photos in `assets/round-photos/` are CC0, public domain, or NASA images; the source, license, and credit line for each one are in that folder's `manifest.json`.
