# Covers and carousel: the plan

`mfs social P` prints a first plan made from the film. `mfs social P --load plan.json [--only thumbnails|carousel]` draws it into `renders/social/`,
keeps it in `social.json`, and checks every word: inside the visible part, readable on its ground, large enough, not overlapping another.

| Key | What it is |
|---|---|
| `brand`, `logo` | the name; an asset to show in its place (`mfs add P logo.png --as logo`), or null |
| `colors` | `main` (dark enough for white type), `hot` (the accent), `light`, `ink`, `deep`, `soft` (key words on `main`) |
| `fonts` | `display`, `body`, e.g. `cairo:900` |
| `swipe` | the word on the first slide's button |
| `thumbnails` | list of covers: `headline`, `pictures`, `tone` (`main` or `light`), `size` (`reel` 1080x1920, `youtube` 1920x1080, `feed`, `square`) |
| `carousel` | list of 2 to 20 slides, 1080x1350: `kind`, `headline`, `line`, `pictures`, `tone`, and what the kind needs |

`said`, `good_faces`, `pictures_there_are`, `seconds` and `help` are there to read; drawing ignores them.

In a text, `|` starts a new line and `*` before a word gives it the key colour. `big` limits the size of a headline.

## Slides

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
