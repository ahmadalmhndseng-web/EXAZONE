# Whiteboard

A hand with a marker writes and draws on a board while a voice explains. Black pen lines, a few flat colours, one red word per board, nothing else.

**Two ways to use it.** Install the [whiteboard skill](https://github.com/Aaryan6/skills/tree/main/whiteboard) and ask your agent for `/whiteboard <any topic>`: it has the hands, the pen font, about 80 drawings, people, the voice timing and the pen sounds. Or edit one of the nine ready moves in `animations/components/whiteboard` (title question, cross out, this or that, bars, checklist, in and out, mood turn, erase and rewrite, find the line).

## Numbers
- Boards: stucco off-white (`#e9eae5` with grain and specks, default), clean glossy white, squared paper. One board look per film.
- Ink `#0a0a0a`, red `#d42a36`, blue `#1558b0`, green `#1f8a48`, highlighter `#fffb6e` multiplied. Fills: `#f9cf4a` `#f28c74` `#93cf78` `#93c3ec` `#dededb`.
- Lines 5 to 12 px on a 1080 wide board. Pen lettering, capitals 110 to 180 px for titles, 80 to 120 for words.
- A word is written in .4 to .7 s, a simple drawing in .8, a person in 1.1. Something new at least every 4.5 s.
- Boards last 3 to 7 s and change with a hard cut. No zooms, no camera.

## Rules
- Things are drawn on the word that names them.
- Change what is there: cross out, circle, erase, make the face sad. That tells the story.
- Mix the arrivals: mostly drawn, some slid in by two fingers, small extras pop.
- The marker in the hand has the colour that is being written.
- Second 0 already shows a drawing and the hand at work. The ending returns to the first drawing with one thing changed.
- Pen noise follows the hand. Music, if any, stays 22 dB or more under the voice.
- The hands are generated pictures, not photos of a person.

## Do not
- Write the whole spoken sentence on the board.
- Use a bulb, a target or gears just because the line is abstract.
- Mix in photos, 3D, gradients, glows or glossy fonts.
- Copy the logo, script or voice of the video that inspired a film.
