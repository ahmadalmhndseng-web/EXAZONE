# NEXAD Motion Intelligence - Module 47

The reference video analysis engine for NEXAD MOTION MASTER V3. It measures a reference video (camera, motion curves, transitions, kinetic type, blur, composition, audio sync) and turns it into reusable, original **Motion DNA**.

```bash
pip install -r requirements.txt          # + ffmpeg on PATH
python3 scripts/nexad_reference.py reference my_reference.mp4
# -> analysis/my_reference/report.md, timeline.md, motion_dna.json, contact sheets, frames/
python3 scripts/nexad_reference.py apply-dna --dna analysis/my_reference/motion_dna.json --brief brief.md \
        --analysis analysis/my_reference --out production_translation.md
```

- Agent instructions and rules: [SKILL.md](SKILL.md)
- Method documents: [references/](references/)
- Integration notes: [MODULE_47.md](MODULE_47.md)
- Test results on five ground-truth clips: [tests/TEST_REPORT.md](tests/TEST_REPORT.md)

Sources are never modified. Nothing enters `knowledge/` without explicit approval. Fonts, shutter angles and camera optics are never "identified" from appearance.
