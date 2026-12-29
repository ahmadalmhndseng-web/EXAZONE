// The first page: put a video in, listen to it, choose the sentences, choose the screen. Only this computer can open it, and the video never leaves it.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawn } from 'node:child_process';
import { pipeline } from 'node:stream/promises';
import { TYPE, inside, sendFile, openUrl, readJson } from './studio.mjs';
import { runner } from './prepare.mjs';

const KINDS = ['.mp4', '.mov', '.m4v', '.webm', '.mkv'];
// word numbers → "3-9,12": the way cut wants them
const ranges = a => { const o = []; for (const n of a) { const l = o.at(-1); if (l && l[1] === n - 1) l[1] = n; else o.push([n, n]); } return o.map(([x, y]) => x === y ? String(x) : `${x}-${y}`).join(','); };

export function start({ here, dir, name, ffmpeg, clip, openPage }) {
  const work = path.join(dir, '.work'), engine = path.join(here, 'engine'), tr = path.join(dir, 'transcript.json'), proxy = path.join(work, 'proxy.mp4'), kids = new Set(), { info } = runner(ffmpeg);
  let job = { state: 'idle' }, seen = Date.now(), film = null, taking = false;
  const read = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return null; } };
  const run = (cmd, a, done) => { let tail = ''; const c = spawn(cmd, a, { cwd: here, stdio: ['ignore', 'pipe', 'pipe'] }); kids.add(c); for (const s of [c.stdout, c.stderr]) s.on('data', d => { tail = (tail + d).slice(-20000); }); c.on('error', e => { tail += e.message; }); c.on('close', code => { kids.delete(c); seen = Date.now(); done(code, tail.trim()); }); };
  const montage = (a, done) => run(process.execPath, [path.join(here, 'montage.mjs'), ...a], done);
  const fail = (what, tail) => { job = { state: 'error', what, why: /WHISPER MISSING/.test(tail) ? 'whisper' : /no sound/.test(tail) ? 'sound' : /no picture/.test(tail) ? 'picture' : '' }; console.log(`${what.toUpperCase()} FAILED:\n${tail}`); };
  // a light copy that every browser can play and jump around in (phones record in kinds that some browsers cannot open)
  function use(file) { const i = info(file); if (!i.w || !i.audio || !i.dur) { film = null; return i.w ? 'sound' : 'picture'; } film = { file, ...i, at: Date.now() }; job = { state: 'busy', what: 'open', t0: Date.now() }; const tmp = proxy.replace('.mp4', '-new.mp4'); run(ffmpeg, ['-y', '-loglevel', 'error', '-i', file, '-vf', "scale='if(gt(iw,ih),-2,360)':'if(gt(iw,ih),360,-2)',format=yuv420p", '-r', '25', '-g', '25', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '27', '-c:a', 'aac', '-b:a', '96k', '-ac', '1', '-movflags', '+faststart', tmp], (c, t) => { if (c) return fail('open', t); fs.renameSync(tmp, proxy); job = { state: 'idle' }; }); return ''; }
  const said = () => { const t = read(tr); return t && film && t.clip === path.resolve(film.file) ? { words: t.words, starts: t.starts || [0], lang: t.lang } : null; };
  const model = l => fs.existsSync(path.join(process.env.XDG_CACHE_HOME || path.join(os.homedir(), '.cache'), 'whisper', (l === 'en' ? 'small' : 'medium') + '.pt'));
  const quit = () => { for (const k of kids) k.kill(); process.exit(0); };
  if (clip) { const bad = use(clip); if (bad) { console.error(`this file has no ${bad} in it.`); process.exit(1); } } else { const t = read(tr); if (t && fs.existsSync(t.clip)) use(t.clip); }

  const server = http.createServer(async (q, r) => {
    const send = (code, o = {}) => { r.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store' }); r.end(JSON.stringify(o)); };
    try {
      if (!/^(127\.0\.0\.1|localhost):\d+$/.test(q.headers.host || '')) return send(403); const u = new URL(q.url, 'http://127.0.0.1'), at = decodeURIComponent(u.pathname); seen = Date.now();
      if (q.method === 'POST') {
        // this header cannot be sent by another website without asking this server first, and it never says yes
        if (q.headers['x-montage'] !== '1') return send(415); if (job.state === 'busy' || taking) return send(409);
        if (at === '/upload') {
          const ext = path.extname(u.searchParams.get('name') || '').toLowerCase(), size = +q.headers['content-length'] || 0; if (!KINDS.includes(ext)) return send(400, { why: 'kind' });
          const s = fs.statfsSync(dir); if (size * 1.3 > s.bavail * s.bsize) return send(400, { why: 'space' });
          taking = true; const file = path.join(dir, `clip-${Date.now().toString(36)}${ext}`), old = film?.file; try { await pipeline(q, fs.createWriteStream(file)); } catch (e) { fs.rmSync(file, { force: true }); throw e; } finally { taking = false; }
          const bad = use(file); if (bad) { fs.rmSync(file, { force: true }); return send(400, { why: bad }); } if (old && path.dirname(old) === path.resolve(dir) && /^clip-\w+\.\w+$/.test(path.basename(old))) fs.rmSync(old, { force: true }); return send(200);
        }
        const b = await readJson(q); if (!film) return send(400);
        if (at === '/listen') { const lang = ['ar', 'en'].includes(b.lang) ? b.lang : 'auto', from = Math.max(0, +b.from || 0), to = Math.min(film.dur, +b.to || film.dur); if (to - from < 1) return send(400); job = { state: 'busy', what: 'listen', t0: Date.now() }; montage(['listen', film.file, dir, '--lang', lang, '--from', String(from), '--to', String(to)], (c, t) => { if (c) return fail('listen', t); job = { state: 'idle' }; }); return send(200); }
        const t = said(); if (!t) return send(400);
        if (at === '/choose') { console.log(`THE USER WANTS YOU TO CHOOSE THE PART${b.color ? '. The speaker stays in colour: use --color' : ''}\nread ${path.join(name, 'transcript.txt')}, offer 2 or 3 parts, then: node montage.mjs cut ${name} --words A-B${b.color ? ' --color' : ''}`); send(200); return setTimeout(quit, 500); }
        if (at === '/cut') {
          const keep = [...new Set((Array.isArray(b.keep) ? b.keep : []).filter(n => Number.isInteger(n) && n >= 0 && n < t.words.length))].sort((x, y) => x - y); if (keep.length < 3) return send(400); const a = keep[0], z = keep.at(-1), has = new Set(keep), gone = []; for (let i = a; i <= z; i++) if (!has.has(i)) gone.push(i);
          job = { state: 'busy', what: 'cut', t0: Date.now() }; montage(['cut', dir, '--words', `${a}-${z}`, ...(gone.length ? ['--drop', ranges(gone)] : []), ...(b.pauses ? ['--keep-pauses'] : []), ...(b.color ? ['--color'] : [])], (c, out) => { if (c) return fail('cut', out); job = { state: 'done', what: 'cut' }; console.log(`THE USER CHOSE\n${out}\nnow fix the spelling in words.json and write ${name}/film.js`); setTimeout(quit, 6000); }); return send(200);
        }
        return send(404);
      }
      if (at === '/') { r.writeHead(200, { 'content-type': TYPE['.html'], 'cache-control': 'no-store' }); return r.end(fs.readFileSync(path.join(engine, 'start.html'))); }
      if (at === '/info') return send(200, { name, film: film && { dur: film.dur, w: film.w, h: film.h, at: film.at, file: path.basename(film.file) }, said: said(), model: { ar: model('ar'), en: model('en') } });
      if (at === '/status') return send(200, { ...job, secs: job.t0 ? (Date.now() - job.t0) / 1000 : 0 }); if (at === '/alive') return send(200);
      const f = at === '/clip' ? proxy : at.startsWith('/engine/') ? inside(engine, at.slice(8)) : null; if (!f || !fs.existsSync(f) || !fs.statSync(f).isFile()) return send(404); sendFile(q, r, f);
    } catch (e) { if (!r.headersSent) send(400); else r.end(); }
  });
  server.requestTimeout = 0; server.listen(0, '127.0.0.1', () => { const url = `http://127.0.0.1:${server.address().port}/`; console.log(`the page is open: ${url}\nit stays open until they finish, or close it`); if (openPage) openUrl(url); });
  setInterval(() => { if (job.state !== 'busy' && !taking && Date.now() - seen > 24e4) { console.log('the page was closed before finishing'); quit(); } }, 5000); process.on('SIGINT', quit); process.on('SIGTERM', quit);
}
