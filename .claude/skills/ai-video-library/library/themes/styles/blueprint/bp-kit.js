/* Blueprint kit. Needs gsap. Everything is placed on a paused timeline, so any frame can be seeked.
   BP.sheet(el)                 grid, uneven ink and grain
   BP.line(g, d, kind)          a path that can draw itself: out | det | dim | con | pen
   BP.draw(tl, els, at, dur)    draw one or more lines
   BP.words(root, tl, cfg)      lettering that is plotted left to right, word by word
   BP.iso(ox, oy, s) + BP.box   solid parts in isometric view
   BP.dim / BP.ring             a measured dimension / a pencil circle
   Coordinates are stage pixels, 1080 x 1920. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const BP = (window.BP = { scene: {}, E: { pen: "power2.inOut", shoot: "power3.out", lift: "expo.inOut", land: "power4.out", cam: "expo.inOut" } });

  BP.el = (parent, cls, css, html) => {
    const d = document.createElement("div");
    if (cls) d.className = cls;
    if (css) d.style.cssText = css;
    if (html !== undefined) d.innerHTML = html;
    parent.appendChild(d);
    return d;
  };
  BP.n = (parent, tag, attrs) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    parent.appendChild(e);
    return e;
  };
  BP.svg = (parent) => BP.n(parent, "svg", { class: "bp-svg", viewBox: "0 0 1080 1920" });
  BP.g = (parent, attrs) => BP.n(parent, "g", attrs);

  // seeded noise, so every render of a frame is identical
  let grainUrl;
  BP.sheet = (el) => {
    el.classList.add("bp-sheet");
    if (!grainUrl) {
      const c = document.createElement("canvas"), x = c.getContext("2d");
      c.width = c.height = 220;
      const im = x.createImageData(220, 220);
      let s = 7;
      for (let i = 0; i < im.data.length; i += 4) {
        s = (s * 16807) % 2147483647;
        const v = 70 + (s % 116);
        im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 150;
      }
      x.putImageData(im, 0, 0);
      grainUrl = c.toDataURL();
    }
    BP.el(el, "bp-ink");
    BP.el(el, "bp-grain", `background:url(${grainUrl})`);
    return el;
  };

  // ---- lines -------------------------------------------------------------------------------------
  BP.line = (g, d, kind = "out", attrs) => BP.n(g, "path", Object.assign({ d, class: "bp-l bp-" + kind, pathLength: 1, "stroke-dasharray": "1 2", "stroke-dashoffset": 1 }, attrs));
  BP.draw = (tl, els, at, dur = .5, o = {}) => {
    els = [].concat(els);
    const each = o.each || 0;
    els.forEach((e, i) => {
      const t = at + i * each;
      tl.fromTo(e, { attr: { "stroke-dashoffset": 1 } }, { attr: { "stroke-dashoffset": 0 }, duration: dur, ease: o.ease || BP.E.pen, immediateRender: false }, t);
    });
    return at + (els.length - 1) * each + dur;
  };
  BP.show = (tl, els, at, dur = .18, to = 1) => els.length !== 0 && tl.fromTo(els, { opacity: 0 }, { opacity: to, duration: dur, ease: "none" }, at);

  const R = (x, y, w, h) => `M${x} ${y}h${w}v${h}h${-w}z`;
  BP.rect = R;
  BP.round = (x, y, w, h, r) => `M${x + r} ${y}h${w - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${h - 2 * r}a${r} ${r} 0 0 1 ${-r} ${r}h${2 * r - w}a${r} ${r} 0 0 1 ${-r} ${-r}v${2 * r - h}a${r} ${r} 0 0 1 ${r} ${-r}z`;
  BP.circle = (x, y, r) => `M${x} ${y - r}a${r} ${r} 0 1 1 0 ${2 * r}a${r} ${r} 0 1 1 0 ${-2 * r}`;

  // measured dimension between two points, with arrowheads and a gap for the value
  BP.dim = (root, g, tl, at, { x1, y1, x2, y2, text, gap = 150, size = 54, color }) => {
    const L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L, mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
    const a = BP.line(g, `M${mx - ux * gap / 2} ${my - uy * gap / 2}L${x1} ${y1}`, "dim"), b = BP.line(g, `M${mx + ux * gap / 2} ${my + uy * gap / 2}L${x2} ${y2}`, "dim");
    BP.draw(tl, [a, b], at, .4, { ease: BP.E.shoot });
    const head = (x, y, s) => BP.n(g, "path", { class: "bp-solid", d: `M${x} ${y}L${x + s * (ux * 26) - uy * 8} ${y + s * (uy * 26) + ux * 8}L${x + s * (ux * 26) + uy * 8} ${y + s * (uy * 26) - ux * 8}z` });
    const t1 = BP.line(g, `M${x1 - uy * 26} ${y1 + ux * 26}L${x1 + uy * 26} ${y1 - ux * 26}`, "dim"), t2 = BP.line(g, `M${x2 - uy * 26} ${y2 + ux * 26}L${x2 + uy * 26} ${y2 - ux * 26}`, "dim");
    BP.draw(tl, [t1, t2], at + .22, .15);
    BP.show(tl, [head(x1, y1, 1), head(x2, y2, -1)], at + .3, .08);
    const v = BP.el(root, "bp-label", `left:${mx - 300}px;top:${my - size * .5}px;width:600px;text-align:center;font-size:${size}px;${color ? "color:" + color : ""}`, text);
    BP.wipe(tl, v, at + .24, .26);
    return v;
  };

  // pencil circle: two loose turns, drawn by hand
  BP.ring = (g, tl, at, { x, y, rx, ry, dur = .55, turns = 1.12, rot = -8 }) => {
    let d = "";
    const n = 60;
    for (let i = 0; i <= n; i++) {
      const u = i / n, a = -2.2 + u * turns * Math.PI * 2, k = 1 + .05 * Math.sin(a * 2.3 + 1) + .07 * (u - .5);
      const px = Math.cos(a) * rx * k, py = Math.sin(a) * ry * k, c = Math.cos(rot * Math.PI / 180), s = Math.sin(rot * Math.PI / 180);
      d += (i ? "L" : "M") + (x + px * c - py * s).toFixed(1) + " " + (y + px * s + py * c).toFixed(1);
    }
    const e = BP.line(g, d, "pen");
    BP.draw(tl, e, at, dur, { ease: "power1.inOut" });
    return e;
  };

  // ---- lettering ---------------------------------------------------------------------------------
  BP.wipe = (tl, el, at, dur = .24) => tl.fromTo(el, { clipPath: "inset(-20% 100% -20% -2%)" }, { clipPath: "inset(-20% -4% -20% -2%)", duration: dur, ease: "none" }, at);
  // cfg: { lines:[[ "word" | {t,at,y} ]], x, y, size, at, gap (seconds between words), cls }
  BP.words = (root, tl, c) => {
    const box = BP.el(root, "bp-title " + (c.cls || ""), `left:${c.x ?? 72}px;top:${c.y}px;font-size:${c.size || 160}px;${c.align ? "text-align:" + c.align + ";width:936px;" : ""}`);
    let t = c.at || 0;
    c.lines.forEach((ln) => {
      const row = document.createElement("span");
      row.className = "ln";
      box.appendChild(row);
      ln.forEach((w, i) => {
        w = typeof w === "string" ? { t: w } : w;
        const s = document.createElement("span");
        s.className = "bp-w" + (w.y ? " y" : "");
        s.textContent = w.t;
        if (i) row.appendChild(document.createTextNode(" "));
        row.appendChild(s);
        const at = w.at ?? t, d = Math.max(.12, w.t.length * .026);
        if (!w.now) BP.wipe(tl, s, at, d);            // now: already on the sheet in the first frame
        t = at + (c.gap ?? d);
      });
    });
    return box;
  };
  BP.text = (root, tl, cls, x, y, html, at, css = "") => { const e = BP.el(root, cls, `left:${x}px;top:${y}px;${css}`, html); if (at !== undefined) BP.wipe(tl, e, at, .3); return e; };

  // counts by setting the text at fixed times, so it is right in both directions
  BP.count = (tl, el, n, at, dur, fmt = (v) => v, each) => {
    tl.set(el, { textContent: fmt(0) }, 0);
    for (let i = 1; i <= n; i++) {
      const t = at + dur * (1 - Math.sqrt(1 - i / n));
      tl.set(el, { textContent: fmt(i) }, t);
      if (each) each(i - 1, t);
    }
  };

  // ---- isometric solids --------------------------------------------------------------------------
  BP.iso = (ox, oy, s) => (x, y, z) => [ox + (x - y) * .866 * s, oy + (x + y) * .5 * s - z * s];
  const poly = (P, pts) => pts.map((p, i) => (i ? "L" : "M") + P(...p).map((v) => v.toFixed(1)).join(" ")).join("") + "z";
  BP.box = (g, P, x, y, z, w, d, h, kind = "det") => {
    const X = x + w, Y = y + d, Z = z + h, a = { class: "", "stroke-dasharray": "none", "stroke-dashoffset": 0 };
    const face = (pts, c) => BP.line(g, poly(P, pts), kind, Object.assign({}, a, { class: `bp-l bp-${kind} bp-${c}` }));
    return [face([[x, Y, z], [X, Y, z], [X, Y, Z], [x, Y, Z]], "left"), face([[X, y, z], [X, Y, z], [X, Y, Z], [X, y, Z]], "right"), face([[x, y, Z], [X, y, Z], [X, Y, Z], [x, Y, Z]], "top")];
  };
  BP.seg = (g, P, pts, kind = "dim") => BP.n(g, "path", { class: "bp-l bp-" + kind, d: pts.map((p, i) => (i ? "L" : "M") + P(...p).map((v) => v.toFixed(1)).join(" ")).join("") });

  // ---- sample drawings ---------------------------------------------------------------------------
  // a chip from above. Returns groups of lines so a scene can draw them in order.
  BP.chip = (g, cx, cy, s, { pins = 13, kind = "out" } = {}) => {
    const o = { out: [], det: [], pins: [], mid: [] }, c = s * .13, k = s / 330;
    for (let side = 0; side < 4; side++) for (let i = 0; i < pins; i++) {
      const p = -s * .82 + (i * s * 1.64) / (pins - 1), a = s + 7 * k, b = s + 44 * k;
      const q = [[p, -a, p, -b], [a, p, b, p], [-p, a, -p, b], [-a, -p, -b, -p]][side];
      o.pins.push(BP.line(g, `M${cx + q[0]} ${cy + q[1]}L${cx + q[2]} ${cy + q[3]}`, "det", { style: `stroke-width:${Math.max(3, 9 * k)}` }));
    }
    o.out.push(BP.line(g, `M${cx - s + c} ${cy - s}H${cx + s}V${cy + s}H${cx - s}V${cy - s + c}z`, kind));
    o.det.push(BP.line(g, BP.round(cx - s * .72, cy - s * .72, s * 1.44, s * 1.44, s * .1), "det"));
    o.det.push(BP.line(g, R(cx - s * .44, cy - s * .44, s * .88, s * .88), kind));
    for (let i = 1; i < 6; i++) { const v = -s * .44 + (i * s * .88) / 6; o.det.push(BP.line(g, `M${cx + v} ${cy - s * .44}V${cy + s * .44}`, "dim"), BP.line(g, `M${cx - s * .44} ${cy + v}H${cx + s * .44}`, "dim")); }
    [-1, 1].forEach((d) => [-.36, 0, .36].forEach((v) => o.det.push(BP.line(g, R(cx + d * s * .585 - s * .065, cy + v * s - s * .13, s * .13, s * .26), "dim"))));
    o.det.push(BP.line(g, BP.circle(cx - s * .84, cy + s * .84, s * .055), "dim"));
    return o;
  };
})();
