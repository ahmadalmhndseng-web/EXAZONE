# Stone & Gold

## In one line
The person stays real and uncut in their own room, and every idea they name becomes one real 3D object on a dark, warm stage.

## The rule that makes it work
Pick one object for the problem and let it change through the whole video. In the first film the doubts are carved stones. They land one by one, become a wall, crack, and the same stones turn to gold and become stairs to a lit chair. The viewer follows a story in the pictures even with the sound off. Thirteen unrelated 3D shots would only be decoration.

Write that chain before anything else: **problem object → it grows → it blocks the goal → it breaks → it becomes the way up → the viewer gets the seat.**

## Shape of the edit
- 40 to 90 seconds. The person is on screen about 45% of the time, the 3D shots fill the rest.
- A 3D shot lasts 1.5 to 4.5 seconds, a speaker shot 1.5 to 5. Never two speaker shots of the same size in a row.
- Start on the person with the hook already readable in the first frame. First 3D shot by second 4.
- Open with the empty seat and end on it. The card turning over is the call to action.

## The speaker
- Never cut out of the background, never put on a new one. A cut-out edge in the last seconds was the reason the first version was turned down.
- Own colours, slightly darker edges, a soft shadow under the captions. Slow push of 4 to 8% per shot, harder framing on the sentence that hurts.
- Keep the face in frame when they lean. Check the last two seconds by eye.

## 3D look
| Thing | Value |
|---|---|
| Stage | near-black polished floor, plaster wall with one warm glow rising behind the object |
| Light | one warm key from the left (about 3000 K), a small cool rim on the right, dust in the beam |
| Stone | dark grey, rough, words carved 5 cm deep in Anton |
| Gold | brushed, roughness 0.17 to 0.27. Never yellow plastic |
| Velvet | dusty rose, the only soft thing in the film. Keep it for the viewer's seat |
| Camera | 40 to 58 mm, f/2.2 to 3.2, always moving slowly, real motion blur |
| Impacts | the camera shakes for a fifth of a second, chips fly, the stone settles |
| Finish | light bloom only on lamps and bright metal, soft vignette, fine grain |

## Words
- Small line: Inter Tight 600, white. Stress: Inter 700 italic. Hero word: Anton, huge. Feeling word: Instrument Serif italic. Offer or name: Libre Caslon Condensed.
- One gold word per phrase, `#FFC64F`, **solid with no halo**. A glow around yellow words was asked to be removed.
- Letters fade in from a small blur in 0.28 s, exactly on the spoken word. Hero words land from 1.35x.
- On 3D shots put words in the empty top or bottom third, never over the object's own words.
- Words leave with their picture. No phrase runs across a cut.
- **Read the object and the caption together.** A card that says RESERVED next to the caption "deserve" looks like a spelling mistake. If the two words look alike, change the object.

## Cuts
Zoom into a new object, warm light leak back to the person, whip pan for a fast list, hard cut on an impact, flash after the break. Each one starts 0.18 s before the cut and lands in 0.46 s.

## Sound
- A dense, dark score, not a calm bed: calm beds were turned down as "evergreen music". Low strings, taiko, sub. `dark-trailer-strings` was made for this.
- About 10 dB under the voice. While the person speaks only the middle steps back 5 dB, the lows stay full.
- Cut the track on its own downbeats so the heavy part starts on the first stone and the biggest chords land on the stairs. On "silence" the music really stops.
- A deep stone hit on every landing, a scrape when the slabs close, a soft tick per tile. Whooshes about 22 dB down.

## Signature shots
| Shot | Animation |
|---|---|
| Light finds the empty seat | `sg-spotlight-seat` |
| Day tiles turn to ticks | `sg-days-ticked` |
| Three stones land | `sg-stones-land` |
| Price tags turn blank | `sg-price-tags-turn` |
| Light dims, dome closes | `sg-light-covered` |
| Wall drops in front of the goal | `sg-wall-blocks-shop` |
| One gold word on the wall | `sg-word-on-the-wall` |
| The stone shatters | `sg-stone-shatters` |
| Two slabs close the gap | `sg-close-the-gap` |
| A second seat slides in | `sg-second-seat` |
| The price in solid gold | `sg-price-in-gold` |
| Wall becomes gold stairs | `sg-wall-becomes-stairs` |
| Dome lifts, light returns | `sg-light-returns` |
| The card turns over: yours | `sg-card-flips-to-yours` |

## Using the shots
The animations play finished frames through `stone-gold.js`: change the words and their seconds in `CONFIG`. Six shots are packed at 720x1280 (seat, stones, wall, shatter, gap, stairs), the others at 540x960. That is enough on a phone. For full size, or other words on the objects, render again with `template/three` and read its README first: a full set takes hours on a laptop.

If the hours are not there, use the finished shots with captions that fit what is already carved on them.

## Don't
- No cut-out speaker, no fake background.
- No flat icons or cards next to the 3D shots. They were judged good but not good enough.
- No glow on gold words.
- No 3D object that only repeats the word. It has to show what the sentence means.
- No start of a full-size render without saying how long it takes.

The person in the preview is generated and fictional.
