# Swiss Chronometer (director prompt 13)

A 10-second, 1080x1920, 60fps silent loop. `timing.json` holds the clock, `film.js` draws any frame with `renderAt(t)`.

```sh
npm install
npm run check      # each frame must match: direct jump, after scrubbing, and played in order
npm run render     # writes out/swiss-chronometer.mp4
python3 qa.py      # format, loop seam, colour, frozen or black frames (needs NumPy)
```

Needs Node 22, FFmpeg and Playwright with Chromium. Open `index.html` through a local server to preview, or add `?t=4.2` for one frame.

GSAP trap: in `fromTo`, a property that appears only in `from` is not applied again after a rewind. Repeat it in `to`.
