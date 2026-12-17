// Tabarak 3D dental commercial - one deterministic timeline: window.renderFrame(t) draws second t.
// Geography: data/geo.json (OpenStreetMap contributors, ODbL). 1 unit = 10 m.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const W = 1080, H = 1920;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const eout = x => { x = clamp(x); return 1 - (1 - x) ** 3; };
const ein = x => { x = clamp(x); return x ** 3; };
const einout = x => { x = clamp(x); return x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; };
const lerp = (a, b, u) => a + (b - a) * u;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// medical palette: clinical navy, surgical teal, mint, sterile white, clinical blue accent
const COL = { navy: 0x0A2A4F, teal: 0x00A6A6, tealHi: 0x2FE3D0, gold: 0x1FA2FF, sand: 0xDDE7EC, road: 0xFFFFFF, water: 0x2F8FD8 };

const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const geo = await (await fetch('../data/geo.json')).json();
let bld = null;
try { const r = await fetch('../data/uni_buildings.json'); if (r.ok) bld = await r.json(); } catch (e) {}
await document.fonts.load('800 80px Taj'); await document.fonts.load('700 30px Taj'); await document.fonts.load('500 30px Taj');

const U = p => [p[0] / 10, p[1] / 10];            // metres -> units (x east, z south)
const UNI = U(geo.university.xy);

// =====================================================================  MAP SCENE
const map = new THREE.Scene();
map.fog = new THREE.Fog(0xEEF4F7, 5200, 12000);
map.background = new THREE.Color(0xEEF4F7);
const hemi = new THREE.HemisphereLight(0xF4FAFF, 0xA9BCC8, 1.1); map.add(hemi);
const sun = new THREE.DirectionalLight(0xFFF4E6, 2.2); sun.position.set(1800, 900, -400); map.add(sun);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -260, right: 260, top: 260, bottom: -260, near: 10, far: 4000 });
sun.target.position.set(UNI[0], 0, UNI[1]); map.add(sun.target);

// miniature table: a slab with a soft edge
const slabW = 3400, slabD = 3400;
const slab = new THREE.Mesh(new THREE.BoxGeometry(slabW, 40, slabD), new THREE.MeshStandardMaterial({ color: COL.sand, roughness: .95 }));
slab.position.set(0, -20.2, 50); slab.receiveShadow = true; map.add(slab);
const under = new THREE.Mesh(new THREE.PlaneGeometry(20000, 20000), new THREE.MeshBasicMaterial({ color: 0xEEF4F7 }));
under.rotation.x = -Math.PI / 2; under.position.y = -40.5; map.add(under);

