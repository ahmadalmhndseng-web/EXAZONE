# Writing reel.js

The screen is 1080 x 1920 (tall) or 1920 x 1080 (wide), set in `settings.js`. `x, y` is the centre of a layer, `w` its width. Times are seconds from the start. Later or higher `ord` is in front.

## Time
| | |
|---|---|
| `L[n]` | when voice line n starts. `lineEnd(n)` is when it ends |
| `w(n,'word')` | when line n says that word. `w(n,'word',1)` is the second time it says it |
| `window.GAPS={3:.6}` in settings.js | adds a pause of .6 s before line 3. Only with one sound file for each line: from the studio the voice is one piece (`at` in words.js) and keeps its own pauses |

End the file with `start(END)`; about 1.2 s after the last word is right.

## Scenes
```js
use(scene(t0, t1, {g0:'#fbc23c', g1:'#ee9d0f', cam:[[t,x,y,zoom,turn], ...]}));
```
`g0` is the colour in the light, `g1` at the edge: keep them close. Everything you add next belongs to this scene and fades out at `t1`.
Set `t1` to 0.2 s before the next scene starts, so the old one is gone first. Start scenes about 0.2 s before their first word.
Camera pattern: arrive (zoom 1.12 to 1), settle within 1.3 s, then creep to 1.04 until the scene ends. A small turn (.02) helps now and then.

## Layers
```js
img('king', {x:540, y:1200, w:420, t:w(2,'goal')-.1, ord:10, z:.1})      // a photo from img/, with depth and moving light
text([['goal.', w(2,'goal')]], {cls:'i', fs:480, x:540, y:760, col:'#e3212b', ord:4, z:-.3})
say(2, 'First comes the', {fs:78, x:540, y:330, col:'#1f1c1b'})          // each word appears when it is heard
typed('Ask me 3 questions', {y:500, fs:80, t:3.2})                       // types itself, with key sounds
put(note('LABEL','a paper note',{w:640}), {x,y,w:460,rot:-.06,t})        // paper card
put(paint(800,600,k=>{ ...canvas drawing... }), {x,y,w,t})               // anything you draw yourself
disc('#ffffff','#c9d3f5', {x,y,w:860,t})                                 // soft ball or circle behind an object
rule('#d5643f', x, y, width, t, {th:14})                                 // line that grows: underline or strike
```
| `cls` | Latin | Arabic | For |
|---|---|---|---|
| `b` | Inter bold | Tajawal bold | the small line |
| `h` | Inter black | Tajawal black | a huge word, hard and plain |
| `i` | Instrument italic | Aref Ruqaa, written with a pen | a huge word with feeling |
| `r` | Instrument italic | Rakkas, poster letters | a huge word, playful |

Good mix: a small `b` line, then one huge `i` or `h` word. Small text 58 to 112, huge word 260 to 560. `max:900` makes a line smaller until it fits. `al:'l'` or `al:'r'` sets a line from its left or right edge at `x`.

### Arabic
A line with Arabic runs from the right, its letters stay joined and its full stops stand where they belong: write the words as they are spoken, in order. `w(3,'القيمة')` also finds «القيمه» and «ألقيمة»: spelling of alef, taa marbuta and dots does not matter. Paper cards, typing and lines that grow start from the right by themselves. When you draw text in `paint()`, set `k.direction='rtl'`.

| Option | Meaning | Start with |
|---|---|---|
| `t`, `x1` | appears, leaves (default: end of scene) | |
| `d`, `pop` | seconds to arrive, size it starts from | .7, .7 |
| `z` | depth: below 0 far, above 0 near. Moves more or less with the camera | -.4 to .3 |
| `rot`, `r0` | angle, extra angle while arriving | small |
| `turn` | how far a photo turns with its depth picture | 1 to 2 |
| `gloss` | 0 stone, 1 metal or glass | |
| `sh`, `sx`, `sy`, `sb` | shadow strength, offset, softness | .42 |
| `drift`, `sway` | slow floating. 0 for things that stand on something | 7 |
| `blur` | out of focus, for far or very near things | 0 to 6 |
| `fade` | fades the bottom of a photo out at this y, for busts and hands that are cut off | |
| `lit`, `tint`, `glow` | brightness, colour multiply, colour wash | |
| `rx`, `ry` | tilt in space, for cards | .1 to .3 |
| `rad` | rounded corners | |
| `fl:1` | mirror | |
| `fn:(t,o)=>{}` | change anything per picture: `o.x`, `o.y`, `o.w`, `o.rot`, `o.al` ... | |

## Movement
- Something heavy lands on a word: appear at `T=w(n,'word')-.38` with `d:.01, pop:1, drift:0`, and `fn:(t,o)=>{o.y+=drop(t,T)}`. Sound: `fx('click',T+.38,1.4)`.
- Move between points: `const k=io((t-T)/.8); o.x=mix(300,760,k)`. `io` eases in and out, `out` arrives fast and settles. Never move with plain `t*speed`, except things that fall or float by.
- Several things: start them .12 to .28 s apart.
- `mix(a,b,k)`, `cl(x)` (0 to 1), `sm(x)` (soft step).

## Sound
`fx(sound, second, loudness, pan)`: `pop` appears · `whoosh` scene change or fast move · `click` lands · `tick` small steps, clocks, counting · `key` typing · `camera` a picture is taken. Give most things that arrive a sound, on the exact moment. Pan -.5 to .5 by where it is.

## If something is wrong
- `line 2 has no word ...`: use the words exactly as they stand in words.js (numbers are written out, "1" becomes "one").
- An object is soft: its photo is too small. It needs about `w` x `zoom` pixels, twice that for 4K.
- A tall object runs into the words: `mh:740` limits its height.
- A round thing with writing on it (clock, coin) looks bent: `turn:.25`.
- A layer never shows: check `t`, that it is in the right scene, and that `ord` is not behind something.
- Letters nearly touch the edge: make `fs` smaller. Keep 60 px free on both sides.
