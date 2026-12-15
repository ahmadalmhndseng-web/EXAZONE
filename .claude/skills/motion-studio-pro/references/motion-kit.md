# motion-kit.js API

Loaded as `vendor/motion-kit.js` after gsap. Global `MK`. Every function takes the root timeline `tl` and an absolute time `at` (seconds). Functions that build things return the time they finish.

## Text
| call | does |
|---|---|
| `MK.textIn(tl, sel, at, {style, stagger, dur, by, from})` | styles: `rise` (y+blur), `mask` (word rises out of a clip — premium default), `pop`, `blur`, `slam` (huge→1, for hooks), `track` (letter-spacing, Latin only), `drop`, `swing`. Arabic is split by words automatically. |
| `MK.textOut(tl, sel, at, {style})` | `up`, `mask`, `blur`, `shrink` |
| `MK.split(sel, {by, mask})` | the splitter used above (returns unit spans) |
| `MK.count(tl, sel, from, to, at, {dur, prefix, suffix, decimals, arabicDigits, sep})` | number count-up |

## Reveals
| `MK.wipeIn / wipeOut(tl, sel, at, {dir, dur})` | clip-path inset wipes (`left/right/up/down`) |
| `MK.irisIn(tl, sel, at, {x, y, r, dur})` | circle reveal from a point |
| `MK.draw(tl, "svg path", at, {dur, stagger})` | stroke draw-on |

## Scene transitions (scenes = full-frame `.scene` layers; incoming starts hidden in CSS)
| `MK.cut(tl, out, in, at)` | hard cut |
| `MK.whip(tl, out, in, at, {dir, dur})` | lateral whip with motion blur |
| `MK.zoomThrough(tl, out, in, at, {dur})` | zoom into outgoing, incoming scales up |
| `MK.push(tl, out, in, at, {axis:"x"/"y", reverse})` | shared-axis slide |
| `MK.panelWipe(tl, out, in, at, {colors:[...], dir, dur, host:"#fx"})` | brand-colour panels sweep; cut under them; returns cut time |
| `MK.flash(tl, at, {peak, dur, color})` | flash frame on a hit |

## Accents
| `MK.punch(tl, sel, [times], {amt})` | beat bumps |
| `MK.shake(tl, sel, at, {amp, dur, seed})` | deterministic shake — apply to a wrapper (`.world`), not to an element GSAP already moves on x/y |
| `MK.float(tl, sel, {amp, rot, dur, total})` | idle bobbing |
| `MK.burst(tl, host, at, {x, y, n, len, r, color, w})` | radial lines |
| `MK.ring(tl, host, at, {x, y, size, color, w, scale})` | shockwave ring |
| `MK.underline(tl, sel, at, {color, dir})` | marker stroke under a line (`dir:"rtl"` default) |
| `MK.shine(tl, sel, at)` | glossy light sweep (logos, buttons, cards) |

## Camera & texture
| `MK.camera(tl, worldSel, [{at, x, y, scale, rotation, dur, ease}])` | keyframed camera on a world layer |
| `MK.drift(tl, sel, at, dur, {from, to, x})` | slow continuous push |
| `MK.parallax(tl, [{sel, depth}], at, dur, dx, dy)` | layered parallax |
| `MK.grain(tl, sel, total, {opacity, fps})` | deterministic film grain |
| `MK.ease` | named eases: enter, exit, move, snap, bounce, soft |
| `MK.rand(seed)` | seeded random for any procedural layout |

## Rules that bite (learned in production)
1. **Entrance `fromTo` keeps the default `immediateRender:true`.** With `immediateRender:false` the element sits fully visible until its entrance time (cards/CTA showed up early in testing). Use `immediateRender:false` only for a *second* tween on a property that an earlier tween already controls (punches, exits, re-scales).
2. Tween transforms (`x, y, scale, rotation, xPercent`) and `opacity/filter/clipPath` — never `left/top/width/margin` (check rejects layout tweens; panel resizes were the one exception tolerated in the chat template).
3. Don't set a CSS `transform` on something GSAP transforms — use `gsap.set(el, {xPercent:-50})`.
4. One transform owner per element: shake the `.world`, punch the element, move the scene.
5. Everything deterministic: `MK.rand(seed)` instead of `Math.random()`.
6. End with `window.__timelines["main"] = tl; tl.seek(0);`.
