# The timeline document

`timeline.json` is the whole edit. Change it with `mfs set / move / add-layer / remove-layer` (validated, undoable).

* `canvas`: `w`, `h`, `fps`. Positions and sizes are pixels of this frame, whatever size is being rendered.
* `segments`: the cuts, in **frames**: `source`, `in`, `out`, `start`, `crop`, `frame_keys` (`[source frame, centre x, centre y]`),
  `zoom` (`[from, to]`), `punch`, `camera` (moves inside the shot, instead of `zoom`: `[{"f": frame, "z": zoom, "x", "y": centre in source pixels, "curve"}]`), `hold` (extra frames that repeat the last picture).
* `layers`: bottom to top, times in **seconds**. The first is always `video`. Layers between `video` and `subject` are
  behind the person; layers after `subject` are in front.
* `audio`: `voice.gain_db`; `music` (`mood` or `asset`, `gain_db`, `duck_db`, `offset`, `fade_out`, and for a built-in `mood` also `drop` and `gaps`); `sfx` (`t`, `gain_db`, and `name` for a built-in sound or `asset` for a file of the project, which starts at `t`).

## Layer types

| Type | Main settings |
|---|---|
| `video` | `look`: clean cinematic vivid warm luxury cool film neon mono editorial none, or its values: `{"contrast": .25, "sat": 0, "vignette": .22, "keep": {"hue": 350}}` is black and white in which one large thing of that hue, such as a red book, stays in colour. `background_fx`: `darken`, `blur`, `sat`, each with optional `keyframes` |
| `subject` | `matte`: `smooth` `choke` `feather` `stabilize` `black` `white`. `isolation`: `fine` cuts out with the stronger model and checks the edge against the empty room (slow; for a new, light background). `shapes`, `outline` (`width`, `color`), `shadow` |
| `text` | `text font size x y width color gradient stroke shadow glow box unit(word, letter) anim_in anim_out stagger` |
| `captions` | `groups[].words[].{w,s,e}`, `highlight` (`mode`: color pop box fill), `reveal`: group or word |
| graphics | `shape lower_third progress_bar counter bars badge burst image waveform particles end_card frame light_leak transition cards steps pill call_bar trend neon` |
| `collage` | one scene that fills the frame. `kind`: speaker word products list place photo card. `words[].{text,t,end,size,x,y,width,move,tone}` (times from the start of the scene; positions in scene units from the middle), `colors`, `items`, `enter` and `leave` (open tear zoom whip side), `phone`, `tag` |
| `motion` | one scene of the brand motion style. `kind`: reveal card flat arch turn word scroll dots wall ring jump end. `words[]` as in `collage`, with `times` (one for each word), `move` (rise fly wide still sign type), `tone` (main hot white grey), `behind` (between the background and the person); `figure`: `"person"`, `{"asset": name}` or `{"prop": keys cash megaphone astronaut tower flats}`; `enter` (cut spin doors peel iris) and `leave` (cut whip dive spin zoom shrink); `logo` or `brand`, `footer`, `badge`, `items`; `ground` (light main hot): what a `word` scene stands on |
| `world` | style 18. `kind` `world`: the whole film on one ground, `stations[]` (place, `box`, and what stands there: thing button cursor frame ring steps route band), `words[]` with `at` (its station), `links[]`, `camera` (`start`, `moves[].{a,b,to,via}`; `to`: x y zoom turn). `kind` `end`: the closing card. All fields at the top of `mfs_motion/world.py` |
| `halftone` | style 19. `kind` `film`: the whole film before the offer. `pose[]` (`[second, x, size, seconds the move takes]`), `show[]` (when the person is on the set), `who.desk` (`w` `h` `x` of the desk), `bars[]`, `swaps[]` and `flashes[]` (seconds), `waves[].{t,kind,x,y}` (dots lines fill), `ribbons[]`, `squares[]`, `cards[]`, `tiles[]`, `phones[]`, `words[]` with `times`, `behind`, `slant`, `tone` (main thin ink white front). `kind` `end`: `card`, `mark`, `items`, `rule`, `button`, `bar`, and `words[]`, where `count` makes a price run up |
| `app3d` | style 20. `kind` `film`: the whole film in 3D. `cuts` (four seconds: glass, wall, neon, logo), `orbit` (the camera leaves for the logo on the phone), `strike` (the last two steel rods), `items[].{asset,color}`, `circles[].{asset,box}`, `tiles[]`, `sections[]`, `hello`, `note`, `buttons`, `outline`, `brand`, `logo`, `samples` (pictures blended into one, 12 as a rule), `words[].{text,t,part}` with `part` `item0`-`item2` `circle0`-`circle2` `glass0`-`glass2` `wall0`-`wall2` `neon0`-`neon2` `tag` `touch`; `"stop": false` on a thing the camera does not visit. All fields at the top of `mfs_motion/app3d.py` |
| `poem` | style 21. `kind` `film`: `scenes[].{scene,start,cue,cut,mix}` (seconds; `cut` is `mix`, `flash` or `cut`; per scene also `money`, `cover`, `cameras`, `tags`, `candles`, `code`, `pictures`), `words[].{text,t,end,group,row,place,look,size,scale,thin}` (a `group` stands together, `row` is its line, `look` is `ink` or `neon`), `hits` (seconds on which cameras flash and neon beats), `fade` at the end, colours `ink`, `main`, `neon`, `second` |
| `magazine` | style 22. `kind` `film`: `pages[].{t,ground,show,move,cue,ghost}` (seconds from the start of the layer; `ground` is `paper`, `night` or `main`, `show` is `person`, `player`, `frame`, `podium`, `picture`, `end`, `none` or a thing of `props3d.py`, `move` is where the camera goes to reach the page, `cue` the second of its act; also `strike`, `label`, `items[].{thing,asset,t}`, `asset`, `scene` (a drawn place of style 21 on a player, a frame or a screen), `on_it`, `mark` (`as` is `disc`, `tile` or `bare`), `pill`), `words[].{text,page,t,x,y,size,font,tone}` (one word each, placed from the middle of its page, 1080 units on the short side; `tone` is `thin`, `bold`, `big`, `hot`), `header` `{title,sub}` |
| `journey` | style 23. `kind` `film`: `places[].{place,start}` (seconds; the first at 0), `words[].{text,t,end,from,group,row,stuff,enter,act,font,scale}` (words of a `group` stand together, `row` is their line, `from` is when a word is seen if that is before it is said, `act` what it plays out, `stuff` is `gold` `flower` `wax` `glow` `gloss` `wood` `stone` `ice` `book` `tile`), `hits` (seconds on which thread and light beat), `hook` (opens close by on the first word), `signs[].{group,form,t,d}` (what the thread draws above a group from second `t` in `d` seconds; `form` `mark` with `asset`, `ratio`, `tall` is a client's logo; names of acts and signs in `mfs_motion/journey_acts.py`), colours `thread`, `main`, `second`, `ink`; `calm` is the way for the Quran: a ray of light, whole words that fade, no beats, hook, acts or signs |
| `diorama` | style 24, needs Blender. `kind` `film`: `places[].{place,start,again}` (seconds, the first at 0; `shop` `street` `gift` `studio` `screen`; `again` is the first picture once more, at the end), `words[].{text,t,place,group,row,stuff,act}` (`place` is the number in `places`, words of a `group` stand together, `row` is their line, `stuff` is `letters` `main` `second` `gold` `glow`, `act` is `bounce` `fall` `leave` `shiver`), `font`, `small`, `mark` (asset on the sign), `product` (asset that takes the place of the coin), `bag`, `quick` (the final 720 wide, enlarged), colours `letters`, `main`, `second`, `gold`. Pictures are kept in `work/diorama` by leg of the way and width |
| `tower` | style 25. `kind` `film`: `words[].{text,t,line,face,size,key,slam,from,act,under,font}` (words of a `line` make one tower; `face` `R` or `L`, in turn when left out; `size` is the height of the letters in parts of a common one; `key` is the word in colour; every line has one `slam`, its last word; `from` is when a word already stands in the dark; `act` `tall` `sink`; `under` is a small line below the last slam), `glow[]` (loudness ten times a second, the light follows it), `dim` (second at which the light goes), `echo` (`false`: a slam is not repeated in outline), `mark.{asset,t,ratio}`, `colors.{ground,key,ink}` |
| `tale` | style 27. `kind` `film`: `scenes[].{t,place,hero,side,shot,cut,acts,things}`, `words[].{text,t,end,group,row,size,key,under}` (a `group` stands together above the head), `say` and `loud` for the mouth, `mark`; `colors` `main` `accent` `ink` `paper`. Layer seconds are film seconds |
| `dot` | no numbered style: a film for a name with a dot, built by a script of the project. `kind` `film`: `name`, `beats` (seconds: `fall` `seat` `name` `leave` `drop` `plus` `goods` `turn` `near` `ask` `press` `tick` `end` `stand`, in this order), `things[].{asset,t,w,tilt}` and `stand[].{asset,x,y,w}` (an asset is 12 pictures round a thing, 4 in a row, 520 px each), `hand.{asset,x,y,w,tip}`, `button.{t,y,w,h}`, `words[]` with `tone` (ink key white) and `on` (`dot` or `button`: the word lies on it). Upright pictures only |
| `space_*` | type that stands in the room with the speaker (style 16); what each needs is in `NEEDS` at the end of `motion-graphics-engine/mfs_motion/space.py` |
| `ag_*` | words, ring, box, brush, torn paper, sheets, live close-ups, card text, shards, neon and ending of style 17; `NEEDS` at the end of `mfs_motion/agency.py`. `rows[].{text,voice,size,x,y,rot,times,pale,drift,fly}` (`fly: [from,to]`: past the camera and out), `voice`: plain key script shock |
| `clip` | a finished video as a layer: `asset`, `from` (seconds to skip in it); fills the frame, or `x y` (its middle) and `w`. Keeps its transparency (ProRes 4444, VP9 in WebM). Its last picture stays until `end`; its own sound is not used |
| `photo_ring` `photo_prints` `photo_grid` `map_card` `photo_word` | the inserts of `mfs effect`, which places them on a spoken word. `u`: size of one unit. `photo_ring`: `items[].{asset,clip}`, `half` (`back` under the person, `front` over them: two layers with the same settings), `speed` in degrees a second, `count`. `photo_prints`: `items[].{asset,x,y,w,h,rot,t}`, `tone` (bw colour). `photo_grid`: `items[].{asset,clip,from,box,t,label,swap}`. `map_card`: `text`, `sub`, `w`, `h`, `water` (none river sea), `look` (night day sand), `accent`, `asset` for a map of one's own. `photo_word`: `text`, `asset` or `colors`, `drift`, `blinks`, `focus`. `clip`: true when the asset is a video |
| `duo` | the film below moves aside for the goods (style 28, and the proof card of `mfs effect`): `shots[].{t,layout,item}` with `layout` `split` `product` `inset`, the first at 0; `item` `asset` (a picture; `clip` and `from` for a clip; `cut` for one without background; `fit` `fill` `whole`), or `big` and `sub` for type, with `label`; `proof` with `mark[]` and `hide[]` (`[x,y,w,h]` as parts of the picture); `title.{text,end}` the headline on the goods; `face[]` (`t,left,top,right,bottom` of the head, two at one time where the film cuts); `colors` `main` `accent`; `font`, `small`, `rtl`, `right` (the small card on the right), `stay` (does not go back at the end), `seam`. In front of the person, under the captions |
| `fx` | made from the picture, applied to everything stacked below it: `kind` (burn blur_zoom whip push glitch defocus silhouette swing print card), `at` (the cut), `power`. `print` and `card` last as long as the layer. Above the person only |

Animations: `none fade rise drop pop slam slide_right slide_left mask_up mask_down type_on blur_in stretch flip swing wipe whip`.
Arabic always animates by whole word, so letters stay joined.

Fonts: `"arabic-family:weight / latin-family:weight"`, from the folders in `shared-assets/fonts/`.

`x`, `y`, `scale`, `rotation` and `opacity` of any layer, except those that fill the frame, accept keyframes:
`"keyframes": {"x": [[0, 200], [1.5, 800, "out_expo"]]}` (seconds from the start of the layer).

`"attach": 3.2` ties a layer to the scene: its `x`, `y` and `size` are what is seen at second 3.2, and it moves and scales with the
camera before and after. `"adaptive": {"light", "dark", "glass"}` on `text` colours it by what is behind it, with a slow glassy texture.

## Roto shapes

To add to, or cut from, the automatic matte. Points are fractions of the source frame; every keyframe needs the same number:

```bash
mfs set P person shapes '[{"mode":"add","feather":2,"keys":[[0,[[0.4,0.6],[0.6,0.6],[0.6,0.9],[0.4,0.9]]]]}]'
```

`mode`: `add` (a product in the foreground), `subtract` (something wrongly kept), `intersect`. Keys are source frame numbers.

## Differences between the package and the render

The soft shadow the person casts on type behind them is not in the layer files. An `fx` transition is already in every layer it
changes, so the package has no layer of its own for it. Everything else re-stacks to the same
picture. Text in the `.mov` layers is an image; to change words, edit `timeline.json` and export again.
