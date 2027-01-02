/* On Your Marks player. A sports-campaign look: red room, bone-white cut-out people, huge slanted type, sparks that turn into a runner.
   One canvas, worked out from the time alone, so it seeks and renders cleanly. Wide (1920x1080) and upright (1080x1920) both work.

   OYM.run(stageElement, timeline, CONFIG)
   CONFIG.duration   seconds
   CONFIG.colors     { red, bone, black } as "#rrggbb"
   CONFIG.media      { name: "photo.webp" }                                    a photo, or a cut-out with a transparent background
                     { name: { src: "talk/####.webp", count: 120, fps: 30 } }  footage as numbered frames (frames.py makes them)
                     colour is fine, everything is turned into the theme's tones. Flat footage: add contrast: 0 to 1, light: 0 to 1
   CONFIG.captions   [{ end: 3, accent: 2, words: [["SAY", 1.0], ["IT", 1.2], ["LOUD", 1.4]] }]   each word shows at the second it is heard
   CONFIG.captionY   height of the last caption line, 0 to 1. 0.78 keeps clear of the buttons of Instagram and TikTok
   CONFIG.scenes     in order: { at: second it starts, type: "...", ...options }

   type      options
   photo     src, tone: "mono" | "ink" | "sun", x, y: point to keep in view (0 to 1), zoom: [from, to], dark: [from, to]
   speaker   cut, room, x: where the head goes (0 to 1), headX, headY: where the head is in the cut-out, size, zoom, dark
   behind    cut, words: ["BIG", "PLANS"], on: [second, second]                 two words on solid red behind the person
   beside    cut, room, lines: ["I WASN'T", "READY"], on, side: "left"          words next to the person, last line in red
   number    src, text: "1,000,000"                                            figures slam in one after the other
   words     words: ["NO", "ONE", "WAS."], on, accent: 2                       on black, nothing else. Cut the music here
   sparks    cut, points: [[x, y, light], ...]                                 a cloud of sparks becomes the person in `cut`
   over      cut, word, on                                                     the real person, one red word in front
   through   src, cut, word, on, wordY: height of the word, 0 to 1 (0.42)                                       a word between the place and the person
   launch    src, cut, words: ["GET", "STARTED"], on                           the person breaks out between two words
   every scene also takes: from: second the footage starts at, hit: 0 to 2 (camera shake, 0 = none), flash: false, fade: seconds to black at the end */
