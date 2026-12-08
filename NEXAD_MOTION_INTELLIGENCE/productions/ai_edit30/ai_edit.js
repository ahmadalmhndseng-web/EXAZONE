// 30 s vertical explainer: "AI video editing" — hook, question, curiosity gap, 4 steps, answer, CTA.
// Calm, eye-friendly palette (deep slate + cream + soft teal/peach/lavender), 96 BPM grid. Original work.
import * as THREE from 'three';
import { clamp, lerp, easeOutCubic, easeOutQuart, easeInOutCubic, easeOutBack } from '/web/world.js';

for (const w of [600, 700, 800, 900]) for (const [sub, range] of [['arabic', 'U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF, U+200C-200E, U+2010-2011, U+204F, U+2E41'], ['latin', 'U+0000-00FF, U+2000-206F']]) {
  const f = new FontFace('Cairo', `url(/user/node_modules/@fontsource/cairo/files/cairo-${sub}-${w}-normal.woff2)`, { weight: String(w), unicodeRange: range });
  await f.load(); document.fonts.add(f);
}

// palette
const C = {
  bg: '#0f1a22', panel: '#172630', panel2: '#1d303b', line: 'rgba(243,236,224,0.10)',
  cream: '#f3ece0', dim: '#9fb0b8', teal: '#6fd1c1', peach: '#f4b08a', lav: '#a8b3e6', coral: '#e38b7a',
};
const BEAT = 60 / 96;                                    // 0.625 s
// section boundaries (all on the beat grid)
const T = { hook: 0, q: 3.125, cur: 6.25, s1: 9.375, s2: 13.125, s3: 16.875, s4: 20.625, ans: 24.375, cta: 27.5, end: 30 };
export const SECTIONS = T;

const E = (x) => easeOutCubic(clamp(x, 0, 1));
const win = (t, a, b, fin = 0.35, fout = 0.25) => clamp((t - a) / fin, 0, 1) * clamp((b - t) / fout, 0, 1); // fade window

// ---------- 2D helpers (RTL text) ----------
function text(g, s, x, y, { size = 80, w = 800, color = C.cream, a = 1, align = 'center', glow = 0, glowColor = null } = {}) {
  if (a <= 0) return;
  g.save(); g.globalAlpha *= a; g.font = `${w} ${size}px Cairo`; g.direction = 'rtl'; g.textAlign = align; g.textBaseline = 'middle';
  if (glow) { g.shadowColor = glowColor || color; g.shadowBlur = glow; }
  g.fillStyle = color; g.fillText(s, x, y); g.restore();
}
function rr(g, x, y, w, h, r, fill, stroke = null, lw = 2) {
  g.beginPath(); g.roundRect(x, y, w, h, r);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); }
}
function chip(g, s, cx, cy, { size = 40, color = C.teal, bg = 'rgba(111,209,193,0.12)', a = 1 } = {}) {
  g.save(); g.globalAlpha *= a; g.font = `700 ${size}px Cairo`; const w = g.measureText(s).width + size * 1.4, h = size * 1.7;
  rr(g, cx - w / 2, cy - h / 2, w, h, h / 2, bg, color.replace(')', ',0.45)').replace('rgb', 'rgba'), 2);
  g.restore(); text(g, s, cx, cy + size * 0.06, { size, w: 700, color, a });
}
// rising entry for a block: returns [alpha, dy]
const rise = (t, t0, d = 0.45, dist = 60) => { const p = E((t - t0) / d); return [clamp((t - t0) / (d * 0.6), 0, 1), (1 - p) * dist]; };
// words drawn RTL one by one; highlight index hl
function wordsRTL(g, words, cx, cy, size, t, t0, stag, { color = C.cream, hl = -1, hlColor = C.teal, w = 800 } = {}) {
  g.font = `${w} ${size}px Cairo`; const gap = size * 0.3, ws = words.map((x) => g.measureText(x).width);
  const tot = ws.reduce((a, b) => a + b, 0) + gap * (words.length - 1); let xr = cx + tot / 2;
  words.forEach((wd, i) => {
    const [a, dy] = rise(t, t0 + i * stag, 0.3, 26);
    if (a > 0) {
      if (i === hl) rr(g, xr - ws[i] - 14, cy - size * 0.62 + dy, ws[i] + 28, size * 1.24, 16, 'rgba(111,209,193,0.16)');
      text(g, wd, xr - ws[i] / 2, cy + dy, { size, w, color: i === hl ? hlColor : color, a });
    }
    xr -= ws[i] + gap;
  });
}
function card(g, W, cy, h, a) { rr(g, 70, cy - h / 2, W - 140, h, 36, `rgba(23,38,48,${0.92 * a})`, `rgba(243,236,224,${0.10 * a})`, 2); }

