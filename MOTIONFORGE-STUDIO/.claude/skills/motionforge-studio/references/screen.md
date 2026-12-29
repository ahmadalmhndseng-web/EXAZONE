# Style 26, the screen (مونتاج الشاشة)

"I gave Claude this clip and said: edit it." A real 3D monitor, laptop or television stands in a room. On its screen the film is being edited:
the speaker cut out, every phrase with a scene of its own, the chat with Claude, the timeline filling up, the raw clip beside it. The camera
flies into the screen on the strongest word.

The tool is in `screen/` of this skill. Its full guide, with everything a scene can hold, is `screen/GUIDE.md` (in the repository `screen/SKILL.md`):
read its steps 4, 5 and 6 before writing a film. `screen/cloud/CLOUD.md` says what is different on Linux.

## From the studio to the screen

The studio does what comes before, so nothing is heard, corrected or cut twice.

1. As for every style: `$MFS analyze`, the words corrected, `$MFS tidy`, the menu picture (this style is number 26 on it), and the person's choice.
2. The best 15 to 25 seconds, one whole idea. Keep only these lines in the plan and `$MFS tidy P --load` it. Is the speech longer? Send two or three such parts in words, your favourite first, and let them choose.
3. ```bash
   bash <this skill's folder>/scripts/screen.sh P
   ```
   It writes the tidied speech as one clip with the second of every word (`mfs screen`) and makes the work folder `P/screen` ready. It prints the numbers of the words and the true seconds, filmed and left: the chat on the screen may say these and no others.
4. In the same message ask for two things, with `screen/cloud/choices.jpg`: one number out of 12 (screen and room), and the speaker in colour or in black and white.
5. ```bash
   cd P/screen && node montage.mjs cut film --words 0-LAST --keep-pauses --color
   ```
   `--keep-pauses`, because the studio has already taken the silences out. About ten seconds of work for each second of film: in the background. Look at `film/shots.jpg`.
6. Write `film/film.js`: steps 4 and 5 of the guide, the example in `example/film.js`. Eight to fourteen scenes, each a picture of what is meant, in the dialect of the person.
7. `node montage.mjs check film`, look at the frames, correct, three to five rounds.
8. `node montage.mjs video film` in the background (`--draft` while scenes still change). Look at frames of the MP4 itself, send it, and wait.

## What the person asked for holds here too

* **The head never touches the words.** Where the footage shows a cut edge (an arm that leaves the picture), draw the speaker as wide as the poster with the body running out below. The recipe is in `CLOUD.md`, step 3.
* Hair, hands and what they hold look as filmed. `MONTAGE_FINE=1` in front of `cut` is slower and cleaner.
* What the speaker says is not changed, and no number is invented: a bar or a count only when it was said.
* **Final only after they approved the last preview in their own words**: keep the preview (`cp film/video.mp4 film/preview.mp4`), then `node montage.mjs video film --4k`, and send `film/video.mp4`.
* The device is a CC BY model: send the caption with its line from `screen/CREDITS.md`.

## Changes

| They say | Do |
|---|---|
| The fourth scene is weak | another picture in `film.js`, not other colours; `check`, a new preview |
| On a laptop, another room | `screen` and `room` in `film.js` |
| Another sentence, shorter, another order | the plan with `$MFS tidy`, then `screen.sh` and `cut` again; the numbers of the words change, so go through every scene |
| A word is spelled wrong | `film/words.json`, same number of lines; before the film is written better in `$MFS transcript` |

`$MFS save P` puts the film of the screen into the `.mfs` file as well (scenes, words, cut-outs). After `$MFS open`, run `screen.sh P` once and go on.
