// The aircraft: every surface is a formula. s = metres from the nose, y = sideways, z = up.
import * as THREE from 'three';
const { sin, cos, abs, sqrt, max, min, PI, exp, pow, sign } = Math;
export const V = (s, z, y) => new THREE.Vector3(16 - s, z, y);
const clamp = (x, a = 0, b = 1) => min(b, max(a, x));
const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
function table(rows) {           // smooth monotone interpolation
  return (s, k) => {
    let i = 1; while (i < rows.length - 1 && rows[i][0] < s) i++;
    const a = rows[i - 1], b = rows[i], h = b[0] - a[0], t = clamp((s - a[0]) / h);
    const p = rows[max(0, i - 2)], n = rows[min(rows.length - 1, i + 1)];
    const d = (b[k] - a[k]) / h, d0 = i > 1 ? (a[k] - p[k]) / (a[0] - p[0]) : d, d1 = i < rows.length - 1 ? (n[k] - b[k]) / (n[0] - b[0]) : d;
    const lim = (m, x) => m * x <= 0 ? 0 : 2 * m * x / (m + x);
    const m0 = i > 1 ? lim(d0, d) : d, m1 = i < rows.length - 1 ? lim(d, d1) : d;
    const t2 = t * t, t3 = t2 * t;
    return a[k] * (2 * t3 - 3 * t2 + 1) + m0 * h * (t3 - 2 * t2 + t) + b[k] * (3 * t2 - 2 * t3) + m1 * h * (t3 - t2);
  };
}
//            s     w     r    top   bot
const F = table([[1.3, .02, .015, .015, .015], [2.0, .27, .15, .16, .14], [3.5, .68, .36, .39, .32], [5.5, 1.08, .58, .62, .5], [7.5, 1.36, .73, .78, .64],
  [10, 1.56, .81, .88, .72], [13, 1.66, .83, .9, .76], [17, 1.78, .83, .87, .78], [21, 1.9, .82, .82, .76], [25, 1.75, .78, .72, .68], [28.5, 1.15, .6, .54, .5], [30.6, .5, .32, .3, .28], [31.7, .03, .02, .02, .02]]);
const hump = s => .5 * smooth(5.65, 6.75, s) * (1 - smooth(8.7, 12.6, s));
function body(s, u, top, sc = 1) {
  const w = F(s, 1) * sc, r = F(s, 2) * sc, h = F(s, top ? 3 : 4) * sc, y = w * sin(u * PI / 2), q = abs(y) / w;
  const a = abs(y) < r ? h * sqrt(1 - (y / r) ** 2) : 0, b = .3 * h * (1 - q), k = .32 * h * (1 - q * q * q) + 1e-5;
  const m = clamp(.5 + .5 * (a - b) / k); let z = b + (a - b) * m + k * m * (1 - m);
  if (top) z += hump(s) * sc * exp(-pow(abs(y) / .47, 2.6));
  return [y, (top ? z : -z) - .1 * q * q];
}
// wing: LE/TE by span
const LE = y => y < 4 ? 17.6 + (y - 1.2) * 1.62 : 22.13 + (y - 4) * 1.6 + 1.0 * pow(clamp((y - 7.2) / 1.27), 2.6);
const TE = y => 29.35 - .06 * y - .35 * pow(clamp((y - 7.6) / .87), 3);
function wing(y, c, top) {
  const le = LE(y), te = TE(y), ch = te - le, t = .036 * ch + .02, x = c;
  const th = t * 2.0 * sqrt(x) * (1 - x) * 1.3 + .008 * (1 - x);
  const droop = y > 4 ? -.32 * ((y - 4) / 4.47) ** 1.5 * (1 - x) ** 2 : 0;
  return [le + ch * c, (top ? th : -th) - .04 + droop];
}
const NY = 4.0, NZ = .06; // nacelle axis
const N = table([[17.2, .76], [18.3, .87], [20, .96], [23, .98], [26, .95], [27.7, .86], [29.1, .74]]);
const S = table([[15.5, .008], [16.6, .27], [17.9, .55], [18.7, .6], [19.8, .4], [20.3, .3]]);

