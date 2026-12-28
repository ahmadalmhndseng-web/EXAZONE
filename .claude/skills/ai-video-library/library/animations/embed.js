/* Library live player: plays a HyperFrames composition straight from its index.html (no MP4, no server).
   Adapted from theaimd/studio/player.js, without the transport bar, for embedding in an <iframe>.
   Hash params: #a=<start s>&b=<end s>   loop only that stretch (default: whole composition)
                &play=0                   start paused     &sound=1   start with sound
                &loop=0                   stop at the end instead of looping
   Parent page control: postMessage({hfp:"play"|"pause"|"mute"|"unmute"|"seek"|"rate"|"loop"|"cutout"|"source", t, v})
     cutout v=true hides the stand-in footage and full-frame fills, so the page behind the iframe shows through
   Tells the parent: {hfp:"ready", duration, a, b, width, height, tweens:[[start, length], ...]}, {hfp:"time", t}, {hfp:"state", playing, t},
     {hfp:"key", key} for keys pressed in the frame, and {hfp:"source", text} */
(() => {
  /* Skip Cloudflare Web Analytics inside embedded preview iframes so auto-playing/hovered pieces don't inflate page views. */
  if (parent !== window) window.__cfBeacon = { load: "single" };
  const root = document.querySelector("[data-composition-id]");
  if (!root) return console.warn("[embed] no [data-composition-id] root");
  const compId = root.dataset.compositionId;
  const W = +root.dataset.width || 1080, H = +root.dataset.height || 1920;
  root.style.width = W + "px"; root.style.height = H + "px";

  const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  const css = document.createElement("style");
  css.textContent = `html,body{margin:0!important;height:100%;overflow:hidden!important;background:#000!important}
    #lv-stage{position:fixed;left:0;top:0;transform-origin:0 0;overflow:hidden}
    html.lv-cutout,html.lv-cutout body,html.lv-cutout #lv-stage{background:transparent!important}
    html.lv-cutout .lv-fill,html.lv-cutout .lv-fill::before,html.lv-cutout .lv-fill::after{background:none!important;box-shadow:none!important;backdrop-filter:none!important}
    html.lv-cutout .lv-plate{visibility:hidden!important}`;
  document.head.appendChild(css);
  const stage = document.createElement("div");
  stage.id = "lv-stage"; stage.style.width = W + "px"; stage.style.height = H + "px";
  root.parentNode.insertBefore(stage, root); stage.appendChild(root);
  const fit = () => {
    const s = (q.fit === "cover" ? Math.max : Math.min)(innerWidth / W, innerHeight / H);
    stage.style.transform = `scale(${s})`;
    stage.style.left = Math.round((innerWidth - W * s) / 2) + "px";
    stage.style.top = Math.round((innerHeight - H * s) / 2) + "px";
  };
  addEventListener("resize", fit); fit();

  const num = (v, d) => (v === undefined || v === "" || isNaN(+v) ? d : +v);
  const timed = [...root.querySelectorAll("[data-start]")]
    .filter((el) => !el.hasAttribute("data-composition-id"))
    .map((el) => {
      const tag = el.tagName, media = tag === "AUDIO" || tag === "VIDEO";
      if (media) {
        el.preload = "metadata"; el.pause(); el.removeAttribute("autoplay");
        if (tag === "VIDEO") el.addEventListener("error", () => { el.style.opacity = "0"; }, { once: true });
      }
      return {
        el, media, tag,
        start: num(el.dataset.start, 0),
        dur: el.dataset.duration !== undefined ? num(el.dataset.duration, Infinity) : (tag === "IMG" ? 3 : Infinity),
        ms: num(el.dataset.mediaStart, 0), pr: num(el.dataset.playbackRate, 1),
        vol: Math.max(0, Math.min(1, num(el.dataset.volume, 1))), hidden: el.hasAttribute("data-hidden"),
      };
    });
  timed.filter((m) => m.media && m.dur === Infinity).forEach((m) => {
    const set = () => { if (isFinite(m.el.duration)) m.dur = (m.el.duration - m.ms) / m.pr; };
    m.el.addEventListener("loadedmetadata", set); set();
  });

  let tl = null, dur = num(root.dataset.duration, 0), t = 0, playing = false, rate = 1, looping = q.loop !== "0", muted = q.sound !== "1", last = 0, lastSeek = -1;
  let A = 0, B = 0;
  const syncMedia = () => {
    for (const m of timed) {
      const inWin = !m.hidden && t >= m.start && t < m.start + m.dur;
      if (m.tag !== "AUDIO") m.el.style.visibility = inWin ? "" : "hidden";
      if (!m.media) continue;
      const el = m.el;
      if (!inWin) { if (!el.paused) el.pause(); continue; }
      const local = (t - m.start) * m.pr + m.ms;
      el.volume = m.vol; el.muted = muted;
      if (playing) {
        el.playbackRate = m.pr * rate;
        if (el.paused) { el.currentTime = local; el.play().catch(() => {}); }
        else if (Math.abs(el.currentTime - local) > 0.25) el.currentTime = local;
      } else {
        if (!el.paused) el.pause();
        if (Math.abs(el.currentTime - local) > 0.02) el.currentTime = local;
      }
    }
  };
  const draw = () => { if (tl && t !== lastSeek) { tl.seek(t, false); lastSeek = t; } syncMedia(); };
  const post = (m) => { try { parent !== window && parent.postMessage(Object.assign({ hfp: "" }, m), "*"); } catch {} };
  let lastPost = 0;
  const loop = (now) => {
    if (playing) {
      t += (now - last) / 1000 * rate;
      if (t >= B) {
        if (looping) { t = A; for (const m of timed) if (m.media && !m.el.paused) m.el.pause(); }
        else { t = B; pause(); }
      }
      if (now - lastPost > 50) { post({ hfp: "time", t }); lastPost = now; }
    }
    if (cutout && now - lastCut > 300) { findPlates(); lastCut = now; }
    last = now; draw(); requestAnimationFrame(loop);
  };
  const play = () => { if (!tl) return; if (!looping && t >= B - 0.01) t = A; playing = true; last = performance.now(); post({ hfp: "state", playing: true, t }); };
  const pause = () => { playing = false; for (const m of timed) if (m.media && !m.el.paused) m.el.pause(); post({ hfp: "state", playing: false, t }); };
  const seek = (s) => { t = Math.max(0, Math.min(dur, s)); if (playing) for (const m of timed) if (m.media) m.el.pause(); draw(); post({ hfp: "time", t }); };
  const setMuted = (v) => { muted = v; draw(); };
  stage.onclick = () => (playing ? pause() : play());
  addEventListener("message", (e) => {
    const d = e.data || {};
    if (d.hfp === "play") play(); else if (d.hfp === "pause") pause();
    else if (d.hfp === "mute") setMuted(true); else if (d.hfp === "unmute") setMuted(false);
    else if (d.hfp === "seek") seek(+d.t || 0);
  });

  /* Cutout view: footage stand-ins and anything that fills the whole frame are hidden, the moving piece stays. */
  let cutout = false, lastCut = 0;
  const PLATES = "[data-speaker],[data-room],[data-subject],.photo,canvas#bg,img[src*='/presenter-'],img[src*='/speaker-']";
  const findPlates = () => {
    const box = stage.getBoundingClientRect(), area = box.width * box.height;
    if (!area) return;
    root.querySelectorAll(PLATES).forEach((el) => el.classList.add("lv-plate"));
    for (const el of [root, ...root.querySelectorAll("*")]) {
      if (el.namespaceURI !== "http://www.w3.org/1999/xhtml" || el.classList.contains("lv-fill") || el.classList.contains("lv-plate")) continue;
      const b = el.getBoundingClientRect();
      const w = Math.min(b.right, box.right) - Math.max(b.left, box.left), h = Math.min(b.bottom, box.bottom) - Math.max(b.top, box.top);
      if (el !== root && (w <= 0 || h <= 0 || w * h < area * 0.82) && !(el.childElementCount === 0 && !el.textContent && w > box.width * 0.94 && h > box.height * 0.2 && getComputedStyle(el).backgroundImage.includes("gradient"))) continue;
      el.classList.add(el.tagName === "IMG" || el.tagName === "VIDEO" ? "lv-plate" : "lv-fill");
    }
  };
  const setCutout = (v) => { cutout = v; document.documentElement.classList.toggle("lv-cutout", v); if (v) findPlates(); };

  /* Start and length of every tween, so the parent page can draw the timeline. */
  const listTweens = () => {
    try {
      return tl.getChildren(true, true, false).filter((w) => w.duration() > 0.01).slice(0, 600).map((w) => {
        let s = w.startTime(), d = w.totalDuration() / (w.timeScale() || 1);
        for (let p = w.parent; p && p !== tl; p = p.parent) { const k = p.timeScale() || 1; s = p.startTime() + s / k; d /= k; }
        return [+s.toFixed(3), +Math.min(d, dur).toFixed(3)];
      });
    } catch { return []; }
  };
  addEventListener("message", (e) => {
    const d = e.data || {};
    if (d.hfp === "rate") rate = Math.max(0.05, Math.min(4, +d.v || 1));
    else if (d.hfp === "loop") looping = !!d.v;
    else if (d.hfp === "cutout") setCutout(!!d.v);
    else if (d.hfp === "source") post({ hfp: "source", text: [...document.scripts].filter((x) => !x.src).map((x) => x.textContent.trim()).join("\n\n") });
  });
  addEventListener("keydown", (e) => { if (parent !== window && !e.ctrlKey && !e.metaKey && !e.altKey) { if (e.key === " ") e.preventDefault(); post({ hfp: "key", key: e.key }); } });

  const started = performance.now();
  const wait = () => {
    const found = (window.__timelines || {})[compId];
    if (found) {
      tl = found; tl.pause();
      if (!dur) dur = tl.duration();
      A = Math.max(0, num(q.a, 0)); B = Math.min(dur, num(q.b, dur)); if (B <= A) B = dur;
      t = A; tl.seek(0.001, false); tl.seek(t, false); lastSeek = t;
      window.hfp = { play, pause, seek, setMuted, get t() { return t; }, get duration() { return dur; } };
      document.documentElement.dataset.hfpReady = "1";
      post({ hfp: "ready", duration: dur, a: A, b: B, width: W, height: H, tweens: listTweens() });
      if (q.play !== "0") play();
      requestAnimationFrame(loop);
      return;
    }
    if (performance.now() - started > 15000) return post({ hfp: "error", msg: "no timeline" });
    setTimeout(wait, 50);
  };
  wait();
})();
