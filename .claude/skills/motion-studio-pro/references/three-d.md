# 3D ads with three.js (rendered from code)

Use 3D when a real object or room is the story: "make the invisible visible" ads (x-ray a machine,
dive into a filter), products, before/after. Example project: `ac-filter-3d/` (AC filter awareness ad).

## Setup (offline-safe)
```bash
cd <scratch> && npm init -y && npm i three@0.170.0           # npm registry is reachable; CDNs may not be
cp node_modules/three/build/three.module.js <proj>/lib/three/
cp -r node_modules/three/examples/jsm/{loaders,postprocessing,shaders,geometries,utils,environments,math} <proj>/lib/three/addons/
```
```html
<script type="importmap">{ "imports": { "three": "./lib/three/three.module.js", "three/addons/": "./lib/three/addons/" } }</script>
```
Realistic head without modelling: the Lee Perry-Smith scan from the three.js repo
(`raw.githubusercontent.com/mrdoob/three.js/r170/examples/models/gltf/LeePerrySmith/` — `.glb`, `Map-COL.jpg`,
`Infinite-Level_02_Tangent_SmoothUV.jpg`; textures `flipY=false`). **CC BY 3.0 — put "Head scan: Lee Perry-Smith by
Infinite-Realities, CC BY 3.0." in the post description.** It is a front mask with neck and chest: drop triangles
below the jaw (model y < -1.85) and hide the cut under a duvet/collar; it has no back, so keep its back against a pillow.

## Structure (one file)
- Two layers: a `<canvas>` for 3D, and the usual HTML overlay (captions, `MK.pin`, `MK.card`, end card) on the GSAP
  timeline — text stays razor sharp.
- `renderAt(t)` is a **pure function of t**: camera, levels (dirt 0→1), particles (closed-form paths with per-index
  hash phases), shakes — no accumulated state. Call it from `window.addEventListener("hf-seek", e => renderAt(e.detail.time))`.
- Loading (GLTF, textures, fonts) goes in a promise registered as `window.__hf.buildReady["scene3d"]`; call `renderAt(0)` at its end.
- `preserveDrawingBuffer: true`, `setPixelRatio(1)`, ACES tone mapping, `UnrealBloomPass` at half resolution
  (strength ~0.55, threshold ~0.82), `OutputPass`.
- Pins on 3D objects: keep `{el, anchor:[x,y,z]}` in `window.PINS`; after rendering, `v.project(camera)` → set `left/top`.
  (GSAP owns their opacity/scale, renderAt owns their position — never both on one property.)

## Camera
- Keys on spoken words: `K(A("مو"), 0.25, pos, look, fov, easeOut)` — each key blends from the previous state with its
  own duration and ease (0 = hard cut). Add a tiny handheld sine float.
- **Portrait frames are narrow**: at vertical fov 40 the horizontal fov is only ~23°. A 92 cm AC needs ~3 m of distance
  at fov 35, or fov 45–50 at ~1.8 m. First look-dev stills were all "white slab" close-ups — widen the lens first.
- Snap zooms: come in at an angle (see the side and the display), not square-on to a flat face.

## Look-dev loop (do it before the full render)
`npx hyperframes@0.10.46 snapshot --at <6–8 key beats> --timeout 170000` — about 5 s/frame on software WebGL.
Check: nothing floats or pokes through (duvet folds dipped below the mattress top and showed grey holes — keep the base
above it), heads/bodies read from the camera angle, transparent materials (`depthWrite:false` + `renderOrder` for
additive decals or they punch holes in what's behind), labels inside the frame.

## Render
`npx hyperframes@0.10.46 render --fps 30 --quality high --player-ready-timeout 180000 --output renders/<name>.mp4`
30 fps is the norm for 3D shorts (half the frames of 60). Software WebGL in the cloud: budget ~1–2 s per frame.
