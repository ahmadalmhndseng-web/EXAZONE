# Reference Video Analysis - A_product_commercial.mp4
_NEXAD Motion Intelligence 47 (v47.1.0) - generated 2026-12-08 01:36 UTC - focus: all_

> Technique study only. Identity elements of the reference (logo, product design, artwork, copy, palette as identity, music, exact layouts) are excluded from every recipe and adaptation.

## A. Video Technical Profile
| Field | Value |
|---|---|
| File | A_product_commercial.mp4 |
| SHA-256 | 0d1e9fc6910b946e... |
| Container | mov,mp4,m4a,3gp,3g2,mj2 |
| Duration | 00:00:08.000 (8.0 s) |
| Resolution | 720x1280 (9:16, vertical) |
| FPS | 30.0 avg / 30.0 nominal - constant (CFR) |
| Frames | 240 |
| Video codec | h264 High yuv420p |
| Audio | aac 44100 Hz 1 ch (start 0.0 s) |
| Integrity | full decode - ok: True |

## B. Scene-by-Scene Breakdown
| # | Start | End | Dur (s) | Frames | Key | Visual weight |
|---|---|---|---|---|---|---|
| 1 | 00:00:00.000 | 00:00:01.467 | 1.5 | 0-44 | mid-key | centre |
| 2 | 00:00:01.500 | 00:00:02.967 | 1.5 | 45-89 | mid-key | centre |
| 3 | 00:00:03.000 | 00:00:04.467 | 1.5 | 90-134 | high-key | centre |
| 4 | 00:00:04.500 | 00:00:05.967 | 1.5 | 135-179 | mid-key | centre |
| 5 | 00:00:06.000 | 00:00:07.967 | 2.0 | 180-239 | high-key | centre |

Editing rhythm: {'scene_count': 5, 'average_shot_length_s': 1.6, 'median_shot_length_s': 1.5, 'shortest_s': 1.5, 'longest_s': 2.0, 'cuts_per_minute': 37.5, 'evidence': 'measured'}

> **VISUAL REVIEW REQUIRED** - fill from the contact sheets / frames; do not guess. Add one line per scene: subject, action, story role.

## C. Camera Movement Timeline
| Start | End | Movement (estimated) | Peak speed (measured) | Parallax idx | Reliable |
|---|---|---|---|---|---|
| 00:00:01.600 | 00:00:02.533 | pan right (or flat 2-D layer move) | {'horizontal_w_per_s': 1.583, 'vertical_h_per_s': 0.0, 'zoom_per_s': 0.001, 'roll_deg_per_s': 0.07} | 0.002 | 1.0 |
| 00:00:02.733 | 00:00:02.967 | whip pan + pan right (or flat 2-D layer move) | {'horizontal_w_per_s': 10.131, 'vertical_h_per_s': 0.007, 'zoom_per_s': 0.016, 'roll_deg_per_s': 2.31} | 0.017 | 1.0 |
| 00:00:03.033 | 00:00:03.333 | whip pan + pan right (or flat 2-D layer move) | {'horizontal_w_per_s': 10.172, 'vertical_h_per_s': 0.013, 'zoom_per_s': 0.032, 'roll_deg_per_s': 7.41} | 0.017 | 0.9 |
| 00:00:04.533 | 00:00:05.133 | push in / zoom in (no measurable parallax: optical/digital zoom or flat-layer scale) | {'horizontal_w_per_s': 0.012, 'vertical_h_per_s': 0.004, 'zoom_per_s': 1.32, 'roll_deg_per_s': 0.06} | 0.022 | 1.0 |
| 0.0 | 1.4667 | static / locked-off | - | - | - |
| 6.0 | 7.9667 | static / locked-off | - | - | - |

Units: tx_w_per_s: frame widths per second of CONTENT motion (camera moves opposite); zoom_per_s: log scale change per second (+ = content grows = push in); roll_deg_per_s: degrees per second, + = clockwise in image coords; parallax_index: median residual after similarity fit / median motion (0 = flat); blur_index: 0 sharp .. 1 fully smeared relative to the scene's sharpest frames

