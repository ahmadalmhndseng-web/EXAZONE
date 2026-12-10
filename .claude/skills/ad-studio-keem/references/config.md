# ad.config.js reference

```js
window.AD = {
  style: 'swoosh',            // swoosh kinetic luxury pop neon minimal gradient editorial blocks heritage
  lang: 'ar',                 // 'ar' (RTL, Arabic digits) | 'en'
  arabicDigits: true,         // set false to keep 0-9 in Arabic ads
  seed: 11,                   // changes confetti/sparkle placement
  bpm: 128, mood: 'energetic', // optional music override (mood: energetic | chill | luxury)
  fonts: { head: 'Alexandria', body: 'Almarai', weight: 800 }, // optional, overrides the style's fonts
  brand: {
    palette: 'ember',         // optional preset from palettes.js — any field below overrides it
    name: 'سموكي برجر',
    tagline: 'طعم ما يتنسى.',
    icon: 'burger',           // logo mark when there is no logo file (see icon list)
    logoImage: 'logo.png',    // optional, file inside the project folder (transparent PNG/SVG best)
    primary: '#E63B2E',       // main brand colour
    secondary: '#FFC233',     // accent used on top of primary (swoosh)
    light: '#FFF5E9',         // light background (swoosh)
    dark: '#1B1410',          // dark text
    gold: '#D4AF6A',          // luxury accent
    neon: '#22E4FF',          // neon second colour (primary is the glow)
    tertiary: '#7B61FF',      // gradient third colour
    highlight: '#FFE066',     // gradient accent text
    paper: '#F4EFE6',         // editorial paper colour
  },
  scenes: [ /* see below, played in order */ ],
};
```

Text fields support `*accent*` (whole words) and `\n` line breaks. Every scene also accepts `dur` (seconds, before the style's speed factor) and `surface` (override colour variables for that scene, e.g. `{ bg: '#000', ink: '#fff', accent: '#FFD23F' }`).

## Scene types

| type | fields | default dur | notes |
|---|---|---|---|
| `logo` | `title` (defaults to brand name) | 1.5 | ring draws, mark pops |
| `hook` | `small`, `big`, `bigSize` (px, default 220), `icons` (≤4 names floating around) | 2.0 | the scroll-stopper question |
| `hero` | `icon` or `image` (file in the project, e.g. `img/x.png`), `title`, `sub`, `badge` (e.g. "مجاناً"), `build` | 2.7 | `burger` builds layer by layer; icons pop + sparkle; images zoom in a rounded card with an optional badge |
| `pills` | `title`, `items` (3 short strings) | 2.1 | benefits / why us |
| `cards` | `title`, `currency`, `items: [{name, desc, price, old}]` (2–3) | 2.4 | `old` shows a struck-through price |
| `stamp` | `title`, `lines: [small, BIG, accent]` | 2.0 | offer; slams in with a hit sound |
| `counter` | `title`, `from`, `to`, `prefix`, `suffix`, `label` | 2.1 | proof numbers: clients, years, %, devices |
| `path` | `title`, `icon` (`scooter`, `car`, …), `notif`, `notifSub` | 2.4 | journey/delivery/booking → confirmation card |
| `testimonial` | `title`, `quote`, `name`, `rating` | 2.6 | customer quote card — only real quotes the client provides |
| `compare` | `title`, `before: {label, text, icon}`, `after: {label, text, icon}` | 2.8 | before/after, old way vs new, old price vs new |
| `tagline` | `text` (defaults to brand tagline) | 1.7 | logo + name + tagline |
| `cta` | `sub`, `rating`, `cta`, `button: {kind, text}`, `phone`, `note` | 3.6 | `kind`: whatsapp, call, book, shop, download, location |

Length guide: `big`/titles ≤ 4 words (≤ 2 lines); pill items ≤ 4 words; card names 1–2 words; stamp BIG line ≤ 8 characters fits best.

## Palettes (`brand.palette`)
ember, pizza, coffee, citrus, ocean, mint, care, rose, royal, navy, sport, volt, cyber, violet, aurora, sunset, candy, forest, mono, sand, ruby — see the ad-brand skill for what each suits.

## Fonts (`fonts.head` / `fonts.body`)
Cairo, Tajawal, Almarai, Alexandria, IBM Plex Sans Arabic, Readex Pro, Noto Kufi Arabic, Vazirmatn, El Messiri, Reem Kufi, Aref Ruqaa, Markazi Text, Amiri, Marhey, Lalezar, Changa, Poppins (Latin only), Playfair Display (Latin only).

## Icons
burger (layered), fries, cup, flame, scooter, pizza, coffee, donut, cake, tooth, dumbbell, house, bag, tshirt, perfume, heart, star, sparkle, gift, scissors, car, phone, leaf, calendar, pin, check, bolt, gamepad.

In `luxury` and `neon` icons render as single-colour silhouettes (gold / glowing), so detail inside an icon is lost — pick icons with a clear outline.

## Output
`ad.sh render` → `ad.mp4` (1080×1920, 30 fps, H.264 + AAC), plus `video_silent.mp4`, `music.wav`, `video_silent.cues.json` (sound cue times). Music mood/tempo come from the style unless `bpm`/`mood` are set. If `voice.mp3` (or `voice.wav`) is in the project, it is mixed in with the music ducked under it (`VOICE_DELAY` env, default 0.15 s).
