---
name: take-it-apart
description: Builds a 3D scroll website that takes a machine apart and puts it back together - skin off, frame, engine in a labelled row, full teardown, then the machine at work - drawn entirely in code with three.js, as one HTML file that opens anywhere. Use it for a 3D product page, an exploded view, a scroll-driven landing page or a "what is inside" site for a car, watch, phone, engine, camera or any device. Arabic requests too, such as "موقع ثلاثي الأبعاد", "موقع 3D", "موقع يتفكك مع التمرير", "تفكيك المنتج", "صفحة منتج 3D", "عرض أجزاء الجهاز". Not for 3D printing or CAD files, and not for videos.
---

# Take it apart: 3D scroll website

Build a 3D website where scrolling takes a machine apart and puts it back together. No machine given? Ask for the
client's product if this is for a client; otherwise pick one with a shape everyone knows.

## Start
Work outside the repository. `new.sh` copies the kit there, sets it up and builds the example, an SR-71 Blackbird.

    bash <this folder>/new.sh <work folder> ar     # Arabic, right to left, WhatsApp button. The default for an Arabic request
    bash <this folder>/new.sh <work folder>        # English

out/index.html is the site: one file, no server, no outside requests. Rebuild with `python3 build.py`.

## Before giving it to a client
- The example's words, numbers, markings ("U.S. AIR FORCE", 17972, NO STEP) and the "afterburner" button belong to the
  jet. Replace all of them, in src/page.html, and in planTextures(), finTexture(), LABELS and the big word in src/main.js.
- The orange button (#copy) is hidden in this kit. Give the last stop the client's own call to action, such as a WhatsApp
  or order link, as a new `<a>`.
- build.py of the Arabic version says NOT READY FOR A CLIENT until SITE has a real WhatsApp number. Open the button's link once.

## The Arabic version
- **SITE** at the top of src/page.html holds the big word, the part names, the sound texts, the end number of the second
  counter and the WhatsApp number and message. All other words are in the page below it.
- **Mirrored scene.** `rtl:true` films the other side of the machine: it faces left, text stands on the right, and
  sun and lights follow. Keep writing KEYS as in the English version (z positive, `side` -1 = text on the left); the code turns them.
  The side facing the camera is the one built with sd = -1, so give both sides the same detail, or `F` in main.js its side.
- **Fonts.** Changa for headlines, IBM Plex Sans Arabic for text. Another font goes in setup.sh, build.py and the CSS. No letter-spacing:
  it cuts the joins. After changing fonts delete fonts/*.woff2.
- **Text.** Headlines of one or two words, short sentences, digits 0-9.

## Look at it
`node shot.mjs 0,0.33,0.62,0.76,1` saves out/s0.jpg and so on. The numbers are how far down the page you are, from 0 to 1. Open the pictures and judge them. It runs without a graphics card.

## Make a new machine
1. **Facts.** Look up the real size, layout and the names of the big parts. Use only numbers that a good source gives. Write down where each part starts and ends along the length.
2. **Shape** (src/air.js). Every surface is a formula. `table()` turns a short list of measurements into a smooth body, `surf()` turns a formula into a surface, `lathe()` makes round parts, `box()` and `ringAt()` do the rest. Build the outside as separate panels, because those are the parts that lift off. Compare with photos from the side, the top and the front.
3. **Inside.** Give it at least three layers: skin, frame, and the thing people want to see (an engine, a movement, a battery). Bare metal inside against dark paint outside is what makes it pop.
4. **Taking apart.** `add(group, pieces, direction, order, tilt)`. Direction is in metres. Order from 0 to 0.65 makes parts leave one after another.
5. **Story** (KEYS in src/main.js). One row per stop: place on the page, camera, what it looks at, zoom, and how far each group is apart. Five stops: the whole machine with its name behind it, the skin off, the heart in a row with labels, everything apart from above, and then the machine doing what it was built for in a new place.
6. **Words** (src/page.html). A headline of one to three words and one or two short sentences per stop. Text always sits on the empty side of the picture.
7. **Look, fix, look.** Check every stop at 960x540 and at 390x844 (`node shot.mjs 0,0.33,0.62,1 390 844 m`). Fix what you see, then look again.

## What makes it good
- Low sun behind the machine, a cool light in front, wet ground that mirrors it. Never flat light.
- The first screen must work as a still picture.
- Paint is never one plain color: panel lines, rivets, wear and small markings are drawn in code.
- Something moves at every point of the scroll, but only one idea per stop.
- If a surface looks pale or see-through, its last `surf()` value (flip) is wrong.
- No logos of real companies. Do not claim anything you did not look up.

## Free parts used
three.js (MIT), esbuild (MIT), Google Fonts (OFL). No paid tools or keys.
