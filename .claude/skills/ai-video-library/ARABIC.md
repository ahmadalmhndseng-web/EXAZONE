# Arabic in this library

`AVL use` puts one script, `arabic/arabic.js`, first in each page. It gives Arabic letters matching fonts, sets the
direction, keeps letters joined when words are taken apart, and turns wipes round so they open from the right. Pages with
Latin words look as before. `arabic/ratings.json` holds the result of looking at every page with Arabic words in it:
274 good, 27 with a condition (`AVL show` prints it), 7 not usable because English is part of the picture.

## Writing the words

- **Short.** Arabic words are wide. Where a piece fits its word to the frame, three to five letters look best.
- **Cue words must be the same word.** In the cartoons `@1:read` means "when line 1 says *read*". Put the Arabic word
  there, spelled exactly as in the line, or the page stops with an error.
- **Units go in `prefix`** beside a rolling number, with `suffix` left empty: `prefix: "ألف"`. Digits stay 0-9.
- **Punctuation:** ؟ and ، rather than ? and , .
- **Keep the marks** a piece uses inside its text (`*word`, `|`, `<br>`, `[word]`); they choose the accent and the breaks.
- **Hand lettering on the whiteboard** has its own bold hand font. Do not colour one word inside a sentence there.
- Kashida (ـ) and letter spacing are not needed; spacing is switched off for Arabic because it cuts the joins.

## From the right

Most pieces are centred or take their side from the text. The left-hand ones (all of Swiss Type, for example) read better
with `AVL use <id> <project> --mirror`, which moves everything that sits near the left edge to the right one. Take a still
afterwards: a piece whose picture is tied to the left side is better without it. To switch it on or off later, add or
remove `data-ar-mirror` on `<html>`.

## What was changed in the library

- `themes/styles/editorial-grid/theme.js`, `animations/components/whiteboard/engine/stage.js`,
  `captions/chat-bubble/caption.html`: an extra path for Arabic words, marked "not in the original library".
- Two fonts that are sold commercially were replaced by free ones: Great Vibes (parchment-lime) and Figtree
  (launch-editorial). Three more that no page needs were left out.
- Preview films, poster pictures and three themes that have no code yet ("Coming soon") were left out.

Fonts for Arabic: Cairo, Amiri, Aref Ruqaa, Lemonada, all under the Open Font License (`arabic/fonts/`).
To change the script edit `arabic/arabic.src.js` and run `python3 arabic/build_arabic.py`.
