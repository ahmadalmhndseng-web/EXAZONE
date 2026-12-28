# Drawing in art.js

`ART.name = s => '...svg...'`. Each drawing is centred on its own 0,0 and returns pen calls joined with `+`. Later calls are on top. Only shapes with an ink outline look like they belong; shade and light have none.

## Pens (engine/draw.js)

| pen | draws |
|---|---|
| `box(x, y, w, h, color)` | a slightly uneven box from its top left corner |
| `round(x, y, w, h, radius, color)` | rounded box |
| `oval(x, y, rx, ry, color)` | circle or ellipse |
| `poly([[x,y],...], color)` | corners joined by lines |
| `area('M0,0 Q..Z', color)` | any closed path |
| `ink('M0,0 L40,10', width, color)` | a line |
| `flat('M..Z', color, opacity)` | a shape with no outline: shade, light, floor |
| `label('text', x, y, size, color)` | hand lettering |
| `balloon('text', w, h, [tailX, tailY])` | speech balloon |
| `put(svg, x, y, turn, size)` | moves, turns, resizes what you give it |
| `limb([[x,y],...])`, `hand(kind, x, y, turn)`, `foot(x, y, dir)` | arms and legs for creatures |
| `count(from, to, k)`, `grow(t, start, secs)` | a number that runs up, 0 to 1 over time |
| `darker(color)` | the shade of a colour |

The last number in the outline pens is the line width: 6.5 for main shapes, 4 to 5 for details, 3 for texture. Colours: yellow, orange, teal, blue, purple, red, green, pink, white, cream, grey, dark, brown, wood, sky, ink, or `'#hex'`.

## What `s` knows

- Things: `s.t` (seconds since it appeared), `s.f` (frames), `s.left` (seconds until it goes), `s.dir`, and every field you wrote on it in `things`. `when('@2')` gives a line's time in seconds.
- Places (`back`): `s.t`, `s.W`, `s.H`, `s.ground`.
- Creatures: `s.face` (ready to place), `s.pose`, `s.mood`, `s.talking`, `s.since` (seconds in this pose), `s.walking`, `s.dir` (1 faces right, -1 left), `s.t`, and their cast fields.

## A creature

0,0 is where it touches the ground, so the body has negative y. `s.face` is about 200 wide around its own 0,0. The hop on every beat, the walk, blinks, mood and lip-sync come by themselves.

```js
ART.mug = s => limb([[-36, -40], [-40, -4]]) + limb([[36, -40], [40, -4]]) + foot(-46, -4, s.dir) + foot(34, -4, s.dir)
  + ink(`M${110 * -s.dir},-210 q${70 * -s.dir},50 0,110`, 22) + round(-115, -260, 230, 225, 26, 'red')
  + put(s.face, 0, -150, 0, .85)
  + (s.mood === 'angry' ? [-40, 0, 40].map((x, i) => ink(`M${x},-285 q14,-22 0,-40 t0,-36`, 5, 'grey')).join('') : '');
```
Set `skin: [colour of the thing, darker, '#fbf8f2']` in the cast, because eyelids use it.

## A prop

Think of the two or three shapes that make it recognisable and stop there.
```js
ART.sign = s => box(-7, 0, 14, 210, 'wood') + box(-150, -110, 300, 120, 'white') + label(s.text, 0, -34, 54, 'red');
ART.clock = s => oval(0, 0, 90, 90, 'white') + ink('M0,0 V-56', 8) + put(ink('M0,0 V-72', 5), 0, 0, s.t * 360) + oval(0, 0, 7, 7, 'ink');
```
Held things: draw them so that 0,0 is where the hand grips.

## A place

Quiet: pale fills, thinner lines, `'grey'` or `'dark'` instead of full ink, and nothing busy behind heads or captions. Draw past the edges (from -400 to W + 400), or a closer shot shows the end of the floor. A floor line and two objects are usually enough.

## Movement inside a drawing

Use `s.t`: `Math.sin(s.t * 6) * 10` for a wobble, `grow(s.t, .2)` for something that extends, `s.f % 4 < 2` for a flicker. Never use random numbers without a fixed seed: every frame is drawn on its own, so it would jitter.

## Check

`python render.py --sheet`, then look at: outlines that do not close, things floating off a hand, a creature's face wider than its body, text that leaves its box.
