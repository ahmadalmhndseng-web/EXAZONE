# Generating shots

One self-contained prompt per shot, in English, for Google Flow/Veo or whatever tool the user has:

1. **Continuity header**, repeated word for word in related shots: model lock, product lock, light, palette.
2. Reference images by exact file name, and the order to upload them.
3. Action, and how the hand holds the product.
4. Framing, lens look, camera movement, light, background, texture, colour.
5. Start frame, end frame, seconds.
6. What must not happen: changed face, changed label or logo, extra fingers, floating or warped product, invented text.
7. Sound, only if the tool makes sound.

Generate the product without readable text where possible, and use a real product photo for the close-up.

## If no generation tool is connected
Say so, then hand over: the prompt, the reference order, the settings to choose, the expected start and end frame, and what to check. Mark the shot `READY_FOR_USER_GENERATION` in `shot-list.csv`. The edit continues when the user uploads the shots.

Never invent endpoints, model versions, job numbers or finished states.
