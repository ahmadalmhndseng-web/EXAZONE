# Production Translation - original adaptation

> REFERENCE TECHNIQUE = general principles below. ORIGINAL EXECUTION = everything you design in section 5. Nothing in section 5 may reproduce the reference's identity or shots.

## 1. New project brief

15 s vertical launch spot for a fictional reusable water bottle 'Nava'. Calm-premium tone, Arabic + English supers, end card with CTA.

## 2. Reference techniques selected (from Motion DNA)

- **CAM-1 Camera Language** - 4 measured camera moves, median 0.48 s; most frequent: whip pan; camera is moving 28% of the running time  
  Implementation: Re-use the move types and durations, not the framing: animate a virtual camera (AE 3D camera / Three.js / GSAP on a wrapper) with the measured duration and easing.  
  Confidence high; limits: 2-D measurement; pan vs truck and zoom vs dolly rely on parallax evidence only
- **CAM-2 Camera Language** - 2 shot(s) are locked-off; motion there comes from elements  
  Implementation: Alternate locked-off product beats with moving-camera beats  
  Confidence high; limits: -
- **MOT-1 Motion Language** - 3 element moves: scale up, translate right, translate up; 2 with overshoot (settle-back)  
  Implementation: Entrances: translate/scale with ease-out (overshoot where measured), then hold.  
  Confidence medium; limits: only elements in locked-off stretches are measured; overlapping camera motion hides starts
- **EAS-1 Easing Language** - Easing families measured: Ease In Out x2, Ease Out x2, Ease In x1, Back x1, Damped Spring x1, Linear x1  
  Implementation: CSS `cubic-bezier(0.33, 0.44, 0.48, 0.98)`; GSAP CustomEase; AE graph editor influence set from the Bezier handles  
  Confidence medium; limits: fits are to sampled 2-D measurements, not the original keyframes
- **TRN-1 Transition Language** - 4 cut(s); 1 other transition(s): whip pan transition x1  
  Implementation: See section L recipes for each transition type found  
  Confidence high; limits: morphs and complex 3-D transitions are only labelled 'complex' - inspect frames
- **TYP-1 Typography Language** - Reveal units: whole element (all glyphs at once) x1; median hold 1.27 s  
  Implementation: Split text by the measured unit; stagger at the measured interval; ease-out entries; use ORIGINAL typefaces and copy  
  Confidence medium; limits: fonts are never identified; verify every text track visually
- **BLR-1 Blur Language** - S2: blur rises with speed - consistent with shutter-based (optical or rendered) motion blur; S3: blur rises with speed - consistent with shutter-based (optical or rendered) motion blur; S4: blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion; S5: blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion  
  Implementation: Use renderer motion blur (shutter-based) rather than a fixed directional blur when blur tracked speed; add directional blur only on fast frames  
  Confidence medium; limits: shutter angle is NOT estimated from appearance
- **TIM-1 Timing and Rhythm** - ASL 1.6 s (median 1.5 s), 37.5 shots/min  
  Implementation: Match the shot-length distribution in the new edit's timing grid  
  Confidence high; limits: -
- **SND-1 Sound Synchronization** - cuts on beat 4/4 (chance ~0.61); 0 visual events near 1 impacts  
  Implementation: Place cuts / element landings on the beat grid; put impacts on landings and whooshes across fast moves  
  Confidence medium; limits: association by timing only - causality is not proven
- **EDT-1 Editing Rhythm** - shots lengthen toward the end (decelerating); durations 1.5, 1.5, 1.5, 1.5, 2.0 s  
  Implementation: Reproduce the curve of shot lengths, not the shots  
  Confidence medium; limits: short pieces give weak trends

## 3. Excluded (must not transfer)

- [ ] Logos, brand names, product designs, mascots/characters
- [ ] Distinctive artwork, illustrations, 3-D assets, textures
- [ ] Exact scene layouts, framings and shot order of the reference
- [ ] Copy / taglines / on-screen text content and the reference's typefaces
- [ ] Colour palette used as identity; music and sound design
- [ ] Reference-specific items listed in the DNA: VISUAL REVIEW REQUIRED - list the reference's identity elements here

## 4. Timing grid for the new piece

Beat grid 120.07 BPM (0.500 s). Candidate cut / landing points (every 2 beats):

0.00, 1.00, 2.00, 3.00, 4.00, 5.00, 6.00, 7.00, 8.00, 8.99, 9.99, 10.99, 11.99, 12.99, 13.99, 14.99

Reference median shot length 1.5 s -> about 10 shots in 15 s.

Easing tokens (measured on the reference, reusable as technique):

```css
--ease-easeInOutCubic: cubic-bezier(0.591, 0.011, 0.414, 0.994);  /* camera horizontal; GSAP power2.inOut */
--ease-easeInCubic: cubic-bezier(0.3, -0.019, 0.572, -0.04);  /* camera horizontal; GSAP power2.in */
--ease-easeOutCubic: cubic-bezier(0.467, 0.999, 0.525, 1.015);  /* camera horizontal; GSAP power2.out */
--ease-easeOutBack: cubic-bezier(0.368, 1.558, 0.642, 1.05);  /* element translate right; GSAP back.out(1.7) */
--ease-dampedSpring: cubic-bezier(0.147, 0.746, 0.443, 2.127);  /* element scale up; GSAP None */
--ease-easeInOutSine: cubic-bezier(0.527, 0.215, 0.529, 0.957);  /* element translate up; GSAP sine.inOut */
```

## 5. ORIGINAL EXECUTION - new concept and storyboard (to design)

Concept (one paragraph, about the NEW product/message): _to write_

Composition: _different framings from the reference_ | Typography: _original typeface and treatment_ | Camera: _new choreography using the selected move types_ | Transitions: _new motivated transitions_



## 6. Technical implementation plan

- Tool: (After Effects / Remotion / GSAP+Playwright / Blender)
- Build order: layout -> camera rig -> element animation -> transitions -> type -> blur -> sound
- Apply easing tokens from section 4; keep measured durations as starting values, then tune
- Review against the exclusion checklist before delivery

