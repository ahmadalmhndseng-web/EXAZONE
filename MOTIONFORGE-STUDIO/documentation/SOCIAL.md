# Thumbnails and carousel: the plan

A post of its own needs no film: `mfs new P --post --brand "..."`, `mfs add P photo.png --as photo`, then `mfs social P` prints an empty plan. In such a project `film`, `person` and `letter` pictures are not
available. In the project of a film `mfs social P` prints what the film offers: colours, type, pictures, good faces, what is said. `thumbnails` and `carousel` are empty and have to be composed. `mfs social P --load plan.json [--only thumbnails|carousel]` draws it into `renders/social/`,
keeps it in `social.json`, and checks every word: inside the visible part, readable on its ground, large enough, not overlapping another.

| Key | What it is |
|---|---|
| `brand`, `logo` | the name; an asset to show in its place (`mfs add P logo.png --as logo`), or null |
| `colors` | `main` (dark enough for white type), `hot` (the accent), `light`, `ink`, `deep`, `soft` (key words on `main`) |
| `fonts` | `display`, `body`, e.g. `cairo:900` |
| `swipe` | the word on the first slide's button |
| `thumbnails` | list of covers: `headline`, `pictures`, `tone` (`main` or `light`), `size` (`reel` 1080x1920, `youtube` 1920x1080, `feed`, `square`) |
| `carousel` | list of 2 to 20 slides, 1080x1350: a composition, or a simple `kind` with `headline`, `line`, `pictures`, `tone` |
| `caption` | the text for the post, saved as `caption.txt` |
| `seam` | `{"y": 1130, "r": 92, "color": "hot"}`: half a ball on both sides of every composed slide; the halves meet at each swipe |

`topic`, `said`, `good_faces`, `pictures_there_are`, `seconds` and `help` are there to read; drawing ignores them.

In a text, `|` starts a new line and `*` before a word gives it the key colour. `big` limits the size of a headline.

## Compositions

A cover or slide with `ground` and `layers`. Layers lie from back to front, in pixels of the finished picture. `ground` is a colour or a list of two for a gradient. Colours: a name from
`colors`, `white`, `black`, or `#rrggbb`. Every layer may have `turn` in degrees where it makes sense.

| Layer | Shows | Also |
|---|---|---|
| `{"puff": "نون", "box": [x0,y0,x1,y1]}` | words like balloons, as large as the box allows | `color`, `dots` (colour of the dots of the letters), `fat` (swells the letters, 10 to 18), `missing: 0` (that dot is only a dashed ring; from right to left), `ghost: false` (no ring), `shadow`, `gloss`, `lh`; not for words with گ |
| `{"type": "...", "box": [...]}` | flat type | `color`, `font`, `align`, `size`, `lh` |
| `{"pic": picture, "box": [...]}` | a picture; the box may be larger than the frame | `flip`, `shadow`, `round` (photos), `place: "bottom"` |
| `{"tube": [[x,y], ...]}` | a rubber hose on a soft curve through the points; where it crosses itself the later part lies on top. Start and end outside the frame at the same height, with two points level there, and it runs on from slide to slide. Bends narrower than its width look pinched | `wide`, `color`, `shadow` |
| `{"ball": [x,y,r]}`, `{"ring": [x,y,r]}` | a glossy ball, a dashed ring | `color` |
| `{"sticker": "...", "at": [x,y]}` | a label | `size`, `fill`, `color`, `shape: "burst"` |
| `{"chat": [{"me": "..."}, {"them": "..."}, {"them": "..." }], "box": [...]}` | messages; the text `...` shows somebody writing | `size`, `mine`, `theirs`, `mine_ink`, `theirs_ink`, `dots` |
| `{"search": "...", "box": [...]}` | a search field with a cursor | `fill`, `color`, `dots` |
| `{"arrow": [x0,y0,x1,y1]}`, `{"scribble": [x0,y0,x1,y1]}` | drawn by hand; a scribble is a line, or a loop with `round: true` | `color`, `wide`, `bend` |
| `{"rays": [x,y]}`, `{"halftone": [x0,y0,x1,y1]}` | beams from a point; printed dots, largest at x0, y0 | `color`, `a` (0 to 1), `n`, `gap` |

A cover, 1080x1920, words between y 240 and 1680:

```json
{"ground": ["hot", "#ff7a4d"], "layers": [
  {"rays": [540, 1150], "a": 0.12},
  {"type": "مستلزماتك الطبية بـ", "box": [90, 300, 990, 440], "color": "white"},
  {"pic": {"asset": "kit"}, "box": [330, 880, 790, 1330], "turn": -4},
  {"puff": "ن", "box": [60, 470, 1020, 1640], "color": "white", "dots": "soft"}]}
```

After drawing, `mfs social` prints where the dots of each inflated word are, for things that should sit on them. The report warns if a later layer covers a letter or a dot.

## Simple slides

| `kind` | Shows |
|---|---|
| `cover` | the hook, one picture, the swipe button; a small `line` above if wanted |
| `word` | one or two very large words and a `line` |
| `picture` | headline, `line`, one to five pictures |
| `grid` | 2 to 6 `items` with `text` and `picture` on cards |
| `list`, `steps` | 2 to 5 `items`: a text, or `{"text", "line", "picture"}`; ticks or numbers |
| `end` | name or logo, headline, `line`, `button`, `contact` (list), pictures |

## Pictures

| Picture | Shows |
|---|---|
| `{"asset": "kit"}` | a picture of the project; a cut-out stands on the ground, a photo becomes a card. `"cell": 6` picks one view of a sheet of turning pictures |
| `{"prop": "laptop"}` | one of the studio's drawings (`shared-assets/3d`) |
| `{"person": 12.4}` | the speaker at that second of the film, cut out, alone; down to where a desk may cut in (`"whole": true` for all of it). Thumbnails, and slides of kind `cover` and `picture` |
| `{"film": 12.4}` | the film at that second, with its type; `"words": false` without. On a cover it fills the picture. `"box": [x0, y0, x1, y1]` crops, in parts of 1 |
| `{"letter": "نون"}` | the last letter without its dot, for a film of the type `dot` |

A cover made from a film frame that already has its words needs no `headline`. `place: "bottom"` puts the headline low, `veil: 0` leaves out the ground under it.
