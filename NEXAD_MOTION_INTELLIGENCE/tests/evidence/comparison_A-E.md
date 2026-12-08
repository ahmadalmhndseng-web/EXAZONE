# Reference comparison - motion language (measured)

| Metric | A_product_commercial.mp4 | B_luxury_spot.mov | C_kinetic_type.mkv | D_parallax.avi | E_continuous_camera.mp4 |
|---|---|---|---|---|---|
| duration_s | 8.0 | 12.0 | 8.023 | 8.0 | 10.0 |
| format | 720x1280 @ 30.0 | 1280x720 @ 24.0 | 960x960 @ 30.0 | 1280x720 @ 30.0 | 1280x720 @ 30.0 |
| shots | 5 | 2 | 2 | 2 | 1 |
| ASL_s | 1.6 | 6.0 | 4.0 | 4.0 | 10.0 |
| shots_per_min | 37.5 | 10.0 | 15.0 | 15.0 | 6.0 |
| transitions | {'whip pan transition': 1} | {'fade in (from black)': 1, 'cross dissolve': 1, 'fade out (to black)': 1} | cuts only | {'zoom transition (zoom in)': 1} | cuts only |
| camera_moves | {'pan right': 1, 'whip pan': 2, 'push in / zoom in': 1} | {'push in / zoom in': 1, 'pan left': 1} | none | {'truck / track right': 1, 'push in / zoom in': 1, 'pull out / zoom out': 1, 'pedestal / crane up': 1} | {'pan right': 1, 'tilt down': 1, 'push in / zoom in': 1, 'roll': 1} |
| camera_move_median_s | 0.483 | 3.833 | None | 1.284 | 1.65 |
| easing_groups | {'Ease In Out': 2, 'Ease In': 1, 'Ease Out': 2, 'Back': 1, 'Damped Spring': 1} | {'Ease In Out': 2} | {'Ease In Out': 1, 'Exponential': 1, 'Ease In': 1, 'Linear': 1, 'Damped Spring': 1} | {'Ease In Out': 2, 'Ease In': 1, 'Damped Spring': 1} | {'Ease In Out': 3, 'Damped Spring': 1} |
| overshoot_moves | 2 | 0 | 2 | 0 | 0 |
| parallax_layers | none | none | none | [[0.15, 0.55, 0.95]] | none |
| blur | ['blur rises with speed', 'blur rises with speed', 'blur present without matching speed', 'blur present without matching speed'] | ['blur present without matching speed', 'blur rises with speed'] | ['little or no motion blur measured', 'little or no motion blur measured'] | ['blur rises with speed', 'little or no motion blur measured'] | ['blur present without matching speed'] |
| type_reveals | {'whole element (all glyphs at once)': 1} | {'word': 1} | {'character': 1, 'word': 3, 'whole element (all glyphs at once)': 1} | {'word': 1} | none |
| type_stagger_s | None | None | 0.056 | None | None |
| tempo_bpm | 120.07 | not periodic | 120.06 | not periodic | not periodic |
| impacts | 1 | 0 | 0 | 1 | 1 |
| cuts_on_beat | 4/4 | None | 1/1 | None | None |

Shared traits are candidates for a combined Motion DNA; differences show which choices are reference-specific. Approve nothing into the library without review.
