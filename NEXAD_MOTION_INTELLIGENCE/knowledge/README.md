# NEXAD Motion Knowledge Library

Two kinds of entries:

| Kind | Where | How it gets there |
|---|---|---|
| **Seed technique cards** (`seed_*.json`) | each `*_library/` | shipped with Module 47; generic, vendor-neutral technique knowledge - not derived from any specific video |
| **Approved reference principles** (`ref_*.json`) | each `*_library/` | **only** via `build_library.py approve CANDIDATE --by NAME` after the user explicitly approves a staged candidate |

`_staging/` holds candidates from `build_library.py stage --dna motion_dna.json`. Nothing is moved out of staging automatically.
Entries store technique only (principle, parameters, evidence timecodes, limitations, source file name + SHA-256) - never frames, audio, logos or other identity assets.

Libraries: camera_library, transition_library, typography_library, easing_library, motion_blur_library, composition_library.
