---
description: Build NEXAD Motion DNA from an analysis folder (NEXAD Module 47)
argument-hint: ARGS
---

Follow `NEXAD_MOTION_INTELLIGENCE/SKILL.md` (Module 47 of NEXAD MOTION MASTER V3).

Run from the repository root:

```
python3 NEXAD_MOTION_INTELLIGENCE/scripts/nexad_reference.py extract-dna --workdir $ARGUMENTS
```

The argument is an analysis folder. Present the principles with their evidence timestamps, confidence and limitations. The DNA stays a draft: it is not added to the library.
