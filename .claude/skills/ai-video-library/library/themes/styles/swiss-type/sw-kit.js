/* Swiss Type kit. Needs gsap. Everything is placed on a paused timeline, so any frame can be seeked.
   SW.fit(el, px)      sizes a line of type to an exact width (again once the font has loaded)
   SW.slices(...)      type cut along the 4-column grid; the columns slide in from above and below
   SW.rise(...)        type rises out of a hidden edge
   SW.scene.<name>(root, tl, t0, cfg)
   Coordinates are stage pixels, 1080 x 1920. Grid: 4 columns of 270, margins of 72. */
(function () {
  const SW = (window.SW = { scene: {}, E: { in: "expo.out", move: "expo.inOut", drop: "power3.in" } });
  const S = SW.scene, E = SW.E;

  SW.el = (parent, cls, css, html) => {
    const d = document.createElement("div");
    if (cls) d.className = cls;
    if (css) d.style.cssText = css;
    if (html !== undefined) d.innerHTML = html;
    parent.appendChild(d);
    return d;
  };
  const fits = [], TRACK = .058 * 400; // the last letter also carries the tight tracking, so add it back

  const refit = () => fits.forEach(([el, w]) => { el.style.fontSize = "400px"; el.style.fontSize = (400 * w) / (el.offsetWidth + TRACK) + "px"; });
  SW.fit = (el, w) => { fits.push([el, w]); el.style.fontSize = "400px"; el.style.fontSize = (400 * w) / (el.offsetWidth + TRACK) + "px"; return el; };
  if (document.fonts) document.fonts.load('800 100px "InterTightV"').then(refit), document.fonts.ready.then(refit);

  const ground = (root, g) => root.classList.add("sw-scene", "g-" + g);
  const show = (tl, el, at, off) => { tl.set(el, { visibility: at <= 0 ? "visible" : "hidden" }, 0); if (at > 0) tl.set(el, { visibility: "visible" }, at); if (off !== undefined) tl.set(el, { visibility: "hidden" }, off); };
  SW.show = show;

  // build(box) draws the content; it is repeated once per column and swapped for one whole copy when it lands
  SW.slices = (tl, root, { y, h, at, dur = .55, each = .05, from = 1, cols = 4 }, build) => {
    const wrap = SW.el(root, "sw-abs", `left:0;top:${y}px;width:1080px;height:${h}px`), w = 1080 / cols, strips = [];
    for (let i = 0; i < cols; i++) {
      const s = SW.el(wrap, "sw-mask", `left:${i * w}px;top:0;width:${w}px;height:${h}px`), inner = SW.el(s, "sw-abs", `left:${-i * w}px;top:0;width:1080px;height:${h}px`);
      build(inner);
      strips.push(s);
      tl.fromTo(inner, { y: (i % 2 ? 1 : -1) * h * from }, { y: 0, duration: dur, ease: E.in }, at + i * each);
    }
    const whole = SW.el(wrap, "sw-abs", `inset:0`), end = at + dur + (cols - 1) * each;
    build(whole);
    show(tl, whole, end); show(tl, strips, at, end);
    return whole;
  };

  SW.rise = (tl, root, { x, y, w = 1080 - x, h, at, dur = .5, dir = 1 }, cls, css, html) => {
    const m = SW.el(root, "sw-mask", `left:${x}px;top:${y}px;width:${w}px;height:${h}px`), t = SW.el(m, cls, "left:0;top:0;" + css, html);
    tl.fromTo(t, { y: dir * h * 1.08 }, { y: 0, duration: dur, ease: E.in }, at);
    return t;
  };
  SW.rule = (tl, root, x, y, w, at, dur = .5) => { const r = SW.el(root, "sw-rule", `left:${x}px;top:${y}px;width:${w}px`); tl.fromTo(r, { scaleX: 0 }, { scaleX: 1, duration: dur, ease: E.in }, at); return r; };

  // 1. Two words as large as the frame allows. Then the first one shrinks and leaves the space empty.
  S.slam = (root, tl, t0, c) => {
    ground(root, c.ground || "color");
    const a = SW.slices(tl, root, { y: 200, h: 800, at: t0, from: .5 }, (b) => SW.fit(SW.el(b, "sw-big", "left:50px;top:70px", c.top), 968));
    const hold = t0 + (c.shrink ?? 1.35);
    SW.slices(tl, root, { y: 1010, h: 560, at: t0 + (c.second ?? .42), from: 1 }, (b) => SW.fit(SW.el(b, "sw-big", "left:50px;top:60px", c.bottom), 968));
    tl.fromTo(a, { scale: 1, transformOrigin: "72px 70px" }, { scale: .2, duration: .6, ease: E.move, immediateRender: false }, hold);
    if (c.note) SW.rise(tl, root, { x: 396, y: 268, h: 200, at: hold + .3 }, "sw-small", "font-size:62px;line-height:1.14;letter-spacing:-.03em", c.note);
  };

  // 2. A sentence set in hairline type. Each word turns heavy as it is said; the last one stays heavy.
  S.weight = (root, tl, t0, c) => {
    ground(root, c.ground || "paper");
    const size = c.size || 330, lh = size * .94, y0 = c.top || 960 - (lh * c.words.length) / 2 - 40;
    c.words.forEach((w, i) => {
      const last = i === c.words.length - 1, at = t0 + (w.at ?? .12 + i * .38), e = SW.el(root, "sw-big", `left:58px;top:${y0 + i * lh}px;font-size:${size}px;line-height:1`, w.t || w);
      e.style.fontWeight = 100;
      tl.set(e, { fontVariationSettings: '"wght" 100' }, 0);
      tl.fromTo(e, { fontVariationSettings: '"wght" 100' }, { fontVariationSettings: '"wght" 900', duration: .2, ease: "power2.out", immediateRender: false }, at);
      if (last) tl.set(e, { color: "var(--sw-color)" }, at);
      else tl.to(e, { fontVariationSettings: '"wght" 100', duration: .4, ease: "power2.inOut" }, at + .34);
    });
  };

  // 3. The full stop drops in, then floods the frame. The next word is already standing on it.
  S.flood = (root, tl, t0, c) => {
    ground(root, c.ground || "paper");
    const size = c.size || 206, lh = size * .92, y0 = c.top || 640, n = c.lines.length, land = t0 + (c.land ?? .95), D = Math.round(size * .2);
    const lines = c.lines.map((t, i) => { const m = SW.el(root, "sw-abs", `left:0;top:${y0 + i * lh}px;width:1080px;height:${size * 1.2}px;clip-path:inset(0 0 0 0)`), e = SW.el(m, "sw-big", `left:62px;top:0;font-size:${size}px;line-height:1`, t); tl.fromTo(e, { y: size * 1.3 }, { y: 0, duration: .5, ease: E.in }, t0 + i * .14); return m; });
    // same line again, invisible, so the stop sits exactly after the last letter
    const ghost = SW.el(root, "sw-big", `left:62px;top:${y0 + (n - 1) * lh}px;font-size:${size}px;line-height:1;color:transparent`, c.lines[n - 1]);
    const dot = SW.el(ghost, "sw-dot", `width:${D}px;height:${D}px;margin-left:${size * .07}px`);
    tl.fromTo(dot, { y: -1500 }, { y: 0, duration: .32, ease: E.drop }, land - .32);
    tl.to(dot, { scale: 2700 / D, duration: .62, ease: "expo.in" }, land + .22);
    const f = land + .84;
    const next = SW.el(root, "sw-scene g-color");
    show(tl, next, f); tl.set(lines, { visibility: "hidden" }, f);
    if (c.next) SW.slices(tl, next, { y: 660, h: 620, at: f - .02, dur: .5 }, (b) => SW.fit(SW.el(b, "sw-big", "left:50px;top:60px", c.next), 968));
  };

  // 4. A long sentence loses its spare words one by one while the word count drops. What is left is set large.
  S.cut = (root, tl, t0, c) => {
    ground(root, c.ground || "ink");
    const words = c.text.split(" ").map((w) => ({ keep: w.startsWith("*"), t: w.replace("*", "") })), drop = words.map((w, i) => (w.keep ? -1 : i)).filter((i) => i >= 0);
    const num = SW.el(root, "sw-big", "left:52px;top:236px;font-size:640px;font-variant-numeric:tabular-nums", words.length);
    const unit = SW.el(root, "sw-small", "left:76px;top:772px;font-size:62px", c.unit || "words");
    const box = SW.el(root, "sw-abs", `left:72px;top:${c.textTop || 960}px;width:950px;display:flex;flex-wrap:wrap;column-gap:.25em;font-size:${c.size || 92}px;font-weight:600;letter-spacing:-.04em;line-height:1.16`);
    const at = t0 + (c.start ?? .7), gap = c.each ?? .1;
    tl.set(num, { textContent: words.length }, 0);
    words.forEach((w, i) => {
      const o = SW.el(box, "", "position:relative;overflow:hidden"), e = SW.el(o, "", "", w.t);
      const k = drop.indexOf(i);
      if (k < 0) { tl.set(e, { color: "var(--sw-color)" }, at + drop.length * gap); tl.to(e, { y: -140, duration: .16, ease: E.drop }, at + drop.length * gap + .4); return; }
      const bar = SW.el(o, "sw-abs", "left:0;top:54%;height:9px;width:100%;background:var(--sw-color);transform-origin:0 50%"), t = at + k * gap;
      tl.fromTo(bar, { scaleX: 0 }, { scaleX: 1, duration: .12, ease: "none" }, t);
      tl.to([e, bar], { y: 140, duration: .22, ease: E.drop }, t + .14);
      tl.set(num, { textContent: words.length - k - 1 }, t + .14);
    });
    const end = at + drop.length * gap + .56;
    tl.set(num, { color: "var(--sw-color)" }, end - .56);
    tl.set(box, { visibility: "hidden" }, end);
    c.result.forEach((r, i) => SW.rise(tl, root, { x: 56, y: (c.resultTop || 930) + i * 232, h: 300, at: end - .08 + i * .08 }, "sw-big", "font-size:258px;line-height:1.05", r));
  };

  // 5. A wall of one word is pushed off by a block of colour that carries the other word.
  S.versus = (root, tl, t0, c) => {
    ground(root, "ink");
    const rows = 6, at = t0 + (c.push ?? 1), low = 1450, high = c.stop || 560;
    const wall = SW.el(root, "sw-abs", "left:0;top:-40px;width:1080px;height:1600px");
    for (let i = 0; i < rows; i++) {
      const e = SW.fit(SW.el(wall, "sw-big", `left:50px;top:${i * 300}px;line-height:1`, c.a), 968);
      tl.fromTo(e, { x: i % 2 ? 150 : -150 }, { x: i % 2 ? -40 : 40, duration: at - t0 + .5, ease: "none" }, t0);
    }
    const b = SW.el(root, "sw-abs g-color", `left:0;top:0;width:1080px;height:1920px`);
    tl.fromTo(b, { y: low }, { y: high, duration: .7, ease: E.move }, at);
    const w = SW.fit(SW.el(b, "sw-big", "left:50px;top:70px;transform-origin:22px 0", c.b), 968);
    tl.fromTo(w, { scale: .34 }, { scale: 1, duration: .7, ease: E.move }, at);
    (c.notes || []).forEach((n, i) => { SW.rise(tl, b, { x: 72, y: 560 + i * 128, h: 124, at: at + .5 + i * .1 }, "sw-mid", "white-space:nowrap;line-height:1.1", n); });
  };

  // 6. Numbered points on ruled rows. Each number rolls up out of its own rule.
  //    A first item at -.1 is already moving on the cut.
  S.rows = (root, tl, t0, c) => {
    ground(root, c.ground || "paper");
    const n = c.items.length, H = c.rowH || (n > 3 ? 330 : 430), y0 = c.top || 250, size = H * .98;
    c.items.forEach((it, i) => {
      const y = y0 + i * H, at = t0 + (it.at ?? i * .55);
      SW.rule(tl, root, 72, y, 936, at - .1, .45);
      SW.rise(tl, root, { x: 58, y: y + 7, w: 330, h: H - 12, at: at + .05 }, "sw-big c", `font-size:${size}px;line-height:${H + 6}px`, i + 1);
      (it.t || it).split("|").forEach((l, j) => SW.rise(tl, root, { x: 392, y: y + 42 + j * 108, h: 146, at: at + .16 + j * .07 }, "sw-mid", "white-space:nowrap;line-height:1.08;font-size:112px", l));
    });
  };

  // 7. Sign-off. The word turns on its side to fill the height; the plus becomes a tick.
  S.follow = (root, tl, t0, c) => {
    ground(root, c.ground || "color");
    const hold = SW.el(root, "sw-abs", "left:46px;top:1640px;width:0;height:0"), w = SW.fit(SW.el(hold, "sw-big", "left:0;top:0;line-height:1;transform-origin:0 0", c.word || "Follow"), 1400);
    tl.fromTo(w, { rotation: 0, y: -760, scale: .68 }, { rotation: -90, y: 0, scale: 1, duration: .7, ease: E.move }, t0 + .45);
    tl.fromTo(hold, { x: -1100 }, { x: 0, duration: .45, ease: E.in }, t0);
    const p = SW.el(root, "sw-abs", "left:640px;top:250px;width:368px;height:368px;border-radius:50%;background:var(--sw-ink)"), at = t0 + .85, svg = (d) => { p.insertAdjacentHTML("beforeend", `<svg class="sw-abs" style="inset:0" viewBox="0 0 368 368" fill="none" stroke="var(--sw-color)" stroke-width="42"><path d="${d}"/></svg>`); return p.lastElementChild; };
    const plus = svg("M184 84V284M84 184H284"), tick = svg("M92 192L158 258L280 122");
    tl.fromTo(p, { scale: 0 }, { scale: 1, duration: .45, ease: E.in }, at);
    tl.fromTo(plus, { rotation: -90 }, { rotation: 0, duration: .5, ease: E.in }, at);
    const press = t0 + (c.press ?? 1.9);
    tl.to(p, { scale: .86, duration: .08, ease: "power2.out" }, press - .08).to(p, { scale: 1, duration: .3, ease: E.in }, press);
    tl.set(tick, { visibility: "hidden" }, 0).set(plus, { visibility: "hidden" }, press).set(tick, { visibility: "visible" }, press);
    SW.rise(tl, root, { x: 640, y: 1260, h: 90, at: at + .1 }, "sw-small", "font-size:64px;font-weight:700;white-space:nowrap", c.by);
    (c.note || []).forEach((l, i) => SW.rise(tl, root, { x: 640, y: 1360 + i * 76, h: 76, at: at + .18 + i * .06 }, "sw-small", "font-size:60px;white-space:nowrap", l));
  };
})();
