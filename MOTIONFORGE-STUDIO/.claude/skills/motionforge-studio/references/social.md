# Cover (thumbnail) and carousel

Still pictures for the post of a film that exists in the studio. If only a finished video was sent, `$MFS new` and `$MFS analyze` it first, and `$MFS edit` it so that there is a timeline.

```bash
$MFS social P > plan.json                       # colours, type, pictures, sharpest faces and what is said, as a first plan
$MFS social P --load plan.json                  # draws renders/social/, checks it, prints what to look at
$MFS social P --load plan.json --only carousel  # one part only
```

All keys and kinds of slide: `documentation/SOCIAL.md` in the studio folder.

## Write the words, do not leave the draft

The draft only copies sentences from the film. Rewrite all of it:

* **Cover:** three really different ideas, not three colours of one: a question or a gap, a promise with the product, the person or the moment of action. 2 to 5 words each.
  It has to work at the size of a stamp, so read it on the row of small pictures in `sheet-thumbnails.jpg`.
* **Carousel:** one thought per slide, 5 to 7 slides: hook, why it matters, what there is (`grid`), what changes for them, how to order (`steps`), end with name and button.
  Each slide should make the next one wanted. Whoever never saw the film has to understand it.
* Use the speaker's or the script's own dialect. Say nothing that the film, the script or the client did not: no prices, numbers, ratings, or services. If a
  slide names goods, take the ones shown in the film and tell the person to check that the client sells them.
* Contact details only if the person gave them. If they are missing, leave them out and say so.

## Pictures

* A speaker sells more than a frame with type: use `{"person": t}` with a second from `good_faces`. Look at the face: eyes open, mouth not half-way through a word, hair edge clean. Otherwise try another second.
* The person is only cut out and placed. Never change face, body or clothes.
* Real product pictures come before drawn ones. A logo: `$MFS add P logo.png --as logo`, then `"logo": "logo"`.
* Colours come from the film. If the client's colours are known and differ, write them into `colors`.

## Look at everything

Open both sheets, then every cover and at least the grid, the list and the last slide at full size. Check spelling, dots of the letters, order of English amounts in Arabic
lines, nothing across a face, pictures sharp. The report must say `ok` on each line; for `WARN` shorten the words.

## Send

The covers as separate PNG files, the slides in order, and the two sheets. Number the covers and ask which one they want. Say briefly:

* the cover is 1080x1920 and set as the reel's cover when posting; its words lie in the 3:4 part the profile shows. For YouTube make one with `"size": "youtube"`;
* slides are 1080x1350, uploaded in the order of their numbers.

A film that is already approved stays approved: covers and slides do not touch it. They are kept in the project, so save the `.mfs` file after making them.
