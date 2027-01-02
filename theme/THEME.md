# On Your Marks

## In one line
A speech cut like a sports campaign: a red room, bone-white cut-out people, huge slanted type, and one runner who gets ready while the speaker talks and breaks out on the last line.

## The rule that makes it work
The pictures do not illustrate each sentence. They tell one second story, a start: hands on the line, the wait, the launch. The speaker's argument and the runner's body reach the same moment together. If a shot fits a single word but not that story, leave it out.

The second rule is silence. The music goes almost silent for the line that matters, and that line sits alone on black. The launch hits harder because nothing came right before it.

## Look
| Thing | Value |
|---|---|
| Red | `#FF4214`. Full frames, the room behind the speaker, one word per phrase |
| Bone | `#FFEFD5`. People, type, bright photos |
| Black | `#0B0909`. Shadows, type on red, the silent line |
| Tones | `mono` bone and black, `ink` red and black, `sun` red burning to bone. Every picture is one of these |
| Type | Anton in capitals, leaning back about 4 degrees, stretched to fill its space |
| Captions | the same type at 104 px, one word at a time as it is heard, at most one word in red |
| Finish | film grain, dark corners, an orange flare and a small camera kick on each cut |

## Shape of a film
The sample is 29 seconds at 120 beats per minute.

| Second | What happens | Scene |
|---|---|---|
| 0 to 1 | fingers on the start line, already moving | `photo` |
| 1 to 5 | the speaker, then two words behind the head | `speaker`, `behind` |
| 5 to 9 | the doubt beside the face, then a number | `beside`, `number` |
| 9 to 13 | the runner is set. Music falls away | `photo`, getting darker |
| 13 to 15.5 | the line that matters, on black, in silence | `words` |
| 17 to 21 | sparks with no shape slowly become a runner | `sparks` |
| 21 to 24.5 | the real person, a word, then a held breath | `over`, `through`, `photo` |
| 25 | the launch, on the biggest hit in the music | `launch` |
| 27 to 29.4 | half-second shots, a foot lands, black | `photo` |

For another subject keep the shape and change the body: a swimmer on the block, a climber chalking up, a hand over a keyboard.

## With a real speaker
1. Get word times first (Whisper). Every big word and caption appears at the second it is heard, never before.
2. Cut the speaker out: `python frames.py talk.mp4 talk --cut --start 12 --seconds 6`. Put the line it prints into `CONFIG.media`. Cut out only the seconds you show. Check that nobody behind the speaker is left in the cut-out. If the clip looks grey, add `contrast: 0.6, light: 0.5` to it.
3. Use the same clip without `--cut` as `room`, or a dark, blurred photo of the place. It goes deep red either way.
4. Set `headX` and `headY` to where the head is in the cut-out, from 0 to 1. Zooms and words are placed around it.
5. Pick three to five lines for the big scenes. The rest are captions.
6. Move each `at` to your speech. Put `words` on the sentence that turns the argument and `launch` on the last one.
7. Let the film run 2 to 4 seconds after the last word. Ending on the word throws away the launch.

## Sound
- `assets/on-your-marks-score.mp3` is the music with hits already placed for the sample. It fits only if you keep these scene times.
- For your own timing use `music/on-your-marks.mp3` and sounds from `sfx/synth/`: `hit` for big words, `whoosh-fast` on cuts, `reverse-swell` into the sparks, `stone-hit` for the last foot.
- Under a voice, keep the music about 8 dB lower and let it rise in the gaps. Lower it again for the word on the launch.

## Make your own
```html
<link rel="stylesheet" href="themes/styles/on-your-marks/theme.css" />
<div id="stage" class="oym-stage" data-composition-id="my-film" data-start="0" data-duration="5" data-width="1080" data-height="1920"></div>
<script src="assets/vendor/gsap.min.js"></script>
<script src="themes/styles/on-your-marks/on-your-marks.js"></script>
<script>
  const tl = gsap.timeline({ paused: true });
  OYM.run(document.getElementById("stage"), tl, {
    duration: 5,
    media: { me: "me-cutout.webp", room: "room.jpg" },
    scenes: [
      { at: 0, type: "behind", cut: "me", headX: 0.5, headY: 0.25, words: ["SHIP", "IT"], on: [0.1, 0.5] },
      { at: 2.5, type: "words", words: ["TODAY."], on: [2.8] },
    ],
    captions: [],
  });
  window.__timelines = { "my-film": tl };
</script>
```

- The stage size sets the shape. `1920x1080` and `1080x1920` both work, and the words move to fit.
- Every scene and option is listed at the top of `on-your-marks.js`.
- For `sparks` with your own person, run `python points.py person.webp my-points.js` and load that file in place of `assets/front-points.js`.

## Arabic (added here, not in the original theme)
- Write Arabic words in `words`, `lines`, `word` and `captions` in the order they are spoken. The player sets them in Cairo Black and puts the first word on the right.
- Words of 4 to 6 letters fill the frame best. Shorter ones are kept in proportion instead of being stretched.
- The theme does not hold GSAP. Load `gsap.min.js` from the library's `assets/vendor/`.
- Running `npx ai-video-library add` again overwrites these changes.

## Do not
- Add a second accent colour, or leave a photo in its own colours.
- Put a big word over eyes or a mouth.
- Show crowds, trophies or finish lines. This style is about starting.
- Use all the effects in one shot. One move per cut is enough.
- Put words on screen that the speaker did not say.

## About the preview
The speaker, the runner, the audience and the words are made up. The pictures are generated. Replace them with your own, or with footage you have the right to use.
