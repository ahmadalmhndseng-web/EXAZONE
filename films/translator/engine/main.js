// Nabra concept film — renderFrame(t) draws absolute second t on a 1920x1080 canvas. Content lives in script.js.
import { BRAND, COLORS as C, HEADLINES, SOURCE_AR, SOURCE_LINE, NEUTRAL, FRIEND, CLIENT, CLIENT_SIGNED, REPLY, EMAIL, TOGGLE, T } from './script.js';

const W = 1920, H = 1080;
const cv = document.getElementById('c'), g = cv.getContext('2d');
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, u) => a + (b - a) * u;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const eout = x => { x = clamp(x); return 1 - (1 - x) ** 3; };
const eio = x => { x = clamp(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; };
const back = (x, s = 1.6) => { x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s); };
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, u) => { const p = hex(a), q = hex(b); return `rgb(${p.map((v, i) => Math.round(lerp(v, q[i], u))).join(',')})`; };
const mixc = (a, b, u) => { const p = a.startsWith('#') ? hex(a) : a.match(/\d+/g).map(Number), q = b.startsWith('#') ? hex(b) : b.match(/\d+/g).map(Number);
  return `rgb(${p.map((v, i) => Math.round(lerp(v, q[i], u))).join(',')})`; };

for (const f of ['500 60px Inter', '600 60px Inter', '400 44px Inter', '700 60px Inter', '500 60px Taj', '700 60px Taj']) await document.fonts.load(f, 'Aa ندعوك');

// ---------------------------------------------------------------- styles of the message
const ST = {
  ar:  { fam: 'Taj',   wt: 500, size: 70, lh: 96, maxW: 1650, padX: 64, padY: 46, fill: '#FFFFFF', ink: C.ink, r: 30, tail: 0, rtl: 1, headH: 0, footH: 0 },
  neu: { fam: 'Inter', wt: 500, size: 76, lh: 104, maxW: 1150, padX: 64, padY: 46, fill: '#FFFFFF', ink: C.ink, r: 30, tail: 0, headH: 0, footH: 0 },
  fr:  { fam: 'Inter', wt: 620, size: 78, lh: 106, maxW: 1000, padX: 72, padY: 46, fill: C.friend, ink: '#FFFFFF', r: 64, tail: 1, headH: 0, footH: 0 },
  cl:  { fam: 'Inter', wt: 400, size: 50, lh: 68, maxW: 1150, padX: 76, padY: 46, fill: C.client, ink: C.clientInk, r: 10, tail: 0, headH: 0, footH: 0 },
  rep: { fam: 'Inter', wt: 520, size: 58, lh: 80, maxW: 900,  padX: 60, padY: 42, fill: C.reply, ink: C.ink, r: 64, tail: -1, headH: 0, footH: 0 },
};
ST.cl2 = { ...ST.cl, headH: 86, footH: 100 };
const font = (st, wt = st.wt, size = st.size) => `${Math.round(wt)} ${size}px ${st.fam}`;

function layout(tokens, st) {
  g.font = font(st); const sp = g.measureText(' ').width;
  const items = {}, lines = [0]; let x = 0, row = 0, prevBr = false;
  for (const [id, text, fl = ''] of tokens) {
    if (fl === 'br') { row++; lines[row] = 0; x = 0; prevBr = true; continue; }
    const m = fl === 'm', ph = m ? st.size * .2 : 0;
    g.font = m ? font(st, Math.max(600, st.wt)) : font(st);
    const w = g.measureText(text).width + 2 * ph;
    const gap = x === 0 ? 0 : fl === 'n' ? (m ? sp * .3 : 0) : sp;
    if (x > 0 && x + gap + w > st.maxW && fl !== 'n') { row++; lines[row] = 0; x = 0; }
    const gx = x === 0 ? 0 : (fl === 'n' ? (m ? sp * .3 : 0) : sp);
    items[id] = { x: x + gx, row, w, text, m, ph }; x += gx + w; lines[row] = x; prevBr = false;
  }
  const lw = Math.max(...lines);
  if (st.rtl) for (const k in items) { const it = items[k]; it.x = lines[it.row] - it.x - it.w + (lw - lines[it.row]); }
  return { items, w: lw, h: lines.length * st.lh, order: tokens.filter(t => t[2] !== 'br').map(t => t[0]) };
}
const L = { ar: layout(SOURCE_AR, ST.ar), neu: layout(NEUTRAL, ST.neu), fr: layout(FRIEND, ST.fr), cl: layout(CLIENT, ST.cl),
  cl2: layout(CLIENT_SIGNED, ST.cl2), rep: layout([['r', REPLY]], ST.rep) };

