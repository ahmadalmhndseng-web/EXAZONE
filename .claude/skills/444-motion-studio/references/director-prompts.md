# 444 Labs / Motion Studio - 18 Claude Opus 5.6 Director Prompts
# By @m4lkxx (https://x.com/m4lkxx/status/2135324556688511312)
# Install SKILL.md into .claude/skills/444-motion-studio/SKILL.md first.

## 01. LYGIA (patriciogonzalezvivo/lygia) - Basalt Lava Shelf & Translucent Surf
Engine: Three.js + GLSL

Use 444-motion-studio. Build a 10-second seamless 60fps browser ocean scene in Three.js r187 using LYGIA shader blocks (patriciogonzalezvivo/lygia) for spectral Gerstner waves, Fresnel sky reflection, and subsurface emerald translucency through the curling wave crest. Subject: a black volcanic basalt reef shelf meeting a clean glass-green rolling swell at golden hour, viewed from a low steady tracking camera 1.5m above the water. Wire a pure renderAt(t) seek clock and ?pass=clay|wire debug mode. Step 1: render clay stills + 3 lighting setups on the wave curl. Step 2: append "Make visuals look better.", run 2 blind A/B rounds fixing foam edge tiling and specular aliasing, verify loop seam delta <= p90, and export bt709 MP4.

---

## 02. three.quarks (Alchemist0823/three.quarks) - 2 AM Rainy Expressway Tollgate
Engine: Three.js + VFX

Use 444-motion-studio. Build a 10-second 60fps real-time night driving shot in Three.js r187 paired with three.quarks (Alchemist0823/three.quarks) GPU particle systems. Subject: a low chase camera trailing a matte-silver sports coupe sweeping through a wet Tokyo expressway tollgate at 2 AM, kicking up twin ribbons of turbulent tire spray, streaked raindrops catching amber overhead sodium lamps, and micro-droplets bursting off the rear diffuser. Drive car speed, wiper sweep, and emitter bursts from one timing.json clock. Inspect a 6-frame contact sheet first so particle billboards never clip through the chassis or read as flat white dots. Make visuals look better. Export bt709 60fps MP4.

---

## 03. CesiumJS (CesiumGS/cesium) - Victoria Harbour Dawn Orbital Descent
Engine: WebGL 3D Tiles

Use 444-motion-studio. Build a 12-second deterministic 3D geographic camera fly-in using CesiumJS (CesiumGS/cesium) with real 3D building tiles and custom atmospheric haze. Subject: start 1.2 km above Hong Kong's Victoria Harbour at first dawn light, swoop smoothly down between dense glass high-rises, and settle into a low level glide past the Star Ferry pier as golden sunrise hits the western facades. Drive camera splines and sun elevation strictly from timing.json so every frame is reproducible. Check 3 framing crops before full capture so horizon tilt stays locked and tile LOD pops are pre-warmed before frame 0. Make visuals look better.

---

## 04. GPU Pathtracer (gkjohnson/three-gpu-pathtracer) - Concrete Tea Pavilion Sunbeam Study
Engine: WebGL Path Tracing

Use 444-motion-studio. Build an offline-rendered 8-second photoreal still-life study using three-gpu-pathtracer (gkjohnson/three-gpu-pathtracer) on top of Three.js r187. Subject: a quiet board-formed concrete tea pavilion table holding a hammered dark-brass kettle, a frosted ribbed glass cup with warm amber oolong tea, and folded raw linen. A crisp afternoon window sunbeam sweeps slowly across the table, casting real refractive caustics through the glass onto the concrete grain. Lock sample count per frame (256+ spp offline) on a single renderAt(t) clock, run a 3-light side-by-side strip first, and verify warm brass color balance with a hex probe before final bt709 encode. Make visuals look better.

---

## 05. Rapier (dimforge/rapier) - Walnut Workbench Brass Domino Chain
Engine: WASM 3D Physics

