/* Vox Collage beats: eleven 1920x1080 story scenes. Each is VX.beat.<name>(host, config) and returns a GSAP timeline
   that you can place anywhere: tl.add(VX.beat.chart(sceneDiv, config), 12.5). Text and pictures come from config.
   Keep text above y 984: the chapter rail sits below it. */
(() => {
  const { el, svg, clamp, step, drive, scene, guides, fit, type, meta, tag, put, boil, cut, photo, scrap, mark, sweep, leader, end, col, beat } = VX;
  let uid = 0;
  const drift = (tl, n, dur, s = 1.025, o = "50% 50%") => tl.fromTo(n, { scale: 1, transformOrigin: o }, { scale: s, duration: dur, ease: "none" }, 0);
  const dots = (host, tl, { x, y, w, h, color = "ink", at, size = 20, z }) => {
    const d = el(host, "vx-dots", { left: x, top: y, width: w, height: h, color: col(color), backgroundSize: `${size}px ${size}px`, zIndex: z });
    d.style.maskImage = d.style.webkitMaskImage = "radial-gradient(closest-side, #000 97%, transparent 100%)";
    tl.fromTo(d, { autoAlpha: 0, scale: 0.7 }, { autoAlpha: 1, scale: 1, duration: 0.4, ease: step(0.4) }, at);
    return d;
  };

  /* 1. Halftone portrait, a colour strip cut across it, one word on each side of the strip. */
  beat.sliceOpener = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, at = c.sliceAt ?? 0.75;
    const [x0, x1] = c.guides?.v || [592, 1328], [y0, y1] = c.guides?.h || [468, 642], cap = y1 - y0;
    const P = cut(world, { ...c.portrait, z: 1 });
    put(tl, P, 0.1, { y: 620, turn: 2, d: 0.7, ease: "power4.out" });
    boil(tl, P.art, 0.9, D - 0.9, 0.8);
    guides(world, tl, { v: [x0, x1], h: [y0, y1], at: 0 });
    world.querySelectorAll(".vx-guide").forEach((g) => (g.style.zIndex = 2));
    const f = photo(world, { src: c.footage, x: x0, y: y0, w: x1 - x0, h: cap, z: 3 }), each = (D - at) / f.shots.length;
    tl.fromTo(f, { clipPath: "inset(0 50% 0 50%)" }, { clipPath: "inset(0 0% 0 0%)", duration: 0.45, ease: "expo.inOut" }, at);
    f.shots.forEach((m, i) => {
      if (i) tl.fromTo(m, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.01 }, at + i * each);
      tl.fromTo(m, { scale: 1.12, xPercent: i % 2 ? 4 : -4 }, { scale: 1.12, xPercent: i % 2 ? -3 : 3, duration: each + 0.1, ease: "none" }, at + i * each);
    });
    const room = x0 - 80, roomR = 1920 - x1 - 80;
    type(world, tl, c.left, { x: x0 - 32, y: y0, cap, align: "right", maxW: room, from: "right", at: at + 0.22, z: 4, color: c.color });
    type(world, tl, c.right, { x: x1 + 32, y: y0, cap, maxW: roomR, from: "left", at: at + 0.32, z: 4, color: c.color });
    meta(world, tl, c.kicker, { x: x0 - 32, y: y0 - 62, align: "right", color: c.color || "cobalt", size: 32, at: at + 0.6, maxW: room, z: 4 });
    meta(world, tl, c.tail, { x: x1 + 34, y: y1 + 22, at: at + 0.85, size: 28, maxW: roomR, z: 4 });
    if (c.corner) meta(world, tl, c.corner, { x: 64, y: 56, size: 24, color: "soft", at: 0.5 });
    if (c.credit) meta(world, tl, c.credit, { x: 1856, y: 56, size: 24, color: "soft", align: "right", at: 0.6 });
    return end(tl, D);
  };

  /* 2. Clipping lands, the camera pushes in to one paragraph, the highlighter runs line by line. */
  beat.clipping = (host, c) => {
    const tl = gsap.timeline(), { root, world } = scene(host), D = c.duration, zoomAt = c.zoomAt ?? 0.85, z = c.zoom || 1.5, W = 1660, midW = W - 848;
    guides(world, tl, { v: [200, 1720], h: [110], at: 0 });
    const cam = el(world, "vx-full", { zIndex: 7 }), S = scrap(cam, { x: 130, y: 60, w: W, h: 1240, seed: 21, amp: 9 }), I = S.inner;
    put(tl, S, 0.05, { y: 900, rot: -2.2, turn: -5, d: 0.6, ease: "power4.out" });
    el(I, "vx-serif", { position: "absolute", left: 0, top: 46, width: W, textAlign: "center", fontSize: 108, lineHeight: "1.1", whiteSpace: "nowrap" }, c.masthead);
    el(I, "vx-abs", { left: 60, top: 182, width: W - 120, height: 54, borderTop: "4px solid var(--vx-ink)", borderBottom: "2px solid var(--vx-ink)" });
    [["left", 64], ["center", W / 2], ["right", W - 64]].forEach(([align, x], i) => meta(I, tl, c.dateline[i], { x, y: 192, size: 24, align, at: null }));
    const colW = 326, filler = c.filler.map((p) => `<p style="text-indent:1.2em;margin-bottom:.35em">${p}</p>`);
    [60, W - 60 - colW].forEach((x, i) => el(I, "vx-abs", { left: x, top: 274, width: colW, height: 880, overflow: "hidden", font: "500 23px/1.42 VxBody, Georgia, serif", textAlign: "justify", hyphens: "auto", opacity: 0.82 }, [...filler.slice(i), ...filler, ...filler].join("")));
    [404, W - 404].forEach((x) => el(I, "vx-abs", { left: x, top: 274, width: 2, height: 880, background: "var(--vx-ink)", opacity: 0.5 }));
    const M = el(I, "vx-abs", { left: 424, top: 262, width: midW });
    el(M, "vx-serif", { fontSize: 84, lineHeight: "1.02", textAlign: "center" }, c.headline.join("<br>"));
    el(M, "", { width: 180, height: 3, margin: "26px auto 22px", background: "var(--vx-ink)" });
    const B = el(M, "", { font: "600 41px/1.52 VxBody, Georgia, serif" });
    c.lines.forEach((l) => { const s = el(B, "", { whiteSpace: "nowrap" }, `<span style="display:inline-block">${mark(l, c.color)}</span>`).firstChild; fit(s, midW, (k) => (s.style.fontSize = 41 * k + "px")); });
    tl.fromTo(cam, { scale: 1, y: 0, rotation: 0, transformOrigin: "960px 760px", force3D: false }, { scale: z, y: c.panY ?? -235, rotation: 2.2, duration: 1, ease: "power3.inOut" }, zoomAt);
    tl.to(cam, { scale: z * 1.05, duration: Math.max(0.1, D - zoomAt - 1), ease: "none" }, zoomAt + 1);
    sweep(tl, B, c.markAt ?? zoomAt + 0.85, { each: c.markEach || 0.36 });
    tag(root, tl, c.source, { x: 64, y: 878, at: zoomAt + 0.7, tone: "cobalt", z: 8 });
    if (c.note) tag(root, tl, c.note, { x: 64, y: 931, at: zoomAt + 0.85, size: 24, z: 8 });
    return end(tl, D);
  };

  /* 3. Bars or a line on dashed graph paper. Values count up and one callout is pinned to the point that matters. */
  beat.chart = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, X0 = 700, X1 = 1824, Y0 = 880, Y1 = 190, n = c.data.length, slot = (X1 - X0) / n;
    const Y = (v) => Y0 - (v / c.max) * (Y0 - Y1), cx = (i) => X0 + slot * (i + 0.5), bw = slot * 0.62, A = c.barsAt ?? 0.7, H = c.accent || "cobalt";
    const fmt = c.format || ((v) => String(Math.round(v))), hot = Math.max(0, c.data.findIndex((d) => d.hot));
    c.ticks.forEach((v, i) => {
      guides(world, tl, { h: [Y(v)], at: 0.1 + i * 0.05, anchors: false, cls: v ? "faint" : "" });
      meta(world, tl, String(v), { x: 684, y: Y(v) - 38, size: 24, color: "soft", align: "right", at: 0.3 + i * 0.05 });
    });
    const L = el(world, "vx-scene paper", { right: "auto", width: 603 }); // clean paper for the words
    guides(world, tl, { v: [604], at: 0, anchors: false });
    meta(L, tl, c.kicker, { x: 96, y: 150, size: 26, color: "cobalt", at: 0.15, maxW: 470 });
    c.title.forEach((t, i) => type(L, tl, t, { x: 92, y: 216 + i * 128, cap: 104, color: i === c.title.length - 1 ? H : "ink", at: 0.25 + i * 0.09, maxW: 470 }));
    meta(L, tl, c.unit, { x: 96, y: 216 + c.title.length * 128 + 16, size: 26, at: 0.7, free: true, maxW: 470 });
    meta(L, tl, c.source, { x: 96, y: 846, size: 24, color: "soft", at: 1.1, free: true, maxW: 480 });
    const G = svg(world, "svg", { class: "vx-svg", width: 1920, height: 1080 }), id = "vxh" + ++uid, defs = svg(G, "defs");
    const pat = svg(defs, "pattern", { id, width: 10, height: 10, patternUnits: "userSpaceOnUse" });
    svg(pat, "rect", { width: 10, height: 10, fill: col("sheet") }); svg(pat, "circle", { cx: 5, cy: 5, r: 4.3, fill: col("ink") });
    const vals = c.data.map((d, i) => el(world, "vx-meta", { left: cx(i), fontSize: 30, transform: "translateX(-50%)", zIndex: 3, color: col(d.hot ? H : "ink"), textShadow: "0 0 7px var(--vx-paper), 0 0 7px var(--vx-paper), 0 0 7px var(--vx-paper), 0 0 7px var(--vx-paper)" }));
    c.data.forEach((d, i) => meta(world, tl, d.label, { x: cx(i), y: Y0 + 16, size: 24, align: "center", at: A + i * 0.07, maxW: slot - 10, color: d.hot ? H : "ink" }));
    const show = (i, on, v, y) => { vals[i].style.opacity = on ? 1 : 0; vals[i].textContent = fmt(v); vals[i].style.top = y + "px"; };
    if (c.style === "line") {
      const pts = c.data.map((d, i) => [cx(i), Y(d.value)]), seg = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])), sum = seg.reduce((a, b) => a + b, 0), run = c.lineDur || 1.6;
      const path = "M" + pts.map((p) => p.join(" ")).join("L"), clip = svg(svg(defs, "clipPath", { id: id + "c" }), "rect", { x: X0, y: 0, width: 0, height: 1080 });
      svg(G, "path", { d: path + `L${pts[n - 1][0]} ${Y0}L${pts[0][0]} ${Y0}Z`, fill: `url(#${id})`, opacity: 0.26, "clip-path": `url(#${id}c)` });
      const ln = svg(G, "path", { d: path, fill: "none", stroke: col(H), "stroke-width": 9, "stroke-linejoin": "round", "stroke-dasharray": sum });
      const knots = pts.map((p) => svg(G, "rect", { x: p[0] - 9, y: p[1] - 9, width: 18, height: 18, fill: col(H) }));
      let acc = 0; const when = pts.map((_, i) => (acc += i ? seg[i - 1] : 0) / sum), ease = gsap.parseEase("power2.inOut");
      drive(tl, A, D - A, (t) => {
        const q = ease(clamp(t / run)); let k = 0;
        while (k < n - 2 && q > when[k + 1]) k++;
        const u = clamp((q - when[k]) / (when[k + 1] - when[k]));
        ln.setAttribute("stroke-dashoffset", sum * (1 - q)); clip.setAttribute("width", pts[k][0] + (pts[k + 1][0] - pts[k][0]) * u - X0);
        pts.forEach((p, i) => { const on = t > 0 && q >= when[i] - 0.001; knots[i].style.opacity = on ? 1 : 0; show(i, on, c.data[i].value, p[1] - 62); });
      });
    } else {
      const E = gsap.parseEase("expo.out"), bars = c.data.map((d, i) => svg(G, "rect", { x: cx(i) - bw / 2, width: bw, fill: d.hot ? col(H) : `url(#${id})`, stroke: col(d.hot ? H : "ink"), "stroke-width": 2.5 }));
      drive(tl, A, D - A, (t) => bars.forEach((b, i) => {
        const own = t - i * 0.08, v = c.data[i].value * E(clamp(Math.floor(own * 15) / 15 / 0.8));
        b.setAttribute("y", Y(v)); b.setAttribute("height", Math.max(0, Y0 - Y(v))); b.style.opacity = own > 0 ? 1 : 0; show(i, own > 0, v, Y(v) - 48);
      }));
    }
    if (c.callout) {
      const k = c.callout, at = k.at ?? A + 1.3, x = k.x ?? 760, y = k.y ?? 250, w = k.w || 470, h = 176, edge = cx(hot) - (c.style === "line" ? 16 : bw / 2 + 4);
      leader(world, tl, [[edge, Math.max(Y(c.data[hot].value) + (c.style === "line" ? 0 : 40), y + h / 2)], [x + w + 14, y + h / 2]], at, { color: H });
      const s = scrap(world, { x, y, w, h, seed: 9, amp: 6, z: 5 }), big = el(s.inner, "vx-abs", { left: 28, top: 10, font: '400 86px/1.2 "VxDisplay"', color: col(H), whiteSpace: "pre" }, k.big);
      put(tl, s, at + 0.2, { y: 40, rot: -1.2 }); fit(big, w - 56, (q) => (big.style.fontSize = 86 * q + "px"));
      meta(s.inner, tl, k.small, { x: 30, y: 121, size: 24, free: true, at: null, maxW: w - 56 });
    }
    return end(tl, D);
  };

  /* 4. A year ruler slides under a fixed marker and stops at each event. Distances are true to scale. */
  beat.timeline = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, PX = c.pxPerYear || 88, HX = 420, RY = 846, travel = c.travel || 0.95, X = (y) => (y - c.from) * PX, ev = c.events;
    guides(world, tl, { h: [RY], at: 0, anchors: false });
    meta(world, tl, c.kicker, { x: 96, y: 72, size: 26, color: "cobalt", at: 0.1 });
    if (c.credit) meta(world, tl, c.credit, { x: 1824, y: 72, size: 24, color: "soft", align: "right", at: 0.3, free: true });
    const decades = [], strip = el(world, "vx-abs", { left: HX, top: 0, width: 1, height: 1080 }), G = svg(strip, "svg", { class: "vx-svg", width: 1, height: 1080 });
    for (let y = c.from; y <= c.to; y++) {
      const big = y % 10 === 0;
      svg(G, "rect", { x: X(y) - (big ? 2 : 1), y: RY, width: big ? 4 : 2, height: big ? 46 : y % 5 ? 18 : 32, fill: col("ink") });
      if (big) decades.push([y, meta(strip, tl, String(y), { x: X(y), y: RY + 88, size: 28, align: "center", at: null })]);
    }
    const cards = ev.map((e) => {
      const k = el(strip, "vx-abs", { left: X(e.year), top: 0, width: 1, height: 1080 });
      el(k, "vx-guide v", { left: -1, top: 190, height: RY - 190 }); el(k, "vx-anchor", { left: 0, top: RY });
      if (e.img) k.art = cut(k, { ...e.img, x: e.img.x ?? 540, bottom: 1080 - RY + 8, z: 1 });
      type(k, tl, String(e.year), { x: 34, y: 200, cap: 170, at: null, z: 2 });
      el(k, "vx-serif vx-abs", { left: 38, top: 404, fontSize: 60, lineHeight: "1.08", whiteSpace: "pre", zIndex: 2 }, e.title.join("<br>"));
      meta(k, tl, e.note, { x: 40, y: 404 + e.title.length * 65 + 20, size: 26, at: null, free: true, color: "soft", z: 2 });
      return k;
    });
    cards.forEach((k, i) => {
      const on = i ? ev[i].at - 0.25 : 0.25;
      tl.fromTo(k, { opacity: 0.16 }, { opacity: 1, duration: 0.2 }, on);
      if (k.art) tl.fromTo(k.art, { y: 60, rotation: 4 }, { y: 0, rotation: 0, duration: 0.5, ease: step(0.5, "back.out(1.6)") }, on);
      if (i < cards.length - 1) tl.to(k, { opacity: 0.16, duration: 0.2 }, ev[i + 1].at - travel * 0.5);
    });
    const pin = el(world, "vx-abs", { left: HX, top: RY - 1, zIndex: 8 });
    el(pin, "vx-abs", { left: -13, top: 0, width: 26, height: 26, background: col("cobalt"), clipPath: "polygon(50% 0, 100% 60%, 100% 100%, 0 100%, 0 60%)" });
    const yr = el(pin, "vx-tag cobalt", { left: 0, top: 24, fontSize: 34, transform: "translateX(-50%)", padding: "12px 18px" });
    const into = gsap.parseEase("power4.out"), move = gsap.parseEase("power3.inOut");
    drive(tl, 0, D, (t) => { // the year under the marker decides where the ruler is
      let y = ev[0].year - (700 / PX) * (1 - into(clamp((t - 0.1) / 0.8)));
      for (let i = 1; i < ev.length; i++) y += (ev[i].year - ev[i - 1].year) * move(clamp((t - ev[i].at + travel * 0.72) / travel));
      strip.style.transform = `translateX(${-X(y)}px)`; yr.textContent = Math.round(Math.max(c.from, y));
      decades.forEach(([d, m]) => { const x = HX + X(d) - X(y); m.style.opacity = clamp((Math.min(x, 1920 - x) - 44) / 40); }); // never cut by the frame edge
    });
    tl.fromTo(pin, { scale: 0 }, { scale: 1, duration: 0.3, ease: "back.out(2)" }, 0.5);
    return end(tl, D);
  };

  /* 5. One cut-out with a thick colour outline, dot shadow behind it, and notes on dashed leaders. */
  beat.cutoutHero = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration;
    guides(world, tl, { v: c.guides?.v || [96, 1824], h: c.guides?.h || [470], at: 0 });
    meta(world, tl, c.kicker, { x: 120, y: 72, size: 28, color: "cobalt", at: 0.3 });
    c.title.forEach((t, i) => type(world, tl, t.text, { x: t.x, y: t.y, cap: t.cap, color: t.color || "ink", align: t.align, at: 0.15 + i * 0.12, maxW: t.maxW, z: 1 }));
    if (c.dots) dots(world, tl, { ...c.dots, at: 0.3, z: 1 });
    const O = cut(world, { ...c.object, z: 3 });
    put(tl, O, 0.4, { x: c.object.fromX ?? 900, y: 0, turn: 1.5, d: 0.8, ease: "power4.out" }); boil(tl, O.art, 1.2, D - 1.2, 0.7);
    const front = el(world, "vx-full", { zIndex: 5 });
    c.labels.forEach((l, i) => {
      const at = l.at ?? 1.15 + i * 0.35, e = l.path[l.path.length - 1], x = e[0] + (l.align === "right" ? -14 : 14);
      leader(front, tl, l.path, at);
      type(front, tl, l.text, { x, y: e[1] - 22, cap: 44, color: "ink", align: l.align, at: at + 0.3 });
      meta(front, tl, l.sub, { x, y: e[1] + 34, size: 25, free: true, align: l.align, at: at + 0.4 });
    });
    drift(tl, world, D, 1.015, "50% 60%");
    return end(tl, D);
  };

  /* 6. Dot map from real coordinates. Pins drop, then a lens slides between them and shows a closer look.
     The default outline is the lower 48 states, simplified from Natural Earth (public domain). */
  const US = [[-122.8,49],[-95.2,49],[-95.2,49.4],[-94.6,48.8],[-93.6,48.6],[-91.6,48.1],[-90.8,48.3],[-89.6,48],[-88.4,48.3],[-87.4,47.9],[-84.9,46.9],[-84.1,46.5],[-83.5,46],[-83.6,45.8],[-82.6,45.3],[-82.1,43.6],[-82.4,43],[-83.1,42.1],[-82.7,41.7],[-81.3,42.2],[-78.9,42.9],[-79.2,43.5],[-76.8,43.6],[-76.4,44.1],[-74.9,45],[-71.5,45],[-70.7,45.5],[-70,46.7],[-69.2,47.4],[-68.2,47.4],[-67.8,47.1],[-67.8,45.7],[-67,44.8],[-69.1,44],[-70.1,43.7],[-70.8,42.9],[-70.5,41.8],[-69.9,41.9],[-70.6,41.5],[-72.9,41.2],[-73.7,40.9],[-72,41],[-74,40.6],[-74.2,39.7],[-74.9,38.9],[-75.5,39.5],[-75.1,38.4],[-75.9,37.2],[-75.7,37.9],[-76.3,39.1],[-76.3,37],[-75.7,35.6],[-76.4,34.8],[-77.4,34.5],[-78.1,33.9],[-79.1,33.5],[-80.9,32],[-81.5,30.7],[-80.5,28.5],[-80.1,26.2],[-80.4,25.2],[-81.2,25.2],[-81.7,25.9],[-82.7,27.5],[-82.7,28.6],[-83.7,29.9],[-84.1,30.1],[-85.3,29.7],[-86.4,30.4],[-89.6,30.2],[-89.2,29.3],[-90.9,29.1],[-91.6,29.7],[-93.8,29.7],[-94.7,29.5],[-97.1,27.8],[-97.4,26.7],[-97.1,25.9],[-99,26.4],[-99.5,27.5],[-101,29.4],[-101.7,29.8],[-102.5,29.8],[-103.1,29],[-104.5,29.6],[-105,30.6],[-106.5,31.8],[-108.2,31.8],[-108.2,31.3],[-111,31.3],[-114.8,32.5],[-117.1,32.5],[-117.9,33.6],[-118.5,34],[-120.6,34.6],[-121.7,36.2],[-122.5,37.8],[-123.7,39],[-124.4,40.3],[-124.1,43.7],[-123.9,45.5],[-124.7,48.2],[-123.1,48],[-122.6,47.1]];
  const albers = (land, box, [p1, p2, p0, l0]) => { // equal-area projection fitted to box [x, y, w, h]
    const R = Math.PI / 180, n = (Math.sin(p1 * R) + Math.sin(p2 * R)) / 2, C = Math.cos(p1 * R) ** 2 + 2 * n * Math.sin(p1 * R), rho = (p) => Math.sqrt(C - 2 * n * Math.sin(p * R)) / n;
    const raw = ([lo, la]) => { const t = n * (lo - l0) * R; return [rho(la) * Math.sin(t), rho(la) * Math.cos(t) - rho(p0)]; };
    const Q = land.map(raw), lim = (k, f) => f(...Q.map((q) => q[k])), a = lim(0, Math.min), b = lim(1, Math.min), s = Math.min(box[2] / (lim(0, Math.max) - a), box[3] / (lim(1, Math.max) - b));
    return (ll) => { const q = raw(ll); return [box[0] + (q[0] - a) * s, box[1] + (q[1] - b) * s]; };
  };
  beat.mapLens = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, box = c.box || [610, 100, 1230, 780], id = "vxm" + ++uid, mers = c.meridians || [];
    const land = (c.land || US).flatMap((a, i, all) => { const b = all[(i + 1) % all.length], k = Math.max(1, Math.ceil(Math.abs(b[0] - a[0]) / 3)); return Array.from({ length: k }, (_, j) => [a[0] + ((b[0] - a[0]) * j) / k, a[1] + ((b[1] - a[1]) * j) / k]); });
    const P = albers(land, box, c.projection || [29.5, 45.5, 37.5, -96]), line = (pts) => "M" + pts.map((d) => P(d).map((v) => v.toFixed(1)).join(" ")).join("L"), shape = line(land) + "Z";
    const [la0, la1] = c.latRange || [51.2, 24], mer = (lo) => line(Array.from({ length: 24 }, (_, i) => [lo, la0 + ((la1 - la0) * i) / 23]));
    const draw = (parent, near) => {
      const g = svg(parent, "svg", { class: "vx-svg", width: 1920, height: 1080 }), k = id + (near ? "b" : "a"), d = near ? 6 : 13, p = svg(svg(g, "defs"), "pattern", { id: k, width: d, height: d, patternUnits: "userSpaceOnUse" });
      svg(p, "circle", { cx: d / 2, cy: d / 2, r: near ? 1.1 : 4.1, fill: col(near ? "soft" : "ink") });
      if (near) svg(g, "path", { d: shape, fill: col("sheet"), stroke: col("ink"), "stroke-width": 1.4 });
      return [g, svg(g, "path", { d: shape, fill: `url(#${k})` })];
    };
    const [g, f] = draw(world, false); tl.fromTo(f, { opacity: 0 }, { opacity: 0.92, duration: 0.5, ease: "steps(5)" }, 0.15);
    mers.forEach((m, i) => {
      const at = m.at ?? 0.7 + i * 0.12, r = svg(svg(g, "clipPath", { id: id + "c" + i }), "rect", { x: 0, y: 0, width: 1920, height: 1080 }), e = P([m.lon, la1]);
      svg(g, "path", { d: mer(m.lon), fill: "none", stroke: col("paper"), "stroke-width": 13, "clip-path": `url(#${id}c${i})` });
      svg(g, "path", { d: mer(m.lon), fill: "none", stroke: col("cobalt"), "stroke-width": 4, "stroke-dasharray": "14 9", "clip-path": `url(#${id}c${i})` });
      tl.fromTo(r, { attr: { height: 0 } }, { attr: { height: 1080 }, duration: 0.6, ease: "power2.inOut" }, at);
      if (m.label) tag(world, tl, m.label, { x: e[0], y: e[1] + 8, tone: "cobalt", size: 24, align: "center", at: at + 0.45 });
    });
    const pins = c.pins.map((p, i) => {
      const [x, y] = P(p.at), k = el(world, "vx-abs", { left: x, top: y, zIndex: 3 });
      el(k, "vx-abs", { left: -14, top: -14, width: 28, height: 28, borderRadius: "50%", background: col(p.color || "yellow"), border: "5px solid var(--vx-ink)", boxShadow: "0 0 0 4px var(--vx-paper)" });
      tl.fromTo(k, { scale: 0, y: -60 }, { scale: 1, y: 0, duration: 0.35, ease: step(0.35, "back.out(2)") }, p.t ?? 1.1 + i * 0.12);
      return [x, y];
    });
    meta(world, tl, c.kicker, { x: 96, y: 72, size: 26, color: "cobalt", at: 0.1 });
    c.title.forEach((t, i) => type(world, tl, t, { x: 92, y: 140 + i * 126, cap: 102, at: 0.25 + i * 0.1, z: 4, color: i === c.title.length - 1 ? "cobalt" : "ink", maxW: 500 }));
    meta(world, tl, c.source, { x: 96, y: 846, size: 24, color: "soft", free: true, at: 0.8, maxW: 520 });
    // the lens: a second, closer drawing of the same map inside a round window
    const L = c.lens, S = L.size || 380, Z = L.zoom || 3, st = L.stops, hop = 0.7, off = L.offset || [0, 0], ease = gsap.parseEase("power3.inOut");
    const wrap = el(world, "vx-abs", { left: 0, top: 0, width: S, height: S, zIndex: 6 }), ring = el(wrap, "vx-abs", { inset: 0, borderRadius: "50%", overflow: "hidden", background: "#ddd3c0", border: "10px solid var(--vx-ink)", boxShadow: "0 0 0 9px var(--vx-yellow), 14px 20px 0 9px rgba(35,28,14,.22)" });
    const near = el(ring, "vx-abs", { left: 0, top: 0, width: 1920, height: 1080, transformOrigin: "0 0" }), [g2] = draw(near, true);
    mers.forEach((m) => svg(g2, "path", { d: mer(m.lon), fill: "none", stroke: col("cobalt"), "stroke-width": 1.8, "stroke-dasharray": "5 3.4" }));
    c.pins.forEach((p, i) => svg(g2, "circle", { cx: pins[i][0], cy: pins[i][1], r: 5, fill: col(p.color || "yellow"), stroke: col("ink"), "stroke-width": 1.6 }));
    const labels = st.map((o) => {
      const w = o.w || 380, k = el(world, "vx-abs", { left: 0, top: 0, zIndex: 7 }), s = scrap(k, { x: 0, y: 0, w, h: 142, seed: 31, amp: 5 }), t = el(s.inner, "vx-abs", { left: 24, top: 10, font: '400 62px/1.2 "VxDisplay"', whiteSpace: "pre" }, o.big);
      fit(t, w - 48, (q) => (t.style.fontSize = 62 * q + "px")); meta(s.inner, tl, o.small, { x: 26, y: 90, size: 24, free: true, at: null, maxW: w - 50 }); return k;
    });
    drive(tl, 0, D, (t) => {
      let q = pins[st[0].pin];
      for (let i = 1; i < st.length; i++) { const u = ease(clamp((t - (st[i].at - hop)) / hop)), b = pins[st[i].pin]; q = [q[0] + (b[0] - q[0]) * u, q[1] + (b[1] - q[1]) * u]; }
      const x = clamp(q[0] + off[0], S / 2 + 30, 1890 - S / 2), y = clamp(q[1] + off[1], S / 2 + 30, 890 - S / 2);
      wrap.style.left = x - S / 2 + "px"; wrap.style.top = y - S / 2 + "px"; near.style.transform = `translate(${S / 2 - 10 - q[0] * Z}px,${S / 2 - 10 - q[1] * Z}px) scale(${Z})`;
      labels.forEach((k, i) => { const w = st[i].w || 380; k.style.left = clamp(x - w / 2, 40, 1880 - w) + "px"; k.style.top = y + S / 2 - 48 + "px"; });
    });
    tl.fromTo(wrap, { scale: 0, rotation: -20 }, { scale: 1, rotation: 0, duration: 0.5, ease: step(0.5, "back.out(1.5)") }, st[0].at);
    labels.forEach((k, i) => { tl.fromTo(k, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.25, ease: step(0.25) }, st[i].at + (i ? 0.02 : 0.35)); if (i < st.length - 1) tl.to(k, { autoAlpha: 0, duration: 0.08 }, st[i + 1].at - hop); });
    return end(tl, D);
  };

  /* 7. Transcript card: lines arrive with the voice, key words get the highlighter, a waveform tracks the audio. */
  beat.quote = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, X = 800, W = 1010, A = c.accent || "crimson";
    guides(world, tl, { v: [700], h: [180, 868], at: 0 });
    if (c.dots) dots(world, tl, { ...c.dots, at: 0.25, z: 1 });
    const P = cut(world, { ...c.portrait, z: 2 }); put(tl, P, 0.15, { x: -500, y: 40, turn: -3, d: 0.65, ease: "power4.out" }); boil(tl, P.art, 0.9, D - 0.9, 0.7, 8);
    const S = scrap(world, { x: X - 50, y: 116, w: W + 60, h: 640, seed: 17, amp: 8, z: 3 }); put(tl, S, 0.35, { x: 300, y: 0, rot: 0.7, turn: 3 });
    meta(S.inner, tl, c.kicker, { x: 54, y: 48, size: 26, color: A, at: 0.7 });
    c.lines.forEach((l, i) => {
      const d = l.d || 0.7, r = el(S.inner, "vx-serif vx-abs", { left: 52, top: 118 + i * 108, whiteSpace: "nowrap", fontSize: 82, lineHeight: "1.2" }, mark(l.text, c.mark));
      fit(r, W - 50, (k) => (r.style.fontSize = 82 * k + "px"));
      tl.fromTo(r, { clipPath: "inset(-5% 100% -5% -3%)" }, { clipPath: "inset(-5% -3% -5% -3%)", duration: d, ease: "power1.inOut" }, l.at); sweep(tl, r, l.at + d - 0.1);
    });
    type(S.inner, tl, c.name, { x: 54, y: 520, cap: 40, color: "ink", at: 0.9 }); meta(S.inner, tl, c.role, { x: 54, y: 574, size: 25, free: true, color: "soft", at: 1 });
    const n = 84, r = VX.rng(c.seed || 4), G = el(world, "vx-abs", { left: X, top: 800, width: W, height: 136, zIndex: 4 }), pad = (v) => String(Math.floor(v)).padStart(2, "0");
    const B = Array.from({ length: n }, (_, i) => { const env = 0.35 + 0.65 * Math.abs(Math.sin(i * 0.31) * Math.cos(i * 0.083 + 0.4)), h = Math.max(8, 118 * env * (0.45 + 0.55 * r())); return el(G, "vx-abs", { left: i * (W / n), top: 68 - h / 2, width: 7, height: h }); });
    meta(world, tl, c.audio.label, { x: X, y: 940, size: 26, at: 0.8, free: true, z: 4 }); const T = meta(world, tl, "00:00:00", { x: X + W, y: 940, size: 26, align: "right", at: null, z: 4 });
    drive(tl, 0, D, (t) => {
      const q = t / D, s = c.audio.from + t;
      B.forEach((b, i) => { const on = i / n < q, by = Math.max(0, 1 - Math.abs(i / n - q) * 16); b.style.background = col(on ? A : "ink"); b.style.opacity = t > 0.4 + i * 0.006 ? (on ? 1 : 0.42) : 0; b.style.transform = `scaleY(${(1 + by * 0.35 * Math.sin(Math.floor(t * 15) * 1.7 + i)).toFixed(3)})`; });
      T.textContent = `${pad(s / 3600)}:${pad((s / 60) % 60)}:${pad(s % 60)}`;
    });
    return end(tl, D);
  };

  /* 8. A against B: paper on the left, flat colour on the right, rows that answer each other across the centre line. */
  beat.split = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration;
    const side = (o, right) => {
      const p = el(world, "vx-abs", { left: right ? 960 : 0, top: 0, width: 960, height: 1080, overflow: "hidden", background: right ? col(c.color || "cobalt") : undefined }), at = right ? 0.3 : 0.12, x = right ? 896 : 64, align = right ? "right" : "left";
      if (right) tl.fromTo(p, { clipPath: "inset(0 0 0 100%)" }, { clipPath: "inset(0 0 0 0%)", duration: 0.5, ease: "expo.inOut" }, 0.05);
      const O = cut(p, { ...o.img, z: 1 }); put(tl, O, at + 0.15, { y: 300, turn: right ? 3 : -3, d: 0.6, ease: "power4.out" }); boil(tl, O.art, 1, D - 1, 0.7, right ? 5 : 9);
      const T = el(p, "vx-full", { zIndex: 3 }); meta(T, tl, o.kicker, { x, y: 64, size: 26, color: right ? "sheet" : "cobalt", align, at: at + 0.1 });
      type(T, tl, o.title, { x, y: 122, cap: 128, color: right ? "sheet" : "ink", align, at: at + 0.15, maxW: 780 }); return T;
    };
    const L = side(c.a, false), R = side(c.b, true), mid = el(world, "vx-full", { zIndex: 5 });
    guides(mid, tl, { v: [960], at: 0.2, anchors: false, cls: "light" });
    c.rows.forEach((r, i) => {
      const y = 660 + i * 112, at = r.at ?? 1 + i * 0.45;
      [[L, r.a, 0], [R, r.b, 1]].forEach(([p, t, right]) => {
        const s = scrap(p, { x: right ? 372 : 64, y, w: 524, h: 90, seed: 50 + i * 3 + right, amp: 5, shadow: 0.25 }), q = el(s.inner, "vx-serif vx-abs", { left: right ? "auto" : 26, right: right ? 26 : "auto", top: 15, fontSize: 44, lineHeight: "1.25", whiteSpace: "nowrap" }, t);
        fit(q, 470, (k) => (q.style.fontSize = 44 * k + "px")); put(tl, s, at + right * 0.12, { x: right ? 200 : -200, y: 0, turn: 0, d: 0.4, ease: "power4.out" });
      });
      if (r.label) tag(mid, tl, r.label, { x: 960, y: y + 20, align: "center", size: 24, tone: "yellow", at: at + 0.15 });
    });
    const v = el(mid, "vx-abs", { left: 898, top: 122, width: 124, height: 124, background: col("yellow") }); type(v, tl, c.vs || "VS", { x: 62, y: 34, cap: 56, color: "ink", align: "center", at: 0.7 });
    tl.fromTo(v, { scale: 0, rotation: -30 }, { scale: 1, rotation: -4, duration: 0.4, ease: step(0.4, "back.out(2)") }, 0.55);
    return end(tl, D);
  };

  /* 9. The chapter rail, for a whole video: chapters [{title, end}], from and to are the seconds this rail covers. */
  beat.rail = (host, c) => {
    const tl = gsap.timeline(), D = c.duration, x0 = 64, x1 = 1856, total = c.chapters[c.chapters.length - 1].end, from = c.from || 0, to = c.to ?? total, X = (t) => x0 + ((x1 - x0) * t) / total, ink = c.light ? "#fffdf8" : col("ink"), L = el(host, "vx-full", { zIndex: 60 });
    if (c.strip) { el(L, "vx-scene paper", { inset: "auto", left: 0, top: 984, width: 1920, height: 96, backgroundPosition: "0 -984px" }); el(L, "vx-guide h", { top: 983 }); } // its own strip of paper, for busy scenes
    const segs = c.chapters.map((k, i) => {
      const a = i ? c.chapters[i - 1].end : 0, l = X(a) + (i ? 5 : 0), r = X(k.end) - (i < c.chapters.length - 1 ? 5 : 0), s = el(L, "vx-abs", { left: l, top: 1040, width: r - l, height: 6, background: c.light ? "rgba(255,253,248,.42)" : "rgba(23,21,15,.24)" });
      return { a, b: k.end, f: el(s, "vx-abs", { inset: 0, background: col(c.color || "cobalt"), transformOrigin: "0 50%" }) };
    });
    const n = el(L, "vx-meta", { left: x0, top: 998, fontSize: 24, color: ink }), m = el(L, "vx-meta", { left: x1, top: 998, fontSize: 24, color: ink, transform: "translateX(-100%)" });
    drive(tl, 0, D, (t) => {
      const now = from + (t / D) * (to - from); let k = segs.findIndex((s) => now < s.b); if (k < 0) k = segs.length - 1;
      segs.forEach((s) => (s.f.style.transform = `scaleX(${clamp((now - s.a) / (s.b - s.a))})`)); n.textContent = `${String(k + 1).padStart(2, "0")}  ${c.chapters[k].title}`; m.textContent = `${k + 1} / ${segs.length}`;
    });
    tl.fromTo(L, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.3 }, c.in ?? 0.1);
    return end(tl, D);
  };
  /* Source credit on torn paper over footage. Leave out footage to use it as an overlay on your own scene. */
  beat.lowerThird = (host, c) => {
    const tl = gsap.timeline(), D = c.duration, { world } = scene(host, { paper: false }), at = c.at ?? 0.4, W = c.w || 860, y = 716;
    if (c.footage) { const f = photo(world, { src: c.footage, x: 0, y: 0, w: 1920, h: 1080, focus: c.focus }); tl.fromTo(f.shots[0], { scale: 1.04 }, { scale: 1.12, duration: D, ease: "none" }, 0); el(world, "vx-full", { background: "linear-gradient(0deg, rgba(12,10,6,.78), rgba(12,10,6,0) 30%)" }); }
    const G = el(world, "vx-full"), b = scrap(G, { x: -40, y: y + 150, w: W * 0.86, h: 92, fill: "cobalt", sides: "rb", seed: 23, amp: 6 }), a = scrap(G, { x: -40, y, w: W + 40, h: 166, sides: "trb", seed: 14, amp: 8, shadow: 0.3 });
    put(tl, b, at + 0.12, { x: -900, y: 0, turn: 0, d: 0.5, ease: "power4.out" }); put(tl, a, at, { x: -1000, y: 0, turn: 0, d: 0.5, ease: "power4.out" });
    type(a.inner, tl, c.title, { x: 104, y: 32, cap: 64, color: "ink", at: at + 0.25, maxW: W - 110 }); meta(a.inner, tl, c.sub, { x: 106, y: 108, size: 27, free: true, at: at + 0.45, maxW: W - 110 });
    meta(b.inner, tl, c.source, { x: 106, y: 33, size: 25, free: true, color: "sheet", at: at + 0.55, maxW: W * 0.86 - 140 });
    if (c.out) tl.to(G, { x: -1100, duration: 0.4, ease: step(0.4, "power3.in") }, c.out);
    if (c.rail) tl.add(beat.rail(host, { duration: D, light: true, ...c.rail }), 0);
    return end(tl, D);
  };

  /* 10. Torn sheets sweep across. The frame is fully covered from start + coverAt for hold seconds, so cut there.
     Leave out a and b to use it as an overlay between any two scenes. */
  beat.tornWipe = (host, c) => {
    const tl = gsap.timeline(), D = c.duration, { world } = scene(host, { paper: false }), s = c.start || 0, cover = c.coverAt ?? 0.5, hold = c.hold ?? 0.6, K = c.color || "cobalt", t0 = s + cover;
    if (c.a) {
      const A = photo(world, { src: c.a, x: 0, y: 0, w: 1920, h: 1080 }), B = photo(world, { src: c.b, x: 0, y: 0, w: 1920, h: 1080 });
      tl.fromTo(B, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.01 }, t0); tl.fromTo(A.shots[0], { scale: 1.02 }, { scale: 1.07, duration: D, ease: "none" }, 0); tl.fromTo(B.shots[0], { scale: 1.1 }, { scale: 1.03, duration: D, ease: "none" }, 0);
    }
    const sheet = (fill, seed, first) => { // the colour sheet leads on the way in and trails on the way out
      const n = scrap(world, { x: -190, y: -30, w: 2300, h: 1140, fill, sides: "rl", seed, amp: 26, shadow: 0.35, z: 3, paper: !first });
      tl.fromTo(n, { x: -2620 }, { x: 0, duration: cover - (first ? 0.1 : 0), ease: step(cover, "power3.out", 24) }, s); tl.to(n, { x: 2620, duration: cover, ease: step(cover, "power3.in", 24) }, t0 + hold + (first ? 0.1 : 0)); return n;
    };
    sheet(K, 61, true); const I = el(sheet("paper", 77, false).inner, "vx-abs", { left: 190, top: 30, width: 1920, height: 1080 });
    guides(I, tl, { v: [592], h: [430, 604], at: t0 - 0.6 });
    if (c.number) {
      type(I, tl, c.number, { x: 560, y: 430, cap: 174, align: "right", color: K, at: t0 - 0.15, d: 0.3, from: "right" }); type(I, tl, c.title, { x: 628, y: 430, cap: 174, color: "ink", at: t0 - 0.1, d: 0.35, from: "left", maxW: 1210 });
      meta(I, tl, c.sub, { x: 630, y: 632, size: 30, free: true, at: t0 });
    }
    return end(tl, D);
  };

  /* 11. End card with room for YouTube's end screen: one 16:9 video slot and one round subscribe slot. */
  beat.nextChapter = (host, c) => {
    const tl = gsap.timeline(), { world } = scene(host), D = c.duration, X = 1010, Y = 262, W = 814, H = 458, y = Y + c.title.length * 160 + 14;
    guides(world, tl, { v: [X, X + W], h: [Y, Y + H], at: 0 });
    const f = photo(world, { src: c.image, x: X, y: Y, w: W, h: H, z: 1 }); tl.fromTo(f, { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 0.5, ease: "expo.inOut" }, 0.45);
    if (c.slice) { const q = photo(world, { src: c.slice, x: X, y: Y + H * 0.36, w: W, h: H * 0.27, z: 2 }); tl.fromTo(q, { clipPath: "inset(0 50% 0 50%)" }, { clipPath: "inset(0 0% 0 0%)", duration: 0.45, ease: "expo.inOut" }, 0.95); tl.fromTo(q.shots[0], { scale: 1.1, xPercent: -3 }, { scale: 1.1, xPercent: 3, duration: D, ease: "none" }, 0); }
    meta(world, tl, c.kicker, { x: 96, y: 186, size: 30, color: "cobalt", at: 0.25 });
    c.title.forEach((t, i) => type(world, tl, t, { x: 92, y: Y + i * 160, cap: 138, color: i === c.title.length - 1 ? "cobalt" : "ink", at: 0.35 + i * 0.1, maxW: 850 }));
    meta(world, tl, c.sub, { x: 96, y, size: 30, free: true, at: 0.9, maxW: 850 }); tag(world, tl, c.slotLabel, { x: X, y: Y + H + 24, tone: "cobalt", at: 1.1 });
    if (c.subscribe) {
      const k = el(world, "vx-abs", { left: 96, top: y + 160, width: 168, height: 168, borderRadius: "50%", border: "3px dashed var(--vx-ink)" }); tl.fromTo(k, { scale: 0, rotation: -90 }, { scale: 1, rotation: 0, duration: 0.5, ease: step(0.5, "back.out(1.6)") }, 1);
      type(world, tl, c.subscribe[0], { x: 296, y: y + 196, cap: 48, color: "ink", at: 1.15 }); meta(world, tl, c.subscribe[1], { x: 298, y: y + 260, size: 26, free: true, at: 1.3, color: "soft" });
    }
    if (c.cut) { const O = cut(world, { ...c.cut, z: 4 }); put(tl, O, 1.05, { y: 260, turn: 6, d: 0.55 }); boil(tl, O.art, 1.6, Math.max(0.3, D - 1.6), 0.8); }
    return end(tl, D);
  };

  /* A whole video from one CONFIG: scenes in order, torn wipes between chapters, one rail, music, sound and voice.
     A scene lasts dur seconds, or as long as its vo line takes at CONFIG.wpm plus a breath. See starters/vox-explainer-16x9. */
  VX.compose = (stage, C) => {
    const tl = gsap.timeline({ paused: true }), wpm = C.wpm || 165, WIPE = 0.5, say = (t) => (t ? (t.trim().split(/\s+/).length / wpm) * 60 : 0), plan = []; let t = 0;
    const audio = (src, at, vol = 0.4, dur) => { const a = document.createElement("audio"); a.src = src; a.dataset.start = at.toFixed(3); a.dataset.volume = vol; if (dur) a.dataset.duration = dur.toFixed(3); a.preload = "none"; stage.appendChild(a); };
    C.scenes.forEach((s, i) => {
      const hold = s.wipe && i ? s.wipe.hold ?? (s.wipe.number ? 1 : 0.1) : 0, dur = s.dur || +(say(s.vo) + 0.9).toFixed(2);
      if (hold) plan[i - 1].wipe = { ...s.wipe, hold, from: t - WIPE }; // the old scene ends under the paper
      plan.push({ s, at: t + hold, dur, talk: say(s.vo) }); t += hold + dur;
    });
    const total = t;
    plan.forEach(({ s, at, dur, talk }, i) => {
      const host = el(stage, "vx-full", { zIndex: 10 + i }); host.dataset.scene = s.beat;
      tl.add(beat[s.beat](host, { ...s.config, duration: dur }), at);
      if (i) { tl.set(host, { autoAlpha: 0 }, 0); tl.set(host, { autoAlpha: 1 }, at); } if (i < plan.length - 1) tl.set(host, { autoAlpha: 0 }, at + dur + (plan[i].wipe ? 0.02 : 0));
      (s.sfx || []).forEach(([src, a, vol]) => audio(src, at + a, vol)); if (s.voice) audio(s.voice, at + (s.voiceAt || 0.1), 1);
      if (talk + 0.1 > dur) console.info(`[vox] scene ${i + 1} (${s.beat}): the line needs about ${talk.toFixed(1)}s, the scene is ${dur}s`);
    });
    plan.filter((p) => p.wipe).forEach(({ wipe: w }) => { const host = el(stage, "vx-full", { zIndex: 70 }), d = WIPE * 2 + w.hold + 0.15; tl.add(beat.tornWipe(host, { ...w, start: 0, coverAt: WIPE, duration: d }), w.from); tl.set(host, { autoAlpha: 0 }, 0); tl.set(host, { autoAlpha: 1 }, w.from); tl.set(host, { autoAlpha: 0 }, w.from + d); if (C.wipeSound) audio(C.wipeSound[0], w.from, C.wipeSound[1]); });
    // chapters: a scene with chapter starts a new one
    const starts = plan.filter((p) => p.s.chapter), chapters = starts.map((p, i) => ({ title: p.s.chapter, end: starts[i + 1] ? starts[i + 1].at : total }));
    if (C.rail !== false) tl.add(beat.rail(stage, { duration: total, strip: true, chapters, in: C.railAt ?? 1.2 }), 0);
    if (C.music) audio(C.music[0], 0, C.music[1], total); if (C.voiceover) audio(C.voiceover, 0, 1);
    // read-along: add #vo=1 to the address to see each line on screen while you record
    window.__voCues = plan.filter((p) => p.s.vo).map((p) => ({ start: +p.at.toFixed(2), end: +(p.at + p.dur).toFixed(2), needs: +p.talk.toFixed(2), text: p.s.vo }));
    if (/[#&]vo=1/.test(location.hash)) { const n = el(stage, "vx-tag", { left: 960, top: 24, transform: "translateX(-50%)", zIndex: 99, fontSize: 26, textTransform: "none", letterSpacing: 0 }); drive(tl, 0, total, (x) => { const q = window.__voCues.find((v) => x >= v.start && x < v.end); n.textContent = q ? q.text : ""; n.style.opacity = q ? 1 : 0; }); }
    stage.dataset.duration = total.toFixed(2); VX.finish(stage, tl, total, C.wear); return end(tl, total);
  };
})();
