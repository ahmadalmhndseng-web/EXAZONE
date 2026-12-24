// Every frame is a pure function of t: renderAt(t) scrubs one paused GSAP timeline, then redraws the canvas.
// Shapes are drawn white in "difference" mode, so overlaps invert; the last step maps black/white to the palette.
const T = await (await fetch('timing.json')).json();
const [W, H] = T.size, { x0, y0, module: M, cols, rows } = T.grid, B = T.beats;
const X1 = x0 + cols * M, Y1 = y0 + rows * M;
const CX = W / 2, CY = 1040, R = 480, BIG = 1120;      // dial centre, dial radius, numeral height
const canvas = document.getElementById('c');
canvas.width = W; canvas.height = H;
const ctx = canvas.getContext('2d', { willReadFrequently: true, alpha: false });
await Promise.all([400, 600, 700].map(w => document.fonts.load(`${w} 100px Archivo`, '0123456789 Ten')));

// ---- glyph metrics: place numerals by their ink, not by the font's line box
const NUM = w => `700 ${w}px Archivo`;
ctx.font = NUM(1000);
const ink = [...'0123456789'].map(d => {
  const m = ctx.measureText(d);
  return { l: -m.actualBoundingBoxLeft, r: m.actualBoundingBoxRight, a: m.actualBoundingBoxAscent, b: m.actualBoundingBoxDescent };
});
const inkW = (d, h) => (ink[d].r - ink[d].l) / (ink[d].a + ink[d].b) * h;

// ---- eases
gsap.registerEase('expoSpring', p => p >= 1 ? 1 : 1 - Math.pow(2, -10 * p) * Math.cos(p * Math.PI * 1.9) * (1 - p * p * p));
gsap.registerEase('handSnap', p => p >= 1 ? 0 : Math.exp(-4.5 * p) * Math.sin(p * Math.PI * 4) * (1 - p));

// ---- state
const g = Array.from({ length: 10 }, () => ({ x: CX, y: CY, h: BIG, on: 0 }));
const s = {
  flip: 0, sweep: 0, snap: 0,
  handTop: R, handTail: 96, handW: 10, hub: 24, hand: 1,
  ring: 1, footer: 1, cam: Math.log(13), camOn: 0, focus: 5, cellX: 0, cellY: 0, cellOn: 0, matrix: 0,
};
const vRules = Array.from({ length: cols + 1 }, () => ({ a: .5, b: .5 }));
const hRules = Array.from({ length: rows + 1 }, () => ({ a: .5, b: .5 }));
const words = T.words.map((_, i) => ({ y: i ? 1 : 0 }));

const tl = gsap.timeline({ paused: true, defaults: { ease: 'expoSpring', duration: .95, immediateRender: false } });
// repeat every "from" property in "to": GSAP does not reapply from-only values after a rewind
const move = (d, at, from, to, dur) => { tl.set(g[d], { on: 1 }, at); tl.fromTo(g[d], from, { ...from, ...to, ...(dur ? { duration: dur } : {}) }, at); };
const leave = (d, at, to) => tl.to(g[d], { ...to, duration: .5, ease: 'expo.out' }, at).set(g[d], { on: 0 }, at + .5);

// Zero: the loop pose. The hand stretches into the first rule and the grid grows out of it.
g[0].on = 1;
tl.to(s, { ring: 0, duration: .7, ease: 'expo.inOut' }, .55);
tl.to(s, { footer: 0, duration: .45, ease: 'expo.in' }, T.footer.out - .45);
tl.to(s, { handTop: CY, handTail: H - CY, handW: 1, hub: 0, duration: .55, ease: 'expo.inOut' }, .6).set(s, { hand: 0 }, 1.15);
vRules.forEach((r, i) => i !== cols / 2 && tl.to(r, { a: 0, b: 1, duration: 1.1, ease: 'expo.out' }, .02 + Math.abs(i - cols / 2) * .1));   // the centre rule is the hand itself
tl.set(vRules[cols / 2], { a: 0, b: 1 }, 1.14);
hRules.forEach((r, i) => tl.to(r, { a: 0, b: 1, duration: 1.1, ease: 'expo.out' }, .3 + i * .07));

