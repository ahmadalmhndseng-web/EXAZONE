"""MOTIONFORGE motion library: the moves the studio already owns, as records.

Source of truth for the *implementation* is assets/shared/vendor/motion-kit.js (and, for 3D camera
moves, the delivered ac-filter-3d project). This file only describes those moves: when to use them,
an example call, the sound that sells them. `forge.py motion build` turns it into records;
`forge.py motion verify` runs every call in headless Chromium and stores what it measured.

Call strings are JavaScript run with: tl (paused GSAP timeline), MK, W (sample words), on a fixture
page with #world, #s1 (visible scene), #s2 (hidden scene), #t (text), #box (+ .part children),
#n (number), #p (SVG path), #l1/#l2 (layers), #fx, #caps, #grain, #cam.
"""
from __future__ import annotations

KIT = ".claude/skills/motion-studio-pro/assets/shared/vendor/motion-kit.js"
PROV_KIT = "motion-studio-pro motion-kit.js"

# id, name, category, call, probe selector, ease, tags, use, sfx
_T = [
    # ---------------- text
    ("text-rise", "Text rise", "text", 'MK.textIn(tl,"#t",1,{style:"rise"})', "#t,#t *", "expo.out",
     ["headline", "calm", "default"], "Default headline entrance: words rise out of a blur, staggered.", []),
    ("text-mask", "Text mask reveal", "text", 'MK.textIn(tl,"#t",1,{style:"mask"})', "#t,#t *", "expo.out",
     ["headline", "premium", "editorial"], "Words slide up inside a hidden line: clean, expensive.", []),
    ("text-pop", "Text pop", "text", 'MK.textIn(tl,"#t",1,{style:"pop"})', "#t,#t *", "back.out(1.8)",
     ["playful", "ui", "offer"], "Words scale from zero with overshoot: offers, stickers, playful brands.", ["pop"]),
    ("text-blur", "Text blur-in", "text", 'MK.textIn(tl,"#t",1,{style:"blur"})', "#t,#t *", "power2.out",
     ["soft", "luxury", "mood"], "Text focuses in from a large blur: luxury, night, emotional lines.", ["shimmer"]),
    ("text-slam", "Text slam", "text", 'MK.textIn(tl,"#t",1,{style:"slam"})', "#t,#t *", "power4.in",
     ["impact", "hook", "high-energy"], "Huge text slams down onto the beat: hooks and punchlines.", ["hit", "boom"]),
    ("text-track", "Text tracking", "text", 'MK.textIn(tl,"#t",1,{style:"track"})', "#t,#t *", "expo.out",
     ["latin", "premium", "logo"], "Letter-spacing closes in. Latin wordmarks only (breaks Arabic joining).", ["shimmer"]),
    ("text-drop", "Text drop", "text", 'MK.textIn(tl,"#t",1,{style:"drop"})', "#t,#t *", "bounce.out",
     ["playful", "kids", "food"], "Words fall in and bounce: playful, food, kids.", ["pop"]),
    ("text-swing", "Text swing", "text", 'MK.textIn(tl,"#t",1,{style:"swing"})', "#t,#t *", "back.out(1.6)",
     ["3d", "editorial"], "Words swing down from a top hinge: editorial lists.", ["swish"]),
    ("text-out-up", "Text exit up", "text", 'MK.textOut(tl,"#t",1,{style:"up"})', "#t,#t *", "expo.in",
     ["exit", "default"], "Default exit: words lift and blur away.", []),
    ("text-out-mask", "Text exit mask", "text", 'MK.textOut(tl,"#t",1,{style:"mask"})', "#t,#t *", "expo.in",
     ["exit", "premium"], "Exit pair for text-mask.", []),
    ("text-out-blur", "Text exit blur", "text", 'MK.textOut(tl,"#t",1,{style:"blur"})', "#t,#t *", "power2.in",
     ["exit", "soft"], "Exit pair for text-blur.", []),
    ("text-out-shrink", "Text exit shrink", "text", 'MK.textOut(tl,"#t",1,{style:"shrink"})', "#t,#t *", "back.in(2)",
     ["exit", "playful"], "Exit pair for text-pop.", []),
    ("count-up", "Number count", "text", 'MK.count(tl,"#n",0,120,1,{dur:1.2,suffix:"K"})', "#n", "power2.out",
     ["number", "stat", "offer"], "A number counts up to its value: stats, prices, discounts.", ["tick"]),
    ("captions-voice", "Voice-synced captions", "text", 'MK.captions(tl,"#caps",W,{max:3})', "#caps *", "power2.out",
     ["voiceover", "captions", "accessibility"], "Word-by-word captions on spoken timings; keywords get a box.", []),
    # ---------------- entrance / exit reveals
    ("wipe-in-left", "Wipe in", "entrance", 'MK.wipeIn(tl,"#box",1,{dir:"left"})', "#box", "expo.inOut",
     ["reveal", "graphic"], "Clip-path reveal travelling across an element (dir: left/right/up/down).", ["swish"]),
    ("wipe-out-left", "Wipe out", "exit", 'MK.wipeOut(tl,"#box",1,{dir:"left"})', "#box", "expo.inOut",
     ["exit", "graphic"], "Clip-path exit, pair of wipe-in.", ["swish"]),
    ("iris-in", "Iris in", "entrance", 'MK.irisIn(tl,"#box",1)', "#box", "power3.inOut",
     ["reveal", "focus"], "Circular reveal from a point: products, the answer, the fix.", ["shimmer"]),
    # ---------------- emphasis
    ("flash-hit", "Flash frame", "emphasis", 'MK.flash(tl,1)', "#fx *", "power2.out",
     ["impact", "beat"], "White flash on a hit. Use once or twice per video.", ["hit"]),
    ("punch-beat", "Beat punch", "emphasis", 'MK.punch(tl,"#box",[1,1.5,2])', "#box", "power3.out",
     ["beat", "music"], "Scale bump on beats: keeps a held shot alive to the music.", ["thump"]),
    ("burst-lines", "Burst lines", "emphasis", 'MK.burst(tl,"#fx",1,{x:540,y:900})', "#fx *", "power2.out",
     ["impact", "playful", "offer"], "Radial lines shoot out around a point: price reveals, logos.", ["pop"]),
    ("ring-shockwave", "Shockwave ring", "emphasis", 'MK.ring(tl,"#fx",1,{x:540,y:900})', "#fx *", "expo.out",
     ["impact", "ui"], "Expanding ring from a point: taps, landings.", ["pop"]),
    ("underline-marker", "Marker underline", "emphasis", 'MK.underline(tl,"#t",1)', "#t *", "power3.inOut",
     ["highlight", "keyword"], "Marker stroke draws under a key word (RTL by default).", ["snip"]),
    ("shine-sweep", "Light sweep", "emphasis", 'MK.shine(tl,"#box",1)', "#box *", "power2.inOut",
     ["premium", "logo", "product"], "Glossy light passes over a card, logo or button.", ["shimmer"]),
    ("draw-path", "Path draw-on", "emphasis", 'MK.draw(tl,"#p",1)', "#p", "power2.inOut",
     ["line", "map", "diagram"], "An SVG stroke draws itself: arrows, routes, diagrams.", []),
    ("anticipate", "Anticipation", "emphasis", 'MK.anticipate(tl,"#box",1,{y:-120,scale:1.1})', "#box", "back.out(1.4)",
     ["disney", "character", "move"], "Pull back against the move, then go with overshoot: makes moves feel alive.", ["swish"]),
    ("follow-through", "Follow-through", "emphasis", 'MK.follow(tl,"#box .part",1)', "#box .part", "elastic.out(1, 0.4)",
     ["disney", "detail"], "Parts keep swinging after the body stops, settling late.", []),
    ("spotlight", "Spotlight", "emphasis", 'MK.spotlight(tl,"#fx",[{at:1,x:300,y:600},{at:2,x:700,y:1200}])', "#fx *", "power3.inOut",
     ["focus", "explainer", "dark"], "Dark overlay with a travelling hole of light: leads the eye.", []),
    ("focus-dim", "Focus dim", "emphasis", 'MK.focus(tl,"#box","#t",1)', "#box,#t", "power2.out",
     ["focus", "explainer"], "Everything but the subject dims and blurs.", []),
    ("info-card", "Info card", "emphasis", 'MK.card(tl,"#fx",1,{type:"ok",title:"صح",sub:"نظف الفلتر"})', "#fx *", "back.out(1.6)",
     ["explainer", "do-dont", "voiceover"], "White card with a round icon: ok (do), no (don't), info (how).", ["chime"]),
    ("pin-label", "Pinned label", "emphasis", 'MK.pin(tl,"#fx",1,{text:"غبار",x:300,y:700,until:3})', "#fx *", "back.out(2)",
     ["explainer", "label", "3d"], "Pill label with a pulsing dot, anchored to an object.", ["blip"]),
    # ---------------- loops
    ("float-idle", "Idle float", "loop", 'MK.float(tl,"#box .part",{total:4})', "#box .part", "sine.inOut",
     ["idle", "props"], "Props bob and tilt gently so held shots never freeze.", []),
    ("film-grain", "Film grain", "loop", 'MK.grain(tl,"#grain",2)', "#grain", "none",
     ["texture", "cinematic"], "Deterministic noise layer that jumps 12x/s: kills the flat digital look.", []),
]

