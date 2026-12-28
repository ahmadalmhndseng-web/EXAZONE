# SaaS Launch

A widescreen look for product launch films: 1920x1080, 30 fps. Black type on near-white, one solid blue, and a product window the camera flies through. Every surface is one flat colour. Bright, quick, exact.

Use it for launch films, feature announcements, website hero videos and app demos. Skip it for talking heads and vertical reels: every layout here is built for 16:9.

## Colour

| Token | Value | Job |
|---|---|---|
| `--sl-accent` | `#0866F5` | The one accent: key words, pressed buttons, finished steps, full-frame scenes |
| `--sl-deep` | `#0548B4` | The shadow side of accent blocks |
| `--sl-tint` | `#DCE9FF` | The pale scene, selected rows, quiet icon tiles |
| `--sl-ink` | `#101418` | Headlines, interface text, the dark scene |
| `--sl-canvas` / `--sl-paper` | `#F6F8FA` / `#FFFFFF` | The light scene, cards |
| `--sl-body` / `--sl-quiet` | `#3D4652` / `#66707D` | Supporting text, small labels |

The accent marks one idea per scene: the words that matter, the button being pressed, a step that is done. If two unrelated things carry it, take it off one.

To use your brand, set `CONFIG.colors` (`accent`, `deep`, `tint`, `ink`, `canvas`). Type, buttons, tiles and grounds all follow. Pick an accent dark enough for white text (4.5:1 is safe).

## Grounds

A scene stands on one flat colour. Movement comes from a second tone of the same colour, close enough that it never fights the type. `SL.ground(host, tl, at, end, kind)` draws it, and most scenes accept `ground` in their config.

| Kind | Looks like | Use for |
|---|---|---|
| `white` | Plain canvas | Headlines, quotes |
| `paper` | Canvas with fine dots, drifting | The product window, diagrams |
| `tint` | Pale blue, wide rings slowly opening | The opening problem, the prompt |
| `blue` | Solid accent, rings a shade darker | The name, big numbers, the closing logo |
| `ink` | Near-black, rings a shade lighter | The feature wall |

Light while you explain, solid when you claim something.

## Type

- **Inter Tight** 560 to 640 for headlines, tracking -0.045em, 88 to 224 px. One line, never more than about five words at a time.
- **Inter** 480 to 620 for interface and support text. Nothing the viewer must read goes under 32 px on screen: zoom the camera in instead of shrinking the words.
- An object can take the place of a word: `What if your [inbox] inbox`.
- Sentence case. No outlines, glow or drop shadow on type.

## Depth and surfaces

- Cards are plain white with a hairline ring and a soft neutral shadow. Radii run 14 (rows), 30 (window), 40 (tiles), full (bubbles, buttons).
- Icon tiles are solid blocks with a visible darker side, like a key on a keyboard.
- The product window starts tilted in 3D, close enough to crop, then swings flat. Tilt for the reveal, flat for reading.
- To point at something, fade the rest of the window back and move the camera. No arrows, circles or underlines.
- The cursor is oversized (128 px), solid, and always travels in a curve.

## Motion

| Name | Curve | Use |
|---|---|---|
| `SL.ease.glide` | `cubic-bezier(.16, 1, .3, 1)` | Things arriving: 0.4 to 0.7 s |
| `SL.ease.swing` | `cubic-bezier(.72, 0, .16, 1)` | Camera, cursor, scene changes: 0.4 to 1.1 s |
| `SL.ease.leave` | `cubic-bezier(.6, 0, .9, .3)` | Things leaving: 0.2 to 0.35 s |
| `SL.ease.spring` | One small overshoot | Buttons, icons, ticks, bubbles |

- Words arrive 0.12 s apart, rising out of a blur, and the line re-centres around each new word.
- Fast moves smear along their own path. `SL.move` works the blur out from the speed.
- Something always drifts. A held frame still pushes in 3 to 5 percent.
- Each cut has a reason: a bubble floods into the next scene (`SL.flood`), a click fires the wipe (`SL.chevrons`), the camera flies through the last step (`SL.push`), or both scenes travel together (`SL.whip`). Use each no more than two or three times in a film.

## Pacing

Thirty seconds, eleven scenes, 1.5 to 4 seconds each. Problem, question, name, product, one click, one prompt, what happens then, everything else, numbers, customers, ask. The product is on screen before second 8.

Cut on beats. At 122 BPM a beat is 0.492 s, so scene starts move in steps of that. Leave the last three seconds almost still.

## Sound

- One instrumental with a drop. The product name lands on the drop.
- Start a whoosh early so its loudest moment meets the fastest part of the move, not the start of it.
- Clicks and pops are for things the viewer can see being clicked or popping. Keep them under the music.
- A riser goes into the name and into the closing logo. Nowhere else.
- Let the track end by itself. Don't fade it.

## Don't

- Use gradients, glows, glass or neon. If a surface needs interest, move a second flat tone across it.
- Add a second accent colour. Green for "done" and amber for "open" stay inside the product window.
- Show a full window at rest and expect people to read it.
- Run two camera moves at once.
- Keep the made-up names, quotes and numbers. "Marlo" and its customers do not exist.

## Files

- `theme.css`: tokens and every surface.
- `sl-kit.js`: grounds, camera, cursor, product window, cuts and the scenes, as `SL.messages`, `SL.headline`, `SL.reveal`, `SL.hero`, `SL.spotlight`, `SL.prompt`, `SL.workflow`, `SL.bento`, `SL.stats`, `SL.compare`, `SL.proof` and `SL.cta`. Each takes `(stage, tl, at, config, end)`.
- `preview.html`: a 13 second tour.
- One scene at a time: `animations/components/saas-launch/`. The whole film: `starters/saas-launch-16x9/`.