function ribbon(pts, width, y = 0) {
  // flat strip along a polyline; returns geometry + cumulative length per vertex pair
  const pos = [], idx = [], cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  for (let i = 0; i < pts.length; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    let dx = b[0] - a[0], dz = b[1] - a[1]; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L;
    const nx = -dz * width / 2, nz = dx * width / 2;
    pos.push(pts[i][0] + nx, y, pts[i][1] + nz, pts[i][0] - nx, y, pts[i][1] - nz);
    if (i > 0) { const k = 2 * i; idx.push(k - 2, k - 1, k, k - 1, k + 1, k); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  g.userData.cum = cum; return g;
}
function mergeRibbons(list) {
  const pos = [], idx = []; let off = 0;
  for (const g of list) {
    const p = g.attributes.position.array; for (const v of p) pos.push(v);
    for (const i of g.index.array) idx.push(i + off); off += p.length / 3;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
// Tigris + Diyala
const waterMat = new THREE.MeshStandardMaterial({ color: COL.water, roughness: .18, metalness: .2, emissive: 0x0A2D4A, emissiveIntensity: .25, side: THREE.DoubleSide });
const rivers = geo.rivers.map(r => ribbon(r.pts.map(U), /Diyala|ديالى/.test(r.name) ? 9 : 30, 0.6));
const water = new THREE.Mesh(mergeRibbons(rivers), waterMat); water.receiveShadow = true; map.add(water);
// roads by class
const RW = { motorway: 7, trunk: 6, primary: 4.8, secondary: 3.6, tertiary: 2.4 };
const roadMat = new THREE.MeshStandardMaterial({ color: COL.road, roughness: .9, side: THREE.DoubleSide, emissive: 0xF2FAFF, emissiveIntensity: .35 });
const bridgeMat = new THREE.MeshStandardMaterial({ color: 0x8A8F98, roughness: .6, side: THREE.DoubleSide });
const rG = [], bG = [];
for (const r of geo.roads) { const w = RW[r.cls] || 1.4; (r.bridge ? bG : rG).push(ribbon(r.pts.map(U), r.bridge ? w + 1.5 : w, r.bridge ? 2.2 : 0.9)); }
const roads = new THREE.Mesh(mergeRibbons(rG), roadMat); roads.receiveShadow = true; map.add(roads);
const bridges = new THREE.Mesh(mergeRibbons(bG), bridgeMat); bridges.castShadow = true; map.add(bridges);

// real building footprints around the university (if fetched) - extruded from OSM, heights from levels/height or 12 m
const bldGroup = new THREE.Group(); map.add(bldGroup);
const bldMat = new THREE.MeshStandardMaterial({ color: 0xFBF8F2, roughness: .7 });
const uniMat = new THREE.MeshStandardMaterial({ color: 0xFFFFFF, roughness: .35, emissive: COL.gold, emissiveIntensity: 0 });
if (bld) for (const b of bld.buildings) {
  const pts = b.pts.map(U); if (pts.length < 3) continue;
  const sh = new THREE.Shape(pts.map(p => new THREE.Vector2(p[0], -p[1])));
  const h = Math.max(.6, b.h / 10);
  const g = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false }); g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, b.uni ? uniMat : bldMat); m.castShadow = m.receiveShadow = true;
  m.userData = { h, d: Math.hypot(pts[0][0] - UNI[0], pts[0][1] - UNI[1]), uni: b.uni }; m.position.y = 0.9; bldGroup.add(m);
}
// university beacon
const beacon = new THREE.Group(); beacon.position.set(UNI[0], 0, UNI[1]); map.add(beacon);
const ringMat = new THREE.MeshBasicMaterial({ color: COL.gold, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
const ring = new THREE.Mesh(new THREE.RingGeometry(10, 13, 96), ringMat); ring.rotation.x = -Math.PI / 2; ring.position.y = 3; beacon.add(ring);
const pulseMat = ringMat.clone(); const pulse = new THREE.Mesh(new THREE.RingGeometry(10, 11.5, 96), pulseMat); pulse.rotation.x = -Math.PI / 2; pulse.position.y = 3.2; beacon.add(pulse);
const beamMat = new THREE.MeshBasicMaterial({ color: COL.gold, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
const beam = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.2, 260, 24, 1, true), beamMat); beam.position.y = 130; beacon.add(beam);

// district pins
const pins = geo.districts.map((d, i) => {
  const [x, z] = U(d.xy); const g = new THREE.Group(); g.position.set(x, 0, z);
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(.8, .8, 26, 12), new THREE.MeshStandardMaterial({ color: COL.navy }));
  stem.position.y = 13; g.add(stem);
  const head = new THREE.Mesh(new THREE.SphereGeometry(4.2, 24, 16), new THREE.MeshStandardMaterial({ color: COL.teal, emissive: COL.teal, emissiveIntensity: .4 }));
  head.position.y = 28; g.add(head); g.scale.setScalar(0.001); map.add(g);
  const el = document.createElement('div'); el.className = 'pin'; el.textContent = d.ar; document.getElementById('pins').appendChild(el);
  return { g, head, el, d };
});
const uniTag = document.createElement('div'); uniTag.className = 'pin uni'; uniTag.textContent = 'جامعة آشور'; document.getElementById('pins').appendChild(uniTag);

// routes: glowing core + additive halo, revealed by length; heads travel at one speed
const ROUTE_T0 = 4.0, ROUTE_ARRIVE = 9.9;
const maxLen = Math.max(...geo.routes.map(r => r.length_m)) / 10;
const routes = geo.routes.map((r, i) => {
  const pts = r.pts.map(U);
  const core = ribbon(pts, 4.2, 3.2), halo = ribbon(pts, 17, 3.0);
  const cm = new THREE.MeshBasicMaterial({ color: COL.tealHi, transparent: true, opacity: .95, side: THREE.DoubleSide });
  const hm = new THREE.MeshBasicMaterial({ color: COL.teal, transparent: true, opacity: .38, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const c = new THREE.Mesh(core, cm), h = new THREE.Mesh(halo, hm); c.renderOrder = 3; h.renderOrder = 2; map.add(h); map.add(c);
  const total = core.userData.cum.at(-1);
  // all arrive together: longer routes start earlier
  const dur = 2.2 + 3.6 * total / maxLen; const t0 = ROUTE_ARRIVE - dur;
  const headM = new THREE.Mesh(new THREE.SphereGeometry(7, 20, 14), new THREE.MeshBasicMaterial({ color: 0xFFFFFF }));
  const glow = new THREE.Mesh(new THREE.SphereGeometry(20, 20, 14), new THREE.MeshBasicMaterial({ color: COL.tealHi, transparent: true, opacity: .45, depthWrite: false, blending: THREE.AdditiveBlending }));
  map.add(headM); map.add(glow);
  return { pts, core, halo, total, t0, dur, headM, glow, cm, hm };
});
function setReveal(geom, cum, len) {
  let k = 0; while (k < cum.length - 1 && cum[k + 1] <= len) k++;
  geom.setDrawRange(0, Math.max(0, k) * 6 + (len > cum[k] && k < cum.length - 1 ? 6 : 0));
}
function along(pts, cum, len) {
  len = clamp(len, 0, cum.at(-1)); let k = 0; while (k < cum.length - 2 && cum[k + 1] < len) k++;
  const u = (len - cum[k]) / ((cum[k + 1] - cum[k]) || 1);
  return [lerp(pts[k][0], pts[k + 1][0], u), lerp(pts[k][1], pts[k + 1][1], u)];
}

const mapCam = new THREE.PerspectiveCamera(32, W / H, 2, 20000);

// =====================================================================  CLINIC / TEETH SCENE
const clinic = new THREE.Scene();
// hero studio: deep clinical navy -> surgical teal glow, so white enamel reads at full brightness
clinic.background = (() => { const c = document.createElement('canvas'); c.width = 540; c.height = 960; const g = c.getContext('2d');
  const r = g.createRadialGradient(270, 400, 20, 270, 470, 700);
  r.addColorStop(0, '#0F6E86'); r.addColorStop(.35, '#0A3F63'); r.addColorStop(.75, '#06223F'); r.addColorStop(1, '#030F1F');
  g.fillStyle = r; g.fillRect(0, 0, 540, 960);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; return tex; })();
clinic.fog = new THREE.Fog(0x05223D, 14, 40);
{ const pm = new THREE.PMREMGenerator(renderer); clinic.environment = pm.fromScene(new RoomEnvironment(), .04).texture; clinic.environmentIntensity = .5; }
const cam2 = new THREE.PerspectiveCamera(30, W / H, .05, 200);
clinic.add(new THREE.HemisphereLight(0xCFEFFF, 0x031524, .7));
const key = new THREE.SpotLight(0xFFFFFF, 0, 60, .55, .6, 1.2); key.position.set(-3, 9, 6); key.castShadow = true; key.shadow.mapSize.set(1024, 1024);
clinic.add(key); clinic.add(key.target);
const rim = new THREE.DirectionalLight(0x37E4FF, 3.2); rim.position.set(4, 3, -6); clinic.add(rim);
const rim2 = new THREE.DirectionalLight(0x5CFFD2, 2.2); rim2.position.set(-5, 1.5, -5); clinic.add(rim2);
const fill = new THREE.DirectionalLight(0xF2FAFF, .9); fill.position.set(5, 2, 6); clinic.add(fill);
const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 64), new THREE.MeshLambertMaterial({ color: 0x062440 }));
floor.rotation.x = -Math.PI / 2; floor.position.y = -2.6; floor.receiveShadow = true; clinic.add(floor);
// operating lamp (generic; not the client's actual equipment)
const lamp = new THREE.Group(); lamp.position.set(2.6, 6.2, -1.5); clinic.add(lamp);
const arm = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, 5, 16), new THREE.MeshStandardMaterial({ color: 0xDDE6E6, metalness: .5, roughness: .3 }));
arm.rotation.z = Math.PI / 2.6; arm.position.set(1.6, 1.2, 0); lamp.add(arm);
const lampHead = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2.2), new THREE.MeshStandardMaterial({ color: 0xF7FAFA, roughness: .25, side: THREE.DoubleSide }));
lampHead.scale.set(1.5, .55, 1); lampHead.rotation.x = Math.PI; lampHead.rotation.z = .35; lamp.add(lampHead);
const lens = new THREE.Mesh(new THREE.CircleGeometry(1.25, 48), new THREE.MeshBasicMaterial({ color: 0xFFFFFF }));
lens.scale.set(1, .62, 1); lens.rotation.x = Math.PI / 2; lens.rotation.y = .35; lens.position.y = -.42; lamp.add(lens);
const lensGlow = new THREE.Mesh(new THREE.CircleGeometry(2.6, 48), new THREE.MeshBasicMaterial({ color: 0xFFFFFF, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
lensGlow.scale.set(1, .62, 1); lensGlow.rotation.x = Math.PI / 2; lensGlow.position.y = -.5; lamp.add(lensGlow);

// name card (a 3D card; the dentist herself appears only once a reference is approved)
function cardTexture() {
  const c = document.createElement('canvas'); c.width = 1400; c.height = 820; const g = c.getContext('2d');
  g.fillStyle = '#ffffff'; g.beginPath(); g.roundRect(0, 0, 1400, 820, 70); g.fill();
  const gr = g.createLinearGradient(0, 0, 1400, 0); gr.addColorStop(0, '#0B2545'); gr.addColorStop(1, '#13B5A6');
  g.fillStyle = gr; g.beginPath(); g.roundRect(0, 0, 1400, 190, [70, 70, 0, 0]); g.fill();
  g.direction = 'rtl'; g.textAlign = 'center';
  g.fillStyle = '#ffffff'; g.font = '700 70px Taj'; g.fillText('طبيبة أسنان', 700, 122);
  g.fillStyle = '#0B2545'; g.font = '800 150px Taj'; g.fillText('د. تبارك عبدالله', 700, 440);
  g.fillStyle = '#13B5A6'; g.font = '700 66px Taj'; g.fillText('جامعة آشور — بغداد', 700, 600);
  g.fillStyle = '#E6EEF0'; g.fillRect(250, 680, 900, 6);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; return tex;
}
const card = new THREE.Mesh(new THREE.BoxGeometry(2.5, 1.46, .04), [
  new THREE.MeshStandardMaterial({ color: 0xE4ECEE }), new THREE.MeshStandardMaterial({ color: 0xE4ECEE }),
  new THREE.MeshStandardMaterial({ color: 0xE4ECEE }), new THREE.MeshStandardMaterial({ color: 0xE4ECEE }),
  new THREE.MeshBasicMaterial({ map: cardTexture(), transparent: true, toneMapped: false }), new THREE.MeshStandardMaterial({ color: 0xF0F4F5 })]);
card.castShadow = true; clinic.add(card);

// ---- procedural molar (stylised medical visualisation; not a scan)
function molarGeometry() {
  const g = new THREE.SphereGeometry(1, 160, 120); const p = g.attributes.position;
  const cusps = [[.42, .4], [-.42, .4], [.42, -.38], [-.42, -.38]];
  const sp = v => Math.sign(v) * Math.abs(v) ** .62;           // squarer silhouette
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const r = Math.hypot(x, z); const k = r > 1e-6 ? Math.hypot(sp(x), sp(z)) / r : 1;
    let s = Math.min(k, 1.25);
    if (y < 0) s *= lerp(1, .78, clamp(-y / .9));                // taper to the neck
    x *= s * 1.05; z *= s * .95;
    y = y > 0 ? y * .62 : y * .72;
    if (y > .3) { let bump = 0; for (const [cx, cz] of cusps) bump += .2 * Math.exp(-((x - cx) ** 2 + (z - cz) ** 2) / .09);
      const fiss = .09 * Math.exp(-(x * x) / .012) + .07 * Math.exp(-(z * z) / .012);
      y += (bump - fiss) * clamp((y - .3) / .3); }
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals(); return g;
}
const enamel = new THREE.MeshPhysicalMaterial({ color: 0xFFFFFF, roughness: .14, clearcoat: 1, clearcoatRoughness: .05, sheen: .6, sheenColor: new THREE.Color(0xDFF6FF), emissive: 0xEAF7FF, emissiveIntensity: .03, envMapIntensity: .9, transparent: true, opacity: 1 });
const tooth = new THREE.Group(); clinic.add(tooth);
const crown = new THREE.Mesh(molarGeometry(), enamel); crown.castShadow = true; tooth.add(crown);
const roots = [];
function rootGeometry(side) {
  const g = new THREE.CylinderGeometry(1, 1, 2.0, 48, 24); const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i), u = (1 - y) / 2;                       // 0 at crown, 1 at apex
    const r = .07 + .33 * (1 - u) ** .75; const bend = side * .22 * u * u;
    p.setX(i, p.getX(i) * r + bend); p.setZ(i, p.getZ(i) * r * .85);
  }
  g.computeVertexNormals(); return g;
}
for (const [x, side] of [[-.38, -1], [.38, 1]]) {
  const r = new THREE.Mesh(rootGeometry(side), enamel); r.position.set(x, -1.35, 0); r.castShadow = true; tooth.add(r); roots.push(r);
}
const darkMat = new THREE.MeshStandardMaterial({ color: 0x3B2A20, roughness: .9 });
const cavity = new THREE.Mesh(new THREE.CircleGeometry(.3, 48), darkMat); cavity.scale.set(1, .75, 1); cavity.rotation.x = -Math.PI / 2; cavity.position.set(.05, .56, .02); tooth.add(cavity);
const fillMat = new THREE.MeshPhysicalMaterial({ color: 0xFFFFFF, roughness: .1, clearcoat: 1, emissive: 0xEAF7FF, emissiveIntensity: .2 });
const filling = new THREE.Mesh(new THREE.SphereGeometry(.31, 48, 16, 0, Math.PI * 2, 0, Math.PI / 2), fillMat); filling.scale.set(1, .001, .75); filling.position.set(.05, .55, .02); tooth.add(filling);
// plaque particles on the crown
const plaque = []; { let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const pm = new THREE.MeshStandardMaterial({ color: 0xCDB86A, roughness: .9, transparent: true });
  for (let i = 0; i < 90; i++) {
    const th = rnd() * Math.PI * 2, y = -.1 + rnd() * .55; const r = 1.02 * (1 - .15 * clamp((-.15 - y) / .6));
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(.045 + rnd() * .05, 0), pm.clone());
    const v = V(Math.cos(th) * r * 1.06, y, Math.sin(th) * r * .97); m.position.copy(v); m.userData = { v, n: v.clone().normalize(), x: v.x };
    tooth.add(m); plaque.push(m);
  } }
