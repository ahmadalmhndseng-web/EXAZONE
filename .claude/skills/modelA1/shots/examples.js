// The five production tests. Each: duration, samples (motion-blur sub-frames),
// build(ctx), update(t, ctx), optional overlay(ctx2d, t, W, H) and meta(t, camera).
import * as THREE from 'three';
import { clamp, lerp, smoother, ramp, easeOutCubic, easeInCubic, easeInOutCubic, easeOutBack, keyed,
  floor, keyLight, product, pedestal, textPlane } from '/web/world.js';

function rng(seed) { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

function softSprite(color) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, color); gr.addColorStop(0.55, color.replace(/[\d.]+\)$/, '0.35)')); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// ---------------------------------------------------------------- 1. CAMERA
// Wide establishing shot -> continuous spiral approach -> smooth orbit -> ease to a hero angle.
const camera_orbit = (() => {
  const S = {};
  const sweep = 1.62 * Math.PI, th0 = -0.35;
  // orbit angular-velocity profile: smooth start (2.4-4.8 s) overlapping the approach, smooth stop (8.0-10.0 s)
  const vel = (t) => ramp(t, 2.4, 4.8) * (1 - ramp(t, 8.0, 10.0));
  const dt = 1 / 2000, T = 10.5, cum = [0];
  for (let i = 1; i <= T / dt; i++) cum.push(cum[i - 1] + vel(i * dt) * dt);
  const total = cum[cum.length - 1];
  const theta = (t) => th0 + sweep * cum[Math.round(clamp(t, 0, T) / dt)] / total;
  return {
    duration: 10.5, samples: 8, clear: 0x0b0d10,
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x0b0d10); scene.fog = new THREE.Fog(0x0b0d10, 22, 60);
      floor(scene); keyLight(scene, { pos: [6, 11, 7], extent: 12 });
      const rim = new THREE.DirectionalLight(0x8fb8ff, 1.4); rim.position.set(-6, 5, -8); scene.add(rim);
      const warm = new THREE.PointLight(0xffa860, 18, 14); warm.position.set(3, 3.2, 3.5); scene.add(warm);
      S.ped = pedestal(); scene.add(S.ped);
      S.prod = product(); S.prod.position.y = 1.0; scene.add(S.prod);
      const colMat = new THREE.MeshStandardMaterial({ color: 0x3a3530, roughness: 0.6 });
      const capMat = new THREE.MeshStandardMaterial({ color: 0xc9a25a, metalness: 1, roughness: 0.3 });
      for (let k = 0; k < 14; k++) {
        const a = (k + 0.5) * 2 * Math.PI / 14;
        const c = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.32, 6, 32), colMat);
        c.position.set(9 * Math.sin(a), 3, 9 * Math.cos(a)); c.castShadow = true; c.receiveShadow = true; scene.add(c);
        const cp = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.12, 32), capMat);
        cp.position.set(c.position.x, 6.06, c.position.z); scene.add(cp);
      }
      const ring = new THREE.Mesh(new THREE.TorusGeometry(5.6, 0.035, 8, 160), capMat);
      ring.rotation.x = Math.PI / 2; ring.position.y = 0.02; scene.add(ring);
      camera.fov = 38; camera.updateProjectionMatrix();
    },
    update(t, { camera }) {
      const a = ramp(t, 0.4, 5.4);
      const r = lerp(15.5, 4.3, a), h = lerp(6.0, 2.15, ramp(t, 0.4, 5.6)), th = theta(t);
      camera.position.set(r * Math.sin(th), h, r * Math.cos(th));
      camera.lookAt(0, lerp(1.2, 1.78, a), 0);
    },
    meta(t) { return { radius: +lerp(15.5, 4.3, ramp(t, 0.4, 5.4)).toFixed(4), theta_deg: +(theta(t) * 180 / Math.PI).toFixed(3) }; },
  };
})();