// card box + absolute token positions for a layout/style placed at (cx, cy, scale)
function place(lay, st, cx, cy, s = 1) {
  const cw = lay.w + 2 * st.padX, ch = lay.h + 2 * st.padY + st.headH + st.footH;
  const x0 = cx - cw * s / 2, y0 = cy - ch * s / 2;
  const toks = {};
  for (const k in lay.items) { const it = lay.items[k];
    toks[k] = { ...it, ax: x0 + (st.padX + it.x) * s, ay: y0 + (st.padY + st.headH + (it.row + .5) * st.lh) * s, s }; }
  return { cx, cy, cw, ch, s, toks };
}

// ---------------------------------------------------------------- drawing
function rrect(x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, Math.max(0, Math.min(r, h / 2, w / 2))); }
function drawBox(b, st, alpha = 1) {
  const w = b.cw * b.s, h = b.ch * b.s, x = b.cx - w / 2, y = b.cy - h / 2, r = st.r * b.s;
  g.save(); g.globalAlpha = alpha;
  g.shadowColor = 'rgba(20,24,40,.14)'; g.shadowBlur = 50 * b.s; g.shadowOffsetY = 18 * b.s;
  g.fillStyle = st.fill; rrect(x, y, w, h, r); g.fill();
  if (Math.abs(st.tail) > .01) {                      // speech tail, grows with st.tail
    const sx = st.tail > 0 ? x + w - r * .55 : x + r * .55, k = Math.abs(st.tail), d = Math.sign(st.tail);
    g.beginPath(); g.moveTo(sx - 30 * b.s * d, y + h - 2); g.quadraticCurveTo(sx + 6 * d * b.s, y + h + 4 * b.s, sx + 34 * d * b.s * k, y + h + 30 * b.s * k);
    g.quadraticCurveTo(sx + 4 * d * b.s, y + h + 10 * b.s, sx - 2 * d * b.s, y + h - 2); g.fill();
  }
  g.restore();
}
function drawTok(tk, st, alpha, dy = 0, inkOverride, blur = 0, fam) {
  if (alpha <= .002) return;
  const s = tk.s, size = st.size * s, f = { ...st, fam: fam || st.fam };
  g.save(); g.globalAlpha = alpha; if (blur > .2) g.filter = `blur(${blur.toFixed(1)}px)`;
  const y = tk.ay + dy;
  if (tk.m) {
    const rv = tk.reveal ?? 1, pw = tk.w * s * rv, px = st.rtl ? tk.ax + tk.w * s * (1 - rv) : tk.ax, glow = tk.glow || 0;
    if (glow > 0) { g.save(); g.globalAlpha = alpha * glow * .45; g.fillStyle = C.violet; rrect(px - 10 * s, y - size * .64 - 10 * s, pw + 20 * s, size * 1.28 + 20 * s, size * .3 + 10 * s); g.fill(); g.restore(); }
    g.fillStyle = mixc(C.meaningBg, C.violet, glow * .9); rrect(px, y - size * .64, pw, size * 1.28, size * .3); g.fill();
    g.fillStyle = mixc(mixc(C.ink, C.meaningInk, rv), '#FFFFFF', glow * .9); g.font = font(f, Math.max(600, st.wt), size); g.textBaseline = 'middle';
    g.fillText(tk.text, tk.ax + tk.ph * s, y + size * .04);
  } else {
    g.fillStyle = inkOverride || st.ink; g.font = font(f, st.wt, size); g.textBaseline = 'middle';
    g.fillText(tk.text, tk.ax, y + size * .04);
  }
  g.restore();
}
function lerpSt(a, b, u) {
  const o = {}; for (const k in a) o[k] = typeof a[k] === 'number' ? lerp(a[k], b[k] ?? a[k], u) : (u < .5 ? a[k] : b[k]);
  o.fill = mixc(a.fill, b.fill, u); o.ink = mixc(a.ink, b.ink, u); return o;
}

