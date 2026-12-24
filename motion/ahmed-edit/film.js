// Every frame is a pure function of t. renderAt(t) averages a few sub-frames for motion blur, never across a cut.
const T = await (await fetch('timing.json')).json();
const [W, H] = T.size, P = T.palette, S = T.scenes, C = T.copy, L = T.lock;
const out = document.getElementById('c'); out.width = W; out.height = H;
const octx = out.getContext('2d', { alpha: false, willReadFrequently: true });
const buf = new OffscreenCanvas(W, H), x = buf.getContext('2d', { alpha: false, willReadFrequently: true });
await Promise.all([700, 900].flatMap(w => ['فيديوك', 'ahmed'].map(s => document.fonts.load(`${w} 100px Alx`, s))));

// ---- footage: the same Blender clip in two grades
const COUNT = { a: 42, b: 30 }, clip = { raw: {}, graded: {} };
await Promise.all(Object.keys(clip).flatMap(g => Object.keys(COUNT).map(async s => {
  clip[g][s] = await Promise.all(Array.from({ length: COUNT[s] }, async (_, i) => {
    const r = await fetch(`footage/${g}/${s}${String(i).padStart(3, '0')}.jpg`); return r.ok ? createImageBitmap(await r.blob()) : null; }));
  let last = clip[g][s].find(Boolean); clip[g][s] = clip[g][s].map(v => last = v || last);
})));

// ---- maths
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, p) => a + (b - a) * p;
const prog = (t, a, d) => clamp((t - a) / d);
const outExpo = p => p >= 1 ? 1 : 1 - 2 ** (-10 * p), inOut = p => p < .5 ? 8 * p ** 4 : 1 - 8 * (1 - p) ** 4, inCubic = p => p ** 3;
const spring = p => p <= 0 ? 0 : p >= 1 ? 1 : 1 - 2 ** (-9 * p) * Math.cos(p * Math.PI * 3) * (1 - p ** 3);
const TAU = Math.PI * 2;