// ---------------------------------------------------------------- 2. TRANSITIONS
// Three zones in one continuous world. A->B: lateral truck behind foreground pillars (occlusion wipe).
// B->C: push through a gap and a portal ring. One unbroken C1 camera path: zero cuts.
const transitions = (() => {
  const S = {};
  const P = [
    { t: 0.0, v: [-2.6, 2.7, 8.4] }, { t: 2.4, v: [0.9, 2.3, 7.3], k: 0.5 }, { t: 5.2, v: [19.2, 2.3, 7.4], k: 0.5 },
    { t: 7.6, v: [21.2, 2.1, 6.4], k: 0.6 }, { t: 10.4, v: [20.0, 2.15, -5.0], k: 0.8 }, { t: 13.2, v: [20.0, 2.0, -9.4] }, { t: 14.0, v: [20.0, 2.0, -9.6] }];
  const G = [
    { t: 0.0, v: [-0.2, 1.6, 0] }, { t: 2.4, v: [0.2, 1.7, 0], k: 0.5 }, { t: 5.2, v: [19.7, 1.85, 0], k: 0.5 },
    { t: 7.6, v: [20.1, 1.9, 0], k: 0.6 }, { t: 10.4, v: [20.0, 2.1, -16], k: 0.8 }, { t: 13.2, v: [20.0, 2.6, -16] }, { t: 14.0, v: [20.0, 2.6, -16] }];
  const zone = (t) => (t < 3.8 ? 'A' : t < 9.2 ? 'B' : 'C');
  return {
    duration: 14, samples: 8, clear: 0x0c0e12,
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x0c0e12); scene.fog = new THREE.Fog(0x0c0e12, 18, 55);
      floor(scene); keyLight(scene, { pos: [22, 20, 12], target: [10, 0, -8], extent: 24, mapSize: 4096, intensity: 2.2 });
      const warm = new THREE.PointLight(0xffa860, 30, 16); warm.position.set(-2, 4, 3); scene.add(warm);
      const cool = new THREE.PointLight(0x5fd4ff, 34, 16); cool.position.set(20, 4.5, 3); scene.add(cool);
      const neutral = new THREE.SpotLight(0xfff4e6, 90, 30, 0.6, 0.5); neutral.position.set(23, 9, -9); neutral.target.position.set(20, 1, -16); scene.add(neutral, neutral.target);
      // zone A: hero product
      const pa = pedestal(); scene.add(pa); const A = product(); A.position.y = 1.0; scene.add(A);
      // foreground pillars between A and B (motivated occlusion wipe)
      const dark = new THREE.MeshStandardMaterial({ color: 0x1b1d21, roughness: 0.5 });
      for (const x of [8.5, 11.0, 13.5]) { const p = new THREE.Mesh(new THREE.BoxGeometry(1.3, 7, 1.3), dark); p.position.set(x, 3.5, 4.2); p.castShadow = true; scene.add(p); }
      // zone B: three "ingredient" forms
      const teal = new THREE.MeshPhysicalMaterial({ color: 0x2bb3a6, roughness: 0.15, clearcoat: 1 });
      const gold = new THREE.MeshStandardMaterial({ color: 0xc9a25a, metalness: 1, roughness: 0.25 });
      const pearl = new THREE.MeshPhysicalMaterial({ color: 0xf1ece4, roughness: 0.3, sheen: 1, clearcoat: 0.6 });
      S.b1 = new THREE.Mesh(new THREE.IcosahedronGeometry(0.7, 1), teal); S.b1.position.set(17.4, 1.7, 0);
      S.b2 = new THREE.Mesh(new THREE.TorusKnotGeometry(0.45, 0.15, 160, 24), gold); S.b2.position.set(22.6, 1.7, 0);
      S.b3 = new THREE.Mesh(new THREE.SphereGeometry(0.5, 64, 32), pearl); S.b3.position.set(20, 4.4, 1.2);
      for (const m of [S.b1, S.b2, S.b3]) { m.castShadow = true; scene.add(m); }
      for (const x of [17.4, 22.6]) { const pl = pedestal(0.55, 0.8); pl.position.set(x, 0, 0); scene.add(pl); }
      // portal ring between B and C
      // partition wall with a doorway: zone C stays hidden until the camera passes through the portal ring
      const wallMat = new THREE.MeshStandardMaterial({ color: 0x1c1f24, roughness: 0.85 });
      const seg = (x0, x1, y0, y1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, 0.6), wallMat); m.position.set((x0 + x1) / 2, (y0 + y1) / 2, -5); m.receiveShadow = true; scene.add(m); };
      seg(-18, 17.5, 0, 8); seg(22.5, 40, 0, 8); seg(17.5, 22.5, 4.9, 8);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.16, 24, 160), gold); ring.position.set(20, 2.4, -5); ring.castShadow = true; scene.add(ring);
      // zone C: end card
      const pc = pedestal(1.0, 1.0); pc.position.set(20, 0, -16); scene.add(pc);
      const C = product(); C.position.set(20, 1.0, -16); C.rotation.y = 0.4; scene.add(C);
      const wall = new THREE.Mesh(new THREE.PlaneGeometry(26, 12), new THREE.MeshStandardMaterial({ color: 0x15171b, roughness: 0.9 }));
      wall.position.set(20, 6, -21); wall.receiveShadow = true; scene.add(wall);
      const title = textPlane('NEXAD', { w: 9, h: 2.25, sub: 'MOTION INTELLIGENCE' }); title.position.set(20, 4.7, -20.9); scene.add(title);
      camera.fov = 40; camera.updateProjectionMatrix();
    },
    update(t, { camera }) {
      S.b1.rotation.set(t * 0.4, t * 0.6, 0); S.b2.rotation.set(0.3, t * 0.7, 0); S.b3.position.y = 4.4 + 0.12 * Math.sin(t * 1.4);
      camera.position.set(...keyed(P, t)); camera.lookAt(...keyed(G, t));
    },
    meta(t) { return { zone: zone(t) }; },
  };
})();

