# MotionForge Studio

Automatic video editing with a person's approval before anything is exported. Standalone: it shares nothing with
any other project.

Give it talking-head footage or silent clips. It cuts the pauses and repeated takes, opens with the best sentence, reframes to the face, cuts the person out of the
background, puts type behind and in front of them, adds word-timed Arabic or English captions, graphics, music and
effects, checks its own work, and shows you a preview. After you approve, it exports an MP4 and an editable layered project.

## Install

```bash
./setup.sh          # own virtual environment, then about 1.2 GB of model downloads, each verified by checksum
```

Needs Python 3.11+ and FFmpeg with x264, ProRes and zscale. On Linux also `libegl1 libgl1`. No GPU needed.

## Make a video

```bash
source .venv/bin/activate
mfs new projects/client1 talk.mp4 --style viral --headline "سر التسويق" --cta "ابدأ اليوم" --cta-button "راسلنا" --cta-handle "@client"
mfs tidy projects/client1 > plan.txt          # what is said as a plan: retakes out, best sentence first; change it as you like
mfs tidy projects/client1 --load plan.txt     # and use it
mfs menu projects/client1        # every style on this footage in one numbered picture; choose with --style 3
mfs edit projects/client1        # analyses the footage and builds the timeline
mfs preview projects/client1     # renders, checks, opens a review round
mfs check projects/client1       # any style, any MP4: voice, words, spelling, transitions, numbers, before it is sent

mfs layers projects/client1                                   # what is in the video, front to back
mfs set projects/client1 hero-1 text "كلمات جديدة"             # change anything
mfs move projects/client1 hero-1 front                        # or behind-subject
mfs effect projects/client1 map --word "بغداد" --sub "العراق"  # also ring, prints, grid, word and proof: inserts on a spoken word
mfs undo projects/client1

mfs approve projects/client1 --reviewer "Name" --said "approved"
mfs export projects/client1      # 4K; refused unless exactly this version was approved (--size hd for 1080x1920)

mfs new projects/post1 --post --brand "..."             # thumbnails and a carousel as a post of their own, without a film
mfs social projects/post1 > plan.json                   # an empty plan (in the project of a film: its colours, type, pictures, best faces); compose the pictures in it
mfs social projects/post1 --load plan.json              # 1080x1920 (or 1920x1080) covers and 1080x1350 slides in renders/social

mfs save projects/client1 --to client1.mfs     # the whole project in one small file: footage, edits, cut-outs, approvals
mfs open client1.mfs projects/client1          # go on with it in another session or on another machine
```

From a recorded voice instead of a talking video:

```bash
mfs new projects/ad shot1.mp4 shot2.mp4 --voice voice.mp3   # the shots lie under the voice; leave them out for a film of type and pictures (style 14, or 15 for an app)
mfs cutout tooth.jpg tooth.png                           # cut a drawing out of a green ground
mfs character projects/ad tooth tooth.png --mouth 476,548,72 --eyes 312,438,54:640,438,54   # it speaks with the voice and blinks
mfs analyze projects/ad
mfs transcript projects/ad --script script.txt              # the words that were read, timed on the recording
```

Options for `new` and `edit`: `--style --aspect (9:16 4:5 1:1 16:9) --headline --keywords "a,b" --name --role --badge
--cta --cta-button --cta-handle --max-duration --language --music none --brief file.json`.
Add your own music or logo with `mfs add P song.mp3 --as music` and `mfs add P logo.png --as logo`; cuts and entrances
follow the beat if the music has a steady one.

## Styles

`viral` `cinematic` `podcast` `luxury` `corporate` `product_ad` `educational` `documentary` `minimal` `neon_tech` `retro` `scene` `collage` `brand_motion` `app_pop` `space` `agency` `world` `halftone` `app3d` `poem` `magazine` `journey` `diorama` `tower` `screen` `tale` `duo`.
Each is one JSON file in `shared-assets/styles/`; copy one to make a new style. Without `--style` the studio chooses.

`scene` puts type and products inside the scene, and the words decide what happens:

