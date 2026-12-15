// Plays a HyperFrames project's own timeline in headless Chromium and records where readable text is, over time.
// Usage: node probe_layout.cjs <job.json> <out.json>
// job: {index: "<abs path to index.html>", step: 0.1, width, height}
// Output: {ok, duration, samples: [{t, blocks: [{id, text, words, x, y, w, h, o}]}]}
// A "block" is the nearest non-inline element above a piece of text (a caption chunk, a headline split into chars, ...).
const fs = require("fs");
let chromium;
try { ({ chromium } = require("playwright")); } catch (e) { console.error("NO_PLAYWRIGHT"); process.exit(3); }

const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const http = require("http");
const path = require("path");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".ttf": "font/ttf", ".woff2": "font/woff2", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml",
  ".webp": "image/webp", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".mp4": "video/mp4", ".glb": "model/gltf-binary", ".gltf": "model/gltf+json",
  ".bin": "application/octet-stream" };

// Serve the project over http (ES modules such as three.js do not load from file://), loopback only.
function serve(root) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const rel = decodeURIComponent(new URL(req.url, "http://x").pathname);
      const f = path.resolve(root, "." + rel);
      if (!f.startsWith(path.resolve(root)) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
      res.writeHead(200, { "Content-Type": TYPES[path.extname(f).toLowerCase()] || "application/octet-stream" });
      fs.createReadStream(f).pipe(res);
    });
    srv.listen(0, "127.0.0.1", () => resolve(srv));
  });
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: job.width, height: job.height } });
  const srv = await serve(path.dirname(job.index));
  await page.goto(`http://127.0.0.1:${srv.address().port}/${path.basename(job.index)}`, { waitUntil: "load" });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  // projects that build async scenes (three.js) announce them in window.__hf.buildReady: wait for them (max 20 s)
  await page.evaluate(() => Promise.race([
    Promise.all(Object.values((window.__hf && window.__hf.buildReady) || {}).map((v) => Promise.resolve(typeof v === "function" ? v() : v))),
    new Promise((r) => setTimeout(r, 20000))]));
  const res = await page.evaluate(({ step, W, H }) => {
    const tl = window.__timelines && (window.__timelines.main || Object.values(window.__timelines)[0]);
    if (!tl) return { ok: false, error: "no window.__timelines" };
    tl.pause();
    const root = document.querySelector("[data-composition-id]") || document.body;
    const dur = Number(root.getAttribute("data-duration")) || tl.duration();
    const clips = Array.from(document.querySelectorAll("[data-start][data-duration]"));
    const ids = new WeakMap(); let next = 0;
    const blockOf = (el) => {
      let b = el;
      while (b.parentElement && b !== root && getComputedStyle(b).display.startsWith("inline")) b = b.parentElement;
      return b;
    };
    const opacityOf = (el) => {
      let o = 1;
      for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.display === "none" || cs.visibility === "hidden") return 0;
        o *= Number(cs.opacity);
        if (o < 0.02) return 0;
      }
      return o;
    };
    const samples = [];
    for (let t = 0; t <= dur + 1e-6; t += step) {
      const tt = Math.min(t, dur - 0.001);
      tl.seek(tt, false);
      window.dispatchEvent(new CustomEvent("hf-seek", { detail: { time: tt } }));   // what the HyperFrames runtime sends
      for (const c of clips) {                 // what the HyperFrames runtime does with clip timing
        const s = Number(c.dataset.start), d = Number(c.dataset.duration);
        c.style.visibility = tt >= s && tt < s + d ? "" : "hidden";
      }
      const blocks = new Map();
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let n = walker.nextNode(); n; n = walker.nextNode()) {
        if (!n.textContent.trim()) continue;
        const el = n.parentElement;
        if (!el || el.closest("script,style,svg,audio,video,canvas,[data-layout-ignore]")) continue;
        const o = opacityOf(el);
        if (o < 0.3) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 2 || r.height < 2 || r.right <= 0 || r.bottom <= 0 || r.left >= W || r.top >= H) continue;
        const b = blockOf(el);
        if (!ids.has(b)) ids.set(b, b.id || `b${next++}`);
        const k = ids.get(b);
        const cur = blocks.get(k) || { id: k, x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9, o: 0 };
        cur.x0 = Math.min(cur.x0, r.left); cur.y0 = Math.min(cur.y0, r.top);
        cur.x1 = Math.max(cur.x1, r.right); cur.y1 = Math.max(cur.y1, r.bottom); cur.o = Math.max(cur.o, o);
        cur.el = b; cur.allow = cur.allow || !!el.closest("[data-layout-allow-safe-zone]");
        blocks.set(k, cur);
      }
      samples.push({ t: Math.round(tt * 1000) / 1000, blocks: Array.from(blocks.values()).map((b) => {
        const text = b.el.textContent.replace(/\s+/g, " ").trim();
        return { id: b.id, text: text.slice(0, 80), words: text ? text.split(" ").length : 0,
                 x: Math.round(b.x0), y: Math.round(b.y0), w: Math.round(b.x1 - b.x0), h: Math.round(b.y1 - b.y0),
                 o: Math.round(b.o * 100) / 100, ...(b.allow ? { allow_safe_zone: true } : {}) };
      }) });
    }
    return { ok: true, duration: dur, samples };
  }, { step: job.step, W: job.width, H: job.height });
  await browser.close();
  srv.close();
  fs.writeFileSync(process.argv[3], JSON.stringify(res));
})().catch((e) => { console.error(e); process.exit(1); });