TRANSITIONS = [
    ("cut", "Hard cut", "cut", 'MK.cut(tl,"#s1","#s2",1)', "#s1,#s2", "none", ["hit"], ["beat", "fast"],
     "Instant swap on the beat. The strongest transition when it lands on a hit."),
    ("whip-pan", "Whip pan", "whip", 'MK.whip(tl,"#s1","#s2",1)', "#s1,#s2", "power3.in/out", ["whoosh"], ["energy", "fast"],
     "Old scene whips out blurred, new one whips in: high energy."),
    ("zoom-through", "Zoom through", "zoom", 'MK.zoomThrough(tl,"#s1","#s2",1)', "#s1,#s2", "power3.in/expo.out", ["whoosh", "riser"],
     ["energy", "depth"], "Fly into the old scene, the new one lands from far: drops and reveals."),
    ("push-vertical", "Push (vertical)", "push", 'MK.push(tl,"#s1","#s2",1)', "#s1,#s2", "expo.inOut", ["swish"],
     ["calm", "list", "feed"], "Both scenes slide on one axis like a feed scroll: lists, steps."),
    ("push-horizontal", "Push (horizontal)", "push", 'MK.push(tl,"#s1","#s2",1,{axis:"x"})', "#s1,#s2", "expo.inOut", ["swish"],
     ["calm", "story"], "Side push: chapters, before/after."),
    ("panel-wipe", "Colour panel wipe", "wipe", 'MK.panelWipe(tl,"#s1","#s2",1,{colors:["#ff6a13","#111"]})', "#s1,#s2,#fx *",
     "expo.in/out", ["whoosh"], ["brand", "graphic"], "Brand-colour panels sweep the frame; the swap hides under them."),
    ("iris-reveal", "Iris reveal", "iris", 'MK.irisIn(tl,"#s2",1)', "#s2", "power3.inOut", ["shimmer"], ["reveal", "answer"],
     "The next scene opens as a circle: the answer, the fix, the product."),
]

