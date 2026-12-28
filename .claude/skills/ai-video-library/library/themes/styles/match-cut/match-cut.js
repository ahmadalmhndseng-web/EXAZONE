/* Match Cut engine: many photos, one circle. Every photo is 1080x1920 with its round thing at (540,860), radius 400
   (assets/round-photos, or your own through tools/align.py). Everything is worked out from the time alone, so it seeks and renders cleanly.

   MC.mount(stageElement, timeline, CONFIG)
   CONFIG.shots, in order. f = frames on screen at 30 fps:
     { p: "photo.webp", f: 5 }                              one photo
     { l: "left.webp", r: "right.webp", f: 4 }              two halves of one circle. Repeat a side in the next shot and only the other one changes
     { eye: "iris.webp", pupil: 132, f: 60, each: 5, in: ["a.webp", ...], dive: 18 }
                                                            pictures change inside the pupil (radius in px), the last one dives forward and fills the frame
     tone: 0..1  gold tone on any shot (all photos in one colour).   still: true  no turn (cities, clocks, eyes, anything with an up side)
   CONFIG.lines: { at, out, words: [["Put", 0.1], ["them", 0.3]] }   seconds, one time per word, straight from the voice
   CONFIG.spin (degrees per second, 24)   CONFIG.push (0.24)   CONFIG.grain (0.06) */
