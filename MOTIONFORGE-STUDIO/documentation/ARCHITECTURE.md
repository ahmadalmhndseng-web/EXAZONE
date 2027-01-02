# MOTIONFORGE STUDIO: architecture

Standalone. No code, configuration, state or approval logic is shared with MOTIONFORGE AI,
and `tests/test_independence.py` enforces it.

Approved settings: `OUTPUT = MP4 + EDITABLE PROJECT`, `AUTOMATION = AUTOMATIC EDITING + HUMAN REVIEW`,
`EDITING_STYLES = ALL`, `ENVIRONMENT = CLAUDE CODE`.

## 1. Environment this was designed for

| Found | Consequence |
|---|---|
| 4 CPU cores, 15 GB RAM, no GPU | Every model must run on CPU; mattes are cached; rendering is split across processes |
| Python 3.13, FFmpeg 6.1 (x264, prores_ks, zscale, loudnorm) | Python engines, FFmpeg for codecs only |
| No Arabic display fonts installed | Fonts ship with the studio (OFL) |
| No segmentation / speech models installed | Models are fetched on demand and pinned by SHA-256 |

Measured before the design was fixed: RobustVideoMatting 0.17 s per 1080p frame on CPU;
Whisper-small transcribes Iraqi Arabic correctly but its export has no word times, so word times
come from forced alignment against a CTC model.

## 2. Modules

Directory names have hyphens, so each engine directory holds one importable package.

| Directory | Package | Responsibility |
|---|---|---|
| `studio-core/` | `mfs_core` | Paths, config, FFmpeg I/O, model registry, auto-director, pipeline, CLI |
| `project-manager/` | `mfs_project` | Project folders, read-only source vault, hashes, state machine |
| `footage-intelligence/` | `mfs_footage` | Probe, conform (rotation, VFR, HDR), scenes, faces, transcript, word alignment, cut plan, reframing |
| `subject-isolation/` | `mfs_isolation` | Video matting, matte cache |
| `rotoscoping-engine/` | `mfs_roto` | Matte refinement, keyframed roto shapes, edge decontamination, matte metrics |
| `typography-engine/` | `mfs_type` | Arabic/Latin shaping to vector outlines, layout, kinetic animation, captions |
| `motion-graphics-engine/` | `mfs_motion` | Easing, keyframes, graphic layer types |
| `smart-compositing/` | `mfs_comp` | Layer stack compositing, text placement behind people, grading, reframing |
| `audio-intelligence/` | `mfs_audio` | Speech detection, beats, synthesised effects and music bed, ducking, loudness |
| `layer-timeline/` | `mfs_timeline` | The editable document: schema, validation, edits, undo, interchange export |
| `render-engine/` | `mfs_render` | Preview, final and per-layer rendering |
| `review-engine/` | `mfs_review` | Review page, change requests, approvals |
| `quality-control/` | `mfs_qc` | Automatic checks on timeline and rendered file; `film.py` looks at the finished MP4 of any style (`mfs check`) |

Dependency direction: utilities in `mfs_core` <- engines <- `mfs_core.director` / `pipeline` / `cli`.
Engines never import the pipeline.

## 3. Data flow

```
footage -> vault (read-only, hashed) -> conformed working copy -> analysis (speech, words, faces, scenes)
        -> auto-director(style, brief) -> timeline.json -> preview render -> QC -> HUMAN REVIEW
                                              ^                                   |
                                              +------- edits / change request ----+
                                                                                  v approve
                                          final MP4 + editable package (layers, mattes, stems, XML)
```

## 4. Key decisions

**Layer order is the feature.** A timeline is an ordered list, bottom to top. The isolated person is
itself a layer (`subject`). Text listed before it is behind the speaker; text listed after it is in
front. Moving text behind someone is a reorder, not a different effect.

**Compositing keeps untouched pixels untouched.** With plate `P`, clean background estimate `B`, back
layers `L` (coverage `c`, premultiplied colour `Lc`) and matte `a`:
`out = P + (1-a)(Lc - cB)`. Where there is no back layer the output is exactly the plate, so an
imperfect matte can only show where text actually passes behind the person.

**Text is vector outlines.** HarfBuzz shapes, Skia fills. Arabic is animated per word and never split
into letters, which would break the joins.

**Approval is bound to content.** An approval stores the hash of the timeline it was given for. Any
later edit changes the hash and the final render is refused until a person approves again. The pipeline
never approves by itself.

**Sources are never written to.** Footage is copied into the vault, marked read-only and hashed; the
hash of both the original and the vault copy is re-checked by QC before every final export.

## 5. Editable project

* `timeline.json`: the native editable document (every layer, keyframe, cut and sound).
* `package/layers/*.mov`: ProRes 4444 with alpha, one file per layer, plus plate and cut-out subject.
* `package/audio/*.wav`: voice, music and effects stems.
* `package/timeline.xml`: Final Cut Pro 7 XML, the format Premiere Pro and DaVinci Resolve import.

## 6. Build order and proof

Each engine lands with tests that run it for real. Tests needing models or real footage are marked
`slow`. Accuracy claims are measured against known answers: synthetic alpha, TTS word boundaries,
synthesised beats, PSNR of a re-stacked layer package against the direct render.

## 7. Known limits, by design

