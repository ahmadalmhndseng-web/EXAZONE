# Motion language — what makes it look "big studio"

Global studios (Buck, ManvsMachine, Apple, Nike/Wieden-style spots) don't use more effects than everyone else. They use *fewer*, executed with discipline. These are the rules that separate a pro ad from a template.

## 1. One idea, one motif
- Pick ONE visual motif for the whole spot (a shape, a colour band, the product silhouette, a word) and make every transition come out of it. In the template the caramel colour band shows up in the panel wipe, the marquee, the offer bg and the CTA.
- Every scene has **one hero move**. Supporting elements move less, later, smaller. If two things fight for attention, delay one by 0.15–0.3s.

## 2. Easing is the brand's voice
- Never `linear` on anything that starts or stops (only continuous drifts, marquees, rotating rays).
- Arrivals: `expo.out` / `power4.out` — fast in, long soft settle. Exits: `expo.in` / `power3.in` — slow start, quick out. A→B moves and camera: `power3.inOut` / `expo.inOut`.
- Overshoot (`back.out(1.6–2.2)`) only for UI pops, stickers, logos, prices. Elastic only once per ad.
- Name the eases in `MK.ease` and reuse them. Mixed random eases look amateur.

## 3. Timing table (60fps, social)
| thing | duration |
|---|---|
| text word in (stagger) | 0.5–0.8s, stagger 0.06–0.1s |
| headline slam | 0.25–0.35s, then shake/hit |
| UI pop / sticker | 0.3–0.45s |
| full-frame transition | 0.4–0.8s |
| camera push across a scene | the whole scene (continuous) |
| hold for reading | ≥ 0.3s per word of Arabic copy, min 1.2s per line |
| end card hold | ≥ 2.5s with CTA visible |

## 4. Rhythm
- Cut and hit on the beat grid (120 BPM → beat 0.5s, bar 2s). Big moments (product reveal, price, logo) land on bar lines; small pops on beats.
- The drop (drums entering) is the product reveal. Put a riser *before* it and a boom *on* it.
- Vary density: busy → calm → busy. A held, slow moment before the offer makes the offer hit harder.

## 5. Depth & life
- Three layers: background (slow: drift, rays, grain), midground (product/cards), foreground (text, bursts). Move them at different speeds (`MK.parallax`).
- Nothing should be perfectly still for > 1.5s: add `MK.drift` (1.00→1.05 scale over the scene) or `MK.float` on props.
- Finish with texture: subtle grain (opacity 0.05–0.08), vignette. It kills the flat "web page" look.
- Motion blur on fast moves: `filter: blur()` peaking mid-move (whip, zoom-through already do this).

## 6. Typography in motion (Arabic)
- Arabic is split by **words only** (letters join). Mask reveals (`style:"mask"`) and rise-with-blur are the premium defaults; `slam` for the hook; `pop` for short offer lines.
- One display weight (900) + one body weight (700/400). Two type sizes per frame max.
- Short lines: 1–4 words per line. If copy needs more, it needs another beat.
- Numbers/Latin in RTL: wrap with `direction:ltr; unicode-bidi:isolate`.

## 7. Transitions — choose by meaning
| transition | use when |
|---|---|
| hard cut on beat | energy, lists, fast hooks |
| panel/colour wipe | brand moment, entering the "world" of the product |
| whip pan | same-topic continuation, speed |
| zoom-through | going *deeper* (into detail, offer) |
| iris/circle | arrive at the logo/hero, a "reveal" |
| push (shared axis) | next step in a sequence (steps 1→2→3) |
| match cut (same shape) | most premium; plan the shapes |
Use at most 4–5 different transition types per ad; repeat one as the signature.

## 8. The hook (first 1.5 seconds)
- Frame 0 is the thumbnail: it must already show the hook text/image (HyperFrames check flags an empty first frame).
- Hook formulas: question that hurts ("صباحك بدون قهوة؟"), bold claim, number ("٣ أسباب…"), contrast (before/after), pattern interrupt (a slam + shake).

## 9. Restraint checklist
- ≤ 1 elastic, ≤ 2 shakes, ≤ 3 flashes per 20s.
- No effect without a sound, no sound without an effect (sync SFX in events.js).
- If you can remove an element and the scene still reads, remove it.
