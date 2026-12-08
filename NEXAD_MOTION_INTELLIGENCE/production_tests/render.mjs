// Renders the production tests to H.264 MP4 with headless Chromium + three.js.
// usage: node render.mjs [test ...] [--w 1920 --h 1080 --fps 30 --out out --frames N --samples N]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright'); // pre-installed global Playwright (CJS resolution honours NODE_PATH)

const ROOT = path.dirname(new URL(import.meta.url).pathname);
const args = process.argv.slice(2);
const opt = { w: 1920, h: 1080, fps: 30, out: path.join(ROOT, 'out'), frames: 0, samples: 0, start: 0, stills: '' };
const names = [];
for (let i = 0; i < args.length; i++) {
  if (args[i].startsWith('--')) { const k = args[i].slice(2); opt[k] = isNaN(+args[i + 1]) ? args[i + 1] : +args[i + 1]; i++; } else names.push(args[i]);
}
const ALL = ['camera_orbit', 'transitions', 'typography', 'blur', 'tracking'];
const tests = names.length ? names : ALL;
fs.mkdirSync(opt.out, { recursive: true });

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
}).listen(0);
const port = server.address().port;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const name of tests) {
  const page = await browser.newPage({ viewport: { width: opt.w, height: opt.h } });
  page.on('console', (m) => { if (m.type() === 'error') console.error('[page]', m.text()); });
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(`http://localhost:${port}/web/index.html`);
  await page.waitForFunction(() => window.ready === true);
  const info = await page.evaluate(([n, w, h, s]) => window.setup(n, w, h, s ? { samples: s } : {}), [name, opt.w, opt.h, opt.samples]);
  const total = opt.frames || Math.round(info.duration * opt.fps);
  const file = path.join(opt.out, `${name}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(opt.fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  if (opt.stills) {  // --stills "2.0,5.5" : PNG stills at given times (seconds), no video
    for (const ts of String(opt.stills).split(',')) {
      const f = Math.round(+ts * opt.fps);
      await page.evaluate((i) => window.renderFrame(i), f);
      await page.screenshot({ path: path.join(opt.out, `${name}_t${(+ts).toFixed(2)}.png`), clip: { x: 0, y: 0, width: opt.w, height: opt.h } });
    }
    ff.stdin.end(); await page.close(); continue;
  }
  for (let f = opt.start; f < total; f++) {
    await page.evaluate((i) => window.renderFrame(i), f);
    const png = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width: opt.w, height: opt.h } });
    if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 30 === 0) console.log(`${name} ${f}/${total}  ${((Date.now() - t0) / 1000 / (f + 1)).toFixed(2)} s/frame`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  const meta = await page.evaluate(() => window.META);
  fs.writeFileSync(path.join(opt.out, `${name}.truth.json`), JSON.stringify({ test: name, fps: opt.fps, size: [opt.w, opt.h], ...info, frames: meta }));
  console.log(`-> ${file} (${total} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  await page.close();
}
await browser.close(); server.close();
