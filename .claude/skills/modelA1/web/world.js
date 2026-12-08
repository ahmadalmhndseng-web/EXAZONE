// Shared original assets: a generic NEXAD bottle, pedestal, studio floor, lights.
import * as THREE from 'three';

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, s) => a + (b - a) * s;
export const smoother = (x) => { x = clamp(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10); };
export const ramp = (t, a, b) => smoother((t - a) / (b - a));
export const easeOutQuart = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 4);
export const easeOutCubic = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
export const easeInCubic = (x) => Math.pow(clamp(x, 0, 1), 3);
export const easeInOutCubic = (x) => { x = clamp(x, 0, 1); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const easeOutBack = (x, s = 1.70158) => { x = clamp(x, 0, 1); const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };

// C1-continuous keyframe interpolation in time (cardinal Hermite with per-key tension k).
// Velocity never jumps -> no hidden "cut" feeling in camera paths.
export function keyed(keys, t) {
  const n = keys.length;
  if (t <= keys[0].t) return keys[0].v.slice();
  if (t >= keys[n - 1].t) return keys[n - 1].v.slice();
  let i = 0; while (keys[i + 1].t < t) i++;
  const a = keys[i], b = keys[i + 1], h = b.t - a.t, s = (t - a.t) / h;
  const tan = (j) => {
    if (j === 0 || j === n - 1) return keys[j].v.map(() => 0);
    const p = keys[j - 1], q = keys[j + 1], k = keys[j].k ?? 1;
    return keys[j].v.map((_, d) => k * (q.v[d] - p.v[d]) / (q.t - p.t));
  };
  const m0 = tan(i), m1 = tan(i + 1);
  const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
  return a.v.map((_, d) => h00 * a.v[d] + h10 * h * m0[d] + h01 * b.v[d] + h11 * h * m1[d]);
}

function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

export function floor(scene, { size = 300, tint = '#26292e', line = 'rgba(255,255,255,0.07)' } = {}) {
  const tex = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = tint; g.fillRect(0, 0, w, h);
    // deterministic speckle for texture (helps motion read + realism)
    let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(255,255,255,${rnd() * 0.05})`; g.fillRect(rnd() * w, rnd() * h, 2, 2); }
    g.strokeStyle = line; g.lineWidth = 3; g.strokeRect(0, 0, w, h);
  });
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(size / 2, size / 2);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.82, metalness: 0 }));
  m.rotation.x = -Math.PI / 2; m.receiveShadow = true; scene.add(m);
  return m;
}

export function keyLight(scene, { pos = [5, 9, 6], target = [0, 0, 0], intensity = 2.6, color = 0xfff1e0, extent = 10, mapSize = 2048 } = {}) {
  const d = new THREE.DirectionalLight(color, intensity);
  d.position.set(...pos); d.target.position.set(...target); scene.add(d.target);
  d.castShadow = true; d.shadow.mapSize.set(mapSize, mapSize);
  Object.assign(d.shadow.camera, { left: -extent, right: extent, top: extent, bottom: -extent, near: 0.5, far: 80 });
  d.shadow.bias = -0.0004; d.shadow.normalBias = 0.02; d.shadow.radius = 4;
  scene.add(d);
  scene.add(new THREE.HemisphereLight(0xbfd4ff, 0x20160f, 0.35));
  return d;
}

export function product() {
  const g = new THREE.Group();
  // bottle body (lathe profile) - original generic design
  const pts = [];
  const prof = [[0, 0], [0.40, 0], [0.43, 0.04], [0.44, 0.12], [0.44, 1.02], [0.42, 1.14], [0.34, 1.26], [0.2, 1.34], [0.17, 1.38], [0.17, 1.46]];
  for (const [r, y] of prof) pts.push(new THREE.Vector2(r, y));
  const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 96),
    new THREE.MeshPhysicalMaterial({ color: 0x0e4a46, roughness: 0.28, metalness: 0.0, clearcoat: 1, clearcoatRoughness: 0.08, sheen: 0.3 }));
  body.castShadow = true; body.receiveShadow = true; g.add(body);
  // label band
  const label = canvasTex(2048, 512, (c, w, h) => {
    c.fillStyle = '#efe7d6'; c.fillRect(0, 0, w, h);
    c.fillStyle = '#0e2f2d'; c.font = '900 170px "Inter Display"'; c.textAlign = 'center'; c.textBaseline = 'middle';
    for (const x of [w * 0.25, w * 0.75]) {
      c.fillText('NEXAD', x, h * 0.46);
      c.fillStyle = '#b8873a'; c.fillRect(x - 230, h * 0.72, 460, 10); c.fillStyle = '#0e2f2d';
      c.font = '700 54px "Inter Display"'; c.fillText('PURE  ·  50 CL', x, h * 0.84); c.font = '900 170px "Inter Display"';
    }
  });
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.446, 0.446, 0.52, 96, 1, true),
    new THREE.MeshStandardMaterial({ map: label, roughness: 0.55 }));
  band.position.y = 0.6; band.castShadow = true; g.add(band);
  // cap
  const gold = new THREE.MeshStandardMaterial({ color: 0xc9a25a, metalness: 1, roughness: 0.22 });
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.34, 64), gold);
  cap.position.y = 1.6; cap.castShadow = true; g.add(cap);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.205, 0.018, 16, 64), gold);
  ring.rotation.x = Math.PI / 2; ring.position.y = 1.44; g.add(ring);
  return g;
}

export function pedestal(radius = 1.1, height = 1.0) {
  const g = new THREE.Group();
  const stone = new THREE.MeshStandardMaterial({ color: 0xd9d3c7, roughness: 0.7 });
  const p = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 1.04, height, 96), stone);
  p.position.y = height / 2; p.castShadow = true; p.receiveShadow = true; g.add(p);
  const trim = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.022, 12, 96), new THREE.MeshStandardMaterial({ color: 0xc9a25a, metalness: 1, roughness: 0.25 }));
  trim.rotation.x = Math.PI / 2; trim.position.y = height; g.add(trim);
  return g;
}

export function textPlane(text, { w = 8, h = 2, color = '#f3ece0', font = '900 300px "Inter Display"', sub = null, emissive = 1.2 } = {}) {
  const tex = canvasTex(2048, 512, (c, cw, ch) => {
    c.clearRect(0, 0, cw, ch); c.fillStyle = color; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.font = font; c.fillText(text, cw / 2, sub ? ch * 0.42 : ch / 2);
    if (sub) { c.font = '700 64px "Inter Display"'; c.fillStyle = '#c9a25a'; c.fillText(sub, cw / 2, ch * 0.85); }
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true }));
  m.material.color.setScalar(emissive);
  return m;
}
