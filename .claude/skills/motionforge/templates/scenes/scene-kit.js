/* MOTIONFORGE scene kit: reusable, deterministic helpers for HyperFrames story/ad compositions.
   Plain browser JS, no dependencies besides GSAP (vendored in the project: vendor/gsap.min.js).
   Include with <script src="scene-kit.js"></script> BEFORE your timeline code, copy the file into comp/.
   Rules honoured: no Math.random/Date.now, no repeat:-1, entrances only (the transition is the exit). */
(function (g) {
  const SKIN = '#FFD5C2', DARK = '#3D405B';

  /* Flat SVG person, side view. o: {id (unique), sweater, sit, cap (hex|false), eyes:'one'|'two', smile}
     Returns an SVG string; put it inside <g id="..." transform="translate(x,y) scale(s)"> (origin = feet).
     Ids created: <id>body, <id>head, <id>arm, <id>flat, <id>smile (mouth swap: set opacity). */
  function person(o) {
    const id = o.id, sw = o.sweater || '#E63946';
    const eyes = o.eyes === 'two' ? '<circle cx="12" cy="-432" r="5" fill="#111"/><circle cx="34" cy="-432" r="5" fill="#111"/>' : '<circle cx="24" cy="-432" r="5" fill="#111"/>';
    const legs = o.sit
      ? `<rect x="-10" y="-125" width="190" height="46" rx="23" fill="${DARK}"/><rect x="140" y="-125" width="44" height="125" rx="20" fill="${DARK}"/>`
      : `<rect x="-40" y="-160" width="36" height="160" rx="14" fill="${DARK}"/><rect x="6" y="-160" width="36" height="160" rx="14" fill="${DARK}"/>`;
    const torso = o.sit ? `<g transform="rotate(8 0 -120)"><rect x="-52" y="-340" width="104" height="230" rx="44" fill="${sw}"/></g>` : `<rect x="-52" y="-370" width="104" height="230" rx="44" fill="${sw}"/>`;
    const head = `<g id="${id}head" transform="translate(${o.sit ? 14 : 0},${o.sit ? 34 : 0})"><circle cx="0" cy="-430" r="54" fill="${SKIN}"/><path d="M-56,-432 A56,56 0 0 1 56,-432 Q30,-476 0,-470 Q-30,-476 -56,-432Z" fill="${o.cap || DARK}"/>${eyes}<path id="${id}flat" d="M14,-404 h24" stroke="${DARK}" stroke-width="5" stroke-linecap="round" fill="none" opacity="${o.smile ? 0 : 1}"/><path id="${id}smile" d="M10,-408 q16,20 32,0" stroke="${DARK}" stroke-width="5" stroke-linecap="round" fill="none" opacity="${o.smile ? 1 : 0}"/></g>`;
    const arm = o.sit
      ? `<g id="${id}arm" transform="translate(20,-300) rotate(-40)"><rect x="-14" y="0" width="28" height="140" rx="14" fill="${sw}"/><circle cx="0" cy="146" r="17" fill="${SKIN}"/></g><rect x="104" y="-258" width="44" height="76" rx="8" fill="#FFF" transform="rotate(-14 126 -220)"/>`
      : `<g id="${id}arm" transform="translate(0,-340)"><rect x="-14" y="0" width="28" height="150" rx="14" fill="${sw}"/><circle cx="0" cy="156" r="17" fill="${SKIN}"/></g>`;
    return `<g id="${id}body">${legs}${torso}${arm}${head}</g>`;
  }

  /* Colour swipe transition: a full-bleed skewed div (class .swipe, see README) crosses the frame;
     scenes are swapped while it covers the screen. */
  function swipe(tl, swipeSel, t, mid, hideSel, showSel) {
    tl.fromTo(swipeSel, { x: -2400 }, { x: 0, duration: 0.2, ease: 'power3.in' }, t);
    tl.set(hideSel, { opacity: 0 }, mid);
    tl.set(showSel, { opacity: 1 }, mid);
    tl.to(swipeSel, { x: 2400, duration: 0.2, ease: 'power3.out' }, mid);
  }

  /* Beat pulses: quick scale settle on a scene container at given times. Do not overlap with another scale tween on the same element. */
  function pulses(tl, items, from) {
    items.forEach(([t, sel]) => tl.fromTo(sel, { scale: from || 1.06, transformOrigin: '50% 50%' }, { scale: 1, duration: 0.22, ease: 'power2.out' }, t));
  }

  /* NOTE for SVG elements that already carry a transform="translate(..)" attribute: GSAP reads it as x/y.
     Use relative values ("+=140") for from-tweens and absolute coordinates for to-tweens. */
  g.MF = { person, swipe, pulses };
})(window);