// morph one message from (layA, stA, posA) to (layB, stB, posB); meaning tokens carry their ink across
function morph(A, B, u, opts = {}) {
  const ub = eio(u), st = lerpSt(A.st, B.st, ub);
  const pa = place(A.lay, A.st, A.cx, A.cy, A.s), pb = place(B.lay, B.st, B.cx, B.cy, B.s);
  const box = { cx: lerp(pa.cx, pb.cx, ub), cy: lerp(pa.cy, pb.cy, ub), s: lerp(pa.s, pb.s, ub), cw: lerp(pa.cw, pb.cw, ub), ch: lerp(pa.ch, pb.ch, ub) };
  drawBox(box, st, opts.alpha ?? 1);
  const ids = [...new Set([...A.lay.order, ...B.lay.order])], n = ids.length, out = {};
  ids.forEach((id, i) => {
    const rigid = A.lay === B.lay;   // a plain move keeps the message intact
    const a = pa.toks[id], b = pb.toks[id], d = rigid ? 0 : (i / Math.max(1, n - 1)) * .3, ut = rigid ? u : clamp((u - d) / .7), al = opts.alpha ?? 1;
    if (a && b) {
      const e = eio(ut), tk = { ...b, ax: lerp(a.ax, b.ax, e), ay: lerp(a.ay, b.ay, e) - (rigid ? 0 : Math.sin(Math.PI * e) * 26 * (b.m ? 1.4 : .6)), s: lerp(a.s, b.s, e), w: lerp(a.w, b.w, e), ph: lerp(a.ph, b.ph, e), reveal: a.reveal, glow: opts.glow?.[id] || 0 };
      const sA = { ...lerpSt(A.st, B.st, e), size: lerp(A.st.size, B.st.size, e) }, inkA = mixc(A.st.ink, B.st.ink, e);
      const same = a.text === b.text && A.st.fam === B.st.fam;
      if (same) drawTok(tk, sA, al, 0, inkA);
      else { const x = ease((e - .3) / .4);
        drawTok({ ...tk, text: a.text, w: tk.w }, { ...sA, fam: A.st.fam }, al * (1 - x), 0, inkA, 6 * x);
        drawTok({ ...tk, text: b.text }, { ...sA, fam: B.st.fam }, al * x, 0, inkA, 6 * (1 - x)); }
      out[id] = tk;
    } else if (a) { const k = ease(ut * 2.2); drawTok(a, A.st, al * (1 - k), -20 * k, mixc(A.st.ink, B.st.ink, ub), 8 * k); }
    else { const k = eout((ut - .3) / .7); drawTok(b, B.st, al * k, 20 * (1 - k), mixc(A.st.ink, B.st.ink, ub), 8 * (1 - k)); if (k > 0) out[id] = b; }
  });
  return { box, toks: out, st };
}
const M = (lay, st, cx, cy, s = 1) => ({ lay, st, cx, cy, s });

