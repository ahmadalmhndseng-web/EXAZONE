# Sound, quality, versions

## Sound
`edit.json` → `audio`: `voiceover`, `voiceover_at`, `music`, `music_db`, and `sfx` as a list of `{"src", "at", "db"}`. `ad.py render` lowers the music under speech and sets the mix to -14 LUFS, -1.5 dBTP.

- Voice direction: dialect, energy, pauses, and how to pronounce the brand name.
- Fit the shots to the voice, not the voice to the shots. Measure the real length with `ffprobe` before writing durations.
- Effects support a cut or an action, quietly. Record where music and effects came from and their licence.

## Quality
Score 0 to 5 in 11 categories (55 in all) in `qc-report.md`: model identity, product fidelity, physical plausibility, continuity, cinematography, lighting, edit rhythm, typography, audio, facts and brand, delivery. Judge the rendered video, never the prompts.

Before calling it passed:
- [ ] `qc` shows no FAIL
- [ ] every frame of the contact sheet was looked at
- [ ] face and product compared side by side with the reference photos
- [ ] all Arabic text read word by word
- [ ] every claim, price and offer confirmed by the user

## Versions
Facts stay the same in every version. Check Arabic text, framing and sound again on each export.
