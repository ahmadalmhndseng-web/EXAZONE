---
name: code-film
description: Build a finished promo or explainer film entirely in code: a canvas or Three.js scene captured frame-exactly with Playwright, piped to FFmpeg, with an original synthesised score, sound effects, credits and an editable source folder. Use for "اعمل فيلم/إعلان/موشن بالكود", a feature or launch film for an app or product, a 3D ad (clinic, map, product), a 9:16 reel or 16:9 film with Arabic or English text, or to rebuild or revise one of the films under films/.
---

# Code film: a film made in code, from the brief to the final file

The same pipeline behind `films/tabarak`, `films/translator`, `films/talabatey` and `films/eclipse`.
Every frame is drawn by a deterministic function `renderFrame(t)`. Frames are captured exactly at 60 fps, the music and sound effects are synthesised from scratch, and everything can be edited and rebuilt.

## 0. Before you start
- Read the brief and pin down: duration, format (16:9 at 1920×1080, or 9:16 at 1080×1920), language, audience, and what has to be shown.
- **Do not invent the client's real details.** No invented name, logo, face or location. If they are missing, use a placeholder clearly labelled as a concept, and say so in the credits.
- When the client asks for an approval stage, stop after the plan and storyboard.
- For geographic data, use OpenStreetMap (Overpass) with an explicit User-Agent and credit "OpenStreetMap contributors (ODbL)".
- Check the environment: `node`, `require('playwright')`, `ffmpeg`, `python3` with `numpy`. Install nothing without approval.

## 1. Story structure (before any code)
- Write one sentence for the idea, then split it into short headlines (1–5 words each), with **one place to read** on screen.
- The first 2 seconds must start with action specific to the subject, never an empty title.
- Choose **one visual rule** and develop it. Example from the translator film: the meaning words stay violet and physically travel between versions.
- Put the timings on a beat grid (120 BPM means one beat = 0.5 s), and make the main events land on beats.
- End on a still frame for 1–1.5 s with the name or logo.

## 2. Folder layout
```
films/<name>/
  engine/index.html     # 1920×1080 or 1080×1920 stage, @font-face, <canvas id="c">
  engine/script.js      # all words, colours, names and times (T) — the file the client edits
  engine/main.js        # drawing: window.renderFrame(t), window.META={dur}, window.ready=true
  engine/render.cjs     # frame-exact capture → ffmpeg
  engine/fonts/         # fonts + their OFL licences
  audio/score.py        # music + sound effects, cues copied from T
  audio/stems/          # music.wav, sfx.wav
  render/<final>.mp4
  qc/contact.png
  README.md  CREDITS.md  .gitignore (render/picture.mp4, audio/mix_raw.wav)
```
- Copy `render.cjs` from `films/translator/engine/render.cjs`. For portrait, change the viewport to 1080×1920. If the root package.json has `"type": "module"`, keep the `.cjs` extension.
- **Three.js** (3D): see `films/tabarak/engine`. Use the importmap pointing at `node_modules/three`, and add `--use-angle=swiftshader` to the Chromium flags.
- **Canvas 2D** (UI, text, motion graphics): see `films/translator/engine/main.js`. It has a word layout engine, word-by-word morphs between two versions of a text, pills, and boxes with rounded corners and tails.

## 3. Rules for main.js
- A pure function of time: no `Date.now()`, no randomness without a fixed seed, no stored state between frames, except values you can recompute.
- Easing helpers: `seg(t,a,b)`, `ease`, `eout`, `eio`, `back`. Each element gets its own start, its own fastest point and its own arrival.
- Text: the font must be loaded with `document.fonts.load` before `ready`. For Arabic, use Tajawal and measure the words before drawing. Draw each word on its own and mirror the positions for RTL.
- Entering or changing text: fade in plus a 14px rise plus a blur from 6px to 0, over about 0.3 s.
- Readable sizes: a central line has visible ink of about 5–8% of the frame height. Check the frame at phone size.

## 4. Render
```sh
cd films/<name>/engine
node render.cjs --stills /scratch/dir 0.3 4 8 12      # quick stills
node render.cjs ../render/picture.mp4 60 0 <dur> 4     # fast proxy (one frame in 4)
node render.cjs ../render/picture.mp4 60               # final
```
- Run the long render in the background and follow its log. Canvas costs about 0.16–0.2 s per frame; Three.js about 0.25 s per frame.
- Review a contact sheet before the final render. Fix any word overlap, text cut off at the edges, colours that run together, or a stretch with no change.

## 5. Music and sound effects (audio/score.py)
- Synthesise with numpy (plucks, keys, pads, bass, kick, claps, hats, shakers) plus effects (ticks, clicks, whoosh, pop, chime, paper, thump). Do not use any music you lack rights to.
- Copy `T` from script.js to the top of score.py so every sound lands on its frame. Change the texture and instruments when the scene changes (for example, casual vs formal).
- Leave a short silence before the main landing (the logo).
- Loudness: an RMS target, then a soft limiter (`.78*tanh(x/.78)`), then two-pass loudnorm:
```sh
python3 audio/score.py audio/mix_raw.wav --stems audio/stems
ffmpeg -i audio/mix_raw.wav -af loudnorm=I=-14:TP=-1.5:print_format=json -f null -   # read the measured_* values
ffmpeg -i render/picture.mp4 -i audio/mix_raw.wav -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=..:measured_TP=..:measured_LRA=..:measured_thresh=..:offset=..,aresample=48000" \
  -c:a aac -b:a 256k -movflags +faststart render/<final>.mp4
```
- Target: −14 LUFS (±0.5) and a true peak below −1 dBTP.

## 6. Checks on the final file
```sh
ffprobe -v error -count_frames -show_entries stream=nb_read_frames:format=duration -of compact out.mp4   # frames = dur×60
ffmpeg -i out.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E " I:| Peak:"
ffmpeg -i out.mp4 -vf "select='not(mod(n\,60))',scale=384:216,tile=5x4" -frames:v 1 qc/contact.png
```
- Check the colour tags (bt709), the dimensions, the frame count, that the audio is present, and that the ending is still.
- Pull single frames from the moments of change (morphs and transitions) and inspect them.
- Be honest about what you could not check: if you did not watch it in motion or listen, say so.

## 7. Delivery
- `README.md`: what the film is, the edit file (script.js), the rebuild commands, and a timeline in seconds.
- `CREDITS.md`: the source of every element (original / OSM / fonts and their licences), what is a placeholder or concept, and the limits.
- Commit and push to the working branch, then send the MP4 and the contact sheet with SendUserFile.
- At the end, list what is still needed from the client: logo, real name, colours, photos with consent, contact details.

## Common mistakes and fixes
| Symptom | Fix |
| --- | --- |
| `require is not defined` | Rename render.js to render.cjs |
| Arabic text wraps unexpectedly | Measure the width (measureText) and raise maxW or lower the size |
| Words squeeze together while a card moves | A plain move with no change of text: no stagger and no arc |
| Washed-out text on a 3D card | `MeshBasicMaterial({map, toneMapped:false})` |
| The 3D floor looks grey despite a dark colour | scene.environment adds a reflection: use `MeshLambertMaterial` |
| Ribbons invisible in Three.js | `side: THREE.DoubleSide` |
| Overpass 406 | Add `-A "map-research-script/1.0"` |
| True peak above −1 | A soft limiter before loudnorm; let loudnorm work in dynamic mode |