function headline(t) {
  for (const [s, a, b] of HEADLINES) {
    if (t < a - .01 || t > b) continue;
    const u = eout((t - a) / .3), v = 1 - ease((t - (b - .25)) / .25);
    g.save(); g.globalAlpha = u * v; g.filter = `blur(${((1 - u) * 6 + (1 - v) * 4).toFixed(1)}px)`;
    g.fillStyle = C.ink; g.font = '600 56px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(s, W / 2, 104 + (1 - u) * 14); g.restore();
  }
}
function sourceLine(t) {
  const a = eout(seg(t, .55, 1.15)) * (1 - ease(seg(t, T.end, T.end + .35)));
  if (a <= 0) return;
  g.save(); g.globalAlpha = a; g.textBaseline = 'middle';
  g.font = '600 24px Inter'; const lab = 'ARABIC', lw = g.measureText(lab).width + 28;
  g.font = '500 36px Taj'; g.direction = 'rtl'; const tw = g.measureText(SOURCE_LINE).width; g.direction = 'ltr';
  const total = lw + 22 + tw, x0 = W / 2 - total / 2, y = 196 + (1 - a) * 10;
  g.fillStyle = '#DADDE5'; rrect(x0, y - 20, lw, 40, 20); g.fill();
  g.fillStyle = C.muted; g.font = '600 24px Inter'; g.fillText(lab, x0 + 14, y + 1);
  g.font = '500 36px Taj'; g.direction = 'rtl'; g.textAlign = 'right'; g.fillText(SOURCE_LINE, x0 + total, y + 2); g.restore();
}
function toggle(t) {
  const a = eout(seg(t, T.toggleIn, T.toggleIn + .4)) * (1 - ease(seg(t, T.compare, T.compare + .4)));
  if (a <= 0) return;
  const y = 284 + (1 - a) * -12, segW = 230, h = 60; g.save(); g.globalAlpha = a; g.textBaseline = 'middle';
  g.font = '500 30px Inter'; const lw = g.measureText(TOGGLE.label).width;
  const total = lw + 22 + 2 * segW + 8, x0 = W / 2 - total / 2, sx = x0 + lw + 22;
  g.fillStyle = C.muted; g.fillText(TOGGLE.label, x0, y + 1);
  g.fillStyle = '#FFFFFF'; g.shadowColor = 'rgba(20,24,40,.08)'; g.shadowBlur = 20; rrect(sx, y - h / 2, 2 * segW + 8, h, h / 2); g.fill(); g.shadowBlur = 0;
  // thumb: pops onto Friend, slides to New client
  const on = back(seg(t, T.friend, T.friend + .16), 2.2), slide = eio(seg(t, T.client, T.client + .22));
  const tx = sx + 4 + slide * segW;
  if (t >= T.friend) { const sc = Math.min(on, 1.06); g.fillStyle = C.violet; g.save(); g.translate(tx + segW / 2, y); g.scale(sc, sc); rrect(-segW / 2, -h / 2 + 4, segW, h - 8, (h - 8) / 2); g.fill(); g.restore(); }
  g.font = '600 28px Inter'; g.textAlign = 'center';
  for (const [i, s] of [[0, TOGGLE.a], [1, TOGGLE.b]]) {
    const sel = t >= T.friend ? (i === 0 ? 1 - slide : slide) : 0;
    g.fillStyle = mix(C.muted, '#FFFFFF', sel); g.fillText(s, sx + 4 + segW * i + segW / 2, y + 1);
  }
  g.restore();
}
function emailChrome(box, st, k, t) {          // header + send button inside the client card
  if (k <= 0) return;
  const s = box.s, w = box.cw * s, h = box.ch * s, x = box.cx - w / 2, y = box.cy - h / 2;
  g.save(); g.globalAlpha = k; g.textBaseline = 'middle';
  g.fillStyle = C.muted; g.font = `500 ${26 * s}px Inter`;
  g.fillText(EMAIL.to, x + st.padX * s, y + (st.padY + 14) * s);
  g.textAlign = 'right'; g.fillText(EMAIL.subject, x + w - st.padX * s, y + (st.padY + 14) * s); g.textAlign = 'left';
  g.fillStyle = '#E3E7EE'; g.fillRect(x + st.padX * s, y + (st.padY + 52) * s, w - 2 * st.padX * s, 2 * s);
  // send button
  const press = t >= T.press ? 1 - .06 * Math.sin(Math.PI * seg(t, T.press, T.press + .14)) : 1, sent = t >= T.press + .12;
  const bw = 190 * s * press, bh = 64 * s * press, bx = x + w - st.padX * s - 190 * s / 2, by = y + h - (st.padY + 30) * s;
  g.fillStyle = sent ? '#1FA971' : C.violet; rrect(bx - bw / 2, by - bh / 2, bw, bh, bh / 2); g.fill();
  g.fillStyle = '#fff'; g.font = `600 ${28 * s}px Inter`; g.textAlign = 'center';
  if (!sent) g.fillText(EMAIL.send, bx, by + 1);
  else { const c = eout(seg(t, T.press + .12, T.press + .4));
    g.fillText(EMAIL.sent, bx + 16 * s, by + 1);
    g.strokeStyle = '#fff'; g.lineWidth = 4 * s; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath();
    const cx = bx - 48 * s, pts = [[cx - 10 * s, by], [cx - 2 * s, by + 8 * s], [cx + 12 * s, by - 9 * s]];
    g.moveTo(...pts[0]); if (c < .4) g.lineTo(lerp(pts[0][0], pts[1][0], c / .4), lerp(pts[0][1], pts[1][1], c / .4));
    else { g.lineTo(...pts[1]); const v = (c - .4) / .6; g.lineTo(lerp(pts[1][0], pts[2][0], v), lerp(pts[1][1], pts[2][1], v)); } g.stroke(); }
  g.restore();
}
function mark(x, y, s, a) {                       // original mark: a speech bubble holding a short and a long line
  g.save(); g.globalAlpha = a; g.translate(x, y); g.scale(s, s);
  g.fillStyle = C.violet; rrect(-75, -62, 150, 112, 34); g.fill();
  g.beginPath(); g.moveTo(-40, 46); g.quadraticCurveTo(-44, 72, -64, 82); g.quadraticCurveTo(-24, 78, -6, 46); g.fill();
  g.fillStyle = '#fff'; rrect(-44, -30, 52, 18, 9); g.fill(); rrect(-44, 2, 88, 18, 9); g.fill();
  g.restore();
}

