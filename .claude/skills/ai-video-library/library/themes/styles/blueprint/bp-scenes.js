/* Blueprint scenes: BP.scene.<name>(root, tl, t0, cfg). Each one draws into a 1080x1920 element placed on a sheet. */
(function () {
  const BP = window.BP, E = BP.E, S = BP.scene;
  const start = (root) => { const s = BP.svg(root); return s; };

  // 1. Construction lines shoot across, the part is outlined over them, then it is measured.
  S.hook = (root, tl, t0, c) => {
    const s = start(root), cx = 540, cy = c.cy || 1120, r = 312;
    const con = [`M-60 ${cy - r}H1140`, `M1140 ${cy + r}H-60`, `M${cx - r} ${cy + r + 150}V${cy - r - 130}`, `M${cx + r} ${cy - r - 130}V${cy + r + 150}`, `M${cx - r - 90} ${cy - r - 90}L${cx + r + 90} ${cy + r + 90}`, `M${cx + r + 90} ${cy - r - 90}L${cx - r - 90} ${cy + r + 90}`].map((d) => BP.line(s, d, "con"));
    BP.draw(tl, con, t0, .42, { each: .05, ease: E.shoot });
    const chip = BP.chip(s, cx, cy, r);
    BP.draw(tl, chip.out, t0 + .1, .62);
    BP.draw(tl, chip.pins, t0 + .4, .16, { each: .011, ease: "none" });
    BP.draw(tl, chip.det, t0 + .5, .42, { each: .025 });
    BP.words(root, tl, Object.assign({ x: 72, y: 226, size: 168, at: t0, gap: .13 }, c.title));
    if (c.dim) BP.dim(root, s, tl, t0 + 1.15, { x1: cx - r, y1: cy + r + 118, x2: cx + r, y2: cy + r + 118, text: c.dim, gap: 210, size: 64 });
  };

  // 2. A closed part lifts apart into its layers. Every layer gets a leader line and a name.
  const LAYER = {
    lid: (g, P) => { BP.box(g, P, -48, -48, 0, 96, 96, 7); BP.box(g, P, -35, -35, 7, 70, 70, 5); },
    core: (g, P) => {
      BP.box(g, P, -48, -48, 0, 96, 96, 4); BP.box(g, P, -27, -27, 4, 54, 54, 7);
      for (let i = 1; i < 6; i++) { const v = -27 + i * 9; BP.seg(g, P, [[v, -27, 11], [v, 27, 11]]); BP.seg(g, P, [[-27, v, 11], [27, v, 11]]); }
    },
    memory: (g, P) => {
      BP.box(g, P, -48, -48, 0, 96, 96, 4);
      [-42, 24].forEach((x) => [-42, -12, 18].forEach((y) => {
        BP.box(g, P, x, y, 4, 18, 24, 18);
        [8.5, 13, 17.5].forEach((z) => BP.seg(g, P, [[x, y + 24, z], [x + 18, y + 24, z], [x + 18, y, z]]));
      }));
    },
    board: (g, P) => {
      for (let i = 0; i < 9; i++) { const v = -44 + i * 11; [[v, 50], [50, v]].forEach((q) => { const p = P(q[0], q[1], -4); BP.n(g, "ellipse", { cx: p[0], cy: p[1], rx: 9, ry: 8, class: "bp-l bp-dim bp-left" }); }); }
      BP.box(g, P, -50, -50, 0, 100, 100, 7);
      for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { const p = P(-40 + i * 11.4, -40 + j * 11.4, 7); BP.n(g, "ellipse", { cx: p[0], cy: p[1], rx: 5, ry: 3, class: "bp-solid" }); }
    },
  };
  S.explode = (root, tl, t0, c) => {
    const s = start(root), cx = 352, sc = 2.9, half = 50 * 2 * .866 * sc, n = c.layers.length;
    const top = c.top || 600, gap = c.gap || 282, mid = top + (gap * (n - 1)) / 2, closed = [-46, -20, 6, 34];
    if (c.title) BP.words(root, tl, Object.assign({ x: 72, y: 226, size: 132, at: t0 }, c.title));
    const open = t0 + (c.open ?? .45), D = .85, ax = [];
    [-half, half].forEach((dx) => { const l = BP.n(s, "line", { x1: cx + dx, x2: cx + dx, y1: mid, y2: mid, class: "bp-l bp-dim", "stroke-dasharray": "14 11" }); ax.push(l); tl.fromTo(l, { attr: { y1: mid, y2: mid } }, { attr: { y1: top - 40, y2: top + gap * (n - 1) }, duration: D, ease: E.lift }, open); });
    BP.show(tl, ax, open, .1);
    for (let i = n - 1; i >= 0; i--) {
      const L = c.layers[i], g = BP.g(s), y = top + gap * i, from = mid + (closed[i] ?? (i - n / 2) * 24) - y;
      LAYER[L.part](g, BP.iso(cx, y, sc));
      tl.fromTo(g, { y: from }, { y: 0, duration: D, ease: E.lift }, open);
      if (c.fadeIn !== false) BP.show(tl, g, t0, .12);
      const at = open + D * .72 + i * (c.each ?? .16), hot = c.focus === i;
      const lead = BP.line(s, `M${cx + half + 6} ${y}H${cx + half + 84}`, hot ? "pen" : "dim", hot ? { style: "stroke-width:4" } : {});
      BP.draw(tl, lead, at, .16, { ease: "none" });
      BP.show(tl, BP.n(s, "circle", { cx: cx + half + 4, cy: y, r: 8, style: `fill:var(${hot ? "--bp-pencil" : "--bp-line"})` }), at, .05);
      BP.text(root, tl, "bp-label" + (hot ? " y" : ""), cx + half + 98, y - 50, L.name, at + .1, "font-size:62px");
      if (hot) tl.to(g.querySelectorAll("path"), { stroke: "#ffd23f", duration: .12, ease: "none" }, at);
      if (L.note) BP.text(root, tl, "bp-note", cx + half + 98, y + 14, L.note, at + .2, "white-space:nowrap");
    }
  };

  // 3. One big number, shown at its true scale: a square is shaded for every unit counted.
  S.count = (root, tl, t0, c) => {
    const s = start(root), n = c.count, cols = c.cols || 10, w = 936 / cols, rows = Math.ceil(n / cols), y0 = c.gridTop || 850, at = t0 + .35, dur = c.countDur || 1.5;
    const num = BP.el(root, "bp-num", `left:62px;top:240px;font-size:500px;color:var(--bp-pencil)`, "0"), hatch = [];
    BP.words(root, tl, { x: 74, y: 676, size: 132, at: t0 + .1, lines: c.label });
    const frame = BP.line(s, BP.rect(72, y0, 936, rows * w), "out");
    BP.draw(tl, frame, t0, .5);
    const grid = [];
    for (let i = 1; i < cols; i++) grid.push(BP.line(s, `M${72 + i * w} ${y0}V${y0 + rows * w}`, "dim"));
    for (let i = 1; i < rows; i++) grid.push(BP.line(s, `M72 ${y0 + i * w}H1008`, "dim"));
    BP.draw(tl, grid, t0 + .15, .3, { each: .012 });
    for (let i = 0; i < n; i++) {
      const x = 72 + (i % cols) * w, y = y0 + Math.floor(i / cols) * w, k = w / 6;
      let d = "";
      for (let j = 1; j < 12; j++) { const a = j * k, p = Math.max(0, a - w), q = Math.min(a, w); d += `M${x + p} ${y + a - p}L${x + q} ${y + a - q}`; }
      hatch.push(BP.n(s, "path", { d, class: "bp-l bp-det", style: "stroke-width:4" }));
    }
    tl.set(hatch, { visibility: "hidden" }, 0);
    BP.count(tl, num, n, at, dur, c.fmt, (i, t) => tl.set(hatch[i], { visibility: "visible" }, t));
    if (c.legend) {
      const y = y0 + rows * w + 44;
      BP.n(s, "path", { d: BP.rect(72, y, 40, 40) + "M72 " + (y + 20) + "l20 -20M72 " + (y + 40) + "l40 -40M" + 92 + " " + (y + 40) + "l20 -20", class: "bp-l bp-det" });
      BP.text(root, tl, "bp-note", 132, y + 1, c.legend, t0 + .5, "font-size:32px;white-space:nowrap");
    }
  };

  // 4. The pencil circles a spot and that spot opens into a large round detail: here, a switch that turns on.
  S.detail = (root, tl, t0, c) => {
    const s = start(root), a = { x: 262, y: 470, r: 170 }, spot = { x: 262, y: 470, r: 30 }, b = { x: 540, y: 1080, r: 376 };
    const chip = BP.chip(s, a.x, a.y, a.r, { pins: 9, kind: "det" });
    BP.draw(tl, chip.out, t0, .4); BP.draw(tl, chip.pins, t0 + .1, .1, { each: .006 }); BP.draw(tl, chip.det, t0 + .15, .25, { each: .008 });
    BP.words(root, tl, Object.assign({ x: 512, y: 318, size: 118, at: t0 }, c.title));
    BP.ring(s, tl, t0 + .5, { x: spot.x, y: spot.y, rx: 46, ry: 44, dur: .35 });
    const zoom = t0 + .85, k0 = spot.r / b.r;
    const ang = Math.atan2(b.y - spot.y, b.x - spot.x), L = Math.hypot(b.x - spot.x, b.y - spot.y), be = Math.acos((spot.r - b.r) / L);
    const tan = [1, -1].map((q) => { const t = ang + q * be, u = Math.cos(t), v = Math.sin(t); return BP.line(s, `M${spot.x + u * spot.r} ${spot.y + v * spot.r}L${b.x + u * b.r} ${b.y + v * b.r}`, "dim"); });
    BP.draw(tl, tan, zoom, .5, { ease: E.lift });
    const g = BP.g(s), id = "bp-clip-" + Math.round(t0 * 1000) + "-" + document.querySelectorAll("clipPath").length;
    BP.n(BP.n(s, "clipPath", { id }), "circle", { cx: b.x, cy: b.y, r: b.r });
    BP.n(g, "circle", { cx: b.x, cy: b.y, r: b.r, style: "fill:var(--bp-right)" });
    const q = BP.g(g, { "clip-path": `url(#${id})` }), by = b.y + 96;
    BP.n(q, "path", { d: BP.rect(100, by, 880, 400), class: "bp-l bp-out bp-left" });
    for (let i = 0; i < 26; i++) BP.n(q, "path", { d: `M${130 + i * 38} ${by + 190}l-120 120`, class: "bp-l bp-dim", style: "opacity:.45" });
    BP.n(q, "path", { d: `M100 ${by + 190}H980`, class: "bp-l bp-dim" });
    const well = (x) => BP.n(q, "path", { d: `M${x} ${by}h180v74a30 30 0 0 1 -30 30h-120a30 30 0 0 1 -30 -30z`, class: "bp-l bp-out bp-top" });
    well(b.x - 270); well(b.x + 90);
    const chan = BP.n(q, "path", { d: `M${b.x - 90} ${by + 22}H${b.x + 90}`, class: "bp-l", style: "stroke:var(--bp-pencil);stroke-width:30" });
    BP.n(q, "path", { d: BP.rect(b.x - 104, by - 26, 208, 22), class: "bp-l bp-det" });
    const gate = BP.n(q, "path", { d: BP.rect(b.x - 104, by - 150, 208, 120), class: "bp-l bp-out bp-top" });
    BP.n(q, "path", { d: `M${b.x} ${by - 150}V${b.y - b.r - 10}`, class: "bp-l bp-out" });
    [-180, 180].forEach((d) => BP.n(q, "path", { d: `M${b.x + d} ${by}V${by - 140}H${b.x + d * 3}`, class: "bp-l bp-out" }));
    tl.fromTo(g, { x: spot.x - b.x * k0, y: spot.y - b.y * k0, scale: k0, svgOrigin: "0 0" }, { x: 0, y: 0, scale: 1, duration: .55, ease: E.lift }, zoom);
    tl.set(g, { visibility: "hidden" }, 0).set(g, { visibility: "visible" }, zoom);
    const rim = BP.line(s, BP.circle(b.x, b.y, b.r), "out");
    BP.draw(tl, rim, zoom + .42, .4);
    const lab = (t, x, y, at) => BP.text(root, tl, "bp-label", x, y, t, at, "font-size:50px;width:200px;text-align:center");
    const [gt, i, o] = c.parts || ["Gate", "In", "Out"];
    lab(gt, b.x - 100, by - 116, zoom + .6); lab(i, b.x - 280, by - 205, zoom + .7); lab(o, b.x + 80, by - 205, zoom + .8);
    // off, then on: the gate takes charge, the channel fills, charges cross
    const on = t0 + (c.on ?? 2.1), end = t0 + (c.dur ?? 3.6);
    tl.fromTo(chan, { opacity: 0 }, { opacity: 1, duration: .12, ease: "none" }, on);
    tl.to(gate, { stroke: "#ffd23f", duration: .12, ease: "none" }, on);
    const m = 7;
    for (let j = 0; j < m; j++) {
      const p = BP.n(q, "circle", { cy: by + 22, cx: b.x - 200, r: 11, style: "fill:var(--bp-right)" });
      tl.set(p, { visibility: "hidden" }, 0);
      for (let t = on + .1 + j * .1; t < end; t += m * .1) tl.fromTo(p, { attr: { cx: b.x - 90 } }, { attr: { cx: b.x + 90 }, duration: .5, ease: "none", immediateRender: false }, t).set(p, { visibility: "visible" }, t).set(p, { visibility: "hidden" }, t + .5);
    }
    const [pre, off, yes] = c.state || ["Switch is", "off", "on"], row = BP.el(root, "bp-title", "left:72px;top:1494px;width:936px;text-align:center;font-size:130px"), base = BP.el(row, "bp-w", "", pre + "&nbsp;"), A = BP.el(row, "bp-w", "", off), B = BP.el(row, "bp-w y", "", yes);
    BP.wipe(tl, base, zoom + .55, .25); BP.wipe(tl, A, zoom + .8, .1);
    tl.set(B, { display: "none" }, 0).set(A, { display: "none" }, on).set(B, { display: "inline-block" }, on);
  };

  // 5. A process as a wired route. One yellow dot travels it and each stop lights as it arrives.
  const ICON = {
    chat: (g) => { BP.line(g, "M-52 -40h104v66h-60l-26 24v-24h-18z", "det"); BP.line(g, "M-32 -18h64M-32 6h40", "dim"); },
    pieces: (g) => [-1, 0, 1].forEach((i) => BP.line(g, BP.rect(i * 40 - 15, -34 + (i === 0 ? 10 : 0), 30, 58), "det")),
    layers: (g) => [18, 0, -18].forEach((y) => BP.n(g, "path", { d: `M-54 ${y}L0 ${y - 28}L54 ${y}L0 ${y + 28}z`, class: "bp-l bp-det bp-right" })),
    pick: (g) => { [-1, 0, 1].forEach((i) => BP.line(g, BP.rect(i * 42 - 17, -17, 34, 34), "det")); BP.line(g, "M25 26v24M25 26l-9 12M25 26l9 12", "det"); BP.n(g, "path", { d: BP.rect(25, -17, 34, 34), class: "bp-solid" }); },
    gear: (g) => { BP.line(g, BP.circle(0, 0, 22), "det"); BP.line(g, BP.circle(0, 0, 42), "det"); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; BP.line(g, `M${Math.cos(a) * 42} ${Math.sin(a) * 42}L${Math.cos(a) * 56} ${Math.sin(a) * 56}`, "out"); } },
  };
  S.route = (root, tl, t0, c) => {
    const s = start(root), W = 640, H = 178, y0 = c.top || 470, step = c.step || 272, X = [72, 368], n = c.stops.length;
    if (c.title) BP.words(root, tl, Object.assign({ x: 72, y: 226, size: 140, at: t0 }, c.title));
    const seg = [], P = c.stops.map((_, i) => ({ x: X[i % 2], y: y0 + step * i }));
    const wire = BP.g(s), boxes = BP.g(s);
    P.forEach((p, i) => {
      const g = BP.g(boxes), fill = BP.n(g, "path", { d: BP.rect(p.x, p.y, W, H), class: "bp-left" });
      BP.show(tl, fill, t0 + .1 + i * .1, .15);
      BP.draw(tl, BP.line(g, BP.rect(p.x, p.y, W, H), "out"), t0 + .1 + i * .1, .4);
      const ic = BP.g(g, { transform: `translate(${p.x + 96} ${p.y + H / 2})` });
      ICON[c.stops[i].icon](ic);
      ic.querySelectorAll("[stroke-dashoffset]").forEach((e) => BP.draw(tl, e, t0 + .3 + i * .1, .3));
      BP.show(tl, [...ic.children].filter((e) => !e.hasAttribute("stroke-dashoffset")), t0 + .4 + i * .1, .1);
      BP.text(root, tl, "bp-label", p.x + 184, p.y + H / 2 - (c.stops[i].note ? 54 : 30), c.stops[i].name, t0 + .3 + i * .1, "font-size:66px");
      if (c.stops[i].note) BP.text(root, tl, "bp-note", p.x + 184, p.y + H / 2 + 16, c.stops[i].note, t0 + .4 + i * .1, "white-space:nowrap");
      if (i < n - 1) {
        const q = P[i + 1], right = i % 2 === 0, ex = right ? p.x + W : p.x, tx = right ? q.x + W - 90 : q.x + 90;
        seg.push([[ex, p.y + H / 2], [tx, p.y + H / 2], [tx, q.y]]);
      }
    });
    const path = (pts) => pts.map((p, i) => (i ? "L" : "M") + p.join(" ")).join("");
    seg.forEach((q, i) => BP.draw(tl, BP.line(wire, path(q), "out"), t0 + .45 + i * .1, .3));
    const last = P[n - 1], first = P[0], lx = 34;
    const back = c.loop && [[last.x, last.y + H * .72], [lx, last.y + H * .72], [lx, first.y + H / 2], [first.x, first.y + H / 2]];
    if (back) {
      BP.draw(tl, BP.line(wire, path(back), "det"), t0 + .8, .5);
    }
    // the dot
    const dot = BP.n(s, "circle", { r: 19, cx: 0, cy: 0, style: "fill:var(--bp-pencil)" });
    tl.set(dot, { visibility: "hidden" }, 0);
    const go = (pts, at, dur) => {
      const len = pts.slice(1).map((p, i) => Math.abs(p[0] - pts[i][0]) + Math.abs(p[1] - pts[i][1])), sum = len.reduce((a, b) => a + b, 0);
      let t = at;
      tl.set(dot, { visibility: "visible" }, at);
      pts.slice(1).forEach((p, i) => { const d = (dur * len[i]) / sum; tl.fromTo(dot, { attr: { cx: pts[i][0], cy: pts[i][1] } }, { attr: { cx: p[0], cy: p[1] }, duration: d, ease: "none", immediateRender: false }, t); t += d; });
      tl.set(dot, { visibility: "hidden" }, at + dur);
    };
    const hop = c.hop || .28, stay = c.stay || .3, lit = (i, a, b) => { const g = boxes.children[i], f = g.children[0], o = g.children[1]; tl.set(f, { fill: "#ffd23f", fillOpacity: .24 }, a).set(o, { stroke: "#ffd23f" }, a); if (b) tl.set(f, { fill: "#123b8a", fillOpacity: 1 }, b).set(o, { stroke: "#eef4ff" }, b); };
    let t = t0 + (c.run ?? 1.25);
    c.stops.forEach((_, i) => { lit(i, t, i < n - 1 || back ? t + stay : 0); t += stay; if (i < n - 1) { go(seg[i], t, hop); t += hop; } });
    if (back) { go(back, t, .6); lit(0, t + .6); }
  };

  // 6. Two stacks built to the same scale, slab by slab, then measured. The pencil marks the difference.
  S.compare = (root, tl, t0, c) => {
    const s = start(root), base = 1420, sc = 2.55, h = c.slab || 70, xs = [286, 780];
    if (c.title) BP.words(root, tl, Object.assign({ x: 72, y: 226, size: 140, at: t0 }, c.title));
    BP.draw(tl, BP.line(s, `M-40 ${base + 74}H1120`, "con"), t0, .4, { ease: E.shoot });
    [c.a, c.b].forEach((T, j) => {
      const n = Math.round(T.value / c.per), x = xs[j], hw = 50 * 2 * .866 * sc, hd = 50 * sc, at = t0 + .25 + j * .35;
      for (let i = 0; i < n; i++) {
        const g = BP.g(s), y = base - i * h, P = BP.iso(x, y, sc);
        BP.box(g, P, -50, -50, 0, 100, 100, (h - 16) / sc);
        const t = at + i * (c.each || .07);
        tl.fromTo(g, { y: -170 }, { y: 0, duration: .22, ease: "power3.in" }, t);
        tl.set(g, { visibility: "hidden" }, 0).set(g, { visibility: "visible" }, t);
      }
      const done = at + n * (c.each || .07) + .2, topY = base - n * h + 16, dx = j ? x + hw + 26 : x - hw - 26;
      BP.dim(root, s, tl, done, { x1: dx, y1: base, x2: dx, y2: topY, text: "", gap: 0 });
      const v = BP.text(root, tl, "bp-label", x - 250, topY - hd - 134, `${T.value}<span style="font-size:58px"> ${c.unit}</span>`, done + .1, `width:500px;text-align:center;font-size:${j ? 132 : 104}px`);
      BP.text(root, tl, "bp-label", x - 250, base + hd + 24, T.name, at, "width:500px;text-align:center;font-size:62px");
      if (j && c.mark) {
        BP.ring(s, tl, done + .45, { x, y: topY - hd - 78, rx: 205, ry: 88, rot: -3 });
        BP.text(root, tl, "bp-hand", 92, topY - hd - 44, c.mark, done + .9, "transform:rotate(-5deg)");
        BP.draw(tl, BP.line(s, `M${x - 370} ${topY - hd + 58}q50 62 160 22m-32 -26l32 26l-24 34`, "pen", { style: "stroke-width:6" }), done + 1.15, .25);
      }
    });
  };

  // 7. The title block in the corner of the sheet is filled in: that is the sign-off.
  S.titleBlock = (root, tl, t0, c) => {
    const s = start(root), x = 72, w = 936, y = c.top || 800, rows = [0, 300, 470, 640];
    // the next drawing, still dashed because it is not drawn yet
    const id = "bp-m" + document.querySelectorAll("mask").length, m = BP.n(s, "mask", { id, maskUnits: "userSpaceOnUse", x: 0, y: 0, width: 1080, height: 1920 });
    const shape = c.next || "M246 270h540a30 30 0 0 1 30 30v270a30 30 0 0 1 -30 30h-540a30 30 0 0 1 -30 -30v-270a30 30 0 0 1 30 -30zM816 370h44v130h-44M366 270v330M516 270v330M666 270v330";
    BP.n(s, "path", { d: shape, class: "bp-l bp-det", style: "stroke-width:4.5", "stroke-dasharray": "22 15", mask: `url(#${id})` });
    const rev = BP.n(m, "rect", { x: 60, y: 200, width: 0, height: 540, fill: "#fff" });
    tl.fromTo(rev, { attr: { width: 0 } }, { attr: { width: 960 }, duration: .8, ease: "none" }, t0 + .1);
    BP.show(tl, BP.n(s, "path", { d: BP.rect(x, y, w, rows[3]), class: "bp-left" }), t0 + .4, .2);
    BP.draw(tl, BP.line(s, BP.rect(x, y, w, rows[3]), "out"), t0, .6);
    BP.draw(tl, [BP.line(s, `M${x} ${y + rows[1]}H${x + w}`, "det"), BP.line(s, `M${x} ${y + rows[2]}H${x + w}`, "det"), BP.line(s, `M${x + 560} ${y + rows[1]}V${y + rows[2]}`, "det")], t0 + .35, .3, { each: .08 });
    const cell = (label, val, cx, cy, at, size = 78) => { BP.text(root, tl, "bp-note", cx + 28, cy + 22, label, at, "white-space:nowrap"); return BP.text(root, tl, "bp-label", cx + 26, cy + 66, val, at + .12, `font-size:${size}px`); };
    BP.text(root, tl, "bp-note", x + 28, y + 24, c.nextLabel || "Next drawing", t0 + .45, "font-size:32px");
    BP.words(root, tl, { x: x + 24, y: y + 78, size: 210, at: t0 + .55, lines: [c.title] });
    cell("Drawn by", c.by, x, y + rows[1], t0 + .8); cell("Sheet", c.sheet, x + 560, y + rows[1], t0 + .9);
    BP.text(root, tl, "bp-hand", x + 34, y + rows[2] + 42, c.cta, t0 + 1.15, "font-size:88px");
    const u = c.underline || 560;
    BP.draw(tl, BP.line(s, `M${x + 34} ${y + rows[2] + 142}q${u / 2} -22 ${u} -4`, "pen", { style: "stroke-width:7" }), t0 + 1.5, .3);
  };
})();
