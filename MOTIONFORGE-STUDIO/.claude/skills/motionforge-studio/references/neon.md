# Style 33, the neon studio (نيون الاستوديو)

A studio in one colour, the brand's, with the light of a window on its wall. Every word comes on like a lamp: blue and out of focus, then white with a glow. The call hangs on a capsule of glass; the services drop out of one another as neon capsules with icons; the promise stands wide and heavy under a thin line; small cards tell the steps; the camera pushes in for the last call. Blurred glass things pass near the lens, and the cuts hide in a moment out of focus.

For an offer: an agency, a course, a clinic, a shop, an app. "Who is it for, what do you do, what do they get, write to us", 10 to 30 seconds. One speaker with room over the head, or a voice alone. A long story, a list of prices or many photographs belong elsewhere.

The tool is in `neon/` of this skill: `neon/GUIDE.md` (read it before writing a film), `neon/reference.md` (every option), `neon/example/` (a whole film).

## From the studio to the film

1. Footage: `$MFS new P clip.mp4`, correct the transcript, `$MFS tidy P`. A voice alone: `$MFS new P --voice voice.mp3 --style neon`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. Then `$MFS add P logo.png --as logo`, `$MFS add P photo.png --as product`.
2. ```bash
   bash <this skill's folder>/scripts/neon.sh P --colors "#main"
   ```
   It writes `P/neon`: the speech, the speaker as filmed with the mask, the pictures, music and sounds out of the library, and a first `reel.js`, and prints the commands that follow. The studio, the glass and the glow take the one colour.
3. **Direct it yourself**: steps 3 to 6 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 30` (4K) and `mix.py … final`.

## In the brief

```json
{"style": "neon", "colors": "#7b3aec",
 "neon": {"objects": [{"say": "التطبيق", "photo": "screen"}], "music": true}}
```

`objects`, `sound`, `music`, `mask` and `size` as in style 32. `clean`, `order` and `parts` as in `mfs edit`.

## Rules

* The speaker stays as filmed and where they were filmed: light of the colour falls on the room, softest on the person. The coloured studio is for a voice alone and for shots between, never a new place for a real person.
* No word touches them: with no free place the words are left out and the renderer says so (`wall:1` gives the line a shot of its own).
* A phone number, a handle, a price only from the client.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* The mask takes about 25 seconds of work for each second of film the first time: in the background.

## Changes

| They say | Do |
|---|---|
| Another colour | `main` in `settings.js` |
| I am hardly seen | fewer shots with `wall:1` |
| Bigger words | `size`, `big`; look whether they still find a place |
| Too much light | shorter lists; one `leak` in a film |
| The things distract | fewer `prop`, or only the one with `front:1` |
| A word is spelled wrong | `$MFS transcript`, then `neon.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts the film's scenes, photos and voice into the `.mfs` file; the pictures of the speaker are made again. After `$MFS open`, run `neon.sh P` once and go on.
