# Match Cut

## In one line
Many real photos, a fraction of a second each, and in every one the round thing sits on the same spot at the same size.

A 19 second film in this look uses about 85 photos. With a few long shots it stops being a match cut, so collect a lot of pictures first.

## The one rule
Every photo's circle is centred at **x 540, y 860**. On screen its radius is 430 px (the files in `assets/round-photos` use 400, and the player scales them up a little so the slow turn never shows a corner). If one photo is 15 px off, the cut jumps and the effect is gone. Check a sheet of all photos with the circle drawn on top before you cut anything.

## Pictures
- Real photos only. No drawn shapes, no icons, no SVG.
- Look for rays, rings, spirals, or a dark hole in the middle. Those four pair with each other.
- 60 to 90 photos for 15 to 20 seconds. Repeat one only on purpose.
- Mix the worlds: small and huge, living and built, warm and cold. Two flowers in a row waste a cut.
- Keep it true. When the voice says "galaxies", every photo is a galaxy. A run from small to big stays in order of real size. Say it when a picture is a simulation.
- Free to use: `assets/round-photos` is CC0, public domain or NASA. For new ones try NASA images, iNaturalist (filter CC0), Wikimedia Commons (slowly, it blocks fast downloads) and the Cleveland Museum of Art. Write down the source of each photo as you save it, and read the credit line: a picture on NASA's site that says ESA/Hubble is CC BY 4.0 and needs a visible credit.

## Lining up new photos
1. `python tools/align.py ruler sheet.jpg photos/*.jpg` makes a sheet with a ruler.
2. Read off the centre and radius of each circle, in % of the longest side, into `photos.json`.
3. `python tools/align.py build photos.json out/` centres them, fills the edges, and gives them all the same light: about 40% grey inside the circle, dark outside.

That last part matters. Without it, a bright photo after a dark one flickers and hurts to watch. Never go under 4 frames per photo.

## Timing, at 30 frames a second
| Moment | Frames per photo |
|---|---|
| First photo, so the eye learns the shape | 9 to 20 |
| The photo a word names ("a city") | 12 to 16 |
| A run | 4 or 5 |
| Travelling outwards, calmer | 9 to 13 |
| The stop, in silence | 10 to 14 |

A new section always starts exactly on its word. Every photo turns slowly (24 degrees a second) and pushes in a little, at the same speed, so the movement carries on through the cuts. Things with an up side do not turn: cities, clocks, eyes, Earth.

## Signature moves
1. **The run** (`mc-circle-run`): the opening. One slow photo, then faster.
2. **Two halves** (`mc-half-and-half`): half a sunflower, half a sun. One side changes at a time.
3. **One colour** (`mc-one-colour`): everything turns the same gold and you can't tell a fungus from a star.
4. **Small to big** (`mc-small-to-big`): snowflake, flower, eye, clock, dome, crater, moon, sun, galaxy.
5. **The stop** (`mc-black-sun-stop`): the total eclipse, no sound at all, then an eye.
6. **Inside the pupil** (`mc-pupil-pictures`): the whole film replays in the black of an eye, and the last picture flies out. Make it the first picture of the video and the loop has no seam.

Use each move once.

## Type
Instrument Serif Italic, 92 px, warm white `#fffbf2`, one line of 2 to 5 words, baseline at y 1452. Words fade in and rise 10 px as they are spoken. Soft black glow behind them. No colour, no box, no second line.

## Script and voice
Short lines, 35 to 45 words in total. Name things, do not explain them, and let the last line turn to the viewer. Deep, slow voice with a real pause before that line.

## Sound
- One small camera click plus a tick on every cut, very quiet. In the small-to-big run the pitch falls as things grow. In two halves, pan the click to the side that changed.
- A deep hit on each section change, and a low drone about 9 dB under the voice. `music/deep-space-drone.mp3` was made for this.
- At the stop, cut everything: music, clicks and echo.

## Don't
- No long shots. Only the last eye may stay over a second, and only because the pictures inside it keep changing.
- No dissolves, whips or zoom transitions. The cut is the effect.
- No pictures that need reading: no text, faces, logos or screenshots.
- No white or bright backgrounds. They flash.
- No bouncing or coloured captions.
