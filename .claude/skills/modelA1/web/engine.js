// Deterministic frame renderer with true shutter motion blur:
// each output frame = average of N sub-frame renders spread over the shutter
// interval (centred, 180 deg default). Blur therefore always matches the motion.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
// Shot module chosen by ?shots=<url> (default: the five example shots). It must export SHOTS = { name: shot }.
const SHOTS_URL = new URLSearchParams(location.search).get('shots') || '/shots/examples.js';
let TESTS;
try { ({ SHOTS: TESTS } = await import(SHOTS_URL)); if (!TESTS) throw new Error('shots module must export SHOTS'); }
catch (e) { window.__err = `cannot load ${SHOTS_URL}: ${e.message}`; throw e; }
window.SHOT_NAMES = Object.keys(TESTS);

let R, scene, camera, test, W, H, opt, rtSub, rtAcc, quadCam, accScene, accMat, outScene, ovCanvas, ovCtx, ovTex, ovScene;
window.META = [];

function quad(mat) { const s = new THREE.Scene(); s.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat)); return s; }

window.setup = async (name, w, h, o = {}) => {
  W = w; H = h; test = TESTS[name];
  if (!test) throw new Error(`unknown shot "${name}"; available: ${Object.keys(TESTS).join(', ')}`);
  opt = Object.assign({ fps: 30, samples: test.samples || 8, shutter: test.shutter ?? 0.5 }, o);
  R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  R.setPixelRatio(1); R.setSize(W, H);
  R.toneMapping = THREE.NeutralToneMapping; R.toneMappingExposure = 1.0;
  R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(R.domElement);
  scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(R);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 500);
  for (const f of (test.fonts || ['900 100px "Inter Display"', '800 100px "Inter Display"'])) await document.fonts.load(f);
  test.build({ THREE, scene, camera, R, W, H });
  // >= 8 sub-frames: anti-aliasing comes from per-sub-frame sub-pixel jitter (no MSAA needed)
  rtSub = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: opt.samples >= 8 ? 0 : 4 });
  R.shadowMap.autoUpdate = false;
  rtAcc = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
  quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  accMat = new THREE.ShaderMaterial({
    uniforms: { tex: { value: null }, w: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: 'uniform sampler2D tex; uniform float w; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tex, vUv) * w; }',
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    depthTest: false, depthWrite: false, transparent: true,
  });
  accScene = quad(accMat);
  outScene = quad(new THREE.MeshBasicMaterial({ map: rtAcc.texture }));
  if (test.overlay) {
    ovCanvas = document.createElement('canvas'); ovCanvas.width = W; ovCanvas.height = H;
    ovCtx = ovCanvas.getContext('2d');
    ovTex = new THREE.CanvasTexture(ovCanvas); ovTex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.MeshBasicMaterial({ map: ovTex, transparent: true, depthTest: false, premultipliedAlpha: false });
    m.color.setScalar(test.overlayGain || 1.0);
    ovScene = quad(m);
  }
  window.DURATION = test.duration;
  return { duration: test.duration, samples: opt.samples, shutter: opt.shutter };
};

function halton(i, b) { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }

function apply(t) { test.update(Math.max(0, Math.min(test.duration, t)), { THREE, scene, camera, W, H }); camera.updateMatrixWorld(); }

window.renderFrame = (f) => {
  const N = opt.samples, fps = opt.fps;
  R.setRenderTarget(rtAcc); R.setClearColor(0x000000, 0); R.clear();
  accMat.uniforms.w.value = 1 / N; accMat.uniforms.tex.value = rtSub.texture;
  for (let s = 0; s < N; s++) {
    const t = f / fps + ((s + 0.5) / N - 0.5) * opt.shutter / fps;
    apply(t);
    // shadows: every sub-frame when shadow casters move fast (blur test), else once per output frame
    if (s === 0 || test.subframeShadows) R.shadowMap.needsUpdate = true;
    const jx = halton(s + 1 + f * N, 2) - 0.5, jy = halton(s + 1 + f * N, 3) - 0.5;
    camera.setViewOffset(W, H, jx, jy, W, H);
    R.setRenderTarget(rtSub); R.setClearColor(test.clear ?? 0x000000, 1); R.clear();
    R.render(scene, camera);
    if (ovScene) {
      ovCtx.clearRect(0, 0, W, H); test.overlay(ovCtx, Math.max(0, t), W, H); ovTex.needsUpdate = true;
      R.autoClear = false; R.render(ovScene, quadCam); R.autoClear = true;
    }
    R.setRenderTarget(rtAcc); R.autoClear = false; R.render(accScene, quadCam); R.autoClear = true;
  }
  camera.clearViewOffset();
  R.setRenderTarget(null); R.render(outScene, quadCam);
  // ground-truth record at the frame's centre time
  apply(f / fps);
  const m = { f, t: +(f / fps).toFixed(4), cam: camera.position.toArray().map(v => +v.toFixed(5)) };
  const d = new THREE.Vector3(); camera.getWorldDirection(d); m.dir = d.toArray().map(v => +v.toFixed(6));
  if (test.meta) Object.assign(m, test.meta(f / fps, camera));
  window.META.push(m);
  return true;
};
window.ready = true;
