# What reel.js can say

The picture is 1080 x 1920; `CX`, `CY` are its middle. `x`, `y` of a layer are its middle in these pixels at depth 0. `z` is depth: 0 is the plane of the picture, more is nearer, `-2300` is far. `END` is the length. The last line is `start(END);`.

## Time

`w(2,'word')`: second at which line 2 says it; `w(2,'word',1)` its second time. `lineEnd(2)`. `L[2]` start of the line.

## Scene and camera

`scene(t0,t1,{bg, cam, ap, look, haze, enter, step})`: everything after it stands in it, until the next `scene`.

* `ap`: how strongly depth goes out of focus (34; 0 = all sharp). `haze:['#colour',.13]`: distance fades into that colour.
* `look`: `sat gain con bloom dust dcol vg` or a function of the second.
* `enter`: `{kind:'iris'|'ink'|'sheet', d, at:[x,y], glow}`; without it a cut. `step:15` lets the scene move in 15 pictures a second, like stop motion.
* `cam`: function of the second: `x y` shift, `d` distance (1500 = the picture exactly, less is closer), `r` roll, `yaw`, `tilt`, `b` blur, `f` depth in focus.

`pull({t,from,to,k,drift,leave})` makes that function: from `from` to `to` in one breath (`k` higher is quicker), then `drift` per second, and in the last moment before `leave.t` off again. Two of them and `cam:t=>t<hit?A(t):B(t)` are a jump cut.

`jolt(t,{look after it},a)`: white flash, bent picture, then the new look.

## Layers

`img('name',{x,y,z,w,rz,rx,ry})`: `img/name.png` or `.webp`, `w` = width at its depth.
`put(texture,{...})`: painted ones: `paint(w,h,k=>…)`, `glowTx(colour,strength)` (with `mode:'add'`), `wallTx(colour,{light})`, `page(…)`, `wordTx(…)`.

All layers: `al` opacity, `sat`, `gain`, `tint`, `blur`, `flat:1` always sharp, `t`/`t1` from and until, `in` seconds to fade in, `ord` higher is in front of everything, `mode:'mul'|'add'`, `ax ay` the point it turns around, `haze`, `sh` shadow strength with `sx sy sz sb`, `fn:(t,o)=>{o.y=…}` to change anything at any moment. Layers cover each other by `z`.

## Paper and window

`page({over,head:[lines],body,w,h,at:[x,y,w,h]})`: a page; `at` stays free of text for a photo. `marker(pageLayer,line,t,{c,d})`: highlighter from where reading begins.
`shape('jar',{h})`: `.mask` and `.line` of a cut-out's outline. `portal(scene,mask,{x,y,w,z,wide})`: that scene, still running, as a picture on the page (`mask` may be `null`). `portalStart(it)`: where the camera has to begin so that the change is not seen.

## Words

`word('…',{t,x,y,z,fs,face,col,max})`: out of the blur into place. Faces: `b` strong, `s` plain, `i` calligraphy, `r` book.
`tag('…',t,{x,y,z,bg,fs})`: name plate, in front of everything. `typed('…',t,{fs,cps})`: letter by letter; Arabic letters stay joined. `column([['word',t],…],{y,fs})`: a sentence word by word, read from the top. `keyhole(t,{…})`, `ring(x,y,r,t)`.

## Sound

`fx('thump',t,loudness)`, `S('deep',t,loudness)` (its loudest moment on `t`). Names: `camera click deep key pop snap suck swish thump tick toggle whoosh`. Library sounds: `sounds.json`; music: `music.json`; both explained at the top of `reel/scripts/mix.py`.
