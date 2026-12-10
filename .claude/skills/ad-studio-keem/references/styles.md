# Styles in detail

Each style sets fonts, colour surfaces per scene, entrance motion, transition, music mood and pace (`speed` multiplies every scene duration).

| Style | Fonts (AR / EN) | Speed | Music | Transition | Entrances | Example |
|---|---|---|---|---|---|---|
| swoosh | Cairo / Poppins | 1.0 | energetic 120 | brand-coloured line sweeps across, crossfade | line wipe reveals, back-out pops | burger-swoosh-ar, dental-swoosh-en |
| kinetic | Alexandria + Cairo / Poppins | 0.85 | energetic 128 | hard cut + white flash + zoom punch | words slam from 2.6× with blur | gym-kinetic-ar |
| luxury | Amiri + Tajawal / Playfair + Poppins | 1.3 | luxury 84 | slow fade through dark + gold line | blur-fade rise | perfume-luxury-ar |
| pop | Lalezar + Cairo / Poppins | 1.0 | energetic 124 | colour circle iris | elastic, rotated stickers, confetti | kids-store-pop-ar |
| neon | Changa | 0.95 | energetic 124 | glitch slices + shake | neon flicker | gaming-neon-ar |
| minimal | IBM Plex Sans Arabic / Poppins | 1.05 | chill 100 | next page pushes up | words rise from a mask, expo ease; progress bar | pharmacy-minimal-ar |
| gradient | Readex Pro / Poppins | 1.0 | energetic 112 | blur dissolve with scale | blur-to-sharp rise | app-gradient-ar |
| editorial | Markazi Text + IBM Plex / Playfair + Poppins | 1.1 | chill 96 | horizontal page turn (from the left in Arabic) | mask rise, rules draw, issue numbers | cafe-editorial-ar |
| blocks | Noto Kufi Arabic + Almarai / Poppins | 0.9 | energetic 126 | five colour stripes wipe across | slanted slams, blocks grow | streetwear-blocks-ar |
| heritage | Aref Ruqaa + El Messiri / Playfair + Poppins | 1.15 | luxury 90 | eight-point star iris | gentle rise, ornaments, rotating star pattern | ramadan-heritage-ar |

## Colour behaviour
- **swoosh**: alternates `primary` (text white, accent `secondary`) and `light` (text `dark`, accent `primary`).
- **kinetic**: cycles black → primary → white.
- **luxury**: always dark; accent `gold`.
- **pop**: cycles primary, yellow, sky, pink, violet; ink chosen for contrast.
- **neon**: dark; glow = `primary`, accent = `neon`.
- **minimal**: white / off-white; everything accented with `primary`.
- **gradient**: each scene a diagonal gradient of `primary`, `secondary`, `tertiary` with drifting blobs; accent `highlight`.
- **editorial**: paper (`paper` or #F4EFE6) with a dark spread every third scene; accent `primary` (or `secondary` when primary is black).
- **blocks**: cycles primary → dark → secondary → white with decorative blocks.
- **heritage**: alternates deep `primary` (gold accents) and sand `light`.

Use a palette that suits the style (see ad-brand). Low-contrast combos to avoid: `secondary` close in brightness to `primary` in swoosh/blocks; very light `primary` in luxury/heritage/neon.

## Picking for common businesses
Restaurant → swoosh/blocks/pop · Café → editorial/luxury · Clinic/dental → swoosh/minimal · Pharmacy → minimal · Salon/beauty → luxury/gradient/minimal · Gym → kinetic/blocks · Fashion → editorial/blocks/kinetic · Perfume/jewellery → luxury/heritage · Real estate → luxury/minimal/editorial · App/fintech → gradient/minimal · Gaming → neon · Kids/gifts → pop · Ramadan/Eid/dates → heritage.