// One + Zero
const tall = Y1 - 240;
tl.to(g[0], { x: 60 + 160 * 4 + 60, duration: .95 }, B.one);
move(1, B.one, { x: x0 + inkW(1, tall) / 2, y: -900, h: tall }, { y: 240 + tall / 2 });
leave(0, B.two, { x: W + 700 });

// Two locks into One
move(2, B.two, { x: W + 600, y: Y1 - BIG / 2, h: BIG }, { x: X1 - inkW(2, BIG) / 2 });
leave(1, B.three, { y: -1100 });

// Three: the ground flips to chalk, spreading from the centre rule
tl.to(s, { flip: 1, duration: .6, ease: 'expo.inOut' }, T.groundFlip - .2);
move(3, B.three, { x: x0 + inkW(3, BIG) / 2, y: H + 700, h: BIG }, { y: 240 + BIG / 2 });
leave(2, B.four, { x: W + 700 });

// Four drives through Three
move(4, B.four, { x: -700, y: Y1 - 1280 / 2, h: 1280 }, { x: X1 - inkW(4, 1280) / 2 });
leave(3, B.five - .06, { y: -700 }); leave(4, B.five - .06, { y: H + 800 });

// Five..Eight: one keypad of numerals, seen through a camera
const cell = d => d === 0 ? [1, 3] : [(d - 1) % 3, Math.floor((d - 1) / 3)];
const cellPos = d => { const [c, r] = cell(d); return [x0 + 160 + c * 320, 440 + r * 400]; };
const cut = B.five - .1;
[...vRules, ...hRules].forEach((r, i) => tl.to(r, { a: 1, duration: .4, ease: 'expo.inOut' }, cut - .2 + (i % 7) * .015));
tl.set(s, { camOn: 1, focus: 5 }, cut);
tl.fromTo(s, { cam: Math.log(40) }, { cam: Math.log(9), duration: 1.0, ease: 'expo.out' }, cut);
tl.to(s, { cam: 0, duration: .8, ease: 'expo.inOut' }, B.six - .42);
tl.set(s, { cellX: cellPos(5)[0], cellY: cellPos(5)[1] }, cut);
tl.fromTo(s, { cellOn: 0 }, { cellOn: 1, duration: .5, ease: 'expo.out' }, B.six - .02);
tl.to(s, { cellX: cellPos(6)[0], duration: .6 }, B.six + .1);
tl.to(s, { cellX: cellPos(7)[0], cellY: cellPos(7)[1], duration: .6 }, B.seven);
tl.to(s, { cellOn: 0, duration: .3, ease: 'expo.in' }, B.eight - .5);
tl.set(s, { focus: 8 }, B.eight - .45);
tl.to(s, { cam: Math.log(BIG / 240), duration: .7, ease: 'expo.inOut' }, B.eight - .4);
tl.set(s, { camOn: 0 }, B.eight + .3).set(g[8], { on: 1 }, B.eight + .3);

// The rule comes back as the hand and wipes the ground from chalk to obsidian
const hd = T.hand;
tl.set(s, { hand: 1, handTop: 0, handTail: 0, handW: 1, hub: 0 }, hd.form);
tl.to(s, { handTop: R, handTail: 96, handW: 10, hub: 24, duration: .5, ease: 'expo.out' }, hd.form);
tl.to(s, { ring: 1, duration: 1.0, ease: 'expo.out' }, hd.form + .2);
tl.to(s, { sweep: 1, duration: hd.sweepEnd - hd.sweepStart, ease: 'power2.inOut' }, hd.sweepStart);
tl.fromTo(s, { snap: 0 }, { snap: 1, duration: hd.settled - hd.sweepEnd, ease: 'handSnap' }, hd.sweepEnd - .02);

