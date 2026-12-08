// Template: copy next to the user's project, rename, and fill in.
// Render: node <skill>/render.mjs ./my_shots.js my_shot --w 960 --h 540 --frames 30   (draft)
//         node <skill>/render.mjs ./my_shots.js my_shot                                (final 1080p)
import * as THREE from 'three';
import { clamp, lerp, ramp, smoother, easeOutCubic, easeInOutCubic, easeOutBack, keyed,
  floor, keyLight, product, pedestal, textPlane } from '/web/world.js';

const my_shot = (() => {
  const S = {};                                   // scene handles shared by build/update
  // Camera keys: { t: seconds, v: [x, y, z], k: tangent scale (1 = flows through, 0 = momentary stop) }.
  // keyed() is C1-continuous in time: velocity never jumps at a key. First and last keys start/end at rest.
  // Keep position (P) and look-at target (G) as two key lists with the same times.
  const P = [ { t: 0.0, v: [0, 3, 12] }, { t: 3.0, v: [4, 2, 6] }, { t: 6.0, v: [5, 2, 5] } ];
  const G = [ { t: 0.0, v: [0, 1, 0] },  { t: 3.0, v: [0, 1.2, 0] }, { t: 6.0, v: [0, 1.2, 0] } ];
  return {
    duration: 6.0,          // seconds
    samples: 8,             // motion-blur sub-frames per frame (8 normal, 16-32 for very fast motion)
    shutter: 0.5,           // fraction of the frame interval (0.5 = 180 deg)
    clear: 0x0b0d10,        // background clear colour
    // subframeShadows: true,   // when shadow casters move fast
    // overlay(g, t, W, H) { },  // optional 2D canvas layer (typography); drawn into every sub-frame
    // fonts: ['900 100px "Inter Display"'],  // fonts to await before build
    build({ scene, camera }) {
      scene.background = new THREE.Color(0x0b0d10); scene.fog = new THREE.Fog(0x0b0d10, 20, 60);
      floor(scene); keyLight(scene);
      S.ped = pedestal(); scene.add(S.ped);
      S.prod = product(); S.prod.position.y = 1.0; scene.add(S.prod);   // replace with the client's own asset
      camera.fov = 40; camera.updateProjectionMatrix();
    },
    update(t, { camera }) {                       // must be a pure function of t (deterministic)
      camera.position.set(...keyed(P, t)); camera.lookAt(...keyed(G, t));
    },
    meta(t, camera) {                             // optional ground truth recorded per frame
      return {};
    },
  };
})();

export const SHOTS = { my_shot };
