/* Transfusion player. The 3D shots are finished frames without any words (assets/frames/<name>.js, 30 per second); everything you read is live HTML.
   Every picture is worked out from the time alone, so it seeks and renders cleanly.

   TF.run(stageElement, timeline, CONFIG)
   CONFIG.duration in seconds
   CONFIG.shots, in order:
     { t: 0, seq: "drop", from: 0, to: 57 }   a 3D shot from second t. The last frame holds if the shot is longer
     { t: 3, seq: null }                      plain near-black
     shade: "left" | "top"                    darkens that side so words stay readable. shadeIn: 2.5 waits until this second of the shot
   CONFIG.lines: { text, x, y, size, at, out }  x, y = where the baseline starts, in 1920x1080 pixels
     font: "m" big sans (default) | "a" poster caps     align: 0 left (default) | 0.5 middle | 1 right
     color: any CSS color      cut: true  the whole line is there at once with a small bump, for one-word cuts
     grow: true  swells and fades as it leaves     fade: 0.14  fades out over the last seconds     narrow: 0.68  squeezes the letters     track: -0.035  letter spacing in em
   CONFIG.knobs: { x, y, at, out, rows: [["roughness:", "0.90", "0.06", 0.5]] }   name, value before, value after, second it changes
   CONFIG.steps: { x, y, at, out, rows: [["kick", "x...x...x...x..."]], beat: 0.125 }   16-step pattern with a running play head
   CONFIG.clock: { at, x, y, size, values: [["0.0 s", 1], ["0.1 s", 1.04], ["0.2 s", 1.12]] }
   CONFIG.source: { at, out, code: [lines], over: "This whole film is", under: "lines of code." }   scrolls the code and counts it */