// ---------------------------------------------------------------- 3. TYPOGRAPHY
// "CREATE" builds letter by letter, holds, then its letters re-arrange into "REACT"
// (shared letters travel, only the spare E leaves) - the word stays readable throughout.
const typography = (() => {
  const SIZE = 210, FONT = `900 ${SIZE}px "Inter Display"`;
  const A = 'CREATE', B = 'REACT';
  const MAP = [[1, 0], [2, 1], [3, 2], [0, 3], [4, 4]]; // CREATE index -> REACT index (spare E index 5 leaves)
  const S = {};
  let layA, layB;
  const layout = (g, word, W, tracking = 0) => {
    g.font = FONT;
    const total = g.measureText(word).width + tracking * (word.length - 1);
    const left = W / 2 - total / 2;
    return [...word].map((ch, i) => {
      const x = left + g.measureText(word.slice(0, i)).width + tracking * i;
      return { ch, x, w: g.measureText(ch).width };
    });
  };
  const drawChar = (g, ch, x, y, w, scale, alpha) => {
    if (alpha <= 0.002) return;
    g.save(); g.globalAlpha = clamp(alpha, 0, 1);
    g.translate(x + w / 2, y - SIZE * 0.36); g.scale(scale, scale); g.translate(-(x + w / 2), -(y - SIZE * 0.36));
    g.fillText(ch, x, y); g.restore();
  };
  const T_REVEAL = 0.5, STAG = 0.075, DUR = 0.6, T_MORPH = 2.75, MDUR = 0.85, MSTAG = 0.05;
  return {
    duration: 7.0, samples: 8, clear: 0x070a12, overlayGain: 1.08,
    build({ scene, camera, W }) {
      const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d');
      const gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, '#10203a'); gr.addColorStop(1, '#05070d');
      g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
      const bg = new THREE.CanvasTexture(c); bg.colorSpace = THREE.SRGBColorSpace; scene.background = bg;
      const r = rng(11); S.sprites = [];
      const cols = ['rgba(58,200,190,0.9)', 'rgba(220,170,90,0.9)', 'rgba(120,150,255,0.9)'];
      for (let i = 0; i < 46; i++) {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: softSprite(cols[i % 3]), transparent: true, opacity: 0.22 + r() * 0.25, depthWrite: false, blending: THREE.AdditiveBlending }));
        const s = 1 + r() * 3.2; sp.scale.set(s, s, 1);
        sp.userData = { x: (r() - 0.5) * 34, y: (r() - 0.5) * 18, z: -6 - r() * 24, p: r() * 6.28 };
        scene.add(sp); S.sprites.push(sp);
      }
      const tmp = document.createElement('canvas').getContext('2d');
      layA = layout(tmp, A, W); layB = layout(tmp, B, W);
      camera.fov = 40; camera.updateProjectionMatrix();
    },
    update(t, { camera }) {
      for (const sp of S.sprites) { const u = sp.userData; sp.position.set(u.x + 0.4 * Math.sin(t * 0.3 + u.p), u.y + 0.25 * Math.sin(t * 0.21 + u.p), u.z); }
      camera.position.set(0.5 * Math.sin(t * 0.25), 0.2 * Math.sin(t * 0.18), 6); camera.lookAt(0, 0, -10);
    },
    overlay(g, t, W, H) {
      g.font = FONT; g.fillStyle = '#ffffff'; g.textBaseline = 'alphabetic';
      const y = H / 2 + SIZE * 0.36;
      if (t < T_MORPH) {
        layA.forEach((L, i) => {
          const p = (t - (T_REVEAL + i * STAG)) / DUR;
          if (p <= 0) return;
          const e = easeOutBack(p, 1.6);
          drawChar(g, L.ch, L.x, y + (1 - e) * SIZE * 0.42, L.w, 0.82 + 0.18 * e, easeOutCubic(p / 0.5));
        });
        return;
      }
      // tracking breathes open after the morph settles (continuous: starts at 0)
      const trk = SIZE * 0.05 * smoother((t - (T_MORPH + MDUR + MSTAG * 4)) / 2.6);
      const layBt = trk > 0 ? layout(g, B, W, trk) : layB;
      // C lifts first and travels over the top; the others close up underneath once it is clear
      MAP.forEach(([ia, ib], order) => {
        const a = layA[ia], b = layBt[ib], dx = b.x - a.x, over = dx > SIZE * 0.6;
        if (over) {
          const p = clamp((t - T_MORPH) / (MDUR + 0.2), 0, 1);
          const lift = -SIZE * 1.0 * Math.min(1, 1.5 * Math.sin(Math.PI * p));
          const qx = easeInOutCubic((p - 0.18) / 0.64);
          drawChar(g, a.ch, lerp(a.x, b.x, qx), y + lift, a.w, 1 - 0.18 * Math.min(1, 1.5 * Math.sin(Math.PI * p)), 1);
        } else {
          const q = easeInOutCubic((t - T_MORPH - 0.2 - order * MSTAG) / MDUR);
          drawChar(g, a.ch, lerp(a.x, b.x, q), y + Math.sin(Math.PI * q) * SIZE * 0.06, a.w, 1, 1);
        }
      });
      const e = layA[5], q = clamp((t - T_MORPH) / 0.45, 0, 1);
      drawChar(g, e.ch, e.x + q * SIZE * 0.15, y + easeInCubic(q) * SIZE * 0.25, e.w, 1 - 0.4 * q, 1 - easeInCubic(q));
    },
    meta(t) {
      const phase = t < T_REVEAL ? 'empty' : t < T_REVEAL + 5 * STAG + DUR ? 'reveal CREATE' : t < T_MORPH ? 'hold CREATE'
        : t < T_MORPH + MDUR + 4 * MSTAG ? 'morph -> REACT' : 'hold REACT';
      return { phase };
    },
  };
})();

