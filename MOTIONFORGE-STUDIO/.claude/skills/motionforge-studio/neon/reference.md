# What reel.js can write (style 33)

The picture is 1080 x 1920; x and y are places on it, `W`, `H`, `CX`, `CY` its size and middle. Seconds everywhere. `L[n]`: line n begins; `lineEnd(n)`; `w(n,'word')`: that word is said (`w(n,'word',1)`: its second time in the line). A film ends with `start(END)`.

## The shots

`shot(t,{cam,wall,leak,room})`: from t on. The cut hides in a tenth of a second out of focus.

| | |
|---|---|
| `cam:[[t,x,y,zoom],…]` | The camera eases by itself (a fifth value `'o'` brakes, `'l'` even). It never shows the edge of the footage |
| `wall:1` | The studio without the person, for words that need the whole picture. Without footage every shot is the studio |
| `leak:1` | Warm light runs over the lens after the cut. Once in a film |
| `room` | 0 or 1: the window light from the left or the right. It changes by itself with every shot |

## Glass things and pictures

`prop(kind,{t,off,x,y,w,front,blur,from,turn,tilt})`. `kind`: `star`, `play`, `plus`, `ring`, `heart`, or a picture of `img/`. It leaves with its shot, or at `off`.

`front:1`: near the lens, blurred. Without it the glass stands behind the speaker, and a picture of `img/` before them. `turn:-1`: the other way round. `from:[x,y]`: where it comes from.

## Words

All of them: `y` (the middle of the block), `out` (when it goes; at the latest with the shot).

| | |
|---|---|
| `glass('text',t,{W,h,f})` | A capsule of glass, the text in the colour of the brand |
| `say(n,{key,size,big})` or `say([['word',t],…],{…})` | A thin line word by word; `key`, one word or several, heavy and wide under it. `size` 64, `big` 112 |
| `neon([['text',t,'icon'],…],{W,one,gap,f})` | Capsules of light, two or three |
| `chips([['text',t],…],{f,h})` | Small cards in a row |
| `icon('chat',t)` | A disc of light with an icon |
| `logo(t,{w,y,ground})` | `img/logo`, on its own ground or straight on the wall |

Icons: video, camera, megaphone, motion, content, chat, star, gift, clock, pin, phone, bag, truck, heart, check, money, book, bolt, people, tooth, shop, spark.

Beside the speaker, and beside one another, blocks look for the nearest free place.

## Colours and sound

`window.COLORS` in `settings.js`: `main` is the brand's; `night`, `deep` and `light` are made from it. `blue` is the first moment of every word, `leak` the light after the cut.

The moves bring their own soft sounds. `fx('pop',t,1)` and `S('deep',t,1)` add one of `sounds/`; `sounds.json` takes any from the library: `[["riser", 3.2, -24], …]`, name, second, dB. `music.json` as in style 31.