// gum block for extraction
const gumMat = new THREE.MeshPhysicalMaterial({ color: 0xF2899A, roughness: .35, clearcoat: .6 });
const jaw = new THREE.Group(); clinic.add(jaw);
const bone = new THREE.Mesh(new THREE.BoxGeometry(3.4, 2.4, 2.0), new THREE.MeshPhysicalMaterial({ color: 0x5FD6E6, roughness: .08, clearcoat: 1, transparent: true, opacity: .28, depthWrite: false, envMapIntensity: 1.2 }));
bone.position.y = -.95; bone.receiveShadow = true; jaw.add(bone);
const gumGeo = new THREE.CapsuleGeometry(1.0, 1.4, 8, 32); gumGeo.rotateZ(Math.PI / 2);
const gum = new THREE.Mesh(gumGeo, gumMat); gum.scale.set(1.18, .42, 1.06); gum.position.y = .22; gum.receiveShadow = true; jaw.add(gum);
const socket = new THREE.Mesh(new THREE.CircleGeometry(.62, 48), new THREE.MeshStandardMaterial({ color: 0x8E3E4C, roughness: .8 })); socket.scale.set(1.3, 1, 1);
socket.rotation.x = -Math.PI / 2; socket.position.set(0, .645, 0); jaw.add(socket);
// pulp + canals (root canal)
const pulpMat = new THREE.MeshStandardMaterial({ color: 0xFF2E4D, emissive: 0xFF1030, emissiveIntensity: 1.4, roughness: .4 });
const pulp = new THREE.Group(); tooth.add(pulp);
const chamber = new THREE.Mesh(new THREE.SphereGeometry(.42, 32, 16), pulpMat); chamber.scale.set(1.1, .45, .8); chamber.position.y = -.05; pulp.add(chamber);
for (const [x, tilt] of [[-.42, -.1], [.42, .1]]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.08, .025, 1.75, 20), pulpMat); c.position.set(x, -1.4, 0); c.rotation.z = tilt; pulp.add(c); }
// sparkle
const sparkTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.25, 'rgba(255,255,255,.5)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 256, 256); g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(124, 0, 8, 256); g.fillRect(0, 124, 256, 8);
  return new THREE.CanvasTexture(c); })();