(() => {
  const HERE = new URL(".", document.currentScript.src).href;
  const { sin, cos, exp, min, max, abs, floor, PI } = Math;
  const clip = (v) => max(0, min(1, v)), smooth = (v) => ((v = clip(v)), v * v * (3 - 2 * v)), mix = (a, b, p) => a + (b - a) * p;
  const go = (t, a, b) => smooth((t - a) / (b - a)), out = (t, a, d = .17) => 1 - (1 - clip((t - a) / d)) ** 4;
  const rng = (s) => () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296);
  // Arabic (not in the original theme): the first word goes on the right, and short words are not stretched out of shape
  const AR = /[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]/, rtl = (list) => list.some((w) => AR.test(w));
  const order = (list) => { const o = list.map((_, i) => i); return rtl(list) ? o.reverse() : o; };   // word numbers, from left to right on screen
  const canvas = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };
  const HIT = { behind: 1, number: 1, launch: 1.5, sparks: 1, over: .9, through: .7, words: 0, speaker: .35, beside: .5, photo: .6 };

  function run(stage, tl, CONFIG) {
    const W = +stage.dataset.width || 1920, H = +stage.dataset.height || 1080, TALL = H > W, DUR = CONFIG.duration, Q = CONFIG.scale || max(1, min(2, window.devicePixelRatio || 1));   // Q: 2 draws everything at 4K (not in the original theme)
    const C = { red: "#ff4214", bone: "#ffefd5", black: "#0b0909", ...(CONFIG.colors || {}) };
    const view = canvas(W * Q, H * Q), main = view.getContext("2d"), buf = canvas(W * Q, H * Q), g = buf.getContext("2d"), tmp = canvas(W, H), x2 = tmp.getContext("2d");
    view.style.cssText = `position:absolute;left:0;top:0;width:${W}px;height:${H}px;display:block`; stage.prepend(view);
    let cur = 0, playing = false, rest = 0;

    // ---------- pictures, and the three tones
    const store = {}, M = CONFIG.media || {};
    function load(src, done) { const im = new Image(); im.onload = () => { done && done(im); draw(cur); }; im.onerror = () => console.warn("[on-your-marks] cannot load " + src); im.src = src; return im; }
    for (const k of Object.keys(M)) {
      const m = typeof M[k] === "string" ? { src: M[k] } : M[k], e = (store[k] = { ...m, baked: {} });
      if (m.count) e.frames = Array.from({ length: m.count }, (_, i) => load(m.src.replace(/#+/, (h) => String(i + (m.start || 0)).padStart(h.length, "0"))));
      else e.im = load(m.src);
    }
    function grade(im, tone, big, e = {}) {                                          // works on photos and cut-outs, and never reads pixels back, so file:// is fine
      const k = min(1, big / max(im.naturalWidth, im.naturalHeight)), w = Math.round(im.naturalWidth * k), h = Math.round(im.naturalHeight * k), c = canvas(w, h), q = c.getContext("2d");
      const op = (mode, fill, a = 1) => { q.globalCompositeOperation = mode; q.globalAlpha = a; if (typeof fill === "string") { q.fillStyle = fill; q.fillRect(0, 0, w, h); } else q.drawImage(fill, 0, 0, w, h); };
      op("source-over", im); op("saturation", "#808080");
      const grey = canvas(w, h); grey.getContext("2d").drawImage(c, 0, 0);
      op("soft-light", grey, .5); if (e.contrast) op("overlay", grey, clip(e.contrast)); if (e.light) op("color-dodge", `rgb(${[0, 0, 0].fill(Math.round(110 * clip(e.light)))})`);
      if (tone === "mono") op("multiply", C.bone);
      else { op("multiply", C.red); const hot = canvas(w, h), z = hot.getContext("2d"); z.drawImage(c, 0, 0); op("lighter", hot, .55);
        if (tone === "sun") { z.globalCompositeOperation = "source-over"; z.drawImage(grey, 0, 0); z.globalCompositeOperation = "multiply"; z.drawImage(grey, 0, 0); z.fillStyle = "#ffdca0"; z.fillRect(0, 0, w, h); op("screen", hot, .9); } }
      op("lighten", C.black); op("destination-in", im); return c;
    }
    function pic(name, tone, lt = 0, from = 0) {
      const e = store[name]; if (!e) throw new Error("[on-your-marks] no media called " + name);
      if (e.frames) { const im = e.frames[max(0, min(e.frames.length - 1, floor((from + lt) * (e.fps || 30) + 1e-4)))]; return im.complete && im.naturalWidth ? grade(im, tone, max(W, H) * Q, e) : null; }
      if (!e.im.complete || !e.im.naturalWidth) return null;
      return e.baked[tone] || (e.baked[tone] = grade(e.im, tone, 2200 * Q, e));
    }

    // ---------- drawing
    const fill = (col, a = 1) => { g.save(); g.globalAlpha = a; g.fillStyle = col; g.fillRect(0, 0, W, H); g.restore(); };
    function cover(im, { x = .5, y = .5, zoom = 1 }, ctx = g) { if (!im) return; const s = max(W / im.width, H / im.height) * zoom, w = im.width * s, h = im.height * s; ctx.drawImage(im, min(0, max(W - w, W / 2 - x * w)), min(0, max(H - h, H / 2 - y * h)), w, h); }
    function glow(x, y, w, h, col, a) { if (a < .01) return; g.save(); g.globalCompositeOperation = "screen"; g.globalAlpha = clip(a); g.translate(x, y); g.scale(w, h); const r = g.createRadialGradient(0, 0, 0, 0, 0, 1); r.addColorStop(0, col); r.addColorStop(.25, col + "99"); r.addColorStop(.56, col + "33"); r.addColorStop(1, col + "00"); g.fillStyle = r; g.fillRect(-1, -1, 2, 2); g.restore(); }
    function big(s, x, y, w, h, col) {                                       // fits the letters themselves, not their line box, into w by h
      g.save(); g.font = '200px "OYM Anton", Impact, sans-serif'; g.textBaseline = "alphabetic"; const ar = AR.test(s); g.textAlign = "left"; g.direction = ar ? "rtl" : "ltr"; const m = g.measureText(s), L = m.actualBoundingBoxLeft, R = m.actualBoundingBoxRight, A = m.actualBoundingBoxAscent, D = m.actualBoundingBoxDescent;
      g.translate(x, y); g.transform(1, 0, -.075, 1, 0, 0); let sx = w / (L + R), sy = h / (A + D); if (ar) { sx = min(sx, sy * 1.35); sy = min(sy, sx * 2.2); } g.scale(sx, sy); g.fillStyle = col; g.fillText(s, (L - R) / 2, (A - D) / 2); g.restore();
    }
    const share = (list, room, p) => { const n = list.map((s) => s.length ** p), t = n.reduce((a, b) => a + b, 0); return n.map((v) => (v / t) * room); };
    const when = (s, i, step = .2) => (s.on && s.on[i] !== undefined ? s.on[i] : s.at + i * step);
    function person(im, { h, x = .5, headX = .5, headY = .2, topAt, base = 1, zoom = 1, turn = 0, dx = 0, dy = 0, alpha = 1 }) {   // the head stays at x while the picture grows
      if (!im) return; const s = (h * H / im.height) * zoom, w = im.width * s, hh = im.height * s, px = x * W + dx, py = topAt !== undefined ? topAt * H : base * H - (1 - headY) * h * H;
      g.save(); g.globalAlpha = alpha; g.translate(px, py + dy); g.rotate(turn); g.drawImage(im, -headX * w, -headY * hh, w, hh); g.restore();
    }
    const pair = (v, d) => (Array.isArray(v) ? v : v === undefined ? d : [v, v]);
    function room(s, lt, d) {                                                // the place behind the speaker, in deep red
      cover(pic(s.room, "ink", lt, s.from), { x: .5, y: .5, zoom: 1.15 + .05 * lt / d }); const k = pair(s.dark, [.25, .25]), q = mix(k[0], k[1], smooth(lt / d)); fill("#0a0302", q);
      glow((s.x ?? .5) * W, H * .42, W * .42, H * .7, "#ff3a0c", .42 * (1 - q));
    }
    const look = (s, lt, d, z) => { const k = pair(s.zoom, z); return { h: (s.size || 1) * (TALL ? .66 : 1.02), x: s.x ?? .5, headX: s.headX ?? .5, headY: s.headY ?? .25, zoom: mix(k[0], k[1], out(lt, 0, d)) }; };

    const S = {
      photo(s, lt, d) { const z = pair(s.zoom, [1.06, 1.14]), k = pair(s.dark, [0, 0]); cover(pic(s.src, s.tone || "mono", lt, s.from), { x: s.x, y: s.y, zoom: mix(z[0], z[1], lt / d) }); fill("#050302", mix(k[0], k[1], lt / d)); },
      speaker(s, lt, d) { room(s, lt, d); person(pic(s.cut, "mono", lt, s.from), look(s, lt, d, [1.1, 1])); },
      behind(s, lt, d, t) {
        fill(C.red); g.save(); g.strokeStyle = "#ff7546"; g.lineWidth = 4; for (let j = 0; j < 5; j++) { g.beginPath(); g.moveTo(-300, H - 20 * j); g.lineTo(W + 200, H * .6 - j * 126); g.stroke(); } g.restore();
        const o = look(s, lt, d, [1.06, 1]), two = s.words.length === 2 && !TALL, hole = W * .1, ws = two ? [W * (o.x - .025) - hole / 2, W * (.975 - o.x) - hole / 2] : share(order(s.words).map((i) => s.words[i]), W * .95, .4); let x = W * .025;
        order(s.words).forEach((i, j) => { const q = s.words[i], a = when(s, i), v = out(t, a, .3); if (t >= a) { if (TALL) big(q, W / 2 + (i % 2 ? 1 : -1) * W * (1 - v), H * (.14 + .2 * i), W * .92, H * (.16 + .02 * v), C.black); else big(q, x + ws[j] / 2 + (j % 2 ? 1 : -1) * W * .36 * (1 - v), H * .47, ws[j] - 26, H * (.62 + .12 * v), C.black); } x += ws[j] + (two ? hole : 0); });
        person(pic(s.cut, "mono", lt, s.from), o);
      },
      beside(s, lt, d, t) {
        const right = s.side === "right", o = look({ ...s, x: s.x ?? (TALL ? .5 : right ? .3 : .68) }, lt, d, [1.2, 1.26]); if (TALL) o.topAt = .29; room({ ...s, x: o.x }, lt, d); person(pic(s.cut, "mono", lt, s.from), o);
        g.save(); const q = TALL ? g.createLinearGradient(0, H, 0, H * .45) : g.createLinearGradient(right ? W : 0, 0, right ? W * .46 : W * .54, 0); q.addColorStop(0, TALL ? "#090605" : "#090605e6"); if (TALL) q.addColorStop(.3, "#090605"); q.addColorStop(TALL ? .6 : .5, "#09060599"); q.addColorStop(1, "#09060500"); g.fillStyle = q; g.fillRect(0, 0, W, H); g.restore();
        s.lines.forEach((w, i) => { const a = when(s, i), v = out(t, a), n = s.lines.length, side = right ? 1 : -1, col = i === n - 1 ? C.red : C.bone; if (t < a) return;
          if (TALL) big(w, W / 2 + side * W * (1 - v), H * (.6 + .125 * i), W * .84, H * .108, col); else big(w, (right ? .81 : .19) * W + side * W * .3 * (1 - v), H * (.5 + (i - (n - 1) / 2) * .31), W * .285, H * .275, col); });
      },
      number(s, lt, d) {
        const a = out(lt, 0, .55); cover(pic(s.src, "ink", lt, s.from), { x: s.x, y: s.y, zoom: mix(2, 1.08, a) }); fill("#0a0505", .5);
        const ch = [...s.text], u = ch.map((c) => (/[.,]/.test(c) ? .34 : c === "1" ? .68 : 1)), tot = u.reduce((p, q) => p + q, 0), R = W * .9 * min(1, tot / (TALL ? 3.4 : 5)), h = min(H * .56, (R / tot) * 2.7), z = 1 - .03 * lt; let x = W / 2 - R / 2;
        ch.forEach((c, j) => { const w = (u[j] / tot) * R, dot = /[.,]/.test(c), v = out(lt, -.03 + j * .022), y = dot ? h * .44 : 0; big(c, W / 2 + (x + w / 2 - W / 2 - (dot ? .075 * y : 0)) * z, H * .46 + y * z + (j % 2 ? -1 : 1) * H * .8 * (1 - v), w * (dot ? .74 : .955) * z, h * (dot ? .28 : 1) * z, c === "." ? C.bone : C.bone); x += w; });
      },
      words(s, lt, d, t) {
        fill(C.black); const hot = s.accent ?? s.words.length - 1, gap = W * .05;
        if (TALL) { const n = s.words.length, h = min(H * .24, H * .8 / n); s.words.forEach((w, i) => { const a = when(s, i); if (t >= a) { const v = out(t, a); big(w, W / 2, H / 2 + (i - (n - 1) / 2) * h * 1.14 + H * .6 * (1 - v), W * .84, h * (1 - .03 * lt / d), i === hot ? C.red : C.bone); } }); return; }
        const o = order(s.words), ws = share(o.map((i) => s.words[i]), W * .92 - gap * (s.words.length - 1), .62); let x = W * .04; o.forEach((i, j) => { const w = s.words[i], a = when(s, i); if (t >= a) { const v = out(t, a); big(w, x + ws[j] / 2, H * .5 + H * .63 * (1 - v), ws[j], H * (.61 - .03 * lt / d), i === hot ? C.red : C.bone); } x += ws[j] + gap; });
      },
      sparks(s, lt, d) { sparks(s, lt, d); },
      over(s, lt, d, t) {
        const q = g.createLinearGradient(0, 0, 0, H); q.addColorStop(0, "#b9ad9a"); q.addColorStop(1, "#efe2ca"); g.fillStyle = q; g.fillRect(0, 0, W, H);
        person(pic(s.cut, "mono", lt, s.from), body(s, 1 + .16 * lt / d)); const a = when(s, 0);
        if (s.word && t >= a) { const v = out(t, a, .2), w = W * (TALL ? .86 : min(.8, .11 * s.word.length)); g.save(); g.shadowColor = "#0008"; g.shadowBlur = 40 * Q; big(s.word, W / 2, H * (TALL ? .76 : .78) + H * .3 * (1 - v), w * (1 - .02 * lt / d), H * (TALL ? .2 : .35), C.red); g.restore(); }
      },
      through(s, lt, d, t) {
        const z = pair(s.zoom, [1.16, 1.04]), v = { x: s.x, y: s.y, zoom: mix(z[0], z[1], smooth(lt / d)) }, a = when(s, 0); cover(pic(s.src, "ink", lt, s.from), v);
        if (t >= a) big(s.word, W / 2 + W * .7 * (1 - out(t, a, .24)), H * (s.wordY || .42), W * .9, H * (TALL ? .3 : .66), C.bone); cover(pic(s.cut, "mono", lt, s.from), v);
      },
      launch(s, lt, d, t) {
        if (s.src) { cover(pic(s.src, "ink", lt), { x: s.x, y: s.y, zoom: 1.3 - .1 * out(lt, 0, .6) }); fill(C.red, .55); } else fill(C.red);
        const a = out(t, when(s, 0), .24), b = out(t, when(s, 1, .05), .27), gap = W * .16, [l, n] = order(s.words), pa = l ? b : a, pb = l ? a : b, ws = share([s.words[l], s.words[n]], W * .93 - gap, .42), gx = W * .035 + ws[0] + gap / 2, h = H * (.65 + .14 * b);
        if (TALL) { big(s.words[0], W / 2 - W * (1 - a), H * .17, W * .9, H * .25, C.bone); big(s.words[1], W / 2 + W * (1 - b), H * .8, W * .9, H * .25, C.bone); }
        else { big(s.words[l], W * .035 + ws[0] / 2 - W * .36 * (1 - pa), H * .49, ws[0] - 10, h, C.bone); big(s.words[n], W * .965 - ws[1] / 2 + W * .36 * (1 - pb), H * .49, ws[1] - 10, h, C.bone); }
        const st = sin(lt * 15), P = { h: (s.size || 1) * (TALL ? .62 : .98), x: TALL ? .5 : gx / W, headX: s.headX ?? .5, headY: s.headY ?? .15, base: TALL ? .82 : 1, zoom: 1.12 - .16 * out(lt, 0, d), turn: .035 * st, dy: -10 * abs(cos(lt * 15)) };
        const ink = pic(s.cut, "ink", lt, s.from); for (let j = 3; j >= 1; j--) person(ink, { ...P, dx: -j * (26 + 60 * (1 - a)), dy: P.dy + j * 9, zoom: P.zoom * (1 + .02 * j), turn: .035 * sin((lt - j * .05) * 15), alpha: .34 - .08 * j });
        person(pic(s.cut, "mono", lt, s.from), P); const f = exp(-lt * 11); glow(W / 2, H / 2, W * .8, H, "#fd4004", .8 * f); glow(W / 2, H / 2, W * 1.4, 120, "#fff3b7", f);
      },
    };
    const body = (s, z = 1) => ({ h: (s.size || 1) * (TALL ? 1.5 : 1.9), x: s.x ?? .5, headX: s.headX ?? .5, headY: s.headY ?? .15, topAt: TALL ? .3 : .33, zoom: z });

    // ---------- sparks: every point of the person is thrown far away, then finds its place
    const SP = new Map();
    function sparks(s, lt, d) {
      const P = s.points || CONFIG.points || OYM.points, im = store[s.cut] && store[s.cut].im, p = lt / d, form = go(p, .04, .5), clear = go(p, .58, .96), near = go(p, .62, 1);
      if (!SP.has(s)) { const r = rng(83576); SP.set(s, { q: P.map(() => [r() ** 4, r() - .5, r() - .5, r(), .1 + r() ** 3 * 4, r() ** 5]), dust: Array.from({ length: 900 }, () => [r() * W, r() * H, r(), r() ** 6]), arcs: Array.from({ length: 90 }, () => [r(), r() * 6.283, r() - .5, r() ** 6]) }); }
      const { q, dust, arcs } = SP.get(s), B = body(s), asp = im && im.naturalWidth ? im.naturalWidth / im.naturalHeight : .75, hh = B.h * H;
      const far = TALL ? .62 : .5, size = mix(H * far * (1 + .5 * (1 - go(p, .02, .3))), hh, near), cy = mix(.5, B.headY, near), ty = mix(H * .47, B.topAt * H, near), cx = B.headX;
      const chaos = (1 - form) * .95 + .2 * (1 - clear), yaw = 1.32 * (1 - form) - .3 * sin(3 * lt) * (1 - clear), turn = cos(yaw), depth = sin(yaw), u = H / 1080;
      fill("#070303"); g.save(); g.globalCompositeOperation = "lighter"; g.lineCap = "round";
      const pen = [new Path2D(), new Path2D(), new Path2D()], t = lt;
      const live = playing ? 3 : 1;                                             // playing in the browser: a third of the sparks, a little thicker
      for (let i = 0; i < P.length; i += live) {
        const [nx, ny, l] = P[i], [a, b, c, e, w, sm] = q[i], dx = (nx - cx) * asp, dy = ny - cy, Y = ny * 960, X = nx * 540, ph = sin(Y * .034 - t * 5) + cos(X * .045 + t * 2.5), k = chaos * (a * 1.9 + .11), lat = sin(.013 * Y + t * 3.7 + cos(X * .028 - t) * 2);
        const x = W * B.x + (dx * turn + depth * (.06 * ph + b * .065)) * size + k * (240 * lat + 140 * ph + b * 58) * u * 1.5, y = ty + dy * size + k * (91 * cos(t * 2 + X * .024) + 37 * ph + c * 63) * u * 1.5;
        const v = (chaos * (8 + 14 * a) + sm * 40 * (1 - clear)) * u, an = ph * 1.2 + 3.6 * t + dy * 10, n = l * w; (n > 1.5 ? pen[2] : n > .45 ? pen[1] : pen[0]).moveTo(x, y); (n > 1.5 ? pen[2] : n > .45 ? pen[1] : pen[0]).lineTo(x + v * cos(an) + .8, y + v * sin(an));
      }
      const gw = (1 + 1.5 * near) * u * (live > 1 ? 1.55 : 1); [["#b8220a", 1.3, .34], ["#ff4c10", 1.5, .46], ["#ffa850", 1.7, .62]].forEach(([c, w, a], i) => { g.strokeStyle = c; g.lineWidth = w * gw; g.globalAlpha = a * (.62 + .5 * near); g.stroke(pen[i]); });
      g.lineWidth = 1.2 * u; for (const [r, o, y, e] of arcs) { const A = (1 - clear) * (.05 + .5 * e); if (A < .02) continue; g.globalAlpha = A; g.strokeStyle = "#ff4a12"; g.beginPath(); for (let j = 0; j <= 22; j++) { const l = o + t * (.3 + r * .5) + j / 28, sc = (.28 + chaos) * (.8 + r) * u, px = W * B.x + sc * (430 * cos(l) + 170 * sin(l * 3 + y * 3 + t * 2)), py = H * .48 + y * H * (.5 + chaos * .5) + sc * (170 * sin(l * 2) + 80 * cos(l * 3 + t)); j ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke(); }
      g.fillStyle = "#ff6a1e"; for (const [x, y, a, l] of dust) { g.globalAlpha = .12 + .6 * l; g.fillRect((x + t * a * 139) % W, ((y - t * 81 * a) % H + H) % H, 1.6 * u + 2 * l, 1.6 * u); }
      g.restore();
      for (const [k, a] of [[6, .34], [18, .34], [48, .3]]) { const w = Math.ceil(W / k), h = Math.ceil(H / k); x2.globalCompositeOperation = "copy"; x2.drawImage(buf, 0, 0, w, h); g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = a; g.imageSmoothingQuality = "high"; g.drawImage(tmp, 0, 0, w, h, 0, 0, W, H); g.restore(); }
      const show = go(p, .9, 1); if (show > 0) person(pic(s.cut, "mono"), { ...B, alpha: show });
    }

    // ---------- what sits on top of every shot
    const list = CONFIG.scenes.map((s, i, a) => ({ ...s, end: a[i + 1] ? a[i + 1].at : DUR })); list.forEach((s) => { if (!S[s.type]) throw new Error("[on-your-marks] unknown scene type: " + s.type); });
    const noise = [1, 2, 3].map((n) => { const c = canvas(512, 512), q = c.getContext("2d"), p = q.createImageData(512, 512), r = rng(n * 991); for (let i = 0; i < p.data.length; i += 4) { const v = 128 + (r() + r() + r() - 1.5) * 92; p.data[i] = p.data[i + 1] = p.data[i + 2] = v; p.data[i + 3] = 255; } q.putImageData(p, 0, 0); return c; });
    function caption(q, t) {
      const size = (CONFIG.captionSize || 104) * (TALL ? .94 : 1), gap = size * .25; g.save(); g.font = `${size}px "OYM Anton", Impact, sans-serif`; g.textBaseline = "alphabetic"; const ar = rtl(q.words.map((e) => e[0])), rows = [[]]; g.textAlign = "left"; g.direction = ar ? "rtl" : "ltr"; let w = 0;
      q.words.forEach(([s, a], i) => { const n = g.measureText(s).width; if (w + n > W * .86 && w) { rows.push([]); w = 0; } rows[rows.length - 1].push({ s, a, n, i }); w += n + gap; });
      const y0 = H * (CONFIG.captionY || (TALL ? .84 : .89)), sh = g.createLinearGradient(0, H * .68, 0, H); sh.addColorStop(0, "#08050400"); sh.addColorStop(1, "#080504b8"); g.fillStyle = sh; g.fillRect(0, H * .68, W, H * .32);
      rows.forEach((r, k) => { if (ar) r.reverse(); let x = W / 2 - (r.reduce((p, e) => p + e.n + gap, 0) - gap) / 2; const y = y0 + (k - rows.length + 1) * size * 1.16;
        for (const e of r) { if (t >= e.a) { const v = out(t, e.a - .03); g.save(); g.globalAlpha = v; g.translate(x, y + 26 * (1 - v)); g.transform(1, 0, -.075, 1, 0, 0); g.shadowColor = "#000a"; g.shadowBlur = 14 * Q; g.fillStyle = q.accent === e.i ? C.red : C.bone; g.fillText(e.s, 0, 0); g.restore(); } x += e.n + gap; } });
      g.restore();
    }
    function draw(t, still) {
      playing = !!window.hfp && !window.__renderTl && !still && t > cur && t - cur < .4; clearTimeout(rest); if (playing) rest = setTimeout(() => draw(cur, true), 500);
      cur = t; t = max(0, min(DUR - 1e-4, t)); let i = 0; while (i < list.length - 1 && t >= list[i + 1].at - 1e-4) i++; const s = list[i], lt = max(0, t - s.at), d = s.end - s.at, fr = floor(t * 30 + 1e-3);
      g.setTransform(Q, 0, 0, Q, 0, 0); g.globalAlpha = 1; fill(C.black); S[s.type](s, lt, d, t);
      if (s.flash !== false && s.type !== "words") { const side = i % 2 ? W : 0, k = exp(-lt * 13) * .75; glow(side, H * .6, W * 1.1, H * 1.3, "#ff621a", k); glow(side, H * .5, W * .19, H * 1.2, "#ffca80", k * .8); }
      for (const q of CONFIG.captions || []) if (t >= q.words[0][1] && t < q.end) caption(q, t);
      if (s.fade) fill("#000000", go(t, s.end - s.fade, s.end - .05));
      const h = (s.hit ?? HIT[s.type]) * exp(-lt * 12.5), z = 1 + .035 * h; main.setTransform(Q, 0, 0, Q, 0, 0); main.globalCompositeOperation = "source-over"; main.globalAlpha = 1;
      main.drawImage(buf, W / 2 - W * z / 2 + sin(fr * 2.7) * 9 * h, H / 2 - H * z / 2 + cos(fr * 3.9) * 9 * h, W * z, H * z);
      const v = main.createRadialGradient(W / 2, H / 2, min(W, H) * .35, W / 2, H / 2, max(W, H) * .62); v.addColorStop(0, "#0000"); v.addColorStop(1, "#0006"); main.fillStyle = v; main.fillRect(0, 0, W, H);
      main.globalCompositeOperation = "overlay"; main.globalAlpha = CONFIG.grain ?? .3; const n = noise[fr % 3], r = rng(fr * 33 + 37), ox = -floor(r() * 512), oy = -floor(r() * 512); for (let y = oy; y < H; y += 512) for (let x = ox; x < W; x += 512) main.drawImage(n, x, y); main.globalCompositeOperation = "source-over"; main.globalAlpha = 1;
    }
    Promise.all([document.fonts.load('200px "OYM Anton"'), document.fonts.load('200px "OYM Anton"', "\u0627")]).then(() => draw(cur), () => {});
    const clock = { v: 0, get t() { return this.v; }, set t(x) { this.v = x; draw(x); } };
    tl.fromTo(clock, { t: 0 }, { t: DUR, duration: DUR, ease: "none" }, 0); draw(0);
  }
  const OYM = (window.OYM = { run, here: HERE, points: [] });
})();
