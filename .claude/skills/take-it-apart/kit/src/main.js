import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { buildAircraft, V } from './air.js';

const REC = location.hash.includes('rec');
// words of the site, set in page.html. rtl:true shows the other side of the machine, so it faces left and the text stands on the right
const SITE = { word: 'BLACKBIRD', font: '"Big Shoulders Stencil"', labels: ['Inlet spike', 'Compressor', 'Bypass tubes', 'Turbine', 'Afterburner', 'Ejector nozzle'], alt: 85069, sound: ['Sound on', 'Sound off'], rtl: false, ...window.SITE }, F = SITE.rtl ? -1 : 1;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }, mix = (a, b, t) => a + (b - a) * t;
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/* ---------- renderer ---------- */
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('gl'), antialias: false, preserveDrawingBuffer: REC });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 16 / 9, .1, 4000);

/* ---------- painted textures (plan view of the whole jet, drawn in code) ---------- */
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
function tex(c, srgb) { const t = new THREE.CanvasTexture(c); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }
function planTextures() {
  const W = 4096, H = 2048, X = s => s / 33 * W, Y = y => H - (y + 8.6) / 17.2 * H;
  const [c, g] = canvas(W, H), [r, q] = canvas(W, H), [b, k] = canvas(W, H);
  g.fillStyle = '#17191d'; g.fillRect(0, 0, W, H); q.fillStyle = '#8a8a8a'; q.fillRect(0, 0, W, H); k.fillStyle = '#808080'; k.fillRect(0, 0, W, H);
  for (let i = 0; i < 1500; i++) { // weathering
    const x = rnd() * W, y = rnd() * H, w = 40 + rnd() * 320, h = 6 + rnd() * 70, v = rnd();
    g.fillStyle = v > .5 ? `rgba(70,76,88,${.03 + rnd() * .06})` : `rgba(4,4,6,${.05 + rnd() * .1})`; g.fillRect(x, y, w, h);
    q.fillStyle = v > .5 ? `rgba(60,60,60,${rnd() * .22})` : `rgba(200,200,200,${rnd() * .2})`; q.fillRect(x, y, w, h);
  }
  const line = (pts, w = 2, a = .85) => { for (const [cx, col] of [[g, `rgba(3,3,4,${a})`], [k, 'rgba(20,20,20,.9)']]) { cx.strokeStyle = col; cx.lineWidth = w; cx.beginPath(); pts.forEach(([s, y], i) => i ? cx.lineTo(X(s), Y(y)) : cx.moveTo(X(s), Y(y))); cx.stroke(); } };
  const riv = (s0, y0, s1, y1) => { const n = Math.hypot(X(s1) - X(s0), Y(y1) - Y(y0)) / 11; for (let i = 0; i < n; i++) { const t = i / n, x = X(mix(s0, s1, t)), y = Y(mix(y0, y1, t)); g.fillStyle = 'rgba(120,128,140,.22)'; g.fillRect(x, y, 2, 2); k.fillStyle = '#b0b0b0'; k.fillRect(x, y, 2, 2); } };
  for (let s = 5.2; s < 31; s += 1.3) { line([[s, -1.95], [s, 1.95]]); riv(s + .06, -1.95, s + .06, 1.95); riv(s - .06, -1.95, s - .06, 1.95); }
  for (const y of [-1.2, -.45, .45, 1.2]) { line([[3, y], [31, y]], 1.6); riv(5.2, y + .05, 31, y + .05); }
  for (const m of [-1, 1]) {
    for (let y = 1.95; y < 8.5; y += .5) { line([[17, m * y], [29.4, m * y]], 1.5, .6); riv(18, m * (y + .05), 29, m * (y + .05)); }
    for (let s = 18; s < 29.4; s += 1.15) line([[s, m * 1.9], [s, m * 8.5]], 1.5, .6);
    for (let i = 0; i < 90; i++) { const y = 1.95 + i * .073; k.fillStyle = i % 2 ? 'rgba(255,255,255,.06)' : 'rgba(0,0,0,.06)'; k.fillRect(X(20), Y(m * y) - 5, X(28.6) - X(20), 9); } // corrugation
    g.strokeStyle = 'rgba(186,38,30,.8)'; g.lineWidth = 3.4; // red walk lines
    g.beginPath(); [[21.2, 1.75], [23.2, 2.9], [28, 2.9], [28, 1.75]].forEach(([s, y], i) => i ? g.lineTo(X(s), Y(m * y)) : g.moveTo(X(s), Y(m * y))); g.stroke();
    g.beginPath(); [[24.4, 5.1], [27.6, 7.2], [28.2, 7.2], [28.2, 5.1], [24.4, 5.1]].forEach(([s, y], i) => i ? g.lineTo(X(s), Y(m * y)) : g.moveTo(X(s), Y(m * y))); g.stroke();
    g.fillStyle = 'rgba(200,48,38,.85)'; g.font = '600 20px sans-serif';
    for (const s of [21.9, 24.2, 26.4]) { g.save(); g.translate(X(s), Y(m * 2.75)); g.rotate(m > 0 ? Math.PI : 0); g.fillText('NO STEP', 0, 0); g.restore(); }
    g.save(); g.translate(X(m > 0 ? 16.6 : 12.1), Y(m * 1.33)); g.rotate(m > 0 ? Math.PI : 0); g.fillStyle = 'rgba(205,210,216,.8)'; g.font = '700 44px "Big Shoulders Stencil",sans-serif'; g.fillText('U.S. AIR FORCE', 0, 14); g.restore();
  }
  return { map: tex(c, 1), rough: tex(r), bump: tex(b) };
}
function finTexture(flip) {
  const [c, g] = canvas(1024, 512); g.fillStyle = '#17191d'; g.fillRect(0, 0, 1024, 512);
  for (let i = 0; i < 200; i++) { g.fillStyle = `rgba(${rnd() > .5 ? '80,86,98' : '0,0,0'},${rnd() * .09})`; g.fillRect(rnd() * 1024, rnd() * 512, 200, 30); }
  g.strokeStyle = 'rgba(0,0,0,.8)'; g.lineWidth = 3; for (let y = 60; y < 512; y += 105) { g.beginPath(); g.moveTo(0, y); g.lineTo(1024, y); g.stroke(); }
  g.save(); if (flip) { g.translate(1024, 0); g.scale(-1, 1); }
  g.fillStyle = '#b52a22'; g.font = '800 118px "Big Shoulders Stencil",sans-serif'; g.textAlign = 'center'; g.fillText('17972', flip ? 1024 - 610 : 610, 330); g.restore();
  return tex(c, 1);
}
function noiseTex(n = 512, oct = 5) {
  const [c, g] = canvas(n, n), im = g.createImageData(n, n), f = new Float32Array(n * n); let amp = 1, tot = 0;
  for (let o = 0, cell = 128; o < oct; o++, cell >>= 1, amp *= .55) { const m = n / cell, L = Array.from({ length: m * m }, rnd); tot += amp;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = x / cell | 0, j = y / cell | 0, u = ss(0, 1, x / cell - i), v = ss(0, 1, y / cell - j), i1 = (i + 1) % m, j1 = (j + 1) % m; f[y * n + x] += amp * mix(mix(L[j * m + i], L[j * m + i1], u), mix(L[j1 * m + i], L[j1 * m + i1], u), v); } }
  for (let i = 0; i < n * n; i++) { const v = f[i] / tot * 255; im.data.set([v, v, v, 255], i * 4); } g.putImageData(im, 0, 0); return tex(c);
}

