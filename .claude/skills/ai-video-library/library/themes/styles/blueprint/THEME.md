# Blueprint

## In one line
One large blue technical drawing. White lines draw themselves over a faint grid, parts lift apart and get measured, a yellow pencil marks the one thing to look at, and the camera slides from drawing to drawing on the same sheet.

## Palette
- `#14429A` sheet (`--bp-blue`)
- `#EEF4FF` every line and all lettering (`--bp-line`)
- `#FFD23F` the pencil (`--bp-pencil`)
- `#1C52B4` / `#123B8A` / `#0E3078` top, left and right faces of solid parts
- `#07152F` the desk, seen only when the camera pulls back

Yellow is used for one idea per scene: the answer, the number, the part being talked about. If two things are yellow, neither stands out.

## Typography

| Role | Class | Size | Font |
|---|---|---|---|
| Title | `.bp-title` | 132 to 168 | Barlow Condensed 700, caps |
| Part name | `.bp-label` | 54 to 64 | Barlow Condensed 700, caps |
| Note under a name | `.bp-note` | 28 to 32 | JetBrains Mono 500, lower case |
| Big number | `.bp-num` | 500 | Barlow Condensed 700 |
| Pencil remark | `.bp-hand` | 78 | Architects Daughter, yellow, once or twice per video |

Notes are three or four words. The point must be clear without reading them.

## Line weights

| Class | Width | Use |
|---|---|---|
| `bp-out` | 6 | outline of the part |
| `bp-det` | 3.2 | detail inside it |
| `bp-dim` | 2.6 | measurements and leader lines |
| `bp-con` | 1.6, half opacity | construction lines |
| `bp-pen` | 7, yellow | pencil |

The difference in width is what makes it look like a real drawing. Do not use one width for everything.

## Layout
- Grid: thin rule every 40px, stronger every 200px. Margin 72.
- Title starts at y 226. The drawing fills the middle, about y 600 to 1500. Keep the bottom 300px free for app buttons.
- For a longer video, put scenes in cells 1200 x 2000 apart on one sheet and move the camera. See [preview.html](preview.html).

## Motion

| Move | Numbers |
|---|---|
| Construction lines | shoot in from outside the frame, 0.42s, 0.05s apart, `power3.out` |
| Outline | 0.62s `power2.inOut`, starts 0.1s after the construction lines |
| Detail | 0.42s each, 0.025s apart |
| Lettering | wiped left to right at about 0.026s per letter, no easing, 0.13s between words |
| Layers lift apart | 0.85s `expo.inOut` |
| Leader line, then name, then note | 0.1s apart |
| Measurement | lines grow from the value outwards in 0.4s, then arrowheads |
| Pencil circle | just over one turn in 0.55s, slightly uneven |
| Camera slide | 0.8s `expo.inOut`, dips to 0.84x halfway |
| Pull-back | 1.1s `expo.inOut` to 0.285x |

Order in every scene: thin lines, outline, detail, name, pencil. The pencil always comes last.

## Transitions
- Default: the camera slides to the next cell. No cuts inside one topic.
- Pull back to show the full sheet once, near the end, then push into the title block.
- To go inside something, use `bp-detail-zoom`.

## Don't
- No glow, neon or gradients on lines. This is ink on paper.
- No fake measurements. A number on the drawing is a claim, so leave it out if you don't know it.
- No filler text or random codes around the edges.
- No fading or sliding lettering. It is always written left to right.
- No photos on the sheet. Draw the part, or show the photo full screen between two drawings.

## Files
- [theme.css](theme.css): tokens, line weights, lettering
- [bp-kit.js](bp-kit.js): `BP.sheet`, `BP.line`, `BP.draw`, `BP.words`, `BP.dim`, `BP.ring`, `BP.iso`, `BP.box`, `BP.chip`
- [bp-scenes.js](bp-scenes.js): `BP.scene.hook`, `explode`, `count`, `detail`, `route`, `compare`, `titleBlock`
- [preview.html](preview.html): 27s, all seven scenes on one sheet, with music and effects

The sample topic is an AI chip. To change it, draw your own part with `BP.line` and `BP.box`; the order and timing stay the same.
