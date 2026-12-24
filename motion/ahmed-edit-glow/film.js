// renderAt(t) is a pure function of t: sub-frames are averaged for motion blur, then one bloom and grain pass is added.
const T = await (await fetch('timing.json')).json();
const [W, H] = T.size, P = T.palette, C = T.copy, SP = T.spark, U = T.ui, E = T.end;
const out = document.getElementById('c'); out.width = W; out.height = H;
const octx = out.getContext('2d', { alpha: false, willReadFrequently: true });
const layer = (w, h, alpha = false) => { const c = new OffscreenCanvas(w, h); return [c, c.getContext('2d', { alpha, willReadFrequently: true })]; };
const [buf, x] = layer(W, H);
await Promise.all([500, 700, 800, 900].flatMap(w => ['فيديوك', 'ahmed'].map(s => document.fonts.load(`${w} 100px Alx`, s))));
const COUNT = { a: 42, b: 30 }, clip = { raw: {}, graded: {} };
await Promise.all(Object.keys(clip).flatMap(g => Object.keys(COUNT).map(async s => {
  clip[g][s] = await Promise.all(Array.from({ length: COUNT[s] }, async (_, i) => { const r = await fetch(`footage/${g}/${s}${String(i).padStart(3, '0')}.jpg`); return r.ok ? createImageBitmap(await r.blob()) : null; }));
  let last = clip[g][s].find(Boolean); clip[g][s] = clip[g][s].map(v => last = v || last);
})));

// ---- maths
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, p) => a + (b - a) * p, prog = (t, a, d) => clamp((t - a) / d);
const outExpo = p => p >= 1 ? 1 : 1 - 2 ** (-10 * p), inOut = p => p < .5 ? 4 * p ** 3 : 1 - 4 * (1 - p) ** 3, inQ = p => p ** 4, outC = p => 1 - (1 - p) ** 3;
const spring = p => p <= 0 ? 0 : p >= 1 ? 1 : 1 - 2 ** (-9 * p) * Math.cos(p * Math.PI * 2.6) * (1 - p ** 3), TAU = Math.PI * 2;
const rgba = (h, a) => `rgba(${[1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16))},${a})`;

// ---- drawing
const at = (px, py, s, r, fn, sy = s) => { x.save(); x.translate(px, py); x.rotate(r); x.scale(s, sy); fn(); x.restore(); };
const alpha = (a, fn) => { if (a <= .003) return; x.save(); x.globalAlpha *= clamp(a); fn(); x.restore(); };
const blur = (b, fn) => { x.save(); if (b > .6) x.filter = `blur(${b.toFixed(1)}px)`; fn(); x.restore(); };
const rr = (a, b, w, h, r) => { x.beginPath(); x.roundRect(a, b, w, h, r); };
const halo = (px, py, r, color, a) => { if (a <= 0) return; const g = x.createRadialGradient(px, py, 0, px, py, r); [[0, 1], [.25, .62], [.5, .28], [.75, .08], [1, 0]].forEach(([s, k]) => g.addColorStop(s, rgba(color, a * k))); x.save(); x.globalCompositeOperation = 'lighter'; x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); x.restore(); };
const font = (size, w = 800, dir = 'rtl', align = 'center') => { x.font = `${w} ${size}px Alx`; x.direction = dir; x.textAlign = align; x.textBaseline = 'alphabetic'; };
const text = (s, px, py, size, color, w = 800, align = 'center') => { font(size, w, 'rtl', align); x.fillStyle = color; x.fillText(s, px, py); };
const width = (s, size, w = 800) => { font(size, w); return x.measureText(s).width; };
function shot(grade, s, f, bx, by, bw, bh, { zoom = 1, dx = 0, dy = 0, rot = 0 } = {}) {
  const n = COUNT[s], g = ((Math.floor(f) % (2 * n - 2)) + 2 * n - 2) % (2 * n - 2), im = clip[grade][s][g < n ? g : 2 * n - 2 - g], k = Math.max(bw / im.width, bh / im.height) * zoom;
  x.save(); x.beginPath(); x.rect(bx, by, bw, bh); x.clip(); x.translate(bx + bw / 2 + dx, by + bh / 2 + dy); x.rotate(rot); x.imageSmoothingQuality = 'high'; x.drawImage(im, -im.width * k / 2, -im.height * k / 2, im.width * k, im.height * k); x.restore();
}
const shake = t => ({ dx: 9 * Math.sin(t * 9.1) + 5 * Math.sin(t * 21.7 + 1), dy: 8 * Math.sin(t * 11.3 + 2), rot: -.03 + .012 * Math.sin(t * 7.3) });

