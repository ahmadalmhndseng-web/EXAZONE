# Style 32, the documentary room (غرفة الوثائقي)

One room without a cut: black and white and close, back in a second while the lamp comes on. Things light up on their word with a gold ring. A map with real borders, or a dark table, comes down out of the lens over the speaker; a country lights up, a gold line runs from city to city, a red ring puts out the lights; the camera flies through it back into the room. The last sentence comes word by word, one word in gold, drawn long and pulled together.

For one speaker with something to tell (a book, a place, a history, how something began, why it matters), or a voice alone, 15 to 45 seconds. Its darker relative with old files is style 31. A cheerful offer or a list of prices belongs elsewhere.

The tool is in `room/` of this skill: `room/GUIDE.md` (read it before writing a film), `room/reference.md` (every option), `room/example/` (a whole film).

## From the studio to the film

1. Footage: `$MFS new P clip.mp4`, correct the transcript, `$MFS tidy P`. A voice alone: `$MFS new P --voice voice.mp3 --style room`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. Then `$MFS add P logo.png --as logo`, `$MFS add P photo.jpg --as product`.
2. ```bash
   bash <this skill's folder>/scripts/room.sh P --colors "#main"
   ```
   It writes `P/room`: the speech, the speaker as filmed with the mask, the pictures, music, and a first `reel.js`, and prints the commands that follow. The colour is that of the country on the map; gold and red stay.
3. **Direct it yourself**: steps 3 to 6 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K) and `mix.py … final`.

## In the brief

```json
{"style": "room", "colors": "#d97b2c",
 "room": {"objects": [{"say": "الكتاب", "photo": "book"}], "mask": "quick", "music": true}}
```

`objects`, `sound` and `music` as in styles 29 to 31. `mask`: `quick` when nothing stands behind the speaker. `clean`, `order` and `parts` as in `mfs edit`.

## Rules

* The speaker stays as filmed and where they were filmed. No word touches them: with no free place the words are left out and the renderer says so.
* Borders are those of Natural Earth; where they are disputed, ask the client first.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* The mask takes about 25 seconds of work for each second of film the first time, a preview about 6 on four processors: in the background.

## Changes

| They say | Do |
|---|---|
| Too dark | `mood` lower (.5) |
| I am hardly seen | fewer layers, shorter ones |
| The map is too fast | the layer earlier and longer, fewer camera keys |
| Other colours | `land` in `settings.js` |
| Bigger words | `size`, `big`; look whether they still find a place |
| A word is spelled wrong | `$MFS transcript`, then `room.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts the film's scenes, photos and voice into the `.mfs` file; the pictures of the speaker are made again. After `$MFS open`, run `room.sh P` once and go on.
