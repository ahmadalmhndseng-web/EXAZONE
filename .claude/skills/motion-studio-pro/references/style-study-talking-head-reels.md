# Study: three talking-head reels with kinetic type (2026-12-15)

**Status: study notes, not approved knowledge.** Source: three 9:16 videos (480x848, 37-44 s) the user sent for analysis. They are
other people's work (real people, a real estate brand's logo), so they were not registered as references, not copied into the repo
and must never be copied or imitated one to one. Measured: cuts, loudness, motion. The rest is read from sampled frames; no OCR and
no audio separation were run. Nothing below is checked by a test, so none of it is a rule until the user approves a candidate for it.

| | Reel 1 (soft type) | Reel 2 (giant words) | Reel 3 ("5 easy edits") |
|---|---|---|---|
| visual changes | 13 (21/min, median gap 1.6 s) | 9 (13/min, 4.6 s) | 17 (23/min, 2.1 s) |
| first cut | 0.6 s | 0.6 s | 5.1 s |
| loudness / true peak | -14.4 LUFS / -0.1 dBFS | -14.3 / -0.4 | -14.5 / **+0.2** |
| picture moves from | 0.1 s | 0.1 s | 0.1 s |

## Ideas worth testing in our own style
1. Key word set huge behind the speaker, the rest small: reads in one glance (reel 2). Keep it off the face.
2. One accent colour per line on the key word only (reel 2), taken from the project's own palette.
3. Full-frame number/title cards between points, serif numerals on flat colour (reel 3): the strongest pattern interrupt of the three.
4. UI-like elements around the speaker (command list, incoming-call bar, floating photo cards) (reels 1-2).
5. Change the place, not the sentence: cut on location changes, never mid-phrase (reel 1).

## What not to take
- The logo, names, wording and layouts of these videos.
- Words covering the face or overlapping each other (reel 2), small white type on bright sky (reel 1), very short tiny lines (reel 3):
  they break our readability and safe-zone checks.

## Ideas applied so far
None yet. Proposed next: a `-v2` of talabatey-hook-12s with numbered cards (1 choose, 2 order, 3 receive) between scenes.
