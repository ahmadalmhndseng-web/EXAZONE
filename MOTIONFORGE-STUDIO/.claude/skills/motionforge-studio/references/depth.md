# Style 31, documentary in depth (وثائقي بعمق)

The look of documentary reels about a mystery or a case: the camera begins on a detail and falls back into a whole place made of layers, with lens blur and motion blur; the place turns out to be a photo in an old file, a marker goes over the line, words pile up in the dark, a circle of red light opens, a white jolt on the word that turns it, a keyhole at the end.

For a mystery, history, a case, the past of a thing, a shop or a brand, told by a voice in 12 to 40 seconds. Style 30 is its loud sister (bold flat colours, a change every half second), style 29 the calm one (one costly object and one word). Do they want to be seen themselves, offer another style.

The tool is in `depth/` of this skill: `depth/GUIDE.md` (read it before writing a film), `depth/reference.md` (every option), `depth/example/` (a whole film).

## From the studio to the film

1. As for every film without footage: script, voice, search words and the two choices. `$MFS new P --voice voice.mp3 --style depth`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. With footage: `$MFS tidy P` first. `$MFS add P logo.png --as logo`, `$MFS add P photo.jpg --as product`.
2. ```bash
   bash <this skill's folder>/scripts/depth.sh P --colors "#main,#second"
   ```
   It writes `P/depth`: the voice in lines with the second of every word, the pictures, music, and a first `reel.js`. It prints the commands that follow. The first colour is on name plates and the last light, the second is the marker. Without colours: red and yellow.
3. Pictures, then **build the worlds yourself**: in the draft each has only one thing in it. Steps 3 to 6 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K) and `mix.py … final`.

## In the brief

```json
{"style": "depth", "colors": "#d8232a,#ffe14a",
 "depth": {"objects": [{"say": "الجرة", "photo": "jar"}], "sound": "voice", "music": true}}
```

The same three as in styles 29 and 30.

## Rules

* Facts from the client or checked in two sources; what is disputed is called disputed in the film too. A model made for the film is called a reconstruction in the caption.
* No real person shown where they were not, no dead person, no real newspaper or authority as the author of the file.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* A preview takes about 40 seconds of work for each second of film: in the background.

## Changes

| They say | Do |
|---|---|
| Too calm | another jump in on a word (`cam` with two `pull`s) |
| Makes me dizzy | lower `k`, smaller `r`, less difference between `from.d` and `to.d` |
| Too dark | `wallTx` light, `gain`, a `glowTx` behind the thing |
| Another picture | `archive.py` or `photos.py`, `cutout.py F name`, its name in `reel.js` |
| A word is spelled wrong | `$MFS transcript`, then `depth.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts scenes, photos and voice into the `.mfs` file. After `$MFS open`, run `depth.sh P` once and go on.
