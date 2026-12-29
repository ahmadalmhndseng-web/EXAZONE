---
name: ai-video-library
description: 528 ready pieces for short videos that work with Arabic words - animated captions, 267 motion scenes (hooks, numbers, comparisons, lists, proof, endings), 26 complete visual themes plus ones for widescreen, code backgrounds, cut-out pictures, sound effects and instrumental music - with a renderer that makes MP4, transparent layers, or puts a piece over the person's own footage. Use it when someone wants a caption style, a motion graphic scene, a hook, a counter, a chart, a whiteboard, cartoon or stickman explainer, a theme, a sound effect or music for a reel or ad, a 16:9 product launch video, or names the library. For a whole ad or edit from raw footage use motionforge-studio and take pieces from here. Arabic requests too, such as "قوالب موشن", "ستايل كابشن", "سوي مشهد", "سبورة بيضاء", "كارتون", "عداد أرقام", "مؤثر صوتي", "موسيقى للريل", "مكتبة القوالب", "افتح المكتبة".
---

# AI Video Library, with Arabic

`AVL` below means `python3 <this folder>/scripts/avl.py`. It is part of the motionforge-studio skill (its `templates/` folder), and
nothing has to be installed.
Each piece is one HTML page with a `CONFIG` block at the top and a GSAP timeline that the renderer steps through.

```bash
AVL find number --in animations --where full --ar good   # search; --type, --where, --aspect also work
AVL show anim-sw-ruled-list                              # what it is for, and how it does with Arabic
AVL use anim-sw-ruled-list <project> --mirror            # copy it, Arabic on, laid out from the right
AVL render <page.html> out.mp4                           # 1080x1920 MP4 with the page's own sound
AVL render <page.html> look.png --still 1.5              # one frame, to look at
AVL render <page.html> layer.mov --alpha                 # transparent, for laying over anything (.webm too)
AVL render <page.html> layer.mov --alpha --scale 2       # the same, drawn twice as large for a 4K film
AVL render <page.html> out.mp4 --over clip.mp4 --at 3    # over the person's footage, its sound kept
```

`render` prints `words in it:`, everything the piece shows as text. **Read that line every time**: many pieces have words outside `CONFIG`
(search the page for them), and an English sentence left in is the easiest mistake to make here. Lettering drawn by hand (whiteboard) is not listed; look at the frames.
Moves inside a piece can have fixed times: after changing `duration`, look at the last second too.

More switches: `--audio file`, `--silent`, `--seconds n`, `--fps n`, `--workers n` (3 is right for 4 processors; when
rendering several pieces at once use `--workers 1` each).

## Making a video

1. Follow the person's own order of work first: ask for a reference or a go-ahead without one before any new film, and
   show styles before rendering when they gave footage. `AVL show` and one `--still` per candidate make good choices.
2. Read `DESIGN-TIPS.md`, then `AVL find --in themes` and the `THEME.md` of the one chosen. One theme for the whole video.
3. For Arabic words read `ARABIC.md`. It is short, and it explains what to do with units, cue words and long words.
4. Plan beats, pick one piece for each (`--type hook|words|transition|number|list|compare|proof|screen|object|people|time|ending`,
   `--where speaker|full`). Never mix 9:16 and 16:9 pieces.
5. `AVL use` each one, edit its `CONFIG`, take a still, look at it, then render. Cut on the beat of the music.
6. Look at a sheet of frames of the finished film before showing it.

**Everything written in a piece is made up**: names, faces, quotes, prices, results, view counts. Replace all of it with
the client's facts, and drop the scene when there is no fact for it. The people in the pictures are stand-ins: put the
client's own footage there, never present a stand-in as a customer.

## With MotionForge Studio

Any piece can be a layer of a studio project, so it is previewed, changed, approved and saved with the film. How:
`references/templates.md` of the studio skill. Use `--over` only for a clip that is not a studio project.

## Files

In the repository everything is on disk, the 45 music tracks included. The small `.skill` file leaves the pieces out: the first `AVL`
command then brings 56 MB, and music and the heavy frames of two themes when a piece needs them (`AVL fetch all` for everything).
They come from the reviewed version at raw.githubusercontent.com, and a file whose fingerprint differs is refused.

## Keeping it as it is

This copy is commit afaaa739 of github.com/Aaryan6/ai-video-library (MIT, see `LICENSE`), reviewed and then changed for
Arabic; `ARABIC.md` lists the changes. Do not install over it with `npx skills add`, and do not run `lib.py update` or
`--remote`: those fetch code nobody has looked at and lose the Arabic. When the person asks for a newer version, read what
changed first.
`scripts/lib.py check` verifies the library.