// ---- drawing helpers
const fill = (c, a = 0, b = 0, w = W, h = H) => { x.fillStyle = c; x.fillRect(a, b, w, h); };
const at = (px, py, s, r, fn, sy = s) => { x.save(); x.translate(px, py); x.rotate(r); x.scale(s, sy); fn(); x.restore(); };
const rr = (a, b, w, h, r) => { x.beginPath(); x.roundRect(a, b, w, h, r); };
const font = (size, w = 900) => { x.font = `${w} ${size}px Alx`; x.direction = 'rtl'; x.textAlign = 'center'; x.textBaseline = 'alphabetic'; };
// text is centred on its ink, so Arabic ascenders and descenders never push it off centre
function type(s, px, py, size, color, w = 900) {
  font(size, w); const m = x.measureText(s);
  x.fillStyle = color; x.fillText(s, px + (m.actualBoundingBoxLeft - m.actualBoundingBoxRight) / 2, py + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
  return { w: m.actualBoundingBoxLeft + m.actualBoundingBoxRight, h: m.actualBoundingBoxAscent + m.actualBoundingBoxDescent };
}
const fit = (s, width, max, w = 900) => { font(100, w); const m = x.measureText(s); return Math.min(max, 100 * width / (m.actualBoundingBoxLeft + m.actualBoundingBoxRight)); };
function shot(grade, s, f, bx, by, bw, bh, { zoom = 1, dx = 0, dy = 0, rot = 0 } = {}) {
  const im = clip[grade][s][clamp(Math.floor(f), 0, COUNT[s] - 1)], k = Math.max(bw / im.width, bh / im.height) * zoom;
  x.save(); x.beginPath(); x.rect(bx, by, bw + .5, bh); x.clip(); x.translate(bx + bw / 2 + dx, by + bh / 2 + dy); x.rotate(rot); x.imageSmoothingQuality = 'high';
  x.drawImage(im, -im.width * k / 2, -im.height * k / 2, im.width * k, im.height * k); x.restore();
}
const shake = t => ({ dx: 16 * Math.sin(t * 9.1) + 9 * Math.sin(t * 21.7 + 1), dy: 13 * Math.sin(t * 11.3 + 2) + 8 * Math.sin(t * 25.1), rot: -.035 + .012 * Math.sin(t * 7.3) });
const pulse = (t, len = .28) => { const p = (t * T.bpm / 60) % 1 / len / 2; return p < 1 ? (1 - p) ** 2 : 0; };

// ---- scenes; each receives global time t
function hook(t) {
  const [a, b] = T.sweep, p = inOut(prog(t, a, b - a)), lx = mix(W + 30, -30, p), done = p >= 1;
  const punch = t > b ? 1 + .1 * (1 - outExpo(prog(t, b, .5))) : 1;
  if (!done) { const s = shake(t); shot('raw', 'a', 2 + t * 13, 0, 0, W, H, { zoom: 1.3, dx: s.dx, dy: 200 + s.dy, rot: s.rot }); }
  const words = (second, color, k) => {
    at(W / 2, 345, k, 0, () => type(C.hookA, 0, 0, 205, color));
    at(W / 2, 665, k, 0, () => type(second, 0, 0, 280, color));
  };
  if (!done) {
    const kick = 1 + .16 * (1 - outExpo(prog(t, -.08, .5))) + .07 * (1 - outExpo(prog(t, .5, .3))) * (t >= .5);
    words(C.hookRaw, P.bone, kick);
  }
  if (p > 0) {
    x.save(); x.beginPath(); x.rect(lx, 0, W - lx + 60, H); x.clip();
    shot('graded', 'a', 2 + t * 13, 0, 0, W, H, { zoom: 1.24 * punch, dy: 200 }); words(C.hookDone, P.lime, punch); x.restore();
    if (!done) playhead(lx, 0, H, 10, 34);
  }
}
function playhead(px, y0, y1, w, head) {
  fill(P.lime, px - w / 2, y0, w, y1 - y0);
  x.fillStyle = P.lime; x.beginPath(); x.moveTo(px - head, y0); x.lineTo(px + head, y0); x.lineTo(px + head, y0 + head); x.lineTo(px, y0 + head * 2); x.lineTo(px - head, y0 + head); x.fill();
}
function strips(t, colors, alpha = 1) {   // long timeline lanes sliding past
  x.save(); x.globalAlpha = alpha;
  for (let r = 0; r < 7; r++) {
    const dir = r % 2 ? 1 : -1, lens = [760, 1240, 540], loop = 2540; let px = ((dir * t * (300 + 90 * (r % 3)) + r * 731) % loop + loop) % loop - loop;
    for (let i = 0; px < W; i++) { const w = lens[(i + r) % 3]; if ((i + r) % 3 < 2) { x.fillStyle = colors[(i + r) % colors.length]; rr(px, 70 + r * 270, w - 90, 150, 75); x.fill(); } px += w; }
  }
  x.restore();
}
function titleRaw(t) {
  fill(P.tangerine); strips(t, ['#ff6d38', '#f54e13'], 1);
  C.titleRaw.forEach((w, i) => { const s = S.titleRaw + i * .25; if (t < s) return;
    const p = spring(prog(t, s, .5)); at(W / 2 + (i % 2 ? -1 : 1) * 900 * (1 - p), [520, 860, 1250][i], 1, 0, () => type(w, 0, 0, fit(w, 860, 330), i === 2 ? P.bone : P.ink)); });
}
const PV = [90, 470, 900, 740];     // preview window
function timeline(t) {
  const st = T.steps, keys = Object.keys(st), i = keys.reduce((n, k, j) => t >= st[k] ? j : n, 0), t0 = st[keys[i]], u = t - t0;
  fill(P.ink);
  // action word
  const p = spring(prog(u, 0, .45)); x.save(); x.beginPath(); x.rect(0, 190, W, 260); x.clip();
  at(W / 2, 325 + 260 * (1 - p), 1, 0, () => type(C.steps[i], 0, 0, 190, [P.bone, P.tangerine, '#7d8aff', P.lime][i])); x.restore();
  // preview
  const [bx, by, bw, bh] = PV, bump = i >= 2 ? pulse(t) : 0;
  const cuts = [st.cut, ...T.razor], c = cuts.filter(k => t >= k).length;
  const sh = i > 0 ? 'b' : c === 2 ? 'b' : 'a', f = i > 0 ? (t - st.colour) * 11 : c === 1 ? 6 + u * 24 : c === 2 ? u * 20 : 26 + u * 14;
  const z = (i === 0 ? 1.05 + .16 * (1 - outExpo(prog(t, cuts[c - 1], .3))) : 1.04) + bump * .05, o = { zoom: z, dy: sh === 'b' ? 90 : 20 };
  x.save(); at(W / 2, by + bh / 2, 1 + bump * .02, 0, () => {
    x.translate(-W / 2, -by - bh / 2); rr(bx, by, bw, bh, 44); x.clip();
    const s = shake(t); shot('raw', sh, f, bx, by, bw, bh, i ? o : { ...o, dx: s.dx * .5, dy: o.dy + s.dy * .5, rot: s.rot * .6 });
    if (i >= 1) {
      const q = i === 1 ? inOut(prog(u, .05, .5)) : 1, lx = mix(bx + bw, bx, q);
      x.save(); x.beginPath(); x.rect(lx, by, bx + bw - lx, bh); x.clip(); shot('graded', sh, f, bx, by, bw, bh, o); x.restore();
      if (q > 0 && q < 1) fill(P.lime, lx - 4, by, 8, bh);
    }
    if (i === 3) { const n = T.captions.filter(k => t >= k).length - 1, q = spring(prog(t, T.captions[n], .3)), size = fit(C.captions[n], 720, 150);
      at(W / 2, by + bh - 150, .5 + .5 * q, -.03, () => { font(size); const m = x.measureText(C.captions[n]), w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight + 80;
        x.fillStyle = P.lime; rr(-w / 2, -105, w, 210, 34); x.fill(); type(C.captions[n], 0, 0, size, P.ink); }); }
  }); x.restore();
  tracks(t, i, u);
}
function tracks(t, i) {
  const scroll = (t - T.steps.cut) * 210, X = W / 2, y = 1270, h = 120, st = T.steps;
  x.save(); x.beginPath(); x.rect(0, 1225, W, 360); x.clip();
  for (let k = -12; k < 30; k++) fill('#3a363f', X - scroll + k * 60, 1232, 3, k % 4 ? 12 : 24);
  // video track: the razor splits it, the unwanted pieces drop out and the gap closes
  const parts = [[-900, 952, 1], [62, 120, 0], [192, 33, 1], [235, 120, 0], [365, 1500, 1]], tint = inOut(prog(t, st.colour + .05, .5));
  let shift = 0;
  parts.forEach(([a, w, keep], n) => {
    const cutAt = T.razor[n < 2 ? 0 : 1], q = prog(t, cutAt, .3), g = n % 2 ? 'b' : 'a';
    const px = X - scroll + a - shift, drop = keep ? 0 : inCubic(q) * 260, ww = t < cutAt ? w + 10 : w;
    if (!keep) shift += (w + 10) * outExpo(prog(t, cutAt + .06, .24));
    if ((!keep && q >= 1) || px > W || px + ww < 0) return;
    const strip = grade => { for (let c = 0; c * 70 < ww; c++) if (px + c * 70 < W && px + c * 70 > -70) shot(grade, g, c * 5 + n * 3, px + c * 70, y + drop, 70, h, { zoom: 1.1 }); };
    x.save(); x.globalAlpha = keep ? 1 : 1 - q; if (t < cutAt) { x.beginPath(); x.rect(px, y, ww, h); } else rr(px, y + drop, ww, h, 14); x.clip();
    strip('raw'); if (tint > 0) { x.globalAlpha *= tint; strip('graded'); } x.restore();
  });
  // audio track
  const g = outExpo(prog(t, st.sound, .45)); rr(-40, y + 138, W + 80, 84, 16); x.fillStyle = g > 0 ? P.cobalt : '#242028'; x.fill();
  for (let k = 0; k < 90; k++) { const wx = k * 24 - (scroll % 24), id = k + Math.floor(scroll / 24), v = Math.abs(Math.sin(id * 1.7) * .6 + Math.sin(id * .53) * .4), hh = 6 + g * v * 62 * (1 + .25 * pulse(t));
    fill(g > 0 ? P.bone : '#4a4650', wx, y + 180 - hh / 2, 10, hh); }
  // text track
  if (i === 3) T.captions.forEach((k, n) => { const q = spring(prog(t, k, .3)); if (q <= 0) return; x.fillStyle = P.lime; rr(X - 90 + n * 250 - (t - st.text) * 210, y + 240 + 70 * (1 - q), 236, 64, 14); x.fill(); });
  else { x.fillStyle = '#242028'; rr(-40, y + 240, W + 80, 64, 14); x.fill(); }
  x.restore(); playhead(X, 1212, 1590, 6, 20);
  T.razor.forEach(k => { const q = prog(t, k, .16); if (t >= k && q < 1) { x.globalAlpha = 1 - q; fill(P.bone, 0, y + h / 2 - 4 * (1 - q), W, 8 * (1 - q)); x.globalAlpha = 1; } });
}
function titleMotion(t) {
  fill(P.lime); const s = S.titleMotion;
  [[C.titleMotion[0], s, 740], [C.titleMotion[1], s + .5, 1130]].forEach(([w, a, y], i) => { if (t < a) return;
    const p = spring(prog(t, a, .55)), size = fit(w, 900, 420), dropY = (1 - outExpo(prog(t, a, .18))) * -900, sq = 1 + .38 * Math.exp(-(t - a) * 9) * Math.cos((t - a) * 30);
    at(W / 2, y + dropY + 90, 1 * (2 - 1 / sq) , 0, () => type(w, 0, -90, size, i ? P.cobalt : P.ink), 1 / sq); });
}
function curve(t) {
  fill(P.cobalt); const u = t - S.curve, A = [170, 1240], B = [910, 560], k = outExpo(prog(u, 0, .4)), h1 = [170 + 560 * k, 1240], h2 = [910 - 560 * k, 560];
  for (let i = 0; i <= 5; i++) { fill('#4353ff', 170 + i * 148 - 1, 480, 3, 840); fill('#4353ff', 90, 560 + i * 136 - 1, 900, 3); }
  const pt = p => { const q = 1 - p; return [0, 1].map(n => q ** 3 * A[n] + 3 * q * q * p * h1[n] + 3 * q * p * p * h2[n] + p ** 3 * B[n]); };
  x.lineWidth = 6; x.strokeStyle = P.bone; [[A, h1], [B, h2]].forEach(([a, b]) => { x.beginPath(); x.moveTo(...a); x.lineTo(...b); x.stroke(); });
  const p = inOut(prog(u, .06, .62)); x.lineWidth = 26; x.lineCap = 'round'; x.strokeStyle = P.lime; x.beginPath(); for (let i = 0; i <= 70; i++) x[i ? 'lineTo' : 'moveTo'](...pt(p * i / 70)); x.stroke();
  [A, B].forEach(q => at(...q, 1, Math.PI / 4, () => fill(P.lime, -30, -30, 60, 60))); [h1, h2].forEach(q => { x.fillStyle = P.bone; x.beginPath(); x.arc(...q, 24, 0, TAU); x.fill(); });
  x.fillStyle = P.tangerine; x.beginPath(); x.arc(...pt(p), 78 + 20 * Math.sin(p * Math.PI), 0, TAU); x.fill();
}
const radius = [() => 1, a => { const c = Math.max(Math.abs(Math.cos(a)), Math.abs(Math.sin(a))); return .86 / c; }, a => .78 + .34 * Math.cos(a * 5), a => .84 + .2 * Math.cos(a * 8)];
function shapes(t) {
  fill(P.tangerine); const u = (t - S.shapes) / T.shapeEvery, i = Math.floor(u), p = spring(clamp((u - i) * T.shapeEvery / .24)), a = radius[i % 4], b = radius[(i + 1) % 4], col = [P.ink, P.bone, P.cobalt, P.lime, P.ink];
  for (let r = 3; r >= 0; r--) { const lag = clamp(p - r * .06, 0, 1.2); x.fillStyle = [col[(i + 1) % 4], '#ff7a49', '#ff6b35', '#ff622a'][r];
    at(W / 2, 960, (r ? 1 + r * .42 : 1), (i + lag) * Math.PI / 4 * (r % 2 ? -1 : 1), () => { x.beginPath(); for (let k = 0; k <= 180; k++) { const g = k / 180 * TAU, R = 330 * mix(a(g), b(g), lag); x[k ? 'lineTo' : 'moveTo'](Math.cos(g) * R, Math.sin(g) * R); } x.fill(); }); }
}
function rows(t) {
  fill(P.ink); const u = t - S.rows, z = 1.25 - .25 * outExpo(prog(u, 0, .6)); font(230);
  x.save(); x.translate(W / 2, H / 2); x.rotate(-.12); x.scale(z, z);
  for (let r = -5; r <= 5; r++) { const s = r % 2 ? C.titleMotion[1] : C.titleMotion[0]; font(230); const w = x.measureText(s).width + 70, off = ((r % 2 ? 1 : -1) * (u * 900 + inOut(prog(u, .1, .6)) * 500)) % w;
    for (let k = -3; k <= 3; k++) { font(230); x.fillStyle = r === 0 ? P.lime : k % 2 ? '#39343f' : '#4b4553'; if (r === 0) x.fillStyle = P.lime; x.textAlign = 'center'; x.fillText(s, k * w + off, r * 262 + 80); } }
  x.restore();
}
const M = [W / 2, 900, 310];
function disc(c, r = M[2]) { x.fillStyle = c; x.beginPath(); x.arc(0, 0, r, 0, TAU); x.fill(); }
const icons = [
  () => { disc(P.tangerine); x.fillStyle = '#ff9468'; x.beginPath(); x.ellipse(-110, -130, 80, 46, -.7, 0, TAU); x.fill(); },
  () => { disc(P.ink); [240, 180, 120].forEach((r, i) => disc(['#2b2731', '#121014', P.tangerine][i], r)); disc(P.bone, 40); x.fillStyle = '#4b4553'; x.beginPath(); x.ellipse(-150, -170, 60, 30, -.8, 0, TAU); x.fill(); },
  () => { disc(P.lime); for (let i = 0; i < 12; i++) at(0, 0, 1, i * TAU / 12, () => fill(P.ink, -9, -285, 18, 60)); at(0, 0, 1, .9, () => fill(P.ink, -14, -200, 28, 220)); at(0, 0, 1, 2.6, () => fill(P.ink, -10, -240, 20, 260)); disc(P.tangerine, 34); },
  () => { [P.tangerine, P.lime, P.bone, '#7d8aff', P.ink, '#ff9468'].forEach((c, i) => { x.fillStyle = c; x.beginPath(); x.moveTo(0, 0); x.arc(0, 0, M[2], i * TAU / 6, (i + 1) * TAU / 6 + .01); x.fill(); }); disc(P.cobalt, 110); },
  () => { disc(P.ink); for (let i = 0; i < 6; i++) at(0, 0, 1, i * TAU / 6, () => { x.fillStyle = P.cobalt; x.beginPath(); x.arc(0, -190, 72, 0, TAU); x.fill(); }); disc(P.cobalt, 46); },
  () => { disc(P.tangerine); for (let i = 0; i < 9; i++) { const h = 90 + 230 * Math.abs(Math.sin(i * 1.3 + .6)); x.fillStyle = P.bone; rr(-216 + i * 50, -h / 2, 30, h, 15); x.fill(); } },
  () => { disc(P.lime); at(0, 0, 1, Math.PI / 4, () => fill(P.ink, -125, -125, 250, 250)); },
  () => { disc(P.bone); x.fillStyle = P.cobalt; x.beginPath(); x.moveTo(-85, -140); x.lineTo(155, 0); x.lineTo(-85, 140); x.closePath(); x.fill(); },
];
function match(t) {
  fill(P.cobalt); const u = (t - S.match) / T.matchEvery, i = clamp(Math.floor(u), 0, 7), p = outExpo(clamp(u - i));
  at(M[0], M[1], 1.12 - .12 * p, (1 - p) * .35, icons[i]);
}
function burst(t) {
  fill(P.cobalt); const u = t - S.burst, wind = 1 - .14 * Math.sin(clamp(u / .16) * Math.PI), g = inCubic(prog(u, .1, .4)), k = 1 - inCubic(prog(u, .1, .16));
  at(M[0], M[1], wind, 0, () => { disc(P.bone, M[2] + 880 * g); if (k > 0) at(0, 0, k, 0, () => { x.fillStyle = P.cobalt; x.beginPath(); x.moveTo(-85, -140); x.lineTo(155, 0); x.lineTo(-85, 140); x.closePath(); x.fill(); }); });
}
function lockup(t) {
  fill(P.bone); strips(t * .16 + 3, ['#ebe4d6', '#efe9dd'], prog(t, L.name, .6));
  x.translate(0, -90);   // keep the call to action above Instagram's caption area
  const a = spring(prog(t, L.name, .55)), e = spring(prog(t, L.edit, .5));
  x.save(); x.beginPath(); x.rect(0, 480, W, 300); x.clip(); at(W / 2, 640 + 320 * (1 - a), 1, 0, () => type(C.name, 0, 0, 262, P.ink)); x.restore();
  if (t >= L.edit) {   // "edit" is a timeline clip that gets dragged out to length
    const w = 928 * clamp(e, 0, 1.05), hh = 320, y = 950, left = W / 2 - 464;
    x.fillStyle = P.tangerine; rr(left, y - hh / 2, w, hh, 40); x.fill();
    x.save(); rr(left, y - hh / 2, w, hh, 40); x.clip(); type(C.edit, W / 2, y + 2, 290, P.bone); x.restore();
    if (w > 120) [left + 26, left + w - 38].forEach(q => { x.fillStyle = P.ink; rr(q, y - 60, 12, 120, 6); x.fill(); });
    const hold = t - L.cta, px = left + w * (t < L.cta ? 1 : 1 - (hold * .42) % 1.0);
    if (t >= L.cta) playhead(px, y - hh / 2 - 30, y + hh / 2 + 14, 8, 20);
  }
  [[C.s1, L.s1, 1194], [C.s2, L.s2, 1316]].forEach(([s, k, y], i) => { const p = outExpo(prog(t, k, .45)); if (p > 0) { x.save(); x.beginPath(); x.rect(0, y - 55, W, 112); x.clip(); type(s, W / 2, y + 110 * (1 - p), 76, i ? P.cobalt : P.ink, 700); x.restore(); } });
  if (t >= L.cta) { const p = spring(prog(t, L.cta, .5)), beat = 1 + .025 * pulse(t) * (t > L.cta + .5);
    at(W / 2, 1490, (.6 + .4 * p) * beat, 0, () => { x.fillStyle = P.cobalt; rr(-464, -90, 928, 180, 90); x.fill(); type(C.cta, 0, 0, 82, P.bone, 900); }); }
}

const order = [['hook', hook], ['titleRaw', titleRaw], ['timeline', timeline], ['titleMotion', titleMotion], ['curve', curve], ['shapes', shapes], ['rows', rows], ['match', match], ['burst', burst], ['lockup', lockup]];
const CUTS = [...new Set([...order.map(([k]) => S[k]), ...Object.values(T.steps), ...T.razor, ...T.captions, ...Array.from({ length: 8 }, (_, i) => S.match + i * T.matchEvery), T.duration])].sort((a, b) => a - b);
const draw = t => { x.reset(); order.filter(([k]) => t >= S[k] - 1e-6).at(-1)[1](t); };
const FAST = [[1.2, 2.2], [2.5, 3.5], [6.5, 7.3], [7.5, 8.25], [11, 12.4]];   // whip moves get more sub-frames
window.renderAt = t => {
  t = ((t % T.duration) + T.duration) % T.duration; const next = CUTS.find(c => c > t + 1e-6) ?? T.duration;
  octx.reset(); const N = FAST.some(([a, b]) => t >= a && t < b) ? 14 : 6;
  for (let i = 0; i < N; i++) { draw(Math.min(t + i / N * .55 / T.fps, next - 1e-4)); octx.globalAlpha = 1 / (i + 1); octx.drawImage(buf, 0, 0); }
  octx.globalAlpha = 1;
};
const q = new URLSearchParams(location.search);
if (q.has('t')) renderAt(+q.get('t')); else if (!q.has('capture')) (function loop(n) { renderAt(n / 1000); requestAnimationFrame(loop); })(0);
window.READY = true;
