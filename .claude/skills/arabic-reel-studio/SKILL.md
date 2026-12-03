---
name: arabic-reel-studio
description: Turn raw Arabic talking-head footage into a polished 9:16 reel — jump cuts, frame-accurate word captions (Whisper text + CTC forced alignment), simple readable captions that hide while motion-graphic cards show, full-screen typographic scenes and floating cards (quote, progress, counter, compare, people, chat, end card with loop line), colour grade, pause-synced zooms, one soft whoosh per card, loudness-normalised mix. Use for ريلز / تعديل فيديو خام / متحدث / كابشن / موشن جرافيك على فيديو متحدث, or when the user uploads a speaker video and wants it edited.
---

# Arabic Reel Studio

Pipeline that edits a raw speaker video into a reel. Everything runs locally; the speaker's face/voice never leaves the container.
**Privacy:** footage of a real person stays in the scratchpad and is delivered with SendUserFile — do not commit it to git unless the user explicitly asks.

Scripts are in `scripts/`, templates in `assets/`. Work in a scratch folder (`W`).

## 0. One-time setup (per container)
```bash
pip install -q faster-whisper            # needs huggingface.co reachable (model download)
cd $W && npm i gsap @fontsource/alexandria @fontsource/amiri   # overlay fonts
bash <skill>/scripts/setup_aligner.sh $W/tools                  # forced aligner (onnx, no torch)
```
Fonts for captions: Cairo ExtraBold / Lalezar must be installed system-wide (`fc-list | grep -i cairo`).

## 1. Cut + transcribe + align
```bash
python3 <skill>/scripts/jumpcut.py raw.mp4 jc.mp4              # silence removal (--db -35 --min 0.35)
python3 <skill>/scripts/transcribe.py jc.mp4 words_raw.json      # Whisper large-v3 → text (+ jc_16k... wav)
# read the transcript, fix wrong words by index, set "key": true on 5–8 important words
python3 <skill>/scripts/align.py words_raw_16k.wav words_fixed.json words.json --tools tools
```
Why align: Whisper's word times drift — words get stuck for 2–3 s or stack at one instant, so captions look out of sync. CTC forced alignment of the corrected text fixes it. Never redistribute words proportionally over a long chunk (that made things worse).

## 2. Cards (motion graphics from what the speaker says)
Write `cards.json` (see `assets/cards.example.json`): `dur` = video length, optional `theme` colours, and cards with `in`/`out` seconds taken from `words.json`.

| type | look | fields |
|---|---|---|
| `quote` | full-screen scene, Amiri, rings | `tag, text, ref` |
| `progress` | floating chip with bar + % counter | `label, to` |
| `stat` | big counting number | `to, from, prefix, suffix, label` |
| `compare` | ✕ card then ✓ card | `no{tag,text}, yes{tag,text}, yesAt` |
| `people` | two avatars joined by a drawn line | `text` |
| `chat` | full-screen dialogue bubbles + typing dots | `tag, q{who,text}, a{who,text,at}` |
| `end` | end scene; `loop` swaps the sub-line to the opening hook so the reel replays | `big, sub, loop` |

`*word*` → accent colour, `\n` → line break. Only use numbers/quotes the speaker actually says. Floating cards sit at y≈1250 (above captions area), full-screen scenes cover the speaker — use them for quotes/dialogues, keep most of the reel on the face.

```bash
cp <skill>/assets/overlay.html $W/ && node <skill>/scripts/render_overlay.cjs $W ov   # transparent PNGs
```

## 3. Captions, sound, final render
```bash
python3 <skill>/scripts/captions.py words.json cards.json cap.ass   # hidden while any card is on screen
python3 <skill>/scripts/sfx.py cards.json sfx.wav
python3 <skill>/scripts/compose.py jc.mp4 words.json cap.ass ov out.mp4 --sfx sfx.wav
```
Then check: `ffprobe` video+audio duration equal the cut length; grab 4–6 frames (cards, captions, end) and look at them.

## Style rules learned from user feedback
- Captions: simple and clear — one size, one position, white + black outline, key words only change colour. No giant popping words, no box behind, no letter-spacing (`\fsp` breaks Arabic joining).
- Captions disappear while cards show, come back when cards go.
- Sound: ONE light whoosh per card. No pops/clicks on words, no music unless asked (`--music bed.wav --music-db -26`).
- No progress/time bar over the speaker.
- Colours: brighten/warm the grade (compose.py default). Palette for cards should differ from any reference video the user gives — take the idea, not the look.
- Retention: hook in the first second, a visual change every 2–3 s, end line that loops back to the opening.

## Gotchas
- `page.evaluate(()=>{window.tl.time(t)})` — braces, never return the timeline (hangs). Use 127.0.0.1, not localhost.
- `loudnorm` shortens audio → compose.py pads with `apad` and trims; without it the video ends early.
- Don't `pkill -f` patterns that match your own shell; don't pipe long renders into `tail -0`.
- Long renders: run in background and wait for the completion notice.

## Approval gate
Before any paid generation or final render, run the `storyboard` skill: 2–3 styles, then wait for the user to pick one. Deliver the final as a draft; the project is complete only after the user explicitly approves.
