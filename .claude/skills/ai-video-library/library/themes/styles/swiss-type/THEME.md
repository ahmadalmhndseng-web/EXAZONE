# Swiss Type

## In one line
Type is the picture. Three flat grounds, one typeface, words as wide as the frame next to very small ones, and hard cuts on the beat.

## Palette
- `#F3F2ED` paper (`--sw-paper`)
- `#0E0E0E` ink (`--sw-ink`)
- `#17B457` the colour (`--sw-color`). Also good: `#FF5A1F`, `#FFC400`, `#FF8FC0`, `#4D7DFF`

One colour per video. It is either the whole ground or one small thing (a word, a full stop, the numbers), never something in between. Text on the colour is always ink.

## Typography
Inter Tight only, variable weight 100 to 900.

| Role | Class | Size | Tracking |
|---|---|---|---|
| Giant word | `.sw-big` with `SW.fit` | set to 968px wide, whatever font size that gives | -0.058em |
| Sentence | `.sw-big` | 206 to 330 | -0.058em |
| Point in a list | `.sw-mid` | 104 to 112 | -0.042em |
| Small text | `.sw-small` | 60 to 64 | -0.015 to -0.03em |

- Skip the sizes in between. The jump from giant to small is the style.
- Words across the full frame work best with three to five letters.
- Sentence case. No all caps.

## Layout
- Four columns of 270px. Giant words start at x 50, everything else at x 72.
- Everything is aligned left. Nothing is centred.
- Leave at least a third of the frame empty. The empty part should look chosen, so keep it in one piece.
- Keep the bottom 300px free for app buttons.

## Motion

| Move | Numbers |
|---|---|
| Column slide (`SW.slices`) | the word is cut along the four columns; they come from above and below in turn, 0.55s `expo.out`, 0.05s apart |
| Rise out of an edge (`SW.rise`) | 0.5s `expo.out`, hidden by a mask, no fade |
| Rule | drawn from the left, 0.45s `expo.out` |
| Weight | 100 to 900 in 0.2s, back in 0.4s |
| Shrink, push, turn | 0.6 to 0.7s `expo.inOut` |
| Full stop drop | 0.32s `power3.in`, waits 0.22s, floods in 0.62s `expo.in` |
| Word removed | struck out in 0.12s, dropped in 0.22s, next one 0.1s later |

Nothing fades and nothing bounces. A piece is hidden behind an edge or it is fully there.

## Transitions
- Default: hard cut on a beat, with a change of ground.
- At most once per video: the full stop floods the frame (`sw-dot-flood`).
- The first frame after a cut is already moving.

## Don't
- No second typeface, no second colour.
- No shadows, gradients, outlines, texture or rounded cards.
- No icons or emoji. If a word can't carry the point, change the word.
- No coloured strip on the edge of a block.
- No more than two giant words on screen at a time. A wall of one repeated word counts as one.

## Files
- [theme.css](theme.css): tokens and type roles
- [sw-kit.js](sw-kit.js): `SW.fit`, `SW.slices`, `SW.rise`, `SW.rule`, and `SW.scene.slam`, `weight`, `flood`, `cut`, `versus`, `rows`, `follow`
- [preview.html](preview.html): 22s at 120 BPM, all seven scenes, with music and effects
