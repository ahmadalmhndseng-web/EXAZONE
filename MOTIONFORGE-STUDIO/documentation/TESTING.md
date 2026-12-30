# Testing

```bash
.venv/bin/pytest -m "not slow"     # 442 tests, about 110 s, no downloads
.venv/bin/pytest -m slow           # 95 tests with real models and footage, about 15 min on 4 cores
```

Slow tests fetch sample footage of real people (Intel `sample-videos`, CC BY 4.0) and make a synthetic voice with known
word times. They are skipped, not passed, if those services cannot be reached.

## Measured results (4 CPU cores, no GPU)

| Claim | How it was measured | Result |
|---|---|---|
| Person cut-out | real person placed on a new background with known alpha | IoU 0.990, mean alpha error 0.0022 |
| Arabic word timing | against the true word times of a synthetic Iraqi voice | median 30 ms, worst 46 ms |
| English word timing | same | median 21 ms, worst 91 ms |
| Beat detection | synthesised tracks with known beats, 6 moods | tempo within 2%, median beat error under 30 ms |
| Loudness | EBU R128 meter on the result, quiet and loud input | -14.0 LUFS, peak -1.5 dBTP |
| Voice over music | stems, while speaking | voice 19.9 dB above |
| Reference study | a real 36.7 s edit whose 13 shot changes were marked by eye | 13 found, 1 fast zoom also reported |
| Final MP4 | against the direct render | 41 dB PSNR |
| Exported layers re-stacked | against the direct render | 41 dB PSNR |
| `scene` layers re-stacked, during a whip | attached and adaptive type, `fx` transition | 44 dB still, 41 dB in the transition |
| film from a voice and its script, no footage | words timed, edit, render and checks | all pass |
| 27 of the 34 styles, 4 shapes | full edit, render and checks on real footage (style 24: every twelfth picture from Blender) | all pass |
| Style 29 (`reel`) | an Arabic voice handed over, drawn and mixed; the words found again on their seconds in the picture | all pass |
| Speed of style 29 | 27.9 s vertical film, 838 pictures | preview in 1080 wide 3.8 min, sound 15 s; a photo cut out in about 9 s |
| Style 30 (`clippings`) | an Arabic voice handed over, drawn, mixed and checked; strips up when their words are heard, no letter outside its strip; licences of the picture search | all pass |
| Speed of style 30 | 16.9 s vertical film, 509 pictures | preview in 1080 wide 6.8 min, sound and check 15 s |
| Style 31 (`depth`) | an Arabic voice handed over, drawn, mixed and checked; a scene as a photo stays on its page seen from the side, a name plate stays uncovered | all pass |
| Speed of style 31 | 13.5 s vertical film, 404 pictures | preview in 1080 wide 8.3 min; one browser for each page instead of one for all: 2.5 times as fast as before |
| Speed | 13.1 s vertical video, 1080x1920 | analysis and edit 30 s, preview 15 s, final 33 s, layers 194 s |
| Speed of style 20 (`app3d`) | 15.9 s vertical film, 1080x1920, 12 pictures blended into each | 14 min |
| Mushaf text of style 23 | all 6236 verses, the letters compared with a second, separate source | no difference |
| Finding verses in what was heard (`journey`) | 60 random passages with a third of the words damaged; other speech | 60 of 60 found; other speech is taken for no verse |
| Speed of style 21 (`poem`) | 42.3 s vertical film | preview 2 to 3 min; full size 1.0 s per picture and core, about 6 min |
| Speed of style 24 (`diorama`) | one picture on 4 processors, without a graphics card | preview (540 wide) 13 s, full size 52 s: 10 s of film at 30 pictures a second take about 1 and 4.3 hours |
| Fewer rays at full size, style 24 | 16 against 40 rays, four pictures | 43 to 47 dB PSNR, no difference seen in close-ups; 52 s instead of 89 s |

Each word-timing figure comes from one short clip, and the start offset was calibrated on those same clips, so expect
somewhat larger errors on real recordings with noise or music.

## Not tested

* Opening `timeline.xml` in Premiere Pro or DaVinci Resolve. Neither runs here; the file is checked for structure only.
* A real recitation of the Quran in style 23: the text, the search and the look were tested with made-up timings only, not with a reciter's voice.
* Several speakers.
* HDR phone footage beyond a synthetic HLG clip. Tone mapping runs, but its look on real phone video was not judged.
* Windows and macOS.
