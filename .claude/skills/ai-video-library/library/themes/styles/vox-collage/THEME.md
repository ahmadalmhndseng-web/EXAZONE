# Vox Collage (16:9)

## In one line
Newsprint paper ruled with dashed layout guides, halftone cut-outs with a scissor-cut colour edge, and one clean strip of full-colour footage where the story is.

Made for YouTube explainers of 5 to 15 minutes at 1920x1080. For vertical video, pick another theme: these layouts depend on width.

## Files
| File | What it does |
| --- | --- |
| `theme.css` | colours, fonts, paper, guides, type classes |
| `theme.js` | the kit: guides, type, cut-outs, torn paper, highlighter, leaders (`VX.*`) |
| `beats.js` | the scenes (`VX.beat.*`) and `VX.compose`, which builds a whole video from one `CONFIG` |
| `halftone.py` | turns your own cut-out or photo into the print look, plus its outline shape |
| `preview.html` | a tour of the beats |

Load `gsap.min.js`, `theme.js`, `beats.js`, in that order. To make a video, copy [`starters/vox-explainer-16x9`](../../../starters/vox-explainer-16x9/index.html).

## Palette
| Token | Hex | Use |
| --- | --- | --- |
| `--vx-paper` | `#f1ebe1` | the ground of every scene |
| `--vx-sheet` | `#fbf8f1` | clippings, cards, torn rims |
| `--vx-ink` | `#17150f` | type, rules, halftone black |
| `--vx-soft` | `#5b554a` | sources and small notes |
| `--vx-cobalt` | `#1b4fd8` | the key word, the anchor squares, the hot value |
| `--vx-yellow` | `#f4c430` | highlighter and cut-out edge. Never text on paper, it can't be read |
| `--vx-crimson` | `#cf2338` | the problem, the exception, archive tape |

Cobalt leads. Use yellow or crimson as the second accent in a scene, not both, unless crimson marks a person and yellow marks their words.

## Type at 1920 wide
| Role | Font | Size |
| --- | --- | --- |
| Opener word | Anton, caps | capitals 174 px tall, exactly as tall as the footage strip |
| Scene title | Anton, caps | capitals 94 to 138 px |
| Note title on a leader | Anton, caps | capitals 44 px |
| Quote, clipping headline | Libre Caslon Condensed 700 | 60 to 84 px |
| Clipping body | Playfair Display 600 | 41 px, about 62 px after the push-in |
| Metadata, labels, sources | JetBrains Mono 500 | 24 to 32 px |

- 24 px is the smallest size. Many people watch on a phone held sideways.
- The look comes from the jump between huge and tiny. Avoid middle sizes.
- `VX.type` places words by the top of the capitals, so a word can sit between two guides. Long words shrink to `maxW`.
- One title a scene, five words at most. The voice says the rest.

## Grid
- Guides are 2 px, 12 px dash, 8 px gap, ink at 78%. Faint ones (26%) are for chart lines.
- The opener uses columns at x 592 and 1328 and rows at y 468 and 642. Other scenes need two to four guides.
- A 16 px cobalt square marks a crossing. Squares only sit where guides meet or where a leader starts.
- Guides line up with something: the top of the capitals, a picture edge, the ground under an object. Remove a guide that touches nothing.
- Keep words inside x 64 to 1856 and above y 984. The chapter rail uses the last 96 px.

## Halftone and collage
```bash
python halftone.py my-cutout.png assets/person.webp                 # also writes person-cut.webp
python halftone.py my-photo.jpg assets/street-halftone.webp --photo
```
- One dot spacing for the whole video: 7 or 8 px at the size it is shown. Export near the final width, because scaling dots down makes patterns in them.
- Subject in halftone, story in colour. The strip is a clean rectangle with real footage inside, never tinted or rotated.
- Outline a cut-out when it stands on its own. The opener portrait has none, because the strip is its accent.
- One cut-out a scene, two in a comparison. Let it run off an edge or stand on a guide, so it never floats.
- Torn edges are for documents and chapter changes. Bars, footage and tags have straight edges.

