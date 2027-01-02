# Style 37, paper collage (كولاج ورقي)

A scrapbook made by hand: engravings out of old books, cut out with a white scissor edge, on torn paper; titles of letters cut out of newspapers; a caption whose spoken word turns red; below it a dark panel with the headline, one large number, the source of the picture and a timeline. Every scene is a sheet of paper that slides over the last one.

For a true story, science, history, "هل تعلم", the past of a product, told by a voice in 15 to 40 seconds. Style 30 is louder and faster (flat colours, photographs, a change every half second), style 31 darker and deeper. Is a speaker to be seen, offer another style. Upright only.

The kit is in `oldbook/` of this skill: `oldbook/SKILL.md` (`GUIDE.md` in the packed skill). Read "Make a new video" and "What makes it good" before a film. The kit also works alone, without the studio: `new.sh`, as it says there.

## From the studio to the film

1. As for every film without footage: script, voice, search words and the two choices. `$MFS new P --voice voice.mp3 --style oldbook`, `$MFS analyze P`, `$MFS transcript P --script script.txt`. `$MFS add P logo.png --as logo`, `$MFS add P photo.png --as product`.
2. ```bash
   bash <this skill's folder>/scripts/oldbook.sh P --colors "#main,#second"
   ```
   It writes `P/oldbook` with a first plan: `script.json` (lines, captions, panel, sounds), `art.json` (pictures), `video.js` (a scene for each line), and prints the commands that follow. The voice stays whole and every word has its second, also in the person's own recording. Without colours: cream, red, blue and ochre.
3. **Now make it yourself.** The draft has a plain disc where a picture belongs. Find an old engraving for every line (`find_art.py`), cut it out in `art.json`, give it a move in `video.js` that does what the line says. A client's product is in `art.json` already, in its own colours.
4. The panel: `number` and `sub` hold a number that is said or proved, `from` the real book and year of the picture. The draft only counts the scenes. Nothing to put there: `"panel": false`.
5. `bash build.sh check 0,2,4`, look, repair; `bash build.sh` in the background; `$MFS check P` and its picture; show it, and wait.
6. After their yes in their own words: `bash build.sh 4k`, then `$MFS check P --video P/oldbook/out/final.mp4`.

## script.json in a studio folder

* All `say` lines together are the spoken words in their order, no word more or less; `...` is where the caption changes. Move words between lines freely, a line is a scene.
* `caption` is what is seen, one string for each part of `say`. With as many words as the part has, the spoken one turns red.
* `music`: a track of `sounds/music.json`, `own` (the client's, `music.wav`) or `none` (the voice has its music in it). Choose the track for what the film says.
* `loop`: the first picture slides in again at the end. Off when the film closes with a logo.

## In the brief

```json
{"style": "oldbook", "colors": "#7b3aec,#f6b01e", "headline": "first title",
 "oldbook": {"objects": [{"say": "الساعة", "photo": "watch"}], "sound": "voice", "music": "detective-noir", "panel": true}}
```

## Rules

* Facts that two good sources agree on. The source in the panel is the real one.
* Old books and CC0 only; no photo of a living person.
* Not for a recitation of the Quran: the studio refuses it. Style 23.
* The mfs check warns that the first title comes before it is said: that is meant, the first frame is the thumbnail.

## Changes

| They say | Do |
|---|---|
| Another picture | its entry in `art.json`, `make_art.py` |
| Another font or colour of a title | another `seed` in `ransom()` |
| Without the panel below | `"panel": false` |
| Calmer, louder, other music | `music`, `music_db`, `sfx_db` in `script.json` |
| A word is spelled wrong | `caption` in `script.json`; if it was heard wrong, `$MFS transcript` and the same word in `say` |

`$MFS save P` puts plan, photos and voice into the `.mfs` file. After `$MFS open`, run `oldbook.sh P` once and go on.
