# Recipes for changes

`mfs layers P` lists every layer with its id, front to back. Each change is checked and can be undone (`mfs undo P`).

| They say | Do |
|---|---|
| Change the words | `mfs set P hero-1 text "كلمات جديدة"` |
| Another colour | `mfs set P hero-1 color "#ffcc00"` |
| Bigger, higher | `mfs set P hero-1 size 180`, `mfs set P hero-1 y 420` (pixels of a 1080x1920 frame) |
| Change a word in style 13, 14 or 15 | `mfs set P scene-3 words.0.text "كلمة"` |
| In front of / behind the speaker | `mfs move P hero-1 front`, `mfs move P hero-1 behind-subject` |
| The type must not touch the speaker at all | `mfs edit P --behind clear` |
| Type stays longer | `mfs set P hero-1 end 4.2` (seconds) |
| Remove something | `mfs remove-layer P badge` |
| Wrong caption word | everywhere: correct the transcript, `--load` it, `edit`. Only here: `mfs set P captions groups.0.words.1.w "الناس"` |
| Music lower, or none | `mfs set P audio music.gain_db -16`, or `mfs edit P --music none` |
| Their own song | `mfs add P song.mp3 --as music`, then `edit` |
| A ready scene, counter or caption from the templates | `references/templates.md`, then `mfs add-layer` with type `clip` |
| A ring, prints or a grid of pictures, a map, a picture in a word | `mfs effect P map --word "بغداد" --sub "العراق"`: `references/effects.md` |
| A sound of their own | `mfs add P ding.mp3 --as ding`, then an entry with `"asset": "ding"` in `audio sfx` |
| Shorter video | `mfs edit P --max-duration 20` |
| For another platform | `mfs edit P --aspect 4:5` (or 1:1, 16:9) |
| Another cover or slide | change the words in `social.json` (copy it first), `mfs social P --load` it, `--only thumbnails` or `carousel` for one part |
| A page of style 27: another place, thing, gesture or figure | `tale.scenes` in `P/project.json` under `brief`, then `$MFS edit P`; for one value `$MFS set P film scenes.2.place shop` |
| A picture of style 28: another word, layout, length or label | `pictures` in `P/project.json` under `brief`, then `$MFS edit P`; for one value `$MFS set P aside-1 shots.0.layout inset` |
| A customer's comment, with the line marked | `mfs effect P proof --word "الزبائن" --pictures chat.jpg --mark .1,.4,.8,.08 --hide .1,.02,.8,.08`: `references/effects.md` |
| A change in style 26 (the screen) | `references/screen.md`: the scenes are in `film.js` |
| A change in style 29 (the cinematic reel) | `references/reel.md`: the scenes are in `P/reel/reel.js` |
| A change in style 30 (documentary clippings) | `references/clippings.md`: the scenes are in `P/clippings/reel.js` |
| A change in style 31 (documentary in depth) | `references/depth.md`: the scenes are in `P/depth/reel.js` |
| A change in style 32 (the documentary room) | `references/room.md`: the scenes are in `P/room/reel.js` |
| A change in style 33 (the neon studio) | `references/neon.md`: the scenes are in `P/neon/reel.js` |
| A change in style 34 (glass and neon) | `references/glass.md`: the scenes are in `P/glass/reel.js` |
| A change in style 35 (the rope) | `references/rope.md`: the scenes are in `P/rope/reel.js` |
| A change in style 36 (two worlds) | `references/door.md`: the plan is in `P/door/film.json` |
| A change in style 37 (paper collage) | `references/oldbook.md`: the plan is in `P/oldbook`: `script.json`, `art.json`, `video.js` |
| A change in style 38 (the page bursts) | `references/pageburst.md`: the plan is in `P/pageburst/film.json`; then `scripts/pageburst.sh P` again |
| Other style | `mfs edit P --style 5`; words and contact details are kept |

Ids differ between styles, so look at `mfs layers P` first. All settings: `documentation/TIMELINE.md` in the studio folder.

`edit` starts from the footage again, so do the changes that need `edit` before the small ones made with `set`.
To compare two styles, copy the project folder and edit the copy.