// ---- the mark: a play triangle sliced by the falling line (radius ~100)
const SLANT = -.15, GAP = 11;
const cutTop = [8.9, -59.5], cutBot = [-10.6, 71], LEFT = [[-66, -104], [cutTop[0] - GAP - 1, cutTop[1] - 6], [cutBot[0] - GAP + 1, cutBot[1] - 2], [-66, 104]], RIGHT = [[cutTop[0] + GAP, cutTop[1] - 2], [116, 0], [cutBot[0] + GAP, cutBot[1] - 8]];
const poly = (pts, close = true) => { x.beginPath(); pts.forEach((p, i) => x[i ? 'lineTo' : 'moveTo'](...p)); if (close) x.closePath(); };
const perim = pts => pts.reduce((s, p, i) => { const q = pts[(i + 1) % pts.length]; return s + Math.hypot(q[0] - p[0], q[1] - p[1]); }, 0);
function mark(px, py, s, { draw = 1, fill = 1, color = P.ember, sy = s, split = 0, rot = 0 } = {}) {
  at(px, py, s, rot, () => { x.lineJoin = x.lineCap = 'round';
    [[LEFT, -1], [RIGHT, 1]].forEach(([pts, d]) => { x.save(); x.translate(d * split, d * -split * .6 - (d > 0 ? 7 : 0) + (d < 0 ? 3 : 0));
      if (fill > 0) alpha(fill, () => { poly(pts); x.fillStyle = x.strokeStyle = color; x.lineWidth = 12; x.fill(); x.stroke(); });
      if (draw > 0 && fill < 1) { const L = perim(pts); poly(pts); x.setLineDash([L * draw, L]); x.strokeStyle = P.hot; x.lineWidth = 6; x.stroke(); }
      x.restore(); }); }, sy);
}
const lerpColor = (a, b, p) => '#' + [1, 3, 5].map(i => Math.round(mix(parseInt(a.slice(i, i + 2), 16), parseInt(b.slice(i, i + 2), 16), p)).toString(16).padStart(2, '0')).join('');

// ---- 1. spark -> mark -> logo
const MX = W / 2, MY = 860;
function spark(t) {
  const fall = prog(t, -.1, SP.land + .1), y = t < SP.land ? mix(80, MY + 40, inOut(fall) * .35 + fall * .65) : MY + 40 * Math.exp(-(t - SP.land) * 7) * Math.cos((t - SP.land) * 16);
  const drawP = outC(prog(t, SP.draw, .42)), fillP = inOut(prog(t, SP.fill, .16)), len = t < SP.land ? 430 : mix(430, 300, outExpo(prog(t, SP.land, .2)));
  const ready = prog(t, SP.fill, .2), w = prog(t, SP.whip, SP.logo - SP.whip), wind = Math.sin(clamp(w / .35) * Math.PI) * .06;
  halo(MX, mix(y, MY, drawP), 620 + 260 * ready, P.ember, .22 + .2 * ready + .14 * drawP);
  const hk = 1 - inQ(prog(t, SP.whip - .12, .2));   // hook line, readable from the first frame
  alpha(hk, () => at(W / 2, 1330 + 60 * (1 - hk), 1 + .05 * (1 - outExpo(prog(t, -.1, .6))), 0, () => blur(18 * (1 - hk), () => text(C.hook, 0, 0, 104, P.white, 900))));
  if (w > 0) {   // squash flat, stretch sideways, fly up
    const k = inQ(clamp((w - .2) / .8)); at(MX, MY - 330 * k, 1, 0, () => mark(0, 0, 1.5 * (1 + 2.6 * k + wind), { sy: 1.5 * (1 - .9 * k - wind), color: P.hot }), 1); return;
  }
  if (fillP < 1) at(MX, y, 1, -SLANT * 1.0, () => { x.globalAlpha *= 1 - fillP; const g = x.createLinearGradient(0, -len / 2, 0, len / 2); g.addColorStop(0, rgba(P.ember, t < SP.land ? 0 : .9)); g.addColorStop(.6, P.hot); g.addColorStop(1, P.white); x.fillStyle = g; rr(-5, -len / 2, 10, len, 5); x.fill(); });
  mark(MX, MY, 1.5, { draw: drawP, fill: fillP, color: P.hot, split: 4 * Math.exp(-(t - SP.fill) * 6) * (t > SP.fill) * Math.sin((t - SP.fill) * 40) });
  if (t > SP.fill) { const p = prog(t, SP.fill, .5); x.strokeStyle = rgba(P.ember, .7 * (1 - p)); x.lineWidth = 8 * (1 - p); x.beginPath(); x.arc(MX, MY, 160 + 420 * outExpo(p), 0, TAU); x.stroke(); }
}
function logo(px, py, s, sx = s) { at(px, py, sx, 0, () => { font(122, 800, 'ltr', 'left'); const w = x.measureText(C.name).width, full = w + 150; mark(-full / 2 + 56, -4, .52); font(122, 800, 'ltr', 'left'); x.fillStyle = P.white; x.fillText(C.name, -full / 2 + 150, 40); }, s); }

