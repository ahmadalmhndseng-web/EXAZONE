// NEXAD motion render: deterministic three.js shots -> H.264 MP4 + per-frame ground truth.
// usage: node render.mjs [shots.js] [shot ...] [--w 1920 --h 1080 --fps 30 --out ./motion_out
//                        --samples N --frames N --start F --crf 16 --stills "1.0,2.5" --list]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';

const ROOT = path.dirname(new URL(import.meta.url).pathname);
const die = (m) => { console.error('ERROR: ' + m); process.exit(1); };

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); }
catch { die('playwright is not installed. Install: npm i -g playwright && npx playwright install chromium  (or set NODE_PATH to a global node_modules that has it)'); }
if (spawnSync('ffmpeg', ['-version']).status !== 0) die('ffmpeg not found. Install: apt-get install -y ffmpeg  |  brew install ffmpeg');
if (!fs.existsSync(path.join(ROOT, 'node_modules/three/build/three.module.js'))) die(`three.js missing. Run once: npm i --prefix "${ROOT}"`);

const args = process.argv.slice(2);
const opt = { w: 1920, h: 1080, fps: 30, out: path.resolve('motion_out'), frames: 0, samples: 0, start: 0, crf: 16, stills: '', list: false };
const pos = [];
for (let i = 0; i < args.length; i++) {
  if (!args[i].startsWith('--')) { pos.push(args[i]); continue; }
  const k = args[i].slice(2);
  if (k === 'list') { opt.list = true; continue; }
  const v = args[++i]; opt[k] = isNaN(+v) ? v : +v;
}
let shotsUrl = '/shots/examples.js', userDir = null;
if (pos[0] && /\.m?js$/.test(pos[0])) {
  const f = path.resolve(pos.shift()); if (!fs.existsSync(f)) die(`shots file not found: ${f}`);
  userDir = path.dirname(f); shotsUrl = '/user/' + encodeURIComponent(path.basename(f));
}
opt.out = path.resolve(String(opt.out)); fs.mkdirSync(opt.out, { recursive: true });

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  const base = u.startsWith('/user/') && userDir ? userDir : ROOT;
  const p = path.join(base, base === ROOT ? u : u.slice(6));
  if (!p.startsWith(base) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
}).listen(0);
const port = server.address().port;
const pageUrl = `http://localhost:${port}/web/index.html?shots=${encodeURIComponent(shotsUrl)}`;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
async function open() {
  const page = await browser.newPage({ viewport: { width: opt.w, height: opt.h } });
  page.on('console', (m) => { if (m.type() === 'error') console.error('[page]', m.text()); });
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(pageUrl);
  await page.waitForFunction(() => window.ready === true || window.__err, null, { timeout: 60000 });
  const err = await page.evaluate(() => window.__err); if (err) die(err);
  return page;
}
const probe = await open();
const available = await probe.evaluate(() => window.SHOT_NAMES);
await probe.close();
if (opt.list) { console.log(available.join('\n')); await browser.close(); server.close(); process.exit(0); }
const shots = pos.length ? pos : available;
for (const s of shots) if (!available.includes(s)) die(`unknown shot "${s}"; available: ${available.join(', ')}`);

for (const name of shots) {
  const page = await open();
  const info = await page.evaluate(([n, w, h, s]) => window.setup(n, w, h, s ? { samples: s } : {}), [name, opt.w, opt.h, opt.samples]);
  const total = opt.frames || Math.round(info.duration * opt.fps);
  const t0 = Date.now();
  if (opt.stills) {
    for (const ts of String(opt.stills).split(',')) {
      await page.evaluate((i) => window.renderFrame(i), Math.round(+ts * opt.fps));
      const f = path.join(opt.out, `${name}_t${(+ts).toFixed(2)}.png`);
      await page.screenshot({ path: f, clip: { x: 0, y: 0, width: opt.w, height: opt.h } }); console.log('->', f);
    }
    await page.close(); continue;
  }
  const file = path.join(opt.out, `${name}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(opt.fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', String(opt.crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = opt.start; f < total; f++) {
    await page.evaluate((i) => window.renderFrame(i), f);
    const png = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width: opt.w, height: opt.h } });
    if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 30 === 0) console.log(`${name} ${f}/${total}  ${((Date.now() - t0) / 1000 / (f - opt.start + 1)).toFixed(2)} s/frame`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  const meta = await page.evaluate(() => window.META);
  fs.writeFileSync(path.join(opt.out, `${name}.truth.json`), JSON.stringify({ shot: name, fps: opt.fps, size: [opt.w, opt.h], ...info, frames: meta }));
  console.log(`-> ${file} (${total} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  await page.close();
}
await browser.close(); server.close();
