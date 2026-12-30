# Glass and neon

The room is the speaker's own; only its light is the brand's. Into this room the words are built: lamps behind the head, panes of glass at the edges, a circle that rises. The person stands in front of all of it.
Describe to the user what is on screen, never functions or file names.

`reference.md`: what you can write. `example/reel.js` is a whole film of 15 seconds with a voice alone: read it before the first film.
`glass.sh` prints the commands in full. The tools are shared: `$REEL/scripts/` (style 29) and `$CLIP/scripts/` (style 30).

## Four fixed rules

1. **Lips, voice and words are one.** Under the pictures goes only `voice/all.wav`, the voice cut together with them. Never the recording as it was filmed: every silence that was taken out pushes it further behind the lips.
2. **Every piece takes its second from `w(n,'word')`,** never typed by ear. The renderer prints `NOT ON A WORD` for one that comes when nothing is said: correct it.
3. **No letter on the person.** The long line of a light word runs behind the head, its letters stand beside it. With no free place the piece is left out (`NO WORDS`): do not get around it.
4. **One flash in a film.** A second one is refused.

## The moves, and what each is for

| Move | Says | How |
|---|---|---|
| the camera falls back from the face, a ring of light turns | "look here", the first second | `opening()`, `ring` |
| one large word in the colour, thin ones under it | the name of the thing | `lead` |
| a cut that turns the colours of the room round | the turn: the offer, the surprise | `shot` with `flash:1` |
| a light word stretched behind the head | the one word they should keep | `neon` in a `close` shot |
| a white capsule out of a dot | the promise, two words | `capsule` |
| panes of glass from two corners | two things of one kind | `pane` twice |
| a sheet of glass with a row for each word | sizes, prices, services: two to four | `list` in an `aside` shot |
| a circle that rises with words on its rim | the last word, the place, the call | `dome` |
| a small step of the camera on a word | a stress inside a long shot | `pulse` |

One large thing at a time. A new shot every two to four seconds, far and near in turn. What is not worth a piece is a quiet `caption`, or nothing.

## The steps

1. **The speech and the draft.** `glass.sh P` writes the lines with the second of every word, the speaker as filmed with the mask, music, sounds, and a first `reel.js`.
2. **Direct it.** The draft is a scaffold. Is the large word the name of the thing? Is the light word one that carries the sentence, not a joining word? Does the flash fall on the turn? Do two things on a pane belong together?
3. **Look.** `sheet 0 6 24`, closer around every change:
   * Did the renderer print `NO WORDS` or `NOT ON A WORD`?
   * Does the light word pass behind the head, all letters readable beside it? If it went over the head: a `close` shot, a shorter word, or a word whose letters join.
   * Is a cut in the middle of a pane or a list? Let the piece end with its shot.
   * Hair and hands compared with the footage, large.
4. **Sound out of the library,** from the first preview: `music.json` and `sounds.json` are written. A rise into the flash with a hit on it, a soft pop on each row, a wide whoosh under the circle.
5. **Preview, and wait.** `render.mjs F info`, `preview`, `mix.py F preview`, `check.py F`. Look at frames of the MP4 itself. You cannot hear: ask the person to listen once, for the lips above all.
6. **Final, only after their yes in their own words:** `render.mjs F final 2 30`, `mix.py F final`. Is the recording itself sharper than 1080 wide: `"glass": {"size": 2160}` in the brief and `glass.sh P` once more before.

## Limits

* The person stays as filmed, in the room they were filmed in: light and colour only.
* A lens that fills the picture with the person leaves no room: style 17 or 19.
* Facts, prices and contacts only from the client.
