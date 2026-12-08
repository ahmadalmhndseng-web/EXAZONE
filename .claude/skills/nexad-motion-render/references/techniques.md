# Production techniques (proven in the NEXAD production tests)

Each technique below names the example shot in `shots/examples.js` that implements it, the parameters that worked, and the measured result. Copy the technique, not the scene.

## 1. Wide shot → push-in → orbit (`camera_orbit`)

**Use an analytic path, not keyframes.** The camera position is computed from three formulas, so there are no seams between keys:

- radius r(t) and height h(t), each ramped with smootherstep (`ramp(t, a, b)`);
- an orbit angle θ(t), defined as the **integral of a velocity profile**:
  `vel(t) = ramp(t, 2.4, 4.8) * (1 - ramp(t, 8, 10))`. Integrate it numerically at dt = 1/2000, then normalise to the sweep you want.

This means angular speed starts at zero and ends at zero, so there is no visible "start" or "stop". Overlap the start of the orbit with the end of the push-in (2.4 s against 0.4–5.4 s), so the two read as one gesture.

Add foreground elements, such as columns on a ring, offset half a step from the camera path. Without parallax an orbit looks like the product spinning.

**Look-at.** Aim at the product centre plus a small height offset. Never aim at the floor.

**Measured:** sweep of 291.6°; the largest frame-to-frame speed change was 3% of peak; the camera ended at rest.

## 2. Moving between scenes without cuts (`transitions`)

- Keep every scene in **one world** and move a single camera between them.
- Use `keyed()` (cardinal Hermite, C1-continuous in time) for both the position and the look-at keys. Use the **same key times** for both lists.
- **Motivate each change** with something physical:
  - A lateral move behind foreground pillars, which act as a natural wipe.
  - A push through a doorway or ring set in a partition wall.
- **Hide the next scene** until the motivated moment, with a partition wall or occluder. Otherwise the viewer sees zone C from the very first frame.
- **Key spacing.** Allow at least 2.4 s per segment, and repeat the last key's values for the final hold so the camera settles.
- **Measured:**
  - Speed change per frame was at most 3.6% of peak.
  - Turn-rate change was at most 0.76 °/s per frame.
  - A blind analysis found 0 cuts and read the whole piece as 1 continuous shot.

## 3. Kinetic type: per-letter reveal, then morph into another word (`typography`)

- **Render the text in a 2D canvas overlay** (`overlay(g, t, W, H)`). It is drawn into every motion-blur sub-frame, so fast letters blur correctly. Measure glyph advances with `measureText`.
- **Reveal:**
  - per-letter stagger of 0.075 s;
  - a duration of 0.6 s per letter;
  - y offset and opacity driven by `easeOutBack(1.6)`.
- **Morph:**
  - **Map letters** from the old word to the new one, matching shared letters (CREATE → REACT keeps R, E, A, C, T).
  - **Fade spare letters** in place.
  - **Avoid crossing.** A letter that travels across others must leave the baseline first (lift it by about 1.0 × the font size) and move along x a little later, about 0.18 s. Start the other letters about 0.2 s after it, with a 0.05 s stagger.
- **Readability rule:** hold each word for at least 1.2 s, keep the morph to about 1 s or less, and never let two glyphs overlap. Check this on a contact sheet frame by frame.

## 4. Motion blur that matches the motion (`blur`)

- **The engine always applies true shutter blur.** Each frame averages N sub-frames spread over the shutter (centred; 0.5 = 180°). The length of the blur is therefore physically tied to the speed, both linear and rotational.
- **Sub-frames (`samples`):**
  - 8 for normal motion;
  - 24–32 when an object crosses more than about 10 px per sub-frame. With too few, the blur turns into a row of separate copies ("strobing").
- **Shadows.** Set `subframeShadows: true` when shadow casters move fast, so the shadow blurs as well.
- **Gradual stop.** Use easeOutQuint on position, and derive rotation from distance (`rot = -x / R`) so the wheel rolls without slipping.
- **Measured:**
  - The pixel smear predicted from speed and the smear measured in the video correlated at 0.9875.
  - The median error was 1.44 px at 960×540.
  - At rest the blur is 0 px.

## 5. Damped camera tracking without shake (`tracking`)

Pre-simulate the follow at 1000 Hz with **critically damped springs**. The spring step is `a = ω²(target − x) − 2ωv`. Run three of them:

1. **Low-pass the subject** (ω 2.6). The camera follows the path, not the jitter.
2. **Camera position** (ω 2.0). It sits behind and to one side of the subject's heading; the heading itself is smoothed.
3. **Aim** (ω 4.0). Aim at the filtered subject plus a velocity lead of 0.25 s.

Then interpolate the pre-simulated arrays at render time. This keeps every sub-frame deterministic.

**Measured:**

- The high-frequency RMS of the camera turn rate was 0.24 °/s, against 9.27 °/s for a rigid look-at: 38.8× less shake.
- The subject stayed in frame in every frame.

**Trade-off:** in sharp turns the subject drifted to 0.89 NDC from centre. For tighter framing, raise the aim ω (5–6) or the lead (0.35 s).

## Verifying any shot

1. Run `python3 check.py out/<shot>.truth.json`. It reports camera speed and turn-rate continuity, jerk and end speed, and flags jumps above 15% of peak.
2. Optionally add `--module47 <path>/nexad_reference.py` for a blind analysis of the MP4 (cuts, transitions, camera segments).
3. Open frames or a contact sheet and **look**. Readability and framing need eyes, and the metrics do not replace that.

**Known limits of the blind analysis.** It cannot always:

- name an orbit (it may call it a dolly);
- separate a reveal from a morph in one text track;
- link blur to a small moving object, because its blur check uses the whole frame.

Report those limits; do not hide them.
