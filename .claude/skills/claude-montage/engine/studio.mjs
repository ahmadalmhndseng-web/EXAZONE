// The page where you choose how the video looks: a tiny web page that only this computer can open, with the film itself playing in it.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

export const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff2': 'font/woff2', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.glb': 'model/gltf-binary' };
export const inside = (root, rel) => { const f = path.resolve(root, '.' + path.sep + rel); return f.startsWith(path.resolve(root) + path.sep) ? f : null; };
const json = o => JSON.stringify(o).replace(/</g, '\\u003c');

export const readJson = q => new Promise((ok, no) => { let s = ''; q.on('data', d => { s += d; if (s.length > 1e6) { q.destroy(); no(new Error('too big')); } }); q.on('end', () => { try { ok(JSON.parse(s || '{}')); } catch (e) { no(e); } }); });
export const openUrl = url => { const [c, ...a] = process.platform === 'darwin' ? ['open', url] : process.platform === 'win32' ? ['cmd', '/c', 'start', '', url] : ['xdg-open', url]; spawn(c, a, { stdio: 'ignore', detached: true }).on('error', () => {}).unref(); };
export function sendFile(q, r, f) {
  // pictures may be kept by the browser, so a new colour does not read the whole clip again; the rest is always fresh. Video and sound need parts of the file (Safari asks for them).
  const size = fs.statSync(f).size, ext = path.extname(f).toLowerCase(), h = { 'content-type': TYPE[ext] || 'application/octet-stream', 'accept-ranges': 'bytes', 'cache-control': /\.(jpg|png|ttf)$/.test(ext) ? 'private, max-age=1800' : 'no-store' }, m = /^bytes=(\d*)-(\d*)$/.exec(q.headers.range || '');
  if (m && (m[1] || m[2])) { const a = m[1] ? +m[1] : Math.max(0, size - +m[2]), b = m[1] && m[2] ? Math.min(+m[2], size - 1) : size - 1; if (a > b) { r.writeHead(416, { 'content-range': 'bytes */' + size }); return r.end(); } r.writeHead(206, { ...h, 'content-range': `bytes ${a}-${b}/${size}`, 'content-length': b - a + 1 }); return fs.createReadStream(f, { start: a, end: b }).pipe(r); }
  r.writeHead(200, { ...h, 'content-length': size }); fs.createReadStream(f).pipe(r);
}