// Eight, Nine, Zero roll like a counter
leave(8, B.nine, { y: CY - 1700 });
move(9, B.nine, { x: CX, y: CY + 1700, h: BIG }, { y: CY }, .55);
leave(9, T.rollToZero, { y: CY - 1700 });
tl.to(g[9], { y: CY - 1700, duration: .4, ease: 'expo.out' }, T.rollToZero);
move(0, T.rollToZero, { x: CX, y: CY + 1700, h: BIG }, { y: CY }, .43);
tl.to(s, { footer: 1, duration: .3, ease: 'expo.out' }, T.footer.in);

// Header words roll inside a mask
words.forEach((w, i) => {
  if (i) tl.fromTo(w, { y: 1 }, { y: 0, duration: .4, ease: 'expo.out' }, i);
  tl.to(w, { y: -1, duration: .4, ease: 'expo.out' }, i === 9 ? T.rollToZero : i + 1);
});
const zeroAgain = { y: 1 };
tl.to(zeroAgain, { y: 0, duration: .4, ease: 'expo.out' }, T.rollToZero);
tl.set({}, {}, T.duration);
if (!new URLSearchParams(location.search).has('cold')) {   // ?cold skips this, for the check
  // GSAP records each tween's start values the first time it plays. Play once in order now,
  // otherwise a page that jumps straight to t can differ from one that arrived there another way.
  for (let f = 0; f <= T.duration * T.fps; f++) tl.time(f / T.fps, true);
  tl.time(0, true);
}

// ---- drawing
const rect = (x, y, w, h) => ctx.fillRect(x, y, w, h);
const digit = (d, x, y, h) => {
  const k = ink[d], size = 1000 * h / (k.a + k.b), u = size / 1000, hw = (k.r - k.l) * u / 2;
  if (h < 1 || x + hw < 0 || x - hw > W || y + h / 2 < 0 || y - h / 2 > H) return;
  // draw at a fixed font size and scale, so huge zooms stay smooth and exact
  ctx.save(); ctx.translate(x, y); ctx.scale(u, u); ctx.font = NUM(1000);
  ctx.fillText(d, -(k.l + k.r) / 2, (k.a - k.b) / 2); ctx.restore();
};
const masked = (x, y, w, h, fn) => { ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip(); fn(); ctx.restore(); };

