# Style 30, documentary clippings (قصاصات وثائقية)

The look of popular explainer and history reels: photographs, old paintings and engravings cut out on bold colour with a turning sun, snap zooms, a camera shutter, prints that fall away, flashes, words on strips. Something lands on a spoken word every half second.

For a surprising fact, history, science, news, "how does it work", the story of a shop or a product, told by a voice in 15 to 60 seconds. Style 29 is its calm sister: one costly object and one huge word per line. Do they want to be seen themselves, offer another style.

The tool is in `clippings/` of this skill: `clippings/GUIDE.md` (read it before writing a film), `clippings/style.md` (how the look is built), `clippings/reference.md` (every option), `clippings/CREDITS.md`.

## From the studio to the film

1. As for every film without footage: script, voice, search words and the two choices. `$MFS new P --voice voice.mp3 --style clippings`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. With footage: `$MFS tidy P` first. `$MFS add P logo.png --as logo`, `$MFS add P photo.jpg --as product`.
2. ```bash
   bash <this skill's folder>/scripts/clippings.sh P --colors "#main,#second"
   ```
   It writes `P/clippings`: the voice in lines with the second of every word, the pictures, music, and a first `reel.js`. It prints the commands that follow, ready to use. Without colours: orange, blue, navy and cream.
3. Pictures and cut-outs, then **write the scenes yourself**: in the first draft things only stand there. Steps 3 to 6 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K, 30 pictures a second like the preview; without the 30 it draws 60 and takes twice as long) and `mix.py … final`.

## In the brief

```json
{"style": "clippings", "colors": "#ff7426,#1d3f8c",
 "clippings": {"objects": [{"say": "القمر", "photo": "moon"}], "sound": "voice", "music": true}}
```

The same three as in style 29: `objects` puts a picture on the line where the word is said; `sound`: `whole` keeps a recording that has its own music; a track of the client is added with `--as music`.

## Rules

* Facts, numbers and dates: from the client, or checked in two sources, and estimates are called so. Nothing invented.
* Pictures from the archive are public domain or CC0; `photos/credits.txt` keeps the list. Things from the open collection (`photos.py`) are named in the caption.
* No channel's name, logo or music, and no real person shown doing what they did not do.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* A preview takes about 12 seconds of work for each second of film: in the background.

## Changes

| They say | Do |
|---|---|
| Feels like slides | more shots on words, a closer and a wider one in turn |
| Too fast, too much | take out shots, then `neg` and `shutter` |
| Another picture | `archive.py` or `photos.py`, `cutout.py F name`, its name in `reel.js` |
| A word is spelled wrong | `$MFS transcript`, then `clippings.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts scenes, photos and voice into the `.mfs` file. After `$MFS open`, run `clippings.sh P` once and go on.
