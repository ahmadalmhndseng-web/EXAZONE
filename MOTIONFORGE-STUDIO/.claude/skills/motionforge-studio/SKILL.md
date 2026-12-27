---
name: motionforge-studio
description: Makes finished reels and ads with MotionForge Studio, from a client's footage or from nothing. For a new ad it goes step by step - raw footage or not, kind of ad, script for 15, 30 or 45 seconds ready for ElevenLabs or Gemini, search words for reference videos with two choices - and only then builds the film. For footage it shows 16 numbered styles on it first, waits for a choice, then edits with type behind the speaker, collage or brand motion, captions, music and effects, and exports MP4 plus a layered project after approval. Use it whenever someone wants an ad, a reel or motion graphics for a product, shop or company, uploads clips to edit, asks for styles or an ad script, or sends a reference video to take apart, even if they never name the studio. Arabic requests belong here too, such as "اريد اعمل اعلان", "سوي اعلان", "سكربت اعلان", "منتج هذا الفيديو", "عدل على الفيديو", "اعطني الاستايلات", "سوي ريلز", "الكلام خلف المتحدث", "كولاج", "موشن كرافيك", "حلل هذا المرجع", "صدر الفيديو".
---

# MotionForge Studio

The person who asks usually edits videos for their own clients. They want to choose the look themselves, see a preview,
ask for changes in plain words, and get a file they can hand over. Answer in their language; for Arabic, plain and short.

## 0. Which way in

* **They want an ad and have not sent a video** ("اريد اعمل اعلان", an ad for a product, a company, anything): follow `references/new-ad.md`. Four steps, one per message:
  raw footage or not, what the ad is for, script for 15, 30 or 45 seconds, search words and a reference or idea. Then the film. Start with step 1 at once; set the studio up in the background.
* **They sent footage to edit**: go on below.
* **They sent an example to follow**: `references/reference-video.md`.

**Before any new film is made**, whichever way it came in: send search words for reference videos and two choices, 1. they upload a reference, 2. you make it without one, and wait
(`references/before-render.md`). The person asked for this explicitly. A script they approved or a voice they uploaded is not the answer to it.

## 1. Get the studio ready

```bash
bash <this skill's folder>/scripts/studio.sh
```

It prints `MFS=` (the command) and `PROJECTS=` (where client projects go). The first run on a new machine downloads
1.2 GB and takes a few minutes: start it in the background straight away and tell the person. If a download is refused, say which host is blocked.

## 2. Look before you show anything

```bash
$MFS new $PROJECTS/<client> <video> [more clips]
$MFS analyze $PROJECTS/<client>
$MFS transcript $PROJECTS/<client> > words.txt
```

Look at a few frames and read the words. Speech recognition gets dialect, brand names and numbers wrong, and every
caption, keyword and counter depends on them, so correct `words.txt` and load it with `$MFS transcript P --load words.txt`.
Correct only what you are sure of from context; list doubtful names, places and prices for the person to confirm.
`256GB{two hundred fifty six gigabytes}` displays the short form, timed by the spoken words.

## 3. Show the styles, search words and two choices, then stop

Write a headline from what is actually said (2 to 5 words), then:

```bash
$MFS menu $PROJECTS/<client> --headline "ماك بوك\nبأنسب سعر"
```

(In bash, write the line break as `$'ماك بوك\nبأنسب سعر'`.) This makes one numbered picture of all 16 styles on their own footage in
about a minute and a half. Send the picture and recommend two or three with the reason (see `references/styles.md`). In the same message give the search words
and the two choices of `references/before-render.md`: 1. they upload a reference video, 2. a number from the picture. Ask there too for
whatever is missing: phone or handle, address, logo, product photos, wanted length.

Then end the turn. Do not run `edit` or `preview` before they choose: the person asked for this order because a finished
edit in the wrong style wastes their time. Skip the menu only if they already named a style or gave a reference to follow.

## 4. Edit in the chosen style

```bash
$MFS edit P --style 3 --keywords "كلمة,كلمة" --cta "اسم المحل" --cta-button "تواصل ويانا" --cta-handle "07..."
$MFS preview P
```

`--style` takes the number or the name. Add a logo or music first with `$MFS add P logo.png --as logo`, `$MFS add P song.mp3 --as music`.
For styles 1 (`scene`), 13 (`collage`), 14 (`brand_motion`), 15 (`app_pop`) and 16 (`space`) read their sections in `references/styles.md`: they need a brief file to be at their best.

Prices, phone numbers, offers and addresses come from the footage or the person. If one is missing, leave it out and say so.

## 5. Check it yourself, then send it

Look at `review/round-NN/frames.jpg` and at close-ups of every moment where type sits behind the person (in styles 13 to 16: of every scene). Check:

* the type and the speaker are two separate layers: clean hair and shoulder edges, no letter showing through the body;
* hair, hands and what they hold look as filmed: put a close-up beside the same moment of the footage; a cut-out look is a reason to send nothing yet;
* each big word can still be read, including the dots: an Arabic word with a dot hidden or added is a different word;
* nothing covers the face, captions match the voice, spelling is right;
* every line of the printed report says `ok`; explain any `WARN`.

If the person wants no contact at all between head and type, use `$MFS edit P --behind clear`.
Fix what you find, then send the preview video itself, and say what is a stand-in (drawn product, synthesised music).

## 6. Changes and export

For one change use `set`, `move`, `add-layer`, `remove-layer`, `undo` (recipes in `references/changes.md`). `edit` rebuilds everything and drops
hand-made changes. Preview again after each round.

Export only after the person says in their own words that they approve the latest preview. Their approval is about that
version, so any later change needs a new preview and a new yes.

```bash
$MFS approve P --reviewer "<name>" --said "<their words>"
$MFS export P          # MP4 + package; --no-package for the MP4 alone
```

Send `renders/<client>-final.mp4`. The layered package is about 85 MB per second of video: say where it is, and that it
opens in Premiere Pro or DaVinci Resolve through `timeline.xml` (its structure is checked, but it has not been opened in either program).

## A reference video

When the person sends a video as an example to follow ("مرجع", "حلله", "سوي مثله"), it is not footage to edit. Follow
`references/reference-video.md`: `$MFS study` lays out and measures every frame, then you look at all of them and report every move.

## Keep in mind

* The person's files are copied and checksummed; never write to `sources/` or to the originals.
* The project folder is not committed to git, and the machine may be temporary. Send finished files to the person.
* Do not alter a real person's face or body, and do not reuse a reference video's footage or music: follow its rhythm and moves instead.
* The cut-out works on people. For a product in the foreground draw a roto shape (`documentation/TIMELINE.md` in the studio).
