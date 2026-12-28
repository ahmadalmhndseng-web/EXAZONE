# Transfusion

## In one line
A launch film with no voice: one wet red material on near-black, one claim per second, and every cut on the beat.

## The rule that makes it work
Pick one material and let it become everything. In the preview a drop falls, bursts into cells, the cells form the name, the camera rides with them through a vessel, the same drop crushes a bin, and the cells form the name again at the end. The viewer follows one thing the whole way, so there is no need for a voice to join the scenes.

Each claim is shown, not only written. "0.2 s" appears while a wave crosses the field of code in 0.2 seconds of screen time. "The music is code too" appears while the pads light on the same 16 steps you read above them.

## Shape of the edit
28 seconds at 120 beats per minute. A beat is 0.5 s, a bar is 2 s, and scenes start on a bar.

| Second | Scene | Job |
|---|---|---|
| 0 to 4 | Drop falls, bursts, becomes the name | hook, readable in the first frame |
| 4 to 6 | Ride through a vessel | two fast claims |
| 6 to 8 | Drop crushes the bin | the old way is gone. The only bright scene |
| 8 to 10 | One line changes, a wave checks the rest | the number |
| 10 to 14 | Eye wakes, looks at the title, camera dives in | second name, on the music drop |
| 14 to 18 | Values change, the object changes | the demo |
| 18 to 20 | Pads play the beat | the demo, with sound |
| 20 to 22 | Eight words, a quarter second each | recap |
| 22 to 25 | "No camera." "No footage." The code is counted | proof |
| 25 to 28 | Both names, what it is, where to find it | end card |

## Look
| Thing | Value |
|---|---|
| Stage | `#0A0506`, a warm near-black, never pure black |
| Material | deep red, smooth, with a clear coat. Hard white strip lights show up in it as clean reflections |
| Light | large soft cards with one red rim light behind. No glow added later |
| Bright scene | warm grey studio, used once |
| Camera | always moving, with motion blur and shallow focus |
| Colours | red belongs to the material. In words it marks one line only: the thing that changes |

## Words
- Mona Sans Bold for sentences, Anton for names and numbers, JetBrains Mono for code.
- Bone white `#F4ECE4`. On the bright scene ink `#1C0E0E`, with deep red `#C40816` for the punchline.
- Four words a line at most, two lines at most. Each line gets about one second.
- Letters rise from half their height and straighten, 14 ms apart, and are readable after 0.2 s. One-word cuts are there at once with a small bump.
- Words sit left when the object is right, or in the dark middle. If a bright object passes behind, use `shade: "left"` or `shade: "top"`.

## Sound
- No voice. The music, hits and small sounds come from one score, made in code with the film (`template/film/sound.blood`), so every hit lands on its frame.
- The preview uses `assets/transfusion-score.mp3`. It is timed to these 28 seconds. For another length pick a track near 120 beats per minute and cut on its beats.
- Leave a short gap before the eye finds the title. The drop feels bigger after half a second of quiet.

## Signature shots
| Shot | Animation |
|---|---|
| A drop falls and bursts | `tf-drop-bursts` |
| Ride through a vessel | `tf-cell-ride` |
| The bin is crushed | `tf-bin-crushed` |
| One change, a wave checks the rest | `tf-one-change-wave` |
| The eye finds the name | `tf-eye-wakes` |
| A value changes, the object changes | `tf-change-the-code` |
| Pads play the pattern | `tf-beat-pads` |
| The code is counted | `tf-count-the-source` |

## Make your own
1. Copy `preview.html` and change the words in `CONFIG`. The options are listed at the top of `transfusion.js`.
2. Drop or reorder scenes. Each shot is `{ t, seq, from, to }`, so keep starts on a beat.
3. The name made of cells in `drop`, `recap` and `end` is part of the 3D picture and says BLOOD. For your own name use `drop` up to frame 57, the eye scene and the plain dark scenes, or render the shots again.
4. To change the 3D itself, follow `template/README.md`.

## Do not
- Add a voice. The words are the script.
- Make it horror: no wounds, no splatter on people, no dripping letters.
- Type a number you cannot source. Print where it is from under it.
- Use a second bright scene, or a second accent colour.

## About the preview
It is an unofficial fan film about the Blood language and the Bloodshot film studio, not made or approved by their team. The numbers on screen are the ones the Blood team published. Replace them for any other subject.
