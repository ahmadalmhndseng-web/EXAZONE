# scene.js, field by field

Coordinates: tall is 720x1280, wide 1280x720, square 960x960. y grows downwards. Feet stand at 1118 (tall), 690 (wide), 890 (square). A person at `size: 1` is 690 high and about 240 wide.

```js
var SCENE = {
  frame: 'tall',                    // tall | wide | square
  seconds: 12,                      // only to change the length, or for a silent film
  paper: 'cream',                   // any colour name from draw.js, or '#hex'
  cast: { ... }, shots: [ ... ], beats: [ ... ], things: [ ... ], words: [ ... ], sounds: [ ... ],
  captions: { size: 60, y: 250, color: 'ink' },   // or false
  poses: { ... },                   // your own poses
  lines: [['ana', .5, 1.9, 'Hi there']],          // who, starts, ends, words: instead of a recording
};
```
Everything is optional except what the film uses.

## Time

Anywhere a time is asked for: seconds, or `'@2'` (line 2 starts), `'@2.end'`, `'@2:word'` (that word starts, written as in the line), `'end'` (last line is over), each with `+0.2` or `-0.1`. Lines are numbered in the order they are spoken, narrator included.

## cast

`name: { look and place }`. Use as many as you like, or none. Someone who has a line but is not in the cast is a voice only (a narrator).

- `shirt`: yellow, orange, teal, blue, purple, red, green, pink, white, black, or `[fill, shade]`
- `skin`: paper, light, tan, brown, dark, or `[skin, shade, eye white]`
- `top`: none, beanie, tuft, bun, bob, or the name of a drawing in art.js (0,0 is the middle of the head, which is 107 in radius); `topColor: [fill, shade]`
- `glasses: true`; `chest: 'tie'` and `face: 'beard'` name drawings that move with the body or the head
- `at`: x, or `[x, y]` of the feet; `size`; `faces: 'left' | 'right'`; `sit: true`; `layer` (0 is normal)
- `draw: 'phone'` makes it a creature drawn in art.js, `tall` is its height (so captions stay clear of it)

With no `at`, people are spread out evenly, get smaller when there are more, and face the middle.

## shots

`[{ from, back, show, view, to, over, place, paper }]`. Each one is a hard cut. With no `shots` there is one.

- `back`: a drawing for the place. `show`: who is in it (default everyone).
- `view: [x, y, zoom]`: what is in the middle and how close. `to: [x, y, zoom]` drifts there during the shot, or within `over` seconds.
- `place: { ana: { at, size, faces } }`: where someone stands in this shot. Every shot puts people back at their place, so repeat it after a walk if needed.

## beats

`[who, when, pose, mood, { more }]`

**Poses:** rest, point, hips, shrug, ask, lean, scold, fold, chuckle, laugh, cheer, wave, think, facepalm, hold, show, type, phone, slump. All work facing either way, standing, sitting or walking.

**Moods:** neutral, happy, wild, curious, thinking, sly, smug, waiting, proud, shock, worried, annoyed, angry, suspicious, tired, asleep, sad, laugh.

**More:**
- `go: 400` or `[x, y]`: walk there; `over: 1.2` seconds, otherwise a normal pace. Start outside the picture (`at: -130`) to walk in. Walk in `rest` for swinging arms, or in any other pose
- `faces: 'left'`: turn round. While walking, people face where they go unless you say otherwise
- `sit: true` until `sit: false`. The seat is 109 above the ground at size 1. Draw a chair, or put a table in front
- `look: 'up' | 'down' | 'back' | 'viewer' | 'ahead'`: where big eyes point

For a creature the pose is any word you like; its drawing decides what to do with it.

## things

`[{ art, at, size, turn, from, to, in, out, hold, path, behind, layer, ...anything else }]`

- `art` names a drawing. Any extra field is handed to it: `{ art: 'sign', text: 'SALE' }` arrives as `s.text`.
- `in`: pop (default), drop, left, right, none. No `from` means it is there from the start. `out: 'none'` for no closing pop.
- `hold: 'ana'` puts it in the front hand, `'ana.back'` in the other, `'ana.head'` on top of the head; `at` is then a nudge.
- `path: [[when, x, y, turn, size], ...]` moves it.
- In front of people unless `behind: true` or a `layer` (behind is -10, people 0, things 10).

## words

`[{ text, at, size, color, turn, from, to }]`: big hand lettering, `\n` for a new line.

## sounds

`[{ at: '@3:snooze', file: 'sfx/pop.mp3', vol: 0.4 }]`. Music is a sound at 0 with a low `vol`, long enough for the film. They are in the rendered video, not in the page preview.

## poses

```js
poses: { salute: { like: 'rest', far: [[228,720],[300,700],[250,520]], fh: ['flat', -150, 1], farTop: true } }
```
Drawn facing right, around x = 178; mirrored by the engine. Give only what differs from `like`:
- `near` / `far`: shoulder end, elbow, wrist of the arm at the back edge / front edge of the body
- `nh` / `fh`: `[hand, angle, 1 or -1 to flip]`; hands: rest, splay, point, open, cup, flat, fist, hip
- `head: [x, y, tilt]` (rest is `[167, 529, 0]`); `legs`: two of `[hip, knee, ankle, foot angle]`
- `nearS` / `farS`: sleeves. Copy `UP_NEAR` / `UP_FAR` from poses.js for arms above the shoulder
- `farTop: true` draws the front arm over the face

## A recording

Put the voices in `audio.m4a` next to `index.html`, and the word times in `words.js`. Any speech-to-text tool with word timestamps (Whisper, for example) gives you these.
```js
var WORDS = { duration: 6.2, lines: [
  { who: 'ana', text: 'Is it over?', start: 0.4, end: 1.5, words: [['Is', 0.4, 0.6], ['it', 0.6, 0.8], ['over?', 0.8, 1.5]] },
] };
```
Then remove `lines` from the scene. Without a recording, `lines` gives the same acting with estimated word times, and the film is silent.