* `--headline "thin|HEAVY\nthin|HEAVY"`: first line behind the head, second on the chest. Keywords take `thin|HEAVY` too.
* A spoken list of amounts (256GB 512GB 1TB) becomes a running number; a second list becomes pills that open on each word.
* In a `--brief` file, `products` come out from behind the person when models or colours are mentioned: `[{"asset": "photo1"}]` for
  your photos (`mfs add P a.png --as photo1`), or `[{"body": "#d9dce1", "screen": ["#2a5bd7", "#e9d5ff"]}]` for a drawn laptop.
  `call`: `{"title", "subtitle"}` shows an incoming call when contacting is mentioned.

`collage` turns the video into cut-paper motion graphics: the speaker as a talking paper print, every phrase as big type on its own word, and a
scene for products, amounts and the address. `--colors "#type,#background"` takes the client's colours, `--place "area|building"` the address that is
said; `products`, `chat` and `badge` come from the brief. `mfs set P scene-3 words.0.text "..."` changes a word.

`brand_motion` turns it into an agency-style brand film: two flat brand colours and white, one large word on every shot, the speaker cut out in front of
it, 3D pictures of the studio's own for money, keys, ideas and buildings, a new way out of every scene (whip, dive into a letter, spin, doors, peel) and an
end card that types the name. `--colors "#main,#second"`, `--brand` and `--footer` make it the client's.

`app_pop` makes the ad of an app, a delivery or a food shop: the brand's colour and white in turns, a ring of pictures, capsules, a phone with the app's
screen, a number that fills the frame, the delivery and its map, and an icon that opens into its name. The brief's `scenes` names each scene and the word it
opens with (all options at the top of `studio-core/mfs_core/pop_director.py`); without them the words pick.

`space` puts the type in the room with the speaker: words fly at the camera, a huge golden word stands behind the head, words run on a circle over it, a mouse
opens cards, and a sign lights up at the end. See `.claude/skills/motionforge-studio/references/styles.md`, style 16.

`agency` lets what is said walk through the room with the speaker: words across the chest, a tall word that shatters, a ring of words, paper that tears, live close-ups
of the eyes, a card, sheets, and an ending in ink. Same file, style 17; all options at the top of `studio-core/mfs_core/agency_director.py`.

`world` makes motion graphics from a voice alone: every scene stands on one large ground and the camera is led over it without a cut, by a drawn line, a word pulled out
wider than the screen, stairs, or an eye whose gaze becomes a band. Same file, style 18; all options at the top of `studio-core/mfs_core/world_director.py`.

`halftone` puts the speaker on a clean, light set, like an agency's ad: a small line and one huge word over the head, rings of dots, cards that jump out, lists that build up,
a phone with a search and a map, and an offer card with ticks and a price that runs up. The speaker, cut out by a stronger model whose edge is checked against the empty
room, stands at a drawn studio desk. Same file, style 19; all options at the top of `studio-core/mfs_core/halftone_director.py`.

`app3d` is a real 3D film for an app, a shop or a delivery, from a voice or from a piece of music alone: a phone whose cards lift off the glass, a tumbling plate of glass
between words, a white wall, solid neon words with steel rods, the logo. Drawn with OpenGL on the processor (`mfs doctor` tells whether it is there), so slowly: about 15 minutes
for 15 seconds at full size. Same file, style 20; all options at the top of `studio-core/mfs_core/app3d_director.py`.

`poem` draws a film from nothing for a poem, a song or a story: sixteen places painted with light (an alley of old Baghdad and the same alley today, two neighbours' doors, an empty chair,
the Tigris, the Ishtar gate, a city at night), few words that light up as they are said, the recording untouched. A place of your own is a piece of GLSL in the brief. About 7 minutes for 40 seconds
at full size. Same file, style 21; all options at the top of `studio-core/mfs_core/poem_director.py`.

`magazine` is one endless magazine: a camera slides without a cut over pages of paper, night and the brand's colour. Few words become sharp as they are said, thin ones and one huge one; on every page
stands one thing: the speaker in black and white before a circle, a player that goes off like an old television, a frame that is crossed out, three pillars, or one of 32 solid things drawn in 3D in the
brand's colour (heart, scale, price tag, clapper, lens, hook ..) that does its act on the word. A voice alone is enough. Same file, style 22; all options at the top of `studio-core/mfs_core/magazine_director.py`.

