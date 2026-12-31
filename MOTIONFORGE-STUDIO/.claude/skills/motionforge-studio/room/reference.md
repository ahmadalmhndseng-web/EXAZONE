# What reel.js can write (style 32)

The picture is 1080 x 1920; x and y are places on it, CX and CY its middle for the camera. Seconds everywhere. `L[n]`: line n begins; `lineEnd(n)`; `w(n,'word')`: that word is said (`w(n,'word',1)`: its second time in the line). A film ends with `start(END)`.

## The room

| | |
|---|---|
| `stage({cam:[[t,x,y,zoom,turn],…]})` | The room. With footage it is the speaker, otherwise a library with a lamp. `pic:'name'`: a picture of `img/` instead, 1440 x 2560 or larger. `mood` 0 to 1 (.85): how dark the edges are. `lamp:[x,y]`: where the light stands. The camera eases by itself (a sixth value `'o'` brakes, `'i'` starts slowly, `'l'` even) and never shows the edge of the picture |
| `opening(t,{lamp,zoom})` | Black and white, close and soft; back in .95 s; the lamp and the colours at `lamp` (t + .4). Words of the first line wait for it |
| `thing(name,{on,x,y,w,…})` | A picture of `img/` lights up at `on`; y is its foot. `behind:1` stands behind the speaker, `red:1`, `turn`, `ring:0` without the ring, `off` when it leaves, `leave:'up'` or `'lens'`. `calm:1` for a large bright thing, a sheet of paper: it comes up without the three flickers, which would be too much flashing |
| `alarm(t)` | The whole room is red for a second |
| `dim(a,b,k)` | The room steps into the dark between two seconds, for the last sentence; .8 s before its first word |

## Layers over it

`map({t,end,on,cam,…})` and `table({t,end,cam,…})`. `enter`: `'lens'` (comes down out of the lens), `'light'` (a light comes on), `'cut'`. `leave`: `'lens'` (the camera flies through it), `'dark'`, `'cut'`. `cam:[[t,place,zoom,turn],…]`.

* `on`: the country, in Arabic or English; a city stands for its country. At zoom 1 it fills the screen.
* A place: a city or a country by its Arabic name (`places.js`), `[east, north]` on a map, `[x, y]` on the table.

| | |
|---|---|
| `.light(t)` | The country rises, a white light runs along its border and it takes the colour of the brand |
| `.lights(t)` | Its cities light up in a wave (`from:'البصرة'` in the options of `map`: where it begins) |
| `.mark(place,t,{side,size,text,red,plain,off})` | A name. `side`: left, right, up, down. `plain:1` without the point |
| `.route([places],t0,t1,{bow,col})` | A line of light through them |
| `.danger(place,t)` | A red ring from there puts out the lights, and the lines turn red |
| `.thing(name,{on,x,y,w,turn,red})` | A picture lies there; x and y are its middle. `calm:1` as above; `flat:1` for many small things that move (ships, cars): only the picture, quickly drawn, change its x, y and turn yourself in `seek` |

## Words

`say(n,{…})` or `say([['word',t],…],{…})`: word by word. `key`: the gold word or words, on a row of their own; an Arabic word is drawn long and pulled together, with the hit when it settles. `y` (middle of the block), `size` 74, `big` 160, `out`, `shade` .6. Beside the speaker it looks for the nearest free place.

`logo(t,{w,y,ground})`: `img/logo` on its own ground, or on the dark room.

## Colours and sound

`window.COLORS` in `settings.js`: `land` is the brand's; also `gold`, `goldHi`, `line`, `red`, `sand`, `sea`, `coast`, `white`, `night`. Change one, not all: gold and red have a meaning.

The moves bring their own soft sounds. `fx('pop',t,1)` and `S('deep',t,1)` add one of `sounds/`; `sounds.json` takes any from the library: `[["riser", 3.2, -24], …]`, name, second, dB. `music.json` as in style 31.
