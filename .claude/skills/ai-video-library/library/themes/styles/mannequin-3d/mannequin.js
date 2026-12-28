/* 3D Mannequin theme: draws the picture and everything on top of it from one CONFIG.
   MQ.mount(stage, timeline, CONFIG, folder)   folder = path from your page to this theme, ending in "/" ("" in preview.html)

   CONFIG.parts   body parts in the top row, in order: hams abs legs arms glutes back shoulders chest. Leave out for no row.
   CONFIG.shots   one entry per move, played one after another:
     name, note   text under the body
     sec          seconds on screen
     part, color  which body part lights up, and the frame colour (red orange yellow green teal blue purple, or any hex)
     move         a move that ships with the theme: "squat", "curl", "bridge"
     picture      or your own still, 1080 x 1920
                  (neither: the shot is see-through, so your own rendered video, placed first inside the stage, shows)
     down         push the picture down by this many px, to keep the head clear of the row
     calls        pointers: { text, from, to, offset: [x, y], at: [x, y] }, or path: [[frame, x, y], ...] to follow a joint */
window.MQ = (() => {
  const MOVES = { squat: 72, curl: 60, bridge: 60 };           // frames; 12 per sheet (4 across, 3 down), 540 x 960 each
  const COLORS = ["red", "orange", "yellow", "green", "teal", "blue", "purple"];
  const color = (c) => (COLORS.includes(c) ? `var(--mq-${c})` : c || "var(--mq-teal)");
  const add = (parent, tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; parent.appendChild(e); return e; };
  const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);

  function mount(stage, tl, cfg, folder = "") {
    const shots = cfg.shots, starts = [], calls = [], pics = new Map();
    let total = 0, now = 0;
    for (const s of shots) { starts.push(total); total += s.sec; }
    const canvas = add(stage, "canvas", "mq-picture"), ctx = canvas.getContext("2d");
    canvas.width = 1080; canvas.height = 1920;
    const store = add(stage, "div", "mq-sheets");
    const pic = (src) => {
      if (!pics.has(src)) { const im = add(store, "img"); im.onload = () => draw(now); im.src = src; pics.set(src, im); }
      return pics.get(src);
    };
    const sheet = (s, i) => pic(`${folder}assets/moves/${s.move}-${i}.webp`);
    for (const s of shots) {
      if (s.move) for (let i = 0; i < MOVES[s.move] / 12; i++) sheet(s, i);
      if (s.picture) pic(s.picture);
    }
    const shotAt = (t) => { let i = shots.length - 1; while (i && t < starts[i] - 1e-4) i--; return i; };
    const frameAt = (i, t) => { const n = MOVES[shots[i].move] || 1; return Math.max(0, Math.min(n - 1, Math.floor((t - starts[i]) / shots[i].sec * n + 1e-4))); };

    function draw(t) {
      now = t;
      const i = shotAt(t), s = shots[i], down = s.down || 0, f = frameAt(i, t);
      let im = null, box = null;
      if (s.move) { im = sheet(s, Math.floor(f / 12)); box = [f % 4 * 540, Math.floor(f % 12 / 4) * 960, 540, 960]; }
      else if (s.picture) { im = pic(s.picture); box = [0, 0, im.naturalWidth, im.naturalHeight]; }
      ctx.clearRect(0, 0, 1080, 1920);
      if (im && im.complete && im.naturalWidth) {
        const cut = s.move ? 6 : 0, top = down + cut * 2, [x, y, w, h] = box;                  // skip the sheet's soft edge rows
        if (top > 0) ctx.drawImage(im, x, y + cut, w, 1, 0, 0, 1080, top + 1);               // carry the dark top edge up
        ctx.drawImage(im, x, y + cut, w, h - cut, 0, top, 1080, 1920 - cut * 2);
      }
      for (const c of calls) if (c.path) {
        const g = frameAt(c.shot, t), last = c.path.length - 1; let k = 0;
        while (k < last && c.path[k + 1][0] <= g) k++;
        const a = c.path[k], b = c.path[Math.min(k + 1, last)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (g - a[0]) / (b[0] - a[0]))) : 0;
        c.el.style.transform = `translate(${a[1] + (b[1] - a[1]) * u}px, ${a[2] + (b[2] - a[2]) * u + (shots[c.shot].down || 0)}px)`;
      }
    }

    add(stage, "div", "mq-shade");
    if (cfg.parts) menu(cfg.parts);
    shots.forEach((s, i) => {
      const a = starts[i], b = a + s.sec;
      if (s.name) {
        const n = add(stage, "div", "mq-name", `<b>${esc(s.name)}</b>${s.note ? `<span>${esc(s.note)}</span>` : ""}`);
        tl.fromTo(n.children, { opacity: 0, y: 26 }, { opacity: 1, y: 0, duration: .4, stagger: .08, ease: "power3.out", immediateRender: false }, a + .1);
        tl.to(n.children, { opacity: 0, duration: .2, ease: "none" }, b - .22);
      }
      for (const c of s.calls || []) {
        const [x, y] = c.offset || [120, -150], t0 = a + c.from;
        const el = add(stage, "div", "mq-call",
          `<svg width="1" height="1"><line x1="0" y1="0" x2="${x}" y2="${y}" pathLength="1"/><circle r="9"/></svg><p style="${x > 0 ? "left" : "right"}:${Math.abs(x) + 14}px;top:${y - 30}px">${esc(c.text)}</p>`);
        if (c.at) el.style.transform = `translate(${c.at[0]}px, ${c.at[1]}px)`;
        calls.push({ el, path: c.path, shot: i });
        tl.set(el, { opacity: 1 }, t0);
        tl.fromTo(el.querySelector("line"), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: .3, ease: "power2.out", immediateRender: false }, t0);
        tl.fromTo(el.querySelector("p"), { opacity: 0 }, { opacity: 1, duration: .25, immediateRender: false }, t0 + .15);
        tl.to(el, { opacity: 0, duration: .2, ease: "none" }, a + c.to - .2);
      }
    });

    function menu(parts) {
      const n = parts.length, seq = shots.map((s) => parts.indexOf(s.part));
      let cur = seq.find((j) => j >= 0) ?? 0, pos = cur;
      const first = cur, steps = [{ t: 0, pos, i: Math.max(0, seq.indexOf(cur)) }];
      seq.forEach((j, i) => {
        if (j < 0 || j === cur) return;
        let d = ((j - cur) % n + n) % n; if (d > n / 2) d -= n;                               // the short way round
        pos += d; cur = j; steps.push({ t: starts[i], pos, i });
      });
      const m = add(stage, "div", "mq-menu");
      add(m, "div", "mq-glass");
      const frames = steps.map((s) => { const f = add(m, "div", "mq-frame"); f.style.setProperty("--mq", color(shots[s.i].color)); return f; });
      const strip = add(add(m, "div", "mq-window"), "div", "mq-strip"), on = {};
      const lo = Math.min(...steps.map((s) => s.pos)) - 2, hi = Math.max(...steps.map((s) => s.pos)) + 2;
      for (let p = lo; p <= hi; p++) {
        const name = parts[(p % n + n) % n], tile = add(strip, "div", "mq-tile");
        tile.style.left = (p - first) * 280 + 304 + "px";
        for (const k of ["off", "on"]) {
          const im = add(tile, "img", "mq-" + k); im.alt = ""; im.src = `${folder}assets/body-parts/${name}-${k}.webp`;
          if (k === "on") on[p] = im;
        }
      }
      tl.set([frames[0], on[first]], { opacity: 1 }, 0);
      steps.slice(1).forEach((s, k) => {
        const old = steps[k], t = s.t;
        tl.to(strip, { x: -(s.pos - first) * 280, duration: .5, ease: "power3.inOut" }, t - .12);
        tl.to(on[old.pos], { opacity: 0, duration: .2 }, t - .12);
        tl.to(frames[k], { opacity: 0, duration: .25 }, t - .1);
        tl.to([on[s.pos], frames[k + 1]], { opacity: 1, duration: .3 }, t + .18);
        tl.fromTo(frames[k + 1], { scale: 1.05 }, { scale: 1, duration: .4, ease: "power2.out", immediateRender: false }, t + .2);
      });
    }

    const clock = { get t() { return now; }, set t(v) { draw(v); } };                         // a setter, so seeking always redraws
    tl.fromTo(clock, { t: 0 }, { t: total, duration: total, ease: "none" }, 0);
    draw(0);
    return total;
  }
  return { mount };
})();