/* ---------- worlds ---------- */
const NOISE = noiseTex();
const skyU = { uFly: { value: 0 }, uN: { value: NOISE }, uT: { value: 0 }, uF: { value: F }, uSun: { value: new THREE.Vector3(-.93, .05, -.22 * F).normalize() } };
const skyFrag = `uniform float uFly,uT,uF;uniform sampler2D uN;uniform vec3 uSun;varying vec3 vD;
  float h(vec3 p){return fract(sin(dot(p,vec3(12.9,78.2,37.7)))*43758.5);}
  void main(){vec3 d=normalize(vD);vec3 c;
    if(uFly<.5){float e=max(d.y,0.);float s=max(dot(d,uSun),0.);
      c=mix(vec3(.86,.30,.10),vec3(.30,.13,.17),smoothstep(0.,.11,e));c=mix(c,vec3(.045,.065,.13),smoothstep(.07,.34,e));c=mix(c,vec3(.010,.015,.035),smoothstep(.3,.9,e));
      c*=.35+.9*pow(s,1.6);c+=vec3(1.,.5,.2)*(pow(s,24.)*.28+pow(s,900.)*5.);
      float a=atan(d.z,d.x);float cl=texture2D(uN,vec2(a*.55,e*5.)).r;c=mix(c,c*vec3(.35,.3,.38),smoothstep(.5,.72,cl)*smoothstep(.02,.08,e)*(1.-smoothstep(.2,.4,e)));
      float m=.016+.03*texture2D(uN,vec2(a*.8,.3)).r+.012*texture2D(uN,vec2(a*4.,.7)).r;c=mix(vec3(.035,.022,.03),c,smoothstep(m-.0015,m+.0015,d.y));
    }else{float e=d.y+.10;
      c=mix(vec3(.10,.30,.72),vec3(.012,.035,.13),smoothstep(0.,.09,e));c=mix(c,vec3(.0015,.003,.012),smoothstep(.05,.30,e));c+=vec3(.55,.78,1.)*exp(-abs(e)*70.)*.9;
      vec3 q=floor(d*620.);float st=step(.9988,h(q));c+=st*smoothstep(.1,.4,e)*vec3(.7)*h(q+3.);
      float s=max(dot(d,normalize(vec3(-.35,.5,-.8*uF))),0.);c+=vec3(1.,.95,.85)*(pow(s,1400.)*22.+pow(s,60.)*.12);
      if(e<0.){vec2 p=d.xz/(-e+.012)*.055;p.x-=uT*.05;float n=texture2D(uN,p).r*.6+texture2D(uN,p*3.1+.3).r*.4;float n2=texture2D(uN,p*.4+.6).r;float cl=smoothstep(.46,.68,n*.7+n2*.36);
        vec3 g=mix(vec3(.008,.045,.13),vec3(.018,.085,.19),n2);vec3 k=mix(g,vec3(.62,.72,.84),cl);c=mix(vec3(.45,.68,.98),k,1.-exp(e*9.)*.95);}
    }gl_FragColor=vec4(c,1.);}`;