const spark = new THREE.Sprite(new THREE.SpriteMaterial({ map: sparkTex, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); clinic.add(spark);
const sweep = new THREE.Mesh(new THREE.PlaneGeometry(.16, 3.2), new THREE.MeshBasicMaterial({ color: 0xFFFFFF, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); clinic.add(sweep);
// agency-style hero FX: back glow, orbiting light rings, drifting bokeh
const softTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.4, 'rgba(255,255,255,.35)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c); })();
const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: 0x2FE3D0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); halo.scale.set(9, 9, 1); clinic.add(halo);
const rings = [0x37E4FF, 0x5CFFD2, 0xFFFFFF].map((c, i) => { const m = new THREE.Mesh(new THREE.TorusGeometry(2.1 + i * .35, .011 + .004 * (i === 2), 8, 160),
  new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); clinic.add(m); return m; });
const bokeh = []; { let s = 11; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 70; i++) { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: rnd() < .5 ? 0x37E4FF : 0xBFFFF0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    m.userData = { p: V((rnd() - .5) * 16, (rnd() - .5) * 22, -4 - rnd() * 14), s: .12 + rnd() * .5, a: .15 + rnd() * .45, ph: rnd() * 6.28, v: .15 + rnd() * .3 };
    clinic.add(m); bokeh.push(m); } }

// =====================================================================  DOM text
const $ = id => document.getElementById(id);
function text(el, s, t, a, b, rise = 28) {
  const u = eout((t - a) / .28), v = 1 - ease((t - (b - .22)) / .22), al = t < a || t > b ? 0 : u * v;
  el.textContent = s; el.style.opacity = al; el.style.transform = `translateY(${(1 - u) * rise}px)`; el.style.filter = `blur(${(1 - u) * 8}px)`;
}
function placeTag(el, world, cam, show) {
  const p = world.clone().project(cam);
  const vis = show > 0.01 && p.z < 1 && Math.abs(p.x) < 1.1 && Math.abs(p.y) < 1.1;
  el.style.opacity = vis ? show : 0;
  el.style.left = ((p.x + 1) / 2 * W) + 'px'; el.style.top = ((1 - p.y) / 2 * H - 10) + 'px';
}

// =====================================================================  TIMELINE
const T = { routes: ROUTE_T0, arrive: ROUTE_ARRIVE, dive: 14.0, clinic: 16.0, svc: 19.5, end: 27.5, dur: 32.0 };
const SVC = [['حشوات تجميلية', 19.5], ['تنظيف احترافي', 21.5], ['قلع الأسنان', 23.5], ['علاج العصب', 25.5]];

function mapShot(t) {
  // camera path in units; target looks at city / heads / university
  const c = V(0, 0, 0); const look = V(0, 0, 0);
  const Uv = V(UNI[0], 0, UNI[1]);
  if (t < 4) {                                   // descending establishing orbit
    const u = einout(t / 4.2), a = lerp(-.35, -.12, u);
    const R = lerp(3900, 2600, u), hgt = lerp(4300, 2300, u);
    c.set(Math.sin(a) * R, hgt, Math.cos(a) * R + 300); look.set(0, 0, 80);
  } else if (t < 10.4) {                          // follow the heads, then rise to see convergence
    const u = einout((t - 4) / 6.4); const a = lerp(-.12, .3, u);
    const R = lerp(2600, 1500, u), hgt = lerp(2300, 1500, u);
    c.set(Uv.x + Math.sin(a) * R, hgt, Uv.z + Math.cos(a) * R); look.set(lerp(0, Uv.x, u), 0, lerp(80, Uv.z + 60, u));
  } else if (t < T.dive) {                        // orbit the university
    const u = einout((t - 10.4) / 3.6); const a = lerp(.3, 1.25, u);
    const R = lerp(1500, 260, eout((t - 10.4) / 2.6)), hgt = lerp(1500, 150, eout((t - 10.4) / 2.6));
    c.set(Uv.x + Math.sin(a) * R, hgt, Uv.z + Math.cos(a) * R); look.copy(Uv).setY(8);
  } else {                                        // dive into the campus
    const u = ein((t - T.dive) / 2.0); const a = 1.25 + .5 * u;
    const R = lerp(260, 20, u), hgt = lerp(150, 60, u) + 240 * Math.sin(Math.PI * Math.min(1, (t - T.dive) / 1.2)) * (1 - u);
    c.set(Uv.x + Math.sin(a) * R, hgt, Uv.z + Math.cos(a) * R); look.copy(Uv).setY(lerp(8, 2, u));
  }
  return { c, look };
}
function endShot(t) {
  const u = eout((t - T.end) / 2.2); const Uv = V(UNI[0], 0, UNI[1]);
  const a = lerp(.6, .45, u), R = lerp(900, 2500, u), hgt = lerp(1300, 3400, u);
  return { c: V(Uv.x + Math.sin(a) * R, hgt, Uv.z + Math.cos(a) * R), look: V(Uv.x * .7, 0, Uv.z * .7 + 120) };
}

function updateMap(t, endMode) {
  const s = endMode ? endShot(t) : mapShot(t);
  mapCam.position.copy(s.c); mapCam.lookAt(s.look); mapCam.updateMatrixWorld();
  // dusk grade in the end card
  const dusk = endMode ? eout((t - T.end) / 1.4) : 0;
  map.background.setRGB(lerp(.933, .012, dusk), lerp(.957, .075, dusk), lerp(.969, .15, dusk));
  map.fog.color.copy(map.background);
  hemi.intensity = lerp(1.1, .35, dusk); sun.intensity = lerp(2.2, .25, dusk);
  slab.material.color.setRGB(lerp(.867, .03, dusk), lerp(.906, .12, dusk), lerp(.925, .2, dusk));
  roadMat.color.setRGB(lerp(1, .3, dusk), lerp(.99, .4, dusk), lerp(.97, .46, dusk)); roadMat.emissiveIntensity = lerp(.35, .05, dusk);
  // pins
  pins.forEach((p, i) => {
    const r = geo.routes[i] ? routes[i] : null;
    const pop = endMode ? 1 : back((t - (1.0 + i * .2)) / .35);
    p.g.scale.setScalar(Math.max(.001, pop) * (t < T.dive ? lerp(1, .55, seg(t, 10, 12)) : .5) * (endMode ? .6 : 1));
    const flash = r ? Math.max(0, 1 - Math.abs(t - r.t0) / .35) : 0;
    p.head.material.emissiveIntensity = .4 + 2.2 * flash;
    const show = endMode ? 0 : clamp((t - (1.2 + i * .2)) / .2) * (1 - seg(t, 9.2, 9.8));
    placeTag(p.el, p.g.position.clone().setY(40), mapCam, show);
  });
  // routes
  routes.forEach(r => {
    const u = endMode ? 1 : eout((t - r.t0) / r.dur) * (t >= r.t0 ? 1 : 0);
    const L = r.total * u; setReveal(r.core, r.core.userData.cum, L); setReveal(r.halo, r.halo.userData.cum, L);
    const pt = along(r.pts, r.core.userData.cum, L);
    const vis = !endMode && t >= r.t0 && u < .999;
    r.headM.visible = r.glow.visible = vis; r.headM.position.set(pt[0], 4, pt[1]); r.glow.position.copy(r.headM.position);
    const close = endMode ? 0 : seg(t, 10.6, 12.2); r.hm.opacity = endMode ? .3 : lerp(.38, .1, close); r.cm.opacity = endMode ? .55 : lerp(.95, .45, close); r.cm.color.setHex(endMode ? COL.tealHi : COL.tealHi);
  });
  // university
  const arr = seg(t, T.arrive, T.arrive + .5);
  ringMat.opacity = endMode ? .9 : eout(arr) * .9; ring.scale.setScalar(endMode ? 1.4 : lerp(.2, 1, eout(arr)));
  const pp = endMode ? ((t - T.end) % 1.2) / 1.2 : seg(t, T.arrive, T.arrive + 1.1);
  pulseMat.opacity = (1 - pp) * (arr > 0 || endMode ? .8 : 0); pulse.scale.setScalar(1 + pp * 6);
  beamMat.opacity = endMode ? .5 : .55 * eout(arr) * (1 - seg(t, 13.0, 14.0));
  uniMat.emissiveIntensity = endMode ? .5 : .35 * eout(arr);
  bldGroup.children.forEach(m => {
    const rise = endMode ? 1 : eout((t - (T.arrive + .2 + m.userData.d / 900)) / .6);
    m.scale.y = Math.max(.02, rise); m.visible = rise > 0 || true;
  });
  placeTag(uniTag, V(UNI[0], 80, UNI[1]), mapCam, endMode ? 0 : clamp((t - 10.3) / .25) * (1 - seg(t, 14.2, 14.5)));
}
function back(x, s = 1.7) { x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s); }

function updateClinic(t) {
  const lt = t - T.clinic;
  // lamp switches on
  const on = eout(lt / .35); key.intensity = 360 * on; lensGlow.material.opacity = .9 * on;
  key.target.position.set(0, 0, 0);
  // camera
  const cs = seg(t, T.clinic, T.svc);
  if (t < T.svc) { cam2.position.set(lerp(-1.2, .6, ease(cs)), lerp(1.8, 1.4, ease(cs)), lerp(10.5, 9.4, ease(cs))); cam2.lookAt(0, 1.2, 0); }
  // name card in, out
  const ci = back((t - T.clinic - .25) / .7, 1.3), co = ein((t - (T.svc - .35)) / .35);
  card.visible = t < T.svc;
  card.position.set(lerp(0, -5, co), lerp(1.25, 1.4, co) + .05 * Math.sin(t * 1.4), 0);
  card.rotation.set(lerp(-.25, 0, clamp(ci)) , lerp(1.4, -.18, clamp(ci)) + .06 * Math.sin(t * .9) - 1.2 * co, 0);
  card.scale.setScalar(Math.max(.01, Math.min(ci, 1.05)));
  // tooth: hidden during the card, then four services
  const st = t - T.svc; const showT = t >= T.svc - .3;
  tooth.visible = showT;
  let svc = st < 2 ? 0 : st < 4 ? 1 : st < 6 ? 2 : 3; const lt2 = st - svc * 2;
  jaw.visible = svc === 2 && showT; socket.visible = jaw.visible && lt2 > .9;
  cavity.visible = svc === 0 && showT; filling.visible = svc === 0 && showT;
  plaque.forEach(p => p.visible = svc === 1);
  pulp.visible = svc === 3;
  enamel.opacity = svc === 3 ? lerp(1, .2, eout(lt2 / .5)) : 1; enamel.depthWrite = !(svc === 3 && lt2 > .1);
  // base pose: arrive, then spin a quarter between services
  const arrive = eout((t - (T.svc - .3)) / .5);
  const turn = (svc + eout(lt2 / .35)) * Math.PI / 2 * .5;
  tooth.position.set(0, lerp(-3, .45, arrive) + .06 * Math.sin(t * 1.6), 0);
  tooth.rotation.set(.32 + (svc === 0 ? .25 * eout(lt2 / .4) : 0), -.6 + turn + .15 * Math.sin(t * .8), 0);
  if (t >= T.svc - .3) {
    const camZ = svc === 0 ? 11.5 : svc === 3 ? 12.5 : svc === 2 ? 14 : 12.5;
    const camY = svc === 0 ? 5.0 : svc === 2 ? 3.2 : 1.6;
    const pu = eout((t - (T.svc - .3)) / .6);
    cam2.position.set(lerp(.6, .2, pu), lerp(1.4, camY, pu), lerp(9.4, camZ, pu)); cam2.lookAt(0, svc === 2 ? .2 : svc === 0 ? .1 : -.5, 0);
  }
  // 1) filling
  if (svc === 0) { const f = eout((lt2 - .55) / .55); filling.scale.set(1, Math.max(.001, f * .35), .75); filling.position.y = .54 + .02 * f;
    darkMat.color.setRGB(lerp(.23, .9, f), lerp(.16, .88, f), lerp(.12, .85, f)); }
  // 2) cleaning: a sweep passes, plaque leaves along its normal
  if (svc === 1) {
    const sx = lerp(-1.8, 1.8, ease((lt2 - .3) / 1.1));
    plaque.forEach(p => { const k = eout((sx - p.userData.x * Math.cos(tooth.rotation.y)) / .5);
      p.position.copy(p.userData.v).addScaledVector(p.userData.n, k * 1.6); p.material.opacity = 1 - k; });
    sweep.material.opacity = .3 * Math.sin(Math.PI * clamp((lt2 - .3) / 1.1)); sweep.position.set(sx, .3, 1.6); sweep.rotation.z = .25;
  } else sweep.material.opacity = 0;
  // 3) extraction: gentle lift, no gore
  if (svc === 2) { const lift = einout((lt2 - .45) / .9); tooth.position.y = lerp(.35, 1.55, lift); tooth.rotation.z = .05 * Math.sin(lt2 * 22) * (1 - lift) * clamp(lt2 / .4); }
  // 4) root canal: canals glow, then turn to filled material from the apex up
  if (svc === 3) { const f = eout((lt2 - 1.15) / .5);
    pulpMat.color.setRGB(lerp(.85, .96, f), lerp(.2, .84, f), lerp(.29, .62, f)); pulpMat.emissive.setRGB(lerp(.69, .35, f), lerp(.06, .25, f), lerp(.16, .1, f));
    pulpMat.emissiveIntensity = 1.4 + .6 * Math.sin(lt2 * 9) * (1 - f); }
  // sparkle at each payoff
  const payoff = [1.15, 1.6, 1.45, 1.65][svc]; const sp = clamp(1 - Math.abs(lt2 - payoff) / .35);
  spark.material.opacity = st >= 0 ? sp : 0; spark.scale.setScalar(.6 + 1.2 * sp);
  spark.position.copy(tooth.position).add(V(.55, svc === 2 ? .9 : .75, .8));
  // hero FX
  const fxOn = eout((t - T.clinic) / .8);
  bokeh.forEach(b => { const d = b.userData; b.position.copy(d.p).add(V(.3 * Math.sin(t * .4 + d.ph), ((t * d.v + d.ph) % 22) - 11 - d.p.y * 0, 0));
    b.position.y = d.p.y + ((t * d.v * 2 + d.ph * 3) % 22) - 11; b.scale.setScalar(d.s); b.material.opacity = d.a * fxOn; });
  const ringOn = showT ? eout((t - (T.svc - .2)) / .6) : 0;
  rings.forEach((r, i) => { r.position.copy(tooth.position).add(V(0, -.3, 0)); r.rotation.set(Math.PI / 2 + .35 * Math.sin(t * .7 + i * 2) + (i - 1) * .3, .25 * Math.cos(t * .5 + i), t * (.6 + .25 * i) * (i % 2 ? -1 : 1));
    r.material.opacity = ringOn * (.55 - .12 * i) * (.75 + .25 * Math.sin(t * 3 + i)) + sp * .4; r.scale.setScalar(1 + .06 * sp); });
  halo.position.copy(tooth.position).add(V(0, -.2, -2.5)); halo.material.opacity = (showT ? .4 * ringOn : .35 * fxOn) + .3 * sp;
  halo.material.color.setHex(svc === 3 && showT ? 0x37E4FF : 0x2FE3D0);
  $('veil').style.opacity = 0;
}

let lastScene = null;
window.renderFrame = function (t) {
  // text track (one place to read)
  const hd = $('head');
  if (t < 3.9) text(hd, 'من كل مكان في بغداد…', t, .35, 3.85);
  else if (t < 9.9) text(hd, 'الطريق يبدأ من حيّك', t, 4.2, 9.8);
  else if (t < 14.2) text(hd, 'وينتهي في جامعة آشور', t, 10.25, 14.1);
  else if (t < T.svc) text(hd, '', t, 0, 0);
  else if (t < T.end) { const k = SVC.findLastIndex(s => t >= s[1]); text(hd, SVC[k][0], t, SVC[k][1] + .05, SVC[k][1] + 1.97); }
  else text(hd, '', t, 0, 0);
  $('sub').style.opacity = 0;
  $('veil').style.opacity = (t < 14.2 ? 1 : 0);
  const dark = t >= T.clinic && t < T.end;
  hd.style.color = dark ? '#FFFFFF' : '#0A2A4F';
  hd.style.textShadow = dark ? '0 0 30px rgba(47,227,208,.5), 0 3px 16px rgba(2,15,30,.9), 0 0 4px rgba(2,15,30,.8)' : 'none';
  // service counter + accent bar (agency-style lower-third grammar)
  const kk = $('kick'), bar = $('bar');
  if (t >= T.svc && t < T.end) { const k = SVC.findLastIndex(s => t >= s[1]); const a0 = SVC[k][1];
    text(kk, '0' + (k + 1) + ' / 04', t, a0, a0 + 1.97, 18);
    const w = eout((t - a0 - .1) / .4) * (1 - ease((t - (a0 + 1.75)) / .22)); bar.style.opacity = w; bar.style.width = (60 + 260 * w) + 'px'; }
  else { kk.style.opacity = 0; bar.style.opacity = 0; }
  // flash between worlds
  $('flash').style.opacity = clamp(1 - Math.abs(t - T.clinic) / .32) ** 1.4;
  // brand
  const b = eout((t - (T.end + .5)) / .6); const bd = $('brand'); bd.style.opacity = t > T.end ? b : 0; bd.style.transform = `translateY(${(1 - b) * 40}px)`;
  let scene, cam;
  if (t < T.clinic || t >= T.end) {
    updateMap(t, t >= T.end); scene = map; cam = mapCam;
    document.getElementById('pins').style.display = t >= T.end ? 'none' : 'block';
  } else {
    updateClinic(t); scene = clinic; cam = cam2;
    document.getElementById('pins').style.display = 'none';
  }
  renderer.render(scene, cam);
  return true;
};
window.META = { dur: T.dur };
window.ready = true;
