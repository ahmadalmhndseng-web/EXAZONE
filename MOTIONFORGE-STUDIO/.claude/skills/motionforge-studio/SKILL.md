---
name: motionforge-studio
description: Makes finished reels and ads with MotionForge Studio, from a client's footage or from nothing. A new ad goes step by step - raw footage or not, kind of ad, 15-45 second script for ElevenLabs or Gemini, search words for references - and only then the film. For footage it takes out silences and repeated takes, opens with the best sentence, shows 38 numbered styles, waits for a choice, then edits with type behind the speaker, collage, captions and music, and exports MP4. Holds 528 ready templates, sounds and music. On request, thumbnails and carousels. Use it whenever someone wants an ad, a reel, a thumbnail or a carousel, uploads clips or a .mfs file, asks for styles or an ad script or sends a reference. Arabic too, such as "اريد اعمل اعلان", "سوي اعلان", "سكربت اعلان", "منتج هذا الفيديو", "عدل الفيديو", "احذف السكتات", "اعطني الاستايلات", "سوي ريلز", "الكلام خلف المتحدث", "موشن كرافيك", "قوالب", "حلل هذا المرجع", "ثمنيل", "كاروسيل", "صدر الفيديو", "فيديو شرح", "قصيدة", "اغنية", "قرآن", "مونتاج الشاشة".
---

# MotionForge Studio

The person who asks usually edits videos for their own clients. They want to choose the look themselves, see a preview,
ask for changes in plain words, and get a file they can hand over. Answer in their language; for Arabic, plain and short.

## 0. Which way in

* **They want an ad and have not sent a video** ("اريد اعمل اعلان", an ad for a product, a company, anything): follow `references/new-ad.md`. Four steps, one per message:
  raw footage or not, what the ad is for, script for 15, 30 or 45 seconds, search words and a reference or idea. Then the film. Start with step 1 at once; set the studio up in the background.
