// node capture.mjs stills <dir> <t...> | check | render
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module'; import { createHash } from 'node:crypto'; import { spawn } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = import.meta.dirname, mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = http.createServer((q, r) => {
  const f = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0])));
  if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end();
  r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});
await new Promise(ok => server.listen(0, '127.0.0.1', ok));
const url = `http://127.0.0.1:${server.address().port}/index.html?capture`;
const browser = await chromium.launch({ args: ['--disable-gpu'] });
async function open(extra = '') {
  const p = await browser.newPage(); p.on('pageerror', e => { console.error('page error:', e.message); process.exitCode = 1; });
  await p.goto(url + extra); await p.waitForFunction(() => window.READY, null, { timeout: 20000 }); return p;
}
const shot = async (p, t) => Buffer.from(await p.evaluate(t => { renderAt(t); return document.getElementById('c').toDataURL('image/png').slice(22); }, t), 'base64');
const [mode, ...rest] = process.argv.slice(2);
const T = JSON.parse(fs.readFileSync(path.join(root, 'timing.json')));
if (mode === 'stills') {
  const p = await open(); fs.mkdirSync(rest[0], { recursive: true });
  for (const t of rest.slice(1)) fs.writeFileSync(path.join(rest[0], `t${(+t).toFixed(2).padStart(5, '0')}.png`), await shot(p, +t));
} else if (mode === 'check') {
  // each frame three ways: straight there, after scrubbing around, and played in order on a cold timeline
  const times = [0.5, 1.5, 2.2, 3.4, 4.2, 4.95, 5.9, 7.2, 8.8, 9.3, 9.7, 9.95];
  const hash = v => createHash('sha256').update(v).digest('hex'), cold = {}, c = await open('&cold');
  for (let f = 0; f < T.fps * T.duration; f++) { const t = times.find(x => Math.round(x * T.fps) === f);
    if (t) cold[t] = hash(await shot(c, f / T.fps)); else await c.evaluate(t => renderAt(t), f / T.fps); }
  await Promise.all(times.map(async t => {
    const a = await open(), b = await open(); await shot(b, 7.3); await shot(b, 1.1);
    const u = Math.round(t * T.fps) / T.fps, x = hash(await shot(a, u)), y = hash(await shot(b, u)), ok = x === y && x === cold[t];
    console.log(`repeat t=${t}: ${ok ? 'identical' : `DIFFERENT (scrub ${x === y}, in-order ${x === cold[t]})`}`); if (!ok) process.exitCode = 1;
    await a.close(); await b.close();
  }));
} else if (mode === 'render') {
  const out = path.join(root, 'out'), frames = path.join(out, 'frames'), n = T.fps * T.duration, jobs = 4;
  fs.rmSync(frames, { recursive: true, force: true }); fs.mkdirSync(frames, { recursive: true });
  await Promise.all(Array.from({ length: jobs }, async (_, j) => { const p = await open();
    for (let i = j; i < n; i += jobs) fs.writeFileSync(path.join(frames, `${String(i).padStart(4, '0')}.png`), await shot(p, i / T.fps)); }));
  const args = ['-nostdin', '-v', 'error', '-y', '-framerate', `${T.fps}`, '-i', path.join(frames, '%04d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(out, 'swiss-chronometer.mp4')];
  process.exitCode = await new Promise(ok => spawn('ffmpeg', args, { stdio: 'inherit' }).on('close', ok));
}
await browser.close(); server.close();
