# Cover (thumbnail) and carousel, on request

Still pictures for the post of a film that exists in the studio. If only a finished video was sent, `$MFS new`, `analyze` and `edit` it first, so that there is a timeline.

```bash
$MFS social P > plan.json                       # colours, type, pictures, sharpest faces, what is said
$MFS social P --load plan.json                  # draws renders/social/, checks it, prints what to look at
$MFS social P --load plan.json --only carousel  # one part only
```

Layers, colours and slide kinds: `documentation/SOCIAL.md` in the studio folder. Read it before composing.

## The idea first

The person turned down neat slides with a heading, a circle and a row of products. What they liked grows out of one thought of the film that can be **seen** without reading:

* Look for it in the name, the product or the hook: a letter that holds the goods like a basket, the dot that is missing, the button that gets pressed, the thing blown up until it leaves the frame,
  the question typed into a search field, the order as a chat.
* Let one thing carry it through everything. In the film for "نون" the orange dot is missing on slide 1, fills slide 2, is the button on slide 5 and sits in the name on slide 6.
* Three covers are three different ideas, not one in three colours: for example a riddle, the product as hero, an action.
* If the client's trade has a cliché (a shaking hand, a rising arrow), leave it.

If nothing comes, name three ideas to the person in one line each and let them pick.

## Compose

Give a cover or a slide `ground` and `layers`; every picture gets its own arrangement. What makes it look current:

* **One thing very large**, cut off by the frame or filling it, against one strong colour. Change the ground from slide to slide.
* **Inflated type** (`puff`) for one or two words, `fat` 10 to 18, dots of the letters in the accent colour. Long lines stay flat (`type`).
* **Layers in front of each other:** goods behind the front of a letter, a sticker across an edge, type over the shoulders of the speaker, never over the face.
* A little crooked: 3 to 14 degrees for stickers and things. Everything straight looks like a form.
* **A reason to swipe:** a question on slide 1 that slide 2 answers. `seam` puts half a ball on both sides of each slide, so that the halves meet at every swipe in either direction.
  Do not lay a picture across two slides: an app in Arabic may turn the pages the other way.
* 5 to 7 slides, one thought each, few words. The last one has name and button.

The simple kinds (`grid`, `list`, `steps` ...) are for a slide full of facts inside such a carousel, not for the whole of it.

Pictures should be sharp at the size they are shown. Draw or render a missing thing properly, or leave it out.

## Words

* 2 to 4 on a cover, in the dialect of the film. It has to work at the size of a stamp: look at the small row in `sheet-thumbnails.jpg`.
* Say nothing that the film, the script or the client did not: no prices, numbers, ratings or services. A slide that names goods takes the ones shown in the film; tell the person to check that the
  client sells them. A chat is an illustration: no names of customers, no praise put into somebody's mouth.
* Contact details only if the person gave them. If they are missing, leave them out and say so.
* A speaker is only cut out and placed: `{"person": t}` with a second from `good_faces`, eyes open, mouth not half-way through a word, hair edge clean. Never change face, body or clothes.

## Look at everything

Open both sheets, then every picture at full size. Ask of each: is the idea clear in a second, would I stop scrolling? If not, change the idea, not the colour.
Check spelling, every dot of the letters, English amounts in Arabic lines, faces free. The report must say `ok` on each line; it also notices a letter or dot that another layer covers.

## Send

The covers as separate PNG files, the slides in order, and the two sheets. Say in a sentence what the idea is, number the covers and ask which one they want. The cover is 1080x1920, its words lie in
the 3:4 part the profile shows; for YouTube use `"size": "youtube"`. Slides are 1080x1350, uploaded in the order of their numbers.
An approved film stays approved: covers and slides do not touch it. They are kept in the project, so save the `.mfs` file after making them.
