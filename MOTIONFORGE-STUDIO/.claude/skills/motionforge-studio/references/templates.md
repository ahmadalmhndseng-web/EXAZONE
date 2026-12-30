# Ready pieces inside a film

`templates/` holds 528 pieces: 267 motion scenes, 31 caption styles, 29 themes, backgrounds, cut-out objects, 43 sounds, 45 music
tracks. Read `templates/SKILL.md` (`GUIDE.md` in the packed skill) for finding and rendering, `templates/ARABIC.md` before writing Arabic into one, and
`templates/DESIGN-TIPS.md` when planning. `AVL` = `python3 <this skill>/templates/scripts/avl.py`.

## When

* The 33 styles of `mfs menu` stay the way to choose a look for footage. Take a piece from here for the one moment they do not cover:
  a counter, a comparison, a list, a whiteboard or cartoon explanation, a different caption, an ending.
* A film with no footage can be built from one theme: whole scenes, one after the other.
* When someone asks for a scene, a counter or a caption by itself, make just that.

One theme per film, in the client's colours. Say which pieces you mean before rendering, with a still of each. Names, numbers, quotes and
faces in a piece are made up: replace every one, or leave the piece out.

## Put one over the footage

```bash
AVL find number --in animations --where speaker --ar good
AVL use <id> $PROJECTS/<client>/pieces               # then edit its CONFIG: words, numbers, colours
AVL render <page.html> count.mov --alpha --fps 30    # transparent; use the film's own fps
$MFS add P count.mov --as count
$MFS add-layer P '{"id":"count","type":"clip","asset":"count","start":4.2,"end":7.4}'
$MFS preview P
```

`clip` fills the frame, or takes `x`, `y` (its middle) and `w`. It also takes `opacity`, `scale` and `rotation` with keyframes, `from` (seconds to skip
at its start) and `attach`; its last picture stays until `end`. `--behind-subject` puts it behind the speaker, `$MFS move` and `set` work as for
any layer. `edit` rebuilds the film and drops it, so add it after the last `edit`. For the 4K final, render the approved page once more with `--scale 2` and add it under the same name with `mfs add`: the timeline and its approval stay as they are. A scene that hides the footage is rendered without `--alpha`, as MP4, and added the same way.

Read the `words in it:` line that `render` prints, so that no word of the original stays. Check in the preview that it does not cover the face or sit on the captions; hide the captions under a full-frame scene by cutting the words there.

## Sounds and music

```bash
AVL use sfx-whoosh-hit $PROJECTS/<client>/pieces && $MFS add P <the file> --as whoosh
$MFS set P audio sfx '[{"t":4.2,"asset":"whoosh","gain_db":-8}]'      # the whole list: keep what is there (name = built in, asset = a file)
AVL use mus-kitchen-groove $PROJECTS/<client>/pieces && $MFS add P <the file> --as music
```

Choose by what the film says: history, facts, a secret → `documentary` or `cinematic`; a costly brand → `electronic` or `cinematic`; food, a shop, a family → `groove`; an app, news, a launch → `pulse`; somebody explaining → `quiet-bed`; cars, sport, night → `dark` (the moods are in `library/music/manifest.json`, with the second at which each track opens up). Then place it: the drop on the first big picture, silence for a moment before a reveal, quiet under what matters, the last hit after the last word. Music stays 14 to 18 dB under speech; an effect sits on something seen, and never on a word. In styles 29 and 30 `music.json` and `sounds.json` do this (top of `reel/scripts/mix.py`).

A file starts at `t`. The music is machine-made and free to use, by the library's own words; the client's own song comes first when they have one.
