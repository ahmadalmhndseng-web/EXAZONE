# Thumbnail and carousel, on request

These are **social media content of their own, not the video again**. The person said so after getting covers and slides that retold a finished ad. A post has its own topic, its own words, its own
picture idea, and it works for somebody who never sees a film. Only the brand is shared: name, logo, colours, products.

Only if the person asks for the cover *of a certain video* ("غلاف هذا الفيديو") does it belong to that film: see the end.

**The standard.** The person approved one carousel and said to work with ideas like it: look at `references/post-example.jpg` before you start. `scripts/post_example.py` writes its plan and holds the lines
(knot, speech bubble, cup, chair, heart, clock, question mark) to take or to learn from. Match its level, not its look: the next client gets another object and other drawings.

## 1. Topic

If the person gave one, take it. If not, offer three topics for the client in one line each and let them pick. What gives people a reason to save or send a post:

* mistakes everybody makes, a checklist, "how do I choose", a myth and the truth, before and after, a question the client hears every day, a small story from the trade.
* Not a list of what the shop sells. The client appears as the one who knows, and with name and button at the end.

Facts must be true. Look them up in a sound source before writing (health, law, money above all), name the source in the caption, and send readers to a doctor or an expert where one is needed.
No invented prices, numbers, ratings, customers or services. If nothing can be found, choose another topic.

## 2. One picture idea

Find **one object from the topic that can carry everything**, and let something happen to it from the first slide to the last. For "mistakes when measuring blood pressure" it is the hose of the
device: tangled on slide 1, then drawing each mistake in one line (a speech bubble, a cup, a chair, a heart, a clock), straight and connected on the last. Others: a letter that holds the goods,
a thread, a receipt that gets longer, a search field, a chat, a road, tape, a stain that spreads.

What a trade has that can run from slide to slide and draw: dentist, floss; phones and laptops, the charging cable; tailor or clothes, the thread; restaurant, a noodle or a line of sauce; café, the steam;
property, the measuring tape; delivery, the road; school, the pencil line; gym, the skipping rope; electrician, the wire. Try the least expected one first.

* The first slide is a riddle or a question that the next ones answer. One thought per slide, 2 to 5 words large, one short line below.
* The parts of the approved one: 2 to 4 inflated words on top, the drawing in the middle, one advice of two short lines below, another strong ground on every slide, a small numbered sticker.
* 5 to 8 slides. The last: what to do now, "save this", name, button.
* Thumbnails: three different ideas on the topic, not one in three colours. 2 to 4 words that also work at the size of a stamp.
* Two posts for one client should not look alike: another object, another arrangement, another mix of the brand colours.

If no idea comes, name three to the person in one line each.

## 3. Compose

```bash
$MFS new P --post --brand "..."            # a project without a film; $MFS add P logo.png --as logo, photos likewise
$MFS social P > plan.json                  # an empty plan with colours, type and the pictures there are
$MFS social P --load plan.json             # draws renders/social/, checks it; --only thumbnails or carousel for one part
```

Set `colors` to those of the client. Every picture is `ground` and `layers`; all layers are in `documentation/SOCIAL.md` in the studio folder, read it first. With many shapes write the plan with a
small Python script. What makes it look current:

* one thing very large, cut off by the frame or filling it, on one strong colour that changes from slide to slide;
* inflated type (`puff`) for the few large words, flat type for the line below;
* `tube`: a rubber hose or cable that draws things in one line; let it leave every slide at the same height on both sides, so that it runs on at each swipe in either direction. `seam` does
  this with a ball. Do not lay a picture across two slides: an app in Arabic may turn the pages the other way;
* layers in front of each other, stickers and things a little crooked;
* sharp pictures. A photo from the client beats a drawing; draw or render a missing thing properly, or leave it out.

A speaker from a film is only cut out and placed; never change face, body or clothes, and keep type off the face.

## 4. Caption

Write `caption` in the plan, in the dialect of the client: a first line that stops the thumb, the content in short lines, one request (save, send, comment), the source, 3 to 6 hashtags. It is saved as
`caption.txt`. Contact details only if the person gave them; if not, leave them out and say so.

## 5. Look at everything

Both sheets, then every picture at full size. Is it clear in a second, would I stop, would I save it? If not, change the idea, not the colour. Read every word: dots that hang between two lines can
land on a letter of the next one and change the word; give `lh` 1.28 or break the line elsewhere. Every line of the report must say `ok`.

## 6. Send

Thumbnails as separate PNG files, slides in order, the two sheets, the caption in the reply. Say the idea in a sentence and ask which thumbnail they want. Reel cover 1080x1920 (words in the 3:4 middle),
`"size": "youtube"` 1920x1080, slides 1080x1350. Save the `.mfs` file: `$MFS save P --to ...`.

## The cover of a certain film

`$MFS social P` in the project of the film prints its colours, type, pictures, `said` and `good_faces` (seconds for `{"person": t}`: eyes open, mouth not half-way through a word, clean hair edge).
If only a finished video was sent, `$MFS new`, `analyze` and `edit` it first. Say nothing on it that the film does not. An approved film stays approved.