## D. Object Movement Analysis
| Start | End | Motion | From | To | Size ratio | Mode |
|---|---|---|---|---|---|---|
| 00:00:00.133 | 00:00:00.667 | translate right | {'x': -0.091, 'y': 0.548} | {'x': 0.503, 'y': 0.545} | 1.0 | appears (before-plate) |
| 00:00:03.400 | 00:00:03.733 | scale up | {'x': 0.498, 'y': 0.504} | {'x': 0.495, 'y': 0.5} | 1.449 | moves (both plates) |
| 00:00:06.267 | 00:00:06.933 | translate up | {'x': 0.497, 'y': 0.79} | {'x': 0.497, 'y': 0.471} | 1.08 | moves (both plates) |

## E. Motion Curve Estimates
Measured: displacement/size/contrast samples. Estimated: family and Bezier (fit to samples).

| At | Source | Family | RMSE | Bezier fit | Bezier RMSE | Overshoot | Peak vel. at | Conf. |
|---|---|---|---|---|---|---|---|---|
| 00:00:01.600 | camera | easeInOutCubic | 0.0181 | cubic-bezier(0.591, 0.011, 0.414, 0.994) | 0.0016 | 0.0 | 0.517 | high |
| 00:00:02.733 | camera | easeInCubic | 0.0283 | cubic-bezier(0.3, -0.019, 0.572, -0.04) | 0.0029 | 0.0 | 1.0 | medium |
| 00:00:03.033 | camera | easeOutCubic | 0.0356 | cubic-bezier(0.467, 0.999, 0.525, 1.015) | 0.0076 | 0.0 | 0.2 | medium |
| 00:00:04.533 | camera | easeOutCubic | 0.0313 | cubic-bezier(0.16, 0.544, 0.274, 0.962) | 0.0012 | 0.0 | 0.0 | medium |
| 00:00:00.133 | object | easeOutBack | 0.0169 | cubic-bezier(0.368, 1.558, 0.642, 1.05) | 0.003 | 0.1172 | 0.0 | high |
| 00:00:03.400 | object | dampedSpring | 0.1946 | cubic-bezier(0.147, 0.746, 0.443, 2.127) | 0.0343 | 0.3998 | 0.1 | low |
| 00:00:06.267 | object | easeInOutSine | 0.0296 | cubic-bezier(0.527, 0.215, 0.529, 0.957) | 0.0141 | 0.0 | 0.45 | medium |
| 00:00:04.533 | type | linear | 0.0787 | cubic-bezier(0.299, 0.343, 0.329, 0.592) | 0.0003 | 0.0 | 0.0 | low |

## F. Transition Analysis
| Start | End | Type | Frames | Direction / note | Conf. |
|---|---|---|---|---|---|
| 00:00:02.800 | 00:00:03.233 | whip pan transition | 14 | camera whips right (content moves opposite) | 0.7 |
| 00:00:01.500 | 00:00:01.500 | hard cut | 2 |  | 1.0 |
| 00:00:03.000 | 00:00:03.000 | hard cut (motion-masked) | 2 |  | 1.0 |
| 00:00:04.500 | 00:00:04.500 | hard cut | 2 |  | 1.0 |
| 00:00:06.000 | 00:00:06.000 | hard cut | 2 |  | 1.0 |

## G. Motion Blur Analysis
| Scene | Speed-blur corr. | Blurred frames | Peak | Direction | Interpretation (estimate) |
|---|---|---|---|---|---|
| 1 | 0.345 | 0 | 0.052 | None | little or no motion blur measured |
| 2 | 0.708 | 22 | 0.834 | horizontal | blur rises with speed - consistent with shutter-based (optical or rendered) motion blur |
| 3 | 0.885 | 8 | 0.832 | horizontal | blur rises with speed - consistent with shutter-based (optical or rendered) motion blur |
| 4 | 0.181 | 1 | 0.443 | isotropic (defocus or omni-directional) | blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion |
| 5 | -0.078 | 1 | 0.441 | isotropic (defocus or omni-directional) | blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion |

Shutter angle is not inferred from appearance.

## H. Typography Analysis
| ID | First | Full | Exit | Last | Reveal | Stagger s | Entry | Exit | Tracking | Align | Weight | Hold s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 00:00:04.533 | 00:00:04.700 | - | 00:00:05.967 | whole element (all glyphs at once) | - | drops into place, slides left | cut off with the scene | - | left | bold | 1.267 |

Line groups: []

OCR available: False. Fonts are not identified.
> **VISUAL REVIEW REQUIRED** - fill from the contact sheets / frames; do not guess. Confirm each text track is real text; note text role (headline/CTA/legal).

