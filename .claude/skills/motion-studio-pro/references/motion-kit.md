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

## Direction: movement, light (added from studio practice)
| `MK.anticipate(tl, sel, at, {x, y, scale, rotation, amt, pre, dur, ease, squash})` | wind-up opposite to the move (`pre` s, `amt` of the distance) then the move; squash on by default |
| `MK.follow(tl, sel, at, {rotation, y, lag, dur})` | follow-through: secondary parts overshoot and settle elastically after the main body stops (badges, tags, buttons) |
| `MK.spotlight(tl, host, [{at, x, y, r, dur}], {dim, color, z, off})` | dark overlay with a moving soft light hole; keys move it; `off` = time it fades away |
| `MK.focus(tl, focusSel, othersSel, at, {dim, blur, scale, until})` | dims + blurs everything but the focus element |

## Info cards & labels (land each on its spoken word)
| `MK.card(tl, host, at, {type:"ok"/"no"/"info", title, sub, x, y, w, size, until})` | white card with round icon: green ✓ = do, red ✕ = don't, amber ! = how it works. Sub-line never below 30px |
| `MK.pin(tl, host, at, {text, x, y, color, dark, size, until})` | small pill with a pulsing dot; put it in the moving world to travel with an object; returns the element (count inside its `span`) |

## Voice sync (needs words.js from make_vo.py / mix_vo.py)
| `MK.at(word, n=0, offset=0)` | time the n-th occurrence of `word` is spoken (diacritics/punctuation ignored) — place every move with it, never with hard-coded seconds. Exact word wins, else substring. **Repeated words (بس، هسه) need `n`** — check the snapshot that the move lands on the right line |
| `MK.lineStart(key)` / `MK.lineEnd(key)` | start/end of a VO line |
| `MK.captions(tl, host, WORDS, {max:3, gap:0.45, top:300, left, width, dimWord, maxMerge, kwFrom, kwInk})` | word-by-word pills: spoken words light up, `*keywords*` get a box (`.mk-kwbox`). Template CSS styles `.mk-cap-in`, `.mk-w`, `.mk-kw`, `.mk-kwbox`, `.mk-cap-long`. Chunks grow past `max` (to `maxMerge`) until they meet the readability floor. Captions without a pill (white text on dark video): pass `left:120,width:660` to centre them in the safe column and `kwFrom:"#fff", kwInk:"#06121a"` so keywords stay readable before their box lands. |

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
