---
name: arabic-chat-ad
description: Build a vertical 9:16 Arabic motion-graphics ad (Reels/TikTok/Shorts) told as a group chat — a family or friends WhatsApp-style group argues, then the client's app/product solves it — rendered with HyperFrames at 60fps, with an original synthesized beat + SFX and an Iraqi (or other Arabic dialect) voiceover ducked under the music. Use this whenever the user asks for إعلان قروب العائلة، فكرة الشات، إعلان محادثة، إعلان تطبيق توصيل/متجر بأسلوب الدردشة، or wants to turn a client's logo and app screenshots into a chat-story ad, add تعليق صوتي عراقي to such an ad, or reuse "the family-group ad" for a new client — even if they don't say "skill" or "HyperFrames".
---

# Arabic chat-story ad (قروب العائلة)

A 26-second 1080×1920 ad in three acts, built as a HyperFrames composition:

1. **The problem (0–8s)** – group members message fast, one every ~1.2s, each wanting something different. Header shows "X يكتب…" before each bubble.
2. **The solution (8–21.5s)** – "أنت" drops a share card for the client's app on the beat drop; everyone picks happily; an order/booking card confirms; system pills show progress ("🛵 الطلب بالطريق…", "✅ وصل الطلب!"); a reaction ❤️ lands.
3. **The end card (21.6–26s)** – the chat panel folds into the app icon, flips, and becomes the end card: logo, tagline, CTA pill (pulses), perks line, with a punchline headline above ("قروب العائلة اتّفق / لأول مرة 😂").

Why this structure works: the first frame already shows a message (no empty opener), the conflict is relatable in any Arab household, and the product appears exactly on the music drop so the cut feels earned.

## What to ask for / gather

- Client logo (PNG) and a few product images or app screenshots to crop into small square icons (food items, products, a scooter, a discount badge…). Put them in `assets/`.
- Brand colour (the template uses red `#e93946`; text-on-light accent must be darker, e.g. `#d42736`, to pass contrast).
- The offer facts — only use claims the user gave (discount %, "بدون اشتراك", free delivery…). Never invent a domain, price or claim; flag anything you couldn't verify.
- Dialect for the chat and voiceover (default Iraqi: شنو، هسه، أكو، يريد، عاشت إيدك).

If the user just says "ابدأ" use sensible defaults and say what you assumed.

## Build steps

