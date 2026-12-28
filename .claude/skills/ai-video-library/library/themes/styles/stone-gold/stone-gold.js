/* Stone & Gold player. The 3D shots are finished frames (assets/frames/<name>.js, 30 per second, lens bloom and vignette already in them).
   Everything is worked out from the time alone, so it seeks and renders cleanly.

   SG.run(stageElement, timeline, CONFIG)
   CONFIG.shots, in order:
     { t: 0, seq: "chair", from: 0, to: 93 }        a 3D shot from second t. The last frame holds if the shot is longer. slow: 1.2 stretches it
     { t: 3, photo: "url", z: [1.04, 1.12] }        a speaker still that slowly pushes in (use the real clip in a real video)
     cut: "hard" | "zoom" | "back" | "whip" | "up" | "leak" | "flash"     how this shot comes in
     dim: 1.2                                       darken the middle of the picture from this second of the shot, for a big word
   CONFIG.words: { at, out, top, size, rows: [ [["they said", "g", 0.1]], [["NEVER", "cy", 0.4]] ] }
     styles: g small line, i bold italic, c huge caps, s script, k serif caps. Add y for gold. The number is the second the word is spoken
   CONFIG.grain (0.08) */
(() => {
  const HERE = new URL(".", document.currentScript.src).href, FPS = 30, GRAIN = "assets/grain.webp";
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), expo = (u) => (u >= 1 ? 1 : 1 - 2 ** (-10 * u)), cube = (u) => u * u * u;
  const el = (tag, cls, to) => { const e = document.createElement(tag); if (cls) e.className = cls; if (to) to.appendChild(e); return e; };
  const split = (s, t) => [...t].map((c) => { const e = el("span", "sg-ch", s); e.textContent = c; return e; });

  function run(stage, tl, C) {
    const room = el("div", "sg-room", stage), store = el("div", "sg-frames", stage), F = {}, SH = C.shots.map((s, i) => ({ ...s, end: C.shots[i + 1] ? C.shots[i + 1].t : C.duration, i }));
    const cv = el("canvas", "", room), g = cv.getContext("2d"); cv.width = 1080; cv.height = 1920;
    for (const n of new Set(SH.filter((s) => s.seq).map((s) => s.seq))) {
      const d = (window.SG_FRAMES || {})[n]; if (!d) { console.warn("[stone-gold] load assets/frames/" + n + ".js first"); continue; }
      const used = new Set(); SH.filter((s) => s.seq === n).forEach((s) => { for (let k = s.from || 0; k <= Math.min(s.to ?? d.length - 1, d.length - 1); k++) used.add(k); });
      F[n] = d.map((b, k) => { if (!used.has(k)) return null; const m = el("img", "", store); m.onload = () => { if (want === m) { shown = null; paint(m); } }; m.src = "data:image/avif;base64," + b; return m; });
    }
    let want = null, shown = null;
    const paint = (m) => { want = m; if (m && m !== shown && m.complete && m.naturalWidth) { g.imageSmoothingQuality = "high"; g.drawImage(m, 0, 0, 1080, 1920); shown = m; } };
    SH.forEach((s) => { if (s.photo) { s.e = el("div", "sg-photo", room); s.e.style.backgroundImage = `url("${s.photo.includes("/") ? s.photo : HERE + "assets/" + s.photo + ".webp"}")`; } });
    const fall = el("div", "sg-fall", room), dim = el("div", "sg-dim", stage);

    const draw = (t) => {
      const s = SH.filter((x) => x.t <= t + 1e-6).pop() || SH[0], d = t - s.t;
      SH.forEach((x) => { if (x.e) x.e.style.visibility = x === s ? "visible" : "hidden"; });
      cv.style.visibility = s.seq ? "visible" : "hidden"; fall.style.visibility = s.e ? "visible" : "hidden";
      if (s.seq && F[s.seq]) { const a = s.from || 0, b = Math.min(s.to ?? 1e9, F[s.seq].length - 1); paint(F[s.seq][clamp(a + Math.floor(d * FPS / (s.slow || 1) + 1e-4), a, b)]); }
      if (s.e) { const [a, b] = s.z || [1.04, 1.12]; s.e.style.transform = `scale(${(a + (b - a) * clamp(d / Math.max(.1, s.end - s.t))).toFixed(5)})`; }
      dim.style.opacity = s.dim === undefined ? 0 : clamp((d - s.dim) / .3);
      // camera through the cut: the old picture speeds up into it, the new one lands
      let S = 1, X = 0, Y = 0, B = 0, lk = 0, fl = 0;
      const nx = SH[s.i + 1], k = nx && t > nx.t - .18 ? ["out", nx.cut, cube((t - nx.t + .18) / .18)] : d < .46 && s.i ? ["in", s.cut, 1 - expo(d / .46)] : null;
      if (k) {
        const [side, c, u] = k, out = side === "out";
        if (c === "zoom") { S = out ? 1 + .9 * u : 1 - .3 * u; if (!out) S = Math.max(S, 1) + .3 * u; B = 16 * u; }
        if (c === "back") { S = out ? 1 : 1 + .6 * u; B = 12 * u; }
        if (c === "whip") { X = (out ? -1 : 1) * 1080 * .9 * u; B = 22 * u; }
        if (c === "up") { Y = (out ? -1 : 1) * 1920 * .8 * u; B = 22 * u; }
        if ((c === "leak" || c === "flash") && !out) S = 1 + .1 * u;
        if (c === "leak") lk = out ? .55 * u : .9 * (1 - clamp(d / .5)) ** 1.6;
        if (c === "flash" && !out) fl = (1 - clamp(d / .28)) ** 2;
      }
      room.style.transform = `translate(${X.toFixed(1)}px,${Y.toFixed(1)}px) scale(${S.toFixed(5)})`; room.style.filter = B > .3 ? `blur(${B.toFixed(1)}px)` : "none";
      leak.style.opacity = Math.max(lk, fl); leak.style.background = fl ? "#fff1dc" : "";
      const f = Math.floor(t * FPS); grain.style.transform = `translate(${(f * 97) % 240 - 120}px,${(f * 61) % 240 - 120}px)`;
    };

    (C.words || []).forEach((w) => {
      const h = el("div", "sg-lock", stage); h.style.top = (w.top ?? 400) + "px"; h.style.transform = `scale(${w.size || 1})`;
      w.rows.forEach((r) => {
        const row = el("div", "sg-row", h); if (r.dy) row.style.marginTop = r.dy + "px";
        r.forEach(([txt, st, at]) => {
          const s = el("span", "sg-" + st[0] + (st[1] === "y" ? " sg-y" : ""), row), ch = split(s, txt), px = { g: 66, i: 88, c: 250, s: 200, k: 128 }[st[0]], big = st[0] === "c";
          // small words fade in letter by letter, huge ones land from 1.35x
          tl.fromTo(ch, big ? { opacity: 0, scale: 1.35, filter: "blur(22px)" } : { opacity: 0, y: px * .14, filter: `blur(${Math.min(24, px * .14)}px)` }, { opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: .28, ease: "power3.out", stagger: Math.min(big ? .012 : .016, .13 / ch.length) }, at);
        });
      });
      if (w.out !== undefined) tl.set(h, { autoAlpha: 0 }, w.out);            // words leave with their picture, on the cut
    });
    const leak = el("div", "sg-leak", stage), grain = el("div", "sg-grain", stage); grain.style.backgroundImage = `url("${HERE + GRAIN}")`; grain.style.opacity = C.grain ?? .08;

    const clock = { v: 0, get t() { return this.v; }, set t(x) { this.v = x; draw(x); } };
    tl.fromTo(clock, { t: 0 }, { t: C.duration, duration: C.duration, ease: "none" }, 0); draw(0);
  }
  window.SG = { run, here: HERE };
})();