## I. Composition Analysis
| Scene | Weight centroid | Neg. space | Symmetry | Contrast | Palette (reference-only) |
|---|---|---|---|---|---|
| 1 | {'x': 0.498, 'y': 0.523} | 0.0 | 0.136 | 0.24 | #eb5f4e #d64d2a #f6f5f5 #2c4663 |
| 2 | {'x': 0.477, 'y': 0.501} | 0.0 | 0.127 | 0.298 | #2a1e53 #f0f1f4 #5cd2f4 #f4599e |
| 3 | {'x': 0.483, 'y': 0.488} | 0.016 | 0.065 | 0.243 | #e7eef3 #cdd3d1 #279fde #f3c030 |
| 4 | {'x': 0.476, 'y': 0.479} | 0.031 | 0.054 | 0.293 | #414045 #26262c #7cb66b #f3f4f3 |
| 5 | {'x': 0.515, 'y': 0.522} | 0.0 | 0.01 | 0.228 | #f9ab42 #eb9229 #6e2531 #f6f4f0 |

> **VISUAL REVIEW REQUIRED** - fill from the contact sheets / frames; do not guess. Foreground/midground/background, lighting direction, hierarchy, how composition serves the story.

## J. Audio Synchronization
Tempo: 120.07 | onsets 34 | impacts [3.2972] | whooshes [(2.8212, 3.216)] | silences [] | speech-like [] | loudness {'integrated_lufs': -19.0, 'loudness_range_lu': 1.1, 'true_peak_dbfs': -0.8, 'evidence': 'measured (FFmpeg ebur128)'}

Sync summary: {'tolerance_on_ms': 38.3, 'tolerance_near_ms': 71.7, 'cuts_on_beat': '4/4', 'chance_expectation': 0.61, 'note': 'compare the count with the chance expectation; a count well above it suggests deliberate beat cutting', 'impacts_with_visual_event': '0 visual events near 1 impacts'}

| Visual event | Kind | Beat offset ms | Onset offset ms | Impact offset ms | In whoosh |
|---|---|---|---|---|---|
| 00:00:00.133 | object_start |  |  |  |  |
| 00:00:00.667 | object_end |  |  |  |  |
| 00:00:01.500 | cut | -1.9 | -0.4 |  |  |
| 00:00:01.600 | camera_start |  |  |  |  |
| 00:00:02.733 | camera_start |  | 12.0 |  |  |
| 00:00:02.800 | transition_start |  |  |  | yes |
| 00:00:03.000 | cut | -1.0 | -0.5 |  | yes |
| 00:00:03.000 | transition_boundary | -1.0 | -0.5 |  | yes |
| 00:00:03.033 | camera_start | 32.3 | 32.8 |  | yes |
| 00:00:03.400 | object_start |  |  |  |  |
| 00:00:03.733 | object_end |  | 14.8 |  |  |
| 00:00:04.500 | cut | -0.1 | -0.4 |  |  |
| 00:00:04.533 | camera_start | 33.2 | 32.9 |  |  |
| 00:00:04.533 | type_appear | 33.2 | 32.9 |  |  |
| 00:00:06.000 | cut | 0.8 | -0.4 |  |  |
| 00:00:06.267 | object_start |  | 8.9 |  |  |
| 00:00:06.933 | object_end | -65.3 | -67.1 |  |  |

