# Style 34, glass and neon (زجاج ونيون)

The speaker stays in their own room, and the room takes the light of the brand's one colour. The words are built into it: the name of the thing large in the colour; a light word whose long line runs behind the head, every letter beside it; panes of glass from the corners with a word standing in them; a white capsule that grows out of a dot; a list under a round head of glass; a circle that rises with the last words on its rim. Straight cuts, far and near in turn, and one cut that turns the colours of the room round for three pictures.

For a speaker in a shop or an office who shows a product, counts its sizes and prices, and says where to come: 10 to 45 seconds. A voice alone works too. A face that fills the whole picture, a slow story or many photographs belong elsewhere.

The tool is in `glass/` of this skill: `glass/GUIDE.md` (read it before writing a film, its four fixed rules above all), `glass/reference.md` (every option), `glass/example/` (a whole film).

## From the studio to the film

1. Footage: `$MFS new P clip.mp4`, correct the transcript, `$MFS tidy P`. A voice alone: `$MFS new P --voice voice.mp3 --style glass`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. Then `$MFS add P logo.png --as logo`, `$MFS add P photo.png --as product`.
2. ```bash
   bash <this skill's folder>/scripts/glass.sh P --colors "#main"
   ```
   It writes `P/glass`: the speech cut together with the pictures, the speaker as filmed with the mask, music and sounds out of the library, and a first `reel.js`, and prints the commands that follow.
3. **Direct it yourself**: steps 2 to 4 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K) and `mix.py … final`.

## In the brief

```json
{"style": "glass", "colors": "#7b3aec",
 "glass": {"objects": [{"say": "التطبيق", "photo": "screen"}], "music": true}}
```

`objects`, `sound`, `music`, `mask` and `size` as in style 32. `clean`, `order` and `parts` as in `mfs edit`.

## Rules

* The sound under the pictures is `voice/all.wav` and nothing else: the recording as filmed runs behind the lips.
* The speaker stays as filmed: hair, hands and what they hold. Light and colour fall on the room.
* No word touches them; a piece without a free place is left out and the renderer says so.
* A phone number, a handle, a price only from the client.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* The mask takes about 25 seconds of work for each second of film the first time: in the background.

## Changes

| They say | Do |
|---|---|
| Another colour | `main` in `settings.js` |
| The words are not with the speech | the seconds must come from `w(…)`, and the sound from `voice/all.wav` |
| The word is not behind the head | a `close` shot, a shorter word that joins |
| Without the flash | take `flash:1` out |
| Too many pieces | make some of them a `caption` |
| A word is spelled wrong | `$MFS transcript`, then `glass.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts the film's scenes, photos and voice into the `.mfs` file; the pictures of the speaker are made again. After `$MFS open`, run `glass.sh P` once and go on.