export function renderAt(t) {
  t = ((t % T.duration) + T.duration) % T.duration;
  tl.time(t, true);
  ctx.reset();
  ctx.fillStyle = '#000'; rect(0, 0, W, H);
  ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff';

  // ground
  if (s.flip > 0) { const w = Math.round(CX * s.flip); rect(CX - w, 0, w * 2, H); }
  if (s.sweep > 0) {
    if (s.sweep >= 1) rect(0, 0, W, H);
    else { ctx.beginPath(); ctx.moveTo(CX, CY); ctx.arc(CX, CY, 2400, -Math.PI / 2, -Math.PI / 2 + s.sweep * Math.PI * 2); ctx.closePath();
      // the wiped ground leads the hand by a small gap, so the hand always has contrast on both sides
      const a = s.sweep * Math.PI * 2, c = Math.cos(a), n = Math.sin(a), e = (s.handW / 2 + 14) * Math.min(1, s.sweep / .01), L = 2400;
      [[0, -L], [e, -L], [e, 0], [0, 0]].forEach(([x, y], i) => ctx[i ? 'lineTo' : 'moveTo'](CX + x * c - y * n, CY + x * n + y * c));
      ctx.closePath(); ctx.fill('nonzero'); }
  }

  // 1px rules
  vRules.forEach((r, i) => r.b > r.a && rect(Math.min(x0 + i * M, X1 - 1), y0 + (Y1 - y0) * r.a, 1, (Y1 - y0) * (r.b - r.a)));
  hRules.forEach((r, i) => r.b > r.a && rect(x0 + (X1 - x0) * r.a, Math.min(y0 + i * M, Y1 - 1), (X1 - x0) * (r.b - r.a), 1));

  // numerals
  masked(0, 239, W, H, () => g.forEach((q, d) => q.on && digit(d, q.x, q.y, q.h)));   // header band stays clear
  if (s.camOn) {
    const z = Math.exp(s.cam), [fx, fy] = cellPos(s.focus), zMax = s.focus === 5 ? 9 : BIG / 240;
    // the focal numeral lands on the dial centre as the zoom reaches zMax
    const k = Math.min(1, Math.max(0, (1 / z - 1 / zMax) / (1 - 1 / zMax)));
    const px = fx + (CX - fx) * k, py = fy + (CY - fy) * k;
    const sx = x => CX + (x - px) * z, sy = y => CY + (y - py) * z;
    ctx.save();
    if (z < 5) { ctx.beginPath(); ctx.rect(0, 239, W, H); ctx.clip(); }   // keep the header band clear
    for (let i = 0; i <= 3; i++) rect(Math.min(Math.round(sx(x0 + i * 320)), i === 3 && z < 1.001 ? X1 - 1 : 1e9), sy(240), 1, 1600 * z);
    for (let i = 0; i <= 4; i++) rect(sx(x0), Math.min(Math.round(sy(240 + i * 400)), i === 4 && z < 1.001 ? Y1 - 1 : 1e9), 960 * z, 1);
    if (s.cellOn > 0) { const h = 400 * s.cellOn * z; rect(sx(s.cellX - 160), sy(s.cellY + 200) - h, 320 * z, h); }
    for (let d = 0; d < 10; d++) { const [x, y] = cellPos(d); digit(d, sx(x), sy(y), 240 * z); }
    ctx.restore();
  }

  // dial: 60 ticks turning slowly through the loop seam, then the hand
  if (s.ring > 0) {
    const w = t > T.duration / 2 ? t - T.duration : t;
    for (let i = 0; i < 60; i++) {
      const major = i % 6 === 0, len = (major ? 56 : 26) * s.ring;
      ctx.save(); ctx.translate(CX, CY); ctx.rotate(i * Math.PI / 30 + w * Math.PI / 60);
      rect(major ? -3 : -1, -R, major ? 6 : 2, len); ctx.restore();
    }
  }
  if (s.hand) {
    ctx.save(); ctx.translate(CX, CY); ctx.rotate(s.sweep * Math.PI * 2 + s.snap * .16);
    const w = s.handW; ctx.beginPath(); ctx.rect(w <= 1.01 ? 0 : -w / 2, -s.handTop, w, s.handTop + s.handTail);
    if (s.hub > .5) { ctx.moveTo(s.hub, 0); ctx.arc(0, 0, s.hub, 0, Math.PI * 2); }
    ctx.fill('nonzero'); ctx.restore();
  }

  // labels
  ctx.textBaseline = 'alphabetic'; ctx.font = '600 64px Archivo'; ctx.letterSpacing = '-1px';
  masked(x0, 112, 480, 100, () => {
    words.forEach((w, i) => Math.abs(w.y) < 1 && ctx.fillText(T.words[i], x0 + 16, 186 + w.y * 100));
    if (zeroAgain.y < 1) ctx.fillText(T.words[0], x0 + 16, 186 + zeroAgain.y * 100);
  });
  const read = (Math.floor(t * 100 + 1e-6) / 100).toFixed(2);
  [...read].reverse().reduce((x, c) => { const w = c === '.' ? 19 : 38; ctx.textAlign = 'center'; ctx.fillText(c, x - w / 2, 186); return x - w; }, X1 - 16);
  ctx.textAlign = 'left';
  if (s.footer > 0) masked(x0, 1660, 960, 180, () => {
    ctx.font = '600 72px Archivo';
    T.footer.text.forEach((l, i) => ctx.fillText(l, x0 + 16, 1734 + i * 78 + (1 - s.footer) * 190));
  });

  // black/white -> obsidian/chalk
  const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), o = hex(T.palette.obsidian), c = hex(T.palette.chalk);
  ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgb(${c.map((v, i) => v - o[i])})`; rect(0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = `rgb(${o})`; rect(0, 0, W, H);
}

window.renderAt = renderAt;
window.TIMING = T;
const q = new URLSearchParams(location.search);
if (q.has('t')) renderAt(+q.get('t'));
else if (!q.has('capture')) { const start = performance.now(); (function loop(n) { renderAt((n - start) / 1000); requestAnimationFrame(loop); })(start); }
window.READY = true;