Use 444-motion-studio. Build a 10-second deterministic rigid-body physics short using Rapier 3D (dimforge/rapier) rendered in Three.js r187. Subject: a sunlit luthier's walnut workbench where 48 precision-milled brushed brass tiles spiral up a stepped ramp, topple into a steel marble chute, and release a heavy counterweighted brass pendulum on beat 3. Bake the fixed-timestep Rapier simulation (1/240s substeps, fixed seed) to a frame table so renderAt(t) is 100% deterministic with zero frame-1 wake jitter. Verify zero mesh penetration across all contact frames, score crisp metal clacks peaking 1 frame after each impact, and render offline with 16-subframe motion blur. Make visuals look better.

---

## 06. Infinigen (princeton-vl/infinigen) - Misty Cedar Ravine Dawn Glide
Engine: Blender 5.2 + Python

Use 444-motion-studio. Build an offline 10-second photoreal nature shot in Blender 5.2 LTS using procedural botanical and terrain generators inspired by Infinigen (princeton-vl/infinigen). Subject: a slow floating dolly 40 cm above a mossy Pacific Northwest creek bed lined with damp sword ferns, fallen cedar bark, slick river cobbles, and volumetric morning light shafts filtering through canopy mist. Use Blender 5.2 rules (--factory-startup --python-exit-code 1, Slotted Actions channelbags for the camera path, Principled BSDF Specular IOR Level). Render clay + wireframe passes first to verify foreground depth layers, run 2 blind A/B rounds on moss roughness and fog density, then master bt709 MP4. Make visuals look better.

---

## 07. Three.js (mrdoob/three.js) - Abyssal Hydrothermal Vent Spire
Engine: Three.js r187

Use 444-motion-studio. Build a 12-second 60fps real-time 3D scene in one self-contained Three.js r187 HTML file (using THREE.Timer and PCFShadowMap, zero external assets). Subject: a towering jagged black-smoker hydrothermal vent on the deep ocean floor glowing with molten terracotta magma fissures at its base, billowing dark mineral plumes upward while bioluminescent amber-gold spores drift past a slow orbiting submarine spotlight. Support ?t=<seconds> and ?pass=clay|wire for inspection. Step 1: verify composition and 25%+ hero frame width on clay stills. Step 2: run 3 blind A/B visual passes fixing rock silhouette sharpness and volumetric spotlight falloff. Make visuals look better.

---

## 08. HyperFrames (heygen-com/hyperframes) - Hardware Synth 15-Second Product Launch
Engine: HTML-to-MP4

Use 444-motion-studio. Build a 15-second 60fps product launch film using HyperFrames (heygen-com/hyperframes) for a minimalist desktop polyphonic synthesizer web interface. Frame 1 opens already lit and playing with a live scrolling harmonic spectrum, zero black fade-in. Carry one hero frequency dial continuously across 4 crisp cuts: wide studio overview -> macro rotary encoder turn -> real-time chord grid step sequencer -> clean full-frame release card held for 2.0s. Drive every UI animation and click sound strictly from timing.json with audio clicks landing 1 frame after each tap. Inspect a 6-frame contact sheet at phone width (320px legibility) before final bt709 encode.

---

## 09. React Three Fiber (pmndrs/react-three-fiber) - Brutalist Terminal Split-Flap Board
Engine: R3F + WebGPU

Use 444-motion-studio. Build a 10-second 60fps interactive 3D showcase using React Three Fiber (pmndrs/react-three-fiber) with clean componentized geometry and WebGPU PBR lighting. Subject: a towering mechanical Solari split-flap departures board mounted inside a warm sunlit concrete airport concourse; on beat 1, waves of matte-charcoal aluminum flaps cascade down in rippled mechanical waves to spell live studio render coordinates as sunbeams shift across the travertine floor. Expose window.renderAt(t) overriding useFrame so headless capture is pixel-deterministic. Sync mechanical flap clatter 1 frame after each row settles, verify zero z-fighting on rotating cards, and polish lighting with "Make visuals look better."

