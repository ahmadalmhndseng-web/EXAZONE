# Writing reel.js

The screen is 1080 x 1920 (tall) or 1920 x 1080 (wide), set in `settings.js` by the studio; `W`, `H`, `CX`, `CY` hold its size and centre. `x, y` is the centre of a layer, `w` its width, times are seconds from the start. Higher `ord` is in front. End the file with `start(END)`, about 1.5 s after the last word.

## Time
| | |
|---|---|
| `w(1,'moon')`, `w(1,'القمر')` | the second line 1 says it, in any Arabic spelling. `w(1,'the',1)` is the second time it says it |
| `wds(1,'is leaving us')` | `[[word, second], ...]` for `bar` and `say2`. `{after: second}` skips earlier matches |
| `L[n]`, `lineEnd(n)` | when line n starts and ends |

Start pictures .02 to .05 s before their word: `const mi=w(1,'mirrors')-.05;`

## Scenes and shots
```js
sc(t0, t1, {g0:'#ff8a3a', g1:'#a22a12', lp:[540,760], beam:[.2,.12,.05]}, [
  [0,    800, 560, 3.3, {fz:1.7, k:4, vz:-.10}],           // second, x, y, zoom: starts very close
  [1.05, 540, 960, 1.0, {push:.36}],                       // eased zoom out over .36 s
  [1.60, 540, 960, 1.0, {fz:1.45, fr:.05, snd:'snap'}]]);  // cut that kicks: starts at 1.45x and settles
```
Everything added after `sc` belongs to that scene and disappears at `t1`. Let the next scene start exactly at `t1`.

| Scene option | |
|---|---|
| `g0`, `g1`, `lp` | ground colour in the light and at the edge, and where the light is |
| `beam`, `dcol` | colour of the slanted light and of the dust, 0 to 1 per channel. Keep `beam` under .2 |
| `vg`, `dots`, `dust`, `dirt` | dark corners .3, dot texture .12, dust .55, film specks .35 |

| Shot option | |
|---|---|
| `push` | seconds of eased movement from the last shot. Without it the shot is a cut |
| `fz`, `fx`, `fy`, `fr` | starts from this zoom factor, offset or turn and settles. `k` is how fast (4 slow, 9 quick) |
| `vz`, `vx`, `vy`, `vr` | the slow creep that never stops: zoom, pixels or turn per second. `vz:.05` is normal |
| `snd`, `g` | its sound and loudness. `snd:0` is silent. Cuts get `toggle`, pushes `swish` or `deep` by themselves |

`full(t0, t1, 'name', {u:.5, v:.3, z:1.4, o:{...scene options}, ...shot options})` fills the screen with one picture and looks at the spot `u,v` (0 to 1). It never shows the picture's edge.

## Layers
```js
img('buzz', {x:540, y:1010, w:760, t, ord:12, pop:1, d:.01, turn:1.1})   // cut-out with depth and moving light
flat('hand', {x:640, y:1330, w:1150, t, ord:12, sh:.5})                  // cut-out without depth, for drawings and paintings
put(paint(400,200, k=>{ ...canvas drawing... }), {x, y, w, t, ord})      // anything you paint
shape(400,200, k=>{...}, {x, y, w, ord})                                 // the same, no shadow, there from the start of the scene
rays(raysTx('rgba(255,236,190,.26)'), 540, 800, 2900, .22)               // turning sun: x, y, width, speed. Put one in most scenes
put(roundTx('#1d3f8c'), {x, y, w:1060, ord:2, z:-.15})                   // coloured circle behind the hero
put(glowTx(255,176,84), {x, y, w:600, sh:0, box:0, add:1})               // glow
gear(gearTx(18), x, y, w, speed)   ring: put(ringTx('#fff',16), {...})
```
`paint` and the `...Tx` makers are made once, outside of `fn`.

| Option | Meaning | Start with |
|---|---|---|
| `t`, `x1` | appears, leaves (default: end of scene). Leave `x1` out if not needed | |
| `d`, `pop` | seconds to arrive, size it starts from. `d:.01, pop:1` is simply there | .7, .7 |
| `max`, `mh` | words: made smaller until no wider than this (strips do it by themselves). Pictures: no higher than this | 970 |
| `z` | depth: below 0 far, above 0 near | -.3 to .2 |
| `rot`, `r0` | angle, extra angle while arriving | small |
| `sh`, `sx`, `sy`, `sb` | shadow strength, offset, softness. Painted shapes that are not rectangles need `box:0` | .45 |
| `drift`, `sway` | slow floating. 0 for things that stand on something | 5 |
| `turn`, `gloss` | how far a photo with depth turns; 0 stone, 1 metal | 1, 0 |
| `tint`, `lit`, `glow` | colour multiply `[r,g,b]`, brightness, colour wash `[r,g,b,amount]` | |
| `blur`, `add`, `al`, `fl:1` | out of focus, adds light, see-through, mirror | |
| `burn` | 0 to 1 burns the picture away like paper | |
| `b1`, `b2`, `bp` | bends a part: `b1:[u,v,radius,angle]` around the joint `bp:[u,v, u2,v2]`. Heads nod, arms lift | angle .05 |
| `wv` | makes arms or leaves wave: `[u,v,amount,phase]`, still at `u,v`. Give `phase` as `t*2` in `fn` | amount .02 |
| `fn:(t,o)=>{}` | change anything per picture: `o.x`, `o.y`, `o.w`, `o.rot`, `o.al`, `o.b1` ... | |

