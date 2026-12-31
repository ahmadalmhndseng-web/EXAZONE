# Two worlds

One idea carries the film: there is a world before and a world after, and a word is the door between them. The first is grey paper, moved by hand, muffled. The other is solid, full of light, in the brand's colour. Whoever watches sees the promise happen, and does not only hear it.
Describe to the user what is on screen, never functions or file names.

`reference.md`: everything that can stand in `film.json`. `example/film.json`: a whole film with its speech. `door.sh` prints the commands in full.

## Five fixed rules

1. **The door is the word on which things change.** "now", "until", "alive", "free", the brand's own promise. Everything before it is trouble, everything after it the answer. If the speech has no such word, this is not its style.
2. **In the paper world a thing suffers what is said of it, on that word.** The shop shrinks on "nobody comes", the camera is crossed out on "not".
3. **The same things come back whole.** What died in paper stands in the middle of the other world, or floats round it.
4. **Never the second colour in the paper world.** The first colour of the film is the light that falls through the letters.
5. **Rows are written as they are said, in order.** Their seconds come from the speech; nothing is placed by ear.

## The steps

1. **The speech and the draft.** `door.sh P` writes the speech and a first `film.json`. Its things and its door are chosen by single words: a scaffold.
2. **Direct it.** Read the speech aloud in two halves. Is the door right? Then for each line before it: which thing, what happens to it, on which word? For each line after: which thing, now whole? Two to five pictures of paper are enough; join lines that are over in less than a second (`info` says `SHORT`).
   Client pictures are the best things: `photo:<name>` is grey newspaper in the first world and has its colours in the other. A picture that is cut out (transparent) stands as a figure, one with a ground of its own as a card.
3. **Look.** `film.py F look` (about a minute and a half), closer with seconds: `look 6.9 7.1 7.3 7.5`.
   * Does the camera go through the middle of the door word, or does a letter fill the picture? A short word with wide letters opens best.
   * Do words lie over the thing? Shorter rows, or two instead of three.
   * Is each row whole at the end of its picture, before the camera leaves?
4. **Preview, and wait.** `film.py F preview` in the background, then `mix.py F preview`, `$MFS check P --video F/out/preview.mp4`, and look at frames of the MP4 itself. Two or three minutes for each second of film: tell them how long before you start. Everything drawn is kept; a change in one world draws only that world again.
   The check may name a second at the door with many light changes: that is the camera going through the bright edges of the letters once, not a flash. Look at it; say so if they ask.
5. **Final, only after their yes in their own words:** `film.py F final`, `mix.py F final`. The file is 4K (2160 x 3840). It is drawn 1440 wide and enlarged: say so. `final 2160` draws every point and takes more than twice as long.

## Sound

The music is one track from the library in both worlds: behind a wall in the first, open from the door on, its drop on the word. If the first thing falls, the music dies with it until the second picture. `"music": {"file": "..", "drop": seconds}` names another track and the second in it where it opens: listen, or look for the loudest rise. `"music": null` for none.
Every effect comes from the library and belongs to what is seen. `sounds.json` adds more.

## Limits

* A tall film only, and no speaker on screen. 8 to 40 seconds.
* Blender (`mfs setup --blender`), which style 24 uses too.
* Facts, prices and contacts only from the client.