// ---- 2. the request box, in world space under a camera
const BX = 70, BY = 790, BW = 940, BH = 350, SEND = [150, 1050], TS = 55, TX = 955, TY = 880;
const typed = t => { const n = Math.round(clamp((t - U.type) / (U.typeEnd - U.type)) * C.prompt.length); return C.prompt.slice(0, n); };
const caretX = t => TX - width(typed(t), TS, 500);
const icon = [
  () => { x.beginPath(); x.arc(-9, 9, 6, 0, TAU); x.moveTo(15, 9); x.arc(9, 9, 6, 0, TAU); x.moveTo(-5, 4); x.lineTo(9, -15); x.moveTo(5, 4); x.lineTo(-9, -15); x.stroke(); },
  () => { x.beginPath(); x.arc(0, 0, 14, 0, TAU); x.stroke(); x.beginPath(); x.arc(0, 0, 14, -Math.PI / 2, Math.PI / 2); x.fill(); },
  () => { [6, 14, 9, 16, 5].forEach((h, i) => { x.beginPath(); x.moveTo(-14 + i * 7, -h); x.lineTo(-14 + i * 7, h); x.stroke(); }); },
  () => { x.beginPath(); x.moveTo(-13, -8); x.lineTo(-13, -13); x.lineTo(13, -13); x.lineTo(13, -8); x.moveTo(0, -13); x.lineTo(0, 14); x.stroke(); },
  () => { x.beginPath(); x.moveTo(0, -16); x.lineTo(16, 0); x.lineTo(0, 16); x.lineTo(-16, 0); x.closePath(); x.stroke(); x.beginPath(); x.arc(0, 0, 4, 0, TAU); x.fill(); },
];
function camera(t) {
  const push = inOut(prog(t, 3.35, .75)), back = inOut(prog(t, U.out, .5)), z = mix(mix(1, 1.72, push), .82, back);
  const lag = t - .1, follow = clamp(mix(620, caretX(lag) + 40, prog(t, 3.6, .5)), 330, 700), aim = mix(follow, 360, inOut(prog(t, U.typeEnd - .15, .5)));
  return { z, cx: mix(mix(W / 2, aim, push), W / 2, back), cy: mix(mix(H / 2, 965, push), 1500, back) };
}
function ui(t) {
  const c = camera(t), gone = prog(t, U.out + .12, .36);
  x.save(); x.translate(W / 2, H / 2); x.scale(c.z, c.z); x.translate(-c.cx, -c.cy); x.globalAlpha = 1 - gone;
  // logo lands stretched, then rises to make room
  const land = outExpo(prog(t, SP.logo, .4)), rise = inOut(prog(t, U.box - .1, .5)), ly = mix(860, 640, rise);
  halo(W / 2, ly + 180 * rise, 900 + 120 * rise, P.ember, (.36 + .3 * (1 - land)) * (1 - gone));
  logo(W / 2, ly - 60 * (1 - land), 1 - .45 * (1 - land), 1 + .9 * (1 - land));
  // box
  const b = spring(prog(t, U.box, .6)); if (t >= U.box) {
    const bw = BW * mix(.62, 1, b), y = BY + 620 * (1 - outExpo(prog(t, U.box, .5)));
    x.save(); x.shadowColor = rgba(P.ember, .75); x.shadowBlur = 46 * c.z; x.fillStyle = P.box; rr(W / 2 - bw / 2, y, bw, BH, 52); x.fill(); x.restore();
    x.strokeStyle = rgba(P.ember, .55); x.lineWidth = 3; rr(W / 2 - bw / 2, y, bw, BH, 52); x.stroke();
  }
  const fly = (a, fx, fy, fn, d = .5) => { if (t < a) return; const p = outExpo(prog(t, a, d)); x.save(); x.translate(fx * (1 - p), fy * (1 - p)); x.globalAlpha *= clamp(p * 1.6); fn(); x.restore(); };
  // placeholder, typed text, caret
  if (t < U.type) fly(U.placeholder, 520, -90, () => text(C.placeholder, TX, TY, TS, P.grey, 500, 'right'));
  else text(typed(t), TX, TY, TS, P.white, 500, 'right');
  if (t > U.placeholder + .3) { const typing = t > U.type && t < U.typeEnd; if (typing || Math.floor(t * 3) % 2) { x.fillStyle = P.ember; rr((t < U.type ? TX + 8 : caretX(t) - 14), TY - 48, 6, 64, 3); x.fill(); } }
  // plus, attached file, send
  fly(U.plus, 420, 160, () => { x.strokeStyle = P.grey; x.lineWidth = 6; x.lineCap = 'round'; x.beginPath(); x.moveTo(928, 1028); x.lineTo(928, 1072); x.moveTo(906, 1050); x.lineTo(950, 1050); x.stroke(); });
  if (t >= U.file) { const p = spring(prog(t, U.file, .5)); at(640, 1050 - 500 * (1 - outExpo(prog(t, U.file - .02, .3))), .7 + .3 * p, .25 * (1 - p), () => {
    x.fillStyle = '#3b3431'; rr(-235, -50, 470, 100, 26); x.fill(); x.save(); rr(149, -40, 76, 80, 16); x.clip(); shot('raw', 'a', 8 + t * 9, 149, -40, 76, 80, { zoom: 1.5, dy: -8 }); x.restore(); font(40, 500, 'ltr', 'right'); x.fillStyle = P.white; x.fillText(C.file, 128, 14); }); }
  fly(U.send, -460, 240, () => { const press = Math.exp(-(((t - U.click) / .07) ** 2)), ring = prog(t, U.click, .45);
    at(SEND[0], SEND[1], 1 - .16 * press, 0, () => { x.fillStyle = t > U.file ? P.ember : '#4b423d'; rr(-48, -48, 96, 96, 28); x.fill(); x.strokeStyle = P.white; x.lineWidth = 8; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(0, 20); x.lineTo(0, -20); x.moveTo(-17, -4); x.lineTo(0, -21); x.lineTo(17, -4); x.stroke(); });
    if (ring > 0 && ring < 1) { halo(SEND[0], SEND[1], 330, P.ember, .7 * (1 - ring)); x.strokeStyle = rgba(P.hot, 1 - ring); x.lineWidth = 7 * (1 - ring); const g = 48 + 100 * outExpo(ring); rr(SEND[0] - g, SEND[1] - g, 2 * g, 2 * g, 28 + 40 * ring); x.stroke(); } });
  // chips fly in one after another, right to left
  const ws = C.chips.map(s => width(s, 37, 500) + 80), total = ws.reduce((a, b) => a + b) + 12 * 4; let px = W / 2 + total / 2;
  C.chips.forEach((s, i) => { const w = ws[i], cx = px - w / 2; px -= w + 12; fly(U.chips + i * U.chipStep, -260 + i * 90, 420, () => { x.fillStyle = '#161210'; rr(cx - w / 2, 1190, w, 84, 24); x.fill(); x.strokeStyle = rgba(P.ember, .55); x.lineWidth = 2.5; x.stroke();
    text(s, cx - 19, 1245, 37, P.white, 500); x.save(); x.translate(cx + w / 2 - 34, 1233); x.strokeStyle = x.fillStyle = P.ember; x.lineWidth = 4; x.lineCap = x.lineJoin = 'round'; icon[i](); x.restore(); }); });
  // cursor
  if (t >= U.cursor) { const p = outExpo(prog(t, U.cursor, .42)), press = Math.exp(-(((t - U.click) / .07) ** 2)); at(mix(520, SEND[0] + 14, p), mix(1560, SEND[1] + 12, p), 1.15 - .14 * press, 0, pointer); }
  x.restore();
}
function pointer() { x.save(); x.shadowColor = 'rgba(0,0,0,.6)'; x.shadowBlur = 22; x.fillStyle = P.white; x.beginPath(); x.moveTo(0, 0); x.lineTo(62, 26); x.lineTo(33, 36); x.lineTo(21, 66); x.closePath(); x.fill(); x.restore(); }

