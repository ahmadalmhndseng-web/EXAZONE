# A new ad from nothing: the four steps

For "اريد اعمل اعلان", "سوي اعلان لمنتج / شركة / محل", "I want an ad for ...". The person set this order themselves. Take one step per
message, ask only what the step needs, and end the turn: they answer from a phone, and a wall of questions gets half an answer.
Skip a step whose answer they already gave. Never render before step 4 is settled.

## Step 1. Is there raw footage?

Ask only this: «عندك فيديو خام؟» with the choices: 1. yes, someone talks in it; 2. yes, shots without talking; 3. no.
Remember the answer, it decides how the film is made (table at the end). If yes, ask them to upload the original file from the phone.

## Step 2. What is the ad for?

Kind (product, company, shop, restaurant, clinic, property, event, service, other), and in the same message the few facts that a script cannot do without:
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

Ask whether to change something, or to go on with step 4. Save the approved text to `script.txt`: the studio reads the words from it.

## Step 4. Words to search for, then a reference or an idea

Give search words made for this ad, not a general list: the field, the look that suits it, the kind of video.

| Where | How to search |
|---|---|
| Pinterest | three English phrases, e.g. `coffee shop motion graphics reel` |
| Instagram, TikTok | five or six hashtags, English and Arabic |
| Facebook: Meta Ad Library | the field in Arabic, country set to theirs; ads that have run for long are worth a look |
| TikTok Creative Center | top ads, by country and field |
| Behance, Dribbble, Vimeo | two phrases with `motion design`, `brand film`, `case study` |

Add what to look for (one move, one transition, the type) and that a reference of 10 to 30 seconds is best. Links can be made up without noticing: give words, not addresses.
Then let them choose: **(a)** upload a reference as a video file, or **(b)** describe the idea, or say "انت سويها".

* (a) follow `reference-video.md` in full, say what can be recreated, then make the film with those moves and rhythm, never with its footage, faces, logo or music.
* (b) make the film from the script.

## A character that speaks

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
| no footage | `$MFS new P --voice voice.mp3`: type, 3D pictures and the client's pictures only. Always style 14, so there is no menu: say so |

```bash
$MFS new P --voice voice.mp3 --language ar --brief brief.json
$MFS add P cup.png --as cup
$MFS analyze P
$MFS transcript P --script script.txt        # the approved words, timed on the voice: names and numbers are right
$MFS edit P && $MFS preview P
```

If they changed the text while recording, compare with what `analyze` printed first and correct `script.txt`.

`brief.json` as for style 14 in `styles.md`, and for a film without footage above all:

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
* The studio has no stock footage. What it has: 14 styles, a few 3D pictures of its own (money, keys, megaphone, astronaut, buildings, faces), and what the person sends. Say this
  if they expect a library, and offer search words for free stock shots (Pexels, Pixabay) that they download and send.
