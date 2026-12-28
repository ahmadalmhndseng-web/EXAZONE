# The film source

`film/` holds the whole 28 second film: 3D scenes, words, camera and sound, written in Blood for the Bloodshot film studio. Both are young and change often, so expect to fix small things on a newer version.

You need this only to change the 3D pictures. To change words, edit `CONFIG` in `../preview.html`.

## Render it
1. Get Bloodshot from github.com/anomalyco and build it as its own guide says.
2. Copy `film/` into the examples folder as `src/examples/studies/transfusion/` and build it like the other studies there.
3. Render stills to check, then all 840 frames as stills (`--stills <folder> --at f0,f1,...`) with `--size 1920x1080 --scale 2`. The scale must be a whole number.
4. Clean the noise: `python clean.py in.png out.png [in out ...]`. It needs numpy, Pillow and Open Image Denoise. Point `OIDN_DIR` at the folder with its library files. Blender ships them.
5. Join the frames at 30 per second with ffmpeg and add the sound.

The film turns off the denoiser inside Bloodshot because it left specks on moving edges. Cleaning each finished frame gave a clean picture from only 8 samples.

## Switches in `film/kit.blood`
| Name | What it does |
|---|---|
| `WIDE` | `true` is 16:9. For upright 9:16 set `WIDE` false, `W` 540, `H` 960, `MID` 270 |
| `PLATE` | `true` leaves out all words and panels. The shots in `../assets/frames` were made this way |

## Time
On a laptop with an RTX 3050 (4 GB) one 1920x1080 frame takes about 4 to 8 seconds, so the film takes 1 to 2 hours. Render in small groups of frames, so a stop costs you only one group.