* `FineStore` (the subject's `isolation: fine`) is about four times as slow as `MatteStore`: `rvm_resnet50` on the person's part of the frame at full size, then `room.py` takes off
  whatever at the edge looks like the empty room. With a moving camera there is no empty room and the model stands alone.
* Matting targets **people**. Products and objects need a roto shape.
* RobustVideoMatting is GPL-3.0: fine for making videos, but redistributing the studio with that model
  carries GPL obligations. It is downloaded, not committed.
* Blender (`bpy`, style 24) is GPL-3.0 as well: fine for making videos, which are yours. It is installed on request into `.blender/`, runs as a
  process of its own and is not committed. `diorama_shoot.py`, `diorama_sets.py` and `diorama_kit.py` run inside it, so whoever passes them on should do so under terms the GPL allows.
* The painted look of style 27 (paint, crayon and trembling lines, a mouth from letters, a page turned by a brush) and the check for a still picture follow ideas of
  [video-explainer](https://github.com/petergyang/video-explainer) by Peter Yang, MIT licence; figures, things, places and code are the studio's own.
* The layouts of style 28 (full, split, product, small card), its pace, and the line marked on a cited source follow ideas of
  [video-short](https://github.com/petergyang/video-short) by Peter Yang, MIT licence; nothing of its code is here.
* The computer in `shared-assets/styles/screen.jpg` (menu picture of style 26) and in films of that style is "LG moniter" by Mohamed Ahmed on Sketchfab, CC BY 4.0, changed;
  the laptop and the television are listed in `CREDITS.md` of the skill's `screen/`. Films that show one name it in the caption.
* Style 29 is drawn by a changed copy of `reel-maker` from [claude-cinematic-reels](https://github.com/ClaudeWorkflows/claude-cinematic-reels), MIT licence, Copyright (c) 2026 claudeworkflows, in the
  skill's `reel/`; what was changed is in its `CREDITS.md`. Its two models, BiRefNet lite and MiDaS small (both MIT), are not part of the set-up: they are brought and checked when a photo is first cut out.
* The lamp and the clock in `shared-assets/styles/reel.jpg` (menu picture of style 29) are photos from Amazon Berkeley Objects, CC BY 4.0, cut out and relit. Films with objects from there name it in the caption.
* Style 30 is drawn by a changed copy of `vox-style-edit` from [claude-vox-style-edit](https://github.com/ClaudeWorkflows/claude-vox-style-edit), MIT licence, Copyright (c) 2026 claudeworkflows, in the
  skill's `clippings/`; what was changed is in its `CREDITS.md`. The pictures in its example and in `shared-assets/styles/clippings.jpg` are public domain (NASA).
* Style 31 is drawn by an engine of the studio's own, in the skill's `depth/`; it runs in the page and with the renderer, mixer and checker of styles 29 and 30. The jar, the place, the lamp and the desk in its example and in
  `shared-assets/styles/depth.jpg` were modelled for the studio in Blender: a reconstruction, not photos of the find.
* Style 32 is drawn on one canvas by an engine of the studio's own, in the skill's `room/`. `mfs room` writes the speaker as pictures with masks and a coarse grid of where the person is; the engine asks the
  grid before it sets a word. Borders: Natural Earth through world-atlas. The library, the book, the crown and the hourglass were modelled for the studio in Blender. Arabic place names: `shared-assets/places.json`.
* Style 33 is drawn the same way by the skill's `neon/`; `mfs neon` uses the speaker, mask and grid of style 32. The light of the brand's colour falls on the whole filmed picture through a soft gradient, and the mask only
  puts the same lit pixels back over what stands behind the person, so no edge is drawn. The wall and the glass things were modelled for the studio in Blender, in grey, and are coloured in the engine.
* Style 34 is drawn the same way by the skill's `glass/`; `mfs glass` uses the speaker, mask and grid of style 32. A light word is stretched with joining lines until its letters stand clear of the person on both sides for as long as it is up;
  only the line lies behind the head. The renderer also reports a piece that comes where no word begins.
* Style 36 is drawn by the skill's `door/` in Blender: `film.json` is the plan, `film.py` gives every row the second at which it is said, has each world drawn apart (kept by a hash of what it depends on), and lays the other world behind
  the hole that the door word leaves in the transparent paper picture, with its light on the paper. `mix.py` muffles a music part with `"low": Hz`.
* Style 37 is drawn by the kit in the skill's `oldbook/`: `said.json` keeps the second of every word, and the "say" lines of `script.json` only tell which words share a scene and a caption. The browser draws each picture at the size asked for, so 4K is
  not enlarged; what was written, and when, goes into `out/info.json` for `mfs check`. The pictures of its example come from the Biodiversity Heritage Library, from books of 1885 and earlier.
* Style 38 has no speech: `mfs_core/pageburst.py` fits a grid of beats to the song, lets the burst fall on the beat after which it is most louder than before, and writes that grid into `film.json`; the engine in the skill's `pageburst/` knows only
  beat numbers. Letters are filled with the font's own winding rule and traced again as one outline for the whole line, so that joined Arabic letters have no seam in 3D. All colours are turned to the hue of the brand.
* Style 35 is drawn by the skill's `rope/`; `mfs rope` picks a scene for each line by the words in it. The rope is stamped strand by strand along any line, so it can be drawn into a sign. Sounds that belong to a scene are cues named `lib:<sound>`:
  `mix.py` takes them from the library at the second the scene gives.
* The shadow a person casts on type behind them is not part of the exported layers.
* `timeline.xml` carries cuts, layer order and audio; text stays editable only in `timeline.json`.
