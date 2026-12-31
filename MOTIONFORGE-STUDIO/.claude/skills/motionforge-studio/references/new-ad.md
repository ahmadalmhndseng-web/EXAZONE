# A new ad from nothing: the four steps

For "اريد اعمل اعلان", "سوي اعلان لمنتج / شركة / محل", "I want an ad for ...". The person set this order themselves. Take one step per
message, ask only what the step needs, and end the turn: they answer from a phone, and a wall of questions gets half an answer.
Skip a step whose answer they already gave. Never render before step 4 is settled.

## Step 1. Is there raw footage?

Ask only this: «عندك فيديو خام؟» with the choices: 1. yes, someone talks in it; 2. yes, shots without talking; 3. no.
Remember the answer, it decides how the film is made (table at the end). If yes, ask them to upload the original file from the phone.

## Step 2. What is the ad for?

Kind (product, company, shop, restaurant, clinic, property, event, service, a film that explains something, other), and in the same message the few facts that a script cannot do without:
name, what is offered, who it is for, the one thing that makes it better, price or offer if there is one, how to get in touch,
and the length: 15, 30 or 45 seconds. Offer to start from the name and kind alone; then leave gaps such as `[السعر]` in the script instead of
making up prices, discounts, guarantees or numbers of customers.

## Step 3. The script and the idea

Give two or three ideas in one line each, clearly different (a question, a small story, a surprising comparison, a fault that everyone knows,
the product speaking), say which one you recommend, and write that one out in full. Dialect of the audience, Iraqi unless told otherwise.

| Length of the ad | Voice | Spoken words | Shape |
|---|---|---|---|
| 15 s | up to 12 s | 18 to 21 | hook, one benefit, what to do |
| 30 s | up to 27 s | 42 to 48 | hook, problem, answer with two or three facts, what to do |
| 45 s | up to 42 s | 65 to 75 | hook, small story, answer, proof, offer, what to do |

The last 3 seconds are the end card. Count the words, do not estimate. The first sentence has to work without sound and without the
name of the brand. Short sentences: every one becomes a scene. Real things that can be shown beat adjectives.

Then deliver, in this order:

1. **A table**: second, what is said, what is seen (which picture, which large word).
2. **For ElevenLabs**, in a code block that can be copied: only the spoken words, numbers written out as they are said, a line per sentence.
   Below it: pick an Arabic voice from the voice library and listen to one sentence first, because dialect differs from voice to voice.
3. **For Gemini**, in a code block: the same text with one line of direction in front (dialect, age and mood of the speaker, pace, where to pause, the length in
   seconds, "read only the text"). If they want pictures or shots from Gemini as well, add one prompt for each scene without its own picture: subject, light, background, vertical 9:16, no text
   in the picture, room at the top for type.
4. What to upload: the voice as MP3 or WAV, the logo as PNG, pictures of the product (transparent background is best).

Ask whether to change something, or to go on with step 4 (it comes before the film, also if they answer with the voice and the pictures). Save the approved text to `script.txt`: the studio reads the words from it.

## Step 4. Search words and two choices

Follow `before-render.md`: search words made for this ad, then **1** they upload a reference video, or **2** you make it from the script and the idea. End the turn there.
This step is never skipped because the voice and the pictures have already arrived. Only an answer to it, or a reference they already sent, starts the film.

## A film that explains («فيديو شرح»)

For "فيديو شرح", "اشرح شلون يشتغل", a service nobody understands, a tip that shows the client knows the trade. It sells by being useful: the name comes at the end, once.

| Part | 15 s | 30 s | 45 s |
|---|---|---|---|
| the question, as the customer asks it, in the first 3 seconds | 1 sentence | 1 | 1 |
| one example, the same from beginning to end (one cup, one tooth, one customer) | 1 | 3 to 4 | 5 to 6 |
| two or three steps or reasons, each with something that can be drawn | 2 short | 3 | 3 with a why |
| the answer to that very question, in one short sentence | 1 | 1 | 1 |
| what to do now | end card | end card | 1 and the end card |

One question, one example, one answer. No list of everything the client offers, no "في هذا الفيديو راح نشرح". Whoever hears only the first and the last sentence must know the answer. Facts come from the person or are
common knowledge; about health, money and law, ask the client to read the script. The words of the table in step 3 (how many are spoken) hold here too.