---

## 10. Genesis (Genesis-Embodied-AI/genesis-world) - Espresso Carafe Slow-Motion Shatter
Engine: Python Physics Sim

Use 444-motion-studio. Build an offline 8-second high-speed studio physics shot using Genesis (Genesis-Embodied-AI/genesis-world) MPM fluid and rigid fracture simulation exported cleanly to Blender 5.2 Cycles. Subject: a thin fluted glass espresso carafe strikes a dark honed-basalt slab at 1/10th real-time speed; the rim fractures into 60 sharp refracting crystal shards while dark crema-topped espresso arcs through a crisp studio rim light in gleaming suspended ribbons. Inspect frame 1, impact frame, and peak splash frame on clay stills before shading glass IOR (1.52) and liquid absorption. Master bt709 MP4 with a deep sub-bass thump (<70 Hz) plus crisp glass transient 1 frame after contact. Make visuals look better.

---

## 11. Blender MCP (ahujasid/mcp-for-blender) - Midnight Glasshouse Conservatory
Engine: Blender 5.2 + MCP

Use 444-motion-studio. Drive Blender 5.2 LTS directly through Blender MCP (ahujasid/mcp-for-blender) to assemble and render a 12-second nocturnal architectural short. Subject: a cast-iron Victorian botanical conservatory at midnight during light rain; warm tungsten filament pendants glow behind condensation-beaded glass panes, brass ceiling louvers slowly turn, and dark monstera leaves cast layered silhouettes along wet terracotta floor tiles. Use Slotted Actions channelbags + animation_data.action_slot for all moving parts, test 3 lighting moods side-by-side on beat 2, and run 2 blind A/B rounds comparing glass condensation roughness and puddle reflections before final Cycles GPU render. Make visuals look better.

---

## 12. MMAudio (hkchengrex/MMAudio) - Cedar Hand-Plane Sunlit Workshop
Engine: Blender + AI Foley

Use 444-motion-studio. Build a quiet, hyper-tactile 10-second macro short in Blender 5.2 Cycles and score synchronized real-world foley using MMAudio (hkchengrex/MMAudio). Subject: an ultra-close lateral tracking shot following a Japanese wooden kanna hand plane gliding smoothly across a golden hinoki cedar beam in a sunlit timber workshop, curling a paper-thin translucent wood ribbon into warm dust motes. Keep framing calm and uncluttered so the blade edge and wood grain read crisp. Feed the final bt709 silent master into MMAudio with a tight foley prompt ("crisp cedar wood plane shaving curl, soft workshop room tone, zero music"), inspect the exported spectrogram PNG for transient lock, and master at -14 LUFS. Make visuals look better.

---

## 13. GSAP (greensock/GSAP) - Swiss Chronometer Typographic Grid
Engine: GSAP Timeline

Use 444-motion-studio. Build a 10-second 60fps editorial kinetic typography piece driven strictly by a paused GSAP master timeline (greensock/GSAP) scrubbed via tl.time(t) inside renderAt(t). Subject: a stark obsidian-and-chalk Swiss architectural exhibition poster where razor-thin 1px grid rules draw themselves, oversized grotesque numerals interlock on crisp custom expo-out springs, and a minimalist mechanical chronometer hand sweeps cleanly into frame before snapping back to a seamless 0.0s loop pose. Keep every label legible at 320px width, verify repeat-frame identity at t=4.2s, and run a loop seam check before Playwright capture + bt709 FFmpeg encode.

---

## 14. Blender Skills (arjun988/blender-skills) - Alpine Summit Cable Car Through Fog
Engine: Blender 5.2 Recipes

