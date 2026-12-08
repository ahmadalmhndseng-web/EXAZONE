// 15 s vertical hype reel: short Arabic phrases on a 128 BPM grid (one phrase every 2 beats = 0.9375 s)
// over a light-streak tunnel whose speed kicks on every phrase. Original text, no third-party assets.
import * as THREE from 'three';
import { clamp, lerp, easeOutCubic, easeOutQuart, easeOutBack } from '/web/world.js';

const ff = new FontFace('Cairo', 'url(/user/node_modules/@fontsource/cairo/files/cairo-arabic-900-normal.woff2)', { weight: '900' });
await ff.load(); document.fonts.add(ff);
const ff8 = new FontFace('Cairo', 'url(/user/node_modules/@fontsource/cairo/files/cairo-arabic-800-normal.woff2)', { weight: '800' });
await ff8.load(); document.fonts.add(ff8);

export const BPM = 128, BEAT = 60 / BPM, STEP = 2 * BEAT;           // 0.46875 s, 0.9375 s
const ACC = '#ff6a1a', GOLD = '#ffc24a';
// [text, entry style, accent words, flash background]
const LINES = [
  ['ابدأ', 'punch', [], false],
  ['الآن', 'punch', ['الآن'], true],
  ['لا|تنتظر', 'words', [], false],
  ['الظروف|المثالية', 'slide', [], false],
  ['لن|تأتي', 'drop', [], false],
  ['اصنعها', 'punch', ['اصنعها'], true],
  ['بنفسك', 'slide', [], false],
  ['كل|يوم', 'words', [], false],
  ['خطوة', 'punch', ['خطوة'], false],
  ['أقرب', 'drop', [], true],
  ['تعبك|اليوم', 'words', [], false],
  ['نجاحك|غداً', 'slide', ['نجاحك'], false],
  ['أنت|قادر', 'words', ['قادر'], false],
  ['أكثر|مما تظن', 'drop', [], false],
];
const T_FINAL = LINES.length * STEP;                                   // 13.125 s
export const HITS = [...LINES.map((_, i) => i * STEP), T_FINAL];

function rng(seed) { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }
const decay = (t, t0, tau) => (t < t0 ? 0 : Math.exp(-(t - t0) / tau));

// camera travel: base speed + exponential boosts at every hit (analytic integral -> pure function of t)
const BASE = 16, BOOST = 38, TAU = 0.22;
const travel = (t) => BASE * t + HITS.reduce((s, h, i) => s + (t > h ? (i === HITS.length - 1 ? 2.2 : 1) * BOOST * TAU * (1 - Math.exp(-(t - h) / TAU)) : 0), 0);
// damped kick (roll / zoom punch) summed over hits
const kick = (t, w = 22, z = 0.35) => HITS.reduce((s, h, i) => {
  if (t < h) return s; const x = t - h; return s + (i % 2 ? -1 : 1) * Math.exp(-z * w * x) * Math.sin(w * x);
}, 0);

function fitFont(g, text, maxW, size) {
  g.font = `900 ${size}px Cairo`; const w = g.measureText(text).width;
  return w > maxW ? Math.floor(size * maxW / w) : size;
}

// draw one phrase: lines stacked top to bottom ('|' separates lines), each line fitted to the width
function drawPhrase(g, W, H, line, lt, flash) {
  const [text, style, accents] = line;
  const lines = text.split('|');
  const sizes = lines.map((l) => fitFont(g, l, W * 0.84, lines.length > 1 ? 250 : 330));
  const size = Math.min(...sizes);                                   // same size for all lines
  const lh = size * 1.08, y0 = H * 0.47 - (lh * (lines.length - 1)) / 2;
  const ex = clamp((lt - (STEP - 0.07)) / 0.07, 0, 1);              // exit: last 70 ms
  lines.forEach((l, i) => {
    const d = style === 'words' ? i * BEAT * 0.5 : 0;              // line by line on the half beat
    const p = lt - d; if (p < 0) return;
    let s = 1, a = clamp(p / 0.05, 0, 1), dx = 0, dy = 0, sk = 0;
    if (style === 'punch' || style === 'words') s = lerp(1.6, 1, easeOutCubic(p / 0.16));
    if (style === 'slide') { const e = easeOutQuart((p - i * 0.06) / 0.2); dx = (1 - e) * W * (i % 2 ? -0.8 : 0.8); sk = (1 - e) * (i % 2 ? 0.3 : -0.3); a *= e > 0 ? 1 : 0; }
    if (style === 'drop') dy = (1 - easeOutBack((p - i * 0.05) / 0.24, 2.2)) * -H * 0.25;
    s *= 1 + 0.025 * p + 0.18 * ex; a *= 1 - ex;
    g.save(); g.globalAlpha = a; g.translate(W / 2 + dx, y0 + i * lh + dy); g.transform(1, 0, sk, 1, 0, 0); g.scale(s, s);
    g.font = `900 ${size}px Cairo`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.direction = 'rtl';
    const acc = accents.includes(l);
    g.fillStyle = flash ? '#14100c' : acc ? ACC : '#ffffff';
    if (!flash) { g.shadowColor = acc ? 'rgba(255,106,26,0.75)' : 'rgba(0,0,0,0.6)'; g.shadowBlur = acc ? 50 : 30; }
    g.fillText(l, 0, 0); g.restore();
  });
}