// ---------------------------------------------------------------- 4. MOTION BLUR
// A wheel-disc enters at ~29 units/s and rolls to a gradual stop (easeOutQuint).
// 32 sub-frames over a 180 deg shutter: blur length and rotational smear follow the real speed.
const blur = (() => {
  const S = {}; const R0 = 0.8, X0 = -26, T0 = 0.0, T1 = 3.8;
  const xAt = (t) => { const p = clamp((t - T0) / (T1 - T0), 0, 1); return X0 + (0 - X0) * (1 - Math.pow(1 - p, 5)); };
  return {
    duration: 6.0, samples: 24, subframeShadows: true, clear: 0x101216,
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x101216); scene.fog = new THREE.Fog(0x101216, 18, 45);
      floor(scene, { tint: '#2b2e33' }); keyLight(scene, { pos: [3, 10, 8], extent: 14 });
      const rim = new THREE.DirectionalLight(0x9cc2ff, 1.0); rim.position.set(-4, 4, -8); scene.add(rim);
      const lineMat = new THREE.MeshBasicMaterial({ color: 0x6b6f77 });
      for (let x = -14; x <= 14; x += 2) { const l = new THREE.Mesh(new THREE.PlaneGeometry(0.05, 2.4), lineMat); l.rotation.x = -Math.PI / 2; l.position.set(x, 0.005, 0); scene.add(l); }
      const stop = new THREE.Mesh(new THREE.PlaneGeometry(0.12, 2.8), new THREE.MeshBasicMaterial({ color: 0xc9a25a })); stop.rotation.x = -Math.PI / 2; stop.position.set(0, 0.006, 0); scene.add(stop);
      // wheel face texture: bold segments so rotation (and its blur) reads clearly
      const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
      for (let k = 0; k < 8; k++) { g.beginPath(); g.moveTo(256, 256); g.arc(256, 256, 256, k * Math.PI / 4, (k + 1) * Math.PI / 4); g.fillStyle = k % 2 ? '#f0e8da' : '#ff6a2a'; g.fill(); }
      g.beginPath(); g.arc(256, 256, 70, 0, 7); g.fillStyle = '#1a1a1a'; g.fill();
      g.beginPath(); g.arc(256, 256, 28, 0, 7); g.fillStyle = '#c9a25a'; g.fill();
      const ft = new THREE.CanvasTexture(c); ft.colorSpace = THREE.SRGBColorSpace;
      const face = new THREE.MeshStandardMaterial({ map: ft, roughness: 0.45 });
      const tyre = new THREE.MeshStandardMaterial({ color: 0x18191b, roughness: 0.7 });
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(R0, R0, 0.34, 96), [tyre, face, face]);
      wheel.rotation.x = Math.PI / 2; wheel.castShadow = true;
      S.g = new THREE.Group(); S.g.add(wheel); scene.add(S.g);
      const wall = new THREE.Mesh(new THREE.PlaneGeometry(60, 14), new THREE.MeshStandardMaterial({ color: 0x1d2026, roughness: 0.9 }));
      wall.position.set(0, 7, -7); wall.receiveShadow = true; scene.add(wall);
      const glow = new THREE.SpotLight(0xffd2a8, 140, 30, 0.38, 0.9); glow.position.set(0, 8, 2); glow.target.position.set(0, 2, -7); scene.add(glow, glow.target);
      camera.fov = 36; camera.position.set(0, 1.5, 10.5); camera.lookAt(0, 1.2, 0); camera.updateProjectionMatrix();
    },
    update(t) { const x = xAt(t); S.g.position.set(x, R0, 0); S.g.rotation.z = -x / R0; },
    meta(t, camera) {
      const x = xAt(t), v = (xAt(t + 0.0005) - xAt(t - 0.0005)) / 0.001;
      const p = new THREE.Vector3(x, R0, 0).project(camera);
      return { x: +x.toFixed(4), speed_u_per_s: +v.toFixed(4), screen_x_px: +((p.x + 1) / 2 * 1920).toFixed(2) };
    },
  };
})();