// ---------------------------------------------------------------- frame
const CY = 640, CENTER = [960, CY];
let lastPills = null;
function messageAt(t) {
  const [cx, cy] = CENTER;
  if (t < T.translate) { // opening: meaning words light up inside the Arabic invitation
    const p = place(L.ar, ST.ar, cx, cy); drawBox(p, ST.ar);
    let i = 0; for (const id of L.ar.order) { const tk = p.toks[id]; if (tk.m) tk.reveal = eout(seg(t, .02 + i++ * .1, .3 + i * .1)); drawTok(tk, ST.ar, 1, 0, null, 0); }
    return;
  }
  if (t < T.friend + .05) return morph(M(L.ar, ST.ar, cx, cy), M(L.neu, ST.neu, cx, cy), seg(t, T.translate, T.translate + 1.0));
  if (t < T.sendFriend) return morph(M(L.neu, ST.neu, cx, cy), M(L.fr, ST.fr, cx, cy), seg(t, T.friend + .05, T.friend + .95));
  if (t < T.client + .05) {   // send to the thread, a reply arrives, return
    const go = eout(seg(t, T.sendFriend, T.sendFriend + .45)), ret = eio(seg(t, T.back, T.back + .5));
    const k = go * (1 - ret);
    const r = morph(M(L.fr, ST.fr, cx, cy), M(L.fr, ST.fr, 1270, 520, .72), k);
    const ra = eout(seg(t, T.reply, T.reply + .3)) * (1 - ease(seg(t, T.back, T.back + .3)));
    if (t > T.reply - .5 && t < T.reply) { // typing dots
      const tb = { cx: 610, cy: 740, cw: 200, ch: 96, s: .72 }; drawBox(tb, ST.rep, ease(seg(t, T.reply - .5, T.reply - .35)));
      for (let i = 0; i < 3; i++) { g.fillStyle = '#9AA0AE'; g.beginPath(); g.arc(610 + (i - 1) * 26, 740 - 6 * Math.max(0, Math.sin(t * 14 - i)), 8, 0, 7); g.fill(); }
    }
    if (ra > 0) { const pr = place(L.rep, ST.rep, 760, 740 + (1 - ra) * 30, .72 * lerp(.9, 1, back(seg(t, T.reply, T.reply + .3))));
      drawBox(pr, ST.rep, ra); drawTok(pr.toks.r, ST.rep, ra); }
    return r;
  }
  if (t < T.sign) return morph(M(L.fr, ST.fr, cx, cy), M(L.cl, ST.cl, cx, cy + 40), seg(t, T.client + .05, T.client + 1.05));
  if (t < T.compare) { const u = seg(t, T.sign, T.sign + .6); const r = morph(M(L.cl, ST.cl, cx, cy + 40), M(L.cl2, ST.cl2, cx, cy + 40), u);
    emailChrome(r.box, r.st, ease((u - .3) / .7), t); return r; }
  // comparison: the friend version returns beside the client version; the meaning words are linked
  const u = seg(t, T.compare, T.compare + .6), out = 1 - ease(seg(t, T.end, T.end + .45));
  const glow = {}; ['din', 'thu', 'sev'].forEach((id, i) => { const p = T.link + i * .5; glow[id] = Math.max(0, 1 - Math.abs(t - p - .12) / .3) ** 1.5 + .25 * seg(t, p + .3, p + .5) * (1 - seg(t, T.end, T.end + .3)); });
  const fr = morph(M(L.fr, ST.fr, -600, cy, .66), M(L.fr, ST.fr, 470, cy, .66), u, { alpha: out, glow });
  const cl = morph(M(L.cl2, ST.cl2, cx, cy + 40), M(L.cl2, ST.cl2, 1380, cy + 10, .68), u, { alpha: out, glow });
  emailChrome(cl.box, cl.st, out, t);
  lastPills = [];
  for (const id of ['din', 'thu', 'sev']) { const a = fr.toks[id], b = cl.toks[id]; if (a && b) lastPills.push([a, ST.fr], [b, ST.cl2]); }
  return { fr, cl };
}
function ending(t) {
  if (t < T.end) return;
  // the six meaning pills travel into the mark
  const lock = 1;
  g.font = '650 104px Inter'; const nw = g.measureText(BRAND.name).width; const total = 150 * lock + 40 + nw;
  const mx = W / 2 - total / 2 + 75, my = 520, nx = mx + 75 + 40;
  if (lastPills) lastPills.forEach(([tk, st], i) => {
    const u = eio(seg(t, T.end + i * .03, T.end + .55 + i * .03)); if (u >= 1) return;
    const tgt = { ax: lerp(tk.ax, mx - 20, u), ay: lerp(tk.ay, my - 10, u), s: lerp(tk.s, .15, u) };
    drawTok({ ...tk, ...tgt }, st, 1 - ease(seg(u, .7, 1)));
  });
  const m = back(seg(t, T.mark, T.mark + .45), 1.4);
  mark(mx, my, Math.max(.001, m), clamp(seg(t, T.mark, T.mark + .15)));
  const na = eout(seg(t, T.mark + .25, T.mark + .6));
  g.save(); g.globalAlpha = na; g.filter = `blur(${((1 - na) * 6).toFixed(1)}px)`; g.fillStyle = C.ink; g.font = '650 104px Inter'; g.textBaseline = 'middle';
  g.fillText(BRAND.name, nx - (1 - na) * 24, my + 4); g.restore();
  const ta = eout(seg(t, T.mark + .6, T.mark + .95));
  g.save(); g.globalAlpha = ta; g.fillStyle = C.muted; g.font = '500 42px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(BRAND.tagline, W / 2, 680 + (1 - ta) * 12); g.restore();
  const ca = eout(seg(t, T.mark + 1.0, T.mark + 1.35));
  g.save(); g.globalAlpha = ca * .9; g.fillStyle = '#9AA0AE'; g.font = '500 24px Inter'; g.textAlign = 'center'; g.fillText(BRAND.note + ' · Original music and sound', W / 2, 1010); g.restore();
}
function background(t) {
  let c = C.bgNeutral;
  c = mixc(c, C.bgFriend, ease(seg(t, T.friend, T.friend + .7)));
  c = mixc(c, C.bgClient, ease(seg(t, T.client, T.client + .7)));
  c = mixc(c, C.bgNeutral, ease(seg(t, T.compare, T.compare + .6)));
  c = mixc(c, C.bgEnd, ease(seg(t, T.end, T.end + .6)));
  g.fillStyle = c; g.fillRect(0, 0, W, H);
  const r = g.createRadialGradient(W / 2, 560, 100, W / 2, 560, 1100); r.addColorStop(0, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, W, H);
}

window.renderFrame = t => {
  g.setTransform(1, 0, 0, 1, 0, 0); g.filter = 'none'; g.globalAlpha = 1; g.textAlign = 'left'; g.direction = 'ltr';
  background(t); headline(t); sourceLine(t); toggle(t);
  messageAt(Math.min(t, T.end + .49));   // past that the cards are fully faded; this keeps the pill positions for the ending
  ending(t);
  return true;
};
window.META = { dur: T.dur, fps: 60 };
window.ready = true;