## 47.10 Reference Video Timeline
| Timecode | Scene | Camera | Object Motion | Typography | Transition | Blur | Audio |
|---|---|---|---|---|---|---|---|
| 00:00:00.000 | S1 starts (1.5 s) | static / locked-off |  |  |  |  | beat grid ~120.07 BPM |
| 00:00:00.133 |  |  | translate right begins |  |  |  |  |
| 00:00:00.667 |  |  | settles |  |  |  |  |
| 00:00:01.500 | S2 starts (1.5 s) |  |  |  | hard cut (blended frame) |  |  |
| 00:00:01.600 |  | pan right (or flat 2-D layer move) begins [~easeInOutCubic] |  |  |  |  |  |
| 00:00:02.067 |  |  |  |  |  | blur peak 0.63 horizontal |  |
| 00:00:02.485 |  |  |  |  |  |  | build / hit 17.3 dB |
| 00:00:02.533 |  | settles |  |  |  |  |  |
| 00:00:02.733 |  | whip pan + pan right (or flat 2-D layer move) begins [~easeInCubic] |  |  |  |  |  |
| 00:00:02.800 |  |  |  |  | whip pan transition begins (0.4667 s) |  |  |
| 00:00:02.821 |  |  |  |  |  |  | whoosh-like swell (peak 00:00:03.019) |
| 00:00:02.867 |  |  |  |  |  | blur peak 0.83 horizontal |  |
| 00:00:02.967 |  | settles |  |  |  |  |  |
| 00:00:03.000 | S3 starts (1.5 s) |  |  |  | hard cut (blended frame) |  |  |
| 00:00:03.033 |  | whip pan + pan right (or flat 2-D layer move) begins [~easeOutCubic] |  |  |  |  |  |
| 00:00:03.233 |  |  |  |  | whip pan transition ends |  |  |
| 00:00:03.297 |  |  |  |  |  |  | impact |
| 00:00:03.333 |  | settles |  |  |  |  |  |
| 00:00:03.400 |  |  | scale up begins |  |  |  |  |
| 00:00:03.704 |  |  |  |  |  |  | drop / release -8.1 dB |
| 00:00:03.733 |  |  | settles |  |  |  |  |
| 00:00:04.435 |  |  |  |  |  |  | drop / release -14.2 dB |
| 00:00:04.500 | S4 starts (1.5 s) |  |  |  | hard cut (blended frame) |  |  |
| 00:00:04.533 |  | push in / zoom in (no measurable parallax: optical/digital zoom or flat-layer scale) begins [~easeOutCubic] |  | T1 enters: whole element (all glyphs at once), drops into place, slides left |  |  |  |
| 00:00:04.700 |  |  |  | T1 fully revealed |  |  |  |
| 00:00:05.133 |  | settles |  |  |  |  |  |
| 00:00:06.000 | S5 starts (2.0 s) | static / locked-off |  |  | hard cut (blended frame) |  |  |
| 00:00:06.267 |  |  | translate up begins |  |  |  |  |
| 00:00:06.933 |  |  | settles |  |  |  |  |

## K. Motion DNA Profile
Full profile: `motion_dna.json` (draft; not added to the library).

| ID | Category | Principle | Conf. |
|---|---|---|---|
| CAM-1 | Camera Language | 4 measured camera moves, median 0.48 s; most frequent: whip pan; camera is moving 28% of the running time | high |
| CAM-2 | Camera Language | 2 shot(s) are locked-off; motion there comes from elements | high |
| MOT-1 | Motion Language | 3 element moves: scale up, translate right, translate up; 2 with overshoot (settle-back) | medium |
| EAS-1 | Easing Language | Easing families measured: Ease In Out x2, Ease Out x2, Ease In x1, Back x1, Damped Spring x1, Linear x1 | medium |
| TRN-1 | Transition Language | 4 cut(s); 1 other transition(s): whip pan transition x1 | high |
| TYP-1 | Typography Language | Reveal units: whole element (all glyphs at once) x1; median hold 1.27 s | medium |
| BLR-1 | Blur Language | S2: blur rises with speed - consistent with shutter-based (optical or rendered) motion blur; S3: blur rises with speed - consistent with shutter-based (optical or rendered) motion blur; S4: blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion; S5: blur present without matching speed - stylistic/applied blur, defocus, or blur on a moving object not captured by global motion | medium |
| CMP-1 | Composition Principles | Visual weight sits mostly at: centre; median negative space 0.00 of the frame | low |
| TIM-1 | Timing and Rhythm | ASL 1.6 s (median 1.5 s), 37.5 shots/min | high |
| SND-1 | Sound Synchronization | cuts on beat 4/4 (chance ~0.61); 0 visual events near 1 impacts | medium |
| EDT-1 | Editing Rhythm | shots lengthen toward the end (decelerating); durations 1.5, 1.5, 1.5, 1.5, 2.0 s | medium |

## L. Reusable Technical Recipes
**Transition - whip pan transition (evidence 00:00:02.800)**
1. Outgoing shot: accelerate a horizontal camera move with an ease-in (measured family) over the last ~0.4667 s
2. Add directional motion blur proportional to speed (renderer shutter blur preferred)
3. Hard-cut at peak speed/blur; incoming shot continues the SAME direction and decelerates with ease-out
4. Layer a whoosh whose peak sits on the cut; keep the incoming subject landing on a beat

