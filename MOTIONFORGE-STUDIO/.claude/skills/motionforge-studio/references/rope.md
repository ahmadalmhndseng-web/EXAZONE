# Style 35, the rope (الحبل)

One rope holds the whole film together. It is tied when the film begins, opens on a word, draws a crown, is the rail of a train, crosses out a giant "no", and is tied again round the logo. Between its scenes statues, old portraits and towers in black and white act out each line on the brand's one colour, with one large word at a time.

For a voice alone: a poem, a song, a statement of pride, a brand that has something to say, 12 to 45 seconds. A speaker on camera is heard and not seen here. Prices, lists and a product to look at belong elsewhere.

The tool is in `rope/` of this skill: `rope/GUIDE.md` (read it before writing a film), `rope/reference.md` (every scene and option), `rope/example/` (a whole film with every scene once).

## From the studio to the film

1. `$MFS new P --voice voice.mp3 --style rope`, `$MFS analyze P`, `$MFS transcript P --script text.txt` (a line of the text for each line of the poem). Then `$MFS add P logo.png --as logo`, and old photographs or pictures of the client with `--as product`.
2. ```bash
   bash <this skill's folder>/scripts/rope.sh P --colors "#main"
   ```
   It writes `P/rope`: the speech with the second of every word, the pictures, and a first `reel.js` whose scenes are chosen by what each line speaks of; it prints the commands that follow.
3. **Direct it yourself**: steps 2 to 4 of the guide.
4. `render.mjs … preview`, `mix.py`, `check.py`, then `$MFS check P` and its picture (`references/check.md`), look at frames of the MP4, show it, and wait.
5. After their yes in their own words: `render.mjs … final 2 60` (4K, 60 pictures a second) and `mix.py … final`.

## In the brief

```json
{"style": "rope", "colors": "#7b3aec", "rope": {"objects": [{"say": "جدي", "photo": "old"}], "sound": "whole", "music": false}}
```

`objects`, `sound` and `music` as in style 29.

## Rules

* **A recording that has music already gets no other under it.** `mfs rope` notices and says so. If they want library music instead, their voice must first be taken out of theirs: ask, because it costs some of its quality.
* The effects are those of the ways from one scene into the next, about one for each line. No heap of small ones on every word.
* A poem's words are the poet's: ask about each word you did not hear clearly before the final version.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* The statues, the officer and the crowd are pictures of nobody in particular. The client's own people only from photographs the client sent.

## Changes

| They say | Do |
|---|---|
| Another colour | `main` in `settings.js` |
| Another picture for a line | another scene in `reel.js`; what each is for stands in the guide |
| The words are not with the voice | every second out of `say(…)` and `w(…)`, none by ear |
| Only my voice and its music | take `music.json` and `sounds.json` away; the sounds between scenes stay |
| No sounds at all | `CUES.length=0;` as the last line before `start(END)` |
| A word is spelled wrong | `$MFS transcript`, then `rope.sh` again: `reel.js` is kept, the words in it are corrected by hand |

`$MFS save P` puts the film's scenes, photos and voice into the `.mfs` file. After `$MFS open`, run `rope.sh P` once and go on.