The skill folder is `SKILL_DIR` below (this file's directory).

1. **Scaffold**: copy `SKILL_DIR/assets/template/` to a new project folder, set the name in `package.json`, then copy the colour-emoji font (it's 11 MB so it isn't bundled):
   `cp /usr/share/fonts/truetype/noto/NotoColorEmoji.ttf <project>/fonts/` (find it with `fc-list | grep -i emoji` if elsewhere). Write a `meta.json` `{"id": "<name>", "name": "<name>"}`.
2. **Assets**: crop the client's images into `assets/` (square-ish PNGs, ~300px). Update the `<img src>` paths for the 7 floating `.deco` icons, the share card, the order card items and the logo.
3. **Script the chat**: edit `PEOPLE`, `MSGS`, the `share` and `order` HTML strings, the header title/members, the end-card texts and `#endHead`. Keep each bubble short (≤ ~22 Arabic chars) — bubbles are `white-space:nowrap` inside a 660px column. Details and the timing grid are in `references/timing-and-layout.md`; read it before changing times or heights.
4. **Keep events.js in sync**: every message time `t` gets a `pop`, typing gets `tick`s, big moments get `hit`s, the fold gets `whoosh`es. `drop` is where drums start (the share card). If you move a message, move its sound.
5. **Music + SFX**: `python3 -I SKILL_DIR/scripts/make_audio.py <project>` → `audio/mix.wav` (original numpy synthesis, 120 BPM, no licensing issues).
6. **Voiceover** (optional but usually wanted) — see below, then `python3 -I SKILL_DIR/scripts/mix_vo.py <project>` → `audio/final.wav`. Run `mix_vo.py` even without a voiceover: it then just copies the music, and `index.html` plays `audio/final.wav`.
7. **Check, look, render** (pin the CLI version the template's package.json uses):
   ```bash
   cd <project>
   npx --yes hyperframes@0.10.46 check
   npx --yes hyperframes@0.10.46 snapshot --at 0.2,4,8.4,12,16.5,20,21.9,23.5,25.5
   npx --yes hyperframes@0.10.46 render --fps 60 --quality high --output renders/<name>-60fps.mp4
   ```
   Fix every check error. Known harmless warnings: nested_structure, duplicate_media, container_overflow on `.deco`, and a contrast false positive on the small Latin brand name. Read the snapshot PNGs before rendering — a passing check doesn't show overlaps. Render takes ~3 minutes.
8. Verify the MP4 (`ffprobe`: h264 1080×1920 60fps + aac, 26.0s), send it to the user, commit.

## Voiceover

One narrator over the whole ad works better than voicing each character: the messages are ~1.2s apart, too fast for dialogue. Four lines, one per act beat, written in the dialect:

| key | starts | slot | example (Iraqi) |
|---|---|---|---|
| vo1 | 0.4 | ≤ 7.3s | كل ليلة نفس القصة، ماما تسأل شنو نتعشى، بابا يريد شي رخيص، وكل واحد يريد شي! |
| vo2 | 8.3 | ≤ 7.0s | بس هسه أكو طلباتي! كل واحد يختار اللي يريده، خصم يوصل خمسين بالمية، وبدون اشتراك! |
| vo3 | 16.0 | ≤ 5.0s | تطلب بضغطة، ويوصلك لباب البيت. |
| vo4 | 22.9 | ≤ 3.0s | طلباتي، كل طلباتكم بمكان واحد! |

Put start times in `events.js` under `"vo"`, and the text in `vo_script.json`.

**Option A — ElevenLabs (best acting)**: `creative_list_voices` with `languages:["ar"]`, search "iraqi" (e.g. an Iraqi ads narrator). Generate with model `eleven_v4`, audio tags like `[excited]`, `[warmly]`, and **`generations_count: 1`** — the default makes 2 takes and doubles the cost. A full set costs ~150 credits. Never re-call a generation to retry; poll `creative_get_flow_run_status`. If it fails with `charging_failed` / quota, the user is out of credits: don't retry, go to option B and tell them. Download the `generation_links` into `audio/vo/<key>.mp3`, then convert/trim to `<key>.wav` with the same ffmpeg filter `make_vo.py` uses.

**Option B — free Microsoft neural voice**: `pip install edge-tts`, then `python3 -I SKILL_DIR/scripts/make_vo.py <project>`. Iraqi voices: `ar-IQ-BasselNeural` (male), `ar-IQ-RanaNeural` (female); other dialects: `ar-SA-…`, `ar-EG-…`, `ar-KW-…` etc. It prints each clip's length.

Fitting rules (learned the hard way):
- `…` / "..." makes ~0.9s of dead air in TTS — use commas instead.
- Write numbers as words ("خمسين بالمية") so the voice reads them naturally.
- If a clip overruns its slot, shorten the text first, then raise `rate` (up to ~+15%); regenerate only that key: `make_vo.py <project> vo4`.
- `mix_vo.py` ducks the music ~9 dB under the voice (`--duck-db` to change). Check balance with `ffmpeg -ss 10 -t 2 -i audio/final.wav -af volumedetect -f null -` — speech and music-only sections around −15…−17 dB mean is right.

## Environment notes

- GSAP is served locally from `vendor/gsap.min.js` and Cairo from `fonts/` because CDNs may be blocked; don't switch to CDN links.
- edge-tts behind the sandbox proxy needs the proxy CA; `make_vo.py` patches `certifi` to `/root/.ccr/ca-bundle.crt` when that file exists.
- Everything must be deterministic: no `Math.random()`/`Date.now()` in the page.

## Reply to the user (Arabic)

Send the MP4, then in Arabic: what the ad shows act by act, which voice was used (and why if it's the fallback), facts they must verify (discount %, subscription claim), and offers: different voice, per-character voices, 16:9 or 1:1 cut, or a second concept.
