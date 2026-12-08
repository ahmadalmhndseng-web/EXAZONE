# Typography Forensics (47.7)

## Detection
1. Morphological-gradient blocks -> grouped into text lines.
2. Glyph analysis on a padded Otsu crop: baseline alignment, glyph-height consistency, colour uniformity, glyph-shape and shape diversity, stroke ratio, contrast, polarity.
3. Tracks: strong detections are linked over time; weak detections extend a track only if polarity, height, continuity and monotone (backward) reveal constraints hold. Tracks break at cuts.
4. Per track: first appearance, fully revealed, exit start, last appearance, reading hold (longest stable run), reveal unit (character / word / line / whole), stagger, entry/exit motion (slide, scale, fade, mask), tracking (letter-spacing change), alignment estimate, weight class estimate, easing fit of the reveal.
5. Line groups: multi-line blocks with line stagger.

## OCR and font identity
OCR runs only if `tesseract` + `pytesseract` are installed; otherwise text content is a VISUAL REVIEW item. **Fonts are never identified from appearance.** Report only class descriptors (sans / serif / condensed / heavy) as estimates. A font may be named only when verifiable: embedded metadata, a licensed project file, or the user confirms it.

## Reading-time check
Hold >= 0.3 s + 0.06 s per character is a common legibility floor for short supers; Arabic RTL supers usually need slightly longer. Report measured holds; do not judge them as wrong without context.

## Adapting
Reuse the *behaviour* (reveal unit, stagger, easing, hold, rhythm against the beat) with the new brand's own typeface and copy. For Arabic, a per-character stagger breaks joined letterforms - use word or line reveals, or mask reveals that run right-to-left.

## Known limitations (see tests/TEST_REPORT.md)
False text tracks on regular textures (window grids, stripes) can survive the filters - confirm visually. Tracking (letter-spacing) animation on short words can be missed.
