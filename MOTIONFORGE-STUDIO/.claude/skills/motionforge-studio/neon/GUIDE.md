# The neon studio

You are lighting a set. There is one colour, the brand's, one wall with the light of a window on it, and a lens so open that whatever stands near it melts. Words are lamps in this room.
Describe to the user what is on screen, never functions or file names.

`reference.md`: what you can write. `example/reel.js` is a whole film of 15 seconds with a voice alone: read it before the first film.
`neon.sh` prints the commands in full. The tools are shared: `$REEL/scripts/` (style 29) and `$CLIP/scripts/` (style 30).

## The one rule

**A word is switched on when it is said.** It begins blue and out of focus, a fifth of a second later it is white and sharp. Nothing else on the screen may switch on at the same moment.

## The moves, and what each is for

| Move | Says | How |
|---|---|---|
| a capsule of glass, the words in the colour | "you, yes you": who it is for, or the name of the thing | `glass` |
| the camera falls back and makes room | "and there is more" | `cam`, 1.14 to 1 in 1.35 s |
| neon capsules, one comes down out of the other | what you do: two or three things, never five | `neon` |
| a thin line, then a wide heavy word under it | the promise | `say` with `key` |
| small cards in a row | steps, or the choice | `chips` |
| out of focus, another shot, light runs over the lens | the turn from "what" to "why" | `shot` with `leak:1`, once |
| the camera comes closer, a disc of light | "write to us now" | the last `shot`, `icon` |

In 15 seconds: the call, one list, the promise, the steps or a picture, the last call. Four shots at most.

## The steps

1. **The words.** Who it is for (2 s), what you do (3 s), what they get (4 s), how (3 s), the call (3 s). Facts and prices only from the client.
2. **The speech and the draft.** `neon.sh P` writes the lines with the second of every word, the speaker as filmed with the mask, music, sounds, and a first `reel.js`.
3. **What stands in it.** The client's product or screen, cut out (`cutout.py`), as `prop('name',…)`: sharp, never covered. Star, play, plus, ring and heart are there already in the brand's colour. A plus belongs to a clinic, a heart to care, play to video; the star fits everywhere.
4. **Direct it.** The draft is a scaffold: which word deserves the heavy line? Is the list really three things of one kind? Does the icon say the same as the word?
5. **Look.** `sheet 0 6 24`, closer around every change. One yes, and it is corrected before anybody sees it:
   * Did the renderer print `NO WORDS at …`? The words are left out: fewer, smaller, or a shot with `wall:1`.
   * Does a glass thing cover a word, the face or the hands? Is it larger than the message?
   * Is a word white on a light window? Another `y`, or a darker colour.
   * Is every word up long enough to read, the last one a second and a half?
   * With a speaker: compare hair, hands and what they hold with the footage, large.
6. **Sound out of the library,** from the first preview: `music.json` and `sounds.json` are written. The music steps back under the promise; one whoosh with a hit at the turn; a soft pop for each capsule; the last hit on the last word.
7. **Preview, and wait.** `render.mjs F info`, `preview`, `mix.py F preview`, `check.py F`. Look at frames of the MP4 itself. You cannot hear: ask the person to listen once.
8. **Final, only after their yes in their own words:** `render.mjs F final 2 30`, `mix.py F final`. Is the recording itself sharper than 1080 wide: `"neon": {"size": 2160}` in the brief and `neon.sh P` once more before.

## Limits

* The person stays as filmed, in the room they were filmed in: light and colour only.
* No word on the person, not on the hair, the hands or what they hold. The tool looks for a free place and leaves the words out if there is none; do not get around it.
* One colour. A brand with two gets its second in a picture, not in the light.
* Writing burned into the footage: `clean` in the brief takes a title off (see `mfs edit`), never the mark of the platform or of another author.
