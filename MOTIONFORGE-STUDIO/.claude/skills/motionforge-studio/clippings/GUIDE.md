# The clippings film

You are the editor, the animator and the sound designer. Real photographs, old paintings and engravings are cut out on bold colour and **act the line out**, and the picture changes on the words.
Describe to the user what is on screen, never functions or file names.

`style.md`: how the look is built. `reference.md`: what you can write. `example/reel-ar.js` is a whole film of 17 seconds with all the moves in use (`words-ar.js`, `img/`), `example/reel-en.js` the original it comes from: read one in full before the first film.

Commands stand here in short: `clippings.sh` prints them in full, with the studio's Python (`$PY`), the tools shared with style 29 (`$REEL/scripts/…`), those of this style (`$CLIP/scripts/…`) and the folder of the film (`$F`).

## The one rule

**Something happens all the time.** A big change (zoom, cut, flash, shutter) lands on a spoken word every 0.5 to 0.8 seconds, and between changes the camera keeps creeping, figures breathe, a sun turns behind them.
A cut-out that slides in from the side and stops is a slide show, and it is the most common way to get this wrong.

## The steps

**1. The story.** 35 to 60 words for 15 to 20 seconds. The strangest true sentence first. Check every fact in two good sources and tell the person which ones are estimates. The client's own script and facts stay theirs: ask about a number, never add one.

**2. The voice.** `clippings.sh P` has written the lines, the second of every word, music and a first `reel.js`: shots, strips and changes on their words, and a circle where a picture is missing. The numbers of the lines in `script.txt` are the numbers in `reel.js`.

**3. The shot list.** One row for each scene: the words, the real object that acts them out, the colour of the ground, the big move and the word it lands on, how the scene ends. Six to ten scenes in 15 seconds. No two neighbours with the same colour or the same move.

**4. Pictures.** In this order: the client's own, then

* `archive.py F find "octopus engraving" "old map Baghdad"`: paintings, engravings, maps and museum photos from Wikimedia Commons, public domain and CC0 only. Look at `photos/_candidates.jpg`, then `archive.py F get octopus "Exact file name.jpg"`. 2000 px or more. If the site is blocked the tool says so: the person can allow it in the settings of the environment.
* If Wikimedia is blocked: Smithsonian Open Access lies on `smithsonian-open-access.s3-us-west-2.amazonaws.com`. Records are in `metadata/edan/<fsg|nmah|chndm|saam>/00.txt` to `ff.txt` (one JSON a line; take only pictures whose `usage.access` is `CC0`), pictures in `media/<fs|nmah|chsdm|saam>/<idsId>.jpg`: old paintings, astrolabes, clocks, drawings and casts of hands.
* `photos.py F find "wall clock"` of style 29: photographs of single things on white. Named in the caption of the film.
* What does not exist as a photo (a ruler, a thread, a magnifier, a beam) is painted with `paint`.

Then `cutout.py F`, and look closely at `img/_check.jpg`. A print of another brand is taken off with `wipe.py`.

**5. The first scene.** Write only scene one, look at it with `sheet`, correct it. Then the others at that level. Sheets of the whole film 0.3 s apart, closer around every cut:

```
node render.mjs F sheet 0 4 12          # 12 pictures from second 0 to 4
node render.mjs F sheet 0.3,0.5,2.9     # exactly these seconds
node render.mjs F stills 2.9            # one full picture
```

**6. Look at your pictures.** One yes, and it is corrected before anybody sees it:

* Is a face, or the object the line is about, covered by words or another thing?
* Do two strips overlap, or is an old word still there when the next one lands?
* **Read the strips from top to bottom, as a viewer does: is it the order of the sentence?** When the next word goes to the top, the one at the bottom must be gone.
* Does a strip touch the edge? 40 px stay free, the top 220 and the bottom 160.
* Is a word up before it is spoken? Are the dots of its letters there?
* Is the edge of a picture or an empty corner visible after a zoom?
* **Music that holds attention:** write `music.json` with pieces of the library's tracks (`templates/library/music`, notes in its `manifest.json`): a build up to the first big picture, silence for a moment where something stops, a drop on the reveal, a quiet stretch, another piece in the same key for the ending, its last hit after the last word. Put cuts on the beat of the track. `sounds.json` adds library sounds by name, each with its loudest moment on the second you give. Copies `sounds/swish-2.wav` and so on take turns. All of it is explained at the top of `reel/scripts/mix.py`; run `mix.py` alone for a new sound on the same pictures.
* Do two scenes in a row look alike? Would the film still make sense with the sound off?
* Does the object do what the line says, or is it only standing there?

**7. Preview, and wait.**

```
node render.mjs F info && node render.mjs F preview && python mix.py F preview && python check.py F
```

`draft` in place of `preview` is half size and quicker. After a small change `preview 11.5 14` draws only these seconds again. `check.py` hears whether the voice is on time, and looks for still, empty and odd pictures, for too much flashing (more than six changes of light in a second can harm people: always correct it: a `neg` and a `shutter` need a second between them) and for how lively it is.
Look at `out/cuts.jpg` and at frames of `out/preview.mp4` itself. Then show it. You cannot hear: ask the person to listen once.

**8. Final, only after they approved the last preview in their own words:** `node render.mjs F final 2 30 && python mix.py F final`. 4K with 30 pictures a second (leave the 30 out for 60). It needs about 3 GB of free disk for 30 seconds.

**9. Pictures for a cover, only if they ask:** `render.mjs F thumbs 1.2,4.8` saves these seconds without words, large.

## Feedback

Change what they named, keep the rest. "It feels like slides": more zooms and cuts on words, not more objects. "Too much": take out shots first, then flashes.

## Limits

* A real person's face or words are not put into something they did not do or say. Historic paintings and portraits used for what they show are fine.
* This is a look, not a brand: never the logo, music, fonts or footage of a channel, and never a hint that it made the film.
