# Style 36, two worlds (عالمين)

A film in two halves. The first is a world of grey paper, moved by hand: the trouble is told there, and every thing suffers what is said of it. Then the letters of one word tear out of the paper, light in the brand's colour falls through them, and the camera flies through the word into the other world: the same things, solid, shining and alive, and at the end the thing in the middle turns round and is the logo.

For a voice alone with a before and an after: a service that repairs something, an offer that changes the price, a launch, an agency, a clinic, 8 to 40 seconds. A speaker on camera is heard and not seen. Not for a list, a story without a turn, or the Quran.

The tool is in `door/` of this skill: `door/GUIDE.md` (read it before a film), `door/reference.md` (every key), `door/example/`. It needs Blender: `mfs setup --blender`, once, after asking (430 MB to load, 1.3 GB on disk).

## From the studio to the film

1. `$MFS new P --voice voice.mp3 --style door`, `$MFS analyze P`, `$MFS transcript P --script text.txt`. Then `$MFS add P logo.png --as logo`, and pictures of the product, cut out if possible, with `--as product`.
2. ```bash
   bash <this skill's folder>/scripts/door.sh P --colors "#main,#light"
   ```
   It writes `P/door`: the speech with the second of every word, the pictures, and a first `film.json` with the door and the things it has chosen; it prints the commands that follow.
3. **Direct it yourself**: steps 2 and 3 of the guide. The most important choice is the word that opens. Tell the person which one and why.
4. Preview in the background; say how long it takes (4 processors: 2 to 3 minutes for each second of film). Then `mix.py`, `$MFS check P`, frames of the MP4, show it, wait.
5. After their yes in their own words: the final in 4K. Say that it is drawn 1440 wide and enlarged, and how long it takes (about 9 times the preview).

## In the brief

```json
{"style": "door", "colors": "#7b3aec", "brand": "shown in place of a last line that only says the name", "door": {"word": "يعيش", "objects": [{"say": "المنتج", "photo": "shoe"}], "sound": "voice", "music": false}}
```

`word`: the door, if the person wants a certain one. `objects`, `sound` and `music` as in style 29.

## Asking for a good script

The style lives from its turn. If the script is still to be written: two or three short sentences of trouble, one word that turns, two of promise, the name. "محلك فارغ. المشكلة مو بالبضاعة. كلشي **يتغير**: صور وفيديو، والزبائن عندك. راسلنا اليوم."

## Changes

| They say | Do |
|---|---|
| Another word should open | `door` in `film.json`; the lines before and after move with it |
| Another thing, or another fate for it | `thing`, `does`, `on` |
| My product instead | `photo:<name>` |
| Another colour | `colors.main`: only the other world is drawn again |
| Without the pulse line | `"thread": false` |
| Other music | `music`, and take `music.json` away |
| A word is spelled wrong | `$MFS transcript`, `door.sh` again, and the row in `film.json` by hand |

`$MFS save P` keeps the plan, the photos and the voice in the `.mfs` file. After `$MFS open`, run `door.sh P` once and go on.
