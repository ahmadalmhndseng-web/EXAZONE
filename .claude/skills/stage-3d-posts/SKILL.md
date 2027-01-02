---
name: stage-3d-posts
description: Makes a carousel (4:5) and a reel (9:16, up to 4K) in one approved look - realistic 3D objects as visual jokes on a lit stage, rendered with Blender, the key word on a tilted ribbon, torn paper with the reply in handwriting, cuts on the beat, music and effects - in the colours and with the logo of any brand, with Arabic words. Use it for "كاروسيل 3D", "ريل 3D", "مجسمات", "نفس أسلوب واقع المونتير", "استعارة بصرية", "ورق ممزق", "سوي بوست مثل بوست Ahmed edit", a post about what customers say, mistakes, myths or offers, or when someone wants a carousel turned into a reel. Not for editing footage of a speaker.
---

# 3D stage posts

One `plan.json` gives a carousel and a reel. The look was approved by the user on 1 January 2027: see
`references/example-carousel.jpg` and `references/example-reel.jpg` before you start, and match that level. Answer in the
person's language; for Arabic, short and plain.

What makes the look, and must stay: **one object per slide that says the joke without words**; dark and light slides in turn;
two or three large words, the key one on the ribbon; a short reply on the torn paper.

`K` below is this folder.

## 1. What you need from the person

* Brand: name, main colour, logo if there is one. Known from the conversation or the files? Do not ask again.
* Topic. None given? Offer three in one line each and let them pick. Good ones: what customers say and the answer, mistakes,
  myth and truth, a question heard every day. Not a list of services.
* Carousel, reel or both. The carousel comes first: it takes minutes, and its words and objects are the plan of the reel.

Facts must be true: no invented prices, offers, numbers, reviews or contact details.

If they sent reference pictures, their style has to be visible in the first version, with objects of your own, never copied ones.

## 2. The idea

For every line, name the object that shows **what it feels like**, not what it says: "a small edit" is a bomb, "make it
amazing" is a crystal ball, "the last version" is a tower that falls. Write the list (line, object, what it does) and check:
would somebody smile with the words covered? If not, another object.

Ready objects: `bomb` `clock` `crystal` `phone_logo` `keys` `tower` `gift` `coins` `logo`; what each is for and takes is in
`references/plan.md`. A new topic nearly always needs one to three new ones: write them in `<project>/objects.py`, see
`references/objects.md`. Do not press a topic into the ready objects, and do not give two posts of one client the same set.

## 3. Make it

```bash
bash K/scripts/setup.sh                    # Blender, once per machine, about 1 GB, a minute
python3 K/scripts/make.py check  PROJECT   # mistakes in the plan, times
python3 K/scripts/make.py look   PROJECT   # quick slides in about a minute -> out/look.jpg
python3 K/scripts/make.py stills PROJECT   # finished slides 2160x2700 -> out/slide-N.png, out/sheet.jpg
python3 K/scripts/make.py moves  PROJECT   # seven moments of each scene -> out/moves.jpg
python3 K/scripts/make.py preview PROJECT  # the reel -> out/preview.mp4, out/reel-sheet.jpg
python3 K/scripts/make.py final  PROJECT   # 4K -> out/final-4k.mp4
```

Start from `examples/ahmed-edit/plan.json`; put the project where the repository keeps posts (`posts/<client>-<topic>/`).
`--only 2,5` renders some scenes. Renders are kept and reused: words, effects and sounds change in a minute without a new
render; another colour, object or length of a scene renders again. `preview` and `final` take long (`check` says how long):
run them in the background, tell the person the time, and do not wait in silence.

Order: `look`, read it, fix, `stills`, send. For the reel: `moves`, fix, `preview`, send, **wait for approval**, then `final`.

## 4. Look before you send

Open the sheets and then single frames at full size. What went wrong before:

* the ribbon covers the part that carries the joke (a bell, the fuse, the arrow): move the object left or lower, or make it smaller;
* something white behind a word looks like another dot on an Arabic letter;
* a sign or letter in the object is not readable, or Arabic letters on it are not joined: words go on objects with `label()`;
* the first frame is not a finished cover;
* too many words for the seconds they stay.

The music is composed on the scenes by the `beat-sync-music` skill (its rules hold here), and `preview` ends with its check,
which has to say ok. You cannot hear the sound: say so, and ask the person to listen.

## 5. Hand over

Carousel: slides in order, one sentence on the idea, a caption in the client's dialect (first line stops the thumb, one request,
3 to 6 hashtags, no contact details that were not given). Reel: the preview, its length, what to look at, and that the objects
are softer in the preview. In the 4K file words and paper are drawn at 2160x3840 and the objects at 1080x1920 and enlarged;
`--percent 200` draws them in full 4K too and takes about four times as long. Say which one you sent.

Needs: node with Playwright and a Chromium, ffmpeg, Python with Pillow and numpy, the `beat-sync-music` skill (the packed copy has its
`beat.py` inside), and for music and effects either the `ai-video-library` skill beside this one or the folder `assets/sound`, which the packed copy of this skill carries.
