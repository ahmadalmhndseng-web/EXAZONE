# score.json

```json
{
 "style": "social", "bpm": 110, "music": "hype-hop-piano", "end": 42,
 "sections": [
  {"at": 0,  "beats": 6,  "energy": 1.5, "hits": [[0, 2]], "build": [2, 5.5]},
  {"at": 6,  "beats": 12, "energy": 3,   "hits": [[0, 3], [1, 2], [8, 2]]},
  {"at": 18, "beats": 12, "energy": 2,   "hits": [[0, 2], [1, 2]], "half": true, "build": [10, 11.5]},
  {"at": 30, "beats": 14, "energy": 3,   "hits": [[0, 3], [1, 2]]}
 ],
 "voice": "voice.wav", "voice_at": 0.4
}
```

Everything is counted in beats; inside a section from its start.

| Key | |
|---|---|
| `energy` | 1 kick and hats, 2 snare and percussion too, 3 open hats and everything; halves allowed |
| `hits` | `[beat, power]`: 1 accent, 2 impact, 3 drop with boom and crash |
| `build` | `[from, to]`: rising roll and noise, then silence until the section ends; the next section starts with power 3 |
| `break` | `[from, to]`, `break_level`: the beat stops, the track steps back |
| `half` | half-time beat: wide and tense |
| `quiet` | `[[from, to, factor]]` for the track alone |
| `bar` | bar of the track this section starts with; otherwise the next loud one |
| `end` | beat of the final hit; the two before it come one and half a beat earlier. Leave about two beats after it |
| `music`, `music_start` | name in the library or a file next to the score; from its drop if left out. Its tempo may differ by 10 %, it is stretched |
| `key` | such as `Cm`, when the measured one is wrong; also lets the added bass play everywhere |
| `voice`, `voice_at`, `duck` | file, second it starts at, dB (10) |
| `bed`, `drums`, `bass`, `stabs` | loudness of the layers, 1 is normal; `stabs` false leaves the chords on hits out |
| `length` | seconds, otherwise to the end of the last section |

`check` wants: hits within 25 ms, a beat you can hear, -14 LUFS, peak under -1 dB, the voice at least 8 dB above the music (without the lows).
Not ok? Hits off: two hits closer than a quarter beat. Flat: more energy or `drums` 1.2. Too much bass: `bass` 0.6.