**Transition - hard cut**
1. Cut on action or on beat; keep subject screen position continuous for smoothness

**Camera - pan right (00:00:01.600)**
1. Duration 0.967 s; dominant axis horizontal
2. Displacement {'horizontal_frame_widths': -0.5988, 'vertical_frame_heights': 0.0, 'zoom_factor': 1.0002, 'roll_deg': -0.0, 'evidence': 'measured (2-D image plane, analysis resolution)'}
3. Ease easeInOutCubic (power2.inOut) or cubic-bezier(0.591, 0.011, 0.414, 0.994)
4. Peak speed after 0.467 s

**Camera - whip pan + pan right (00:00:02.733)**
1. Duration 0.267 s; dominant axis horizontal
2. Displacement {'horizontal_frame_widths': -1.1889, 'vertical_frame_heights': 0.0004, 'zoom_factor': 1.0019, 'roll_deg': 0.03, 'evidence': 'measured (2-D image plane, analysis resolution)'}
3. Ease easeInCubic (power2.in) or cubic-bezier(0.3, -0.019, 0.572, -0.04)
4. Peak speed after 0.233 s

**Camera - whip pan + pan right (00:00:03.033)**
1. Duration 0.333 s; dominant axis horizontal
2. Displacement {'horizontal_frame_widths': -1.4808, 'vertical_frame_heights': -0.0004, 'zoom_factor': 0.9984, 'roll_deg': 0.12, 'evidence': 'measured (2-D image plane, analysis resolution)'}
3. Ease easeOutCubic (power2.out) or cubic-bezier(0.467, 0.999, 0.525, 1.015)
4. Peak speed after 0.033 s

**Camera - push in / zoom in (00:00:04.533)**
1. Duration 0.633 s; dominant axis zoom
2. Displacement {'horizontal_frame_widths': 0.0005, 'vertical_frame_heights': -0.0, 'zoom_factor': 1.2857, 'roll_deg': -0.0, 'evidence': 'measured (2-D image plane, analysis resolution)'}
3. Ease easeOutCubic (power2.out) or cubic-bezier(0.16, 0.544, 0.274, 0.962)
4. Peak speed after 0.0 s

**Element - translate right (00:00:00.133)**
1. Duration 0.533 s; from {'x': -0.091, 'y': 0.548} to {'x': 0.503, 'y': 0.545} (frame units)
2. Ease easeOutBack / cubic-bezier(0.368, 1.558, 0.642, 1.05); overshoot 0.1172

**Element - scale up (00:00:03.400)**
1. Duration 0.333 s; from {'x': 0.498, 'y': 0.504} to {'x': 0.495, 'y': 0.5} (frame units)
2. Ease dampedSpring / cubic-bezier(0.147, 0.746, 0.443, 2.127); overshoot 0.3998

**Element - translate up (00:00:06.267)**
1. Duration 0.667 s; from {'x': 0.497, 'y': 0.79} to {'x': 0.497, 'y': 0.471} (frame units)
2. Ease easeInOutSine / cubic-bezier(0.527, 0.215, 0.529, 0.957); overshoot 0.0

**Type - whole element (all glyphs at once) (00:00:04.533)**
1. Entry 0.167 s: drops into place, slides left
2. No measurable stagger
3. Hold 1.267 s; exit: cut off with the scene
4. Use original typeface and copy

## M. Original Adaptation Recommendations
1. Keep: measured timing grid, easing families, transition mechanics, reveal grammar, depth layering.
2. Replace: subject, composition, typography design, palette, copy, sound design and music.
3. Run `nexad_reference.py apply-dna --dna motion_dna.json --brief <brief.md>` to scaffold an original storyboard and production plan (see references/creative-adaptation.md).
4. Never rebuild the reference shot-for-shot without explicit rights.