Use 444-motion-studio. Combine Blender 5.2 LTS with specialist shader and lighting recipes from Blender Skills (arjun988/blender-skills) to render a 12-second cinematic exterior shot. Subject: a vintage brushed-aluminum and terracotta-stripe alpine cable car emerging smoothly from a sea of pale blue valley cloud cover along taut steel haul cables, gliding toward a warm lit stone summit observatory under alpenglow dusk skies. Render 4 turnaround angles of the cabin first, verify brand terracotta hex #D97757 with probe.py (adjusting paint albedo, never key light), test 3 cloud density passes side by side, and export 60fps bt709 MP4. Make visuals look better.

---

## 15. Tone.js (Tonejs/Tone.js) - Orbital Terracotta Polyhedron Sequencer
Engine: Web Audio + 3D

Use 444-motion-studio. Build a 12-second seamless audiovisual loop pairing procedural WebGL sculpture with deterministic offline-rendered Tone.js synthesis (Tonejs/Tone.js using Tone.Offline). Subject: five suspended matte-graphite and terracotta geometric rings orbiting a calm central monolith in a dark studio cyclorama; each time a glowing brass striker passes a ring node on a 104 BPM grid from timing.json, the ring pulses gently and triggers a warm Rhodes fifth, soft marimba harmonic, or sub-80 Hz kick peaking 1 frame after visual contact. Render 3 loops of audio and slice the middle cycle for a zero-click seam, duck ambient pad 8 dB on strikes, master at -14 LUFS, and verify alignment on a spectrogram PNG.

---

## 16. Postprocessing (pmndrs/postprocessing) - Underground Concrete Garage Lightbar Reveal
Engine: Three.js + Bloom

Use 444-motion-studio. Build a 10-second 60fps automotive lookdev shot in Three.js r187 enhanced with pmndrs/postprocessing (selective mipmap Bloom, N8AO contact shadows, ToneMapping ACESFilmic, subtle chromatic aberration and film grain). Subject: a dark rain-slicked brutalist concrete parking deck where a low-slung matte-graphite concept coupe sits parked in quiet silhouette; at t=2.0s its razor-thin warm terracotta-amber LED lightbar sweeps awake, igniting glossy wet-concrete reflections and volumetric concrete-pillar bounce light as the camera cranes slowly around the front fender. Compare raw vs postprocessed frames side by side so bloom never washes out midtones. Make visuals look better.

---

## 17. Lottie (airbnb/lottie-web) - Mechanical Aperture Shutter Micro-Reel
Engine: Vector Motion

Use 444-motion-studio. Author a crisp 8-second looping vector motion study rendered via Lottie JSON + lottie-web (airbnb/lottie-web) scrubbed frame-accurately via anim.goToAndStop(frame, true) inside renderAt(t). Subject: an architectural line-art and matte-slate diagram of a 9-blade Leica-style mechanical lens aperture opening in stepped f-stop detents (f/16 -> f/8 -> f/2.8 -> f/1.4), exposing a warm terracotta focal ring and precision depth-of-field ticks with snappy spring settle curves and zero raster blur. Export both the lightweight <45 KB Lottie JSON for web embeds and a crisp 60fps bt709 showcase MP4 with subtle tactile aperture clicks synced 1 frame after each detent.

---

## 18. meshoptimizer (zeux/meshoptimizer) - Brutalist Mega-Library 200K-Mesh Glide
Engine: 3D Instancing + LOD

Use 444-motion-studio. Build a 12-second real-time 60fps architectural flythrough powered by Three.js r187 and meshoptimizer (zeux/meshoptimizer) geometry compression, vertex cache optimization, and smooth multi-tier LOD switching. Subject: a monumental 5-story sunken concrete library atrium housing 200,000 instanced cloth-bound volumes, cantilevered brass reading lamps, and spiral steel staircases bathed in diagonal skylight shafts. Log real-time draw calls (<40), triangle count, and frame time (<12ms) during capture so dense shelves never shimmer or drop frames as the camera glides smoothly from the ground atrium up past the fourth mezzanine. Run 2 blind A/B rounds on skylight dust haze and book spine color variance. Make visuals look better.