export function studio({ here, dir, name, data, plan, voice, rooms, openPage }) {
  const lookFile = path.join(dir, 'look.json'), engine = path.join(here, 'engine'); let job = { state: 'idle', p: 0 }, seen = Date.now(), child = null;
  const clean = b => { const o = {}; if (rooms.screens[b.screen]) o.screen = b.screen; if (rooms.rooms[b.room]) o.room = b.room; if (/^#[0-9a-f]{6}$/i.test(b.color)) o.color = b.color; if (['alexandria', 'lalezar', plan.film.font].includes(b.font)) o.font = b.font; if (Array.isArray(b.title)) o.title = b.title.slice(0, 2).map(q => String(q).slice(0, 60)); if (Number.isInteger(b.zoom) && b.zoom >= -1 && b.zoom < plan.scenes.length) o.zoom = b.zoom;
    if (['photo', 'still', 'fly', 'tape'].includes(b.move)) o.move = b.move; const num = v => Number.isFinite(v) && Math.abs(v) < 1000, pose = b.pose && Object.fromEntries(['ry', 'rx', 'rz', 'd', 'x', 'y'].filter(k => num(b.pose[k])).map(k => [k, +b.pose[k].toFixed(4)])); if (pose && Object.keys(pose).length) o.pose = pose;
    if (Array.isArray(b.tape) && b.tape.length > 1 && b.tape.length < 6000 && b.tape.every(q => Array.isArray(q) && q.length === 7 && q.every(num))) o.tape = b.tape.map(q => q.map(v => +v.toFixed(4))); if (o.move === 'tape' && !o.tape) o.move = 'still'; return o; };
  const save = b => { const o = clean(b); fs.writeFileSync(lookFile, JSON.stringify(o, null, 1)); return o; }, told = o => `${rooms.screens[o.screen]}، ${rooms.rooms[o.room]}، ${o.color}، ${(o.title || []).join(' / ') || 'بدون سطر فوق'}`;
  function render() {
    job = { state: 'busy', p: 0 }; let tail = ''; child = spawn(process.execPath, [path.join(here, 'montage.mjs'), 'video', dir], { cwd: here, env: { ...process.env, MONTAGE_PROGRESS: '1' } });
    const read = d => { const s = String(d); for (const m of s.matchAll(/@p (\d+) (\d+)/g)) job.p = Math.min(.97, m[1] / m[2] * .97); tail = (tail + s.replace(/@p \d+ \d+\n/g, '')).slice(-6000); };
    child.stdout.on('data', read); child.stderr.on('data', read); child.on('close', c => { child = null; seen = Date.now(); job = c ? { state: 'error', p: 0 } : { state: 'done', p: 1 }; console.log(c ? 'THE VIDEO FAILED:\n' + tail : tail.trim()); });
  }
  const preview = look => `<!doctype html><meta charset="utf-8"><base href="/job/.work/"><link rel="stylesheet" href="/engine/page.css"><div id="pg"></div><script>window.DATA=${json({ ...data, engine: '/engine', look: {} })};window.LOOK=${json(clean(look))};</script><script src="/engine/rooms.js"></script><script src="/engine/engine.js"></script><script src="/job/film.js"></script>`;
  const server = http.createServer(async (q, r) => {
    const send = (code, text, type = 'application/json') => { r.writeHead(code, { 'content-type': type, 'cache-control': 'no-store' }); r.end(text); };
    try {
      if (!/^(127\.0\.0\.1|localhost):\d+$/.test(q.headers.host || '')) return send(403, '{}'); const u = new URL(q.url, 'http://127.0.0.1'), at = decodeURIComponent(u.pathname); seen = Date.now();
      if (q.method === 'POST') {
        if (!String(q.headers['content-type']).startsWith('application/json')) return send(415, '{}'); const b = await readJson(q);
        if (at === '/save') { const o = save(b); send(200, '{}'); console.log('CHOSEN: ' + told(o) + '\nsaved in look.json. The video is not made yet: node montage.mjs video ' + name); return setTimeout(() => process.exit(0), 400); }
        if (at === '/video') { if (job.state !== 'busy') { console.log('CHOSEN: ' + told(save(b))); render(); } return send(200, '{}'); }
        return send(404, '{}');
      }
      if (at === '/') return send(200, fs.readFileSync(path.join(engine, 'studio.html')), TYPE['.html']); if (at === '/info') return send(200, JSON.stringify({ name, dur: plan.dur, voice, stamp: data.stamp, film: plan.film, scenes: plan.scenes, look: fs.existsSync(lookFile) ? clean(JSON.parse(fs.readFileSync(lookFile, 'utf8'))) : {} }));
      if (at === '/status') return send(200, JSON.stringify(job)); if (at === '/alive') return send(200, '{}'); if (at === '/preview') return send(200, preview(JSON.parse(u.searchParams.get('look') || '{}')), TYPE['.html']);
      const f = at.startsWith('/engine/') ? inside(engine, at.slice(8)) : at.startsWith('/job/') ? inside(dir, at.slice(5)) : null; if (!f || !fs.existsSync(f) || !fs.statSync(f).isFile()) return send(404, '{}');
      sendFile(q, r, f);
    } catch (e) { if (!r.headersSent) send(400, '{}'); else r.end(); }
  });
  server.listen(0, '127.0.0.1', () => { const url = `http://127.0.0.1:${server.address().port}/`; console.log('the page is open: ' + url + '\nit stays open until they save, or close it'); if (openPage) openUrl(url); });
  // the page says "still here" every few seconds (a hidden tab: once a minute). Nothing for four minutes means it was closed.
  setInterval(() => { if (job.state !== 'busy' && Date.now() - seen > 24e4) { console.log(job.state === 'done' ? 'the page was closed' : 'the page was closed without choosing'); process.exit(0); } }, 5000); process.on('SIGINT', () => { child?.kill(); process.exit(0); }); process.on('SIGTERM', () => { child?.kill(); process.exit(0); });
}
