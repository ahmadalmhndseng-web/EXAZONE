// node capture.mjs stills <dir> <t...> | check | render
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module'; import { createHash } from 'node:crypto'; import { spawn } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = import.meta.dirname, mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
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
  await p.goto(url + extra); await p.waitForFunction(() => window.READY, null, { timeout: 60000 }); return p;
}
const shot = async (p, t) => Buffer.from(await p.evaluate(t => { renderAt(t); return document.getElementById('c').toDataURL('image/png').slice(22); }, t), 'base64');
const [mode, ...rest] = process.argv.slice(2);
const T = JSON.parse(fs.readFileSync(path.join(root, 'timing.json')));
if (mode === 'stills') {
  const p = await open(); fs.mkdirSync(rest[0], { recursive: true });
  for (const t of rest.slice(1)) fs.writeFileSync(path.join(rest[0], `t${(+t).toFixed(2).padStart(5, '0')}.png`), await shot(p, +t));
} else if (mode === 'check') {
  const times = [0, 0.3, 0.8, 1.6, 1.8, 2.4, 3.9, 5.4, 5.8, 6.7, 8.2, 8.9, 9.6, 11.2, 12.1, 14.2];
  // two fresh pages reach the same frames in opposite order
  const hash = v => createHash('sha256').update(v).digest('hex'), run = async list => { const p = await open(), o = {}; for (const t of list) o[t] = hash(await shot(p, t)); return o; };
  const [a, b] = await Promise.all([run(times), run([...times].reverse())]);
  for (const t of times) { const ok = a[t] === b[t]; console.log(`repeat t=${t}: ${ok ? 'identical' : 'DIFFERENT'}`); if (!ok) process.exitCode = 1; }
} else if (mode === 'render') {
  const out = path.join(root, 'out'), frames = path.join(out, 'frames'), n = T.fps * T.duration, jobs = 4;
  const [from, to] = rest.length ? rest.map(v => Math.round(v * T.fps)) : [0, n];   // render <start s> <end s> redoes one part
  if (!rest.length) fs.rmSync(frames, { recursive: true, force: true }); fs.mkdirSync(frames, { recursive: true });
  await Promise.all(Array.from({ length: jobs }, async (_, j) => { const p = await open();
    for (let i = from + j; i < to; i += jobs) fs.writeFileSync(path.join(frames, `${String(i).padStart(4, '0')}.png`), await shot(p, i / T.fps)); }));
  const args = ['-nostdin', '-v', 'error', '-y', '-framerate', `${T.fps}`, '-i', path.join(frames, '%04d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-maxrate', '20M', '-bufsize', '30M', '-x264-params', 'aq-mode=3', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(out, 'silent.mp4')];
  process.exitCode = await new Promise(ok => spawn('ffmpeg', args, { stdio: 'inherit' }).on('close', ok));
}
await browser.close(); server.close();
