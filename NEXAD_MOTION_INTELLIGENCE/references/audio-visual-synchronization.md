# Audio-Visual Synchronization (47.9)

## Audio measurement (`extract_audio.py`, 22.05 kHz mono)
- Onsets: STFT spectral flux (frame time anchored at 0.75*NFFT) + sample-level refinement.
- Tempo: onset-envelope autocorrelation; beat phase fitted on a low-band-weighted pulse and snapped to onsets within 60 ms. Reported as "no periodic tempo" when the peak is weak.
- Impacts: strong low band + long decay + noisy spectrum. Whooshes: rising high-band noise swells. Silences: < -45 dBFS. Speech-like: 3-8 Hz syllabic modulation (heuristic; transcription only with Whisper installed).
- Loudness: ffmpeg ebur128 integrated LUFS / LRA / true peak.
- Container offset: each audio stream's `start_time_s` is recorded; AAC encoder priming (~21-24 ms) may not be compensated in some containers (seen in MKV test C) - check before calling something "late".

## Sync measurement (`build_report.py` -> sync.json)
Visual events (cuts, transition starts/peaks, camera move starts/stops, object event starts, text appearances) are matched to beats/onsets/impacts:
- **on** = within 1 frame + 5 ms, **near** = within 2 frames.
- Cut-on-beat count is compared with the **chance expectation** for that tempo and frame rate, so "4/4 cuts on beat" is meaningful only if chance is low.

## Rules
- A sound event is reported only from the audio signal. **Never infer a sound from visuals** (a door slam on screen with no transient is "no audio event").
- No audio stream -> the section says so; nothing is invented.

## Reuse
Translate as structure: "cuts land on downbeats every 2 beats at 120 BPM; impacts sit on scale-peak frames; whoosh starts 8-10 frames before a whip". Use the new track's own grid.
