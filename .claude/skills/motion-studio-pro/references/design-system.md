# Design system — layout, type, colour

## Canvas & safe areas
| format | size | text safe area |
|---|---|---|
| Reels / TikTok / Shorts 9:16 | 1080×1920 | x 120–888, y 288–1248; below y 840 keep x ≤ 780 (side buttons). Bottom ~470px = captions/UI. |
| Feed 4:5 | 1080×1350 | 80px margin all round |
| Square 1:1 | 1080×1080 | 80px margin |
| YouTube 16:9 | 1920×1080 | 96px margin (title-safe 5%) |

For 9:16 the template uses a text column `left:120px; width:660px` (centre x = 450). Align heroes on that centre so text and product share an axis. Decoration may live outside — mark it `data-layout-ignore data-layout-allow-overflow`.
Minimum rendered text: 28px (36px+ for anything people must read in motion).

## Arabic type pairings (bundled: scripts/font_library.py)
Seven pairings ship with the skill (OFL, licences included, every Arabic letter and digit checked): pick one when scaffolding, `python3 -I scripts/new_project.py <dest> --template <t> --fonts friendly|street|premium|heritage|corporate|playful` (default `modern` = Cairo), or later `python3 -I scripts/font_library.py apply <project> <pairing>`. Weights map onto one family "Brand": ≤550 body, 551–750 bold body, ≥751 display, so heroes at 800/900 take the display face and nothing is faux-bolded. Fonts outside the library: `scripts/get_fonts.py`.

| mood | display | body |
|---|---|---|
| modern / tech / delivery | Cairo 900 | Cairo 700/400 (bundled) |
| friendly / food / kids | Tajawal 800 | Tajawal 500 |
| bold ad / sale / street | Lalezar 400 | Cairo 700 |
| premium / luxury / perfume | El Messiri 700 or Reem Kufi 700 | IBM Plex Sans Arabic 400 |
| heritage / Ramadan | Aref Ruqaa 700 / Amiri 700 | Noto Naskh Arabic 500 |
| clean corporate | IBM Plex Sans Arabic 700 | IBM Plex Sans Arabic 400 |
| playful / hand | Marhey 700 / Changa 800 | Changa 400 |
`python3 -I scripts/get_fonts.py <project> "Lalezar:400" "Tajawal:500,800"` → fonts/*.ttf + fonts/fonts.css; link the css (`<link rel="stylesheet" href="fonts/fonts.css">`) and set `--font-display`/`--font-body`.

Type scale for 9:16 (px): hero 140–160 · headline 92–120 · sub 56–76 · body 40–48 · caption 32–38.
Keep `white-space:nowrap` on display lines and size them to fit 660px (Cairo 900 ≈ 0.6×size px per Arabic letter).

## Colour
- Build from the client's brand colour: `--accent` (on dark), `--accent-ink` (a darker variant for text on light), `--dark`, `--light`, `--ink`.
- Text contrast ≥ 3:1 for large text, 4.5:1 for body (`hyperframes check` reports it). White on saturated orange/red usually fails — darken the bg or use dark text.
- 60/30/10: 60% base (dark or light), 30% secondary, 10% accent. Alternate dark and light scenes to create rhythm (template: dark → cream → dark → accent → dark).
- Ready palettes:
  - Espresso: #1a0f0a / #f6ecdf / #d9893b
  - Midnight tech: #0b0f1a / #eef2ff / #5b8cff / #22d3ee
  - Fresh food: #fff7ed / #14532d / #f97316
  - Luxury: #0d0d0d / #f5efe6 / #c9a45c
  - Delivery red: #fff3f2 / #22151a / #e93946
  - Pharmacy/clinic: #f0fdfa / #134e4a / #14b8a6

## Brand assets
- Logo: transparent PNG/SVG in `assets/`. Never redraw or "improve" a client logo; animate it (scale/rotation/mask/shine).
- Product photos: cut out (transparent PNG) for hero shots; place on gradient + soft shadow (`box-shadow` or a blurred ellipse).
- App screenshots: put inside a phone frame (CSS rounded rect 54px radius, 14px bezel) and move the *phone*, not the screenshot.
- Emoji: Noto Color Emoji (copied by new_project.py). Avoid ZWJ sequences (👨‍👩‍👧, 🙅‍♂️) — they break in headless Chrome.
