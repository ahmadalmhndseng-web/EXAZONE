# Motion Blur Analysis (47.6)

## Measured per frame
- **Blur index**: drop of high-frequency energy relative to the scene's sharpest frames.
- **Anisotropy** (x vs y gradient energy) -> horizontal / vertical / isotropic blur direction.
- **Radial** score: blur increasing with distance from centre -> zoom blur.

## Interpretation (estimated)
| Evidence | Reading |
|---|---|
| blur index rises with measured speed, direction matches motion | shutter-type motion blur (camera or render) |
| blur present without matching speed | stylistic / applied blur (directional blur, defocus, glow) |
| radial blur at a scale peak | zoom-transition blur |
| blur only in a region | object motion blur or depth of field - VISUAL REVIEW |
| no blur at high speed | 0 deg shutter / no motion blur render setting, or strobing |

## Not claimed
Exact shutter angle, shutter speed, or render sample count. The ratio of blur length to per-frame displacement gives a rough *relative* exposure only when the edge blur length can be measured cleanly; it is reported as a range, never as "180 degrees".

## Recreating
AE: layer motion blur, shutter angle chosen by eye (start 180, raise for heavier smears) - state it as a creative choice. Remotion/GSAP: `@remotion/motion-blur` CameraMotionBlur / frame sub-sampling; CSS: directional blur via SVG feGaussianBlur stdDeviation on one axis during peak velocity only.
