# In a Claude Code cloud session (or any Linux computer)

Read this instead of steps 1, 2, 3 and 7 of `SKILL.md`. The person cannot open the tool's two pages there (they live on the
session's own computer), so everything they choose in a page is asked in the chat, with pictures. Steps 4, 5 and 6 stay as written.

**From a MotionForge Studio project** (the usual way: the speech is corrected and tidied there): `references/screen.md` of the studio skill,
whose `scripts/screen.sh` replaces steps 1 and 2 here.

**Speak the person's dialect.** The tool's own texts are Kuwaiti; in the film (`title`, `labels`, `idea`, `did`, `chat`) write the
dialect of the person or of the speaker. `labels: { up, raw, said, reply, busy }` changes the fixed ones.

1. **Work folder**, in the scratchpad or a git-ignored folder, never in the repository's tracked files (client footage stays out of git):
   `bash <this folder>/setup.sh <work>`. Nothing is downloaded: it uses the browser and FFmpeg already there. With MotionForge
   Studio in the repository, listening and the cut-out run on the studio's models. `MISSING` lines say what is not there.
   After a change in the skill run it again: videos already in the folder are kept.
2. **Listen:** `node montage.mjs listen clip.mp4 my-video --lang ar` (a bit over a second for each second of footage).
   The words of dialect speech come out rough. Show 2 or 3 parts of 12-25 seconds, each one whole idea that opens strongly, your
   favourite first, and let the person choose. The end of a part is the end of a sentence.
3. **Cut:** `node montage.mjs cut my-video --words A-B --color`. Ask first: speaker in colour (`--color`) or black and white (without it).
   About a third of a second for each frame, 25 frames a second: run it in the background for more than 15 seconds.
   `MONTAGE_FINE=1` in front is four times as slow and cleaner, for footage where a trace of the old room stays around the speaker.
   Then correct `words.json` and look at `shots.jpg`. **The head never covers the words.** Where the footage shows a straight cut edge
   (an arm that leaves the picture), do not raise `size`: draw the speaker as wide as the poster and let the body run out below, so the
   head stays under the text:
   `{ type: 'draw', draw(x, t, k) { const H = 1335; k.speaker(520, k.top + 24 + H, H); } }` (change 1335 until both edges are outside).
4. **Screen and room:** send `cloud/choices.jpg` (12 numbered looks) and ask for one number, before the video is made:

   |  | warm light | lamp | city at night | daylight |
   |---|---|---|---|---|
   | monitor | 1 | 2 | 3 | 4 |
   | laptop | 5 | 6 | 7 | 8 |
   | tv | 9 | 10 | 11 | 12 |

   Write it as `screen` (monitor / laptop / tv) and `room` (warm / lamp / city / day) in `film.js`, with `move: 'still'` or `'fly'` (it flies in from far away).
5. **Preview:** `node montage.mjs video my-video` in the background: 1080x1920 at 50 frames a second. On 4 processors about 40 seconds of work
   for each second of film. While scenes are still changing use `--draft` (about 10 seconds for each, 25 frames a second).
   Look at frames of the MP4 itself before showing it, send it, and wait.
6. **Final, only after the person approved the preview:** `node montage.mjs video my-video --4k` (2160x3840). It replaces `video.mp4`, so copy the preview first.

Say with the video: the device is CC BY, so its line from `CREDITS.md` goes in the caption (`move: 'photo'` needs no line);
and the clip must be the person's own or one they may publish.

## What was changed in this copy

From commit 74494d57 of github.com/abdulrahman-kwt/skills (MIT, see `LICENSE`), read in full before it was installed: it sends nothing out,
its pages answer this computer only. It lives inside the MotionForge Studio skill as style 26. Changed: `engine/prepare.mjs` and `montage.mjs` also use `engine/ears` and `engine/person` when
`setup.sh` made them, `video --4k` and `--draft`, one label in the example, and this folder. On a Mac everything works as the author wrote it.
