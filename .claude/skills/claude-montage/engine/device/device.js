// A real device (laptop, monitor or tv) that turns and moves, with the film on its glass. The film itself stays a page: here we only paint the device
// and say where the four corners of its glass are, so the writing on it is always sharp.
// rest: how it stands until a hand turns it: big, close, its right side nearer to us and its left out of the picture, like the reels of this trend.
// Sizes: the glass is 1 wide. A pose is { ry, rx, rz (turns), d (how far the camera is), x, y (moved sideways, up) }.
(() => {
const DEVICES = window.DEVICES = { // q: the corners of the glass, from its top left, clockwise. ratio: how wide the glass is for a height of 1
  laptop: { dim: .16, ratio: 1.5451, round: 30, tall: .692, q: [[-.49999, .33104, -.47406], [.50001, .33104, -.47406], [.50001, -.27721, -.25294], [-.49999, -.27721, -.25294]], rest: { ry: -0.1062, rx: 0.2, rz: 0, d: 2.8559, x: -0.1912, y: -0.0625 }, rx: [-.3, 1.1] },
  monitor: { ratio: 1.8694, round: 0, tall: .792, q: [[-.501, .37058, .04527], [.501, .37058, .04527], [.501, -.16473, .07286], [-.501, -.16473, .07286]], rest: { ry: -0.505, rx: 0.09, rz: 0, d: 2.4816, x: -0.1716, y: -0.0812 }, rx: [-.9, 1.1] },
  tv: { ratio: 1.7587, round: 0, tall: .642, q: [[-.5, .31428, .02897], [.5, .31428, .02897], [.5, -.25433, .02897], [-.5, -.25433, .02897]], rest: { ry: -0.4966, rx: 0.05, rz: 0, d: 2.8779, x: -0.1402, y: 0.0234 }, rx: [-.9, 1.1] },
};
// the light of each room, taken from its photo: colour, strength, where it comes from. env: how much the room mirrors in the metal
const LIGHT = { warm: { key: ['#ffd9b4', 2.1, [2.6, 2.2, 1.6]], rim: ['#ff8a3c', 3, [-1, 2.4, -2.6]], env: 1.5 }, lamp: { key: ['#ffe2c4', 2.1, [2.8, 2, 1.8]], rim: ['#ffb070', 2.2, [2, 2.2, -2.4]], env: 1.6 }, city: { key: ['#ffe0c6', 1.7, [2.6, 1.4, 2]], rim: ['#9db8ff', 2.4, [-2.2, 2.6, -2]], env: 1.7 }, day: { key: ['#fff0d8', 3.4, [-2.6, 3, 2.2]], rim: ['#ffffff', 1.6, [2.4, 2, -2]], env: 1.25 } };
const KEYS = ['ry', 'rx', 'rz', 'd', 'x', 'y'], cl = (v, a, b) => Math.max(a, Math.min(b, v)), io = p => { p = cl(p, 0, 1); return p * p * p * (p * (p * 6 - 15) + 10); }, out = p => 1 - (1 - cl(p, 0, 1)) ** 4;
const get = u => new Promise((ok, no) => { const q = new XMLHttpRequest(); q.open('GET', u); q.responseType = 'arraybuffer'; q.onload = () => q.response?.byteLength ? ok(q.response) : no(new Error('the device file is missing: ' + u)); q.onerror = () => no(new Error('the device file is missing: ' + u)); q.send(); });

// where the device is at a moment of the film
const MOVES = window.MOVES = {
  still: () => ({}),
  fly: (t, r) => { const e = out(t / 1.7); return { d: r.d * (1 + 2.1 * (1 - e)), ry: r.ry - 1.05 * (1 - e), rz: r.rz + .34 * (1 - e), rx: r.rx + .3 * (1 - e), x: r.x * e, y: r.y + .1 * (1 - e) }; },
};
window.poseAt = (t, { move, rest, tape, dur }) => {
  if (move === 'tape' && tape?.length) { let i = tape.findIndex(q => q[0] >= t); if (i < 0) i = tape.length - 1; const a = tape[Math.max(0, i - 1)], b = tape[i], k = b[0] > a[0] ? cl((t - a[0]) / (b[0] - a[0]), 0, 1) : 1; return Object.fromEntries(KEYS.map((n, j) => [n, a[j + 1] + (b[j + 1] - a[j + 1]) * k])); }
  const p = { ...rest, ...(MOVES[move] || MOVES.still)(t, rest, dur) }; p.ry += Math.sin(t * .62) * .028; p.rx += Math.sin(t * .47 + 1) * .01; p.y += Math.sin(t * .8) * .004; return p; // never completely frozen
};
window.restPose = (kind, own) => { const r = { ...DEVICES[kind].rest }; for (const k of KEYS) if (Number.isFinite(own?.[k])) r[k] = own[k]; return window.clampPose(kind, r); };
window.clampPose = (kind, p) => ({ ...p, rx: cl(p.rx, ...DEVICES[kind].rx), rz: cl(p.rz, -1.2, 1.2), d: cl(p.d, 1.7, 9), x: cl(p.x, -1.1, 1.1), y: cl(p.y, -.9, .9) });

window.makeDevice = async (kind, canvas, engine) => {
  const T = window.THREE3, D = DEVICES[kind], R = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true }); R.setPixelRatio(window.self !== window.top ? .75 : window.devicePixelRatio || 1); /* the little preview: a full-size picture there fills the graphics card, and the browser starts to flicker */ R.setSize(1080, 1920, false); R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = 1;
  const scene = new T.Scene, cam = new T.PerspectiveCamera(26, 1080 / 1920, .05, 40), hold = new T.Group, key = new T.DirectionalLight, rim = new T.DirectionalLight, face = new T.PointLight('#e9eefc', .16, 1.6, 2); scene.add(hold, key, rim);
  const gltf = await new Promise(async (ok, no) => { try { new T.GLTFLoader().parse(await get(`${engine}/device/${kind}.glb`), '', ok, no); } catch (e) { no(e); } }); hold.add(gltf.scene); const mid = D.q.reduce((a, q) => a.map((v, i) => v + q[i] / 4), [0, 0, 0]); face.position.set(mid[0], mid[1], mid[2] + .3); hold.add(face);
  const dark = new Set; gltf.scene.traverse(o => { const m = o.material; if (m?.map) m.map.anisotropy = 8; if (m && D.dim && !dark.has(m)) { dark.add(m); m.color.multiplyScalar(D.dim); } }); const P = new T.PMREMGenerator(R); let env = null; const v = new T.Vector3;
  return {
    light(room, photo) { // the room's own photo is what the metal mirrors
      const L = LIGHT[room] || LIGHT.warm; for (const [l, n] of [[key, 'key'], [rim, 'rim']]) { l.color.set(L[n][0]); l.intensity = L[n][1]; l.position.set(...L[n][2]); }
      const c = Object.assign(document.createElement('canvas'), { width: 1024, height: 512 }), x = c.getContext('2d'); x.filter = 'saturate(.5)'; for (let i = 0; i < 4; i++) { x.save(); x.translate(i * 256 + (i % 2 ? 256 : 0), 0); x.scale(i % 2 ? -1 : 1, 1); x.drawImage(photo, 0, 0, photo.width, photo.height, 0, 0, 256, 512); x.restore(); } x.filter = 'none'; const g = x.createRadialGradient(700, 120, 10, 700, 120, 150); g.addColorStop(0, L.key[0]); g.addColorStop(1, L.key[0] + '00'); x.fillStyle = g; x.fillRect(0, 0, 1024, 512);
      const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; const s = new T.Scene, ball = new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.MeshBasicMaterial({ map: tx, side: T.BackSide })); s.add(ball); env?.dispose(); env = P.fromScene(s, .02); scene.environment = env.texture; scene.environmentIntensity = L.env; tx.dispose(); ball.geometry.dispose(); ball.material.dispose();
    },
    draw(p) {
      hold.rotation.set(p.rx, p.ry, p.rz, 'YXZ'); hold.rotation.order = 'XYZ'; hold.rotation.set(p.rx, p.ry, p.rz); hold.position.set(p.x, p.y, 0); cam.position.set(0, .02 * p.d, p.d); cam.lookAt(0, .02 * p.d, 0); cam.updateMatrixWorld(); hold.updateMatrixWorld(); R.render(scene, cam);
      const px = q => { v.set(...q).applyMatrix4(hold.matrixWorld).project(cam); return [(v.x + 1) * 540, (1 - v.y) * 960]; }, c = D.q.map(px); let a = 0; c.forEach((q, i) => { const n = c[(i + 1) % 4]; a += q[0] * n[1] - n[0] * q[1]; }); // the area is negative when we look at its back
      return { corners: c, seen: a / 2 > 2500, foot: px([0, -D.tall / 2, 0]), wide: 4158 / p.d };
    },
  };
};
})();
