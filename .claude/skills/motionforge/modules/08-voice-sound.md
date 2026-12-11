# 08 Voice & Sound  (used inside: motion, edit)

Gate: `guard voiceover` must pass (script APPROVED) before ANY voice generation.

## Voice-over
| Option | Cost | Notes |
|---|---|---|
| User's own recording | free | best; transcribe + clean, never regenerate |
| HyperFrames TTS (`npx --yes hyperframes@0.10.35 tts ...`) | free, local | needs Python + kokoro-onnx. VERIFIED: the voice list has NO Arabic (en, es, fr, ja, zh), so not an option for Arabic |
| ElevenLabs MCP | paid credits | ask the user before each generation; one take; confirm voice choice first; never retry a generation to "fix" it |
Read `.claude/skills/hyperframes/references/tts.md` for voice selection. Deliver a short sample line for approval before the full read when using paid TTS.

## Audio toolkit (`mf_audio.mjs`, local, free, never generates voice)
1. `plan-init <dir>/audio-plan.json`, then fill `vo`, `music`, `sfx`.
2. Human VO: `import-vo rec.m4a vo.wav --lufs -16` (trims silence ends, two-pass loudness).
3. Music: user-supplied only; the plan needs `source`, `license`, `proof` (URL or receipt). `music-check` / `mix` refuse otherwise. `bpm <file>` gives a local tempo estimate (verify by ear; half/double possible).
4. `mix audio-plan.json out.wav --length 20 --lufs -14`: VO + ducked music + SFX, two-pass loudness (TP -2 so AAC stays under -1). Refuses to overwrite. Audio-only change after a render: `mf_mux.mjs video.mp4 mix.wav out.mp4` (no re-render).
5. Paid/TTS provider choices stay in the plan (`vo.provider`); sample one line first, never regenerate to "fix".
6. Arabic: add tashkeel to the script for TTS, use a 1-line sample first; captions are HTML text with `@font-face` Cairo (RTL), timings from a transcript.

## Sound design
- Layers: music bed (-18 to -20 LUFS under VO), VO (-14 LUFS master target for social), SFX (transitions, hits, UI ticks) on beat or on visual impact.
- SFX kits: `sfx.mjs kit.json <out-dir>` in motion-showreel uses ElevenLabs sound generation (PAID, needs ELEVENLABS_API_KEY; it is NOT synthesized locally). Free fallback: simple FFmpeg tones/noise (basic quality) or user-supplied sounds. Mixing: `mix.mjs --bed ... --events events.json --out master.wav --lufs -14`.
- Duck music 6-8 dB under VO; fade music over the last 1.5s; 2-3 frames of silence before a hit makes it land.
- Loudness is verified by `mf_qc.mjs` (LUFS and true peak).
