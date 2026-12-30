# What reel.js can write (style 35)

The picture is 1080 x 1920. Seconds everywhere. `L[n]`: line n begins; `lineEnd(n)`; `w(n,'word')`: that word is said (`w(n,'word',1)`: its second time in the line). A film ends with `start(END)`.

`say(n)`: the words of line n as they come up, one or two at a time, each until the next. `say(n,1,4)`: only its second to fourth word. By hand: `[['two words',second],…]`.

## A scene

`knot(t,{words:say(1),on:w(1,'حل')})`: from t until the next scene begins. All of them take:

| | |
|---|---|
| `words` | what is written, from `say` |
| `on` | the second at which its event happens; without it, its last word |
| `by` | how it comes in, beginning at t: `'cut'` (default), `'split'` .42 s, the picture opens in two halves; `'circle'` .32 s; `'zoom'` .24 s, through the lens; `'fall'` .36 s, the old picture falls away like a panel; `'whip'` .28 s, sideways |

Begin a cut about .1 s before its first word, the others by about three quarters of their length.

| Scene | Also takes |
|---|---|
| `knot` | `hands`: the second the hands take the open rope |
| `draw` | `shape`: `crown` `house` `heart` `star` `check` `up` `bolt` `circle` `question`; `bg`: `'v'` the colour, `'l'` light, `'d'` dark |
| `point` | |
| `train` | `wagon:'word'`, on its side and lost at `on`; `drop:0` keeps it |
| `tunnel` | `photos:['name',…]` of `photos/` |
| `wall` | its first words stand on one screen. `back`: the camera falls back; `many`: the screens fill; `on`: one face. `photos:[…]`, `face:'name'` |
| `nest` `shadow` `towers` | |
| `order` | `echo:'word'`, heaped up four times from `on` |
| `no` | `big:'لا'`, `bigAt`: its second; the rope crosses it at `on` |
| `tie` | `echo:'words'`, small all over the ground |
| `logo` | `ground:'#112233'` for a logo with its own ground, `''` for a cut-out one; `line:'words'` under it; `echo` |

`words` that no scene should show: leave them out; they are still heard.

## Colours and sound

`window.COLORS` in `settings.js`: `main` is the brand's; `light`, `dark` and `night` are made from it and can be given. A very light brand colour carries no white words: give a darker one of the brand.

Each way in and the large events bring their own sound of the library, at the second they happen: they move with the scene. `fx('whoosh-hit',t,-16)` adds one (name, the second of its loudest moment, dB); `CUES.length=0` before `start` takes all away. `sounds.json` and `music.json` as in style 31.
