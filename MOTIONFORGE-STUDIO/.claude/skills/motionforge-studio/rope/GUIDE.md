# The rope

One idea carries the film: a rope. Everything it can be, it becomes. Whoever watches waits for what it does next, and at the end it is tied where the brand stands.
Describe to the user what is on screen, never functions or file names.

`reference.md`: what you can write. `example/reel.js`: every scene once, with a voice alone. Read it before the first film.
`rope.sh` prints the commands in full. The tools are shared: `$REEL/scripts/` (style 29) and `$CLIP/scripts/` (style 30).

## Four fixed rules

1. **The first scene is the knot, the last is the knot.** What was tied at the beginning is tied again at the end, round the logo if there is one.
2. **Every word and every event takes its second from `say(n)` and `w(n,'word')`.** The renderer prints `NOT ON A WORD` for one that comes when nothing is said: correct it.
3. **One picture for one line, and it shows what the line means.** Not decoration. No scene twice within a film, unless the line comes back.
4. **The way into a scene fits it, and no two alike follow each other.** Half of the changes are plain cuts on the word.

## The scenes, and what each is for

| Scene | Says | What happens on its word |
|---|---|---|
| `knot` | a problem, a secret, a beginning | it opens; the hands take the rope |
| `draw` | a decision, a home, love, growth, a question | the rope has drawn the crown, the house, the heart … |
| `point` | what others say, nobody, blame | the hands that point are blown away |
| `train` | the way, speed, leaving something behind | the wagon with that word comes loose |
| `tunnel` | the past, memories, years | old pictures fly by until the lens is through |
| `wall` | everybody, everywhere, "a part of me" | all the screens become one face |
| `nest` | family, roots, what was handed down | the people bow before him |
| `shadow` | becoming greater, the night, fear | the shadow has everything |
| `towers` | building, repairing, putting right | what leaned stands straight |
| `order` | "you", "go", "start", the call | the hand gives way to the heaped-up word |
| `no` | a refusal | the rope crosses it out |
| `tie` | the last sentence | the hands pull it tight |
| `logo` | who says it | the rope closes round it |

## The steps

1. **The speech and the draft.** `rope.sh P` writes the lines with the second of every word and a first `reel.js`. Its scenes are chosen by single words: a scaffold.
2. **Direct it.** For each line: what is the one thing it says, and which scene is that? On which word does it happen? Move the event there with `on`. Are the lines cut where the voice cuts them? `say(n,2,5)` shows only some words of a line.
3. **Look.** `sheet 0 6 24`, closer around every change:
   * Is a word on a face, or half out of the picture?
   * Two words at once? Only one scene after the other, one word after the other.
   * An empty picture for longer than a third of a second?
   * `check.py` names a second with too many light changes? If its seconds follow each other without a gap, it is one quick move across light and dark (a dark `tunnel` into a light `wall`): look at it, then put a calmer way in or another scene between. If they are apart, it flashes: take it out.
   * Client photographs in `tunnel` and `wall`: are the faces inside their frames?
4. **Sound.** `mfs rope` says whether the recording has music. If it has: nothing under it. If it has none: `music.json` is written from the library; listen to where its beat begins and let it fall on the first scene. The sounds of the ways in are there by themselves, quiet under the voice.
5. **Preview, and wait.** `render.mjs F info`, `preview`, `mix.py F preview`, `check.py F`. Look at frames of the MP4 itself. You cannot hear: ask the person to listen once.
6. **Final, only after their yes in their own words:** `render.mjs F final 2 60`, `mix.py F final`.

## Limits

* A tall film only, and no speaker on screen.
* Three to five seconds for `wall`, `nest` and `tunnel`: shorter, they are a blur.
* Facts, prices and contacts only from the client.
