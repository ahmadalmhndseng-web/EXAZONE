# What reel.js can write (style 34)

The picture is 1080 x 1920; `W`, `H`, `CX`, `CY` its size and middle. Seconds everywhere. `L[n]`: line n begins; `lineEnd(n)`; `w(n,'word')`: that word is said (`w(n,'word',1)`: its second time in the line). A film ends with `start(END)`.

## The shots

`shot(t,{cam,wall,flash})`: a straight cut at t.

| | |
|---|---|
| `cam:[[t,x,y,zoom],…]` | The camera eases by itself (a fifth value `'o'` brakes, `'l'` even). It never shows the edge of the footage |
| `cam:opening()`, `far(t)`, `close(t)`, `aside(t,'l')` | Ready ways: falling back from the face; wide; the face in the middle; room for a sheet of glass on that side |
| `flash:1` | The room is turned round in its colours for three pictures, the person is not. Once in a film |
| `wall:1` | A studio in the colour without the person. Without footage every shot is this |

`pulse(t,{by,x,y,off})`: a small step nearer on a word. `ring(t)`: light that turns once round the head.

## The pieces

All of them: `out` (when it goes; at the latest with the shot), `y` (the middle of it), `size`. Each looks for a free place near the wanted one, then a little smaller, then elsewhere.

| | |
|---|---|
| `lead('word',t,{thin:[['w',t],…],over:[…],mark})` | One or two words, large, in the colour; thin words under or over it |
| `neon('word',t)` | A light word, its long line behind the head. One word that joins; otherwise it stands over the head |
| `capsule('two words',t,{d,icon})` | White, out of a dot. `d`: how long the words take to say. `icon:null` for none |
| `pane('word',t,{side,from,d})` | Glass from a corner: `side` `'l'` or `'r'`, `from` `'b'` below or `'t'` above |
| `list('title',[['row',t],…],{side,W})` | A sheet with a round head, two to four rows; a card over the head if there is no room beside |
| `dome([['word',t],…],{icon,text})` | A circle from below with the words on its rim; from above if the person fills the bottom |
| `caption(n)` or `caption([['word',t],…],{mark:{'word':'bad'}})` | One quiet line, word by word |
| `tile('icon',t,{side})` | A small lit square with an icon |
| `photo('name',t,{w})` | A picture of `img/` in a frame of glass, whole and sharp |
| `logo(t,{w,y,ground})` | `img/logo`, on its own ground or straight on the wall |

`mark`: `'bad'` red, `'good'` green, `'ask'` yellow, for a loss, a gain, a question. Sparingly.

Icons: video, camera, megaphone, motion, content, chat, star, gift, clock, pin, phone, bag, truck, heart, check, money, book, bolt, people, tooth, shop, spark.

## Colours and sound

`window.COLORS` in `settings.js`: `main` is the brand's; `night`, `deep` and `light` are made from it, `bad`, `good` and `ask` are fixed.

The pieces bring their own soft sounds. `fx('pop',t,1)` and `S('deep',t,1)` add one of `sounds/`; `sounds.json` takes any from the library: `[["riser", 3.2, -24], …]`, name, second, dB. `music.json` as in style 31.