`journey` turns a song, a voice or a recitation of the Quran into one 3D flight without a cut: a thread leads the camera through thirteen places (an alley of Baghdad, the Tigris, clouds, a garden, the sea ..) and every
word stands there as a solid thing of gold, flowers, wax, ice, stone. It opens on the face of the first word, words play out their meaning (a heavy one falls, a broken one goes in two), and the thread draws signs above them and the client's logo at the end. Verses come from a checked mushaf in `shared-assets/quran`, never from speech recognition, and are shown calmly, without music or effects.
Same file, style 23; all options at the top of `studio-core/mfs_core/journey_director.py`.

`diorama` is shot by Blender (`mfs setup --blender`, about 430 MB to load, 1.3 GB on disk in `.blender/`): one flight without a visible cut through miniature sets with real light, a shop at night, its street front, a present, a photo studio, the place
behind the screen of a telephone, and back to the first picture. The words are solid letters that move on shelves and stairs the moment they are said, and the client's product comes back in every place. For 6 to 20 seconds;
the final takes hours without a graphics card, so begin with a short piece. Same file, style 24; all options at the top of `studio-core/mfs_core/diorama_director.py`.

`tale` is a hand-drawn picture book: a figure or a thing with a face tells it with the client's voice in painted places, what is named is painted beside it, and a brush turns the pages. Style 27; all options at the top of `studio-core/mfs_core/tale_director.py`.

`duo` lets the speaker and the goods share the screen: the client's clips and pictures come down on the word that names them, over the speaker, instead of the speaker for up to 3.5 seconds, or behind a small card with the speaker. Style 28; all options at the top of
`studio-core/mfs_core/duo_director.py`. Its proof card, a real screenshot with a highlighter over the line that counts, goes on any film: `mfs effect P proof`.

`tower` is nothing but type, light and movement: the words of a poem, a song or a voice pile up on two faces of a block on black, the camera turns to each as it is said, and the last word of every line slams
over the picture and becomes the roof of the next tower. Same file, style 25; all options at the top of `studio-core/mfs_core/tower_director.py`.

`screen` shows the speaker's film being edited by Claude on a 3D computer in a room. It is made by a tool of its own inside the skill (`screen/`, MIT,
Node and a browser): `mfs screen P` hands it the tidied speech with the second of every word, and `mfs menu` shows it as number 26. See `references/screen.md` there.

`reel` makes a film of real objects from a voice alone: photographs found in an open collection or sent by the client, cut out, with moving light and depth, one huge Arabic or Latin word in each scene, every word up when it is heard.
It too has a tool of its own in the skill (`reel/`, MIT, Node and a browser): `mfs reel P` hands it the voice, the pictures, music and a first draft. Style 29; see `references/reel.md` there.

`clippings` tells a story with real photographs, old paintings and engravings cut out on bold colour: snap zooms, a shutter, falling prints and words on strips, a big change on a spoken word every half second.
Its tool (`clippings/`, MIT) shares the engine room of `reel`: `mfs clippings P`. Style 30; see `references/clippings.md` there.

`depth` is a documentary with real depth: pictures standing one behind the other, a camera that begins on a detail and falls back, lens and motion blur, a scene that becomes a photo in an old file.
Its tool (`depth/`, made for the studio) uses the tools of `reel` and `clippings`: `mfs depth P`. Style 31; see `references/depth.md` there.

`room` is a documentary in one take: the speaker as filmed, or a library with a lamp, things that light up on their word, and a map with real borders that comes down out of the lens and is flown through.
Its tool (`room/`, made for the studio) uses the tools of `reel` and `clippings`: `mfs room P`. Style 32; see `references/room.md` there.

`neon` is an offer in a studio of the brand's colour: words that come on like a lamp, capsules of glass and neon, glass things near the lens; the speaker as filmed, or a voice alone.
Its tool (`neon/`, made for the studio) shares the same tools: `mfs neon P`. Style 33; see `references/neon.md` there.

