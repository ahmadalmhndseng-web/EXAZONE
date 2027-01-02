---
name: beat-sync-music
description: Composes strong rhythmic music for an ad, reel or any edited video and locks the picture to it - punchy kick and snare, deep bass, percussion, build-ups, drops on the reveals, impacts, ducking under a voice and an ending on the logo or call to action - over a track from the ready library, in the style of the ad (luxury, technology, sports, food, cinematic, social media). Use it whenever a video needs music or sound, and for "موسيقى حماسية", "ايقاع قوي", "مزامنة على البيت", "beat sync", "drop", "الموسيقى مملة", "ركب موسيقى على الفيديو", "نزل الصوت تحت الكلام", even if only the edit itself was asked for.
---

# Beat-synced music

The rule: **every important moment of the picture has a reason in the music, and the music changes because something happens.**
It must sound made for this film. A track laid under a finished video is not enough.

Answer in the person's language; for Arabic, short and plain. You cannot hear: say what was measured, and ask them to listen.

## How

1. **Moments first.** List the cuts, the reveals (product, price, key word, logo) and the call to action, each with a time. Mark
   the one or two that matter most: those get the drop.
2. **Style and track.** Take the style of the ad from the table. Set the tempo **before** animating, and put every cut and reveal
   on a beat: `time = beat * 60 / bpm`. Cuts on even beats, reveals one beat after the cut, small things on halves.
3. **Score.** Write `score.json`: sections with energy, hits, build-ups, the end. Form and example: `references/score.md`.
4. **Compose, check, look.**

```bash
python3 K/scripts/beat.py analyse TRACK            # tempo, first downbeat, drop, key
python3 K/scripts/beat.py score  score.json m.wav  # also m.cues.json: kicks, snares, hits, cuts in seconds
python3 K/scripts/beat.py check  score.json m.wav  # has to end with "ok"
python3 K/scripts/beat.py mux    film.mp4 m.wav film-music.mp4
```

5. **The picture follows `m.cues.json`**: on a kick the camera goes in 1 to 2 % and back within a quarter second; on a hit 5 % and a
   short shake; words land exactly on the hit, so their movement starts about a quarter second before it. Snares move the text a
   little. Between hits it is calm. A pulse on everything is as dull as none.

A film that is already cut (a client's footage): keep its timing, choose the tempo that brings most cuts within 60 ms of a beat,
and move the other cuts by a few frames where the speech allows it. Never cut into a word for the music.

## Styles

| `style` | For | Tempo | Tracks of `ai-video-library` that fit |
|---|---|---|---|
| `social` | reels, offers, humour | 96-118 | `hype-hop-piano`, `funk-pop-slap-bass` (110), `bouncy-electro-pop` (104) |
| `luxury` | perfume, jewellery, real estate | 88-112 | `machine-pulse`, `french-touch-electro-funk` (110) |
| `tech` | apps, devices, services | 108-128 | `launch-pulse` (118), `future-house-pulse` (122), `machine-pulse` (110) |
| `sports` | gyms, cars, energy | 96-150 | `phonk-drive` (135), `halftime-hype-808` (104), `hard-trap-beat` (93) |
| `food` | restaurants, cafés | 100-120 | `kitchen-groove`, `funk-pop-slap-bass` (110), `electro-funk-bounce` (120) |
| `cinematic` | launches, stories | 80-110 | `dark-trailer-strings` (90), `brass-808-cinematic` (87) |

The name does not say how a track sounds to this person: for the first film of a client give two versions, same picture.
Not two films of one client with the same track. Without `music` the bed is synthesised; it is plainer, so use it only
when no track fits, and say so.

## What makes it strong

* **Contrast.** Energy goes 1.5, 3, 2, 3, not 3 all the way. Silence of a quarter to half a beat before a drop makes it large.
* One drop for about every ten seconds. Ordinary cuts get power 2, small things 1.
* Every scene starts on a first beat of the track: the engine recuts the track for that.
* The end: two hits and a final one (`end`), the logo or button moving with each, and about a second of ringing.
* A voice is the boss: `voice` in the score ducks the music by 10 dB under speech and brings it back in the gaps. No drop or
  fill on a word that matters. Quran, mourning, medical or serious topics get no beat at all: ask.
* Effects (whoosh, paper, click) are quieter than the beat; a whoosh is loudest exactly at the cut.

Needs numpy, ffmpeg and the `ai-video-library` skill beside this one, or a track file of your own.
