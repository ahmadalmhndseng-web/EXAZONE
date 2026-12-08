# Transition Forensics (47.5)

## Detection
- **Hard cut**: isolated peak of `dhist + 2*dpix` (colour histogram + coarse pixel difference). 1-2 frame blended cuts (encoder/frame-blend) are merged and reported with `blended_cut_frame`.
- **Flash frame**: 1-3 frames far brighter than both neighbours.
- **Gradual** (window test over [i-k, i+k], k in {3, 6, 12, 20}): middle frame M vs endpoints A, B.
  - dissolve: R = |M - (A+B)/2| / E < 0.15
  - wipe / mask reveal: > 90 % of changed pixels match A or B and the mask is spatially coherent (direction + shape reported)
  - changed area must be >= 25 % of frame; black/white endpoints -> fade / dip
- **Motion-masked cut**: a cut inside fast camera motion. `--refine` (uses motion.json) classifies it as whip-pan transition, zoom transition, push/slide, or morph/complex, and drops in-shot camera moves falsely flagged as transitions.
- **Match-cut candidate**: shape/position continuity across a cut (`possible_match_cut`); **motion-direction continuity** across cuts is reported after refine.

## Recipes (what `build_report.py` section L emits)
| Type | Recipe |
|---|---|
| hard cut on beat | cut on the downbeat; outgoing motion still moving (cut "in motion") |
| whip pan | outgoing: accelerate pan to >= 3 W/s over 4-6 frames with directional blur; hidden cut at peak; incoming decelerates in same direction |
| zoom transition | scale outgoing 1 -> 3-4x with radial blur, cut at peak, incoming 0.3 -> 1x, ease out |
| cross dissolve | linear opacity over measured frames; avoid on high-contrast moving shots |
| fade / dip | to black/white with easeInOutSine; hold 2-6 frames at extreme for weight |
| mask reveal / wipe | animated matte in measured direction; feather edge 2-4 % of W |
| push / slide | incoming layer translates in while outgoing exits, same easing |

## Limitations
Morphs, 3-D transitions, light leaks and particle transitions are labelled *complex* - inspect the frames. Transition durations are measured in frames; the easing of a dissolve is estimated from the blend ratio only when the window is long enough (>= 8 frames).
