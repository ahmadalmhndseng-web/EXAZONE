---
name: paper-collage
description: Turns a topic into a finished paper collage explainer video - old engravings cut out with a white scissor edge, torn paper, ransom-note titles, English voice, captions, calm music, a side panel and a timeline, 1920x1080, 15 to 30 seconds. Use it for a true-story, science, history or "did you know" explainer in a collage, cut-out, vintage or old-book look. Arabic requests too, such as "كولاج ورقي", "فيديو كولاج", "قصاصات ورق قديمة", "ستايل الكتب القديمة", "فيديو معلومة". For coloured paper shapes without old art use paper-cut-motion.
---

# Paper collage video kit

Turn the topic into a finished video. If there is no topic, pick a surprising true story yourself.

## Start
Work in a copy outside the repository: setup downloads about 350 MB and every build writes hundreds of frames.

    cp -r <this folder>/kit <work folder> && cd <work folder>
    bash setup.sh
    bash build.sh

The untouched kit builds a finished example about octopus hearts, in about a minute. Look at it with
`bash build.sh check 0,2,5,9,12` and open check.jpg. Then replace script.json, art.json and video.js in the copy.
Leave engine.js and the tools alone.

## Limits
- **Arabic does not work as it is.** The Kokoro voice has no Arabic, ransom() draws letter by letter and so breaks the
  joins, the fonts are Latin, and the panel and timeline run left to right. Tell the person before starting an Arabic video.
- The size is fixed at 1920x1080. 9:16 and 4K need changes to engine.js.

## Make a new video
1. **Facts.** Look the topic up. Use only numbers that two good sources agree on. If a number is a claim, write "claimed". No facts, no video.
2. **Story.** 4 to 7 lines in script.json. Line 1 is the hook and names the strange thing. One idea per line, under 14 words. End on a twist that leads back to the first picture, because the video loops. Put "..." where the voice should wait: the caption switches there. Write numbers as words in "say" and as digits in "caption".
3. **Pictures.** Real old art looks far better than drawn shapes. `python3 find_art.py book "Latin name"` for animals and plants, `python3 find_art.py museum "word"` for people, machines and objects. Compare them with `python3 sheet.py <image> <image>` and open check.jpg. Check the date and rights: old books and CC0 only. Choose a full body on clean paper. Never use a photo of a living person.
4. **Cut out.** In art.json: "crop" is the part of the page [top, bottom, left, right] from 0 to 1. On clean paper give only a "box" in pixels and it cuts by itself. If something touches the drawing, run `python3 sheet.py grid <image> top bottom left right`, open grid.jpg and trace a "polygon" of 30 to 80 points just around the figure. If a cut-out has holes, raise "fill" (0.01, 0.03). "style" is engraving, photo or color. For moving legs or arms, cut the body and one limb apart and use puppet().
5. **Scenes.** One function per line in video.js. Tools: bg(paper), strip(y0,y1,seed,paper) for torn ground, torn(points,seed,paper), cut(points,paper or #color), spr(name,x,y,height,{r,flip}), puppet(), ransom('WORD',x,y,size,start,{maxw,seed}), label('TEXT',x,y,size,start,{r,c,ink}), slapped(start,id,x,y,r,draw), sun(), wheat(), hill(), cam(). Papers: cream red black gold ochre kraft white blue, plus your own under "papers" and "pages".
6. **Look, fix, look.** `python3 make_art.py`, `python3 make_voice.py`, `python3 make_sound.py`, then `bash build.sh check` with two moments per scene. Fix what you see. Finish with `bash build.sh` and give the person video.mp4.

## What makes it good
- The first frame is the thumbnail: big subject, two-word title, all visible at 0 seconds (start time -9).
- One subject per scene, large enough to run off the edge. Subject on one side, words on the other.
- Something moves or slaps in at least every second, on the word that names it.
- Two or three colors per scene from the same papers. Change the background every scene.
- Never cover a face, a title or the caption zone (y 960 to 1050).
- Music stays far under the voice (music_db -21). No jokey sounds.
- "from" in the side panel names the real source. Never invent one.
- Show violence and death as paper and numbers, never as blood.

## If something fails
- No internet to amazonaws.com: draw the subject from cut() shapes instead of old art, and tell the person.
- No browser: `npx playwright install chromium`, or set CHROME to an installed Chrome.
- Free parts used: Kokoro voice (Apache 2.0), Google Fonts, Biodiversity Heritage Library, Smithsonian Open Access. No paid tools or keys.
