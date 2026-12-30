# How the look is built

## Story
- Start with the strangest true sentence, in under two seconds: "The Moon is leaving us." "An octopus has three hearts." No greeting, no "did you know".
- One idea for the whole reel. Then the surprise in numbers people can feel ("as fast as your fingernails grow"), then the proof or the reason, then a last line that lands the idea or makes them watch again.
- Present tense. Short, connected sentences, the way a friend tells it. Every sentence must contain something you can show.
- About 2.5 spoken words a second. 15 to 20 seconds is 35 to 50 words. Longer stories (50 to 80 s) work too: person, problem, low point, trick, consequence.

## Pictures
- Real photographs, paintings and engravings. One hero object per scene, large: it fills half the screen or more.
- **They act the line out.** The Moon pulls a paper thread until it snaps. A tired man's eyes get covered by sleepy tokens. A drawing of what the voice says is stronger than a symbol of it.
- Search for the thing in English, in the words of its century: "chromolithograph octopus", "Köhler coffea", "Canaletto". Museum photos have plain grounds and cut out cleanly.
- If the automatic cut-out fails: round things are cut with a circle, flat drawings on white by removing the white from the outside in, hands and tools with a hand-drawn outline of 20 to 30 points. A slightly loose paper edge suits the style.
- Things that do not exist as photos (rulers, tokens, envelopes, thought bubbles, threads, beams) are painted with `paint` or `shape`. Give them grain or lines so they sit next to the photos.
- Raise the brightness of dark photos with `tint:[1.3,1.25,1.1]`. Everything gets the same finish: dots, a slanted light beam, dust, grain, dark corners.

## Colour
- Three or four colours for the reel, for example hot orange, navy, cream, and one surprise. Each scene has one ground: `g0` is the light middle, `g1` the dark edge of the same colour.
- Neighbouring scenes jump: orange, then navy, then cream, then teal. The jump is part of the energy.

## Camera
- A scene is a list of shots. Each shot starts on a word, as a **cut** (default) or a **push** (a fast eased zoom of .30 to .40 s), and then creeps slowly until the next one.
- Alternate close and wide: 3.3, 1.0, 1.0 with a kick, 1.9. Two shots in a row at the same size look like a mistake.
- A cut that starts from another size (`fz:1.5` or `fz:.7`) and settles in half a second is the signature snap zoom.
- Zoom in on the detail the word names: the fingernail on "fingernails", the visor on "astronauts".
- Never pan sideways as the default. Sideways is for things that travel in the story.

## Scene changes, use each for a reason
| Change | When |
|---|---|
| `shutter(t)` then `print(t-.05, t)` | a fact is captured; the old picture becomes a photo and falls away |
| `neg(t, colour)` | the most important word. Three or four in 15 s at most |
| hard cut with a colour jump and `fz` | the normal change |
| `vfx('soft',t)` + `S('suck',t)` | a gentler turn |
| `pass(name,t)` | a dark figure crosses the lens and hides the cut |

## Words
- Only two to four words at a time: the ones that carry the meaning, not subtitles of everything.
- Over a picture they stand on a strip (`bar`). On empty ground they may stand free (`say2`).
- Straight serif, with the emotional word in italic; in Arabic Markazi Text, and Aref Ruqaa for the word that counts. Large: 170 to 300 px. Strip colours swap between two or three pairs.
- Two places: near the top (y about 390) and near the bottom (y 1590 to 1760). The top is read first: the words that come later belong at the bottom, or the old ones are gone. Give every strip an end (`x1`) at least .05 s before the next one in the same place.

## Always alive
Put at least three of these in every scene: a turning sun (`rays`), a drifting creep of the camera, a figure that breathes (`b1`, `bp`), a floating object, a counter or meter that runs, a line that draws itself, light that flickers.

## Sound
- Voice first, about 15 dB above the music. Effects step back while someone speaks.
- Shots get their own sound. Add a sound for everything else that lands, opens, snaps or appears.
- `thump` is rare: the biggest words only. The camera sound belongs to a shutter and nothing else.
- Choose one instrumental with a clear pulse and a little humour or wonder that fits the topic. Start it at an interesting moment of the track, and let it end with the last word instead of fading out for long.

## Traps
- A strip that lands where another one stands: take the old one off 0.25 s before (`x1: next - .25`), because a new strip starts opening before its word.
- A cut-out with a ragged or flat lower edge: hide it behind a hill, a table or a strip drawn in front, or let it run off the bottom.
- The first "the" or "مو" is not always the one you mean: use `w(1,'the',1)` or `wds(..., {after})`.
- `cut`, `Q`, `B`, `S` and other short names may be taken by the engine. "already been declared": choose another name.
- Writing `x1: undefined` hides a layer. Leave the option out instead.
- A print that shrinks exactly at a cut that also zooms counts as several flashes. No zoom at that cut, or a shutter in front.
- Striped or high-contrast things that shake flicker badly. Move them slowly.
- Things that circle around a face will cover it at some point. Let them rise behind it.
- Two flashes closer than half a second are too many. The limit is six light changes in any second.
- When a picture is zoomed to 3x it needs three times the pixels. Use the largest version of that photo.
