# plan.json

```json
{
 "brand": {"name": "...", "colors": {"main": "#7b3aec"}, "logo_png": "logo.png"},
 "bpm": 110, "style": "social", "music": "hype-hop-piano",
 "scenes": [ {"object": "clock", "who": "الزبون:", "line": "أريده", "ribbon": "اليوم",
              "speaker": "المونتير:", "reply": ["دزّ المواد قبل الموعد", "والشغل يطلع أنظف"]} ]
}
```

## brand

* `colors.main` is enough; the rest is worked out and can be set: `main3d` (the colour of the objects; violet and blue turn bluer
  in the light, so a slightly redder tone matches better), `soft`, `ink`, `deep` (dark ground), `pale` (white paper), `onmain`.
* The sign, one of three: `mark` with `outlines` (corner points, y downwards, as in an SVG; `accent`: numbers of the outlines in
  the second colour), which becomes a real 3D object; `logo_png` (transparent, large), which stands on a plate, with optional
  `logo_light` for dark and `logo_dark` for light slides; or neither, and the name stands on a plate. An outline redrawn from a
  picture is a stand-in: tell the person and ask for the original.

## scenes: 6 or 7; the first is the cover, the last is `logo`

| Key | |
|---|---|
| `object` | name of the object; `args` for it |
| `who` | small line on top: the series on the cover, "الزبون:" after that |
| `line`, `ribbon` | the large words, 4 to 12 letters each; the key word on the ribbon |
| `speaker`, `reply` | who answers, and one or two lines of up to 30 letters |
| `button` | last scene, with one line of reply |
| `dark` | dark or light; without it they take turns, starting dark |
| `beats` | length in beats, usually 6 (3.3 s at 110), the last 8 |
| `more_fx` | added to the object's own effects; `fx` replaces them |
| `sfx` | `[name, beat, loudness 0-1]`, replaces the object's own. Names: `ai-video-library/library/sfx/synth` |
| `energy`, `hits`, `build`, `break`, `half`, `quiet`, `bar` | the music of the scene, in beats from its start: see `beat-sync-music/references/score.md`. Each object brings its own; a new object needs `hits` on its moments |
| `shift`, `pose` | slides only: move the object left (0.07) or right (negative); the second of the movement to show |
| `from_beat` | cover only: the beat of the movement the reel starts with |

Effects: `{"type":"shake","from":2,"to":2.5,"px":14}`, `{"type":"sticker","beat":2,"text":"بعد أكبر"}`, `{"type":"flash","beat":5.45}`,
`{"type":"rewind","from":3.95,"to":5.35}` (runs the scenes before backwards; from scene 3 on).

## Objects

| Name | For | `args` |
|---|---|---|
| `bomb` | something "small" that blows up; a strong cover | |
| `clock` | hurry, deadline, late | |
| `crystal` | unclear wish, guessing, the future | `sign`, `؟` if left out |
| `phone_logo` | make it bigger; the sign swallows the video | |
| `keys` | undo, shortcuts, back to the old one | `keys` two Latin texts, `arrow` |
| `tower` | versions, tasks, papers that pile up and fall | `labels` five texts, lowest first |
| `gift` | offer, surprise, value | `sign` Latin text or number, a star if left out |
| `coins` | price, saving, profit | `up` false: gets less |
| `logo` | the end | |

An offer on `gift` has to be a real one.

## Music

At the top of the plan: `style` (`social`, `luxury`, `tech`, `sports`, `food`, `cinematic`), `music` (a track of the
`ai-video-library` skill or a file in the project), `bpm` of that track, `music_start` if not its drop, `end` (beat of the final
hit, two before the end if left out), and for a voice `voice`, `voice_at`. `effects`, `drums`, `bass`, `bed` set the loudness.
The words land on beats 1 and 2, the button on 3, the camera follows kicks and hits. Which track fits what: `beat-sync-music`.