* **They want something explained** ("فيديو شرح", "اشرح", "شلون يشتغل"): the same four steps, with the script of "A film that explains" in `references/new-ad.md`; style 27 is made for it.
* **They sent footage to edit**: go on below.
* **They sent an example to follow**: `references/reference-video.md`.
* **They want a cover, thumbnail or carousel** ("ثمنيل", "غلاف", "كاروسيل", "كرسل"): section 7. It is content of its own and needs no video.
* **They want one scene, a counter, a whiteboard or cartoon explanation, a caption look, a sound or music** ("قوالب", "سوي مشهد", "عداد"): `references/templates.md`.
* **They want pictures around the speaker, a map or a picture inside a word** ("تأثير", "حلقة صور", "خريطة", "شبكة صور"): `references/effects.md`.
* **They want the reel in which Claude edits their clip on a computer** ("مونتاج الشاشة", "ترند كلود يمنتج", "ريل داخل اللابتوب"): that is style 26. Sections 1 and 2, the choices of `references/before-render.md`, then `references/screen.md`.
* **They want a film of real objects with huge words from a voice or a script** ("ريل سينمائي", "صور منتجات مقصوصة", a service that cannot be filmed): that is style 29. The four steps of `references/new-ad.md`, then `references/reel.md`.
* **They want an explainer or documentary reel with cut-out pictures** ("قصاصات", "وثائقي", "ستايل فوكس", "Vox style", a surprising fact, history, science): that is style 30. The same four steps, then `references/clippings.md`.
* **They want a mystery, a case or a history told with depth** ("وثائقي بعمق", "قضية", "غموض", a camera that falls back out of a detail, an old file with a marker, red light): style 31, `references/depth.md`.
* **They want the speaker in a documentary, with a map or things that light up** ("غرفة الوثائقي", "خريطة", "وثائقي وية المتحدث", a room without a cut, a gold last word): style 32, `references/room.md`.
* **They want the neon look** ("نيون الاستوديو", "كبسولات نيون", an offer in a studio of the brand's colour, words that come on like a lamp): style 33, `references/neon.md`.
* **They want the glass look** ("زجاج ونيون", a speaker in their own shop with a light word behind the head, panes of glass, a list under glass): style 34, `references/glass.md`.
* **They want the rope** ("ستايل الحبل", a poem or a proud statement by voice alone, acted out by a rope, statues and old portraits on one colour): style 35, `references/rope.md`.
* **They want two worlds** ("ستايل عالمين", a before and an after by voice alone: a paper world that breaks, a word that tears open, and the brand's own shining world behind it): style 36, `references/door.md`.
* **They want the paper collage** ("كولاج ورقي", "قصاصات ورق قديمة", "ستايل الكتب القديمة", "هل تعلم", a true story with engravings out of old books on torn paper): style 37, `references/oldbook.md`.
* **They want a film about their page or their works, to a song and without a voice** ("فيديو عن صفحتي", "الصفحة تنفجر", "فيديو يعرض اعمالي", "على انغام هاي الموسيقى"): style 38, `references/pageburst.md`.
* **They ask how to use this, how to ask for a style, or what it can do** ("شلون اطلب ستايل", "شلون استخدم السكل", "شنو تكدر تسوي"): `references/how-to-ask-ar.md`, a ready sentence for each of the 38 styles. Send the part that fits, not all of it.
* **They sent a `.mfs` file**: a project saved earlier. Set up as in section 1, `$MFS open <file> $PROJECTS/<client>`, then section 6 for the change.

**Before any new film is made**, whichever way it came in: send search words for reference videos and two choices, 1. they upload a reference, 2. you make it without one, and wait
(`references/before-render.md`). The person asked for this explicitly. A script they approved or a voice they uploaded is not the answer to it.

## 1. Get the studio ready

```bash
bash <this skill's folder>/scripts/studio.sh
```

It prints `MFS=` (the command) and `PROJECTS=` (where client projects go). The first run on a new machine downloads
1.2 GB and takes a few minutes: start it in the background straight away and tell the person. If a download is refused, say which host is blocked.

This skill works the same in Claude Code and in Google Antigravity. In Antigravity, on Windows, or anywhere on the person's own computer, read `references/programs.md` first: how to run the commands and how to hand over files there.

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

### Clean the speech, best sentence first

For every raw video of someone talking, without being asked: `$MFS tidy P > plan.txt`, edit the plan as `references/tidy-speech.md` says, `$MFS tidy P --load plan.txt`.
Silences and repeated takes go, the speech is put in a professional order, and the film opens with its best sentence as the hook. The person asked for this as a standing wish.
The tool only proposes: read the whole speech and decide yourself, and never let a cut change what the speaker meant.

## 3. Show the styles, search words and two choices, then stop

Write a headline from what is actually said (2 to 5 words), then:

```bash
$MFS menu $PROJECTS/<client> --headline "ماك بوك\nبأنسب سعر"
```

(In bash, write the line break as `$'ماك بوك\nبأنسب سعر'`.) This makes one numbered picture of all 38 styles on their own footage in
about a minute and a half. Send the picture and recommend two or three with the reason (see `references/styles.md`). In the same message give the tidied speech (the hook, the new order, what went out, length before and after), the search words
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
For styles 1 (`scene`), 13 (`collage`), 14 (`brand_motion`), 15 (`app_pop`), 16 (`space`), 17 (`agency`), 18 (`world`), 19 (`halftone`), 20 (`app3d`), 21 (`poem`), 22 (`magazine`), 23 (`journey`), 24 (`diorama`), 25 (`tower`), 27 (`tale`) and 28 (`duo`) read their sections in `references/styles.md`: they need a brief file to be at their best.

Style 26 (`screen`, مونتاج الشاشة) is not made with `edit` and `preview`: once they chose it, follow `references/screen.md`.
Styles 29 (`reel`, ريل سينمائي), 30 (`clippings`, قصاصات وثائقية), 31 (`depth`, وثائقي بعمق), 32 (`room`, غرفة الوثائقي), 33 (`neon`, نيون الاستوديو), 34 (`glass`, زجاج ونيون), 35 (`rope`, الحبل), 36 (`door`, عالمين), 37 (`oldbook`, كولاج ورقي) and 38 (`pageburst`, الصفحة تنفجر) neither: follow `references/reel.md`, `references/clippings.md`, `references/depth.md`, `references/room.md`, `references/neon.md`, `references/glass.md`, `references/rope.md`, `references/door.md`, `references/oldbook.md` and `references/pageburst.md`.

Where no style covers a moment, take a ready piece from `templates/` and lay it over the film (`references/templates.md`).
On a spoken word, over any style: a 3D ring of pictures around the speaker, black and white prints, a grid of pictures, a map card, a picture inside a word, or a proof: a real customer's comment as a card with a highlighter over the line that counts: `$MFS effect` (`references/effects.md`).

An uploaded song, poem, recitation of the Quran or bare voice without footage: styles 21 and 23; a short voice that sells or teaches: also 24, which needs Blender (`$MFS setup --blender`) and hours for a final film, so show 8 to 10 seconds first. The Quran only ever as style 23 describes: verses out of the checked mushaf, no music, nobody shown, every verse read by a person who knows before the final film.

Three rules for every film with a speaker, whatever the style:

* the speaker is on screen for at least half of it, and a picture that hides them stays 3.5 seconds at most;
* the first two seconds say what it is about to somebody with the sound off: a headline of 2 to 5 words and the thing itself; and what the hook promises is answered before the end;
* a clip or picture comes on the word that names it, not before, and each one once if there are enough of them.

**Sound comes out of the library, in every film that needs it, from the first preview on**: a track and effects chosen for what the film says, not the plain bed the studio draws by itself. How: `references/templates.md`, "Sounds and music". Left as they are: a recording that has its own music, a song of the client, a style that has none on purpose, and the Quran, which never gets music or effects.

Prices, phone numbers, offers and addresses come from the footage or the person. If one is missing, leave it out and say so.

## 5. Check it yourself, then send it

First `$MFS check P`, for every film of every style, preview and final: it finds a voice or words out of time, slips of spelling, numbers nobody gave, unclean transitions and music over the voice, and lays those moments out in one picture. Open the picture, repair, draw again, check again. What each line means: `references/check.md`. Nothing goes out with a `FAIL`.

Look at `review/round-NN/frames.jpg` and at close-ups of every moment where type sits behind the person (in styles 13 to 25 and 27: of every scene). Check:

* the type and the speaker are two separate layers: clean hair and shoulder edges, no letter showing through the body;
* hair, hands and what they hold look as filmed: put a close-up beside the same moment of the footage; a cut-out look is a reason to send nothing yet;
* each big word can still be read, including the dots: an Arabic word with a dot hidden or added is a different word;
* nothing covers the face, captions match the voice, spelling is right;
* every line of the printed report says `ok`; explain any `WARN`. `still picture` means that hardly anything moves for four seconds or more: repair it, do not explain it away.

If the person wants no contact at all between head and type, use `$MFS edit P --behind clear`.
Fix what you find, then send the preview video itself, and say what is a stand-in (drawn product, synthesised music).

## 6. Changes and export

For one change use `set`, `move`, `add-layer`, `remove-layer`, `undo` (recipes in `references/changes.md`). `edit` rebuilds everything and drops
hand-made changes. Preview again after each round.

Export only after the person says in their own words that they approve the latest preview. Their approval is about that
version, so any later change needs a new preview and a new yes.

```bash
$MFS approve P --reviewer "<name>" --said "<their words>"
$MFS export P --no-package                   # the final MP4 in 4K (2160x3840 for a reel)
$MFS save P --to <folder for files you send>/<client>.mfs     # the whole project in one small file
```

The final is 4K: type and drawings are drawn anew at that size. It takes about four times as long as the normal size, so run it in the background.
Library layers must be drawn for it with `--scale 2` before the export (`references/templates.md`). Footage filmed smaller only gets enlarged: say so once.
`--size hd` gives 1080x1920, when the person wants a smaller file.

Send `renders/<client>-final.mp4` and the `.mfs` file. The machine is temporary, and the `.mfs` file is what lets the work go on:
in any later conversation the person uploads it with the change they want ("غير الكلمة", "بدل اللون", "سوي نسخة 15 ثانية"), and
`$MFS open <file> P` brings back the footage, every edit, the cut-outs and the approvals. Then change, preview and export as usual.

Do all editing here. Offer no layers and no steps for other editing programs. Only if the person asks for them, `$MFS export P`
without `--no-package` also writes ProRes layers with `timeline.xml` for Premiere Pro or DaVinci Resolve: about 85 MB per second of
video, slow to write, and not tried in either program.

## 7. Thumbnail and carousel

Only when the person asks for it in the conversation; the person said so. Do not make them after an export, and do not add them to a delivery unasked. If they ask for one of the two, make that one.
They are social media content of their own, separate from any video: own topic, own words, own picture idea, with a caption. Do not retell the ad. Creative and on trend, not a tidy template. How: `references/social.md`.

## A reference video

When the person sends a video as an example to follow ("مرجع", "حلله", "سوي مثله"), it is not footage to edit. Follow
`references/reference-video.md`: `$MFS study` lays out and measures every frame, then you look at all of them and report every move.

## Keep in mind

* Colours are the brand's own two or three. A colour from a reference or a style that is not theirs is exchanged for one of them.
* When they ask for "the same as the reference", lay both side by side, moment by moment, before sending: moves, transitions, type and sound.
* The person's files are copied and checksummed; never write to `sources/` or to the originals.
* The project folder is not committed to git, and the machine may be temporary. Send finished files and the `.mfs` file to the person.
* Do not alter a real person's face or body, and do not reuse a reference video's footage or music: follow its rhythm and moves instead.
* The cut-out works on people. For a product in the foreground draw a roto shape (`documentation/TIMELINE.md` in the studio).
