---
name: on-your-marks
description: Turns a speech, podcast clip or talking head (or a script with no footage) into a film cut like a sports campaign - red, bone and black, the speaker cut out in a deep red room, huge slanted Arabic or English words behind the head, one silent line on black, sparks that become a runner, and a launch on the last words. 9:16 and 16:9, up to 4K. Use it when somebody names the style ("On Your Marks", "ستايل انطلق", "ستايل الحملة الرياضية") or wants a motivational, founder-story or launch reel with goosebumps, such as "ريل تحفيزي", "فيديو حماسي", "قصة نجاح", "إعلان نادي", "إطلاق منتج". Not for tutorials, lists, or product demos.
---

# On Your Marks

The whole frame is drawn by `theme/on-your-marks.js` from one `CONFIG`. Read `theme/THEME.md` for the idea, the shape of a
film and the do-nots, and the top of the `.js` for every scene and option. Talk to the person in their language; Arabic plain and short.

`SKILL` is this folder; `RENDER` is `node SKILL/render.cjs`. Run `bash SKILL/setup.sh` once. Work outside the repository.

## What it is for
When they ask what it can do, give this list in their language and ask which one they want.

| Use | Words on screen | Who or what runs |
|---|---|---|
| **Motivational reel** (ريل تحفيزي) | the doubt, then the order: "ابدأ اليوم" | the runner, or their own footage |
| **Founder or success story** (قصة نجاح) | where it began, the hardest line alone on black, what came of it | the founder cut out, the shop or workshop as `room` |
| **Podcast or speech clip** (مقطع بودكاست) | the speaker's strongest 20 to 40 seconds, in their own words | the speaker |
| **Gym, club, sportswear ad** (إعلان نادي) | the offer as `number`, the call as `launch` | the client's athletes |
| **Opening or launch teaser** (افتتاح أو إطلاق) | the date as `number`, the name on the last hit | the product or place as `photo` |
| **Season or campaign film** (رمضان، اليوم الوطني، بداية السنة) | one sentence spread over the film | people of the brand |
| **Course or event invitation** (دورة أو فعالية) | the question people ask themselves, then the date | the trainer |
| **YouTube or event opener**, 16:9 | the title as `behind` or `words` | any cut-out |

Lengths: 15 seconds (cover, speaker, silent line, launch), 30 (the template), 45 at most. Names, dates, prices, numbers and
results come from the client; leave a scene out when there is no fact for it. For a calm, funny or step-by-step film say so and offer another style.

## Order of work
1. **Style first.** If they gave footage and have not named this style, show the style choices and wait. Before a brand new
   film, send search words for references and two options (they upload one, or go without) and wait.
2. **Clean the speech.** Silences, repeats and retakes out (with `cut-silences`, `cut-mistakes` or the studio skill when they are there, else ffmpeg and word times from Whisper), a sensible
   order that keeps the meaning, the best sentence first. Get word times from the cleaned clip and correct the words by hand.
3. **Start the folder:** `bash SKILL/new.sh <new folder>` gives `index.html`, a working Arabic 9:16 film of 29 seconds.
   Every word in it is made up and its people are generated: replace all of them. Never present them as a customer or a real person.
4. **Cut the speaker out**, only the seconds shown:
   ```bash
   python3 -m venv ~/.cache/oym && ~/.cache/oym/bin/pip install -q "rembg[cpu]" pillow numpy     # once; brings a 170 MB model on first use
   cd <folder>; ~/.cache/oym/bin/python theme/frames.py talk.mp4 talk --cut --start 12 --seconds 6   # about 2 s a frame
   ```
   Paste the printed line into `media`, then set `headX`, `headY`. For 4K footage add `--width 2160`.
   **Look at the hair, hands and anything held, close up, next to the footage.** A halo, a missing finger or a hard edge is not
   acceptable: then show that line as `photo` with the same clip without `--cut`, which keeps the filmed picture whole.
5. **Write the scenes.** Three to five strong lines become big scenes, the rest captions. Each `on` and caption time is the
   second the word is heard. `words` on the line that turns the argument, `launch` on the last one, then 2 to 4 seconds more.
   Scene 0 is the cover: its words have `on: -1`, so the first frame is complete. Keep that, with the film's own hook.
   Words that are big on screen do not repeat in the captions.
6. **Look:** `RENDER index.html look.png --still 5.5` for each scene, then a sheet of the whole film.
   The words are drawn on a canvas, so the renderer cannot list them: read them in the picture.
7. **Preview:** `RENDER index.html preview.mp4`. Send it and wait for approval.
8. **Final:** the same with `--scale 2` gives 2160x3840, drawn at that size. Run it in the background: 29 seconds
   took 2 minutes at 1080, and 4K takes several times that. Film grain makes the files huge, so send a smaller copy:
   `ffmpeg -i preview.mp4 -c:v libx264 -preset veryfast -crf 24 -maxrate 12M -bufsize 24M -c:a copy -movflags +faststart send.mp4` (45M and 90M for 4K).

## Sound
- `theme/assets/on-your-marks-score.mp3` has its hits placed for the sample. Keep it only if the scene times stay.
- Otherwise `theme/assets/on-your-marks-music.mp3` (the same music without the hits) and effects from `sfx/` (`hit` on big words, `whoosh-fast` on cuts, `riser` before the launch,
  `reverse-swell` into the sparks, `stone-hit` at the end). Each is an `<audio preload="none" src data-start data-duration data-volume>` inside the stage.
- With a voice, mix first so the music steps back under it, then render with `--audio mix.wav`:
  ```bash
  ffmpeg -y -i voice.wav -i music.mp3 -filter_complex "[0]aresample=48000,apad,asplit[v][k];[1]aresample=48000,volume=0.8[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[d];[v][d]amix=inputs=2:normalize=0:duration=shortest,alimiter=limit=0.89:level=false" mix.wav
  ```

## Arabic
Write words in the order they are spoken; the first goes on the right. Four to six letters fill a frame best. Use ؟ and ، and
digits 0-9. **Check the dots.** In `behind`, `through` and `launch` a person stands in front of the word, and hidden dots make another word:
a leg over "اشتغل" read as "استغل". Choose a word that survives it, lower the person with `size`, move `x`, or in `through` move the word with `wordY`.
`captionY: 0.78` keeps captions clear of the buttons of Instagram and TikTok; leave them out during a `beside` scene in 9:16.

## Where it comes from
Theme `on-your-marks` of github.com/Aaryan6/ai-video-library, commit 7e0df62 (MIT, `LICENSE`), then changed here: Arabic
letters and order, drawing at 4K, `captionY`, the cover. Do not put the version from `npx` over it. Cairo and Anton: Open Font License.
