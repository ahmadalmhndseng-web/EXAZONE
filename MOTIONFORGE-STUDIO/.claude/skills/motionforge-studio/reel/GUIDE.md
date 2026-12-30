# The cinematic reel

One sentence becomes a film of real objects: photographed, cut out, lit from one side, floating in one strong colour with a word as tall as a third of the screen.
You write `reel.js`; the engine draws it. The user does not read code: describe what is on the screen, never the functions.

Every option is in `reference.md`. `example/reel-en.js` with `example/words-en.js` is a sample of two scenes that needs no photos.

Commands stand here in short: `reel.sh` prints them in full, with the studio's Python (`$PY`), this folder (`$REEL/scripts/…`) and the folder of the film (`$F`).

## What makes it look expensive

Hold every scene against these five. They matter more than any effect.

1. **Every line gets its own scene.** The picture changes when the idea changes.
2. **One main colour per scene**, plus white, cream or black. Two or three colours for the whole film: the brand's.
3. **Real photographs, cut out.** No icons, no emoji, no stock office people.
4. **Depth.** Something behind the large word and something in front of it. The light moves slowly over the objects.
5. **Timing.** A word is up when it is heard, an object lands on the word it belongs to.

And one more: **the object means the line, it does not illustrate the noun.** "He left the video after two seconds" is a shoe walking out past a ticking clock, not a picture of a telephone.

## The steps

**1. The voice.** `scripts/reel.sh P` (in the skill's folder) has written the lines, the second of every word, the music and a first `reel.js`. Read `P/reel/script.txt` and the notes: the numbers of the lines are the numbers in `reel.js`.

**2. The plan.** One row for each line: the object that stands for the idea, what it does on which word, the main colour, the one large word. No two scenes alike. For a new film show it in words and wait for a yes; for a preview the person has already asked for, go on.

**3. Photos.** `photos.py F find "desk lamp"` makes a sheet of candidates: look at it. The whole object must be in the picture, nothing leaning on it, nobody holding it. `photos.py F get lamp=<id>` saves it. The client's own product comes from the project (`mfs add P photo.jpg --as product`) and is worth more than anything found.

* The search looks at the names of things in a shop's list: use plain nouns ("wall clock", "loafers", "tripod"). Nothing fits? Another object for the idea, a picture from the person, or one you paint with `paint()`.
* A link from elsewhere only when its licence allows this use. Note it in `photos/credits.txt`.

**4. Cut out.** `cutout.py F`, then open `img/_check.jpg`: missing parts, left background, holes. One is wrong? Another photo.

* **No brand names of others.** Look at every object at full size. A print goes with `wipe.py F ball .29,.42,.45,.14`; one over a seam or an edge needs another photo.
* Never alter the client's own product or its label.

**5. Build.** Scene by scene in `reel.js`; look after each one with `render.mjs F sheet <from> <to>`, then go through the whole film with sheets about 0.4 s apart, closer around every change.

**6. Look at your frames.** One yes, and it is corrected before anybody sees it:

* Does anything cover a word that should be read? Does the small line touch the large word? Slanted Arabic climbs: leave 1.1 times its size above the base line of the large word.
* Are the dots of the first and last letters there?
* Is anything cut off, or nearer than 60 px to the edge without a reason?
* Is the screen almost empty for longer than half a second?
* Is an old scene still visible under the new one?
* Does anything move evenly, or stop dead? Is a scene still for more than two seconds?
* Does a silhouette look like something else, a person for example?
* Is a word up before it is spoken?

**7. Preview, and wait.**

```bash
node render.mjs F info && node render.mjs F preview && python mix.py F preview && python check.py F
```

`draft` in place of `preview` is half size and three times as fast, while scenes still change. After a small change `preview 11.5 14` draws only these seconds again. `check.py` lists jumps, empty and still moments: look at each (a camera flash is a jump that is meant). Look at frames of `out/preview.mp4` itself. Then show it. You cannot hear: ask the person to listen once.

**8. Final, only after they approved the last preview in their own words:**

```bash
node render.mjs F final 2 30 && python mix.py F final   # 4K; final 1 would be only 1080
```

`final 2 30` is 2160 x 3840 with 30 pictures a second; leave the 30 out for 60. It needs about 3 GB of free disk for 30 seconds. Photos should be about as wide in pixels as twice their `w`, or they are soft.

## Feedback

Change only what they named and keep the rest as it was. "Make it better": ask what they see and where, or offer two concrete changes. For a small correction show the same second before and after.

## With the film

Is an object from `photos/credits.txt` in it? Then the caption names the source, one line: `Photos of objects: Amazon Berkeley Objects, CC BY 4.0`. The licence asks for it. Tell the person when you send the film.
