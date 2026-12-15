# HyperFrames registry — 448 ready blocks (use when the kit has no equivalent)

`npx --yes hyperframes@0.10.46 catalog <words> --json` searches; `npx --yes hyperframes@0.10.46 add <name> --json` installs into `compositions/components/`. The reply gives a mount snippet (`<div data-composition-src=…>`) or "paste the markup" instructions.

## Offline caveat (important here)
Registry files load GSAP from `cdn.jsdelivr.net`, which may be blocked in this sandbox. After `add`, replace that `<script src="https://cdn.jsdelivr.net/npm/gsap@…">` with the local copy (`vendor/gsap.min.js`, path relative to the project root because the runtime mounts templates into the root document), then run `check` and look at a snapshot of the block before trusting it. Most registry blocks default to Latin fonts (Inter) and 1920×1080; set `--font-display`/`--font-body` and test Arabic text — never use their `split:"char"` with Arabic.

## Worth knowing for ads (9:16-friendly or format-free)
- Phone/UI: `message-thread-reveal`, `notification-cascade`, `share-sheet-carousel`, `parallax-device-dive`, `screen-flow-carousel`, `ui-focus-zoom`, `press-ripple`, `sheet-spring-up`, `browser-device-stage`, `typing-indicator`, `native-notification-pop`
- Social overlays: `instagram-follow`, `tiktok-follow`, `social-proof-card`, `star-rating-fill`
- Numbers/data: `number-wheel`, `slot-machine-roll`, `conic-progress-ring`, `animated-bar-chart`, `data-chart`
- Transitions: `whip-pan-cut`, `iris-reveal`, `match-cut`, `halftone-dissolve`, `grid-pixelate-wipe`, `torn-paper-rip`, `ink-bleed-reveal`, `curtain-reveal`, `parallax-zoom`, `cut-the-curve`, showcases `transitions-*`
- Titles/brand: `logo-brand-close`, `headline-slam`, `titlecard-lockup`, `wordmark-tiles`, `marker-highlight`, `strikethrough-replace`, `texture-mask-text`
- Texture/camera: `grain-overlay`, `camera-shake`, `push-in`, `pull-back-reveal`, `pan-stations`, `light-leak` (shader), `organic-light-leak-overlay`
- Shader transitions (`whip-pan`, `cinematic-zoom`, `light-leak`, `glitch`…) need WebGL/WebGPU; they render slowly on software GL — test one before committing to them.