// ---------- scenes ----------
function hook(g, W, H, t) {
  const a = win(t, T.hook, T.q, 0.2);
  const [a1, d1] = rise(t, 0.05);
  text(g, 'مونتاج فيديو كامل', W / 2, H * 0.235 + d1, { size: 78, w: 700, color: C.dim, a: a * a1 });
  // time counter rolling 03:00:00 -> 00:03:00
  const p = easeInOutCubic(clamp((t - 0.55) / 1.5, 0, 1));
  const secs = lerp(3 * 3600, 180, p);
  const hh = Math.floor(secs / 3600), mm = Math.floor((secs % 3600) / 60), ss = Math.floor(secs % 60);
  const str = `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
  const done = t > 2.05, pop = done ? 1 + 0.08 * Math.exp(-(t - 2.05) / 0.12) * Math.sin((t - 2.05) * 30) : 1;
  g.save(); g.translate(W / 2, H * 0.45); g.scale(pop, pop);
  g.font = '900 190px Cairo'; g.direction = 'ltr'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.globalAlpha = a * clamp((t - 0.25) / 0.25, 0, 1); g.fillStyle = done ? C.teal : C.cream;
  if (done) { g.shadowColor = 'rgba(111,209,193,0.5)'; g.shadowBlur = 40; }
  g.fillText(str, 0, 0); g.restore();
  // progress ring under counter
  g.save(); g.globalAlpha = a * 0.9; g.lineWidth = 10; g.lineCap = 'round';
  g.strokeStyle = 'rgba(243,236,224,0.10)'; g.beginPath(); g.arc(W / 2, H * 0.45, 330, 0, Math.PI * 2); g.stroke();
  g.strokeStyle = C.teal; g.beginPath(); g.arc(W / 2, H * 0.45, 330, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (1 - p)); g.stroke(); g.restore();
  const [a2, d2] = rise(t, 2.15, 0.4, 50);
  text(g, 'في 3 دقائق فقط؟', W / 2, H * 0.665 + d2, { size: 112, w: 900, color: C.peach, a: a * a2 });
}

function question(g, W, H, t) {
  const lt = t - T.q, a = win(t, T.q, T.cur);
  // soft giant question mark behind
  const qa = a * 0.16 * E(lt / 0.6), qs = 1 + 0.04 * Math.sin(lt * 2.4);
  g.save(); g.translate(W / 2, H * 0.44); g.scale(qs, qs); g.font = '900 900px Cairo'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.globalAlpha = qa; g.fillStyle = C.lav; g.fillText('؟', 0, 0); g.restore();
  const [a1, d1] = rise(t, T.q + 0.1);
  text(g, 'هل يستطيع', W / 2, H * 0.36 + d1, { size: 96, w: 700, color: C.cream, a: a * a1 });
  const [a2, d2] = rise(t, T.q + 0.45);
  text(g, 'الذكاء الاصطناعي', W / 2, H * 0.44 + d2, { size: 118, w: 900, color: C.teal, a: a * a2, glow: 30, glowColor: 'rgba(111,209,193,0.35)' });
  const [a3, d3] = rise(t, T.q + 0.85);
  text(g, 'أن يمنتج فيديو كاملاً؟', W / 2, H * 0.52 + d3, { size: 96, w: 700, color: C.cream, a: a * a3 });
}

function curiosity(g, W, H, t) {
  const lt = t - T.cur, a = win(t, T.cur, T.s1);
  const [a1, d1] = rise(t, T.cur + 0.1);
  text(g, 'الجواب ليس كما تتوقع', W / 2, H * 0.34 + d1, { size: 96, w: 900, color: C.cream, a: a * a1 });
  // locked teaser card: blurred bars + lock
  const [a2, d2] = rise(t, T.cur + 0.5, 0.5, 80);
  const cy = H * 0.5 + d2; card(g, W, cy, 360, a * a2);
  for (let i = 0; i < 4; i++) rr(g, 170 + (i % 2) * 120, cy - 120 + i * 62, W - 340 - (i % 2) * 240 - i * 40, 26, 13, `rgba(168,179,230,${0.18 * a * a2})`);
  const lp = 1 + 0.06 * Math.sin(lt * 5);
  g.save(); g.globalAlpha = a * a2; g.translate(W / 2, cy); g.scale(lp, lp);
  rr(g, -70, -40, 140, 110, 22, C.peach); g.lineWidth = 16; g.strokeStyle = C.peach; g.beginPath(); g.arc(0, -40, 46, Math.PI, 0); g.stroke();
  g.fillStyle = C.bg; g.beginPath(); g.arc(0, 8, 14, 0, Math.PI * 2); g.fill(); g.fillRect(-6, 8, 12, 32); g.restore();
  const [a3] = rise(t, T.cur + 1.2);
  chip(g, 'تابع حتى النهاية', W / 2, H * 0.67 + 8 * Math.sin(lt * 6), { size: 46, color: C.peach, bg: 'rgba(244,176,138,0.12)', a: a * a3 });
}

function stepHeader(g, W, H, t, t0, t1, n, title) {
  const a = win(t, t0, t1);
  const [a1, d1] = rise(t, t0 + 0.05, 0.4, 40);
  chip(g, `الخطوة ${n} من 4`, W / 2, H * 0.2 + d1, { size: 40, a: a * a1 });
  const [a2, d2] = rise(t, t0 + 0.2, 0.45, 50);
  text(g, title, W / 2, H * 0.29 + d2, { size: 92, w: 900, color: C.cream, a: a * a2 });
  return a;
}

function step1(g, W, H, t) {   // removes silences and mistakes
  const t0 = T.s1, lt = t - t0, a = stepHeader(g, W, H, t, t0, T.s2, 1, 'يحذف الصمت والأخطاء');
  const [ac, dc] = rise(t, t0 + 0.35, 0.5, 80); const cy = H * 0.52 + dc; card(g, W, cy, 520, a * ac);
  const al = a * ac;
  // timeline (RTL: starts on the right)
  const clips = [[150, 'k'], [70, 'g'], [120, 'k'], [90, 'm'], [140, 'k'], [60, 'g'], [110, 'k']];
  const close = easeInOutCubic(clamp((lt - 1.4) / 0.8, 0, 1));
  let x = W - 130; const y = cy - 40;
  for (const [w, kind] of clips) {
    const cut = kind !== 'k'; const ww = cut ? w * (1 - close) : w;
    if (ww > 1) {
      const col = cut ? (kind === 'g' ? 'rgba(227,139,122,0.55)' : 'rgba(244,176,138,0.55)') : 'rgba(111,209,193,0.75)';
      rr(g, x - ww, y - 50, ww - 6, 100, 14, col.replace(/[\d.]+\)$/, `${(+col.match(/[\d.]+\)$/)[0].slice(0, -1)) * al})`));
      if (cut && close < 0.4) text(g, kind === 'g' ? 'صمت' : 'خطأ', x - ww / 2 - 3, y, { size: 30, w: 700, color: C.bg, a: al * (1 - close * 2.5) });
      if (!cut) for (let k = 0; k < 6; k++) rr(g, x - ww + 12 + k * (ww - 30) / 6, y - 12 - 18 * Math.abs(Math.sin(k * 1.7 + w)), 8, 24 + 36 * Math.abs(Math.sin(k * 1.7 + w)), 4, `rgba(15,26,34,${0.45 * al})`);
    }
    x -= ww;
  }
  // playhead
  const ph = W - 130 - (W - 260) * clamp((lt - 0.6) / 2.6, 0, 1);
  g.save(); g.globalAlpha = al; g.fillStyle = C.cream; g.fillRect(ph - 2, y - 80, 4, 160); g.beginPath(); g.arc(ph, y - 84, 10, 0, 7); g.fill(); g.restore();
  // length readout
  const len = lerp(12.4, 8.1, close).toFixed(1);
  text(g, `المدة: ${len} ث`, W / 2, cy + 130, { size: 52, w: 700, color: close > 0.98 ? C.teal : C.dim, a: al });
  text(g, 'تلقائياً، بدون قص يدوي', W / 2, cy + 200, { size: 40, w: 600, color: C.dim, a: al * clamp((lt - 2.2) / 0.4, 0, 1) });
}

function step2(g, W, H, t) {   // auto captions
  const t0 = T.s2, lt = t - t0, a = stepHeader(g, W, H, t, t0, T.s3, 2, 'يكتب الترجمة تلقائياً');
  const [ac, dc] = rise(t, t0 + 0.35, 0.5, 80); const cy = H * 0.53 + dc, al = a * ac;
  // phone-like video frame
  const fw = 560, fh = 700; rr(g, W / 2 - fw / 2, cy - fh / 2, fw, fh, 40, `rgba(29,48,59,${al})`, `rgba(243,236,224,${0.12 * al})`, 2);
  const gr = g.createLinearGradient(0, cy - fh / 2, 0, cy + fh / 2); gr.addColorStop(0, `rgba(168,179,230,${0.22 * al})`); gr.addColorStop(1, `rgba(111,209,193,${0.10 * al})`);
  rr(g, W / 2 - fw / 2 + 14, cy - fh / 2 + 14, fw - 28, fh - 28, 30, gr);
  // speaker silhouette
  g.save(); g.globalAlpha = al * 0.85; g.fillStyle = 'rgba(243,236,224,0.20)';
  g.beginPath(); g.arc(W / 2, cy - 90, 90, 0, 7); g.fill(); g.beginPath(); g.ellipse(W / 2, cy + 120, 190, 140, 0, Math.PI, 0); g.fill(); g.restore();
  // captions word by word, current word highlighted
  const words = ['المونتاج', 'صار', 'أسهل', 'بكثير'];
  const st = t0 + 0.9, stag = 0.42, cur = Math.min(words.length - 1, Math.floor((t - st) / stag));
  rr(g, W / 2 - 250, cy + 205, 500, 100, 22, `rgba(15,26,34,${0.6 * al * clamp((t - st) / 0.2, 0, 1)})`);
  g.save(); g.globalAlpha = al; wordsRTL(g, words, W / 2, cy + 255, 50, t, st, stag, { hl: cur, w: 800 }); g.restore();
  text(g, 'كلمة بكلمة، ومتزامنة مع الصوت', W / 2, cy + 420, { size: 40, w: 600, color: C.dim, a: al * clamp((lt - 2.6) / 0.4, 0, 1) });
}

function step3(g, W, H, t) {   // picks the best takes
  const t0 = T.s3, lt = t - t0, a = stepHeader(g, W, H, t, t0, T.s4, 3, 'يختار أفضل اللقطات');
  const [ac, dc] = rise(t, t0 + 0.35, 0.5, 80); const cy = H * 0.53 + dc, al = a * ac;
  const scores = [62, 91, 48, 77, 85, 55], tints = [C.lav, C.teal, C.peach, C.lav, C.peach, C.teal];
  const tw = 270, th = 300, gx = 30, gy = 40, x0 = W / 2 + (tw * 3 + gx * 2) / 2, y0 = cy - th - gy / 2;
  const scan = clamp((lt - 0.8) / 1.4, 0, 1), pick = E((lt - 2.3) / 0.4);
  scores.forEach((s, i) => {
    const c = i % 3, r = Math.floor(i / 3), x = x0 - (c + 1) * tw - c * gx, y = y0 + r * (th + gy);
    const best = s === 91, dim = best ? 1 : 1 - 0.55 * pick;
    const [ai, di] = rise(t, t0 + 0.45 + i * 0.07, 0.4, 40);
    g.save(); g.globalAlpha = al * ai * dim;
    rr(g, x, y + di, tw, th, 24, 'rgba(29,48,59,1)');
    const gr = g.createLinearGradient(x, y, x + tw, y + th); gr.addColorStop(0, tints[i] + '55'); gr.addColorStop(1, 'rgba(15,26,34,0.2)');
    rr(g, x + 10, y + di + 10, tw - 20, th - 90, 18, gr);
    g.fillStyle = 'rgba(243,236,224,0.18)'; g.beginPath(); g.arc(x + tw / 2, y + di + 105, 42, 0, 7); g.fill();
    g.restore();
    // score appears when the scan passes this row/column
    const shown = scan > (i + 1) / 7;
    if (shown) {
      const sa = al * dim * clamp((scan - (i + 1) / 7) * 10, 0, 1);
      text(g, String(s), x + tw / 2, y + di + th - 42, { size: 54, w: 900, color: best ? C.teal : C.cream, a: sa, align: 'center' });
    }
    if (best && pick > 0) {
      rr(g, x - 6, y + di - 6, tw + 12, th + 12, 28, null, `rgba(111,209,193,${al * pick})`, 6);
      chip(g, 'الأفضل', x + tw / 2, y + di - 6, { size: 34, color: C.teal, bg: 'rgba(15,26,34,0.95)', a: al * pick });
    }
  });
  // scan line sweeping right -> left
  if (scan > 0 && scan < 1) {
    const sx = x0 - (tw * 3 + gx * 2) * scan;
    const gr = g.createLinearGradient(sx - 60, 0, sx + 60, 0); gr.addColorStop(0, 'rgba(111,209,193,0)'); gr.addColorStop(0.5, `rgba(111,209,193,${0.5 * al})`); gr.addColorStop(1, 'rgba(111,209,193,0)');
    g.fillStyle = gr; g.fillRect(sx - 60, y0 - 20, 120, th * 2 + gy + 40);
  }
}

function step4(g, W, H, t) {   // cuts on the beat
  const t0 = T.s4, lt = t - t0, a = stepHeader(g, W, H, t, t0, T.ans, 4, 'يضبط القطع على الإيقاع');
  const [ac, dc] = rise(t, t0 + 0.35, 0.5, 80); const cy = H * 0.52 + dc, al = a * ac; card(g, W, cy, 520, al);
  // waveform: bars, beats every 6th bar are tall
  const n = 42, bw = (W - 260) / n, beats = [];
  for (let i = 0; i < n; i++) {
    const beat = i % 6 === 2, x = W - 130 - (i + 1) * bw;
    const hgt = beat ? 210 : 40 + 70 * Math.abs(Math.sin(i * 1.3) * Math.cos(i * 0.7));
    const pulse = beat ? 1 + 0.12 * Math.exp(-((t * 96 / 60) % 1) * 4) : 1;
    if (beat) beats.push(x + bw / 2);
    rr(g, x + 3, cy - 30 - (hgt * pulse) / 2, bw - 6, hgt * pulse, 6, beat ? `rgba(244,176,138,${0.85 * al})` : `rgba(168,179,230,${0.40 * al})`);
  }
  // cut markers start off-beat and snap onto beats
  const snap = easeOutBack(clamp((lt - 1.3) / 0.6, 0, 1), 2.0);
  beats.forEach((bx, k) => {
    const off = [38, -52, 44, -30, 56, -40, 30][k % 7];
    const x = bx + off * (1 - snap), ok = snap > 0.98;
    g.save(); g.globalAlpha = al; g.fillStyle = ok ? C.teal : C.cream; g.fillRect(x - 3, cy - 190, 6, 320);
    g.beginPath(); g.moveTo(x - 16, cy - 206); g.lineTo(x + 16, cy - 206); g.lineTo(x, cy - 184); g.fill(); g.restore();
  });
  text(g, snap > 0.98 ? 'كل قطع على الإيقاع' : 'القطع خارج الإيقاع', W / 2, cy + 190, { size: 46, w: 700, color: snap > 0.98 ? C.teal : C.dim, a: al });
}

function answer(g, W, H, t) {
  const a = win(t, T.ans, T.cta);
  const [a0, d0] = rise(t, T.ans + 0.1);
  chip(g, 'الجواب', W / 2, H * 0.3 + d0, { size: 42, color: C.lav, bg: 'rgba(168,179,230,0.12)', a: a * a0 });
  const [a1, d1] = rise(t, T.ans + 0.4);
  text(g, 'الذكاء الاصطناعي', W / 2, H * 0.4 + d1, { size: 104, w: 900, color: C.teal, a: a * a1 });
  const [a2, d2] = rise(t, T.ans + 0.75);
  text(g, 'لا يستبدلك...', W / 2, H * 0.47 + d2, { size: 96, w: 800, color: C.cream, a: a * a2 });
  const [a3, d3] = rise(t, T.ans + 1.5);
  text(g, 'بل يمنحك وقتاً', W / 2, H * 0.57 + d3, { size: 96, w: 800, color: C.cream, a: a * a3 });
  const [a4, d4] = rise(t, T.ans + 1.9);
  text(g, 'لتُبدع', W / 2, H * 0.645 + d4, { size: 140, w: 900, color: C.peach, a: a * a4, glow: 40, glowColor: 'rgba(244,176,138,0.4)' });
}

function cta(g, W, H, t) {
  const lt = t - T.cta, a = clamp(lt / 0.35, 0, 1);
  const [a1, d1] = rise(t, T.cta + 0.05);
  text(g, 'جرّبه في فيديوك القادم', W / 2, H * 0.42 + d1, { size: 92, w: 900, color: C.cream, a: a * a1 });
  const [a2, d2] = rise(t, T.cta + 0.45);
  chip(g, 'احفظ الفيديو', W / 2 + 190, H * 0.53 + d2, { size: 46, color: C.teal, a: a * a2 });
  chip(g, 'تابع للمزيد', W / 2 - 190, H * 0.53 + d2, { size: 46, color: C.peach, bg: 'rgba(244,176,138,0.12)', a: a * a2 });
}

// ---------- shot ----------
function softSprite() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function rng(seed) { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }
const BGS = [[0, 0x0f1a22], [T.s1, 0x0f1f24], [T.ans, 0x171a26], [T.end, 0x171a26]];
function bgAt(t) { let i = 0; while (i < BGS.length - 2 && t > BGS[i + 1][0]) i++; const [ta, ca] = BGS[i], [tb, cb] = BGS[i + 1]; return new THREE.Color(ca).lerp(new THREE.Color(cb), easeInOutCubic(clamp((t - ta) / 1.2, 0, 1)) * (t > ta ? 1 : 0)); }

const ai_edit30 = (() => {
  const S = {};
  return {
    duration: 30, samples: 6, clear: 0x0f1a22, fonts: ['800 100px Cairo'],
    build({ scene, camera }) {
      scene.background = new THREE.Color(C.bg);
      const tex = softSprite(), r = rng(3), cols = [0x6fd1c1, 0xa8b3e6, 0x6fd1c1];
      S.sprites = [];
      for (let i = 0; i < 70; i++) {
        const m = new THREE.SpriteMaterial({ map: tex, color: cols[i % 3], transparent: true, opacity: 0.04 + r() * 0.09, depthWrite: false });
        const s = new THREE.Sprite(m); const z = -4 - r() * 26, sc = 0.6 + r() * 2.8;
        s.position.set((r() - 0.5) * 18, (r() - 0.5) * 30, z); s.scale.setScalar(sc);
        s.userData = { base: s.position.clone(), ph: r() * 6.28, sp: 0.2 + r() * 0.4 }; scene.add(s); S.sprites.push(s);
      }
      camera.fov = 50; camera.position.set(0, 0, 6); camera.updateProjectionMatrix();
    },
    update(t, { scene, camera }) {
      camera.position.set(0.4 * Math.sin(t * 0.15), -t * 0.12, 6); camera.lookAt(0.2 * Math.sin(t * 0.1), -t * 0.12, 0);
      for (const s of S.sprites) { const u = s.userData; s.position.set(u.base.x + 0.5 * Math.sin(t * u.sp + u.ph), u.base.y + 0.4 * Math.cos(t * u.sp * 0.8 + u.ph), u.base.z); }
      scene.background.copy(bgAt(t));
    },
    overlay(g, t, W0, H0) {
      g.save(); g.scale(W0 / 1080, H0 / 1920); const W = 1080, H = 1920;   // layout in 1080x1920 units
      if (t < T.q + 0.25) hook(g, W, H, t);
      if (t > T.q - 0.05 && t < T.cur + 0.25) question(g, W, H, t);
      if (t > T.cur - 0.05 && t < T.s1 + 0.25) curiosity(g, W, H, t);
      if (t > T.s1 - 0.05 && t < T.s2 + 0.25) step1(g, W, H, t);
      if (t > T.s2 - 0.05 && t < T.s3 + 0.25) step2(g, W, H, t);
      if (t > T.s3 - 0.05 && t < T.s4 + 0.25) step3(g, W, H, t);
      if (t > T.s4 - 0.05 && t < T.ans + 0.25) step4(g, W, H, t);
      if (t > T.ans - 0.05 && t < T.cta + 0.25) answer(g, W, H, t);
      if (t > T.cta - 0.05) cta(g, W, H, t);
      // story progress bar (top) and small brand-free title
      g.fillStyle = 'rgba(243,236,224,0.10)'; rr(g, 80, 90, W - 160, 8, 4, 'rgba(243,236,224,0.10)');
      rr(g, W - 80 - (W - 160) * (t / 30), 90, (W - 160) * (t / 30), 8, 4, C.teal);
      text(g, 'مونتاج بالذكاء الاصطناعي', W / 2, 150, { size: 34, w: 600, color: C.dim, a: 0.85 });
      // soft vignette + fade out
      const v = g.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.8); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(5,10,14,0.45)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
      const fo = clamp((t - 29.6) / 0.4, 0, 1); if (fo > 0) { g.fillStyle = `rgba(15,26,34,${fo})`; g.fillRect(0, 0, W, H); }
      g.restore();
    },
    meta(t) { const k = Object.entries(T).filter(([, v]) => v <= t).pop(); return { section: k ? k[0] : 'hook' }; },
  };
})();

export const SHOTS = { ai_edit30 };