// ---------------------------------------------------------------- 5. TRACKING
// A drone with high-frequency jitter and sudden gusts. The camera follows with critically damped
// springs (position omega 2.0, aim omega 4.0) on a low-passed target: it follows the path, not the shake.
const tracking = (() => {
  const S = {}; const DT = 1 / 1000, TA = -3, TB = 11;
  const J = [[6.7, 0.06, 0.3], [9.9, 0.04, 1.7], [13.3, 0.03, 2.9]];
  const gust = (t) => [2.6, 5.9, 8.1].reduce((s, c, i) => s + (i % 2 ? -1 : 1) * 0.35 * Math.exp(-(((t - c) / 0.12) ** 2)), 0);
  const raw = (t) => {
    const j = (ax) => J.reduce((s, [f, a, p]) => s + a * Math.sin(2 * Math.PI * f * t + p + ax * 1.3), 0);
    return [13 * Math.sin(0.42 * t) + j(0) + gust(t), 1.7 + 0.45 * Math.sin(1.25 * t + 0.6) + j(1), 9 * Math.sin(0.84 * t) + j(2) + 0.6 * gust(t)];
  };
  const base = (t) => [13 * Math.sin(0.42 * t), 1.7 + 0.45 * Math.sin(1.25 * t + 0.6), 9 * Math.sin(0.84 * t)];
  // critically damped spring step
  const spring = (x, v, target, w) => { for (let d = 0; d < 3; d++) { const a = w * w * (target[d] - x[d]) - 2 * w * v[d]; v[d] += a * DT; x[d] += v[d] * DT; } };
  const sim = { cam: [], aim: [] };
  (function simulate() {
    let f = raw(TA), fv = [0, 0, 0], head = [1, 0, 0];
    const desired = () => { const side = [-head[2], 0, head[0]]; return [f[0] - head[0] * 5.2 + side[0] * 1.6, f[1] + 2.0, f[2] - head[2] * 5.2 + side[2] * 1.6]; };
    let cam = desired(), cv = [0, 0, 0], aim = raw(TA), av = [0, 0, 0];
    for (let i = 0; i <= (TB - TA) / DT; i++) {
      const t = TA + i * DT, r = raw(t);
      spring(f, fv, r, 2.6);                                     // low-passed subject estimate
      const hv = [fv[0], fv[2]], n = Math.hypot(...hv);
      if (n > 0.3) { const k = 1 - Math.exp(-DT * 2.0); head = [lerp(head[0], hv[0] / n, k), 0, lerp(head[2], hv[1] / n, k)]; const m = Math.hypot(head[0], head[2]); head = [head[0] / m, 0, head[2] / m]; }
      spring(cam, cv, desired(), 2.0);                            // position damping
      spring(aim, av, [f[0] + fv[0] * 0.25, f[1], f[2] + fv[2] * 0.25], 4.0); // aim damping with small lead
      sim.cam.push(cam.slice()); sim.aim.push(aim.slice());
    }
  })();
  const at = (arr, t) => { const x = (clamp(t, TA, TB) - TA) / DT, i = Math.min(arr.length - 2, Math.floor(x)), s = x - i; return arr[i].map((v, d) => lerp(v, arr[i + 1][d], s)); };
  return {
    duration: 10, samples: 8, subframeShadows: true, clear: 0x0d1014,
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x0d1014); scene.fog = new THREE.Fog(0x0d1014, 20, 70);
      floor(scene); keyLight(scene, { pos: [10, 22, 10], extent: 26, mapSize: 4096, intensity: 2.2 });
      const r = rng(5), mats = [0x2a2d33, 0x3a3530, 0x23302f, 0x34383f].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.7 }));
      const box = new THREE.BoxGeometry(1, 1, 1);
      for (let gx = -42; gx <= 42; gx += 5) for (let gz = -34; gz <= 34; gz += 5) {
        const x = gx + (r() - 0.5) * 3, z = gz + (r() - 0.5) * 3; let near = false;
        for (let t = 0; t < 15; t += 0.05) { const b = base(t); if (Math.hypot(b[0] - x, b[2] - z) < 3.2) { near = true; break; } }
        if (near || r() < 0.25) continue;
        const h = 0.4 + r() * r() * 5, m = new THREE.Mesh(box, mats[Math.floor(r() * 4)]);
        m.scale.set(0.8 + r() * 1.6, h, 0.8 + r() * 1.6); m.position.set(x, h / 2, z); m.castShadow = m.receiveShadow = true; scene.add(m);
      }
      S.drone = new THREE.Group();
      const core = new THREE.Mesh(new THREE.SphereGeometry(0.3, 48, 24), new THREE.MeshStandardMaterial({ color: 0xff7a2f, emissive: 0xff5a10, emissiveIntensity: 1.6, roughness: 0.3 }));
      S.ring = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.05, 16, 96), new THREE.MeshStandardMaterial({ color: 0xc9a25a, metalness: 1, roughness: 0.25 }));
      core.castShadow = true; S.ring.castShadow = true;
      const glow = new THREE.PointLight(0xff7a2f, 6, 6); S.drone.add(core, S.ring, glow); S.drone.scale.setScalar(1.5); scene.add(S.drone);
      camera.fov = 42; camera.updateProjectionMatrix();
    },
    update(t, { camera }) {
      S.drone.position.set(...raw(t)); S.ring.rotation.set(Math.PI / 2 + 0.3 * Math.sin(t * 2), t * 3, 0);
      camera.position.set(...at(sim.cam, t)); camera.lookAt(...at(sim.aim, t));
    },
    meta(t, camera) {
      const r = raw(t), p = new THREE.Vector3(...r).project(camera);
      return { obj: r.map((v) => +v.toFixed(5)), aim: at(sim.aim, t).map((v) => +v.toFixed(5)), obj_ndc: [+p.x.toFixed(5), +p.y.toFixed(5)] };
    },
  };
})();

export const SHOTS = { camera_orbit, transitions, typography, blur, tracking };
