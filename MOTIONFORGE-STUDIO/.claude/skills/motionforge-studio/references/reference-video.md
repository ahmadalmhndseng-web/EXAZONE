# Studying a reference video

The person wants everything in it, from the first move to the last, frame by frame. A general description is a failure here.
The aim is to recreate its rhythm and moves with new material, never to copy its footage, music or faces.

## 1. Measure

```bash
$MFS study <video> <folder> [--language ar|en]       # about half a minute for a 35 s clip, up to 3 minutes of video
```

* `study.md`: shots, how each one enters, camera moves with start, end, amount and fastest moment, where and when something
  changes in the picture, colours, words, sudden sounds, tempo, loudness. `study.json` has the beats and all numbers.
* `frames-NN.jpg`: every frame, 40 to a sheet, with frame number and second.
* `sound-NN.png`: spectrogram, 12 seconds each, with the words below. Sound cannot be heard here, only measured: say so.

## 2. Look at every sheet

Open all of them, several per message, and note while looking. The numbers miss things and mislabel some: a fast zoom can be
reported as a blur, a speaker's gesture as a change, a turn as a camera turn when it is the speaker who moves. The frames decide.
Where a sheet is too small to read (type edges, easing, a transition of 3 frames), cut that part out larger:

```bash
ffmpeg -ss 5.2 -t 0.5 -i ref.mp4 -vf "scale=480:-2,tile=5x3" -frames:v 1 close.png
```

For each shot, write down:

1. **Filming**: place, light, framing, angle, lens feel, how the speaker moves, camera on a stand, in the hand or added in the edit.
2. **Camera moves**: from and to in frames, amount, how it speeds up and slows down, what it lands on.
3. **Transition in and out**: kind, number of frames, direction, what hides the cut, the sound with it.
4. **Type**: words, weight, colour, size against the frame, in front of or behind the person, how it enters, stays and leaves, in
   frames; whether it is fixed to the scene or to the screen.
5. **Graphics**: what appears, from where, in which order, with how many frames between them, how it leaves.
6. **Sound**: hits, rises, gaps in the music, and exactly which picture event each belongs to.
7. **Why it works**: what the viewer is meant to feel or do at that second.

## 3. Report

In the person's language, shot by shot with times and frame numbers, and small frame strips for the important moves. Before that, one short
summary: length, shots, average shot, tempo, the three or four ideas that carry the video. After it, a table of every move with three possible answers:

| Move | In the studio? |
|---|---|
| ... | ready (which style or layer) / can be added / cannot be made (why, and the nearest thing) |

End by asking whether to add it as a new style or as moves for an existing one. After a yes, build it, test it on the person's
own footage and compare with the reference side by side before saying it is done.
