# Style 38, the page bursts (الصفحة تنفجر)

A film about a page, set to a song, without a voice. The page stands calm in its telephone and lights up square by square, a square on a beat. A thumb presses, everything trembles, and when the music comes in the squares burst out into a space in the brand's colour, each playing one of the works. The camera flies from work to work; in the quiet part the services are named; four slams on four beats; then the squares gather as small pieces and are the logo, with the handle and a button.

For an Instagram page, a portfolio, a shop, a restaurant, a clinic that has videos and pictures to show, and a song. 13 to 25 seconds: the tempo of the song decides. Somebody has to speak, or there is one single product: another style. Upright only. Not for a recitation of the Quran.

## Ask for

The name and the handle of the page, the logo, the colours, 9 to 12 works (videos or pictures; fewer repeat), the song, and what they offer in up to four short words. Never make up followers, services, prices or reviews: the page shows no numbers.

Their own song plays alone, with no sounds over it. Without a song, take a track of the library: then the film has its sounds too. Tell them to have the right to use a song they publish with.

## Make it

1. ```bash
   $MFS new P --post
   $MFS add P song.mp3 --as music
   $MFS add P logo.png --as logo
   $MFS add P video.mp4 --as cake          # every work, with a short name in Latin letters
   bash <this skill's folder>/scripts/pageburst.sh P --name "اسم الصفحة" --cta-handle "@handle" --cta-button "راسلنا" --colors "#7b3aec"
   ```
   It finds the beats, lets the burst fall where the song comes in, and writes `P/pageburst` with `film.json`. It prints the commands that follow.
2. **Now write the film**, in `film.json`:
   * `stops`: five works the camera stands before, each with one to three words. Together they are one sentence, such as `لقطاتك الخام / تصير هيج / تشد / تحكي / وما تنترك`. The first tile turns round and is the second, so put a before and its after there.
   * `say`: up to four services, those they named. `slams`: three words on three full-screen works, and the last work without one.
   * `works`: `at` is the second from which 2.2 seconds are shown. Choose the moment in which most happens; look at the video first. Put the best ones in `stops` and `slams`.
   * `hook`: two short lines for the first frame, which is the thumbnail. `calm`: three lines before the press. `job`, `bio`: as on the real page.
3. Run `pageburst.sh P` again after every change of `film.json`: it draws the letters and takes the works anew. `film.json` itself stays as you wrote it.
4. `sheet`, look at every picture; then `info`, `preview`, `mix.py` as printed, in the background (about 7 seconds for each second of film).
5. `$MFS check P`, open its picture. Show the preview and wait.
6. After their yes in their own words: the `Final` line, 2160 x 3840. The works are taken again in a larger size first.

## The beats

`time` in `film.json`: beat k falls on `first + step * k`. 0 the page is calm, one square lights up on each of 0 to 8, 13 the thumb, 16 the burst, 18, 20, 22, 24, 26 the five stops, 28 quiet, 32 to 35 the slams, 36 the squares gather, 38 the logo, 39 the handle, 40 the button.

Does the burst miss the moment at which the song comes in: `"drop_at": 31.5` (second of the song) in the brief, delete `film.json`, run again. Look at it: the quiet part must sound quieter, or the burst has no force. A song without a steady beat is refused: style 23.

## In the brief

```json
{"name": "…", "cta": {"handle": "@…", "button": "راسلنا"}, "colors": "#7b3aec,#a78bfa", "headline": "لا تفتح|هاي الصفحة!",
 "pageburst": {"works": [{"file": "cake", "at": 4.2}, {"file": "shop"}], "job": "…", "bio": "…", "say": ["…"], "stops": ["…"], "slams": ["…"],
               "track": "hype-beat", "drop_at": 31.5, "sounds": true}}
```

## Changes

| They say | Do |
|---|---|
| Another word, another work in front | `film.json`, then `pageburst.sh P` |
| Another moment of a video | its `at` in `works` |
| Another song | `$MFS add P new.mp3 --as music`, delete `film.json` (keep the words: copy them over), run again |
| With a soft hit at the burst over their song | `"sounds": true` in `film.json` |
| Another colour | `colors` in `film.json`; the ground, the letters and the thumb follow. Pale and yellow colours are made deep enough for white words |
| Only these seconds again | `render.mjs . preview 7 9`, then `mix.py . preview` |

`$MFS save P` keeps works, song and plan. After `$MFS open`, run `pageburst.sh P` once and go on.
