---
name: "ad-studio-keem"
description: Produce professional, scroll-stopping motion-graphics video ads (Instagram/TikTok Reels 9:16) for any business a client brings — restaurants, cafés, clinics, pharmacies, salons, gyms, stores, perfume, real estate, apps, gaming, Ramadan/heritage brands — in Arabic (RTL) or English, in 10 visual styles (swoosh, kinetic, luxury, pop, neon, minimal, gradient, editorial, blocks, heritage), with professional Arabic fonts, curated colour palettes, smooth animation, music, sound effects and optional voice-over, rendered to a real MP4. Code-based (config → HTML/SVG + GSAP → frame-by-frame Playwright + ffmpeg), so no paid AI video generator is needed and every ad is re-brandable in minutes. Use this whenever the user asks for an ad, promo, reel, commercial, اعلان, ريلز, فيديو اعلاني, موشن جرافيك, a video for a client/business/product, ad style options, or wants to recreate an ad they share — even if they don't say "motion graphics".
---

# Ad Studio — production

An ad is one config file (`ad.config.js`): brand, palette, style, scenes. The bundled engine turns it into a 14–25 s animated ad and renders an MP4 with a timed royalty-free soundtrack (and a voice-over if `voice.mp3` is present).

Companion skills in this plugin — use them when the job calls for it:
- **ad-script** — hooks and full scripts that sell (dialects, frameworks, voice-over text). Use it to write the copy before building.
- **ad-brand** — choose palette + font pairing from the business, logo or colours given.
- **ad-voice** — generate an Arabic voice-over and sync scenes to it.
- **ad-publish** — cover image, feed formats (4:5, 1:1), caption + hashtags, client delivery message.

Reply in the user's language (often Arabic) and keep technical detail out of the chat unless asked.

## Bundled files
- `scripts/ad.sh` — `new <dir> [example]` scaffold (installs gsap + 18 font families) · `preview <dir>` stills + `preview/sheet.png` · `render <dir>` → `ad.mp4` · `update <dir>` refresh engine files · `styles` list.
- `assets/engine/` — `engine.js` (styles, scenes), `engine.css`, `icons.js` (28 icons), `palettes.js` (21 palettes).
- `assets/examples/*.js` — a complete config per style. Start from the closest.
- `references/config.md` — every field, scene type, palette and font. Read before writing a config.
- `references/styles.md` — what each style looks like and when to pick it.

## The 10 styles (quick pick)
| Style | Look | Best for |
|---|---|---|
| `swoosh` | brand colour ↔ light, flowing line between scenes | restaurants, delivery, clinics, services |
| `kinetic` | black/brand/white hard cuts, huge words, flashes | gyms, sport, sales, events |
| `luxury` | dark + gold, serif, slow blur-fades | perfume, jewellery, real estate |
| `pop` | new bright colour each scene, stickers, confetti | kids, gifts, sweets |
| `neon` | dark, glowing outlines, glitch | gaming, nightlife, tech |
| `minimal` | white space, soft shadows, silky mask reveals, progress bar | pharmacy, medical, premium services |
| `gradient` | moving mesh gradients, glass cards, blur transitions | apps, fintech, beauty, tech launches |
| `editorial` | magazine pages, serif headlines, thin rules | cafés, fashion, books, architecture |
| `blocks` | bold colour blocks, striped wipes, slanted slams | streetwear, sales, youth brands |
| `heritage` | Arabic calligraphy, geometric star pattern, gold ornaments | Ramadan, Eid, dates, oud, traditional food |

If the client didn't choose, pick one and say why in a line. Offering the same ad in 2–3 styles (change only `style`) is a strong sales move.

## Workflow
1. **Brief** — business, offer, CTA channel (WhatsApp/call/booking/store/app), location/hours, colours/logo, language/dialect, length (default 15–20 s), voice-over yes/no. Ask only for what's missing; unknown phone/prices get obvious placeholders (`07XX XXX XXXX`, `05X XXX XXXX`) that you list at delivery. Never invent claims (awards, "24 h", "daily", ratings) the client didn't give — use neutral wording instead.
2. **Script** — follow **ad-script** (hook in the first 2 s, one idea per scene, offer, CTA). 6–9 scenes.
3. **Brand** — `brand.palette` from **ad-brand** (or the client's hex colours), optionally `fonts`.
4. **Build** — `bash <skill>/scripts/ad.sh new ./ads/<client> <closest-example>`, then write `ad.config.js` (fields in `references/config.md`). Big lines ≤ 4 words; `*accent*` whole words only (never split an Arabic word); `\n` to balance lines.
5. **Preview** — `ad.sh preview`, then look at `preview/sheet.png`: overflow, overlaps, low contrast, broken Arabic joining, text hidden behind shapes. Fix in the config (shorter text, `bigSize`, scene `surface` override) before touching the engine.
6. **Voice-over (optional)** — follow **ad-voice**; it times scenes to the voice pauses.
7. **Render** — `ad.sh render` (~1 min per 20 s; run in background if the shell may time out).
8. **Verify** — grab 3–4 frames from `ad.mp4` (mid-scene, not mid-transition) and confirm duration/streams with `ffprobe`. You can't hear audio — say so.
9. **Deliver** — send the MP4, style + why, scene table, placeholders to replace, then **ad-publish** for cover/caption/formats if wanted.

## Extending
- Icon → `assets/engine/icons.js` (`{vb, body}`; `layers` lets `hero` build it piece by piece).
- Palette → `assets/engine/palettes.js`.
- Scene → `SCENES` in `engine.js` with `{dur, build(s), anim(el, t, k, s)}`; animate via `S.textIn / S.itemsIn / S.popIn` so it works in all styles.
- Style → `STYLES` in `engine.js` (`fonts, speed, mood, bpm, iconMode, surface(i), textIn, itemsIn, popIn, transition`, optional `setup, sceneExtra(s,i), onScene, finish`) plus `.st-<name>` CSS. Fonts must exist in `FONTS` and be installed by `ad.sh`.
After engine changes run `ad.sh update` on existing projects and re-preview every style you touched.

## Gotchas
- Everything animates on the single paused timeline `tl` — no CSS animations, `setTimeout` or free tweens, or frame-by-frame rendering misses them.
- Scenes need `isolation:isolate` (already in CSS) or a previous scene's content bleeds through during transitions.
- `page.evaluate` must return plain values (renderer handles this); use the pre-installed Playwright, never `playwright install`.
- Never animate Arabic per letter; the engine reveals per word or line. Emoji fonts are missing in headless Chrome — use SVG icons.
- Keep text out of the bottom ~250 px (Instagram caption area); scenes already do.
