/* SaaS Launch kit: grounds, camera, cursor, product window and the 13 scenes of the pack (1920x1080).
   Every scene is SL.<name>(stage, tl, at, cfg, end). It builds its own DOM and adds tweens to a paused GSAP timeline.
   Nothing here depends on callbacks, timers or random numbers, so any renderer can seek to any frame. */
(function () {
  const W = 1920, H = 1080, SL = (window.SL = {});

  /* ================= small tools ================= */
  const lerp = (a, b, p) => a + (b - a) * p;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const h = (cls, html, parent, style) => {
    const e = document.createElement("div");
    e.className = cls; if (html != null) e.innerHTML = html; if (style) e.style.cssText = style; if (parent) parent.appendChild(e);
    return e;
  };
  const bez = (x1, y1, x2, y2) => {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    return (p) => {
      if (p <= 0) return 0; if (p >= 1) return 1;
      let lo = 0, hi = 1, t = p;
      for (let i = 0; i < 24; i++) { const x = ((ax * t + bx) * t + cx) * t; if (x < p) lo = t; else hi = t; t = (lo + hi) / 2; }
      return ((ay * t + by) * t + cy) * t;
    };
  };
  /* The four curves of the theme. glide = arrivals, swing = camera, leave = exits, spring = things that pop or land. */
  const ease = (SL.ease = {
    glide: bez(0.16, 1, 0.3, 1),
    swing: bez(0.72, 0, 0.16, 1),
    leave: bez(0.6, 0, 0.9, 0.3),
    spring: (p) => (p <= 0 ? 0 : p >= 1 ? 1 : 1 - Math.exp(-6.2 * p) * Math.cos(9.5 * p) * (1 - p * p * p)),
  });

  /* Runs fn(p) with p from 0 to 1. A tween on a setter, so it works at any seek, in any direction.
     later = another drive already owns the same thing earlier in the timeline. */
  const drive = (SL.drive = (tl, at, dur, fn, e = "none", later) => {
    let v = 0;
    const o = { get p() { return v; }, set p(x) { v = x; fn(x); } };
    if (!later) fn(0);
    tl.fromTo(o, { p: 0 }, { p: 1, duration: dur, ease: e, immediateRender: false }, at);
  });

  /* Long text shrinks until it fits. Measured while the scene plays, when the fonts are in. */
  const fit = (el, size, wide, max) => { const now = parseFloat(el.style.fontSize) || size; if (wide > 0) el.style.fontSize = Math.min(size, (now * max) / wide).toFixed(2) + "px"; };

  /* ================= directional motion blur ================= */
  let defs = null, uid = 0;
  const blurFor = (el) => {
    if (!defs) {
      const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      s.setAttribute("width", 0); s.setAttribute("height", 0); s.style.position = "absolute";
      defs = document.createElementNS("http://www.w3.org/2000/svg", "defs"); s.appendChild(defs); document.body.appendChild(s);
    }
    const id = "sl-mb" + ++uid, f = document.createElementNS("http://www.w3.org/2000/svg", "filter");
    f.setAttribute("id", id); f.setAttribute("x", "-20%"); f.setAttribute("y", "-20%"); f.setAttribute("width", "140%"); f.setAttribute("height", "140%");
    f.innerHTML = '<feGaussianBlur stdDeviation="0 0"/>'; defs.appendChild(f);
    const g = f.firstChild;
    return (x, y) => {
      x = Math.min(46, Math.abs(x)); y = Math.min(46, Math.abs(y));
      if (x < 0.7 && y < 0.7) { el.style.filter = "none"; return; }
      g.setAttribute("stdDeviation", x.toFixed(1) + " " + y.toFixed(1)); el.style.filter = `url(#${id})`;
    };
  };
  /* Moves el from -> to and smears it along its own path, like a 180 degree shutter at 30 fps. */
  const move = (SL.move = (tl, el, at, dur, from, to, e = ease.glide, later) => {
    const smear = (el._smear ||= blurFor(el)), dx = (to.x || 0) - (from.x || 0), dy = (to.y || 0) - (from.y || 0);
    tl.fromTo(el, from, { ...to, duration: dur, ease: e, immediateRender: !later }, at);
    drive(tl, at, dur, (p) => {
      const v = p <= 0 || p >= 1 ? 0 : (e(Math.min(1, p + 0.01)) - e(Math.max(0, p - 0.01))) / 0.02 / dur / 30;
      smear(dx * v * 0.17, dy * v * 0.17);
    }, "none", later);
  });

  /* ================= colour and ground ================= */
  /* Five flat colours: accent, deep (its shadow side), tint (its pale side), ink, canvas. Text, buttons and grounds follow. */
  SL.theme = (colors) => { for (const [k, v] of Object.entries(colors || {})) if (v) document.documentElement.style.setProperty("--sl-" + k, v); };
  /* The scene's floor. Always one flat colour. kind: white (plain) | paper (fine dots, drifting) | tint, blue, ink (wide tone-on-tone rings, slowly opening) */
  SL.ground = (host, tl, at, end, kind) => {
    const g = document.createElement("div"); g.className = "sl-ground " + kind; g.setAttribute("data-room", ""); host.prepend(g);
    const D = end - at, id = "sl-dots" + ++uid;
    if (kind === "paper") {
      g.innerHTML = `<svg width="2020" height="1180"><defs><pattern id="${id}" width="48" height="48" patternUnits="userSpaceOnUse"><circle cx="24" cy="24" r="2.2" fill="var(--sl-dot)"/></pattern></defs><rect width="2020" height="1180" fill="url(#${id})"/></svg>`;
      drive(tl, at, D, (p) => { const t = (at + p * D) * 9; g.firstChild.style.transform = `translate(${-(t % 48)}px,${-(t % 48)}px)`; });
    } else if (kind !== "white") {
      const n = 6, step = 420; g.innerHTML = `<svg width="${W}" height="${H}">${'<circle cx="1500" cy="1180" fill="none"/>'.repeat(n)}</svg>`;
      const c = [...g.querySelectorAll("circle")];
      drive(tl, at, D, (p) => { const q = ((at + p * D) * 0.16) % 1; c.forEach((e, i) => { const R = (i + q) * step; e.setAttribute("r", R); e.setAttribute("stroke-width", Math.min(step / 2, R)); }); });
    }
    return g;
  };

  /* ================= icons, mark, lockup ================= */
  const P = {
    inbox: '<path d="M3.500 13.500 6 5.500h12l2.500 8v5h-17z"/><path d="M3.500 13.500h5l1.300 2.500h4.400l1.300-2.500h5"/>',
    up: '<path d="M12 19.500V5M5.800 11 12 4.800l6.200 6.200"/>', check: '<path d="m5 12.600 4.600 4.600L19 7.400"/>', send: '<path d="M20.500 3.500 10.500 13.500M20.500 3.500l-6.300 17-3.700-7-7-3.700z"/>',
    search: '<circle cx="10.800" cy="10.800" r="6.300"/><path d="m20 20-4.600-4.600"/>', mail: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7.500 8 6 8-6"/>',
    chat: '<path d="M4 5.500h16v11H11l-4.500 3.800v-3.800H4z"/>', phone: '<path d="M6.500 3.500h3l1.600 4.600-2 1.500a11 11 0 0 0 5.300 5.300l1.500-2 4.600 1.600v3a2.500 2.500 0 0 1-2.700 2.500C10.600 19.500 4.500 13.400 4 6.200a2.500 2.500 0 0 1 2.500-2.700z"/>',
    box: '<path d="m12 3 8 4.300v9.400L12 21l-8-4.300V7.300z"/><path d="M4.200 7.400 12 11.700l7.800-4.300M12 11.700V21"/>', book: '<path d="M5 4.500h11.500A2.500 2.500 0 0 1 19 7v13H7.500A2.500 2.500 0 0 1 5 17.500z"/><path d="M5 17.500A2.500 2.500 0 0 1 7.500 15H19M9 8.500h6"/>',
    card: '<rect x="3" y="5.500" width="18" height="13" rx="3"/><path d="M3 10h18M7 14.800h3.500"/>', chart: '<path d="M4 20h16M7 16.500v-5M12 16.500v-10M17 16.500v-7"/>', users: '<circle cx="9" cy="8.500" r="3.300"/><path d="M3 19.500c.6-3.600 3-5.400 6-5.400s5.400 1.800 6 5.400M16 5.600a3.200 3.200 0 0 1 0 5.900M17.800 14.700c1.700.8 2.800 2.400 3.200 4.800"/>',
    clock: '<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5.300l3.400 2"/>', shield: '<path d="M12 3.200 19.500 6v5.500c0 4.600-3 7.900-7.500 9.300-4.500-1.400-7.500-4.700-7.500-9.300V6z"/><path d="m8.800 12 2.300 2.300 4.200-4.400"/>', gear: '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.600 5.600l2.200 2.200M16.200 16.200l2.200 2.200M18.400 5.600l-2.200 2.200M7.800 16.200l-2.200 2.200"/>',
    clip: '<path d="m19.500 11-7.900 7.900a4.800 4.800 0 0 1-6.800-6.800l8.300-8.300a3.200 3.200 0 0 1 4.500 4.500l-8.200 8.200a1.600 1.600 0 0 1-2.300-2.300l7.300-7.200"/>', globe: '<circle cx="12" cy="12" r="8.500"/><path d="M3.500 12h17M12 3.500c5 5 5 12 0 17M12 3.500c-5 5-5 12 0 17"/>', arrow: '<path d="M4.500 12h14M12.500 5.800l6.200 6.200-6.200 6.200"/>', swap: '<path d="m8.500 7-5 5 5 5M15.500 7l5 5-5 5"/>',
    folder: '<path d="M3.500 6.500h6l2 2.500h9v10h-17z"/>', calendar: '<rect x="3.500" y="5" width="17" height="15.500" rx="3"/><path d="M3.500 10h17M8 3v4M16 3v4"/>', code: '<path d="m8.500 8-4.500 4 4.500 4M15.500 8l4.500 4-4.500 4"/>', link: '<path d="M9.500 14.500 14.500 9.500M11 6.500l1.700-1.700a4.500 4.500 0 0 1 6.400 6.400L17.400 13M13 17.500l-1.700 1.700a4.500 4.500 0 0 1-6.400-6.400L6.600 11"/>',
  };
  const icon = (SL.icon = (n, w = 2) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${P[n] || P.check}</svg>`);
  /* Placeholder mark: a four-petal pinwheel. Set brand.logo to an image path to use your own. */
  const mark = (SL.mark = (brand, tone) => {
    if (brand.logo) return `<img src="${esc(brand.logo)}" alt="">`;
    const petal = '<path d="M25.200 22.800V13.500A11.500 11.500 0 0 1 36.700 2h8.300v9.300a11.500 11.500 0 0 1-11.500 11.500z"/>';
    return `<svg viewBox="0 0 48 48"><g fill="${tone === "white" ? "#fff" : "var(--sl-accent)"}">${[0, 90, 180, 270].map((a) => `<g transform="rotate(${a} 24 24)">${petal}</g>`).join("")}</g></svg>`;
  });
  const letters = (s) => [...String(s)].map((c) => `<span style="display:inline-block;white-space:pre">${esc(c)}</span>`).join("");
  const lockup = (parent, brand, size, tone, split) => {
    const el = h("sl-lockup", `<div class="mk" style="width:.96em;height:.96em;margin-right:.24em">${mark(brand, tone)}</div><div class="nm">${split ? letters(brand.name) : esc(brand.name)}</div>`, parent, `font-size:${size}px;color:${tone === "white" ? "#fff" : "var(--sl-ink)"}`);
    return { el, mk: el.firstChild, nm: el.lastChild };
  };

  /* ================= scenes: open and close ================= */
  SL.scene = (stage, tl, at, end) => {
    const host = h("sl-scene" + (at <= 0 ? " first" : ""), null, stage);
    if (at > 0) tl.set(host, { visibility: "visible" }, at);
    if (end) tl.set(host, { visibility: "hidden" }, end);
    return host;
  };

  /* ================= type ================= */
  /* "What if your [inbox] inbox" + "*answered itself?*": stars mark the words in the accent colour, [name] drops in an icon tile */
  const phrase = (host, text, { size = 168, y = 540, color } = {}) => {
    const el = h("sl-line", null, host, `font-size:${size}px;top:${y - size * 0.6}px;height:${size * 1.2}px${color ? ";color:" + color : ""}`);
    const words = []; let hi = false;
    const toks = String(text).split(/\s+/).filter(Boolean);
    toks.forEach((t, i) => {
      if (t.startsWith("*")) hi = true;
      const ic = /^\[([\w-]+)\]$/.exec(t), gap = i < toks.length - 1 ? 0.2 : 0;
      const o = h("sl-w" + (hi && !ic ? " sl-hi" : ""), null, el), s = document.createElement("span");
      s.style.width = "max-content"; if (ic) s.style.cssText += `;padding:0 ${gap + 0.02}em 0 .04em;margin:0`; else s.style.paddingRight = gap + 0.03 + "em";
      s.innerHTML = ic ? `<div class="sl-tile" style="width:1.02em;height:1.02em">${icon(ic[1], 1.9)}</div>` : esc(t.replace(/\*/g, ""));
      o.appendChild(s); words.push({ o, s, ic: !!ic });
      if (/\*$/.test(t)) hi = false;
    });
    return { el, words, fit: () => fit(el, size, words.reduce((n, w) => n + w.s.offsetWidth, 0), 1660) };
  };
  /* Words arrive one by one and the line re-centres itself around them. */
  const speak = (tl, ph, at, step = 0.12) => ph.words.forEach(({ o, s, ic }, i) => {
    const t = at + i * step;
    drive(tl, t, 0.5, (p) => { ph.fit(); o.style.width = p >= 1 ? "auto" : s.offsetWidth * p + "px"; }, ease.glide);
    tl.fromTo(s, ic ? { opacity: 0, scale: 0.2, rotation: -28 } : { opacity: 0, y: "0.42em", filter: "blur(16px)" }, ic ? { opacity: 1, scale: 1, rotation: -7, duration: 0.75, ease: ease.spring } : { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: ease.glide }, t);
  });
  const rise = (tl, els, at, step, dy = "0.7em", dur = 0.55) => tl.fromTo(els, { opacity: 0, y: dy }, { opacity: 1, y: 0, duration: dur, ease: ease.glide, stagger: step }, at);

  /* ================= cursor ================= */
  const cursor = (host) => {
    const arrow = "M4.600 3.900 19.600 11.200 13 13.600 9.700 20z", ext = [10, 8, 6, 4, 2].map((d) => `<path d="${arrow}" transform="translate(${d * 0.17} ${d * 0.2})" fill="#101418" stroke="#101418" stroke-width="2.600"/>`).join("");
    const el = h("sl-cursor", `<div class="sl-ring"></div><svg viewBox="0 0 24 24" stroke-linejoin="round">${ext}<path d="${arrow}" fill="#fff" stroke="#101418" stroke-width="1.700"/></svg>`, host);
    const s = { x: 2100, y: 1240, k: 1, r: 0 }, art = el.lastChild, ring = el.firstChild;
    const put = () => { el.style.transform = `translate(${s.x}px,${s.y}px)`; art.style.transform = `rotate(${s.r}deg) scale(${s.k})`; };
    art.style.transformOrigin = "20px 18px"; put();
    let last = [s.x, s.y], n = 0;
    return {
      el,
      to(tl, at, dur, x, y, bend = 0.16, e = ease.swing) {
        const [ax, ay] = last, mx = (ax + x) / 2 - (y - ay) * bend, my = (ay + y) / 2 + (x - ax) * bend; last = [x, y];
        drive(tl, at, dur, (p) => { const q = 1 - p; s.x = q * q * ax + 2 * q * p * mx + p * p * x; s.y = q * q * ay + 2 * q * p * my + p * p * y; s.r = Math.sin(p * Math.PI) * 16 * Math.sign(x - ax || 1); put(); }, e, n++ > 0);
        return this;
      },
      click(tl, at) {
        drive(tl, at - 0.09, 0.34, (p) => { s.k = 1 - 0.24 * Math.sin(Math.min(1, p * 1.25) * Math.PI); put(); }, "none", n++ > 0);
        tl.fromTo(ring, { scale: 0.25, opacity: 0 }, { scale: 0.3, opacity: 0.9, duration: 0.02, immediateRender: false }, at).to(ring, { scale: 1.25, opacity: 0, duration: 0.5, ease: "power2.out" }, at + 0.02);
        return this;
      },
    };
  };

  /* ================= camera: keeps a point of the world in the middle of the frame ================= */
  const camera = (el, start) => {
    const s = { ...start }, put = () => { el.style.transform = `translate(${W / 2 - s.s * s.x}px,${H / 2 - s.s * s.y}px) scale(${s.s})`; };
    let last = { ...start }, n = 0; put();
    return {
      s, put,
      set(v) { Object.assign(s, v); put(); },
      to(tl, at, dur, v, e = ease.swing) {
        const a = { ...last }, b = { ...last, ...v }; last = b;
        drive(tl, at, dur, (p) => { s.x = lerp(a.x, b.x, p); s.y = lerp(a.y, b.y, p); s.s = Math.exp(lerp(Math.log(a.s), Math.log(b.s), p)); put(); }, e, n++ > 0);
        return this;
      },
    };
  };
  const tilt = (tl, el, at, dur, a, b, e = ease.swing, later) => drive(tl, at, dur, (p) => {
    const g = (k) => lerp(a[k] || 0, b[k] || 0, p);
    el.style.transform = `translate3d(${g("x")}px,${g("y")}px,${g("z")}px) rotateX(${g("rx")}deg) rotateY(${g("ry")}deg) rotateZ(${g("rz")}deg)`;
  }, e, later);
  const rig = (host, depth = 2200) => {
    const v = h("sl-layer", null, host, `perspective:${depth}px;perspective-origin:50% 50%`);
    return h("sl-layer", null, v, "transform-style:preserve-3d;transform-origin:50% 50%");
  };

  /* ================= product window (1600 x 900). app.shot = "path.png" replaces it with your screenshot ================= */
  const AV = ["var(--sl-accent)", "#101418", "#0E7C66", "#B4540A", "#55606E"];
  const avatar = (name, i) => `<div class="sl-av" style="background:${AV[i % AV.length]}">${esc(String(name).split(/\s+/).map((x) => x[0]).slice(0, 2).join(""))}</div>`;
  const windowUI = (cam, a, brand) => {
    h("sl-appframe", null, cam);
    const app = h("sl-app", null, cam), r = { app };
    if (a.shot) { app.innerHTML = `<img class="shot" src="${esc(a.shot)}" alt="">`; return r; }
    const side = h("sl-side", null, app), list = h("sl-list", null, app), conv = h("sl-conv", null, app);
    lockup(side, brand, Math.min(38, 420 / brand.name.length));
    r.nav = a.nav.map(([ic, l, n], i) => h("sl-nav" + (i ? "" : " on"), `${icon(ic)}<span>${esc(l)}</span>${n != null ? `<b>${esc(n)}</b>` : ""}`, side, `top:${112 + i * 60}px`));
    if (a.channels) {
      r.nav.push(Object.assign(document.createElement("h6"), { textContent: a.channelsTitle || "Channels", style: "top:" + (150 + a.nav.length * 60) + "px" })); side.appendChild(r.nav.at(-1));
      a.channels.forEach(([ic, l], i) => r.nav.push(h("sl-nav", `${icon(ic)}<span>${esc(l)}</span>`, side, `top:${190 + (a.nav.length + i) * 60}px`)));
    }
    list.innerHTML = `<h5>${esc(a.listTitle)}</h5><div class="cnt">${esc(a.listCount)}</div>`; r.count = list.lastChild;
    r.rows = a.tickets.map(([who, time, text, tag], i) => h("sl-row" + (i ? "" : " on"), `${avatar(who, i)}<strong>${esc(who)}</strong><time>${esc(time)}</time><p>${esc(text)}</p><em class="tag">${esc(tag)}</em><em class="ok">${esc(a.solved)}</em>`, list, `top:${104 + i * 128}px`));
    const c = a.chat;
    conv.innerHTML = `<header>${avatar(c.who, 0)}<div><strong>${esc(c.who)}</strong><br><span>${esc(c.meta)}</span></div><div class="sl-pill"><i class="a">${esc(a.open)}</i><i class="b">${esc(a.solved)}</i></div></header>`;
    r.pill = conv.querySelectorAll(".sl-pill i");
    r.said = c.said.map((t, i) => h("sl-said", esc(t), conv, `top:${140 + i * 168}px`));
    r.draft = h("sl-draft", `<div class="lab"><div class="mk">${mark(brand)}</div>${esc(c.draftLabel)}</div><p>${esc(c.draft)}</p><div class="sl-chips">${c.sources.map((x) => `<span>${icon("check", 2.6)}${esc(x)}</span>`).join("")}</div>`, conv);
    h("sl-btn ghost", `<span>${esc(c.edit)}</span>`, r.draft, "right:262px;bottom:28px;width:134px;height:72px;font-size:26px");
    r.send = h("sl-btn", `<div class="fill"></div><span class="s1">${esc(c.send)}</span><span class="s2" style="opacity:0">${icon("check", 2.8)}${esc(c.sent)}</span>`, r.draft, "right:28px;bottom:28px;width:218px;height:72px;font-size:26px");
    return r;
  };
  const FLAT = { x: 800, y: 395, s: 0.86 };

  /* =====================================================================
     SCENES
     ===================================================================== */

  /* 1. Message pile-up: typing dots grow into bubbles, the pile pushes the camera back, a counter lands on top. */
  SL.messages = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, cfg.close === false ? 0 : end); SL.ground(host, tl, at, end, cfg.ground || "tint");
    const cam = h("sl-layer", null, host), pile = h("sl-abs", null, cam, "left:500px"), n = cfg.messages.length, T = cfg.beats || [0.28, 0.84, 1.24, 1.64];
    const tops = Array.from({ length: n + 1 }, (_, i) => 476 - 76 * i);
    tl.fromTo(cam, { scale: 1.86, x: 300 }, { scale: 1.24, x: 190, duration: 1.9, ease: ease.swing }, at);
    tl.to(cam, { scale: 1.2, duration: Math.max(0.1, end - at - 1.9), ease: "none" }, at + 1.9);
    tl.set(pile, { y: tops[0] }, 0);
    const bubble = (i, cls, inner, text) => {
      const b = h("sl-bub " + cls, `<div class="dots"><i></i><i></i><i></i></div><div class="tx">${inner}</div>`, pile, `top:${i * 152}px`), tx = b.lastChild, t = at + T[i];
      const av = h("sl-abs", text ? avatar(text[0], i) : "", pile, `left:-128px;top:${i * 152 + 14}px`);
      if (text) Object.assign(av.firstChild.style, { width: "100px", height: "100px", fontSize: "38px" });
      if (i) { tl.fromTo([b, av], { opacity: 0, scale: 0.5, y: 70 }, { opacity: 1, scale: 1, y: 0, duration: 0.42, ease: ease.spring }, t - 0.14); move(tl, pile, t - 0.14, 0.5, { y: tops[i - 1] }, { y: tops[i] }, ease.glide, true); }
      [...b.querySelectorAll(".dots i")].forEach((d, k) => { const len = T[i] + 0.1; drive(tl, i ? t - 0.14 : at, i ? 0.24 : len, (p) => { const q = (i ? p * 0.24 : p * len) * 9 - k * 0.9; d.style.transform = `translateY(${-9 * Math.max(0, Math.sin(q))}px)`; d.style.opacity = 0.45 + 0.55 * Math.max(0, Math.sin(q)); }); });
      tl.fromTo(b.firstChild, { opacity: 1 }, { opacity: 0, duration: 0.12, immediateRender: false }, t);
      drive(tl, t, 0.55, (p) => { b.style.width = lerp(176, tx.offsetWidth + 104, p) + "px"; }, ease.glide);
      rise(tl, tx.children, t + 0.06, 0.05, "0.9em", 0.5);
      return b;
    };
    cfg.messages.forEach((m, i) => bubble(i, "", m[1].split(" ").map((w) => `<span>${esc(w)}</span>`).join(""), m));
    const last = bubble(n, "go", `<span class="n">+${cfg.more}</span><span>${esc(cfg.moreLabel)}</span>`), num = last.querySelector(".n");
    num.style.cssText = "font-variant-numeric:tabular-nums;min-width:2.1em;text-align:right";
    drive(tl, at + T[n], 0.9, (p) => { num.textContent = "+" + Math.round(lerp(1, cfg.more, p)); }, "power2.out");
    return { host, cam, last, at: { x: W / 2 + (500 + 230 - W / 2) * 1.22 + 190, y: H / 2 + (tops[n] + n * 152 + 64 - H / 2) * 1.22 } };
  };

  /* 2. Kinetic headline: words arrive one at a time, an object sits inside the sentence, then the line whips away. */
  SL.headline = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "white");
    let t = at + (cfg.delay ?? 0.05); const n = cfg.phrases.length;
    cfg.phrases.forEach((x, i) => {
      const p = phrase(host, x.text, { size: x.size || 176, color: cfg.color }), hold = x.hold || 1.4;
      if (i) move(tl, p.el, t - 0.06, 0.5, { x: 520 }, { x: 0 });
      speak(tl, p, t, x.step || 0.12);
      tl.fromTo(p.el, { scale: 1 }, { scale: x.push || 1.05, duration: hold + 0.2, ease: x.push ? "power2.in" : "none" }, t);
      if (i < n - 1) { move(tl, p.el, t + hold - 0.24, 0.26, { x: 0 }, { x: -760 }, ease.leave, true); tl.to(p.el, { opacity: 0, duration: 0.12 }, t + hold - 0.1); }
      t += hold;
    });
    return { host };
  };

  /* 3. Reveal: a cropped giant word snaps back, the mark flies in on an arc and pulls the name in behind it. */
  SL.reveal = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "blue");
    const T = { snap: 0.34, out: 0.86, land: 1.476, tag: 1.62, ...(cfg.beats || {}) };
    const word = h("sl-line sl-white", null, host, "font-size:190px;top:426px;height:228px"), row = h("", letters(cfg.intro), word, "display:flex");
    tl.fromTo(word, { scale: 3.5, x: 1180 }, { scale: 3.36, x: 1010, duration: T.snap, ease: "none" }, at);
    tl.to(word, { scale: 1, x: 0, duration: 0.46, ease: ease.glide }, at + T.snap);
    drive(tl, at + T.snap, 0.46, (p) => { word.style.filter = p > 0 && p < 1 ? `blur(${(9 * Math.sin(Math.PI * Math.min(1, p * 2.2)) * (p < 0.46 ? 1 : 0)).toFixed(1)}px)` : "none"; });
    tl.to(row.children, { y: -150, opacity: 0, rotation: (i) => (i % 2 ? 14 : -14), duration: 0.3, ease: ease.leave, stagger: 0.016 }, at + T.out);
    const line = h("sl-line", null, host, "top:400px;height:260px"), L = lockup(line, cfg.brand, 214, "white", true);
    const t0 = at + T.land - 0.62;
    drive(tl, t0, 0.62, (p) => { const q = ease.swing(p), k = 1 - q; L.mk.style.transform = `translate(${760 * k}px,${-430 * k * (1 - 0.9 * p)}px) rotate(${-420 * k}deg) scale(${1 + 0.75 * k})`; L.mk.style.opacity = clamp(p * 9); fit(L.el, 214, L.el.offsetWidth, 1500); });
    drive(tl, at + T.land, 0.5, (p) => { L.mk.style.transform = `scale(${1 + 0.16 * Math.sin(p * Math.PI) * (1 - p)})`; }, "none", true);
    rise(tl, L.nm.children, at + T.land - 0.2, 0.035, "0.55em", 0.5);
    if (cfg.tagline) { const s = h("sl-sub sl-white", esc(cfg.tagline), host, "top:690px;font-size:52px"); rise(tl, s, at + T.tag, 0, 36, 0.6); }
    return { host, line };
  };

  /* 4. Product hero: starts as a macro of the tilted window, prints its rows, then swings flat under the headline. */
  SL.hero = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "paper");
    const T = { swing: 0.66, land: 1.72, ...(cfg.beats || {}) }, r = rig(host), cam = h("sl-cam", null, r, "transform-style:preserve-3d"), ui = windowUI(cam, cfg.app, cfg.brand);
    const C = camera(cam, { x: 470, y: 300, s: 1.62 });
    C.to(tl, at, T.swing, { x: 505, y: 335, s: 1.55 }, "none").to(tl, at + T.swing, T.land - T.swing, FLAT);
    tilt(tl, r, at, T.swing, { rx: 44, ry: -10, rz: 19, y: 60 }, { rx: 41, ry: -9, rz: 17, y: 20 }, "none");
    tilt(tl, r, at + T.swing, T.land - T.swing, { rx: 41, ry: -9, rz: 17, y: 20 }, {}, ease.swing, true);
    tl.fromTo(r.parentNode, { opacity: 0 }, { opacity: 1, duration: 0.18 }, at);
    if (ui.rows) {
      tl.fromTo(ui.nav, { opacity: 0, x: -26 }, { opacity: 1, x: 0, duration: 0.45, ease: ease.glide, stagger: 0.045 }, at + 0.04);
      tl.fromTo(ui.rows, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.5, ease: ease.glide, stagger: 0.07 }, at + 0.14);
      tl.fromTo([...ui.said, ui.draft], { opacity: 0, y: 46 }, { opacity: 1, y: 0, duration: 0.6, ease: ease.glide, stagger: 0.12 }, at + T.swing + 0.12);
    }
    (cfg.floats || []).forEach(([ic, text, x, y, z], i) => {
      const f = h("sl-float", `<div class="ic">${icon(ic)}</div>${esc(text)}`, r, `left:${x}px;top:${y}px`), t = at + T.swing + 0.3 + i * 0.13;
      tl.fromTo(f, { opacity: 0, z: z * 4 }, { opacity: 1, z, duration: 0.8, ease: ease.glide }, t);
      tl.to(f, { y: -16, duration: Math.max(0.1, end - t - 0.8), ease: "sine.inOut" }, t + 0.8);
      if (cfg.floatsOut) tl.to(f, { opacity: 0, scale: 0.9, duration: 0.24, ease: ease.leave }, end - 0.26);
    });
    if (cfg.title) speak(tl, phrase(host, cfg.title, { size: cfg.titleSize || 88, y: 104 }), at + T.land - 0.5, 0.07);
    return { host, cam: C, ui };
  };

  /* 5. Cursor and spotlight: the camera dives to one control while the rest of the window fades back, then the click pays off. */
  SL.spotlight = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "paper");
    const T = { zoom: 0.1, click: 1.12, back: 0, ...(cfg.beats || {}) }, layer = h("sl-layer", null, host), cam = h("sl-cam", null, layer), ui = windowUI(cam, cfg.app, cfg.brand), C = camera(cam, FLAT);
    const [fx, fy, fw, fh] = cfg.focus, S = cfg.zoom || Math.min(1500 / fw, 800 / fh, 2.1);
    if (cfg.title) { const p = phrase(host, cfg.title, { size: 88, y: 104 }); drive(tl, at, 0.1, p.fit); move(tl, p.el, at, 0.34, { y: 0 }, { y: -260 }, ease.leave); }
    C.to(tl, at + T.zoom, 0.86, { x: fx + fw / 2, y: fy + fh / 2 + 6, s: S });
    if (!cfg.app.shot || cfg.dim !== false) {
      const clip = h("", null, cam, "position:absolute;inset:0;border-radius:30px;overflow:hidden"), m = h("sl-mask", null, clip);
      drive(tl, at + T.zoom, 0.86, (p) => { m.style.left = lerp(0, fx - 16, p) + "px"; m.style.top = lerp(0, fy - 16, p) + "px"; m.style.width = lerp(1600, fw + 32, p) + "px"; m.style.height = lerp(900, fh + 32, p) + "px"; m.style.opacity = p; }, ease.swing);
    }
    const [cx, cy] = cfg.click, sx = W / 2 + (cx - (fx + fw / 2)) * S, sy = H / 2 + (cy - (fy + fh / 2 + 6)) * S;
    cursor(host).to(tl, at, T.click - 0.12, sx, sy).click(tl, at + T.click).to(tl, at + T.click + 0.36, 0.9, sx + 130, sy + 74, 0.1);
    if (ui.send) {
      const t = at + T.click;
      tl.fromTo(ui.send, { scale: 1 }, { keyframes: [{ scale: 0.93, duration: 0.08 }, { scale: 1, duration: 0.4, ease: ease.spring }] }, t - 0.05);
      tl.fromTo(ui.send.querySelector(".fill"), { opacity: 0 }, { opacity: 1, duration: 0.22 }, t);
      tl.fromTo(ui.send.querySelector(".s1"), { opacity: 1, y: 0 }, { opacity: 0, y: -34, duration: 0.2, ease: ease.leave }, t + 0.02);
      tl.fromTo(ui.send.querySelector(".s2"), { opacity: 0, y: 36 }, { opacity: 1, y: 0, duration: 0.42, ease: ease.spring }, t + 0.14);
      tl.to(ui.pill[0], { opacity: 0, duration: 0.2 }, t + 0.18).to(ui.pill[1], { opacity: 1, duration: 0.2 }, t + 0.18);
      tl.to(ui.rows[0].querySelector(".tag"), { opacity: 0, duration: 0.2 }, t + 0.24).to(ui.rows[0].querySelector(".ok"), { opacity: 1, duration: 0.2 }, t + 0.24);
      if (cfg.after) { const f = h("sl-float", `<div class="ic">${icon(cfg.after[0], 2.6)}</div>${esc(cfg.after[1])}`, host, "left:50%;top:38px;height:104px;font-size:36px;padding:0 40px 0 24px;border-radius:32px"); tl.fromTo(f, { xPercent: -50, y: -230 }, { xPercent: -50, y: 0, duration: 0.6, ease: ease.spring }, t + 0.3); }
      if (T.back) C.to(tl, at + T.back, 0.9, FLAT);
    }
    return { host, layer, x: sx, y: sy };
  };

  /* 6. Prompt macro: the camera rides the caret while the request is typed, then whips to the send button. */
  SL.prompt = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "tint");
    const T = { zoom: 0.26, type: 0.5, typed: 1.62, click: 2.06, ...(cfg.beats || {}) };
    const world = h("sl-abs", null, host, "width:1920px;height:1080px;transform-origin:0 0"), X = 350, Y = 428, B = 1220;
    const lab = h("sl-sub", esc(cfg.label), world, "top:334px;font-size:46px;font-weight:600;color:var(--sl-ink)");
    const box = h("sl-prompt", `<div class="ph">${esc(cfg.placeholder)}</div><div class="typed">${[...cfg.text].map((c) => `<span>${esc(c)}</span>`).join("")}</div><div class="caret"></div><div class="tools">${cfg.tools.map(([i, l]) => `<span>${icon(i)}${esc(l)}</span>`).join("")}</div><div class="send">${icon("up", 2.4)}</div>`, world, `left:${X}px;top:${Y}px;width:${B}px;height:208px`);
    const [ph, typed, caret, , send] = box.children, ch = [...typed.children], N = ch.length;
    const cx = (n) => { const i = Math.min(N - 1, Math.floor(n)), s = ch[i], w = s.offsetWidth; return s.offsetLeft + w * clamp(n - i); };
    const Z = cfg.zoom || 2.7, C = camera(world, { x: 960, y: 520, s: 1 }), ride = (n) => { const x = cx(n); return X + 36 + Math.max(190, x - 40); }, yT = Y + 92, sendAt = { x: X + B - 59 - 110, y: Y + 208 - 57 - 8, s: 3.5 };
    tl.fromTo([lab, box], { opacity: 0, y: 70, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.55, ease: ease.glide, stagger: 0.05 }, at);
    drive(tl, at + T.zoom, 0.52, (p) => C.set({ x: lerp(960, ride(0), p), y: lerp(520, yT, p), s: Math.exp(Math.log(Z) * p) }), ease.swing);
    const st = at + T.type, sd = T.typed - T.type;
    tl.set(ph, { opacity: 0 }, st);
    drive(tl, st, sd, (p) => { const n = p * N, k = Math.floor(n); ch.forEach((c, i) => { c.style.opacity = i < k || p >= 1 ? 1 : 0; }); caret.style.transform = `translateX(${cx(k) + 3}px)`; });
    drive(tl, at + T.zoom + 0.52, T.typed - T.zoom - 0.52 + 0.05, (p) => { const t0 = T.zoom + 0.52 - T.type, n = clamp((t0 + p * (sd - t0 + 0.05)) / sd) * N, n0 = clamp(t0 / sd) * N; C.set({ x: ride(n) - (ride(n0) - ride(0)) * (1 - p), y: yT, s: Z }); }, "none", true);
    drive(tl, at + T.typed + 0.05, T.click - T.typed - 0.12, (p) => C.set({ x: lerp(ride(N), sendAt.x, p), y: lerp(yT, sendAt.y, p), s: lerp(Z, sendAt.s, p) }), ease.swing, true);
    const sx = W / 2 + 110 * 3.5, sy = H / 2 + 8 * 3.5;
    cursor(host).to(tl, at + T.typed - 0.2, T.click - T.typed + 0.12, sx, sy, 0.1).click(tl, at + T.click);
    tl.fromTo(send, { scale: 1 }, { keyframes: [{ scale: 0.84, duration: 0.08 }, { scale: 1.06, duration: 0.45, ease: ease.spring }] }, at + T.click - 0.06);
    return { host, x: sx, y: sy };
  };

  /* 7. Workflow: the work travels along the line and each step lights as it is done. Camera follows, then shows the whole path. */
  SL.workflow = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end), T = { step: [0.1, 0.62, 0.78, 1.24, 1.72], wide: 1.3, ...(cfg.beats || {}) }; SL.ground(host, tl, at, end, cfg.ground || "paper");
    const r = rig(host), world = h("sl-abs", null, r, "width:2560px;height:1080px;transform-origin:0 0");
    const pos = [[100, 454], [610, 250], [610, 658], [1120, 454], [1630, 454]], links = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]];
    const svg = h("", null, world, "position:absolute;inset:0");
    svg.innerHTML = `<svg width="2560" height="1080" style="position:absolute;overflow:visible" fill="none" stroke-linecap="round">${links.map(([a, b]) => { const x1 = pos[a][0] + 430, y1 = pos[a][1] + 86, x2 = pos[b][0], y2 = pos[b][1] + 86.01, m = (x1 + x2) / 2, d = `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`; return `<path d="${d}" stroke="#D3DAE4" stroke-width="6"/><path class="w" d="${d}" stroke="var(--sl-accent)" stroke-width="8"/><circle class="d" r="13" fill="#fff" stroke="var(--sl-accent)" stroke-width="7"/>`; }).join("")}</svg>`;
    const wires = [...svg.querySelectorAll(".w")], dots = [...svg.querySelectorAll(".d")];
    links.forEach(([a, b], i) => {
      const w = wires[i], d = dots[i], L = w.getTotalLength(); w.style.strokeDasharray = L + " " + (L + 20);
      drive(tl, at + T.step[b] - 0.34, 0.36, (p) => { const q = w.getPointAtLength(L * p); w.style.strokeDashoffset = L * (1 - p) + (p <= 0 ? 12 : 0); d.setAttribute("cx", q.x); d.setAttribute("cy", q.y); d.style.opacity = p > 0 && p < 1 ? 1 : 0; }, "power1.inOut");
    });
    cfg.nodes.forEach(([ic, t, s], i) => {
      const n = h("sl-node", `<div class="ic">${icon(ic)}<div class="lit">${icon(ic)}</div></div><strong>${esc(t)}</strong><small>${esc(s)}</small><div class="bar"><i></i></div><div class="tick">${icon("check", 3)}</div>`, world, `left:${pos[i][0]}px;top:${pos[i][1]}px`), g = at + T.step[i];
      tl.fromTo(n, { opacity: 0, y: 60, scale: 0.9 }, { opacity: 1, y: 0, scale: 1, duration: 0.5, ease: ease.glide }, at + Math.max(0, i * 0.12 - 0.1));
      tl.fromTo(n.querySelector(".lit"), { opacity: 0 }, { opacity: 1, duration: 0.18 }, g);
      tl.fromTo(n.querySelector(".bar i"), { scaleX: 0 }, { scaleX: 1, duration: 0.42, ease: "power2.inOut" }, g);
      tl.fromTo(n.querySelector(".tick"), { scale: 0 }, { scale: 1, duration: 0.5, ease: ease.spring }, g + 0.36);
    });
    camera(world, { x: 400, y: 520, s: 1.5 }).to(tl, at + 0.2, 0.62, { x: 780, y: 540, s: 1.3 }).to(tl, at + T.wide - 0.4, 0.92, { x: 1080, y: 470, s: 0.89 });
    tilt(tl, r, at, T.wide + 0.52, { rx: 17, ry: 15, rz: -3 }, {}, ease.swing);
    if (cfg.title) speak(tl, phrase(host, cfg.title, { size: 100, y: 150 }), at + T.wide - 0.05, 0.07);
    return { host, last: { x: W / 2 + (1630 + 215 - 1080) * 0.89, y: H / 2 + (540 - 470) * 0.89 } };
  };

  /* 8. Bento: a wall of empty tiles, six of them open into features. */
  SL.bento = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "ink");
    const world = h("sl-layer", null, host), U = 248, x0 = 224, y0 = 52, box = (c, r, w, k) => `left:${x0 + c * U}px;top:${y0 + r * U}px;width:${w * U - 16}px;height:${k * U - 16}px`;
    for (let r = -1; r < 5; r++) for (let c = -2; c < 8; c++) if (c < 0 || c > 5 || r < 0 || r > 3) h("sl-cell", null, world, box(c, r, 1, 1));
    const ART = {
      channels: (a, d) => { d.forEach((ic, i) => { const x = 36 + (i % 2) * 146, y = 38 + Math.floor(i / 2) * 146; const t = h("sl-tile", icon(ic), a, `position:absolute;left:${x}px;top:${y}px;width:128px;height:128px`); return t; }); return a.children; },
      words: (a, d, t) => { const b = h("", null, a, "position:absolute;left:36px;top:36px;right:0;height:92px;overflow:hidden;font:620 78px/92px var(--sl-display);letter-spacing:-.04em"); d.forEach((w, i) => { const e = h("sl-hi", esc(w), b, "position:absolute;left:0;top:0;padding-right:.1em;width:max-content"); const s = t + i * 0.46; tl.fromTo(e, { y: i ? 92 : 0, opacity: i ? 0 : 1 }, { y: 0, opacity: 1, duration: 0.34, ease: ease.glide }, s); if (i < d.length - 1) tl.to(e, { y: -92, opacity: 0, duration: 0.34, ease: ease.glide }, s + 0.46); }); return []; },
      log: (a, d) => { d.forEach(([time, x], i) => h("", `<b style="font-weight:560;color:var(--sl-quiet);font-variant-numeric:tabular-nums;width:108px;flex:none">${esc(time)}</b><span>${esc(x)}</span>`, a, `position:absolute;left:36px;right:20px;top:${40 + i * 98}px;height:60px;display:flex;align-items:center;font-size:32px;font-weight:540;letter-spacing:-.018em;white-space:nowrap`)); return a.children; },
      heat: (a) => { for (let r = 0; r < 8; r++) for (let c = 0; c < 11; c++) { const v = 0.5 + 0.5 * Math.sin(c * 0.72 + r * 1.9) * Math.cos(r * 0.8 - c * 0.31); h("", null, a, `position:absolute;left:${36 + c * 38}px;top:${36 + r * 38}px;width:30px;height:30px;border-radius:9px;background:color-mix(in srgb,var(--sl-accent) ${[10, 28, 52, 76, 100][Math.min(4, Math.floor(v * 5))]}%,#fff)`); } return a.children; },
      limit: (a, d, t) => { const v = h("", null, a, "position:absolute;left:36px;top:34px;font:620 158px/1.1 var(--sl-display);letter-spacing:-.05em;font-variant-numeric:tabular-nums"), tr = h("", null, a, "position:absolute;left:36px;top:252px;width:408px;height:16px;border-radius:8px;background:#E3E8EE"), f = h("", null, tr, "position:absolute;left:0;top:0;bottom:0;border-radius:8px;background:var(--sl-accent)"), k = h("", null, tr, "position:absolute;top:-16px;width:48px;height:48px;margin-left:-24px;border-radius:50%;background:#fff;box-shadow:0 0 0 4px var(--sl-accent),0 8px 18px rgba(16,24,40,.2)"); drive(tl, t + 0.25, 1, (p) => { v.textContent = d[0] + Math.round(d[1] * p); f.style.width = k.style.left = 62 * p + "%"; }, ease.swing); return []; },
      tools: (a, d) => { d.forEach((ic, i) => h("", icon(ic), a, `position:absolute;left:${500 + i * 116}px;top:66px;width:100px;height:100px;border-radius:28px;display:grid;place-items:center;background:var(--sl-tint);color:var(--sl-accent);padding:26px`)); return a.children; },
    };
    const slots = [[0, 0, 2, 2], [2, 0, 2, 1], [4, 0, 2, 3], [2, 1, 2, 2], [0, 2, 2, 2], [2, 3, 4, 1]], order = [0.2, 0.12, 0.28, 0, 0.36, 0.24];
    cfg.features.slice(0, 6).forEach((f, i) => {
      const [c, r, w, k] = slots[i], b = h("sl-bento", null, world, box(c, r, w, k)), t = at + 0.08 + order[i] * 1.3, wide = k === 1;
      const art = ART[f.art](h("art", null, b), f.data, t);
      const tt = document.createElement("h4"); tt.textContent = f.title; b.appendChild(tt);
      if (i === 5) { tt.style.top = "93px"; tt.style.width = "440px"; } else tt.style.bottom = f.sub ? "76px" : wide ? "30px" : "34px";
      if (f.sub) { const s = document.createElement("small"); s.textContent = f.sub; b.appendChild(s); s.style.bottom = "32px"; if (i === 5) { s.style.display = "none"; } }
      tl.fromTo(b, { opacity: 0 }, { opacity: 1, duration: 0.12, ease: "none" }, t);
      tl.fromTo(b, { scale: 0.62, y: 90, rotationX: -32, transformPerspective: 1600 }, { scale: 1, y: 0, rotationX: 0, duration: 0.72, ease: ease.glide }, t);
      if (art.length) tl.fromTo(art, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.5, ease: ease.spring, stagger: { amount: 0.42 } }, t + 0.2);
    });
    camera(world, { x: 960, y: 520, s: 1.75 }).to(tl, at, 1.25, { x: 960, y: 540, s: 1 }, ease.glide).to(tl, at + 1.25, Math.max(0.3, end - at - 1.25), { s: 1.035 }, "none");
    return { host, world };
  };

  /* 9. Numbers: each one fills the frame, the camera whips to the next, then pulls back to show them side by side. */
  SL.stats = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end); SL.ground(host, tl, at, end, cfg.ground || "blue");
    const T = cfg.beats || [0, 0.984, 1.968, 2.42], layer = h("sl-layer", null, host), strip = h("sl-abs", null, layer, "width:0;height:0"), n = cfg.stats.length, GAP = 1500, NEAR = 1150, els = [], smear = blurFor(strip);
    cfg.stats.forEach((s, i) => {
      const e = h("sl-stat", `<div class="n">${esc(s.prefix || "")}<span></span><sup>${esc(s.suffix || "")}</sup></div><div class="l">${esc(s.label)}</div>`, strip, `left:${i * GAP}px`); els.push(e); const v = e.querySelector("span"), t = at + T[i], dec = s.decimals || 0;
      drive(tl, t - (i ? 0.12 : 0), 0.5, (p) => { e.style.transform = `scale(${lerp(i ? 1.25 : 1.6, 1, p)})`; e.style.opacity = clamp(p * 1.8); if (!i) e.style.filter = p < 0.98 ? `blur(${(20 * (1 - p)).toFixed(1)}px)` : "none"; }, ease.glide);
      drive(tl, t - (i ? 0.1 : 0), 0.78, (p) => { v.textContent = lerp(s.from || 0, s.value, p).toFixed(dec); }, "power3.out");
    });
    const zEnd = Math.min(0.54, 1800 / (n * NEAR)), c = { x: 0, s: 1.12, y: 470 }, put = () => { strip.style.transform = `translate(${W / 2 - c.x * c.s}px,${c.y}px) scale(${c.s})`; }; put();
    for (let i = 1; i < n; i++) drive(tl, at + T[i] - 0.2, 0.42, (p) => { const q = ease.swing(p); c.x = (i - 1 + q) * GAP; c.s = 1.12; c.y = 470; put(); const vel = p > 0 && p < 1 ? (ease.swing(Math.min(1, p + 0.01)) - ease.swing(Math.max(0, p - 0.01))) / 0.02 / 0.42 / 30 : 0; smear(vel * GAP * 0.17, 0); }, "none", true);
    drive(tl, at + T[n], 0.56, (p) => { c.s = Math.exp(lerp(Math.log(1.12), Math.log(zEnd), p)); const g = lerp(GAP, NEAR, p); els.forEach((e, i) => { e.style.left = i * g + "px"; }); c.x = lerp((n - 1) * GAP * 1.12, ((n - 1) / 2) * NEAR * zEnd, p) / c.s; c.y = lerp(470, 505, p); put(); }, ease.swing, true);
    return { host, layer };
  };

  /* 10. Before and after: a hand drags the divider and the mess turns into order. */
  SL.compare = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end), T = { grab: 1.0, drag: 1.15, ...(cfg.beats || {}) }, A = h("sl-half", null, host, "background:#E6E9ED"), B = h("sl-half", null, host);
    SL.ground(B, tl, at, end, cfg.ground || "blue");
    let s = 11; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 26; i++) {
      const [who, text] = cfg.before.tickets[i % cfg.before.tickets.length], x = -120 + (i % 5) * 420 + rnd() * 120, y = 372 + Math.floor(i / 5) * 128 + rnd() * 70, a = (rnd() - 0.5) * 15;
      const c = h("", `<b style="display:block;font-weight:620;color:#2B333D">${esc(who)}</b>${esc(text)}`, A, `position:absolute;left:${x}px;top:${y}px;width:520px;padding:24px 28px;border-radius:24px;background:#fff;box-shadow:0 14px 34px rgba(16,24,40,.12);font-size:28px;line-height:1.4;letter-spacing:-.016em;color:#66707D;white-space:nowrap;overflow:hidden;text-overflow:ellipsis`);
      tl.fromTo(c, { opacity: 0, y: -260, rotation: a * 2.4 }, { opacity: 1, y: 0, rotation: a, duration: 0.5, ease: ease.glide }, at + i * 0.028);
    }
    h("", null, A, "position:absolute;left:0;right:0;top:0;height:330px;background:#E6E9ED");
    const big = "position:absolute;top:158px;font:600 168px/1.1 var(--sl-display);letter-spacing:-.055em;white-space:nowrap", tagA = h("sl-tag", esc(cfg.before.tag), A, "left:110px;background:#fff;color:#4A5461");
    h("", `${esc(cfg.before.value)}<span style="font-size:44px;letter-spacing:-.025em;font-weight:540;margin-left:26px">${esc(cfg.unit)}</span>`, A, big + ";left:104px;color:var(--sl-ink)");
    const tagB = h("sl-tag", esc(cfg.after.tag), B, "left:1040px;background:#fff;color:var(--sl-accent)");
    h("", `${esc(cfg.after.value)}<span style="font-size:44px;letter-spacing:-.025em;font-weight:540;margin-left:26px">${esc(cfg.unit)}</span>`, B, big + ";left:1034px;color:#fff");
    const rows = cfg.after.tickets.map(([who, text], i) => h("", `${avatar(who, i)}<div style="flex:1"><b style="display:block;font-weight:620;color:var(--sl-ink)">${esc(who)}</b>${esc(text)}</div><div style="width:52px;height:52px;border-radius:50%;background:#DDF6EB;color:#12805C;display:grid;place-items:center;padding:11px">${icon("check", 3)}</div>`, B, `position:absolute;left:1040px;top:${404 + i * 148}px;width:770px;height:128px;padding:0 32px;border-radius:32px;background:rgba(255,255,255,.96);display:flex;align-items:center;gap:22px;font-size:29px;line-height:1.36;letter-spacing:-.016em;color:var(--sl-quiet)`));
    tl.fromTo(rows, { x: 240, opacity: 0 }, { x: 0, opacity: 1, duration: 0.6, ease: ease.glide, stagger: 0.08 }, at + T.grab + 0.45);
    const grip = h("sl-grip", `<b>${icon("swap", 2.4)}</b>`, host), put = (x) => { grip.style.transform = `translateX(${x}px)`; B.style.clipPath = `inset(0 0 0 ${x}px)`; };
    drive(tl, at + 0.5, 0.5, (p) => put(lerp(2000, 1790, p)), ease.glide);
    drive(tl, at + T.grab, T.drag, (p) => put(lerp(1790, 960, p)), ease.swing, true);
    cursor(host).to(tl, at + 0.35, T.grab - 0.42, 1794, 566).click(tl, at + T.grab - 0.02).to(tl, at + T.grab, T.drag, 964, 566, 0).to(tl, at + T.grab + T.drag + 0.3, 0.8, 1010, 1170, 0.1);
    return { host };
  };

  /* 11. Proof wall: two rows of quotes rush in, slow to a drift, and leave room for the claim. */
  SL.proof = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, end), D = end - at; SL.ground(host, tl, at, end, cfg.ground || "white");
    const wall = h("sl-layer", null, host), Q = cfg.quotes, half = Math.ceil(Q.length / 2), CW = 690;
    [Q.slice(0, half), Q.slice(half)].forEach((qs, r) => {
      const row = h("sl-abs", null, wall, `top:${330 + r * 352}px`), n = qs.length;
      for (let i = 0; i < n * 3; i++) { const [q, who, role] = qs[i % n]; h("sl-quote", `<p>${esc(q)}</p><div class="who">${avatar(who, i % n + r * 2)}<div><b>${esc(who)}</b>${esc(role)}</div></div>`, row, `left:${(i - n) * CW}px;top:0;width:${CW - 32}px;height:320px`); }
      const dir = r ? -1 : 1, smear = blurFor(row), pos = (t) => dir * (1500 * Math.exp(-t * 5.2) - 62 * t) + (r ? -250 : 120);
      drive(tl, at, D, (p) => { const t = p * D; row.style.transform = `translateX(${pos(t)}px)`; smear(p > 0 && p < 1 ? (pos(t + 0.016) - pos(t - 0.016)) * 0.17 : 0, 0); });
    });
    if (cfg.title) speak(tl, phrase(host, cfg.title, { size: 104, y: 178 }), at + 0.22, 0.07);
    return { host, wall };
  };

  /* 12. Chevron wipe: three flat bands run ahead of the next scene. Works between any two scenes. */
  SL.chevrons = (stage, tl, at, dur, next) => {
    const cols = ["var(--sl-accent)", "var(--sl-ink)", "var(--sl-tint)"], tip = 420, w = 330, top = h("sl-layer", null, stage, "z-index:30;pointer-events:none;overflow:hidden"), shape = (l, r) => `polygon(${l}px 0,${r}px 0,${r + tip}px 540px,${r}px 1080px,${l}px 1080px,${l + tip}px 540px)`;
    const bands = cols.map((c) => h("sl-layer", null, top, `background:${c}`));
    drive(tl, at, dur, (p) => {
      const lead = lerp(-tip - 40, W + w * 3 + 60, p), on = p > 0 && p < 1;
      bands.forEach((b, i) => { const r = lead - i * w * (0.75 + 0.5 * p), l = r - w * (0.75 + 0.5 * p) - 2; b.style.clipPath = shape(l, r); b.style.visibility = on ? "inherit" : "hidden"; });
      const e = lead - 3 * w * (0.75 + 0.5 * p);
      next.style.clipPath = p >= 1 ? "none" : `polygon(-10px 0,${e}px 0,${e + tip}px 540px,${e}px 1080px,-10px 1080px)`;
    }, bez(0.5, 0.05, 0.35, 1));
  };

  /* 13. Closing lockup: the mark arrives huge, shrinks into place beside the name, and the button is pressed. */
  SL.cta = (stage, tl, at, cfg, end) => {
    const host = SL.scene(stage, tl, at, 0), T = { land: 0.984, tag: 1.2, button: 1.476, click: 2.46, ...(cfg.beats || {}) }; SL.ground(host, tl, at, end, cfg.ground || "blue");
    const line = h("sl-line", null, host, "top:238px;height:270px"), L = lockup(line, cfg.brand, 236, "white", true);
    drive(tl, at, T.land, (p) => { const q = ease.swing(clamp(p * 1.02)), k = 1 - q; L.mk.style.transform = `translate(${620 * k}px,${190 * k - 150 * Math.sin(q * Math.PI)}px) rotate(${-300 * k - 24 * p * k}deg) scale(${lerp(6.4, 1, Math.pow(q, 0.8))})`; fit(L.el, 236, L.el.offsetWidth, 1500); });
    rise(tl, L.nm.children, at + T.land - 0.24, 0.035, "0.5em", 0.55);
    rise(tl, h("sl-sub sl-white", esc(cfg.tagline), host, "top:538px;font-size:64px;font-weight:520;letter-spacing:-.03em"), at + T.tag, 0, 40, 0.6);
    const wrap = h("", null, host, "position:absolute;left:0;right:0;top:688px;display:flex;justify-content:center"), b = h("sl-cta", `<span>${esc(cfg.button)}</span>${icon("arrow", 2.4)}`, wrap, "position:relative");
    tl.fromTo(b, { opacity: 0, scale: 0.5, y: 60 }, { opacity: 1, scale: 1, y: 0, duration: 0.7, ease: ease.spring }, at + T.button);
    tl.to(b, { scale: 0.92, duration: 0.09 }, at + T.click - 0.06).to(b, { scale: 1.04, duration: 0.6, ease: ease.spring }, at + T.click + 0.05);
    cursor(host).to(tl, at + T.button + 0.05, T.click - T.button - 0.15, 1074, 772, 0.14).click(tl, at + T.click).to(tl, at + T.click + 0.5, 1.1, 1370, 930, 0.1);
    rise(tl, h("sl-sub sl-white", esc(cfg.url), host, "top:862px;font-size:44px;font-weight:560"), at + T.click + 0.12, 0, 30, 0.6);
    return { host };
  };

  /* ================= cuts between scenes ================= */
  /* whip: both scenes travel together, smeared */
  SL.whip = (tl, a, b, at, dur = 0.42, dir = -1, axis = "x") => {
    const L = dir * (axis === "x" ? W : H);
    move(tl, a, at, dur, { [axis]: 0 }, { [axis]: L }, ease.swing); move(tl, b, at, dur, { [axis]: -L }, { [axis]: 0 }, ease.swing);
  };
  /* push: fly through a point of scene a and arrive in scene b */
  SL.push = (tl, a, b, at, dur, x, y) => {
    tl.set(a, { transformOrigin: `${x}px ${y}px` }, 0);
    drive(tl, at, dur, (p) => { a.style.transform = p > 0 ? `scale(${Math.exp(1.7 * p)})` : "none"; a.style.opacity = 1 - clamp((p - 0.45) / 0.45); a.style.filter = p > 0 && p < 1 ? `blur(${(16 * p).toFixed(1)}px)` : "none"; }, ease.leave);
    drive(tl, at + dur * 0.55, dur, (p) => { b.style.opacity = clamp(p * 2.2); }, ease.glide);
  };
  /* flood: a disc grows from (x, y) until it is the next scene */
  SL.flood = (tl, b, at, dur, x, y, from = 0) => drive(tl, at, dur, (p) => { b.style.clipPath = p >= 1 ? "none" : `circle(${lerp(from, 2300, p)}px at ${x}px ${y}px)`; }, ease.swing);
})();