`glass` keeps the speaker in their own room, in the light of the brand's colour, and builds the words into it: a light word behind the head, panes, a list and a capsule of glass, a circle for the last words.
Its tool (`glass/`, made for the studio) shares the same tools: `mfs glass P`. Style 34; see `references/glass.md` there.

`door` tells a before and an after by voice alone: a world of grey paper, one word that tears open, and the brand's own 3D world behind it.
Its tool (`door/`, made for the studio) draws with Blender: `mfs door P`. Style 36; see `references/door.md` there.

`oldbook` tells a true story with engravings out of old books, cut out on torn paper, under titles of newspaper letters, with a panel for the number and the source.
Its kit (`oldbook/`, which also works alone as the skill `paper-collage`) draws in the browser: `mfs oldbook P`. Style 37; see `references/oldbook.md` there.

`pageburst` shows a page to a song, without a voice: its squares light up on the beat, burst out of the telephone when the music comes in, play the works, and come back as the logo.
Its engine (`pageburst/`, made for the studio) draws in the browser: `mfs pageburst P`. Style 38; see `references/pageburst.md` there.

`rope` tells a voice alone with one rope that is tied, opened, drawn into a sign and tied again round the logo, between statues and old portraits on the brand's one colour.
Its tool (`rope/`, made for the studio) shares the same tools: `mfs rope P`. Style 35; see `references/rope.md` there.

## Learn from a reference

`mfs study reference.mp4 folder` lays out every frame, numbered, and measures shots, transitions, camera moves, what appears where, colours,
words, beats and sounds. It is for understanding the rhythm; no footage or music is taken from it.

## Claude skill

`.claude/skills/motionforge-studio` teaches Claude the whole workflow: styles first, then the edit, preview, approval and export.
`.claude/skills/motionforge-studio/scripts/package.sh <folder>` packs it with the committed code into one installable `.skill` file.

## What you get

| Path in the project | Content |
|---|---|
| `renders/<name>-final.mp4` | H.264, full size, -14 LUFS |
| `package/layers/*.mov` | plate, cut-out person and every graphic, ProRes with alpha |
| `package/audio/*.wav` | voice, music and effects stems |
| `package/timeline.xml` | stacks those layers in Premiere Pro or DaVinci Resolve |
| `timeline.json` | the native editable project |
| `sources/` | read-only, checksummed copies of your footage |

## Good to know

* **Read the captions before approving.** Speech recognition makes mistakes, more so in dialect. Fix a word with
  `mfs transcript P > words.txt`, edit the file, then `mfs transcript P --load words.txt` and `mfs edit P`. The words are timed again
  and every later edit uses them. `256GB{two hundred fifty six gigabytes}` shows the short form, timed by the spoken one.
  `mfs set P captions groups.0.words.1.w "الناس"` changes a word in the current timeline only.
* **What is said, in order:** `mfs tidy P` prints one line for each sentence. `>` opens the film, `x` is left out, `?` should be looked at, `[words]` are cut out,
  and moving a line moves what is said. It works by the words and does not understand them, so read the plan before loading it. `--off` goes back to the filmed order.
* **Type behind the person:** `mfs edit P --behind overlap` (the default) lets the head cover part of the type. `--behind clear` keeps
  the type on the same layer but where neither head nor body ever touches it; every frame is checked.
* **Thumbnails and carousel:** posts of their own, or for a film. Each picture is composed from layers: a hose that draws in one line and runs on from slide to slide, inflated type with balls for its dots, things larger than the frame, stickers, a chat, a search field, the cut-out speaker. Words on a cover stay inside the 3:4 middle that a
  profile shows. The slides join at the same height on both sides, because an app in Arabic may swipe the other way. The plan format: `documentation/SOCIAL.md`.
* Cutting out works on **people**. For a product, draw a roto shape (see `documentation/TIMELINE.md`).
* On a tight close-up there may be no room for type behind the person. The studio then leaves its own keywords out and
  says so; a wider shot gives it space.
* The built-in music is synthesised: free of rights, but simple. For client work, add a licensed track.
* The layered package is large: about 85 MB per second of video. `mfs export --no-package` skips it.

More: `documentation/ARCHITECTURE.md`, `documentation/TIMELINE.md`, `documentation/SOCIAL.md`, `documentation/TESTING.md`.