## The beats
| Beat | Component | Use it for |
| --- | --- | --- |
| `sliceOpener` | `vx-slice-opener` | first shot of the video |
| `cutoutHero` | `vx-cutout-hero` | meet the object or person |
| `mapLens` | `vx-map-lens` | where it happened |
| `chart` | `vx-data-chart` | one comparison, bars or a line |
| `clipping` | `vx-clipping-highlight` | proof from print |
| `quote` | `vx-quote-waveform` | proof from a voice |
| `timeline` | `vx-timeline-ruler` | dated events |
| `split` | `vx-split-compare` | this against that |
| `lowerThird`, `rail` | `vx-lower-third-rail` | naming footage, chapter progress |
| `tornWipe` | `vx-torn-transition` | chapter change |
| `nextChapter` | `vx-next-chapter` | end screen |

## Chapter rhythm
| Length | Chapters | Scenes |
| --- | --- | --- |
| 5 min | 3 or 4 | 50 to 60 |
| 10 min | 5 or 6 | 100 to 120 |
| 15 min | 6 to 8 | 150 to 170 |

A chapter of about 90 seconds:
1. **Card** (2 s): `tornWipe` with a number and a two or three word name.
2. **Question** (5 to 8 s): `cutoutHero`, or full-frame footage with `lowerThird`.
3. **Evidence** (40 to 60 s): two or three of map, chart, clipping, quote. Put footage between graphic scenes.
4. **Turn** (10 s): `split` or one large number.
5. **Hand-off** (5 s): footage, with the voice asking the next chapter's question.

- Use real footage for 40 to 60% of the runtime. Paper scenes back to back for more than 25 seconds get tiring.
- Do not repeat a beat inside one chapter. Use `sliceOpener` once in the video, or once per part in a long one.
- Numbered cards are for chapters only. Between scenes, cut hard. That is the default in `VX.compose`.

## Movement
- Paper moves on steps, 15 a second (`VX.step`), and lands with a small overshoot. Cameras, highlighters and the ruler move smoothly.
- Build a scene in this order: guides, picture, words, notes. All of it lands within 1.5 seconds.
- Cut-outs keep a tiny wobble four times a second, about 1 px. Type never wobbles.
- Highlighter speed follows the voice, about 0.4 s a line.
- Hold a finished scene for at least 1.5 seconds before the cut.

## Voice and pacing
- 150 to 170 words a minute. `VX.compose` turns each `vo` line into a scene length at `CONFIG.wpm` and logs a note when a line is too long for its scene.
- One idea a scene, 8 to 20 words, 3 to 8 seconds. Split anything longer.
- The key word appears on screen as it is spoken, or up to 0.2 s before.
- Once the voice is recorded, set `dur` and the inner times (`at`, `markAt`, `sliceAt`) from the word timestamps.
- Leave half a second without speech on each chapter card.

## Sound
- Music: a dry, curious bed such as `music/heist-groove.mp3` or `music/detective-investigation.mp3`, about 18 to 22 dB under the voice. Change track at a chapter, not mid-chapter.
- Effects come from `sfx/synth/`: `paper-slide` for paper landing, `shutter` for footage changes, `marker` for highlights, `tape-rip` for torn wipes, `count-ticks` for counters.
- One sound for each visible move, two at most. Guides are silent.

## Sources
- Put a source on every chart, clipping and quote, on screen, in the same scene.
- Rebuilt documents carry a tag such as "Illustrative clipping". Generated stills are named as generated.
- The stationmaster, stills, clipping and quote in the previews are generated and fictional. The dates are real, and the chart and map times are worked out from longitude.
- The map outline is simplified from Natural Earth (public domain).

## Do not
- Put a real person's face in halftone to say something they did not say.
- Tilt type. Only torn paper tilts, by 3 degrees at most.
- Add glow, glass, gradients on type or rounded cards.
- Fill the paper. A third of the frame stays empty.
