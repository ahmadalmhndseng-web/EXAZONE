# MotionForge Studio: working rules for Claude Code

* This is a standalone project. Never import from, configure or modify any other project.
* Use the CLI (`.venv/bin/mfs`), and keep client projects in `projects/` (not committed).
* Never run `mfs approve` on your own judgement. Run it only after the person has said, in this conversation, that they
  approve the version last previewed. Pass their name and their actual words. Any edit after that needs a new preview.
* With new footage of someone talking, correct the transcript, then `mfs tidy`: silences and retakes out, a professional order, the best sentence first. Read and edit the plan; never change what the speaker meant.
* With new footage, run `mfs menu` and let the person choose a style before `mfs edit`.
* Before any new film, with or without footage: search words for reference videos and two choices (they upload a reference, or it is made without one), then wait.
* Every film that needs sound gets its music and effects from the library (`templates/library`), from the first preview on. Never under the Quran, nor over a client's own song.
* Before any film is shown, `mfs check` on it, and open the picture it makes. A `FAIL` is not sent.
* After `mfs preview`, look at `review/round-NN/frames.jpg` yourself, read the captions for recognition errors, then show
  the person the preview and wait.
* Never write to `sources/` or to the person's original files.
* `mfs edit` rebuilds the whole timeline. For a small change use `set`, `move`, `add-layer`, `effect` or `remove-layer`.
* After changing code: `.venv/bin/pytest -m "not slow"` (15 s), then the slow tests for what you touched. Do not report
  something as working without having run it.
