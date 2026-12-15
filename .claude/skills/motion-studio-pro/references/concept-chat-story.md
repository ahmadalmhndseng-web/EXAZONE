# Timing grid, layout and pitfalls

## Safe area (1080×1920, Reels/TikTok/Shorts UI)
- All text inside x 120–888, y 288–1248. Below y 840 keep x ≤ 780 (the right-side action buttons).
- The chat panel sits at left 96 / top 300, 704×950. Floating `.deco` icons live outside the safe area on purpose (marked `data-layout-allow-overflow`).
- Smallest rendered text 28px. Bubble text 40px, names 28px, pills 34px.

## Message timeline (template)
| t | who | beat |
|---|---|---|
| 0.0 | mama | question (visible on frame 0 — never open on an empty chat) |
| 1.5, 2.8, 3.8, 5.0, 6.2 | others | conflicting wishes, escalating |
| 8.0 | me | **share card** on the drop (`drop: 8.0`, `hit`) |
| 9.5–14.4 | everyone | each picks ✅, "وبخصم؟! 😳", the offer line |
| 15.6 | me | **order card** (`hit`), status flips at 16.3 (`click`, `ding`) |
| 17.4, 19.0 | sys | progress pills (`ding`) |
| 19.8, 20.4 | baba, mama | thanks; reaction ❤️ at 20.9 |
| 21.6–22.52 | — | fold to icon (`whoosh` 21.6), flip (`whoosh` 22.3, `hit` 22.2/22.75) |
| 22.6–23.1 | — | end card elements stagger in; CTA pulses 24.0/24.5/25.0 |

Gaps of ~1–1.3s between messages read comfortably; under 0.8s feels like spam. Headlines/end lines need ≥2s on screen.

## Row heights
`H = { msg:118, me:82, card:368, order:440, sys:64 }`, `GAP 18`, viewport 800. Layout is computed with these fixed heights (deterministic), and `#list` scrolls with a `y` tween so the newest row's bottom stays in view. If you change a card's content, measure it in a snapshot and update `H` — an under-sized height makes the next row overlap it.
The status-flip tweens address the order row by index (`#m13`). If you add/remove messages, update that index (it's the order message's position in `MSGS`).

## Animation rules that bit us
- Tween `x`/`y`/`scale`, never `left`/`top`/`margin*` (HyperFrames check rejects layout tweens).
- Don't put a CSS `transform` on an element GSAP also transforms; use `gsap.set(el, {xPercent:-50})` instead.
- `fromTo` tweens that fire later on an element already animated earlier need `immediateRender:false`, or they snap the element at t=0.
- Full-frame overlays start at `opacity:0` in CSS (check flags overlays that start visible).
- Avoid ZWJ emoji sequences (🙅‍♂️, 👨‍👩‍👧) — Noto renders them broken in headless Chrome; use the single-codepoint form.
- Numbers/Latin inside RTL (`×2`, `50%`) can flip; wrap with `direction:ltr; unicode-bidi:isolate`.
- One paused root timeline: `window.__timelines["main"] = tl; tl.seek(0);`.

## Adapting to another business
- Restaurant/cafe: same family-dinner story, order card = their menu items.
- Store/e-commerce: friends group planning a gift; order card = cart.
- Clinic/salon/gym: friends booking; replace order card with a booking card (date/time row, "✓ تم الحجز").
- Change `#endHead` punchline to fit ("الشلة اتّفقت / لأول مرة 😂").