CAMERA_2D = [
    ("world-move", "Keyed world move", "dolly", 'MK.camera(tl,"#cam",[{at:1,x:-200,scale:1.2,dur:1},{at:2.5,x:0,scale:1,dur:0.8}])', "#cam",
     ["explainer", "persistent-world"], "Move one big 'world' layer between framed spots: the camera of a 2D explainer."),
    ("slow-push", "Slow push", "push", 'MK.drift(tl,"#cam",1,3)', "#cam", ["calm", "default"],
     "Continuous slow zoom so a static shot keeps breathing."),
    ("parallax-pan", "Parallax pan", "pan", 'MK.parallax(tl,[{sel:"#l1",depth:0.3},{sel:"#l2",depth:1}],1,1.5,-200,0)', "#l1,#l2",
     ["depth", "premium"], "Layers move by depth: fake 3D from flat art."),
    ("shake", "Camera shake", "shake", 'MK.shake(tl,"#cam",1)', "#cam", ["impact", "danger"],
     "Short deterministic shake on an impact or a danger beat."),
]

# Moves of the delivered 3D film (cm units, look-at targets) - relative timing; positions are scene-specific
CAMERA_3D = [
    ("establish-wide-3d", "Establishing wide", "static", 50, [{"t": 0, "position": [120, 175, 270], "target": [0, 140, 50], "fov": 50}],
     ["3d", "establish"], "Open wide so the viewer knows the room; hold under the first line."),
    ("push-to-subject-3d", "Push to subject", "push", 48, [{"t": 0, "position": [108, 170, 250], "target": [0, 140, 50]},
                                                            {"t": 0.6, "position": [40, 198, 200], "target": [0, 206, 10], "fov": 48}],
     ["3d", "focus"], "Ease-in-out push from the wide to the object the voice names."),
    ("snap-zoom-3d", "Snap zoom", "snap_zoom", 42, [{"t": 0, "position": [30, 204, 175], "target": [0, 210, 10]},
                                                     {"t": 0.25, "position": [52, 196, 120], "target": [-22, 210, 12], "fov": 42}],
     ["3d", "impact", "hook"], "0.25 s ease-out snap on the turn word (\"مو\"): an angled zoom, not straight in."),
    ("macro-dive-3d", "Macro dive", "dolly", 40, [{"t": 0, "position": [22, 206, 158], "target": [0, 211, 14], "fov": 44},
                                                   {"t": 0.6, "position": [4, 214, 52], "target": [0, 214, 15], "fov": 40}],
     ["3d", "x-ray", "detail"], "Dive almost into the surface to show the hidden problem (dust, mould)."),
    ("reveal-pullback-3d", "Reveal pull-back", "pull", 44, [{"t": 0, "position": [4, 214, 52], "target": [0, 214, 15]},
                                                             {"t": 1.1, "position": [95, 150, 150], "target": [0, 90, 35], "fov": 44}],
     ["3d", "consequence"], "Pull back and down to who it affects (the sleeper): cause -> consequence."),
    ("face-snap-3d", "Face snap", "snap_zoom", 36, [{"t": 0, "position": [120, 175, 270], "target": [0, 140, 50]},
                                                     {"t": 0.4, "position": [80, 132, 92], "target": [0, 80, 30], "fov": 36}],
     ["3d", "danger", "human"], "Fast ease-out onto the face on the danger word."),
    ("handheld-float-3d", "Handheld float", "handheld", None, [{"t": 0, "position": [1.2, 0.8, 0]}],
     ["3d", "texture", "default"], "Sine drift added to every key (1.2 / 0.8 cm, 0.4-0.7 rad/s): never a dead tripod."),
]


