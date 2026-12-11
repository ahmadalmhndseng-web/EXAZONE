# 08 Voice & Sound  (used inside: motion, edit)

Gate: `guard voiceover` must pass (script APPROVED) before ANY voice generation.

## Voice-over
| Option | Cost | Notes |
|---|---|---|
| User's own recording | free | best; transcribe + clean, never regenerate |
| HyperFrames TTS (`npx hyperframes tts ...`) | free, local | needs Python + kokoro-onnx. VERIFIED: the voice list has NO Arabic (en, es, fr, ja, zh), so not an option for Arabic |
| ElevenLabs MCP | paid credits | ask the user before each generation; one take; confirm voice choice first; never retry a generation to "fix" it |
Read `.claude/skills/hyperframes/references/tts.md` for voice selection. Deliver a short sample line for approval before the full read when using paid TTS.

## Sound design
- Layers: music bed (-18 to -20 LUFS under VO), VO (-14 LUFS master target for social), SFX (transitions, hits, UI ticks) on beat or on visual impact.
- SFX kits: `sfx.mjs kit.json <out-dir>` in motion-showreel uses ElevenLabs sound generation (PAID, needs ELEVENLABS_API_KEY; it is NOT synthesized locally). Free fallback: simple FFmpeg tones/noise (basic quality) or user-supplied sounds. Mixing: `mix.mjs --bed ... --events events.json --out master.wav --lufs -14`.
- Duck music 6-8 dB under VO; fade music over the last 1.5s; 2-3 frames of silence before a hit makes it land.
- Loudness is verified by `mf_qc.mjs` (LUFS and true peak).
