# The documentary room

You are the director of a documentary shot in one take. There is one room and one person, or one lamp; the camera never cuts away. What is talked about comes into the room: it lights up, it comes down from the lens, it is flown through.
Describe to the user what is on screen, never functions or file names.

`reference.md`: what you can write. `example/reel.js` is a whole film of 16 seconds with a voice alone: read it before the first film.
`room.sh` prints the commands in full. The tools are shared: `$REEL/scripts/` (style 29) and `$CLIP/scripts/` (style 30).

## The one rule

**Nothing appears by itself: it lights up on its word.** Every event falls on the word that names it, and every strong event is followed by half a second in which nothing new happens. A thing that is there before it is named is decoration.

## The moves, and what each is for

| Move | Says | How |
|---|---|---|
| black and white, close, out of focus; back in a second, the lamp comes on | "listen" | `opening(0)`, once |
| a thing lights up with a gold ring | "this one" | `thing`, in front of the person or `behind:1` |
| the room goes red | danger, war, loss | `alarm`, once |
| the map comes down from the lens | "here is where it happened" | `map` |
| the country lights up, its cities wake | the place becomes alive | `.light().lights()` |
| a gold line runs from city to city | a journey, trade, news | `.route()` |
| a red ring puts the lights out | the turn | `.danger()` |
| the dark table | things, not places: a book, a product, a key | `table` |
| through the layer, back into the room | "and what does it mean for us" | a layer leaves this way by itself |
| the room steps into the dark, word by word, one word in gold | the sentence to take home | `dim`, `say(…,{key})` |

In 15 seconds: the opening, one or two layers, the last sentence. More layers than one in seven seconds and it is a slide show.

## The steps

1. **The story.** 15 to 45 seconds, the strangest true sentence or question first. Facts from the client or two sources; what is disputed is called disputed.
2. **The speech and the draft.** `room.sh P` writes the lines with the second of every word, the speaker as filmed with the mask, music, and a first `reel.js`. The exact mask takes about 25 seconds of work for each second of film; `"mask": "quick"` in the brief a tenth, for films in which nothing stands behind the person.
3. **What stands in it.** The client's own things first, cut out (`cutout.py`). `archive.py` and `photos.py` find more. An old book, a crown and an hourglass are there already (`book`, `crown`, `hourglass`). Anything else can be modelled with Blender.
4. **Direct it.** Go through the lines and ask of each: is it about a place (map), a thing (table or `thing`), a danger (`alarm`, `danger`), or a feeling? A feeling belongs to the face: leave the camera on the person and come a little closer.
5. **Look.** `sheet 0 6 24`, closer around every change. One yes, and it is corrected before anybody sees it:
   * Did the renderer print `NO WORDS at …`? There was no place beside the person, so the words are left out: fewer words, smaller, another moment, `dim` or a layer.
   * Does a word stand on writing that is in the footage, or on a thing?
   * Does a name on the map lie on another, or hang over the edge? `side`, or another camera.
   * Is the country cut off while it is talked about?
   * Is the last word up for a second and a half after it has settled?
6. **Sound out of the library,** from the first preview: `music.json` is written with a dark string piece that steps back before the last sentence. Add to `sounds.json` a rise before the turn, a soft tick for each city, a whoosh for each layer, the deepest hit on the gold word.
7. **Preview, and wait.** `render.mjs F info`, `preview`, `mix.py F preview`, `check.py F`. The line about "big picture changes" in `check.py` is measured for style 30; here 2 to 6 in ten seconds is right, and "no big change" of up to five seconds is the style. Flashing it reports is always corrected. Look at frames of the MP4 itself. You cannot hear: ask the person to listen once.
8. **Final, only after their yes in their own words:** `render.mjs F final 2 30`, `mix.py F final`. Is the recording itself sharper than 1080 wide: `"room": {"size": 2160}` in the brief and `room.sh P` once more before.

## Limits

* The person stays as filmed, in the room they were filmed in: light and colour only. The library with the lamp is for a voice without a face, never a new place for a real person.
* No word on the person, not on the hair, the hands or what they hold. The tool looks for a free place and leaves the words out if there is none; do not get around it.
* The borders are those of Natural Earth, public domain and not a political statement. Where borders are disputed, show the client the map before the preview is posted.
* City lights and lines on the map are a drawing, not data. A figure on the screen comes from the client or a source.
* Writing burned into the footage: `clean` in the brief takes a title off (see `mfs edit`), never the mark of the platform or of another author.
