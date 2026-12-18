# Nabra — "One invitation" (20 s feature film, 1920×1080, 60 fps)

One Arabic invitation is translated, then rewritten for a **friend** and for a **new client**.
The three words that carry the meaning (dinner · Thursday · 7) stay violet and physically travel between versions; only the tone around them changes.

- `render/nabra_one_invitation_1080p60.mp4`: the delivered film (music + sound effects).
- `engine/script.js`: **edit here**: every word, name, colour and timing (seconds, 120 BPM grid).
- `engine/main.js`: the renderer (HTML canvas, `renderFrame(t)` draws second t; deterministic).
- `audio/score.py`: original music + sound effects; cues mirror `T` in `script.js`. `audio/stems/` contains separate music and effects tracks.
- `qc/`: contact sheet.

## Preview while editing
```sh
cd films/translator && python3 -m http.server 8000   # open http://localhost:8000/engine/index.html
# in the browser console: renderFrame(4.2)
```

## Rebuild
Needs Node + Playwright (Chromium), Python 3 + NumPy, FFmpeg.
```sh
cd films/translator/engine
node render.cjs ../render/picture.mp4 60              # picture, 1200 frames  (proxy: add "0 20 4")
node render.cjs --stills /some/dir 4.2 11.8           # single frames
cd .. && python3 audio/score.py audio/mix_raw.wav --stems audio/stems
ffmpeg -i audio/mix_raw.wav -af loudnorm=I=-14:TP=-1.5:print_format=json -f null -       # pass 1: read the measured values
ffmpeg -i render/picture.mp4 -i audio/mix_raw.wav -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=…:measured_TP=…:measured_LRA=…:measured_thresh=…:offset=…,aresample=48000" \
  -c:a aac -b:a 256k -movflags +faststart render/nabra_one_invitation_1080p60.mp4
```
If you change a time in `script.js`, change the matching cue in `audio/score.py`'s `T`.

## Timeline (s)
0.0 Arabic invitation, meaning words light → 0.45 translated to English · 1.8 recipient switch appears ·
3.5 **Friend**: rewrites into a casual bubble → 5.5 sent → 6.6 reply · 8.0 **New client**: rewrites into a formal email →
10.0 signed → 11.5 sent · 12.5 both versions side by side, the shared words pulse at 13.25 / 13.75 / 14.25 ·
16.5 the meaning words fly into the mark → 17.0 "Nabra" lock-up, held still from 18.4 to 20.0.

## Pace note
Every passage changes composition within 1–2 s; the only deliberate rest is the end lock-up (≈1.6 s still), plus a short music gap at 16.5–17.0 so the mark lands.
