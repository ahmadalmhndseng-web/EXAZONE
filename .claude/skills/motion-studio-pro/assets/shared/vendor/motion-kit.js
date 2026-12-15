/*  motion-kit.js — studio-grade motion moves for HyperFrames + GSAP.
    Every helper writes tweens onto the timeline you pass (seek-safe, deterministic:
    no Math.random, no Date, no requestAnimationFrame). Load after gsap.min.js.

    Arabic rule: Arabic letters join, so Arabic text is only ever split into WORDS.
    MK.split() detects Arabic and refuses to split it into characters.

    Usage:  const tl = gsap.timeline({paused:true});  MK.textIn(tl, "#h1", 1.2, {style:"mask"});
    Full reference: references/motion-kit.md
*/
(function () {
  "use strict";
  const MK = {};
  const ARABIC = /[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]/;
  const $ = (s) => (typeof s === "string" ? Array.from(document.querySelectorAll(s)) : Array.isArray(s) ? s : [s]);
  const one = (s) => (typeof s === "string" ? document.querySelector(s) : s);

  // Signature eases (name them in the storyboard so motion stays consistent)
  MK.ease = {
    enter: "expo.out",          // things arriving: fast then settle
    exit: "expo.in",            // things leaving: accelerate away
    move: "power3.inOut",       // A->B moves, camera
    snap: "back.out(1.8)",      // UI pops, stickers
    bounce: "elastic.out(1, 0.55)",
    soft: "sine.inOut",         // idle float, breathing
  };

  // seeded pseudo-random (deterministic)
  MK.rand = function (seed) {
    let s = seed >>> 0 || 1;
    return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  };

  /* ---------- text splitting ---------- */
  // Wraps words (or Latin chars) in spans. Returns the unit spans.
  // opts.mask -> each unit gets an overflow:hidden wrapper (.mk-m) for mask reveals.
  MK.split = function (sel, opts = {}) {
    const out = [];
    $(sel).forEach((el) => {
      if (el.dataset.mkSplit) { out.push(...el.querySelectorAll(".mk-u")); return; }
      el.dataset.mkSplit = "1";
      const text = el.textContent;
      const byChar = opts.by === "char" && !ARABIC.test(text);
      const parts = byChar ? Array.from(text) : text.split(/(\s+)/);
      el.textContent = "";
      parts.forEach((p) => {
        if (p === "") return;
        if (/^\s+$/.test(p)) { el.appendChild(document.createTextNode(byChar ? " " : " ")); return; }
        const u = document.createElement("span");
        u.className = "mk-u"; u.textContent = p;
        u.style.display = "inline-block";
        if (opts.mask) {
          const m = document.createElement("span");
          m.className = "mk-m";
          m.style.cssText = "display:inline-block;overflow:hidden;vertical-align:top;padding:0.12em 0.04em;margin:-0.12em -0.04em;";
          m.appendChild(u); el.appendChild(m);
        } else el.appendChild(u);
        out.push(u);
      });
    });
    return out;
  };

  /* ---------- text in / out ----------
     styles: rise | mask | pop | blur | slam | track | drop | swing
     opts: stagger (s), dur (s), by ('word'|'char'), from ('start'|'end'|'center') */
  MK.textIn = function (tl, sel, at, o = {}) {
    const style = o.style || "rise";
    const units = MK.split(sel, { by: o.by, mask: style === "mask" });
    if (o.from === "end") units.reverse();
    const st = o.stagger != null ? o.stagger : style === "slam" ? 0.09 : 0.07;
    const d = o.dur || 0.7;
    const v = {
      rise: [{ y: "60%", opacity: 0, filter: "blur(10px)" }, { y: "0%", opacity: 1, filter: "blur(0px)", ease: MK.ease.enter }],
      mask: [{ yPercent: 115 }, { yPercent: 0, ease: "expo.out" }],
      pop: [{ scale: 0, opacity: 0 }, { scale: 1, opacity: 1, ease: MK.ease.snap }],
      blur: [{ opacity: 0, filter: "blur(24px)", scale: 1.15 }, { opacity: 1, filter: "blur(0px)", scale: 1, ease: "power2.out" }],
      slam: [{ scale: 2.6, opacity: 0, filter: "blur(8px)" }, { scale: 1, opacity: 1, filter: "blur(0px)", ease: "power4.in" }],
      track: [{ opacity: 0, letterSpacing: "0.6em" }, { opacity: 1, letterSpacing: "0em", ease: "expo.out" }],
      drop: [{ y: "-120%", opacity: 0 }, { y: "0%", opacity: 1, ease: "bounce.out" }],
      swing: [{ rotationX: -95, opacity: 0, transformOrigin: "50% 0%" }, { rotationX: 0, opacity: 1, ease: "back.out(1.6)" }],
    }[style];
    if (style === "track") { tl.fromTo($(sel), v[0], Object.assign({ duration: d * 1.4 }, v[1]), at); return at + d * 1.4; }
    tl.fromTo(units, v[0], Object.assign({ duration: style === "slam" ? 0.32 : d, stagger: st }, v[1]), at);
    return at + (units.length - 1) * st + d;
  };

  MK.textOut = function (tl, sel, at, o = {}) {
    const style = o.style || "up";
    const units = $(sel).flatMap((el) => (el.dataset.mkSplit ? Array.from(el.querySelectorAll(".mk-u")) : [el]));
    const d = o.dur || 0.4, st = o.stagger != null ? o.stagger : 0.04;
    const to = {
      up: { y: "-60%", opacity: 0, filter: "blur(8px)", ease: MK.ease.exit },
      mask: { yPercent: -115, ease: "expo.in" },
      blur: { opacity: 0, filter: "blur(20px)", scale: 0.9, ease: "power2.in" },
      shrink: { scale: 0, opacity: 0, ease: "back.in(2)" },
    }[style];
    tl.to(units, Object.assign({ duration: d, stagger: st, immediateRender: false }, to), at);
    return at + d + (units.length - 1) * st;
  };

  // Counts a number in an element: MK.count(tl, "#n", 0, 120, 1, {dur:1.2, prefix:"+", suffix:"K", arabicDigits:false})
  MK.count = function (tl, sel, from, to, at, o = {}) {
    const el = one(sel), p = { v: from }, dec = o.decimals || 0;
    const fmt = (v) => {
      let s = v.toFixed(dec).replace(/\B(?=(\d{3})+(?!\d))/g, o.sep == null ? "," : o.sep);
      if (o.arabicDigits) s = s.replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[d]);
      return (o.prefix || "") + s + (o.suffix || "");
    };
    el.textContent = fmt(from);
    tl.to(p, { v: to, duration: o.dur || 1.2, ease: o.ease || "power2.out", onUpdate: () => (el.textContent = fmt(p.v)) }, at);
    return at + (o.dur || 1.2);
  };

  /* ---------- reveals (clip-path) ---------- */
  const INSET = { left: "inset(0% 100% 0% 0%)", right: "inset(0% 0% 0% 100%)", up: "inset(100% 0% 0% 0%)", down: "inset(0% 0% 100% 0%)" };
  // dir = direction the reveal TRAVELS ("left" grows from the left edge)
  MK.wipeIn = function (tl, sel, at, o = {}) {
    const from = { left: INSET.left, right: INSET.right, up: INSET.up, down: INSET.down }[o.dir || "left"];
    tl.fromTo($(sel), { clipPath: from }, { clipPath: "inset(0% 0% 0% 0%)", duration: o.dur || 0.7, ease: o.ease || "expo.inOut", immediateRender: o.at0 !== false }, at);
    return at + (o.dur || 0.7);
  };
  MK.wipeOut = function (tl, sel, at, o = {}) {
    const to = { left: "inset(0% 0% 0% 100%)", right: "inset(0% 100% 0% 0%)", up: "inset(0% 0% 100% 0%)", down: "inset(100% 0% 0% 0%)" }[o.dir || "left"];
    tl.fromTo($(sel), { clipPath: "inset(0% 0% 0% 0%)" }, { clipPath: to, duration: o.dur || 0.6, ease: o.ease || "expo.inOut", immediateRender: false }, at);
    return at + (o.dur || 0.6);
  };
  MK.irisIn = function (tl, sel, at, o = {}) {
    const x = o.x || "50%", y = o.y || "50%";
    tl.fromTo($(sel), { clipPath: `circle(0% at ${x} ${y})` }, { clipPath: `circle(${o.r || 150}% at ${x} ${y})`, duration: o.dur || 0.8, ease: o.ease || "power3.inOut", immediateRender: o.at0 !== false }, at);
    return at + (o.dur || 0.8);
  };

  /* ---------- scene transitions ----------
     All take two scene selectors (full-frame layers). The incoming scene should start
     hidden in CSS (opacity:0 or visibility:hidden); these helpers reveal it. */
  MK.cut = function (tl, outSel, inSel, at) {
    tl.set(outSel, { autoAlpha: 0 }, at); tl.set(inSel, { autoAlpha: 1 }, at);
    return at;
  };
  MK.whip = function (tl, outSel, inSel, at, o = {}) {
    const d = o.dur || 0.5, s = o.dir === "right" ? -1 : 1, W = o.dist || 1200;
    tl.to(outSel, { x: -s * W, filter: "blur(30px)", duration: d / 2, ease: "power3.in", immediateRender: false }, at);
    tl.set(outSel, { autoAlpha: 0 }, at + d / 2);
    tl.set(inSel, { autoAlpha: 1 }, at + d / 2);
    tl.fromTo(inSel, { x: s * W, filter: "blur(30px)" }, { x: 0, filter: "blur(0px)", duration: d / 2, ease: "power3.out", immediateRender: false }, at + d / 2);
    return at + d;
  };
  MK.zoomThrough = function (tl, outSel, inSel, at, o = {}) {
    const d = o.dur || 0.6;
    tl.to(outSel, { scale: 3, opacity: 0, filter: "blur(16px)", duration: d * 0.6, ease: "power3.in", immediateRender: false }, at);
    tl.set(inSel, { autoAlpha: 1 }, at + d * 0.4);
    tl.fromTo(inSel, { scale: 0.35, opacity: 0, filter: "blur(16px)" }, { scale: 1, opacity: 1, filter: "blur(0px)", duration: d * 0.6, ease: "expo.out", immediateRender: false }, at + d * 0.4);
    tl.set(outSel, { autoAlpha: 0 }, at + d);
    return at + d;
  };
  MK.push = function (tl, outSel, inSel, at, o = {}) {      // slide both, shared axis
    const d = o.dur || 0.7, ax = o.axis === "x" ? "xPercent" : "yPercent", s = o.reverse ? -1 : 1;
    tl.set(inSel, { autoAlpha: 1 }, at);
    tl.fromTo(inSel, { [ax]: 100 * s }, { [ax]: 0, duration: d, ease: "expo.inOut", immediateRender: false }, at);
    tl.to(outSel, { [ax]: -100 * s, duration: d, ease: "expo.inOut", immediateRender: false }, at);
    tl.set(outSel, { autoAlpha: 0 }, at + d);
    return at + d;
  };
  // A coloured panel sweeps across the whole frame; the scene swap happens under it.
  // Needs an empty full-frame layer to host it (default "#fx"). Returns the cut time.
  MK.panelWipe = function (tl, outSel, inSel, at, o = {}) {
    const host = one(o.host || "#fx"), d = o.dur || 0.8;
    const cols = o.colors || [o.color || "#111"];
    const panels = cols.map((c, i) => {
      const p = document.createElement("div");
      p.style.cssText = `position:absolute;inset:0;background:${c};opacity:1;clip-path:inset(0% 100% 0% 0%);z-index:${5 + i}`;
      host.appendChild(p); return p;
    });
    const dirIn = o.dir === "right" ? "inset(0% 0% 0% 100%)" : "inset(0% 100% 0% 0%)";
    const dirOut = o.dir === "right" ? "inset(0% 100% 0% 0%)" : "inset(0% 0% 0% 100%)";
    panels.forEach((p, i) => {
      tl.fromTo(p, { clipPath: dirIn }, { clipPath: "inset(0% 0% 0% 0%)", duration: d / 2, ease: "expo.in", immediateRender: false }, at + i * 0.06);
      tl.to(p, { clipPath: dirOut, duration: d / 2, ease: "expo.out", immediateRender: false }, at + d / 2 + 0.06 * (panels.length - 1) + (panels.length - 1 - i) * 0.06);
    });
    const cut = at + d / 2 + 0.06 * (panels.length - 1);
    MK.cut(tl, outSel, inSel, cut);
    return cut;
  };
  MK.flash = function (tl, at, o = {}) {                      // white flash frame on a hit
    const host = one(o.host || "#fx");
    const f = document.createElement("div");
    f.style.cssText = `position:absolute;inset:0;background:${o.color || "#fff"};opacity:0;z-index:20;pointer-events:none`;
    host.appendChild(f);
    tl.fromTo(f, { opacity: o.peak || 0.85 }, { opacity: 0, duration: o.dur || 0.35, ease: "power2.out", immediateRender: false }, at);
    return at;
  };

  /* ---------- accents ---------- */
  MK.punch = function (tl, sel, times, o = {}) {              // scale bump on beats
    [].concat(times).forEach((t) => tl.fromTo(sel, { scale: o.amt || 1.06 }, { scale: 1, duration: o.dur || 0.45, ease: "power3.out", immediateRender: false }, t));
  };
  MK.shake = function (tl, sel, at, o = {}) {                 // deterministic camera shake
    const r = MK.rand(o.seed || 3), n = o.steps || 8, amp = o.amp || 18, d = o.dur || 0.4;
    for (let i = 0; i < n; i++) {
      const k = 1 - i / n;
      tl.to(sel, { x: (r() - 0.5) * 2 * amp * k, y: (r() - 0.5) * 2 * amp * k, rotation: (r() - 0.5) * 2 * k, duration: d / n, ease: "none", immediateRender: false }, at + (i * d) / n);
    }
    tl.to(sel, { x: 0, y: 0, rotation: 0, duration: 0.05, ease: "none", immediateRender: false }, at + d);
  };
  MK.float = function (tl, sel, o = {}) {                     // idle life for props
    $(sel).forEach((el, i) => {
      const d = (o.dur || 2.2) + (i % 3) * 0.35, total = o.total || 20;
      tl.fromTo(el, { y: 0, rotation: (o.rot || 4) * (i % 2 ? 1 : -1) }, { y: -(o.amp || 22), rotation: -(o.rot || 4) * (i % 2 ? 1 : -1), duration: d, ease: MK.ease.soft, yoyo: true, repeat: Math.max(0, Math.floor(total / d) - 1) }, o.at || 0);
    });
  };
  // radial burst lines around a point (x,y in px inside host)
  MK.burst = function (tl, host, at, o = {}) {
    const h = one(host), n = o.n || 10, len = o.len || 90, col = o.color || "#fff", r0 = o.r || 70;
    for (let i = 0; i < n; i++) {
      const a = (360 / n) * i + (o.rot || 0);
      const l = document.createElement("div");
      l.style.cssText = `position:absolute;left:${o.x}px;top:${o.y}px;width:${len}px;height:${o.w || 10}px;border-radius:99px;background:${col};transform-origin:0 50%;opacity:0;`;
      h.appendChild(l);
      tl.fromTo(l, { rotation: a, x: Math.cos((a * Math.PI) / 180) * r0, y: Math.sin((a * Math.PI) / 180) * r0 - (o.w || 10) / 2, scaleX: 0, opacity: 1 },
        { x: Math.cos((a * Math.PI) / 180) * (r0 + len), y: Math.sin((a * Math.PI) / 180) * (r0 + len) - (o.w || 10) / 2, scaleX: 1, duration: 0.25, ease: "power2.out", immediateRender: false }, at);
      tl.to(l, { scaleX: 0, x: Math.cos((a * Math.PI) / 180) * (r0 + len * 1.8), y: Math.sin((a * Math.PI) / 180) * (r0 + len * 1.8), duration: 0.3, ease: "power2.in", immediateRender: false }, at + 0.22);
      tl.set(l, { opacity: 0 }, at + 0.55);
    }
  };
  MK.ring = function (tl, host, at, o = {}) {                // expanding shockwave ring
    const h = one(host), s = o.size || 200;
    const c = document.createElement("div");
    c.style.cssText = `position:absolute;left:${o.x - s / 2}px;top:${o.y - s / 2}px;width:${s}px;height:${s}px;border-radius:50%;border:${o.w || 8}px solid ${o.color || "#fff"};opacity:0;`;
    h.appendChild(c);
    tl.fromTo(c, { scale: 0.2, opacity: 1 }, { scale: o.scale || 4, opacity: 0, duration: o.dur || 0.7, ease: "expo.out", immediateRender: false }, at);
  };
  // marker underline that draws under a word/line (dir 'rtl' for Arabic)
  MK.underline = function (tl, sel, at, o = {}) {
    const el = one(sel);
    const u = document.createElement("span");
    u.style.cssText = `position:absolute;left:-4%;right:-4%;bottom:${o.bottom || "0.02em"};height:${o.h || "0.22em"};background:${o.color || "#ffd60a"};border-radius:0.2em;z-index:-1;transform-origin:${o.dir === "ltr" ? "0% 50%" : "100% 50%"};transform:scaleX(0) rotate(-1deg);`;
    if (getComputedStyle(el).position === "static") el.style.position = "relative";
    el.appendChild(u);
    tl.fromTo(u, { scaleX: 0 }, { scaleX: 1, duration: o.dur || 0.5, ease: "power3.inOut", immediateRender: false }, at);
    return u;
  };
  // glossy light sweep across an element (logos, cards, buttons)
  MK.shine = function (tl, sel, at, o = {}) {
    $(sel).forEach((el) => {
      if (getComputedStyle(el).position === "static") el.style.position = "relative";
      el.style.overflow = "hidden";
      const s = document.createElement("div");
      s.style.cssText = "position:absolute;top:-20%;bottom:-20%;width:40%;left:0;background:linear-gradient(100deg,transparent,rgba(255,255,255,0.75),transparent);pointer-events:none;";
      el.appendChild(s);
      tl.fromTo(s, { xPercent: -150 }, { xPercent: 380, duration: o.dur || 0.8, ease: "power2.inOut", immediateRender: false }, at);
    });
  };
  // SVG path draw-on: path elements need stroke set; uses stroke-dasharray
  MK.draw = function (tl, sel, at, o = {}) {
    $(sel).forEach((p) => { const L = p.getTotalLength(); p.style.strokeDasharray = L; p.style.strokeDashoffset = L; });
    tl.to($(sel), { strokeDashoffset: 0, duration: o.dur || 1, ease: o.ease || "power2.inOut", stagger: o.stagger || 0, immediateRender: false }, at);
  };

  /* ---------- camera ---------- */
  // keys: [{at, x, y, scale, rotation, dur, ease}] applied to a "world" layer
  MK.camera = function (tl, worldSel, keys) {
    keys.forEach((k) => {
      const { at, dur, ease, ...props } = k;
      tl.to(worldSel, Object.assign({ duration: dur || 1, ease: ease || MK.ease.move, immediateRender: false }, props), at);
    });
  };
  // continuous slow push (keeps static shots alive)
  MK.drift = function (tl, sel, at, dur, o = {}) {
    tl.fromTo(sel, { scale: o.from || 1, x: 0 }, { scale: o.to || 1.08, x: o.x || 0, duration: dur, ease: "none", immediateRender: false }, at);
  };
  // parallax: layers [{sel, depth}] move together by dx,dy scaled by depth
  MK.parallax = function (tl, layers, at, dur, dx, dy, o = {}) {
    layers.forEach((l) => tl.to(l.sel, { x: `+=${dx * l.depth}`, y: `+=${dy * l.depth}`, duration: dur, ease: o.ease || MK.ease.move, immediateRender: false }, at));
  };

  /* ---------- texture ---------- */
  // film grain: an SVG-noise layer whose position jumps every frame-ish (deterministic)
  MK.grain = function (tl, sel, total, o = {}) {
    const el = one(sel), r = MK.rand(o.seed || 11), fps = o.fps || 12;
    el.style.backgroundImage = "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 1.1 -0.2'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\")";
    el.style.opacity = o.opacity || 0.08;
    for (let i = 0; i < total * fps; i++) tl.set(el, { backgroundPosition: `${Math.floor(r() * 240)}px ${Math.floor(r() * 240)}px` }, i / fps);
  };

  /* ---------- Disney principles (anticipation, follow-through) ---------- */
  // Anticipation: pull back a little against the direction, then go (with a slight overshoot).
  // MK.anticipate(tl, "#card", 3.0, {x: 0, y: -120, scale: 1.1, amt: 0.15, dur: 0.6})
  MK.anticipate = function (tl, sel, at, o = {}) {
    const amt = o.amt == null ? 0.15 : o.amt, pre = o.pre || 0.18, d = o.dur || 0.6;
    const back = {};
    if (o.x != null) back.x = -o.x * amt;
    if (o.y != null) back.y = -o.y * amt;
    if (o.scale != null) back.scale = 1 - (o.scale - 1) * 0.6;
    if (o.rotation != null) back.rotation = -o.rotation * amt;
    if (o.squash !== false) back.scaleY = 0.94;
    tl.to(sel, Object.assign({ duration: pre, ease: "power2.out", immediateRender: false }, back), at);
    const go = { duration: d, ease: o.ease || "back.out(1.4)", scaleY: 1, immediateRender: false };
    ["x", "y", "scale", "rotation"].forEach((k) => { if (o[k] != null) go[k] = o[k]; });
    tl.to(sel, go, at + pre);
    return at + pre + d;
  };
  // Follow-through / overlapping action: after the body stops at `at`, its parts keep moving and settle late.
  // MK.follow(tl, "#card .badge, #card .ribbon", 3.6, {rotation: 14, y: -18, lag: 0.06})
  MK.follow = function (tl, sel, at, o = {}) {
    tl.fromTo($(sel), { rotation: o.rotation == null ? 12 : o.rotation, y: o.y == null ? -14 : o.y },
      { rotation: 0, y: 0, duration: o.dur || 0.9, ease: "elastic.out(1, 0.4)", stagger: o.lag == null ? 0.06 : o.lag, immediateRender: false }, at);
  };

  /* ---------- light & gaze: lead the eye ---------- */
  // A dark overlay with a moving soft hole of light. keys: [{at, x, y, r, dur}] (px in host)
  MK.spotlight = function (tl, host, keys, o = {}) {
    const h = one(host), k0 = keys[0];
    const L = document.createElement("div");
    L.className = "mk-spot";
    L.style.cssText = `position:absolute;inset:0;pointer-events:none;z-index:${o.z || 30};opacity:0;` +
      `--sx:${k0.x}px;--sy:${k0.y}px;--sr:${k0.r || 260}px;` +
      `background:radial-gradient(circle var(--sr) at var(--sx) var(--sy), rgba(0,0,0,0) 0%, rgba(0,0,0,0) 45%, ${o.color || "rgba(10,6,20,"}${o.dim || 0.62}) 100%);`;
    h.appendChild(L);
    tl.to(L, { opacity: 1, duration: 0.4, ease: "power2.out" }, k0.at);
    keys.slice(1).forEach((k) => tl.to(L, { "--sx": k.x + "px", "--sy": k.y + "px", "--sr": (k.r || 260) + "px", duration: k.dur || 0.6, ease: MK.ease.move }, k.at));
    if (o.off != null) tl.to(L, { opacity: 0, duration: 0.4, ease: "power2.in" }, o.off);
    return L;
  };
  /* ---------- info cards & pinned labels (land them on the spoken word) ---------- */
  // MK.card(tl, host, at, {type:"ok"|"no"|"info", title, sub, x, y, w, until, rtl})
  //   white card, round coloured icon (green check = do, red cross = don't, amber = how it works)
  const CARD = { ok: ["#16a34a", "✓", "#fff"], no: ["#e11d48", "✕", "#fff"], info: ["#f59e0b", "!", "#1a1205"] };
  MK.card = function (tl, host, at, o = {}) {
    const [col, glyph, ink] = CARD[o.type || "info"], rtl = o.rtl !== false;
    const c = document.createElement("div");
    c.className = "mk-card mk-card-" + (o.type || "info");
    c.style.cssText = `position:absolute;left:${o.x == null ? 160 : o.x}px;top:${o.y == null ? 1000 : o.y}px;width:${o.w || 580}px;` +
      `display:flex;align-items:center;gap:22px;padding:24px 30px;border-radius:30px;background:#fff;color:#14121a;direction:${rtl ? "rtl" : "ltr"};` +
      `box-shadow:0 30px 60px -24px rgba(0,0,0,.55);transform-origin:${rtl ? "100%" : "0%"} 50%;opacity:0;visibility:hidden;z-index:${o.z || 25};`;
    c.innerHTML = `<i style="flex:none;width:72px;height:72px;border-radius:50%;background:${col};color:${ink};font-style:normal;font-weight:900;font-size:44px;display:flex;align-items:center;justify-content:center;font-family:sans-serif">${glyph}</i>` +
      `<div style="min-width:0"><b style="display:block;font-size:${o.size || 46}px;font-weight:900;line-height:1.2">${o.title || ""}</b>` +
      (o.sub ? `<span style="display:block;font-size:${Math.max(30, Math.round((o.size || 46) * 0.66))}px;font-weight:600;color:#5b5766;line-height:1.3">${o.sub}</span>` : "") + `</div>`;
    one(host).appendChild(c);
    tl.set(c, { visibility: "visible" }, at);
    tl.fromTo(c, { opacity: 0, y: 40, scale: 0.86 }, { opacity: 1, y: 0, scale: 1, duration: 0.5, ease: "back.out(1.6)", immediateRender: false }, at);
    tl.fromTo(c.firstChild, { scale: 0, rotation: -40 }, { scale: 1, rotation: 0, duration: 0.45, ease: "back.out(2.6)", immediateRender: false }, at + 0.12);
    if (o.until != null) tl.to(c, { opacity: 0, y: -20, scale: 0.96, duration: 0.3, ease: MK.ease.exit }, o.until);
    return c;
  };
  // MK.pin(tl, host, at, {text, x, y, color, until, dark}) — small pill with a pulsing dot, anchored in the scene
  //   put the host inside the moving world so the label travels with the object.
  MK.pin = function (tl, host, at, o = {}) {
    const p = document.createElement("div");
    p.className = "mk-pin";
    const dark = !!o.dark;
    p.style.cssText = `position:absolute;left:${o.x}px;top:${o.y}px;display:flex;align-items:center;gap:12px;padding:10px 24px 12px 20px;border-radius:999px;` +
      `background:${dark ? "rgba(20,18,26,.85)" : "#fff"};color:${dark ? "#fff" : "#14121a"};font-weight:900;font-size:${o.size || 32}px;white-space:nowrap;` +
      `box-shadow:0 16px 30px -14px rgba(0,0,0,.6);opacity:0;visibility:hidden;z-index:${o.z || 24};`;
    p.innerHTML = `<i style="flex:none;width:18px;height:18px;border-radius:50%;background:${o.color || "#ff6a13"};box-shadow:0 0 0 0 ${o.color || "#ff6a13"}"></i><span>${o.text}</span>`;
    one(host).appendChild(p);
    tl.set(p, { visibility: "visible" }, at);
    tl.fromTo(p, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1, duration: 0.4, ease: "back.out(2)", immediateRender: false }, at);
    const dot = p.firstChild, end = o.until == null ? at + 6 : o.until;
    for (let t = at + 0.3; t < end - 0.2; t += 0.9)
      tl.fromTo(dot, { boxShadow: `0 0 0 0px ${o.color || "#ff6a13"}` }, { boxShadow: `0 0 0 14px rgba(0,0,0,0)`, duration: 0.8, ease: "power1.out", immediateRender: false }, t);
    if (o.until != null) tl.to(p, { opacity: 0, scale: 0.8, duration: 0.25, ease: MK.ease.exit }, o.until);
    return p;
  };

  // Dim everything that is not the subject (cheap videos light everything the same).
  MK.focus = function (tl, focusSel, othersSel, at, o = {}) {
    const d = o.dur || 0.45;
    tl.to(othersSel, { opacity: o.dim == null ? 0.3 : o.dim, filter: `blur(${o.blur == null ? 2 : o.blur}px)`, duration: d, ease: "power2.out", immediateRender: false }, at);
    if (focusSel) tl.to(focusSel, { scale: o.scale || 1.04, duration: d, ease: "power2.out", immediateRender: false }, at);
    if (o.until != null) {
      tl.to(othersSel, { opacity: 1, filter: "blur(0px)", duration: d, ease: "power2.inOut", immediateRender: false }, o.until);
      if (focusSel) tl.to(focusSel, { scale: 1, duration: d, ease: "power2.inOut", immediateRender: false }, o.until);
    }
  };

  /* ---------- voice-synced captions & timing ---------- */
  // window.WORDS comes from words.js (written by mix_vo.py): [{w, t, d, k, line, i}]
  const norm = (w) => String(w).replace(/[ً-ْـ«»"'.,!?؟،؛:…()]/g, "");
  // time of the n-th spoken word containing `word` (diacritics/punctuation ignored); +offset
  MK.at = function (word, n = 0, offset = 0) {
    const W = window.WORDS || [], q = norm(word);
    let hits = W.filter((x) => norm(x.w) === q);                 // exact word first
    if (!hits.length) hits = W.filter((x) => norm(x.w).includes(q)); // then inside a word (والصوت ⊃ الصوت)
    if (!hits[n]) { console.warn("MK.at: word not found", word, n); return 0; }
    return hits[n].t + offset;
  };
  MK.lineStart = (key) => ((window.WORDS || []).find((w) => w.line === key) || { t: 0 }).t;
  MK.lineEnd = function (key) { const L = (window.WORDS || []).filter((w) => w.line === key); return L.length ? L[L.length - 1].t + L[L.length - 1].d : 0; };
  // Word-by-word captions: chunks of up to `max` words in a pill; spoken words light up, keywords get a box.
  // MK.captions(tl, "#caps", WORDS, {max: 3, gap: 0.45, top: 300})
  MK.captions = function (tl, host, words, o = {}) {
    const h = one(host), max = o.max || 3, gapBreak = o.gap || 0.45, cap = o.maxMerge || max + 2;
    // readability floor (what `check` enforces is ~0.375s + 0.225s/word): a chunk keeps growing past `max`
    // words (up to `cap`) until it has been on screen long enough; line changes and pauses always break.
    const need = (n) => 0.4 + 0.25 * n;
    const chunks = []; let cur = [];
    (words || []).forEach((w, i) => {
      const prev = words[i - 1];
      const hard = prev && (w.line !== prev.line || w.t - (prev.t + prev.d) > gapBreak);
      const soft = cur.length >= cap || (cur.length >= max && w.t - cur[0].t >= need(cur.length));
      if ((hard || soft) && cur.length) { chunks.push(cur); cur = []; }
      cur.push(w);
    });
    if (cur.length) chunks.push(cur);
    for (let i = 0; i < chunks.length - 1; i++) {
      const c = chunks[i], n = chunks[i + 1];
      const have = n[0].t - c[0].t;
      if (have < need(c.length) && n[0].line === c[0].line && c.length + n.length <= cap) { chunks.splice(i, 2, c.concat(n)); i--; }
    }
    chunks.forEach((c, ci) => {
      const pill = document.createElement("div");
      pill.className = o.className || "mk-cap";
      pill.style.cssText = `position:absolute;left:${o.left || 0}px;width:${o.width || 1080}px;top:${o.top == null ? 300 : o.top}px;display:flex;justify-content:center;opacity:0;visibility:hidden;`;
      const inner = document.createElement("div"); inner.className = "mk-cap-in" + (c.length > max ? " mk-cap-long" : ""); pill.appendChild(inner);
      c.forEach((w, wi) => {
        const s = document.createElement("span");
        s.className = "mk-w" + (w.k ? " mk-kw" : ""); s.textContent = w.w; s.style.isolation = "isolate";
        inner.appendChild(s);
        if (wi < c.length - 1) inner.appendChild(document.createTextNode(" "));
        tl.fromTo(s, { opacity: o.dimWord == null ? 0.32 : o.dimWord }, { opacity: 1, duration: 0.08, ease: "none" }, Math.max(0, w.t - 0.02));
        if (w.k) {
          const box = document.createElement("i"); box.className = "mk-kwbox"; s.prepend(box);
          tl.fromTo(box, { scaleX: 0 }, { scaleX: 1, duration: 0.28, ease: "expo.out" }, w.t);
          // on dark/transparent captions the keyword ink must stay light until its box arrives
          if (o.kwFrom) tl.fromTo(s, { color: o.kwFrom }, { color: o.kwInk || "#000", duration: 0.12, ease: "none" }, w.t + 0.04);
        }
      });
      h.appendChild(pill);
      const tIn = Math.max(0, c[0].t - 0.06);
      const next = chunks[ci + 1];
      const last = c[c.length - 1];
      const tOut = next && next[0].t - (last.t + last.d) < 0.8 ? Math.max(tIn + 0.2, next[0].t - 0.06) : last.t + last.d + 0.35;
      tl.set(pill, { visibility: "visible" }, tIn);
      tl.fromTo(pill, { opacity: 0, y: 14, scale: 0.96 }, { opacity: 1, y: 0, scale: 1, duration: 0.18, ease: "power2.out" }, tIn);
      tl.set(pill, { opacity: 0, visibility: "hidden" }, tOut);
    });
    return chunks.length;
  };

  window.MK = MK;
})();