(() => {
  const HERE = new URL(".", document.currentScript.src).href, FPS = 30, W = 1920, H = 1080;
  const one = (x) => Math.min(1, Math.max(0, x)), part = (t, a, d) => one((t - a) / d), expo = (u) => (u >= 1 ? 1 : 1 - Math.exp(-6.9 * u));
  const soft = (u) => u * u * u * (u * (u * 6 - 15) + 10);
  const TOP = { m: .885, a: .9236 };                                   // baseline from the top of a line-height 1 box, per font
  const el = (tag, cls, to) => { const e = document.createElement(tag); if (cls) e.className = cls; if (to) to.appendChild(e); return e; };
  const show = (e, on) => { e.style.visibility = on ? "visible" : "hidden"; };

  function run(stage, tl, C) {
    const cv = el("canvas", "", stage), g = cv.getContext("2d"), store = el("div", "tf-frames", stage), F = {}, D = C.duration;
    cv.width = W; cv.height = H;
    const SH = C.shots.map((s, i) => ({ ...s, end: C.shots[i + 1] ? C.shots[i + 1].t : D }));
    let want = null, shown = null;
    const paint = (m) => { want = m; if (m && m !== shown && m.complete && m.naturalWidth) { g.imageSmoothingQuality = "high"; g.drawImage(m, 0, 0, W, H); shown = m; } };
    for (const n of new Set(SH.map((s) => s.seq).filter(Boolean))) {
      const d = (window.TF_FRAMES || {})[n]; if (!d) { console.warn("[transfusion] load assets/frames/" + n + ".js first"); continue; }
      const used = new Set(); SH.filter((s) => s.seq === n).forEach((s) => { for (let k = s.from || 0; k <= Math.min(s.to ?? 1e9, d.length - 1); k++) used.add(k); });
      F[n] = d.map((b, k) => { if (!used.has(k)) return null; const m = el("img", "", store); m.onload = () => { if (want === m) { shown = null; paint(m); } }; m.src = "data:image/avif;base64," + b; return m; });
    }
    const left = el("div", "tf-shade", stage), top = el("div", "tf-top", stage);
    // eased stops, so the dark side has no visible edge
    const fade = (dir, len, hold) => `linear-gradient(${dir}, ${Array.from({ length: 17 }, (_, i) => { const u = i / 16; return `rgba(10,5,6,${(.95 * (1 - soft(one((u - hold) / (1 - hold))))).toFixed(3)}) ${(u * len).toFixed(0)}px`; }).join(",")})`;
    left.style.background = fade("90deg", 1560, .18); top.style.background = fade("180deg", 660, .55);

    const LN = (C.lines || []).map((l) => {
      const f = l.font || "m", e = el("div", "tf-line tf-" + f, stage); e.style.fontSize = l.size + "px"; e.style.color = l.color || "";
      e.style.letterSpacing = (l.track ?? (f === "a" ? (l.narrow ? .056 : 0) : l.size >= 100 ? -.035 : l.size >= 70 ? -.03 : l.size >= 50 ? -.02 : -.01)) + "em";   // small words need more air
      const ch = [...l.text].map((c) => { const s = el("span", "", e); s.textContent = c; return s; });
      return { ...l, e, ch, f, out: l.out ?? D + 1, align: l.align ?? 0 };
    });
    const line = (l, t) => {
      const on = t >= l.at - 1e-6 && t < l.out - 1e-6; show(l.e, on); if (!on) return;
      const d = t - l.at, go = l.grow ? part(t, l.out - .2, .2) : 0, s = (l.cut ? 1 + .07 * Math.exp(-16 * d) : 1) * (1 + 1.2 * go ** 3);
      l.e.style.opacity = l.fade ? 1 - part(t, l.out - l.fade, l.fade) : 1 - go;
      l.e.style.transformOrigin = `${l.align * 100}% ${TOP[l.f] * 100}%`;
      l.e.style.transform = `translate(${l.x}px,${l.y - TOP[l.f] * l.size}px) translateX(${-l.align * 100}%) scale(${s.toFixed(4)}) scaleX(${l.narrow || 1})`;
      l.ch.forEach((c, i) => {                                          // letters rise from half their height and straighten, 14 ms apart
        const u = l.cut ? 1 : expo(part(d, i * .014, .34));
        c.style.transform = u < 1 ? `translateY(${(l.size * .55 * (1 - u)).toFixed(2)}px) rotate(${(5.7 * (1 - u)).toFixed(2)}deg)` : "none"; c.style.opacity = one(u * 2.4);
      });
    };

    const KN = [].concat(C.knobs || []).map((k) => ({ ...k, els: k.rows.map((r, i) => {
      const e = el("div", "tf-mono", stage); e.style.left = k.x + "px"; e.style.top = k.y + i * 78 + "px";
      const n = el("b", "", e); n.textContent = r[0].padEnd(11); const v = el("i", "", e); return { e, v, r };
    }) }));
    const knobs = (k, t) => k.els.forEach(({ e, v, r }) => {
      const on = t >= (k.at || 0) && t < (k.out ?? D + 1); show(e, on); if (!on) return;
      const did = t >= r[3]; v.textContent = did ? r[2] : r[1];
      v.style.background = `rgba(214,14,30,${did ? one(1.3 * Math.exp(-3.2 * (t - r[3]))).toFixed(3) : 0})`;
    });

    const ST = [].concat(C.steps || []).map((s) => ({ ...s, els: s.rows.map((r, i) => {
      const w = 28.8, now = el("div", "tf-now", stage), e = el("div", "tf-mono", stage); e.style.cssText = `left:${s.x}px;top:${s.y + i * 60}px;font-size:48px;line-height:60px`;
      now.style.cssText = `top:${s.y + i * 60}px;width:${w}px;height:60px`; const n = el("b", "", e); n.textContent = r[0].padEnd(5); e.append(r[1]); return { e, now, r, w };
    }) }));
    const steps = (s, t) => s.els.forEach(({ e, now, r, w }) => {
      const on = t >= s.at && t < (s.out ?? D + 1); show(e, on); show(now, on); if (!on) return;
      const k = Math.min(r[1].length - 1, Math.floor((t - s.at) / (s.beat || .125) + 1e-4));
      now.style.left = s.x + (5 + k) * w + "px"; now.style.opacity = r[1][k] !== "." ? .62 : .22;
    });

    const CK = C.clock && (() => { const e = el("div", "tf-line tf-a", stage); e.style.fontSize = C.clock.size + "px"; e.style.transformOrigin = "0 92%"; return e; })();
    const clock2 = (t) => {
      const c = C.clock, on = t >= c.at && t < (c.out ?? D + 1); show(CK, on); if (!on) return;
      const v = c.values.filter((x) => x[1] <= t + 1e-6).pop() || c.values[0], last = c.values[c.values.length - 1][1];
      CK.textContent = v[0]; const s = t >= last ? 1 + .1 * Math.exp(-8 * (t - last)) : 1;
      CK.style.transform = `translate(${c.x}px,${c.y - TOP.a * c.size}px) scale(${s.toFixed(4)})`;
    };

    const SR = C.source && (() => {
      const box = el("div", "tf-source", stage), rows = Array.from({ length: 34 }, () => el("p", "", box)); el("div", "tf-plate", box);
      const put = (txt, y, size, f) => { const e = el("div", "tf-line tf-" + f, box); e.style.cssText = `font-size:${size}px;${f === "m" ? "letter-spacing:-.03em;" : ""}visibility:inherit;left:960px;top:${y - TOP[f] * size}px;transform:translateX(-50%)`; e.textContent = txt; return e; };
      put(C.source.over, 410, 80, "m"); put(C.source.under, 742, 80, "m"); return { box, rows, n: put("", 642, 240, "a") };
    })();
    const source = (t) => {
      const c = C.source, on = t >= c.at && t < (c.out ?? D + 1); show(SR.box, on); if (!on) return;
      const u = soft(part(t, c.at, 1.45)), n = c.code.length, at = u * (n - 29), k0 = Math.floor(at), dim = .86 * (1 - .72 * soft(part(t, c.at + 1.05, .3)));
      SR.rows.forEach((p, i) => {
        const s = c.code[k0 + i] ?? ""; p.textContent = s; p.style.top = (i - (at - k0)) * 34 - 8 + "px"; p.style.opacity = dim;
        p.style.color = s.startsWith("//") ? "var(--tf-ash)" : /^(p|name|import|def|export)/.test(s) ? "var(--tf-red)" : "";
      });
      SR.n.textContent = Math.floor(n * one(u * 1.02)).toLocaleString("en-US");
    };

    const draw = (t) => {
      const s = SH.filter((x) => x.t <= t + 1e-6).pop() || SH[0], d = t - s.t;
      show(cv, !!s.seq);
      if (s.seq && F[s.seq]) { const a = s.from || 0, b = Math.min(s.to ?? 1e9, F[s.seq].length - 1); paint(F[s.seq][Math.min(b, a + Math.floor(d * FPS + 1e-3))]); }
      const k = s.shade ? (s.shadeIn ? soft(part(d, s.shadeIn, .13)) : 1) : 0;
      left.style.opacity = s.shade === "left" ? k : 0; top.style.opacity = s.shade === "top" ? k : 0;
      LN.forEach((l) => line(l, t)); KN.forEach((x) => knobs(x, t)); ST.forEach((x) => steps(x, t)); if (CK) clock2(t); if (SR) source(t);
    };
    const time = { v: 0, get t() { return this.v; }, set t(x) { this.v = x; draw(x); } };
    tl.fromTo(time, { t: 0 }, { t: D, duration: D, ease: "none" }, 0); draw(0);
  }
  window.TF = { run, here: HERE };
})();