Style 27 (`tale`) is made for it: `question` stands on the first picture before it is said, `steps` numbers the things, `answer` stands at the end. A speaker who explains to the camera → 10 or 22; an app or a service in steps → 18.

## A character that speaks

**Drawn by the studio**, with nothing to upload: style 27. "أني كوب" in the script is enough, and 39 things and 12 people can speak. **From the client's or Gemini's pictures**, in styles 14 and 15:


The product or a mascot telling the story itself is the strongest idea for a film without footage. For drawings only, never for a photo of a real person.

1. Give a Gemini prompt for each mood (sad, pointing, happy) and for the things: "3D cartoon ..., front view, whole body, mouth closed, **plain bright green background**, no text".
2. Cut each out: `$MFS cutout sad.jpg sad.png` (`--several` for a picture of many small things). Look at the outline on a dark and on a light colour.
3. `$MFS character P sad sad.png --mouth 476,548,72 --eyes 312,438,54:640,438,54 --sad` makes four mouths and closed eyes and prints the figure. Numbers are pixels of the
   cut-out: middle of the mouth and half its width; middle and radius of each eye. Look at the pictures in `P/assets` before going on. `--white` gives a clean, shining version, for "after".
4. Paste the figure into `pictures` with its `say`, and into `cta` as `"figure"`: it stands at the foot of the end card. The mouth follows the loudness of the voice by itself.

## Making the film

| Step 1 was | Start with |
|---|---|
| someone talks in it | the normal way: `SKILL.md`, section 2 |
| shots without talking | `$MFS new P shot1.mp4 shot2.mp4 --voice voice.mp3`: the shots lie under the voice in the order given, without their own sound, and change between words. Then menu, choice, edit as usual |
| no footage | `$MFS new P --voice voice.mp3`: type, 3D pictures and the client's pictures only. Style 14, or 15 for an app, delivery or food ad with cut-out characters and pictures. Something to explain, or a product that speaks: 27, which needs no pictures at all. There is no menu without footage: name two or three and recommend one |

```bash
$MFS new P --voice voice.mp3 --language ar --brief brief.json
$MFS add P cup.png --as cup
$MFS analyze P
$MFS transcript P --script script.txt        # the approved words, timed on the voice: names and numbers are right
$MFS edit P && $MFS preview P
```

If they changed the text while recording, compare with what `analyze` printed first and correct `script.txt`.

`brief.json` as for style 14, 15, 18, 20, 21, 22, 23, 25 or 27 in `styles.md`, and for a film without footage above all:

```json
{"products": [{"asset": "cup"}],
 "pictures": [{"asset": "beans", "say": "نحمصها"}, {"asset": "shop", "say": "فرعنا"}]}
```

* `pictures` ties a picture to a spoken word: it comes on in the scene where the word is said. `products` fill the other scenes. Each film needs three pictures or more
  per 15 seconds; with type alone it looks empty, so ask for them, or give Gemini prompts for them, before rendering.
* `"equal": ["للرجال|والنساء|والأطفال"]` stacks things of equal weight in one size, each on its word.
* `"end_on": "ننتظركم"` starts the end card with that word instead of after the voice, and `"length": 15` lets it stand until the ad is that long. In `cta`, `|` in `headline` makes two lines.
* A picture item can name its scene, `"shot": "flat"` (also `arch`, `jump`), and a movement, `"act": "float"` for things, `"hop"` for happy characters. Pale pictures need `flat` or `arch`: on white they vanish.
* Other shape than vertical: `--aspect 1:1` already with `new`, since the picture under the voice is made there.
* No voice yet? Do not wait: a draft voice shows the rhythm, if a text-to-speech tool is at hand. Call it a draft, and swap it for theirs before export (a new project with the same brief).
* The studio has no stock footage and no pictures of people or places. What it has: 36 styles, photographs of 57,000 single objects from an open collection (style 29, `photos.py find`; named in the caption), a search of old paintings, engravings and museum photos that belong to everyone (style 30, `archive.py find`), 39 painted things, 12 figures and 11 places (style 27), 16 drawn places (style 21), 32 solid 3D things in any brand's colour (style 22), a few 3D pictures of its own (money, keys, megaphone, astronaut, buildings, faces, a laptop, a clock, a book, an eye), a map of the world with real borders and city lights (style 32), and what the person sends. Say this
  if they expect a library, and offer search words for free stock shots (Pexels, Pixabay) that they download and send.
