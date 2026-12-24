# ahmed edit: glow reel (15 s, 1080x1920, 60fps)

Second version of the page reel, in the style of a reference the client sent: dark ground, warm bloom, a request box that
assembles, a typing camera move, then the finished edit. `timing.json` holds the beats, colours and all on-screen text.

```sh
npm install
pip install bpy==5.2.2 numpy scipy pillow     # Python 3.13; bpy only for the product clip
python footage/scene.py clip 60 12 a:0-41 b:0-29   # about 11 minutes on 4 CPU cores
./build.sh clip                               # grade, sound, render, mux, QA -> out/ahmed-edit-glow.mp4
npm run check                                 # repeat-frame test
```
