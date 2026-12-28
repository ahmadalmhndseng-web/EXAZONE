/* Vox Collage kit: the small parts every beat is made of. Needs GSAP. Beats live in beats.js.
   Every helper only adds tweens to the timeline it is given, so any frame can be reached with seek(). */
window.VX = (() => {
  const C = { paper: "#f1ebe1", sheet: "#fbf8f1", ink: "#17150f", soft: "#5b554a", cobalt: "#1b4fd8", yellow: "#f4c430", crimson: "#cf2338" };
  const col = (c) => C[c] || c;
  const NS = "http://www.w3.org/2000/svg";
  const px = (v) => (typeof v === "number" ? v + "px" : v);
  const el = (parent, cls, css = {}, html) => {
    const n = document.createElement("div"); n.className = cls || "";
    for (const k in css) if (css[k] !== undefined) n.style[k] = k === "opacity" || k === "zIndex" ? css[k] : px(css[k]);
    if (html !== undefined) n.innerHTML = html;
    parent.appendChild(n); return n;
  };
  const svg = (parent, tag, at = {}) => { const n = document.createElementNS(NS, tag); for (const k in at) n.setAttribute(k, at[k]); parent.appendChild(n); return n; };
  const rng = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

  /* Stop-motion ease: the move is held on steps, 15 a second, like paper shot on a rostrum. Cameras and highlighters stay smooth. */
  const step = (dur, ease = "expo.out", fps = 15) => { const f = gsap.parseEase(ease), n = Math.max(2, Math.round(dur * fps)); return (p) => (p >= 1 ? 1 : f(Math.floor(p * n) / n)); };

  /* Runs fn(seconds since at) on every frame, forwards or backwards. */
  const drive = (tl, at, dur, fn) => { const o = { t: 0 }; fn(0); tl.to(o, { t: dur, duration: dur, ease: "none", onUpdate: () => fn(o.t) }, at); };

  /* Colour filters for the outline shapes, made once per colour. */
  const tint = (c) => {
    const hex = col(c), id = "vx-tint-" + hex.replace(/\W/g, "");
    if (!document.getElementById(id)) {
      const s = document.querySelector(".vx-defs") || svg(document.body, "svg", { class: "vx-defs", "aria-hidden": "true" });
      const f = svg(s, "filter", { id, x: "0", y: "0", width: "1", height: "1", "color-interpolation-filters": "sRGB" });
      svg(f, "feFlood", { "flood-color": hex }); svg(f, "feComposite", { in2: "SourceAlpha", operator: "in" });
    }
    return `url(#${id})`;
  };

  const scene = (host, o = {}) => { const root = el(host, "vx-scene" + (o.paper === false ? "" : " paper")); const world = el(root, "vx-world"); return { root, world }; };

  /* Dashed guides that draw on, then cobalt squares where they cross. v: x positions, h: y positions. anchors: true or [[x, y], ...] */
  const guides = (host, tl, { v = [], h = [], at = 0, anchors = true, cls = "", color } = {}) => {
    v.forEach((x, i) => tl.fromTo(el(host, "vx-guide v " + cls, { left: x - 1 }), { clipPath: i % 2 ? "inset(100% 0 0 0)" : "inset(0 0 100% 0)" }, { clipPath: "inset(0% 0 0% 0)", duration: 0.55, ease: "power3.inOut" }, at + i * 0.05));
    h.forEach((y, i) => tl.fromTo(el(host, "vx-guide h " + cls, { top: y - 1 }), { clipPath: i % 2 ? "inset(0 0 0 100%)" : "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0%)", duration: 0.6, ease: "power3.inOut" }, at + 0.08 + i * 0.05));
    const pts = anchors === true ? v.flatMap((x) => h.map((y) => [x, y])) : anchors || [];
    return pts.map(([x, y], i) => { const a = el(host, "vx-anchor", { left: x, top: y, background: color && col(color), zIndex: 6 }); tl.fromTo(a, { scale: 0 }, { scale: 1, duration: 0.2, ease: "back.out(3)" }, at + 0.5 + i * 0.04); return a; });
  };

  /* Shrinks a line to its room once the fonts are in. Only touches font size, so timing never changes. */
  const fitted = [];
  const fit = (n, max, apply) => { fitted.push([n, max, apply]); };
  const fonts = () => Promise.all(['400 40px "VxDisplay"', '500 40px "VxMono"', '700 40px "VxSerif"', '400 40px "VxBody"'].map((f) => document.fonts.load(f)));
  const refit = () => fonts().then(() => fitted.splice(0).forEach(([n, max, apply]) => { const w = n.offsetWidth; if (w > max) apply(max / w); }));
  setTimeout(refit, 0);

  /* Condensed caps. y is the top of the capitals and cap their height, so a word can sit exactly between two guides. */
  const type = (host, tl, text, o) => {
    const { x, y, cap, at = 0, color = "cobalt", align = "left", maxW, from = "up", d = 0.5 } = o;
    const w = el(host, "vx-type", { left: x, color: col(color), zIndex: o.z }), s = document.createElement("span"); s.textContent = text; w.appendChild(s);
    const size = (c) => { const f = c / 0.859375; w.style.fontSize = f + "px"; w.style.top = y + (cap - c) - (1.17627 - 0.859375) * f + "px"; };
    size(cap); if (align !== "left") w.style.transform = `translateX(${align === "right" ? -100 : -50}%)`;
    if (maxW) fit(w, maxW, (k) => size(cap * k));
    const F = { up: { yPercent: 102 }, down: { yPercent: -102 }, left: { xPercent: -103 }, right: { xPercent: 103 } }[from];
    if (at !== null) tl.fromTo(s, F, { xPercent: 0, yPercent: 0, duration: d, ease: step(d) }, at);
    return w;
  };

  /* Monospace note, typed on. */
  const meta = (host, tl, text, { x, y, at = 0, color = "ink", size = 28, align = "left", free = false, maxW, z } = {}) => {
    const n = el(host, "vx-meta" + (free ? " free" : ""), { left: x, top: y, color: col(color), fontSize: size, zIndex: z }); n.textContent = text;
    if (align !== "left") n.style.transform = `translateX(${align === "right" ? -100 : -50}%)`;
    if (maxW) fit(n, maxW, (k) => (n.style.fontSize = size * k + "px"));
    const len = Math.max(4, ...text.split("\n").map((t) => t.length)), d = Math.min(0.7, len * 0.022);
    if (at !== null) tl.fromTo(n, { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: d, ease: `steps(${len})` }, at);
    return n;
  };

  const tag = (host, tl, text, { x, y, at = 0, tone = "", size = 26, align = "left", z } = {}) => {
    const n = el(host, "vx-tag " + tone, { left: x, top: y, fontSize: size, zIndex: z }); n.textContent = text;
    if (align !== "left") n.style.transform = `translateX(${align === "right" ? -100 : -50}%)`;
    tl.fromTo(n, { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 0.35, ease: "power3.out" }, at);
    return n;
  };

  /* Brings something in on steps: slides from an offset with a small turn. */
  const put = (tl, n, at, { x = 0, y = 90, rot = 0, turn = 3, scale = 1, d = 0.55, ease = "back.out(1.2)" } = {}) => {
    tl.fromTo(n, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.01 }, at);
    tl.fromTo(n, { x, y, rotation: rot + turn, scale }, { x: 0, y: 0, rotation: rot, scale: 1, duration: d, ease: step(d, ease) }, at);
    return n;
  };

  /* Tiny held wobble so a still cut-out keeps feeling handmade. Put it on an inner node, not the one being moved. */
  const boil = (tl, n, at, dur, amt = 1, seed = 3) => { const r = rng(seed), k = Math.max(1, Math.floor(dur / 0.25)), P = Array.from({ length: k + 1 }, (_, i) => (i ? [(r() - 0.5) * 2.4 * amt, (r() - 0.5) * 2.4 * amt, (r() - 0.5) * 0.36 * amt] : [0, 0, 0])); drive(tl, at, dur, (t) => { const p = P[Math.min(k, Math.floor(t / 0.25))]; gsap.set(n, { x: p[0], y: p[1], rotation: p[2] }); }); };

  /* Halftone cut-out with its scissor-cut colour outline. src: the halftone. cut: the outline shape from halftone.py (optional).
     Place it with x plus either y (top) or bottom. */
  const cut = (host, { src, cut: edge, w, x, y, bottom, outline, z, flip }) => {
    const n = el(host, "vx-cut", { left: x, top: y, bottom, width: w, zIndex: z }), b = el(n, "", { position: "relative" });
    if (flip) b.style.transform = "scaleX(-1)";
    if (edge && outline) b.insertAdjacentHTML("beforeend", `<img class="edge" style="filter:${tint(outline)}" src="${edge}" alt="">`);
    b.insertAdjacentHTML("beforeend", `<img class="main" src="${src}" alt="">`);
    if (!edge && outline) b.style.filter = [[9, 0], [-9, 0], [0, 9], [0, -9]].map(([a, c]) => `drop-shadow(${a}px ${c}px 0 ${col(outline)})`).join(" ");
    n.art = b; return n;
  };

  /* Clean rectangle of full-colour footage. src: one image, a list to flick through, or a <video> element of your own. */
  const photo = (host, { src, x, y, w, h, z, focus = "50% 50%" }) => {
    const n = el(host, "vx-photo", { left: x, top: y, width: w, height: h, zIndex: z });
    n.shots = [].concat(src).map((s) => { if (s instanceof Element) { s.style.cssText += ";position:absolute;inset:0;width:100%;height:100%;object-fit:cover"; n.appendChild(s); return s; } const o = typeof s === "string" ? { src: s } : s, m = new Image(); m.src = o.src; m.alt = ""; m.style.objectPosition = o.focus || focus; n.appendChild(m); return m; });
    return n;
  };

  /* Torn paper. sides: which edges are ripped (t r b l), the rest are cut straight. */
  const tornPath = (w, h, sides, seed, amp, grow = 0) => {
    const r = rng(seed), P = [], g = (s) => (sides.includes(s) ? grow : 0);
    const run = (len, on, fn) => { if (!on) { fn(0, 0); return; } let d = 0, drift = 0; while (d < len) { drift = drift * 0.8 + (r() - 0.5) * amp; fn(d, drift + (r() - 0.5) * amp * 0.5); d += 7 + r() * 17; } };
    run(w, sides.includes("t"), (d, o) => P.push([d, o - g("t")]));
    run(h, sides.includes("r"), (d, o) => P.push([w + o + g("r"), d]));
    run(w, sides.includes("b"), (d, o) => P.push([w - d, h + o + g("b")]));
    run(h, sides.includes("l"), (d, o) => P.push([o - g("l"), h - d]));
    return "M" + P.map((p) => p.map((v) => v.toFixed(1)).join(" ")).join("L") + "Z";
  };
  const scrap = (host, { x, y, w, h, fill = "sheet", rim = "#fffdf8", sides = "trbl", seed = 5, amp = 7, rot = 0, shadow = 0.22, z, paper }) => {
    const n = el(host, "vx-scrap", { left: x, top: y, width: w, height: h, zIndex: z }), s = svg(n, "svg", { width: w, height: h });
    if (shadow) svg(s, "path", { d: tornPath(w, h, sides, seed, amp, 4), fill: `rgba(35,28,14,${shadow})`, transform: "translate(7 11)" });
    svg(s, "path", { d: tornPath(w, h, sides, seed + 40, amp * 1.25, 5), fill: rim });
    svg(s, "path", { d: tornPath(w, h, sides, seed, amp), fill: col(fill) });
    if (paper) { const g = el(n, "vx-scene paper flat", { inset: "-40px", backgroundPosition: "230px 70px" }); g.style.clipPath = `path("${tornPath(w, h, sides, seed, amp).replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, a, b) => `${(+a + 40).toFixed(1)} ${(+b + 40).toFixed(1)}`)}")`; }
    n.inner = el(n, "in"); if (rot) gsap.set(n, { rotation: rot }); return n;
  };

  /* "plain [marked] words" becomes HTML with highlighter bars; sweep() then draws them. */
  const mark = (t, color) => t.replace(/\[(.+?)\]/g, (_, s) => `<span class="vx-mark"><i${color ? ` style="background:${col(color)}"` : ""}></i><b>${s}</b></span>`);
  const sweep = (tl, n, at, { each = 0.34, gap = 0.05 } = {}) => { [...n.querySelectorAll(".vx-mark > i")].forEach((m, i) => tl.fromTo(m, { scaleX: 0 }, { scaleX: 1, duration: each, ease: "power2.inOut" }, at + i * (each + gap))); };

  /* Dashed leader from a point on the picture to its note. */
  const leader = (host, tl, pts, at, { color = "ink", w = 2.5, d = 0.4 } = {}) => {
    const s = svg(host, "svg", { class: "vx-svg", width: 1920, height: 1080 }), id = "vxl" + (leader.n = (leader.n || 0) + 1), path = "M" + pts.map((p) => p.join(" ")).join("L");
    const len = pts.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
    const m = svg(svg(s, "defs"), "mask", { id, maskUnits: "userSpaceOnUse", x: 0, y: 0, width: 1920, height: 1080 }), r = svg(m, "path", { d: path, fill: "none", stroke: "#fff", "stroke-width": 20, "stroke-dasharray": len + 2 });
    svg(s, "path", { d: path, fill: "none", stroke: col(color), "stroke-width": w, "stroke-dasharray": "12 8", mask: `url(#${id})` });
    tl.fromTo(r, { attr: { "stroke-dashoffset": len + 2 } }, { attr: { "stroke-dashoffset": 0 }, duration: d, ease: "power2.inOut" }, at);
    const a = el(host, "vx-anchor", { left: pts[0][0], top: pts[0][1], background: col(color === "ink" ? "cobalt" : color) }); tl.fromTo(a, { scale: 0 }, { scale: 1, duration: 0.2, ease: "back.out(3)" }, at - 0.05);
    return s;
  };

  /* Printed-ink wear over the whole frame, moved 8 times a second. Call it once per page. Use about 0.12 over full-frame footage. */
  const finish = (host, tl, dur, wear) => { const w = el(host, "vx-wear", { zIndex: 90, opacity: wear }), r = rng(11), n = Math.ceil(dur * 8) + 1, P = Array.from({ length: n }, () => [Math.round((r() - 0.5) * 420), Math.round((r() - 0.5) * 420)]); drive(tl, 0, dur, (t) => { const p = P[Math.min(n - 1, Math.floor(t * 8))]; w.style.transform = `translate(${p[0]}px,${p[1]}px)`; }); };

  const end = (tl, dur) => { tl.set({}, {}, dur); return tl; };
  return { C, col, el, svg, rng, clamp, step, drive, tint, scene, guides, fit, refit, type, meta, tag, put, boil, cut, photo, tornPath, scrap, mark, sweep, leader, finish, end, beat: {} };
})();
