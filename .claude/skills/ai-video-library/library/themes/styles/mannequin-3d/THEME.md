# 3D Mannequin

A grey body with no face, a near-black studio, and one muscle glowing. The viewer should know in a second which part works and how the move looks.

**Two ways to use it.** Copy `preview.html` and edit its `CONFIG`: a squat, a biceps curl and a glute bridge are included as moving pictures, with eight body-part pictures for the top row. For any other move, install the [mannequin-3d skill](https://github.com/Aaryan6/skills/tree/main/mannequin-3d) and ask your agent for `/mannequin-3d <topic>`; it renders new movement with Blender.

## The frame (1080 x 1920)
| part | where | look |
|---|---|---|
| body-part row | y 198 to 468 | dark glass strip, three visible, the active one in the middle inside a glowing frame |
| body | y 480 to 1450 | grey, black shorts, dark mat, soft light from above |
| pointer | on the joint | white dot and line, 2 or 3 words, one at a time |
| move name | y 1500 | Montserrat 700, 76 px, white; an optional note (reps, time) at 38 px below |

## Colours
Studio `#0a0e11`. Text white. One glow colour per move: red `#ff4b2e`, orange `#ff9a2e`, yellow `#ffd23e`, green `#7dff5a`, teal `#45f0b8`, blue `#4aa3ff`, purple `#9b6bff`. The frame around the body part always has the same colour as the muscle.

The glow is part of the pictures: the squat is red, the curl teal and the bridge purple. In the row, chest is orange, abs yellow, shoulders blue, arms teal, back green, glutes purple, legs and hams red. Set `color` to match.

## Movement
- One slow rep per shot, 2.5 to 5 seconds: about a second in, a short hold, a second out. The hold is where people see the muscle.
- The glow comes up just after the shot starts and fades before the cut.
- The camera drifts by 5 to 15 degrees. It never swings or zooms.
- At a cut, the row slides to the next body part in half a second, then the new frame lights up.
- Hard cuts between moves. Change the side, the distance or standing against lying with every shot.

## Sound
A steady, minimal beat, kept low. A soft whoosh under each half of the rep and a light tap when the row changes. No drops.

## Rules
- Check the form first: this look teaches people how to move, so a wrong knee or back angle is a wrong video.
- Keep the head and hands out of the row. Use `down` on a shot to push the picture lower.
- One main colour per shot. A second colour only for a helper muscle.
- For your own render, place its `<video>` first inside the stage and leave `move` and `picture` out of the shot. For a still, use `picture`.

## Do not
- Promise to heal or treat anything.
- Add logos, faces or gym photos.
- Light up more than two muscle groups at once.

The included moves are 540 x 960 per picture, which is right for previews and drafts. Use the skill for a full-size film. The body comes from Blender Studio's CC0 base mesh. Montserrat is under the SIL Open Font License.
