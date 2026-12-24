# ahmed edit: 15-second Instagram reel

1080x1920, 60fps, 15 s, synthesised music and effects. `timing.json` holds the beats, colours and all on-screen text.

```sh
npm install
pip install bpy==5.2.2 numpy scipy pillow     # Python 3.13; bpy only for the product clip
python footage/scene.py clip 60 12 a:0-41 b:0-29   # about 11 minutes on 4 CPU cores
./build.sh clip                               # grade, sound, render, mux, QA -> out/ahmed-edit-reel.mp4
npm run check                                 # repeat-frame test
```

To use a real client clip, replace the images in `footage/raw` and `footage/graded` (`a000.jpg`..`a041.jpg`, `b000.jpg`..`b029.jpg`)
and run the last steps of `build.sh` without `grade.py`.
