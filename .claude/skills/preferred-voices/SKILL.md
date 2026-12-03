---
name: preferred-voices
description: The user's pinned ElevenLabs voices for every voiceover, narration, actor line or story (صوت، تعليق صوتي، راوي، راوية، ممثل). Use before any creative_generate_speech call to pick the voice_id. Use no other voice unless the user asks.
---

# Preferred voices (user's favourites)

| Voice | voice_id | Use for |
|---|---|---|
| مؤمل العباس (male narrator) | `27t8HdkwF7812XrcB2Ua` | Default narrator for ads and stories, warm or energetic |
| البزاز علي (Iraqi male) | `7GuGTyc18I5wWanLbbNq` | Iraqi stories, audiobooks and ads; second male option |
| أسامة Osama (young male) | `EHjxqqpt8CoDmTRHAP7P` | Young actor or character lines |
| زهراء نزار Zahraa Nazar (Iraqi female) | `lyCai1IuK6JS9oyYHRWs` | Any female voice: first-person stories, female narrator |

## How to choose
- Female speaker or a story in a woman's first person → Zahraa Nazar.
- Ad or brand voiceover → مؤمل العباس. Iraqi storytelling or a second male voice → البزاز علي.
- Young character or dialogue → Osama.
- Two speakers → mix them (e.g. Osama plus Zahraa, or a narrator plus an actor).

## Settings
- Model `eleven_v4`, `generations_count: 1`. Never repeat a call to retry.
- Open with a direction tag: `[warm, nostalgic storytelling]`, `[calm, determined, intimate storytelling]`, `[energetic, fast-paced ad read]`, `[energetic, punchy ad read]`. Mid-line tags like `[laughs softly]` and `[smiles]` work too.
- Cost: about 380–400 credits per 30 s on eleven_v4 (Starter plan: 30k credits a month). Check `account_get_usage` before long batches.
- The returned word timings start with the tag's words; skip those when syncing.

## Retired (don't use unless asked)
Leen `AHbaqQt1RVWdzjGu18Q4` (MSA accent) and the designed «Dina - Iraqi young female» `hOMjkgNMHVterwRVXO1D`.
