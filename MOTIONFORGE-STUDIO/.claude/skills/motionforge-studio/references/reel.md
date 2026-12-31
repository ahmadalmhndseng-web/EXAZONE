# Style 29, the cinematic reel (ريل سينمائي)

A voice alone becomes a film of real objects: photographed, cut out, with moving light and shadow, on one strong colour, with a word as tall as a third of the screen.
Each line has a scene and an object that means it: the price tag that falls away, the lamp that lights up on "idea", the shoe that walks out of the picture.

For a voice-over, a script, an advert of a service that cannot be filmed, or a product of which there are only photos. A speaker is heard and not seen here: do they want to be seen, offer another style.

The tool is in `reel/` of this skill: `reel/GUIDE.md` (read it before writing a film), `reel/reference.md` (every option), `reel/CREDITS.md`.

## From the studio to the reel

1. As for every film without footage: script, voice, search words and the two choices. `$MFS new P --voice voice.mp3 --style reel`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. With footage: `$MFS tidy P` first. The logo and the client's pictures: `$MFS add P logo.png --as logo`, `$MFS add P photo.jpg --as product`.
2. ```bash
   bash <this skill's folder>/scripts/reel.sh P --colors "#main,#second"
   ```
   It writes `P/reel`: the voice in lines with the second of every word, the pictures, music, and a first `reel.js` with a scene for every line. It prints the commands that follow, ready to use.
3. Photos and cut-outs, then **write the scenes yourself**: the first draft is only a layout. Steps 2 to 6 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K, 30 pictures a second like the preview; without the 30 it draws 60 and takes twice as long) and `mix.py … final`.

## In the brief

```json
{"style": "reel", "colors": "#7c3aec,#fbc23c",
 "reel": {"objects": [{"say": "القهوة", "photo": "cup"}], "sound": "voice", "music": true}}
```

`objects` puts a picture on the line where the word is said. `sound`: `whole` keeps a recording that has its own music as it is; left out, the studio hears it by itself. A track of the client: `$MFS add P track.mp3 --as music`.

## Rules

* No other brand's name on an object; the client's product stays as it was photographed.
* No price, number or offer that was not said.
* Objects from the open collection are named in the caption (`photos/credits.txt`).
* Not for a recitation of the Quran: the studio refuses it. Style 23 shows the text from the mushaf.
* About two seconds of work for each second of film in the draft and eight in the preview, far more in 4K: in the background.

## Changes

| They say | Do |
|---|---|
| Another object in the third scene | `photos.py find`, `get`, `cutout.py F name`, its name in `reel.js` |
| Other colours | the constants at the top of `reel.js` |
| A word is spelled wrong | `$MFS transcript`, then `reel.sh` again: `reel.js` is kept, the words in it are corrected by hand |
| Another sentence, shorter | the plan or the voice, then `reel.sh`; line numbers change, so go through every scene |
| Other music | `music.wav` or `music.mp3` in `P/reel`; music in pieces and sounds from the library: `music.json` and `sounds.json`, see the top of `reel/scripts/mix.py` |

`$MFS save P` puts the film's scenes, photos and voice into the `.mfs` file. After `$MFS open`, run `reel.sh P` once and go on.