function surf(fn, na, nb, flip) {   // fn(a,b) -> {p, uv, heat}; analytic-looking normals from differences
  const P = [], U = [], H = [], I = [], NN = [];
  const e = 1e-3, t1 = new THREE.Vector3(), t2 = new THREE.Vector3();
  for (let i = 0; i <= na; i++) for (let j = 0; j <= nb; j++) {
    const a = i / na, b = j / nb, o = fn(a, b);
    P.push(o.p.x, o.p.y, o.p.z); U.push(...o.uv); H.push(o.heat || 0);
    t1.subVectors(fn(min(1, a + e), b).p, fn(max(0, a - e), b).p); t2.subVectors(fn(a, min(1, b + e)).p, fn(a, max(0, b - e)).p);
    t1.cross(t2).normalize(); if (flip) t1.negate(); NN.push(t1.x, t1.y, t1.z);
    if (i < na && j < nb) { const k = i * (nb + 1) + j, l = k + nb + 1; flip ? I.push(k, l + 1, l, k, k + 1, l + 1) : I.push(k, l, l + 1, k, l + 1, k + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(NN, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aHeat', new THREE.Float32BufferAttribute(H, 1)); g.setIndex(I);
  return g;
}
const plan = (s, y) => [s / 33, (y + 8.6) / 17.2];

export function buildAircraft(M) {
  const root = new THREE.Group(), parts = [];
  const add = (key, objs, dir, order = 0, rot) => { const g = new THREE.Group(); objs.forEach(o => g.add(o)); root.add(g); parts.push({ g, key, dir: new THREE.Vector3(...dir), order, rot }); return g; };
  const skin = (g, m = M.paint) => { const a = new THREE.Mesh(g, m), b = new THREE.Mesh(g, M.inner); a.castShadow = a.receiveShadow = true; b.receiveShadow = true; const o = new THREE.Group(); o.add(a, b); return o; };
  const solid = (g, m) => { const a = new THREE.Mesh(g, m); a.castShadow = a.receiveShadow = true; return a; };
  const bodyPatch = (s0, s1, u0, u1, top, off = 0, sc = 1, na = 0, nb = 0) => surf((a, b) => {
    const s = s0 + (s1 - s0) * a, u = u0 + (u1 - u0) * b, [y, z] = body(s, u, top, sc), w = F(s, 1);
    return { p: V(s, z + (top ? off : -off), y), uv: plan(s, y), heat: max(1 - smooth(1.3, 7, s), .75 * pow(abs(y) / w, 8)) };
  }, na || max(4, Math.ceil((s1 - s0) * 9)), nb || max(6, Math.ceil(abs(u1 - u0) * 34)), !top);

  // nose
  add('skin', [skin(bodyPatch(1.3, 5.2, -1, 1, true)), skin(bodyPatch(1.3, 5.2, -1, 1, false)), solid(cyl(.012, .03, 1.35, .65, 0, 0), M.steel)], [4.2, 0, 0], 0);
  // fuselage skins
  const br = [5.2, 9.8, 13.4, 17, 21, 25, 31.7];
  for (let i = 0; i < br.length - 1; i++) {
    const [a, b] = [br[i], br[i + 1]];
    for (const sd of [-1, 1]) {
      add('skin', [skin(sd < 0 ? bodyPatch(a, b, -1, -.32, true) : bodyPatch(a, b, .32, 1, true))], [0, 1.5, sd * 2.3], .12 * i, [sd * .5, 0, 0]);
      add('belly', [skin(sd < 0 ? bodyPatch(a, b, -1, 0, false) : bodyPatch(a, b, 0, 1, false))], [0, -1.7, sd * 1.2], .1 * i, [-sd * .25, 0, 0]);
    }
    const o = [skin(bodyPatch(a, b, -.32, .32, true))];
    if (!i) for (const sd of [-1, 1]) {
      const G = (s0, s1, u0, u1) => { const g = bodyPatch(s0, s1, sd > 0 ? u0 : -u1, sd > 0 ? u1 : -u0, true, .012); o.push(solid(g, M.glass)); };
      G(6.02, 6.62, .015, .2); G(6.76, 7.62, .13, .235); G(8.12, 8.72, .14, .225);
    }
    add('skin', o, [0, 3.1 + (i ? 0 : .4), 0], .12 * i + .05);
  }
  // skeleton
  const bones = [];
  for (let s = 5.4; s < 31; s += .78) {
    const loop = (sc) => { const L = []; for (let j = 0; j <= 28; j++) { const [y, z] = body(s, -1 + j / 14, true, sc); L.push([y, z - (hump(s) > .05 ? 0 : 0)]); } for (let j = 1; j < 28; j++) { const [y, z] = body(s, 1 - j / 14, false, sc); L.push([y, z]); } return L; };
    const A = loop(.965), B = loop(.82), P = [], I = [], n = A.length;
    for (const ds of [0, .05]) for (let j = 0; j < n; j++) { const a = V(s + ds, A[j][1], A[j][0]), b = V(s + ds, B[j][1], B[j][0]); P.push(a.x, a.y, a.z, b.x, b.y, b.z); }
    for (let j = 0; j < n; j++) { const k = (j + 1) % n, q = (a, b, c, d) => I.push(a, b, c, a, c, d); q(2 * j, 2 * k, 2 * k + 1, 2 * j + 1); const o = 2 * n; q(o + 2 * j, o + 2 * j + 1, o + 2 * k + 1, o + 2 * k); q(2 * j, o + 2 * j, o + 2 * k, 2 * k); q(2 * j + 1, 2 * k + 1, o + 2 * k + 1, o + 2 * j + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); bones.push(solid(g, M.frame));
  }
  for (const [u, top] of [[-.9, true], [.9, true], [-.42, true], [.42, true], [-.45, false], [.45, false], [0, false]]) {
    const pts = []; for (let s = 5.4; s <= 30.6; s += .6) { const [y, z] = body(s, u, top, .92); pts.push(V(s, z, y)); }
    bones.push(solid(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 80, .028, 6), M.frame));
  }
  add('bones', bones, [0, 0, 0]);
  // fuel tanks: six bays, silver
  const tk = [[10, 12.9], [13.1, 16.1], [16.3, 19.2], [19.4, 22.6], [22.8, 26], [26.2, 29.6]];
  tk.forEach(([a, b], i) => {
    const r = s => .74 * min(F(s, 2), F(s, 4)) * pow(clamp(1 - pow(abs((s - (a + b) / 2) / ((b - a) / 2)), 8)), .35) + .004;
    const o = [solid(lathe(a, b, r, 0, 0, 40, 40), M.tank)];
    for (const f of [.25, .5, .75]) o.push(solid(ringAt(a + (b - a) * f, r(a + (b - a) * f) + .012, .03), M.gold));
    add('tank', o, [0, 2.2, 0], .1 * i);
  });
  // cockpit: two seats, consoles
  for (const s of [7.2, 8.6]) {
    const o = [box(.12, .8, .46, s + .28, .42, 0, M.seat, -.2), box(.5, .12, .46, s, .08, 0, M.seat), box(.1, .22, .3, s + .36, .9, 0, M.seat2, -.2), box(.16, .34, .8, s - .62, .4, 0, M.dark), box(.02, .24, .66, s - .52, .42, 0, M.screen), box(1.1, .2, .16, s - .1, .16, .42, M.dark), box(1.1, .2, .16, s - .1, .16, -.42, M.dark)];
    add('seat', o, [0, 2.0, 0], s > 8 ? .2 : 0);
  }
  // wings
  const wp = (y0, y1, c0, c1, top, sd, ny, nc) => surf((a, b) => {
    const y = y0 + (y1 - y0) * a, c = c0 + (c1 - c0) * b * (c0 === 0 ? b : 1), [s, z] = wing(y, c, top);
    return { p: V(s, z, sd * y), uv: plan(s, sd * y), heat: pow(1 - c, 14) };
  }, ny, nc, (sd > 0) !== top ? false : true);
  for (const sd of [-1, 1]) {
    const both = (y0, y1, c0, c1, k, dT, dB, ord, rot) => { add(k, [skin(wp(y0, y1, c0, c1, true, sd, 30, 28))], dT, ord, rot); add(k, [skin(wp(y0, y1, c0, c1, false, sd, 30, 28))], dB, ord, rot && [-rot[0], 0, 0]); };
    both(1.2, 2.6, 0, .84, 'wing', [0, 1.9, sd * .9], [0, -1.4, sd * .9], .1, [sd * .12, 0, 0]);
    both(2.6, 4, 0, .84, 'wing', [0, 2.3, sd * 1.4], [0, -1.5, sd * 1.4], .2, [sd * .18, 0, 0]);
    both(4, 6.2, 0, .86, 'wing', [0, 1.7, sd * 4.3], [0, -1.2, sd * 4.3], .3, [sd * .12, 0, 0]);
    both(6.2, 8.47, 0, .86, 'wing', [0, 1.9, sd * 5.6], [0, -1.0, sd * 5.6], .4, [sd * .16, 0, 0]);
    add('wing', [skin(wp(1.3, 3.1, .845, 1, true, sd, 20, 6)), skin(wp(1.3, 3.1, .845, 1, false, sd, 20, 6))], [-2.6, .2, sd * 1], .5);
    add('wing', [skin(wp(4.95, 8.2, .865, 1, true, sd, 20, 6)), skin(wp(4.95, 8.2, .865, 1, false, sd, 20, 6))], [-2.8, .2, sd * 4.6], .55);
    // ribs and spars
    const sp = (y0, y1, dir) => {
      const o = [];
      for (const c of [.1, .22, .34, .46, .58, .7, .82]) o.push(solid(surf((a, b) => { const y = y0 + (y1 - y0) * a, [s, z1] = wing(y, c, true), [, z0] = wing(y, c, false); return { p: V(s, (z0 + (z1 - z0) * b) * .94, sd * y), uv: [a, b] }; }, 12, 1), M.frame));
      for (let y = y0 + .12; y < y1; y += .42) o.push(solid(surf((a, b) => { const c = .04 + .8 * a, [s, z1] = wing(y, c, true), [, z0] = wing(y, c, false); return { p: V(s, (z0 + (z1 - z0) * b) * .92, sd * y), uv: [a, b] }; }, 16, 1), M.frame));
      return add('ribs', o, dir, .1);
    };
    sp(1.3, 3.05, [0, 0, 0]); sp(4.98, 8.3, [0, 0, sd * 4.2]);

    // nacelle
    const nac = (s0, s1, f0, f1, R = N, off = 0) => surf((a, b) => {
      const s = s0 + (s1 - s0) * a, f = f0 + (f1 - f0) * b, r = R(s, 1) + off, y = sd * NY + r * cos(f);
      return { p: V(s, NZ + r * sin(f), y), uv: plan(s, y + (sin(f) < 0 ? .4 : 0)), heat: max(1 - smooth(17.2, 18.1, s), smooth(26.8, 29.1, s)) };
    }, max(5, Math.ceil((s1 - s0) * 7)), Math.ceil(abs(f1 - f0) * 14), true);
    const lip = surf((a, b) => { const s = 17.2 + 1.7 * a, f = 2 * PI * b, r = .755 - .03 * sin(a * PI) + .06 * a; return { p: V(s, NZ + r * sin(f), sd * NY + r * cos(f)), uv: [a, b] }; }, 10, 64, false);
    const eng = (o, dx, dy, ord, dz = 0) => add('eng' + sd, o, [dx, dy, dz], ord);
    add('nacF' + sd, [skin(nac(17.2, 18.9, 0, 2 * PI)), solid(lip, M.dark2)], [2.6, 0, 0], 0);
    add('nacT' + sd, [skin(nac(18.9, 23, .06, PI / 2)), ], [0, 1.9, 1.5], 0, [.6, 0, 0]);
    add('nacT' + sd, [skin(nac(18.9, 23, PI / 2, PI - .06))], [0, 1.9, -1.5], .05, [-.6, 0, 0]);
    add('nacT' + sd, [skin(nac(23, 27.5, .06, PI / 2))], [0, 1.9, 1.5], .15, [.6, 0, 0]);
    add('nacT' + sd, [skin(nac(23, 27.5, PI / 2, PI - .06))], [0, 1.9, -1.5], .2, [-.6, 0, 0]);
    add('nacB' + sd, [skin(nac(18.9, 27.5, PI - .06, 2 * PI + .06))], [0, -1.6, 0], .1);
    const sk = lathe(15.5, 20.3, s => S(s, 1), sd * NY, NZ, 60, 56, s => 1 - smooth(15.5, 17.6, s));
    add('spike' + sd, [solid(sk, M.spike)], [3.9, 0, 0], 0);
    // J58 engine
    const E = (s0, s1, R, m, n = 44) => solid(lathe(s0, s1, R, sd * NY, NZ, 24, n), m);
    const R3 = (s, r, t, m) => solid(ringAt(s, r, t, sd * NY, NZ), m);
    const blades = (s, r0, r1, n, w, tw, m) => {
      const g = new THREE.BoxGeometry(w, r1 - r0, .012); g.translate(0, (r0 + r1) / 2, 0);
      const im = new THREE.InstancedMesh(g, m, n), mx = new THREE.Matrix4(), q = new THREE.Matrix4(); im.castShadow = true;
      for (let i = 0; i < n; i++) { mx.makeTranslation(16 - s, NZ, sd * NY); q.makeRotationX(i / n * 2 * PI); mx.multiply(q); q.makeRotationY(tw); mx.multiply(q); im.setMatrixAt(i, mx); }
      im.frustumCulled = false; return im;
    };
    const comp = [];
    comp.push(E(20.45, 20.75, s => .1 + .5 * (s - 20.45), M.steel));
    for (let i = 0; i < 9; i++) { const s = 20.8 + i * .2; comp.push(blades(s, .2, .66 - .012 * i, 40, .11, .75, i % 2 ? M.steel : M.blue), E(s - .08, s + .1, () => .26 + .014 * i, M.steel)); }
    comp.push(R3(20.72, .68, .035, M.gold), R3(21.7, .66, .02, M.steel), R3(22.55, .62, .035, M.gold));
    for (let i = 0; i < 6; i++) { const f = i / 6 * 2 * PI; comp.push(solid(new THREE.BoxGeometry(1.8, .03, .06).translate(16 - 21.65, 0, 0).applyMatrix4(new THREE.Matrix4().makeRotationX(f).setPosition(0, NZ + .67 * cos(f), sd * NY + .67 * sin(f))), M.steel)); }
    eng(comp, 1.75, .0, 0);
    const burn = [E(22.7, 23.9, s => .56 + .03 * sin((s - 22.7) * 5.2), M.copper), R3(22.72, .6, .03, M.steel), R3(23.3, .6, .018, M.steel), R3(23.88, .58, .03, M.steel)];
    for (let i = 0; i < 8; i++) { const f = i / 8 * 2 * PI + .2; const c = new THREE.CapsuleGeometry(.09, .7, 6, 14); c.rotateZ(PI / 2); c.translate(16 - 23.3, NZ + .56 * cos(f), sd * NY + .56 * sin(f)); burn.push(solid(c, M.heat)); }
    eng(burn, .85, 0, .05);
    const turb = []; for (let i = 0; i < 2; i++) { const s = 24.1 + i * .28; turb.push(blades(s, .26, .56, 54, .13, -.8, M.heat), E(s - .1, s + .12, () => .3, M.copper)); }
    turb.push(R3(24, .58, .03, M.gold), R3(24.5, .58, .03, M.gold), E(24.5, 24.95, s => .3 * sqrt(clamp(1 - (s - 24.5) / .46)) + .003, M.heat));
    eng(turb, .1, 0, .1);
    // six bypass tubes, the J58 signature
    const tubes = []; for (let i = 0; i < 6; i++) { const f = i / 6 * 2 * PI + .3, pt = (s, r) => new THREE.Vector3(16 - s, NZ + r * cos(f), sd * NY + r * sin(f)); tubes.push(solid(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([pt(21.9, .6), pt(22.2, .77), pt(22.8, .8), pt(24.2, .79), pt(24.8, .76), pt(25.15, .6)]), 40, .085, 12), M.chrome)); }
    eng(tubes, .3, 1.75, .18);
    const ab = [new THREE.Mesh(lathe(25, 27.3, s => .62 + .02 * sin((s - 25) * 14), sd * NY, NZ, 70, 48), M.heatD), R3(25, .65, .035, M.gold), R3(26.1, .66, .025, M.steel), R3(27.3, .66, .04, M.steel)]; ab[0].castShadow = true;
    for (const r of [.16, .3, .45]) ab.push(R3(25.4 + r * .3, r, .022, M.heat));
    eng(ab, -1.15, 0, .1);
    const noz = [];
    for (let i = 0; i < 18; i++) {
      const f0 = i / 18 * 2 * PI + .012, f1 = (i + 1) / 18 * 2 * PI - .012;
      noz.push(skin(nac(27.52, 29.1, f0, f1), M.nozzle));
    }
    noz.push(R3(27.55, .84, .03, M.steel), new THREE.Mesh(lathe(27.4, 28.9, s => .62 - .05 * sin((s - 27.4) * 2), sd * NY, NZ, 20, 40), M.heatD));
    eng(noz, -2.7, 0, .15);
    // fins, leaning in 15 degrees
    const fin = side => surf((a, b) => {
      const h = 2.35 * a, tip = pow(clamp((a - .8) / .2), 2.5), l = 25.15 + h * .72 + tip * .55, t = 29.3 - h * .12 - tip * .25, c = b, s = l + (t - l) * c, th = .085 * (1 - .4 * a) * sqrt(c) * (1 - c) * 2.4;
      const up = h + .3, y = side * th; return { p: V(s, NZ + .62 + up * cos(.26) , sd * NY - sd * (up * sin(.26)) + y), uv: [(s - 25) / 4.6, a], heat: pow(1 - c, 14) };
    }, 26, 26, side < 0);
    add('fin', [skin(fin(1), M.finR), skin(fin(-1), M.finL)], [-.4, 2.6, -sd * .5], sd > 0 ? 0 : .1);
  }
  // landing gear
  const gear = new THREE.Group(); root.add(gear);
  const wheel = (s, y, z, r, w, m) => { const t = new THREE.Mesh(new THREE.TorusGeometry(r - w * .5, w * .5, 14, 36), m); t.scale.z = 1; t.position.copy(V(s, z, y)); const h = new THREE.Mesh(new THREE.CylinderGeometry(r * .55, r * .55, w * .8, 24).rotateX(PI / 2), M.steel); h.position.copy(t.position); t.castShadow = h.castShadow = true; gear.add(t, h); };
  const strut = (s0, z0, y0, s1, z1, y1, r) => { const g = new THREE.TubeGeometry(new THREE.LineCurve3(V(s0, z0, y0), V(s1, z1, y1)), 1, r, 14); gear.add(solid(g, M.white)); };
  const G0 = -2.3;
  for (const y of [-.2, .2]) wheel(11.4, y, G0 + .34, .34, .2, M.tire); strut(11.4, -.5, 0, 11.4, G0 + .34, 0, .07); strut(12.6, -.5, 0, 11.4, G0 + .9, 0, .04); strut(11.4, G0 + .34, -.24, 11.4, G0 + .34, .24, .05);
  for (const sd of [-1, 1]) {
    for (const o of [-.33, 0, .33]) wheel(21.6, sd * 2.5 + o, G0 + .36, .36, .24, M.tire);
    strut(21.6, -.1, sd * 2.35, 21.6, G0 + .36, sd * 2.5, .1); strut(20.3, -.2, sd * 2.3, 21.6, G0 + .95, sd * 2.5, .05); strut(21.6, G0 + .36, sd * 2.5 - .42, 21.6, G0 + .36, sd * 2.5 + .42, .06); strut(21.6, -.15, sd * 1.4, 21.6, G0 + 1.15, sd * 2.47, .045);
    const d = solid(new THREE.BoxGeometry(1.7, 1.0, .03), M.paintFlat); d.position.copy(V(21.6, -.75, sd * 3.15)); d.rotation.x = sd * .12; gear.add(d);
  }
  { const d = solid(new THREE.BoxGeometry(1.3, .75, .03), M.paintFlat); d.position.copy(V(12.3, -1.05, .42)); gear.add(d); const e = d.clone(); e.position.z = -.42; gear.add(e); }

  const c1 = k => k * k * (3 - 2 * k);
  function explode(k) {          // k = {skin:0..1, ...}
    for (const p of parts) {
      const v = k[p.key] || 0, e = c1(clamp(v * 1.7 - p.order)); p.g.position.copy(p.dir).multiplyScalar(e);
    if (p.rot) { // hinge around the part's own centre
        if (!p.c) { p.c = new THREE.Box3().setFromObject(p.g).getCenter(new THREE.Vector3()).sub(p.g.position); }
        p.g.rotation.set(p.rot[0] * e, p.rot[1] * e, p.rot[2] * e); const q = p.c.clone().applyEuler(p.g.rotation); p.g.position.add(p.c).sub(q);
      }
    }
  }
  parts.forEach(p => { if (p.rot) p.c = new THREE.Box3().setFromObject(p.g).getCenter(new THREE.Vector3()); });
  return { root, explode, gear, NY, NZ };

  function lathe(s0, s1, R, y0, z0, na, nf, heat) {
    return surf((a, b) => { const s = s0 + (s1 - s0) * a, f = 2 * PI * b, r = R(s); return { p: V(s, z0 + r * sin(f), y0 + r * cos(f)), uv: [a * 4, b * 4], heat: heat ? heat(s) : 0 }; }, na, nf, true);
  }
  function ringAt(s, r, t, y0 = 0, z0 = 0) { const g = new THREE.TorusGeometry(r, t, 10, 48); g.rotateY(PI / 2); g.translate(16 - s, z0, y0); return g; }
  function cyl(r0, r1, len, s, z, y) { const g = new THREE.CylinderGeometry(r0, r1, len, 12); g.rotateZ(-PI / 2); g.translate(16 - s, z, y); return g; }
  function box(l, h, w, s, z, y, m, rz = 0) { const g = new THREE.BoxGeometry(l, h, w); g.rotateZ(rz); g.translate(16 - s, z, y); return solid(g, m); }
}