(() => {
  const FPS = 30, CX = 540, CY = 860, FIT = 1.075, NS = "http://www.w3.org/2000/svg";
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
  const el = (tag, cls, to) => { const e = document.createElement(tag); if (cls) e.className = cls; if (to) to.appendChild(e); return e; };
  let n = 0;
  function mount(stage, tl, C) {
    const id = "mc-tone-" + (++n), spin = C.spin ?? 24, push = C.push ?? .24;
    // one gold tone made from brightness: near black, warm brown, gold, cream, white
    const svg = document.createElementNS(NS, "svg"); svg.setAttribute("width", 0); svg.setAttribute("height", 0); svg.style.position = "absolute";
    svg.innerHTML = `<filter id="${id}" color-interpolation-filters="sRGB" x="0" y="0" width="100%" height="100%"><feColorMatrix type="matrix" values=".42 .46 .2 0 0 .42 .46 .2 0 0 .42 .46 .2 0 0 0 0 0 1 0"/><feComponentTransfer result="g"><feFuncR type="table" tableValues=".01 .035 .08 .2 .42 .66 .85 .95 1 1 1"/><feFuncG type="table" tableValues=".012 .035 .07 .13 .24 .4 .56 .72 .84 .92 .97"/><feFuncB type="table" tableValues=".03 .06 .09 .11 .15 .24 .36 .5 .66 .8 .92"/></feComponentTransfer><feComposite in="g" in2="SourceGraphic" operator="arithmetic" k1="0" k2="1" k3="0" k4="0"/></filter>`;
    stage.appendChild(svg); const mix = svg.querySelector("feComposite");
    const room = el("div", "mc-room", stage), cache = {};
    const pic = (src, key, box) => cache[key + src] ||= (() => { const w = el("div", "mc-pic", box), i = el("img", "", w); i.src = src; i.alt = ""; i.decoding = "sync"; return { w, i }; })();
    // the timetable
    let at = 0; const S = C.shots.map((s) => { const o = { ...s, a: at }; at += s.f; o.b = at; return o; }), DUR = at;
    for (const side of ["l", "r"]) S.forEach((s, i) => {               // a half that stays keeps moving through the other half's cut
      if (!s[side]) return; let a = i, b = i;
      while (a > 0 && S[a - 1][side] === s[side]) a--; while (b < S.length - 1 && S[b + 1][side] === s[side]) b++;
      s[side + "a"] = S[a].a; s[side + "b"] = S[b].b;
    });
    S.forEach((s) => { if (s.p) pic(s.p, "p", room); if (s.l) pic(s.l, "l", room); if (s.r) pic(s.r, "r", room); if (s.eye) pic(s.eye, "p", room); });
    const seam = el("div", "mc-seam", room), hole = el("div", "mc-pupil", room);
    S.forEach((s) => (s.in || []).forEach((p) => pic(p, "e", hole)));
    el("div", "mc-vignette", stage); const grain = el("canvas", "mc-grain", stage); grain.width = 540; grain.height = 960; grain.style.opacity = C.grain ?? .06;
    { const g = grain.getContext("2d"), d = g.createImageData(540, 960); let r = 7; for (let i = 0; i < d.data.length; i += 4) { r = (r * 16807) % 2147483647; const v = r % 256; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); }
    // the words
    const L = (C.lines || []).map((l) => { const d = el("div", "mc-line", stage); return { ...l, d, w: l.words.map(([t, a]) => { const e = el("span", "", d); e.textContent = t; return { e, a }; }) }; });
    // a steady turn and a small push that carry on through every cut
    const move = (o, f, a, b, still, scale = FIT, ox = CX, oy = CY) => {
      const len = Math.max((b - a) / FPS, .05), t = (f - (a + b) / 2) / FPS, w = still ? 0 : Math.min(spin, 4.2 / len);
      o.i.style.transform = `translate(${ox - CX}px,${oy - CY}px) rotate(${(w * t).toFixed(4)}deg) scale(${(scale * Math.exp(Math.min(push, .07 / len) * t)).toFixed(5)})`;
    };
    const draw = (time) => {
      const f = clamp(time * FPS, 0, DUR - .001), s = S.find((x) => f >= x.a && f < x.b), on = new Set(), k = clamp(s.tone || 0);
      room.style.filter = k ? `url(#${id})` : "none"; mix.setAttribute("k2", k); mix.setAttribute("k3", 1 - k);
      seam.style.opacity = s.l && s.r ? 1 - .8 * k : 0; hole.style.visibility = "hidden";
      if (s.p) { const o = pic(s.p, "p", room); on.add(o); o.w.style.clipPath = "none"; move(o, f, s.a, s.b, s.still); }
      if (s.l) { const o = pic(s.l, "l", room); on.add(o); o.w.style.clipPath = "inset(0 50% 0 0)"; move(o, f, s.la, s.lb, s.still); }
      if (s.r) { const o = pic(s.r, "r", room); on.add(o); o.w.style.clipPath = "inset(0 0 0 50%)"; move(o, f, s.ra, s.rb, s.still); }
      if (s.eye) {
        const g = f - s.a, len = s.b - s.a, dv = s.dive || 0, x = dv ? clamp((g - (len - dv)) / dv) ** 2.2 : 0, z0 = 1 + .22 * ease(g / Math.max(len - dv, 1)), z = z0 * Math.exp(Math.log(1240 / (s.pupil * FIT * z0)) * x), R = s.pupil * FIT * z;
        const o = pic(s.eye, "p", room); on.add(o); o.w.style.clipPath = "none"; o.i.style.transform = `scale(${(FIT * z).toFixed(5)})`;
        const last = s.in.length - 1, i = Math.min(last, Math.floor(g / (s.each || 5))), q = pic(s.in[i], "e", hole), c = Math.max(R / 400 * .96, .3) * (1 - x) + FIT * x;
        on.add(q); hole.style.visibility = "visible"; Object.assign(hole.style, { left: CX - R + "px", top: CY - R + "px", width: 2 * R + "px", height: 2 * R + "px" }); hole.style.setProperty("--shade", (1 - x).toFixed(3));
        q.w.style.transform = `translate(${R - CX}px,${R - CY}px)`; q.i.style.transform = `rotate(${(i === last ? 0 : (g % (s.each || 5)) * .8).toFixed(3)}deg) scale(${c.toFixed(5)})`;
      }
      for (const o of Object.values(cache)) o.w.style.visibility = on.has(o) ? "visible" : "hidden";
      const fr = Math.floor(f); grain.style.transform = `scale(2.1) translate(${(fr * 37) % 24 - 12}px,${(fr * 53) % 24 - 12}px)`;
      for (const l of L) {
        const v = time >= l.at && time < l.out; l.d.style.visibility = v ? "visible" : "hidden"; if (!v) continue;
        l.d.style.opacity = 1 - ease((time - l.out + .1) / .1);
        for (const w of l.w) { const q = ease((time - w.a + .06) / .22); w.e.style.opacity = q; w.e.style.transform = `translateY(${(10 * (1 - q)).toFixed(2)}px)`; }
      }
    };
    let now = 0; const clock = { get t() { return now; }, set t(v) { now = v; draw(v); } };
    tl.fromTo(clock, { t: 0 }, { t: DUR / FPS, duration: DUR / FPS, ease: "none" }, 0); draw(0);
    // decode every photo up front, so no cut ever shows an empty frame
    return Promise.all([...stage.querySelectorAll("img")].map((i) => (i.decode ? i.decode() : Promise.resolve()).catch(() => {}))).then(() => draw(now));
  }
  window.MC = { mount };
})();
