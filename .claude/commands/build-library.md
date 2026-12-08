---
description: Approval-gated motion knowledge library (stage/list/approve/reject) (NEXAD Module 47)
argument-hint: ARGS
---

Follow `NEXAD_MOTION_INTELLIGENCE/SKILL.md` (Module 47 of NEXAD MOTION MASTER V3).

Run from the repository root:

```
python3 NEXAD_MOTION_INTELLIGENCE/scripts/nexad_reference.py build-library $ARGUMENTS
```

`stage` and `list` are allowed. Run `approve CANDIDATE --by NAME` only when the user has explicitly approved that candidate in this conversation, with their own name. Never approve on your own initiative.
