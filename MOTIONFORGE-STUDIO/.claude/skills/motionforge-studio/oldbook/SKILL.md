---
name: paper-collage
description: Turns a topic into a finished paper collage explainer video - old engravings cut out with a white scissor edge, torn paper, ransom-note titles, voice, captions, music, a panel and a timeline, 15 to 30 seconds. Two versions - Arabic reels in 9:16 with joined letters, Arabic voice, word-by-word captions and sounds from the ready library, up to 4K; and English 1920x1080. Use it for a true-story, science, history or "did you know" explainer in a collage, cut-out, vintage or old-book look. Arabic requests too, such as "كولاج ورقي", "فيديو كولاج", "قصاصات ورق قديمة", "ستايل الكتب القديمة", "فيديو معلومة", "هل تعلم". For coloured paper shapes without old art use paper-cut-motion.
---

# Paper collage video kit

Turn the topic into a finished video. If there is no topic, pick a surprising true story yourself.

## Start
For a project of MotionForge Studio (`project.json`) this is style 37: use `scripts/oldbook.sh` of that skill, as its `references/oldbook.md` says, not `new.sh`.

Work outside the repository: every build writes hundreds of frames. `new.sh` copies the kit there and sets it up.

    bash <this folder>/new.sh <work folder> ar     # Arabic reel, 1080x1920. The default for an Arabic request
    bash <this folder>/new.sh <work folder>        # English, 1920x1080; setup downloads about 350 MB

The untouched kit builds a finished example about octopus hearts: `bash build.sh`, about a minute. Look at it with
`bash build.sh check 0,2,5,9,12` and open check.jpg. Then replace script.json, art.json and video.js in the copy.
Leave engine.js and the tools alone.

## The Arabic version
The steps further down hold for both; this is what differs.

- **Layout.** Canvas 1080x1920. Titles y 230 to 600, subject y 450 to 1200, caption at 1300, panel from 1400. The timeline
  runs from the right. `"panel":false` in script.json gives the whole frame to the collage, with the caption at 1480.
- **Lines.** "say" and "caption" need the same number of parts: n parts in "say", separated by "...", and n strings in
  "caption". Put vowel marks in "say" wherever a word could be misread, none in "caption". Where a part has the same number of words
  in both, the spoken word turns red; digits for a number of several words switch that off for the part.
- **Titles.** `ransom('ثلاثة قلوب',x,y,size,start,{maxw,seed})`, `|` starts a new line. Words are cut only after letters
  that never join the next one, so shapes stay right; `whole:true` keeps each word on one scrap. Two words read best, maxw 930.
  Change `seed` until fonts and colours look good. `label()` takes Arabic as it is.
- **Voice.** "voice" is any Arabic Edge voice (`edge-tts --list-voices | grep ar-`): ar-SA-HamedNeural, ar-IQ-BasselNeural,
  ar-EG-SalmaNeural ... with "rate" and "pitch". "pause" is the longest silence kept (0.38). `make_voice.py` prints the
  second of every word: put titles, slaps and sounds on those.
- **Own recording** (ElevenLabs, a voice actor): one file per line in my_voice/, 0.mp3, 1.mp3 ... It replaces the free voice; the
  caption then changes at the longest pause, without red words (made through the studio, style 37, they turn red there too). Prefer it for a client's ad: the free voice is the read-aloud
  service of the Edge browser, used unofficially, with no licence for commercial use.
- **Sounds.** Music and effects come from the ready library, in sounds/. "music" is a track name in sounds/music.json
  (jazzhop-lofi, detective-noir, heist-groove ...; downloaded when first used), "music_from" its start second. "sounds" is [effect, second, how many,
  seconds between]: paper-flick, paper-slide, tape-rip, pop, hit, swipe, marker ... The music steps back under speech by itself.
- **4K.** Once the person approves the preview: `bash build.sh 4k` gives video-4k.mp4, 2160x3840, text and paper edges
  drawn at that size. Old art stays as sharp as its scan, so choose large scans for big subjects.

## The English version
1920x1080 only, music and effects made by the code, Kokoro voice. Arabic words break in it.

## Make a new video
1. **Facts.** Look the topic up. Use only numbers that two good sources agree on. If a number is a claim, write "claimed". No facts, no video.
2. **Story.** 4 to 7 lines in script.json. Line 1 is the hook and names the strange thing. One idea per line, under 14 words. End on a twist that leads back to the first picture, because the video loops. Put "..." where the voice should wait: the caption switches there. Write numbers as words in "say" and as digits in "caption".
3. **Pictures.** Real old art looks far better than drawn shapes. `python3 find_art.py book "Latin name"` for animals and plants, `python3 find_art.py museum "word"` for people, machines and objects. Compare them with `python3 sheet.py <image> <image>` and open check.jpg. Check the date and rights: old books and CC0 only. Choose a full body on clean paper. Never use a photo of a living person.
4. **Cut out.** In art.json: "crop" is the part of the page [top, bottom, left, right] from 0 to 1. On clean paper give only a "box" in pixels and it cuts by itself. If something touches the drawing, run `python3 sheet.py grid <image> top bottom left right`, open grid.jpg and trace a "polygon" of 30 to 80 points just around the figure. A picture of your own: "file" in place of "url", with "style":"own" to keep its colours; a PNG with a clear ground is taken as it is cut, "whole":true keeps the whole picture. If a cut-out has holes, raise "fill" (0.01, 0.03). "style" is engraving, photo or color. For moving legs or arms, cut the body and one limb apart and use puppet().
5. **Scenes.** One function per line in video.js. Tools: bg(paper), strip(y0,y1,seed,paper) for torn ground, torn(points,seed,paper), cut(points,paper or #color), spr(name,x,y,height,{r,flip}), puppet(), ransom('WORD',x,y,size,start,{maxw,seed}), label('TEXT',x,y,size,start,{r,c,ink}), slapped(start,id,x,y,r,draw), sun(), wheat(), hill(), cam(). Papers: cream red black gold ochre kraft white blue, plus your own under "papers" and "pages".
6. **Look, fix, look.** `python3 make_art.py`, `python3 make_voice.py`, `python3 make_sound.py`, then `bash build.sh check` with two moments per scene. Fix what you see. Finish with `bash build.sh` and give the person video.mp4.

## What makes it good
- The first frame is the thumbnail: big subject, two-word title, all visible at 0 seconds (start time -9).
- One subject per scene, large enough to run off the edge. Subject on one side, words on the other.
- Something moves or slaps in at least every second, on the word that names it.
- Two or three colors per scene from the same papers. Change the background every scene.
- Never cover a face, a title or the caption zone (y 960 to 1050; in the Arabic version 1230 to 1370).
- Music stays far under the voice (music_db -21). No jokey sounds.
- "from" in the side panel names the real source. Never invent one.
- Show violence and death as paper and numbers, never as blood.

## If something fails
- No internet to amazonaws.com: draw the subject from cut() shapes instead of old art, and tell the person.
- No browser: `npx playwright install chromium`, or set CHROME to an installed Chrome.
- "certificate verify failed" in make_voice.py: point SSL_CERT_FILE at the machine's CA bundle.
- Free parts used: Kokoro voice (Apache 2.0), Google Fonts, Biodiversity Heritage Library, Smithsonian Open Access. No paid tools or keys.