def build_records(now: str) -> list[dict]:
    prov = {"source": PROV_KIT, "author": "agent", "created_at": now}
    out = []
    for id_, name, cat, call, probe, ease, tags, use, sfx in _T:
        fn = call.split("(")[0]
        out.append({"schema": "motion_signature/1", "id": id_, "name": name, "category": cat, "ease": ease,
                    "implementation": {"fn": fn, "file": KIT, "call": call, "probe": probe},
                    "tags": tags, "use": use, "sfx": sfx, "provenance": prov})
    for id_, name, kind, call, probe, ease, sfx, tags, use in TRANSITIONS:
        out.append({"schema": "transition_preset/1", "id": id_, "name": name, "kind": kind, "ease": ease,
                    "implementation": {"fn": call.split("(")[0], "file": KIT, "call": call, "probe": probe},
                    "sfx": sfx, "tags": tags, "use": use, "provenance": prov})
    for id_, name, move, call, probe, tags, use in CAMERA_2D:
        out.append({"schema": "camera_signature/1", "id": id_, "name": name, "dimension": "2d", "move": move,
                    "implementation": {"fn": call.split("(")[0], "file": KIT, "call": call, "probe": probe},
                    "tags": tags, "use": use, "provenance": prov})
    prov3 = {"source": "ac-filter-3d (delivered render ac-filter-3d-30fps.mp4)", "author": "agent", "created_at": now}
    for id_, name, move, fov, keys, tags, use in CAMERA_3D:
        rec = {"schema": "camera_signature/1", "id": id_, "name": name, "dimension": "3d", "move": move, "keys": keys,
               "implementation": {"fn": "camAt", "file": "ac-filter-3d/index.html"}, "tags": tags, "use": use,
               "notes": "Positions are in the ac-filter-3d room (cm); reuse the shape of the move, re-aim for a new scene.",
               "provenance": prov3}
        if fov:
            rec["fov"] = fov
        out.append(rec)
    return out
