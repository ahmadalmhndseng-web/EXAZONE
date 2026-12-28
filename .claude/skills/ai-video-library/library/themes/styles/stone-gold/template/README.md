# The 3D shots

Blender runs as a Python module, there is no window. The shots are in `three/scenes.py`, the materials, lights, camera and objects (carved stone, gold, glass, velvet chair, light beam, dust, stone chips) in `three/lib.py`.

1. Copy this folder into the project.
2. Python 3.11: `uv venv --python 3.11` then `uv pip install bpy==4.5.* numpy`. An NVIDIA card is needed as written; for another card or the processor, change `OPTIX` and `c.device` in `reset()`.
3. Change the words at the top of `three/scenes.py` (doubts, card, sign, price, slabs).
4. One still first: `python three/scenes.py nine still test 57.8 .5 24` makes `test_57.80.png` at half size.
5. The whole shot: `python three/scenes.py nine anim 1 20` writes 1080x1920 frames at 30 per second into `three/out/nine/`. Frames that exist are skipped, so it can be stopped and started again.

| scene | shot | frames |
|---|---|---|
| `reserved` | light finds the empty seat | 94 |
| `days` | day tiles turn to ticks | 64 |
| `doubts` | three stones land | 117 |
| `tags` | price tags turn blank | 96 |
| `bulb`, `relight` | light covered, light returns | 131, 48 |
| `wall` | wall drops in front of a shop, camera over it, then down into it | 224 |
| `crack` | stone shatters | 51 |
| `doors` | stone and gold slabs close the gap | 126 |
| `two` | second chair slides in | 73 |
| `nine` | the price in gold | 43 |
| `stairs` | wall becomes gold stairs | 133 |
| `yours` | card turns over | 74 |

**Time.** On a laptop RTX 3050 a full-size frame takes 11 to 20 seconds, so all 1,274 frames take 4 to 7 hours, and two or three times that when something else uses the card. Half size is about four times faster and still looks good on a phone if you sharpen it a little. Say this to the person before you start. The card slows down when it is hot: `COOL=83` waits a few seconds before a frame when it is above 83 degrees.

Move a time inside a shot and every number in that shot's function has to move with it: they are written in film seconds.