// ---- 3. the answer: each line of the list is applied to the preview as it is ticked
const CARD = [240, 190, 600, 800];
function work(t) {
  const S = T.steps, i = S.reduce((n, k, j) => t >= k ? j : n, -1), enter = outExpo(prog(t, U.out + .1, .5)), ex = inOut(prog(t, T.expand[0], T.expand[1] - T.expand[0]));
  const y0 = 900 * (1 - enter), [ax, ay, aw, ah] = CARD, bx = mix(ax, 0, ex), by = mix(ay, 0, ex) + y0, bw = mix(aw, W, ex), bh = mix(ah, H, ex), r = 48 * (1 - ex), age = i < 0 ? 0 : t - S[i], kick = i < 0 ? 0 : Math.exp(-age * 9);
  halo(W / 2, by + bh / 2, 980, P.ember, .3 * enter + .16 * kick);
  x.save(); x.translate(bx + bw / 2, by + bh / 2); x.scale(1 + .025 * kick, 1 + .025 * kick); x.translate(-bx - bw / 2, -by - bh / 2);
  x.save(); x.shadowColor = rgba(P.ember, .85); x.shadowBlur = 60; x.fillStyle = '#000'; rr(bx, by, bw, bh, r); x.fill(); x.restore();
  x.save(); rr(bx, by, bw, bh, r); x.clip();
  const k = Math.floor(age / .1), s = i === 0 && age < .4 ? 'ab'[k % 2] : i < 0 ? 'a' : 'b', f = i === 0 && age < .4 ? k * 9 : s === 'a' ? 4 + t * 14 : (t - S[0]) * 11, o = { zoom: 1.06 + .1 * kick * (i === 0), dy: 20 }, q = shake(t);
  if (i < 1) shot('raw', s, f, bx, by, bw, bh, { ...o, dx: q.dx, dy: o.dy + q.dy, rot: q.rot, zoom: o.zoom + .1 });
  else { const p = i === 1 ? inOut(prog(age, .02, .34)) : 1, lx = bx + bw * (1 - p); if (p < 1) shot('raw', s, f, bx, by, bw, bh, { ...o, zoom: o.zoom + .1 }); x.save(); x.beginPath(); x.rect(lx, by, bw, bh); x.clip(); shot('graded', s, f, bx, by, bw, bh, o); x.restore(); if (p < 1) { x.fillStyle = P.white; x.fillRect(lx - 4, by, 8, bh); halo(lx, by + bh / 2, 420, P.ember, .7); } }
  alpha(1 - ex * 1.6, () => {
    if (i >= 2) { const g = outExpo(prog(t, S[2], .4)); for (let n = 0; n < 24; n++) { const v = Math.abs(Math.sin(n * 1.7 + t * 9) * .6 + Math.sin(n * .6 - t * 13) * .4), hh = 8 + 92 * v * g; x.fillStyle = P.white; rr(bx + 34 + n * 22.4, by + bh - 80 - hh / 2, 11, hh, 6); x.fill(); } }
    if (i >= 3) { const g = spring(prog(t, S[3], .4)); at(bx + bw / 2, by + bh - 220, .5 + .5 * g, -.03, () => { const w = width(C.caption, 74, 900) + 64; x.fillStyle = P.ember; rr(-w / 2, -66, w, 132, 32); x.fill(); text(C.caption, 0, 24, 74, P.white, 900); }); }
  });
  x.restore();
  x.strokeStyle = rgba(P.ember, .8 * (1 - ex)); x.lineWidth = 4; rr(bx, by, bw, bh, r); x.stroke(); x.restore();
  if (i >= 4) { const g = outExpo(prog(t, S[4], .45)), a = 1 - ex; alpha(a, () => { for (let n = 0; n < 3; n++) { x.strokeStyle = [P.hot, P.ember, P.white][n]; x.lineWidth = 9; x.lineCap = 'round'; const L = 2 * (bw + bh); rr(bx - 26 - n * 20, by - 26 - n * 20, bw + 52 + n * 40, bh + 52 + n * 40, 70 + n * 16); x.setLineDash([L * .13 * g, L]); x.lineDashOffset = -((t - S[4]) * 1500 + n * L * .33) % L; x.stroke(); x.setLineDash([]); } }); }
  // list
  alpha(1 - prog(t, T.expand[0] - .05, .22), () => C.steps.forEach((s, n) => { if (t < S[n]) return; const p = outExpo(prog(t, S[n], .4)), y = 1150 + n * 108, w = width(s, 66, 700);
    halo(915, y - 22, 150, P.ember, .5 * Math.exp(-(t - S[n]) * 5)); x.strokeStyle = P.ember; x.fillStyle = rgba(P.ember, .2); x.lineWidth = 5; x.beginPath(); x.arc(915, y - 22, 34 * p, 0, TAU); x.fill(); x.stroke();
    const q = prog(t, S[n] + .08, .16); if (q > 0) { x.strokeStyle = P.white; x.lineWidth = 8; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(900, y - 22); x.lineTo(900 + 11 * clamp(q * 2), y - 22 + 11 * clamp(q * 2)); if (q > .5) x.lineTo(mix(911, 932, q * 2 - 1), mix(y - 11, y - 36, q * 2 - 1)); x.stroke(); }
    x.save(); x.beginPath(); x.rect(850 - (w + 30) * p, y - 90, (w + 30) * p + 6, 140); x.clip(); blur(14 * (1 - p), () => text(s, 848 + 60 * (1 - p), y, 66, n === i ? P.white : '#d9cdc3', 700, 'right')); x.restore(); }));
}

