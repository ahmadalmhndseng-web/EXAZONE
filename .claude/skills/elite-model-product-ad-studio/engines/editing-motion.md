# Editing and motion

The edit is `edit.json`; `ad.py build` turns it into an animated composition. Example: `examples/edit.json`.

## Shot fields
| Field | Values |
|---|---|
| `src` | video or image inside `assets/` |
| `in`, `duration` | seconds |
| `move` | `hold` `push_in` `pull_out` `pan_left` `pan_right` `tilt_up` `tilt_down` |
| `focus` | the point to keep in frame, such as `50% 40%` (face or product) |
| `transition` | into this shot: `cut` `crossfade` `wipe` `push` `zoom` |
| `headline`, `sub` | `*word*` takes the accent colour |
| `text_pos` | `top` `center` `bottom` |
| `keep_audio` | `true` to hear the shot's own sound |

`colors` may override `bg` `glow` `text` `accent` `accent_video` `on_accent` with brand colours. `accent_video` is the accent for words over footage.

## Rules
- Choose `text_pos` by looking at the frame: words must not cover the face, the product or its label. If no place is free, drop the text from that shot.
- One idea per shot, 2 to 5 words. A viewer needs about 0.3 s per word.
- Cut on action or on the beat. Use one or two kinds of transition in the whole ad.
- Leave 0.6 s of spare footage after a shot that is followed by a transition, or it becomes a cut.
- Arabic is animated word by word, never letter by letter: splitting letters breaks their joins. Check every Arabic word in the contact sheet.

## People and cut-outs
Hair and anything held must look as filmed. Do not cut a person out to place a new background or text behind them unless a clean matte exists and close-ups of hair and hands look natural; darken the scene softly towards the words instead. The end-card product needs a transparent PNG, or a photo whose background matches.

## Beyond the fields
Edit `index.html` by hand for custom motion. `build` then refuses to overwrite it without `--force`.

`layered-edit-plan.md` is an internal checklist for complex ads. Deliver a finished MP4; make project files for other editing programs only if asked.
