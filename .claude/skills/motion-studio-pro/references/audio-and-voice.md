# Sound: music, SFX, voiceover, loudness

Sound is half of "premium". Every visual accent gets a sound; the music structure dictates where scenes cut.

## Music bed (scripts/make_audio.py)
Original, synthesised, licence-free. Set in events.js:
| mood | bpm | feel | use for |
|---|---|---|---|
| `groove` | 100–120 | boom-bap, minor | apps, street food, youth |
| `uplift` | 118–128 | four-on-floor, major, claps | launches, cafés, offers |
| `luxury` | 80–95 | sparse kick, warm pads, keys | perfume, jewellery, real estate |
| `trap` | 130–150 | half-time, rolling hats, 808 glides | gaming, fashion, energy |
| `tension` | 90–100 | dark drone, heartbeat pulse after `drop`, `swell:[a,b]` build, `calm` → warm resolution | awareness / problem→fix ads, documentary tone |
| `arabic` | 95–115 | doum/tek maqsum, hijaz oud line | Ramadan, heritage, local food |
`drop` = when drums enter (put the product reveal here). `end` = final hit and ring-out (the logo).
If the client supplies licensed music, skip make_audio and put it at `audio/mix.wav` (48 kHz stereo wav), then still run mix_vo.py.

## SFX vocabulary (events.js lists, seconds)
| key | sound | pair with |
|---|---|---|
| `riser` | noise+tone build ending at the time | the 1.5s before a drop/reveal |
| `boom` | cinematic sub drop | drop, price slam |
| `hit` | punchy impact | slams, logo |
| `whoosh` | long sweep | panel wipes, iris, zooms |
| `swish` | short sweep | whips, cards sliding |
| `pop` | bubble pop | UI pops, stickers, words popping |
| `tick` | tiny click | each word/mask reveal, counters |
| `click` / `type` | UI tap / typing burst | buttons, typed text, handles |
| `ding` | notification bell | status changes, success |
| `shimmer` | sparkle | logo shine, premium reveal |
| `glitch` | digital stutter | tech glitch transitions |
| `snip` / `blip` | scissor / retro blip | cuts, small UI |
| `chime` / `thump` | check chime / soft low thump | green card / a firm "never" |
| `creak` / `fizz` / `clock` | strain, crackle-fizz, tick-tock | machines under stress, dirt/chemistry, late-night hooks |
| `rumble` / `hiss` (spans `[[a,b]]`) | low machine/heat rumble, air/vapour jet | a stretch of rising danger |
Leave ~0.5s of near-silence before the fix (`calm`) — the contrast sells it.
Keep it under ~3 sounds per second; layer `riser → boom + flash` for the biggest moment only.

## Voiceover
1. Write VO lines per act in the client's dialect (Iraqi default: شنو، هسه، أكو، يريد، هواية، چا). Numbers as words ("خمسين بالمية"). Commas, not "…" (TTS turns "…" into ~0.9s of silence).
2. Slots: line must end ≥ 0.3s before the next scene's key line. Put start times in `events.js` → `"vo": {"vo1": 0.4, ...}` and text in `vo_script.json`.
3. Generate:
   - **ElevenLabs** (best acting): `creative_list_voices` (`languages:["ar"]`, search the dialect), model `eleven_v4`, tags `[excited]` `[warmly]` `[whispers]`, **generations_count: 1**. Never re-call to retry; poll `creative_get_flow_run_status`. `charging_failed`/quota → out of credits: stop, use the fallback, tell the user. Download `generation_links` → `audio/vo/<key>.mp3`, convert/trim to `<key>.wav` with make_vo.py's ffmpeg filter.
   - **Free fallback**: `pip install edge-tts` then `python3 -I scripts/make_vo.py <project>` (voices: ar-IQ-BasselNeural / ar-IQ-RanaNeural, ar-SA-HamedNeural / ZariyahNeural, ar-EG-ShakirNeural / SalmaNeural, ar-KW-FahedNeural, ar-AE-HamdanNeural, ar-JO-TaimNeural, ar-LB-RamiNeural…). Regenerate one line: `make_vo.py <project> vo3`.
4. `python3 -I scripts/mix_vo.py <project>` → ducks music −9 dB under the voice, high-passes the voice, loudness-normalises to **−14 LUFS / −1.5 dBTP** (Instagram/TikTok/YouTube target) → `audio/final.wav` (what index.html plays). Run it even without VO.

## Word timings & sync
`make_vo.py` records every spoken word (edge-tts WordBoundary) → `audio/vo/<key>.words.json` and, after placement, `words.js` (`window.WORDS=[{w,t,d,k,line,i}]`, absolute seconds). In `vo_script.json` wrap keywords in `*…*` (they get caption boxes, `k:true`). In events.js `"vo"` entries can be numbers or `"auto"` (previous line end + `vo_gap`). SFX/drop/end accept `"@word"`, `"@word#n"`, `"@word±s"`. The script prints where the VO ends → set duration ≥ that + 2.5s.
ElevenLabs takes no word timings: transcribe the downloaded VO (`creative_transcribe_audio`) or keep numeric times.

## Verify
`scripts/qa.sh <project> <video>` prints integrated loudness and true peak: expect ≈ −14 LUFS, TP ≤ −1 dBTP.