const sky = new THREE.Mesh(new THREE.SphereGeometry(1500, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, toneMapped: false, uniforms: skyU, vertexShader: 'varying vec3 vD;void main(){vD=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: skyFrag }));
scene.add(sky);
// two reflection maps: runway at dusk (with long softboxes) and high altitude
const pm = new THREE.PMREMGenerator(renderer), envScene = new THREE.Scene(), envSky = sky.clone(); envScene.add(envSky);
const strip = (x, y, z, w, h, c, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z * F); m.lookAt(0, 0, 0); envScene.add(m); return m; };
const strips = [strip(0, 60, -26, 150, 7, '#ffd9b8', 7), strip(0, 60, 34, 150, 5, '#a8c4ff', 6), strip(80, 26, 50, 60, 8, '#9db9ff', 3.5), strip(-80, 20, -40, 60, 20, '#ff8a4a', 4)];
const env0 = pm.fromScene(envScene, .01, 1, 3000).texture;
strips.forEach(s => s.visible = false); skyU.uFly.value = 1; const sunS = strip(-35, 50, -80, 60, 60, '#fff2dd', 12); const env1 = pm.fromScene(envScene, .01, 1, 3000).texture; skyU.uFly.value = 0; sunS.visible = false;

const ground = new THREE.Group(); scene.add(ground);
const GY = -2.3;
const mirror = new Reflector(new THREE.PlaneGeometry(900, 900), { textureWidth: REC ? 960 : 720, textureHeight: REC ? 540 : 405, clipBias: .003, multisample: 0,
  shader: { name: 'tarmac', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uN: { value: NOISE }, uGlow: { value: 0 }, uGx: { value: -16 } },
    vertexShader: 'uniform mat4 textureMatrix;varying vec4 vU;varying vec3 vW;void main(){vU=textureMatrix*vec4(position,1.);vW=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform sampler2D tDiffuse,uN;uniform float uGlow,uGx;varying vec4 vU;varying vec3 vW;
    void main(){vec2 p=vW.xz;float n=texture2D(uN,p*.021).r,f=texture2D(uN,p*.37).r,g=texture2D(uN,p*2.3).r;float wet=smoothstep(.42,.62,n);
      vec2 u=vU.xy/vU.w;vec3 r=vec3(0.);float b=mix(.011,.0015,wet);for(int i=-3;i<=3;i++){r+=texture2D(tDiffuse,u+vec2(float(i)*.35*b,float(i)*b)+(f-.5)*mix(.02,.003,wet)).rgb;}r/=7.;
      vec3 base=vec3(.020,.019,.022)*(.55+.6*f+.5*g);float seam=min(abs(fract(p.x/7.5+.5)-.5)*7.5,abs(fract(p.y/7.5)-.5)*7.5);base*=mix(.35,1.,smoothstep(.02,.07,seam));
      float ln=smoothstep(.16,.12,abs(p.y-13.))+smoothstep(.16,.12,abs(p.y+13.));ln*=smoothstep(.3,.5,f+.12);base=mix(base,vec3(.34,.22,.05)*.55,ln*.8);
      vec3 V=normalize(cameraPosition-vW);float fr=.05+.95*pow(1.-max(V.y,0.),4.);vec3 c=base*1.25+r*mix(.10+.35*fr,.32+.62*fr,wet);
      float ao=exp(-pow(max(abs(p.x)-15.,0.)*.25,2.)-pow(p.y*.20,2.));c*=1.-.55*ao;
      vec2 q=p-vec2(uGx-3.,0.);c+=uGlow*vec3(1.,.36,.10)*(exp(-dot(q*vec2(.13,.3),q*vec2(.13,.3)))*.5)*(.5+f);
      float D=length(p);c=mix(c,vec3(.10,.045,.04),smoothstep(60.,420.,D)*.85);gl_FragColor=vec4(c,1.);}` } });
mirror.rotation.x = -Math.PI / 2; mirror.position.y = GY; ground.add(mirror);
{ // runway edge lights
  const n = 120, g = new THREE.SphereGeometry(.09, 8, 8), im = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: '#fff' }), n), m = new THREE.Matrix4(), col = new THREE.Color();
  for (let i = 0; i < n; i++) { const sd = i % 2 ? 1 : -1; m.makeTranslation(-260 + (i >> 1) * 9, GY + .18, sd * 24); im.setMatrixAt(i, m); im.setColorAt(i, col.set(i % 14 < 2 ? '#ff5a2a' : '#ffe2b0').multiplyScalar(5)); } ground.add(im);
}
// the name behind the jet
const wordMat = new THREE.MeshBasicMaterial({ transparent: true, toneMapped: false, depthWrite: false });
const word = new THREE.Mesh(new THREE.PlaneGeometry(50, 12.5), wordMat); word.position.set(-14, 6.2, -14 * F); ground.add(word);

/* ---------- light ---------- */
const sun = new THREE.DirectionalLight('#ffb27a', 3.4); sun.position.set(-34, 16, -26 * F); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -22, right: 22, top: 18, bottom: -18, near: 1, far: 100 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .03;
const key = new THREE.SpotLight('#cfdcff', 900, 90, .75, .8, 1.7); key.position.set(16, 20, 20 * F); key.target.position.set(0, 0, 0);
const fire = new THREE.PointLight('#ff7a30', 0, 40, 1.6); fire.position.set(-16, .3, 0);
const hemi = new THREE.HemisphereLight('#c9d4ff', '#4a3a34', .25);
scene.add(hemi, sun, key, key.target, fire);

/* ---------- materials ---------- */
let M, jet, heatU = { value: 0 }, wire;
function materials() {
  const T = planTextures(), S = (o) => new THREE.MeshStandardMaterial(o);
  const hot = m => { m.onBeforeCompile = s => { s.uniforms.uHeat = heatU; s.vertexShader = 'attribute float aHeat;varying float vHeat;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvHeat=aHeat;'); s.fragmentShader = 'uniform float uHeat;varying float vHeat;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat hh=clamp(vHeat*uHeat+uHeat*uHeat*.035,0.,1.);totalEmissiveRadiance+=mix(vec3(.5,.02,.0),vec3(1.6,.55,.12),hh)*hh*hh*1.5;'); }; return m; };
  const paint = hot(S({ map: T.map, roughnessMap: T.rough, roughness: .82, metalness: .35, bumpMap: T.bump, bumpScale: 1.1, side: THREE.FrontSide }));
  const heatC = (() => { const [c, g] = canvas(512, 64), gr = g.createLinearGradient(0, 0, 512, 0);[['#8f7a5c', 0], ['#b0763c', .25], ['#7a4a63', .45], ['#41598f', .62], ['#8b8f95', .8], ['#8f7a5c', 1]].forEach(([k, a]) => gr.addColorStop(a, k)); g.fillStyle = gr; g.fillRect(0, 0, 512, 64); for (let i = 0; i < 500; i++) { g.fillStyle = `rgba(${rnd() > .5 ? '255,255,255' : '0,0,0'},${rnd() * .12})`; g.fillRect(rnd() * 512, 0, 1 + rnd() * 3, 64); } return tex(c, 1); })();
  const f0 = finTexture(false);
  return { paint, paintFlat: S({ color: '#17191d', roughness: .6, metalness: .3 }), nozzle: hot(S({ color: '#4a4138', roughness: .5, metalness: .85 })), spike: hot(S({ color: '#1b1d21', roughness: .42, metalness: .5 })),
    inner: S({ color: '#8d8468', roughness: .5, metalness: .75, side: THREE.BackSide }), frame: S({ color: '#a89a72', roughness: .42, metalness: .8, side: THREE.DoubleSide }), tank: S({ color: '#b9bec6', roughness: .3, metalness: .95 }),
    glass: new THREE.MeshPhysicalMaterial({ color: '#1a0f06', roughness: .06, metalness: .2, clearcoat: 1, envMapIntensity: 2.2 }), finL: hot(S({ map: f0, roughness: .55, metalness: .35 })), finR: hot(S({ map: finTexture(true), roughness: .55, metalness: .35 })),
    steel: S({ color: '#9aa1a9', roughness: .42, metalness: 1 }), chrome: S({ color: '#dfe3e8', roughness: .14, metalness: 1 }), blue: S({ color: '#5f78ac', roughness: .46, metalness: 1 }), copper: S({ color: '#c47a45', roughness: .3, metalness: 1 }), gold: S({ color: '#d9a650', roughness: .28, metalness: 1 }),
    heat: S({ map: heatC, roughness: .3, metalness: 1 }), heatD: S({ map: heatC, roughness: .36, metalness: 1, side: THREE.DoubleSide }), dark: S({ color: '#22252a', roughness: .6, metalness: .4 }), dark2: S({ color: '#0b0c0e', roughness: .5, metalness: .6, side: THREE.DoubleSide }),
    seat: S({ color: '#5d6148', roughness: .8 }), seat2: S({ color: '#a9392c', roughness: .7 }), screen: S({ color: '#091512', emissive: '#2fae7c', emissiveIntensity: .55 }), tire: S({ color: '#9a9da3', roughness: .55, metalness: .55 }), white: S({ color: '#d6d8da', roughness: .4, metalness: .3 }) };
}

/* ---------- afterburners: shock diamonds ---------- */
const flameU = { uP: { value: 0 }, uT: { value: 0 }, uLen: { value: 1 } }, flames = [];
function makeFlames() {
  const mat = (inner) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false, uniforms: { ...flameU, uIn: { value: inner } },
    vertexShader: 'varying vec2 vU;varying vec3 vN,vE;uniform float uIn,uLen;void main(){vU=uv;float x=uv.y;vec3 p=position;float k=1.-x;float d=.72+.28*abs(cos(k*20.*uLen));p.xz*=uIn>.5?d*(1.-k*.75):(.82+k*.5)*(1.-k*.55);vN=normalMatrix*vec3(normal.x,0.,normal.z);vec4 e=modelViewMatrix*vec4(p,1.);vE=-e.xyz;gl_Position=projectionMatrix*e;}',
    fragmentShader: 'uniform float uP,uT,uIn,uLen;varying vec2 vU;varying vec3 vN,vE;void main(){float k=1.-vU.y;float f=pow(abs(dot(normalize(vN),normalize(vE))),1.6);float fl=.9+.1*sin(uT*70.+k*30.);float dm=pow(abs(cos(k*20.*uLen)),8.);vec3 c=uIn>.5?mix(vec3(.55,.62,1.)*.55,vec3(1.6,1.1,.75),dm)*(1.-smoothstep(.1,1.,k)):mix(vec3(1.,.42,.14),vec3(.55,.22,.75),smoothstep(0.,.6,k))*pow(1.-k,1.7)*.62;gl_FragColor=vec4(c*f*fl*uP*1.7,1.);}' });
  for (const sd of [-1, 1]) for (const i of [0, 1]) { const g = new THREE.CylinderGeometry(i ? .4 : .66, i ? .4 : .66, 9, 40, 90, true); const m = new THREE.Mesh(g, mat(i)); m.rotation.z = -Math.PI / 2; m.position.set(16 - 28.2 - 4.5, .06, sd * 4); m.frustumCulled = false; jet.root.add(m); flames.push(m); }
  const d = new THREE.CircleGeometry(.6, 40); for (const sd of [-1, 1]) { const m = new THREE.Mesh(d, new THREE.ShaderMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, uniforms: flameU, vertexShader: 'varying vec2 v;void main(){v=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float uP;varying vec2 v;void main(){float r=length(v)*2.;gl_FragColor=vec4(mix(vec3(2.2,1.5,.9),vec3(1.3,.35,.06),r)*uP*(1.-r*r*.6),1.);}' })); m.rotation.y = -Math.PI / 2; m.position.set(16 - 27.2, .06, sd * 4); jet.root.add(m); flames.push(m); }
}
// speed streaks for flight
const streaks = (() => { const n = 150, P = []; for (let i = 0; i < n; i++) { const a = rnd() * 6.28, r = 7 + rnd() * 40, x = (rnd() - .5) * 220, l = 3 + rnd() * 12; P.push(x, Math.sin(a) * r, Math.cos(a) * r, x - l, Math.sin(a) * r, Math.cos(a) * r); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); const m = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: '#bcd8ff', transparent: true, opacity: .16, blending: THREE.AdditiveBlending, depthWrite: false })); m.frustumCulled = false; m.visible = false; scene.add(m); return m; })();

/* ---------- post ---------- */
let comp, bloom, grade;
function post() {
  const rt = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, samples: 4 });
  comp = new EffectComposer(renderer, rt); comp.addPass(new RenderPass(scene, cam)); bloom = new UnrealBloomPass(new THREE.Vector2(640, 360), .34, .7, .95); comp.addPass(bloom); comp.addPass(new OutputPass());
  grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, uT: { value: 0 }, uFlash: { value: 0 }, uSide: { value: 0 } }, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: `uniform sampler2D tDiffuse;uniform float uT,uFlash,uSide;varying vec2 v;float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
    void main(){vec2 d=v-.5;vec3 c;c.r=texture2D(tDiffuse,v-d*.0016).r;c.g=texture2D(tDiffuse,v).g;c.b=texture2D(tDiffuse,v+d*.0016).b;
      float sh=uSide<0.?smoothstep(.52,.0,v.x):smoothstep(.48,1.,v.x);c*=1.-abs(uSide)*.62*sh;c*=1.-dot(d,d)*.75;c*=1.-.35*smoothstep(.16,0.,v.y);c+=(h(v+fract(uT))-.5)*.022;c=mix(c,vec3(1.,.90,.80),uFlash);gl_FragColor=vec4(c,1.);}` }); comp.addPass(grade);
}

/* ---------- the story: one row per scroll stop ---------- */
// p, camera, target, fov, then how far each group is taken apart
const fz = v => [v[0], v[1], v[2] * F], K = (p, c, t, f, o = {}) => ({ p, c: fz(c), t: fz(t), f, o });
const Z = { skin: 0, belly: 0, wing: 0, tank: 0, seat: 0, fin: 0, nac: 0, nac2: 0, spike: 0, eng: 0, eng2: 0, burn: 0, heat: 0, side: 0, word: 0 };
const KEYS = [
  K(0, [30, 2.2, 19], [.6, 2.1, 0], 31, { word: 1 }),
  K(.085, [25.5, 3.6, 23.5], [.6, 1.9, 0], 31, { word: 1 }),
  K(.20, [20, 9, 17], [1.5, .1, 2.6], 33, { side: -1 }),
  K(.30, [15.5, 11.5, 15], [3.0, .7, 2.4], 34, { skin: 1, seat: 1, tank: .42, side: -1 }),
  K(.37, [8, 13, 17], [2.2, .7, 1.8], 35, { skin: 1, seat: 1, tank: .5, side: -1 }),
  K(.46, [1.5, 3.6, 17.5], [-6.6, .55, 4.2], 32, { side: 1 }),
  K(.54, [1.5, 3.2, 20], [-4.6, 1.7, 4.2], 33, { nac: 1, spike: .8, eng: .16, side: 1 }),
  K(.62, [-2.6, 3.6, 25], [-5.0, 2.1, 4.2], 34, { nac: 1, spike: 1, eng: 1, side: 1 }),
  K(.72, [11, 25, 21], [-5.2, .1, .8], 39, { skin: 1, belly: 1, wing: 1, tank: 1, seat: 1, fin: 1, nac: 1, nac2: 1, spike: 1, eng: 1, eng2: 1, side: -.6 }),
  K(.77, [-1, 29, 19], [-5.6, .1, .6], 39, { skin: 1, belly: 1, wing: 1, tank: 1, seat: 1, fin: 1, nac: 1, nac2: 1, spike: 1, eng: 1, eng2: 1, side: -.6 }),
  K(.845, [-31, 1.6, 10], [-4, .6, 0], 32, { burn: .25 }),
  K(.879, [-27, .6, 5], [-8, .5, 0], 34, { burn: 1.25 }),
  K(.881, [24, 8, 19], [-1, .2, 0], 36, { burn: 1, heat: .55 }),
  K(1, [14, 12.5, 31], [-9.4, 1.6, 0], 37, { burn: 1, heat: 1, side: -1.15 }),
];
const FLY = .88, vc = new THREE.Vector3(), vt = new THREE.Vector3();
function state(p) {
  let i = 1; while (i < KEYS.length - 1 && KEYS[i].p < p) i++;
  const a = KEYS[i - 1], b = KEYS[i], raw = clamp((p - a.p) / (b.p - a.p)), t = raw * raw * (3 - 2 * raw), o = {};
  for (const k in Z) o[k] = mix(a.o[k] || 0, b.o[k] || 0, t);
  // camera swings on an arc round the target instead of cutting through the jet
  vt.fromArray(a.t).lerp(new THREE.Vector3().fromArray(b.t), t); const A = new THREE.Vector3().fromArray(a.c).sub(new THREE.Vector3().fromArray(a.t)), B = new THREE.Vector3().fromArray(b.c).sub(new THREE.Vector3().fromArray(b.t));
  const sa = new THREE.Spherical().setFromVector3(A), sb = new THREE.Spherical().setFromVector3(B); let dt = sb.theta - sa.theta; if (dt > Math.PI) dt -= 2 * Math.PI; if (dt < -Math.PI) dt += 2 * Math.PI;
  vc.setFromSpherical(new THREE.Spherical(mix(sa.radius, sb.radius, t), mix(sa.phi, sb.phi, t), sa.theta + dt * t)).add(vt); o.fov = mix(a.f, b.f, t); return o;
}
let hold = 0, flying = null;
const LABELS = [[SITE.labels[0], 13.9, 'spike', -.75], [SITE.labels[1], 20.0, 'eng', 1.0], [SITE.labels[2], 23.2, 'eng', 2.95], [SITE.labels[3], 24.2, 'eng', -.85], [SITE.labels[4], 27.3, 'eng', 1.0], [SITE.labels[5], 31.0, 'eng', -1.05]];
const labEl = [];
export function draw(p, t, dt = 0) {
  const o = state(p), fly = p >= FLY, W = innerWidth, H = innerHeight, tall = cam.aspect < 1;
  if (fly !== flying) { flying = fly; ground.visible = !fly; jet.gear.visible = !fly; streaks.visible = fly; scene.environment = fly ? env1 : env0; scene.environmentIntensity = fly ? .75 : .85; skyU.uFly.value = fly ? 1 : 0; sun.color.set(fly ? '#fff3e2' : '#ffb27a'); sun.intensity = fly ? 4.2 : 3.4; sun.position.set(...(fly ? [-18, 28, -30 * F] : [-34, 16, -26 * F])); }
  key.intensity = fly ? 260 : 900 + 1500 * o.belly + 300 * o.skin - 450 * o.nac * (1 - o.skin); renderer.toneMappingExposure = 1.05 + .75 * o.belly; hemi.intensity = fly ? .5 : .25 + 1.5 * o.belly;
  const A = F, B = -F; // A is the side that faces the camera
  jet.explode({ skin: o.skin, belly: o.belly, wing: o.wing, tank: o.tank, seat: o.seat, fin: o.fin, ribs: o.wing, ['nacT' + A]: o.nac, ['nacB' + A]: o.nac, ['nacF' + A]: o.nac * .55 + o.spike * .3, ['nacT' + B]: o.nac2, ['nacB' + B]: o.nac2, ['nacF' + B]: o.nac2 * .85, ['spike' + A]: o.spike, ['spike' + B]: o.nac2, ['eng' + A]: o.eng, ['eng' + B]: o.eng2 });
  const burn = Math.max(o.burn, hold * (1 - o.eng) * 1.1), fp = burn * (.94 + .06 * Math.sin(t * 47));
  flameU.uP.value = fp; flameU.uT.value = t; flames.forEach((f, i) => { f.visible = burn > .01; if (i < 4) f.scale.y = .25 + .75 * Math.min(1.2, burn); }); fire.intensity = fp * 260; mirror.material.uniforms.uGlow.value = fp;
  heatU.value = Math.max(o.heat, 0); skyU.uT.value = t; grade.uniforms.uT.value = t % 10; grade.uniforms.uSide.value = tall ? 0 : o.side * F; grade.uniforms.uFlash.value = Math.max(ss(.868, .8795, p) * (fly ? 0 : 1), fly ? 1 - ss(.88, .898, p) : 0);
  wordMat.opacity = o.word; word.visible = o.word > .01; word.position.y = 6.2 + (1 - o.word) * 3; word.scale.setScalar(tall ? .5 : 1); word.rotation.y = Math.atan2(cam.position.x - word.position.x, cam.position.z - word.position.z);
  jet.root.rotation.set(fly ? F * (-.16 + .015 * Math.sin(t * .9)) : 0, 0, fly ? .05 + .008 * Math.sin(t * .7) : 0); jet.root.position.y = fly ? .1 * Math.sin(t * .8) : 0; if (fly) streaks.position.x = -((t * 160) % 60);
  cam.fov = tall ? Math.min(74, o.fov * 1.9) : o.fov * clamp(1.78 / cam.aspect, 1, 1.35); cam.position.copy(vc); if (tall) cam.position.sub(vt).multiplyScalar(1.25).add(vt); const sh = burn > .9 ? .018 : .0; cam.position.x += sh * Math.sin(t * 61); cam.position.y += sh * Math.sin(t * 53) + .05 * Math.sin(t * .5); if (cam.position.y < GY + .45 && !fly) cam.position.y = GY + .45; cam.lookAt(vt); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); sky.position.copy(cam.position);
  comp.render();
  // words and labels
  document.querySelectorAll('[data-ch]').forEach(e => { const [a, b] = e.dataset.ch.split(',').map(Number), v = ss(a, a + .022, p) * (1 - ss(b - .018, b, p)); e.style.opacity = v; e.style.visibility = v > .01 ? 'visible' : 'hidden'; e.style.setProperty('--in', (1 - v).toFixed(3)); });
  const lv = ss(.58, .605, p) * (1 - ss(.635, .655, p));
  LABELS.forEach((l, i) => { const e = labEl[i], w = V(l[1], .06 + l[3], 4 * F).project(cam); e.style.opacity = tall ? 0 : lv; e.style.transform = `translate(${(w.x * .5 + .5) * W}px,${(-w.y * .5 + .5) * H}px)`; });
  const chs = [0, .125, .41, .665, .88], ch = chs.filter(c => p >= c).length - 1; nav.forEach((n, i) => n.classList.toggle('on', i === ch)); num.textContent = '0' + (ch + 1); bar.style.transform = `scaleX(${p})`;
  const m = p < .8 ? 0 : ss(.845, .96, p) * 3.2, alt = ss(.86, .985, p) * SITE.alt; mach.textContent = m.toFixed(1); feet.textContent = Math.round(alt).toLocaleString('en-US');
}
let nav, num, bar, mach, feet;
function size() { const w = innerWidth, h = innerHeight, dpr = REC ? 1 : Math.min(devicePixelRatio, w > 1600 ? 1.25 : 1.6); renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); comp.setPixelRatio(dpr); comp.setSize(w, h); cam.aspect = w / h; }

/* ---------- sound (made in the browser, off until asked) ---------- */
let au; function sound(on) {
  if (!au) { const c = new AudioContext(), n = c.createBuffer(1, c.sampleRate * 4, c.sampleRate), d = n.getChannelData(0); let l = 0; for (let i = 0; i < d.length; i++) { l = (l + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = l * 3.2; } const s = c.createBufferSource(); s.buffer = n; s.loop = true; const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 180; const g = c.createGain(); g.gain.value = 0; s.connect(f).connect(g).connect(c.destination); s.start(); au = { c, f, g }; }
  au.on = on; if (on) au.c.resume();
}

(async function start() {
  await Promise.all([document.fonts.load('800 100px "Big Shoulders Stencil"'), document.fonts.load('800 100px ' + SITE.font, SITE.word)]); await document.fonts.ready;
  { const [c, g] = canvas(4096, 1024); g.textAlign = 'center'; g.direction = F < 0 ? 'rtl' : 'ltr'; let px = 880, m; do { g.font = `900 ${px}px ${SITE.font}`; m = g.measureText(SITE.word); px -= 20; } while (F < 0 && px > 200 && (m.width > 4000 || m.actualBoundingBoxAscent + m.actualBoundingBoxDescent > 1000)); const wy = 540 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2; const gr = g.createLinearGradient(0, 120, 0, 950); gr.addColorStop(0, '#fff1e2'); gr.addColorStop(1, '#ff8a55'); g.fillStyle = gr; if (F > 0) { g.textBaseline = 'middle'; g.fillText(SITE.word, 2048, 540, 4000); } else g.fillText(SITE.word, 2048, wy); wordMat.map = tex(c, 1); }
  M = materials(); jet = buildAircraft(M); scene.add(jet.root); makeFlames(); post();
  const $ = id => document.getElementById(id); nav = [...document.querySelectorAll('nav a')]; num = $('num'); bar = $('bar'); mach = $('mach'); feet = $('feet');
  LABELS.forEach(l => { const e = document.createElement('div'); e.className = 'lab' + (l[3] < 0 ? ' dn' : ''); e.innerHTML = `<i></i><span>${l[0]}</span>`; $('labs').append(e); labEl.push(e); });
  size(); addEventListener('resize', size);
  const maxS = () => document.documentElement.scrollHeight - innerHeight;
  nav.forEach((n, i) => n.onclick = e => { e.preventDefault(); scrollTo({ top: [.0, .335, .62, .745, .985][i] * maxS(), behavior: 'smooth' }); });
  const b = $('burn'), dn = e => { e.preventDefault(); b.dataset.h = 1; }, up = () => b.dataset.h = ''; b.addEventListener('pointerdown', dn); addEventListener('pointerup', up); addEventListener('pointercancel', up); b.onkeydown = e => { if (e.key === ' ' || e.key === 'Enter') dn(e); }; b.onkeyup = up;
  const sb = $('snd'); sb.onclick = () => { const on = sb.getAttribute('aria-pressed') !== 'true'; sb.setAttribute('aria-pressed', on); sb.textContent = SITE.sound[on ? 0 : 1]; sound(on); };
  const cp = $('copy'); if (cp) cp.onclick = async () => { const t = $('kit').textContent.trim().replaceAll('<\\/script', '</script'); let ok = true; try { await navigator.clipboard.writeText(t); } catch { const a = document.createElement('textarea'); a.value = t; document.body.append(a); a.select(); ok = document.execCommand('copy'); a.remove(); } cp.textContent = ok ? 'Copied. Paste it into Claude' : 'Copy failed, try again'; setTimeout(() => cp.textContent = 'Copy the free skill', 3500); };
  document.body.classList.add('ready');
  if (REC) { window.draw = (p, t) => draw(p, t); window.READY = 1; draw(0, 0); return; }
  let cur = scrollY / Math.max(1, maxS()), last = performance.now();
  renderer.setAnimationLoop(now => { const dt = Math.min(.05, (now - last) / 1000); last = now; const tg = clamp(scrollY / Math.max(1, maxS())); cur += (tg - cur) * (matchMedia('(prefers-reduced-motion:reduce)').matches ? 1 : 1 - Math.exp(-dt * 5)); hold += ((b.dataset.h ? 1 : 0) - hold) * (1 - Math.exp(-dt * 4)); draw(cur, now / 1000, dt);
    if (au) { const pw = Math.max(flameU.uP.value, .06); au.g.gain.setTargetAtTime(au.on ? .1 + pw * .8 : 0, au.c.currentTime, .15); au.f.frequency.setTargetAtTime(120 + pw * 900, au.c.currentTime, .2); } });
})();