const hype15 = (() => {
  const S = {};
  return {
    duration: 15, samples: 8, clear: 0x07080b, overlayGain: 1.0,
    fonts: ['900 100px Cairo', '800 100px Cairo'],
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x07080b); scene.fog = new THREE.Fog(0x07080b, 30, 140);
      const r = rng(11), N = 1400;
      const geo = new THREE.BoxGeometry(1, 1, 1);
      const cols = [0xffffff, 0xffc24a, 0xff6a1a, 0x6f8cff, 0xffffff];
      for (const [ci, c] of cols.entries()) {
        const mesh = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(ci === 3 ? 0.8 : 1.6) }), N / cols.length);
        const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3();
        for (let i = 0; i < N / cols.length; i++) {
          const ang = r() * Math.PI * 2, rad = 3.2 + r() * r() * 9;
          p.set(Math.cos(ang) * rad, Math.sin(ang) * rad * 1.5, -r() * 700 + 10);
          const th = 0.025 + r() * 0.05; sc.set(th, th, 2 + r() * 9); m.compose(p, q, sc); mesh.setMatrixAt(i, m);
        }
        scene.add(mesh);
      }
      S.cam = camera; camera.fov = 62; camera.updateProjectionMatrix();
    },
    update(t, { scene, camera }) {
      camera.position.set(0.25 * Math.sin(t * 0.9), 0.35 * Math.sin(t * 0.7), -travel(t));
      camera.rotation.set(0, 0, 0.05 * kick(t) + 0.08 * Math.sin(t * 0.4));
      camera.fov = 62 - 7 * HITS.reduce((s, h) => s + decay(t, h, 0.12), 0) + 10 * clamp((t - T_FINAL) / 1.6, 0, 1) ** 2;
      camera.updateProjectionMatrix();
      const i = Math.min(LINES.length, Math.floor(t / STEP));
      const flash = i < LINES.length && LINES[i][3];
      const f = flash ? 1 - 0.3 * clamp((t - i * STEP) / STEP, 0, 1) : 0, ff2 = decay(t, T_FINAL, 0.35); // orange held for the whole phrase
      const c = new THREE.Color(0x07080b).lerp(new THREE.Color(ACC), Math.max(f * 0.95, ff2));
      scene.background.copy(c); scene.fog.color.copy(c);
    },
    overlay(g, t, W, H) {
      const i = Math.floor(t / STEP);
      // shock ring at each hit
      for (const h of HITS) {
        const x = t - h; if (x < 0 || x > 0.45) continue;
        const e = easeOutCubic(x / 0.45);
        g.beginPath(); g.arc(W / 2, H / 2, 80 + e * W * 0.75, 0, Math.PI * 2);
        g.lineWidth = 14 * (1 - e) + 1; g.strokeStyle = `rgba(255,194,74,${0.55 * (1 - e)})`; g.stroke();
      }
      if (t < T_FINAL) {
        const flash = LINES[i][3];                                    // dark text for the whole flash phrase
        drawPhrase(g, W, H, LINES[i], t - i * STEP, flash);
      } else {
        const lt = t - T_FINAL;
        const s = lerp(2.4, 1, easeOutBack(lt / 0.3, 1.8)) * (1 + 0.05 * lt);
        const sz = fitFont(g, 'انطلق!', W * 0.8, 330);
        g.save(); g.translate(W / 2, H * 0.47); g.scale(s, s); g.globalAlpha = clamp(lt / 0.05, 0, 1);
        g.font = `900 ${sz}px Cairo`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.direction = 'rtl';
        const dark = lt < 0.5; g.fillStyle = dark ? '#14100c' : '#ffffff';
        if (!dark) { g.shadowColor = 'rgba(255,106,26,0.9)'; g.shadowBlur = 70; }
        g.fillText('انطلق!', 0, 0); g.restore();
        // gold underline sweeping in from the right
        const u = easeOutQuart((lt - 0.25) / 0.4);
        if (u > 0) { g.fillStyle = GOLD; const w = W * 0.5 * u; g.fillRect(W / 2 + W * 0.25 - w, H * 0.47 + sz * 0.62, w, 14); }
      }
      // beat ticks: progress bar of 16 segments at the bottom
      for (let k = 0; k < 15; k++) {
        const on = t >= k * STEP; g.fillStyle = on ? (k === 14 ? GOLD : 'rgba(255,255,255,0.85)') : 'rgba(255,255,255,0.18)';
        const bw = (W * 0.7) / 15; g.fillRect(W * 0.85 - (k + 1) * bw + 4, H * 0.9, bw - 8, 8);
      }
      // vignette
      const v = g.createRadialGradient(W / 2, H / 2, H * 0.25, W / 2, H / 2, H * 0.75);
      v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.55)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
      // fade out last 0.3 s
      const fo = clamp((t - 14.7) / 0.3, 0, 1); if (fo > 0) { g.fillStyle = `rgba(0,0,0,${fo})`; g.fillRect(0, 0, W, H); }
    },
    meta(t) { const i = Math.floor(t / STEP); return { line: i < LINES.length ? LINES[i][0].replace('|', ' ') : 'انطلق!', speed: +((travel(t + 1e-3) - travel(t - 1e-3)) / 2e-3).toFixed(3) }; },
  };
})();

export const SHOTS = { hype15 };