// ---- 4. the finished reel, full screen, cut on the beat
function reel(t) {
  const K = T.words, i = K.reduce((n, k, j) => t >= k ? j : n, 0), u = t - K[i], out = inQ(prog(t, T.collapse - .15, .15)), p = outExpo(prog(u, 0, .35));
  x.save(); if (out > 0) { x.translate(W / 2, MY); x.scale(1 - .25 * out, 1 - .994 * out); x.translate(-W / 2, -MY); }
  shot('graded', 'baba'[i], [30, 3, 14, 26][i] * .8 + u * 22, 0, 0, W, H, { zoom: [1.06, 1.12, 1.3, 1.08][i] + .22 * (1 - p) + u * .06, dy: 150, dx: [0, 0, -60, 0][i] + 260 * (1 - p) * (i % 2 ? 1 : -1), rot: .05 * (1 - p) * (i % 2 ? 1 : -1) });
  const g = x.createLinearGradient(0, 0, 0, 900); g.addColorStop(0, 'rgba(8,3,1,.86)'); g.addColorStop(1, 'rgba(8,3,1,0)'); x.fillStyle = g; x.fillRect(0, 0, W, 900);
  halo(W * (i % 2 ? .9 : .1), 380 + 1200 * u, 900, P.ember, .55 * (1 - prog(u, 0, .4)));
  const size = Math.min(330, 330 * 900 / width(C.words[i], 330, 900)); at(W / 2, 470, 1 + .55 * (1 - p), 0, () => blur(16 * (1 - p), () => text(C.words[i], 0, size * .2, size, P.white, 900)));
  x.restore(); if (out > 0) { halo(W / 2, MY, 700, P.ember, out); alpha(inQ(out), () => { x.fillStyle = P.white; rr(W / 2 - 420, MY - 5, 840, 10, 5); x.fill(); }); }
}

