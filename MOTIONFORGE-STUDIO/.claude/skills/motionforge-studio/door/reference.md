# film.json

```json
{
  "colors": {"main": "#0e9f6e", "light": "#7fe0bd", "dark": "#06382a"},
  "paper": [{"thing": "shop", "does": "shrinks", "on": "فارغ", "rows": ["محلك", "فارغ"]}],
  "above": ["كلشي"], "door": "يتغير",
  "world": [{"thing": "shop", "rows": ["زبائن", "كل يوم"]}],
  "around": ["star", "heart", "photo:shoe"],
  "mark": {"rows": ["راسلنا"]},
  "music": {"file": "future-house-pulse", "drop": 15.83}
}
```

| Key | What it is |
|---|---|
| `colors` | `main` fills the other world; `light` and `dark` are made from it if they are missing |
| `paper` | the pictures of the first world, in order, one for a line: `thing`, `does`, `on` (a word of its rows, or a second), `rows` (one to three) |
| `above` | up to two rows on the sheet with the door, over the word |
| `door` | the one word that tears out |
| `world` | one to four pictures of the other world: `thing` in the middle, `rows`: over it, under it, under that |
| `around` | up to three things that float round it |
| `mark` | the end: `img/logo.*` on a tile (a logo with a ground of its own is the tile), up to two rows under it. Without a logo `thing` stands on it. Left out: the film ends in its last picture |
| `thread` | `false`: no pulse line |
| `font` | such as `"cairo:900"` |

A row is what is said, word for word. To show another spelling: `{"text": "MotionForge", "for": "موشن فورج"}`. Words may be left out; `info` lists what follows the last row as `NOT SHOWN`.

## Things

`phone camera clapper clip box shop clock heart star chart falling chart chat bulb cup car bag cart tooth house coin calendar dish shirt screen megaphone lock`, in the other world also `film`; `sign:<text>` ("sign:%", "sign:؟"); `photo:<name>` from `photos/`.
A new one is a few outlines in `engine/shapes.py`: both worlds have it at once.

## What happens in the paper world

| `does` | On its word |
|---|---|
| `falls` | it topples; the pulse goes flat and the music dies, if it is the first |
| `crossed` | two strips of paper cross it out |
| `cut` | scissors cut a strip of film (the `thing` is not used) |
| `pile` | three cards of it come in, one with each beat of the line |
| `shakes` | it shivers and hops |
| `shrinks` | it becomes small |
| `leaves` | it flies out of the picture |
| `stands` | it nods |

## Commands

`film.py F info`, `look [seconds]`, `draft` (270 wide, for the timing), `preview` (1080, drawn 540 wide), `final [width]` (4K, drawn 1440 wide). A number after `draft`, `preview` or `final` is the width it is drawn in.

## What it says

`NOT SAID` a word that is not next in the speech · `SHORT` a picture that is over in less than 0.8 s · `TOO MUCH` more rows than there is room for · `TOO EARLY` the door before 1.2 s · `UNKNOWN THING`, `NO PICTURE` with what there is.