## N. Confidence and Limitations
- Timestamps: from source PTS; frame indices are source ordinals. Event times are +-1 frame unless stated.
- Camera: 2-D image-plane analysis; no lens/sensor/3-D path recovered.
- 2-D image-plane measurement; no focal length, sensor or 3-D path is recovered
- pan vs truck and zoom vs dolly are separated by parallax evidence only
- large foreground objects can dominate the global motion estimate
- shutter angle is not inferred; blur origin is a qualitative estimate
- object track uses motion masks - box/centroid are approximate
- Audio: no source separation: voice/music/SFX labels are heuristics
- Audio: tempo reported only when the onset envelope is periodic
- Audio: events are from the audio only - never inferred from the picture
- Typography: edge-block + glyph baseline alignment (classical); can miss low-contrast, script, heavily distorted or 3-D text and can flag text-like graphics
- Frames: 53 sampled frames out of 240 source frames - analysis of these images is sampled-frame analysis, not inspection of every original frame
- No accuracy percentages are claimed; see tests/TEST_REPORT.md for measured errors on ground-truth clips.

## O. Visual Evidence and Timecodes
- `contact_sheet_01.jpg`
- `contact_sheet_02.jpg`
- `scenes_sheet.jpg`

| Frame | Timecode | Why | File |
|---|---|---|---|
| 0 | 00:00:00.000 | initial, scene_start, uniform | frames/f000000_t00000.000.jpg |
| 4 | 00:00:00.133 | object_start | frames/f000004_t00000.133.jpg |
| 20 | 00:00:00.667 | object_end, uniform | frames/f000020_t00000.667.jpg |
| 44 | 00:00:01.467 | before_cut, scene_end | frames/f000044_t00001.467.jpg |
| 45 | 00:00:01.500 | after_cut, scene_start | frames/f000045_t00001.500.jpg |
| 48 | 00:00:01.600 | camera_start | frames/f000048_t00001.600.jpg |
| 63 | 00:00:02.100 | camera_peak | frames/f000063_t00002.100.jpg |
| 76 | 00:00:02.533 | camera_end | frames/f000076_t00002.533.jpg |
| 82 | 00:00:02.733 | camera_start | frames/f000082_t00002.733.jpg |
| 84 | 00:00:02.800 | transition_start | frames/f000084_t00002.800.jpg |
| 86 | 00:00:02.867 | fast_motion | frames/f000086_t00002.867.jpg |
| 87 | 00:00:02.900 | fast_motion | frames/f000087_t00002.900.jpg |
| 88 | 00:00:02.933 | fast_motion | frames/f000088_t00002.933.jpg |
| 89 | 00:00:02.967 | before_cut, camera_end, camera_peak, fast_motion, scene_end | frames/f000089_t00002.967.jpg |
| 90 | 00:00:03.000 | after_cut, scene_start, transition_mid, uniform | frames/f000090_t00003.000.jpg |
| 91 | 00:00:03.033 | camera_start, fast_motion | frames/f000091_t00003.033.jpg |
| 92 | 00:00:03.067 | camera_peak, fast_motion | frames/f000092_t00003.067.jpg |
| 93 | 00:00:03.100 | fast_motion | frames/f000093_t00003.100.jpg |
| 94 | 00:00:03.133 | fast_motion | frames/f000094_t00003.133.jpg |
| 97 | 00:00:03.233 | transition_end | frames/f000097_t00003.233.jpg |
| 99 | 00:00:03.300 | audio_impact | frames/f000099_t00003.300.jpg |
| 100 | 00:00:03.333 | camera_end, uniform | frames/f000100_t00003.333.jpg |
| 102 | 00:00:03.400 | object_start | frames/f000102_t00003.400.jpg |
| 112 | 00:00:03.733 | object_end | frames/f000112_t00003.733.jpg |
| 134 | 00:00:04.467 | before_cut, scene_end | frames/f000134_t00004.467.jpg |
| 135 | 00:00:04.500 | after_cut, scene_start | frames/f000135_t00004.500.jpg |
| 136 | 00:00:04.533 | camera_peak, camera_start, type_first | frames/f000136_t00004.533.jpg |
| 141 | 00:00:04.700 | type_full | frames/f000141_t00004.700.jpg |
| 154 | 00:00:05.133 | camera_end | frames/f000154_t00005.133.jpg |
| 179 | 00:00:05.967 | before_cut, scene_end | frames/f000179_t00005.967.jpg |
| 180 | 00:00:06.000 | after_cut, scene_start, type_last, uniform | frames/f000180_t00006.000.jpg |
| 188 | 00:00:06.267 | object_start | frames/f000188_t00006.267.jpg |
| 208 | 00:00:06.933 | object_end | frames/f000208_t00006.933.jpg |
| 239 | 00:00:07.967 | final, scene_end | frames/f000239_t00007.967.jpg |