// ---- 5. logo and call to action
function end(t) {
  const m = prog(t, T.collapse, E.mark - T.collapse), pop = spring(prog(t, E.mark - .06, .55)), up = inOut(prog(t, E.letters - .18, .42)), my = mix(MY, 560, up);
  halo(W / 2, my + 240 * up, 950, P.ember, .34 + .4 * Math.exp(-Math.max(0, t - E.mark) * 5) * (t > E.mark - .06) + .03 * Math.sin(t * 3));
  if (t < E.mark - .06) { const w = 840 * (1 - outC(m)) + 14, h = 10 + 290 * inQ(m); at(W / 2, MY, 1, -SLANT * m, () => { x.fillStyle = P.white; rr(-w / 2, -h / 2, w, h, 5); x.fill(); }); return; }
  const breathe = 1 + .012 * Math.sin((t - E.mark) * 3.2); mark(W / 2 - 24 * up, my, mix(.5, mix(2.3, 1.75, up), pop) * breathe, { color: lerpColor(P.white, P.ember, prog(t, E.mark, .35)), split: 26 * (1 - spring(prog(t, E.mark - .06, .6))) });
  // letters resolve out of a blur, one by one
  font(166, 800, 'ltr', 'left'); const total = x.measureText(C.name).width, size = 166 * Math.min(1, 950 / total), left = W / 2 - total * size / 166 / 2;
  [...C.name].forEach((ch, n) => { const p = outExpo(prog(t, E.letters + n * E.letterStep, .45)); if (p <= 0 || ch === ' ') return; font(size, 800, 'ltr', 'left'); const off = x.measureText(C.name.slice(0, n + 1)).width - x.measureText(ch).width;
    alpha(p, () => blur(22 * (1 - p), () => { font(size, 800, 'ltr', 'left'); x.fillStyle = P.white; x.fillText(ch, left + off - 90 * (1 - p), 920); })); });
  [[C.s1, E.s1, 1050, P.white], [C.s2, E.s2, 1172, P.hot]].forEach(([s, a, y, col]) => { const p = outExpo(prog(t, a, .45)); alpha(p, () => blur(16 * (1 - p), () => text(s, W / 2, y + 50 * (1 - p), 78, col, 700))); });
  if (t < E.cta) return; const p = spring(prog(t, E.cta, .55)), press = Math.exp(-(((t - E.click) / .07) ** 2)), ring = prog(t, E.click, .6), w = 900 * mix(.5, 1, p);
  at(W / 2, 1385 + 260 * (1 - outExpo(prog(t, E.cta, .4))), 1 - .03 * press, 0, () => {
    x.save(); x.shadowColor = rgba(P.ember, .7 + .3 * press); x.shadowBlur = 50; x.fillStyle = P.box; rr(-w / 2, -90, w, 180, 60); x.fill(); x.restore(); x.strokeStyle = rgba(P.ember, .7); x.lineWidth = 3; rr(-w / 2, -90, w, 180, 60); x.stroke();
    alpha(prog(t, E.cta + .08, .2), () => { text(C.cta, 66, 25, 70, P.white, 800); at(-w / 2 + 94, 0, 1 - .14 * press, 0, () => { x.fillStyle = P.ember; rr(-58, -58, 116, 116, 34); x.fill(); x.strokeStyle = P.white; x.lineWidth = 10; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(0, 25); x.lineTo(0, -25); x.moveTo(-21, -5); x.lineTo(0, -26); x.lineTo(21, -5); x.stroke(); }); });
    if (ring > 0 && ring < 1) { x.strokeStyle = rgba(P.hot, 1 - ring); x.lineWidth = 8 * (1 - ring); const g = 60 * outExpo(ring); rr(-w / 2 - g, -90 - g, w + 2 * g, 180 + 2 * g, 60 + g); x.stroke(); }
  });
  if (t >= E.click - .5) { const c = outExpo(prog(t, E.click - .5, .42)); at(mix(700, 166, c), mix(1840, 1424, c), 1.4 - .16 * press, 0, pointer); }
}