A figure that breathes: `fn:(t,o)=>{o.b1=[.5,.14,.34,.05*Math.sin(t*1.6)]; o.bp=[.5,.28,0,0]}`.
`RT('name')` is a picture's height divided by its width.

## Words
```js
bar(wds(1,'The Moon'), {y:330, fs:210, bg:'#ff7426', col:'#0a1738', x1:1.5})        // words on a strip that wipes in first
bar([['mirrors',mi]],  {y:330, fs:270, cls:'i', bg:NAVY, col:CREAM, t:mi-.02})        // one word
say2(wds(1,'it drifts'), {y:1690, fs:210, cls:'i', col:'#f1e6cf'})                   // free words, only on empty ground
```
`cls`: `r` serif (strips), `i` italic serif, `h` heavy sans, `b` bold sans; Arabic: `r` Markazi Text, `i` Aref Ruqaa, `h` and `b` Tajawal, chosen by the letters. Arabic goes from the right and the strip opens from there. Words stay sharp while the picture moves. A strip is about `fs * .42 * letters` wide; one over 970 is made smaller. Its middle stands at `y - .33*fs`.

## Changes and effects
```js
shutter(t)                                     // camera blades close and open, with the sound. The new scene starts at t
print(t-.05, t, {x:560, y:900, w:470, r:-.1, out:.4, dx:-300})   // the picture at t-.05 becomes a paper photo, waits `out` s, falls to dx
neg(t, '#ff9a3c')                              // black and white, negative, then a colour wash, with three sounds
vfx('white',t,.3)  vfx('soft',t,.7)  vfx('split',t,.8)  vfx('leak',t)   // flash, blur, colour split, light leak
pass('buzz', t, 1, {y:1500, w:1100})           // a dark blurred figure crosses close to the lens
circle(x, y, rx, ry, t, '#ff5a1f')             // hand-drawn circle that draws itself
beamLine(beamTx('#fff','#46ff82'), t=>[x,y], t=>[x2,y2], 30, t=>0, t=>(t-t0)/.12, {ord:14, add:.6})   // line between two moving points
counter(t=>value(t).toFixed(1)+' cm', t0, t1, {y:360, w:1080, cw:1000, ticks:12})   // text that changes, slowing ticks
roll(1900, 1969, t0, t1, {y:500})              // digits that roll like a meter
snap(t)                                        // the finished picture at second t as a texture for put()
```

## Movement helpers
`cl(x)` 0 to 1 · `mix(a,b,k)` · `lerp(t,a,b)` eased 0 to 1 between two seconds · `lin(t,a,b)` the same, even · `out(x)` fast then settles · `io(x)` slow, fast, slow · `hit(t,t0,k)` 1 at t0, then dies away · `drop(t,t0)` falls and lands at t0+.38.

## Sound
`S(sound, second, loudness, pan)` puts the loudest moment of the sound on that second. `fx(...)` starts it there instead; use that for `thump`, `tick`, `pop`, `click`, `key`, `whoosh`.
`toggle` small switch · `snap` crisp click · `swish` fast air · `deep` slow heavy air · `suck` rises into a hit · `camera` shutter · `thump` low hit · `tick` counting · `key` typing.
To use other sounds, replace the files in the reel's `sounds/` and update `PEAK` in its `engine/lib.js` if the loudest moment is elsewhere.

`music.json`: `{"start":45.6, "keys":[[0,0],[13.2,0],[15.5,-14]]}` starts 45.6 s into the track and changes loudness in dB at those seconds.

## If something is wrong
- `reel.js did not reach start()`: an error stopped the file. The line above names it, often a word that is not in the recording.
- A layer never shows: check `t`, the scene it was added after, `ord`, and that `x1` is not `undefined`.
- Zoomed out you see a hard edge: make the picture wider, or raise the zoom.
- Rendering is slow without a graphics card. Use `sheet` and `draft` while working.
