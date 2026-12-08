# Module 47: production test report

These five shots were made from scratch and rendered in code. Each was then checked two ways:

1. **Renderer ground truth.** The renderer records the exact camera and object positions for every frame (`out/<name>.truth.json`, plus `window.META`).
2. **Blind analysis.** Module 47 (`nexad_reference.py reference`) analyses the finished MP4 with no access to that ground truth.

`verify.py` writes every number below to `out/verification.json`. All assets are original: the NEXAD bottle, the scenes and the type. No reference footage was used.

Every test was rendered with the same settings:

- 1920×1080, 30 fps, H.264 CRF 16.
- Three.js in headless Chromium with a software GL renderer (SwiftShader).
- True shutter motion blur: a 180° shutter made of N accumulated sub-frames, combined with Halton sub-pixel anti-aliasing.

To rebuild: `npm i` → `node render.mjs` → `python3 verify.py`. The MP4s are not committed; they are about 15 MB in total.

## 1. Camera: wide shot → push-in → orbit (`camera_orbit`, 10.5 s)

**Design.** A single analytic camera path, with no keyframe seams:

- The radius ramps from 15.5 to 4.3 and the height from 6.0 to 2.15, both with smootherstep.
- The orbit angle is the integral of a smooth velocity profile, so angular speed starts and stops at zero.
- Foreground columns create parallax, so the orbit reads as movement in depth.

**Ground truth:**

| Measure | Value |
|---|---|
| Radius | 15.5 → 4.3 |
| Orbit sweep | 291.6° |
| Peak camera speed | 5.26 u/s |
| Largest frame-to-frame speed change | 0.159 u/s (3% of peak) |
| Speed at the end | 0 |

**Module 47, blind:**

- 0 cuts.
- Camera segments: 0.70–6.83 s "dolly in / push in" [easeInOutCubic], and 9.00–9.70 s "push in".
- Validation OK.

**Limitation:** Module 47 recognised the push-in but did not label the orbit as an orbit. Its global image-motion model treats combined push and rotation around a subject as a dolly.

## 2. Transitions: 3 scenes, one continuous camera (`transitions`, 14 s)

**Design.** Three zones link in one take:

- **A:** the product on a pedestal.
- **B:** a sculpture gallery.
- **C:** the end card, behind a partition wall.

The camera path is C1-continuous Hermite keyframing. A→B is a lateral move behind foreground pillars, which act as a natural wipe. B→C pushes through a gold doorway ring. Every scene change is motivated by the camera move itself.

**Ground truth:**

| Measure | Value |
|---|---|
| Zone changes | A→B at 3.8 s, B→C at 9.2 s |
| Cuts in the camera path | 0 |
| Largest frame-to-frame speed change | 0.316 u/s (3.6% of the 8.79 u/s peak) |
| Largest turn-rate change | 0.756 °/s per frame (peak 13.4 °/s) |

**Module 47, blind:** 0 cuts, 0 transitions, a single scene. It read the whole piece as one continuous shot, which is the intended result: no scene change was perceived as a cut.

## 3. Typography: letter-by-letter, then morph (`typography`, 7 s)

**Design:**

- CREATE reveals letter by letter, with a 0.075 s stagger and easeOutBack.
- At 2.75 s it morphs into REACT. The letters R, E, A, C and T travel to their new positions. C lifts over the word so it never crosses another glyph, and the spare E fades.

**Ground truth:**

| Phase | Time |
|---|---|
| Reveal | 0.5–1.5 s |
| Hold CREATE | 1.27 s |
| Morph | 2.77–3.83 s |
| Hold REACT | 3.17 s |

The contact sheet was reviewed by eye: the word is readable in every frame.

**Module 47, blind:** first appearance at 0.533 s, reveal unit "character", 0 cuts.

**Limitations:**

- Module 47 measured a 0.667 s stagger against a true 0.075 s, because the reveal and the morph merged into one text track.
- It reported the lifted C as a separate track, T2.

## 4. Motion blur: fast → gradual stop (`blur`, 6 s)

**Design:**

- A wheel enters at 33 u/s and decelerates with easeOutQuint until it stops at 3.33 s.
- Each frame is accumulated from 24 sub-frames over a 180° shutter, so the blur is physically tied to the motion.
- Shadows are updated on every sub-frame.

**Measurement.** The pixel smear along the wheel's centre row was compared with the smear predicted from its speed, at 960×540, over 43 frames:

| Measure | Value |
|---|---|
| Correlation | 0.9875 |
| Median absolute error | 1.44 px |
| Maximum absolute error | 2.88 px |

Examples:

| Speed | Predicted smear | Measured smear |
|---|---|---|
| 9.16 u/s | 12.1 px | 10.0 px |
| 4.33 u/s | 5.7 px | 4.0 px |
| At rest | 0 | 0 |

**Module 47, blind:** detected an object event at 0.90–2.20 s, "translate right" [easeOutQuad].

**Limitation:** Module 47's global blur check reported "blur present without matching speed" (correlation −0.117). Its blur index is computed on the whole frame, so it cannot link the blur to a small moving object. The per-object measurement above is the reliable check.

## 5. Tracking: damped follow, no shake (`tracking`, 10 s)

**Design:**

- The subject (a drone) flies a path with deliberate high-frequency jitter (6.7, 9.9 and 13.3 Hz) and three gusts.
- The camera follows through critically damped springs, simulated at 1000 Hz:
  - the subject position is filtered at ω 2.6;
  - the camera position follows at ω 2.0;
  - the aim follows at ω 4.0, with a velocity lead.

**Ground truth:**

| Measure | Value |
|---|---|
| Subject in frame | every frame |
| High-frequency camera turn rate (RMS) | 0.239 °/s |
| Same for a rigid look-at camera | 9.265 °/s (38.8× more shake) |
| Peak camera jerk | 8.85 u/s³ |

**Module 47, blind:**

- 0 cuts.
- High-frequency image-motion residual of 0.0228, against a median image motion of 0.353.

**Limitation:** the damping lets the subject drift off-centre during sharp turns. Its median offset is 0.41 NDC and its maximum is 0.89 NDC (around 7 s). It never leaves the frame, but in that moment it sits near the left edge. A higher aim ω or a larger lead would keep it closer to centre, at the cost of some smoothness.

## Summary

| Test | Intent met (ground truth) | What Module 47 read blind |
|---|---|---|
| Camera | Wide → push → 292° orbit; continuous speed; ends at rest | Push-in found; orbit not labelled |
| Transitions | 3 zones, 0 cuts, continuous speed and turn rate | 1 continuous scene, 0 cuts |
| Typography | Readable reveal and morph | Character reveal found; stagger misread |
| Blur | Smear follows speed (median error 1.44 px) | Object event found; global blur metric unsuitable |
| Tracking | 38.8× less shake than a rigid follow; subject always in frame | 0 cuts, low high-frequency residual |