const scenes = [[0, spark], [SP.logo, ui], [T.words[0], reel], [T.collapse, end]];
function draw(t) {
  x.reset(); x.fillStyle = '#050201'; x.fillRect(0, 0, W, H);
  const fn = scenes.filter(([a]) => t >= a - 1e-6).at(-1)[1];
  if (fn === ui) { if (t < U.out + .5) ui(t); if (t >= U.out + .1) work(t); } else fn(t);
}
const CUTS = [...new Set([...scenes.map(s => s[0]), ...T.words, ...Array.from({ length: 5 }, (_, i) => T.steps[0] + i * .1), T.duration])].sort((a, b) => a - b);

// ---- finish: bloom from the bright parts at two sizes, then seeded grain, which also hides banding in the dark glow
const [s1, c1] = layer(270, 480), [s2, c2] = layer(270, 480), [s3, c3] = layer(68, 120), [s4, c4] = layer(68, 120);
const NS = 512, [noise, nc] = layer(NS, NS, true); { const d = nc.createImageData(NS, NS); let r = 7; for (let i = 0; i < d.data.length; i += 4) { r = r + 0x6D2B79F5 | 0; let k = Math.imul(r ^ r >>> 15, 1 | r); k = k + Math.imul(k ^ k >>> 7, 61 | k) ^ k; const v = (k ^ k >>> 14) >>> 24; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } nc.putImageData(d, 0, 0); }
function finish(fr, glow) {
  c1.reset(); c1.imageSmoothingQuality = 'high'; c1.drawImage(out, 0, 0, 270, 480); c1.globalCompositeOperation = 'multiply'; c1.drawImage(s1, 0, 0);
  c2.reset(); c2.filter = 'blur(5px)'; c2.drawImage(s1, 0, 0); c3.reset(); c3.imageSmoothingQuality = 'high'; c3.drawImage(s1, 0, 0, 68, 120); c4.reset(); c4.filter = 'blur(5px)'; c4.drawImage(s3, 0, 0);
  octx.imageSmoothingQuality = 'high'; octx.globalCompositeOperation = 'lighter'; octx.globalAlpha = glow; octx.drawImage(s2, 0, 0, W, H); octx.globalAlpha = glow; octx.drawImage(s4, 0, 0, W, H);
  octx.globalCompositeOperation = 'overlay'; octx.globalAlpha = .05; const ox = fr * 197 % NS, oy = fr * 311 % NS; for (let a = -ox; a < W; a += NS) for (let b = -oy; b < H; b += NS) octx.drawImage(noise, a, b);
  octx.globalCompositeOperation = 'lighter'; octx.globalAlpha = .018; for (let a = -oy; a < W; a += NS) for (let b = -ox; b < H; b += NS) octx.drawImage(noise, a, b);
  octx.globalAlpha = 1; octx.globalCompositeOperation = 'source-over';
}
const FAST = [[0, .4], [SP.whip, 2.9], [3, 3.2], [4.85, 6.1], [8.5, 9.3], [9.5, 9.8], [10, 10.3], [10.5, 12]];
window.renderAt = t => {
  t = ((t % T.duration) + T.duration) % T.duration; const next = CUTS.find(c => c > t + 1e-6) ?? T.duration, N = FAST.some(([a, b]) => t >= a && t < b) ? 12 : 4;
  octx.reset(); for (let i = 0; i < N; i++) { draw(Math.min(t + i / N * .6 / T.fps, next - 1e-4)); octx.globalAlpha = 1 / (i + 1); octx.drawImage(buf, 0, 0); } octx.globalAlpha = 1;
  finish(Math.round(t * T.fps), t >= T.words[0] && t < T.collapse ? .26 : .5);
};
const q = new URLSearchParams(location.search);
if (q.has('t')) renderAt(+q.get('t')); else if (!q.has('capture')) (function loop(n) { renderAt(n / 1000); requestAnimationFrame(loop); })(0);
window.READY = true;
