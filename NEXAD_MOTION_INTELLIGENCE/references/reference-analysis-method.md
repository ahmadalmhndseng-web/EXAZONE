# Reference Analysis Method (47.1 / 47.2 / 47.14)

## Principles
1. **Access first.** Only analyse a file that `video_probe.py` could open. If the user gives a URL or a file that cannot be read, say so: never describe a video that was not accessed.
2. **Preserve the source.** Scripts open sources read-only. The SHA-256 in `probe.json` is checked again by `validate_analysis.py`. All outputs go to `analysis/<stem>/`.
3. **Measured vs estimated.** Every number is one or the other. *Measured* = computed directly from decoded frames/samples (timestamps, frame indices, displacement, histogram change, onset times). *Estimated* = fitted or interpreted (easing family, camera move type, blur origin, reveal unit).
4. **Sampled is not all.** `frames_manifest.json` states how many frames were extracted out of how many exist. The motion, scene and typography passes decode **every** frame at reduced resolution; frame extraction for visual review is a sample.
5. **Visual review is mandatory.** Reports contain `VISUAL REVIEW` blocks. Fill them only after viewing the contact sheets / frames (Read the JPGs). If you cannot view them, leave the block and say why.

## Pipeline (`nexad_reference.py reference VIDEO`)
| Step | Script | Output |
|---|---|---|
| Probe + integrity | video_probe.py | probe.json, frame_times.npy |
| Cuts, transitions, scenes, composition | detect_scenes.py | scenes.json |
| Camera, layers, objects, blur | analyze_motion.py | motion.json |
| Motion-aware transition refinement | detect_scenes.py --refine | scenes.json (refined) |
| Kinetic typography | analyze_typography.py | typography.json |
| Audio events + tempo | extract_audio.py | audio.json |
| Evidence frames | extract_frames.py | frames/, frames_manifest.json |
| Contact sheets | generate_contact_sheet.py | contact_sheet_NN.jpg, scenes_sheet.jpg |
| Sync, timeline, DNA, report | build_report.py | sync.json, timeline.md, motion_dna.json, report.md |
| Honesty / completeness checks | validate_analysis.py | validation.json |

## Analysis levels (47.2)
| Level | Analysis width | Evidence frames (cap) | Use |
|---|---|---|---|
| quick | 240 px | every scene start/mid/end + events (120) | triage |
| standard | 320 px | + camera/transition/type keyframes (400) | default |
| deep | 480 px + Farneback flow | dense around every event (1500) | frame-accurate study |

Frame names carry the original index and timestamp: `f000123_t0004.100.jpg`. Timestamps come from packet PTS, so VFR sources stay correct.

## Timecodes
`HH:MM:SS.mmm` from the source's real presentation timestamps. Frame index = 0-based decoded order. For a segment analysis (`--segment S E`) the timecodes remain those of the full source.

## Workflow for the agent
1. Run the command. 2. Read `report.md` and `validation.json`. 3. Open the contact sheets and the frames listed in section O. 4. Fill the VISUAL REVIEW blocks (subject, story role, text content, identity elements to exclude). 5. Present the findings with their confidence. 6. Offer `/extract-dna`, `/apply-dna`, or `/build-library stage`. Never approve a library entry yourself.
