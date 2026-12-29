// From a clip of somebody talking to a finished reel. Run it from the work folder (the one that holds engine/):
//   node montage.mjs setup                                  → is everything this needs on the computer?
//   node montage.mjs start my-video                         → opens a page in the browser: put a video in, listen to it, choose the sentences, the screen and the room.
//                                                             It listens and cuts by itself, so the two lines below are only for doing it without the page
//       options: --no-open   or start my-video clip.mp4 (the video is already known)
//   node montage.mjs listen clip.mp4 my-video               → my-video/transcript.txt : what was said, every word with its number and time
//       options: --lang ar (or en …)   --model small|medium|large-v3   --from 60 --to 120 (listen to these seconds only)
//   node montage.mjs cut my-video --words 12-64             → keeps only those words, shortens long pauses, lifts the speaker off his background,
//                                                             and writes my-video/words.json (fix the spelling there, never the times)
//       options: --drop 20-24,31 (take these words out, only when the user asks)   --keep-pauses   --color (the speaker stays in colour instead of black and white)
//   node montage.mjs check my-video                         → my-video/check/sheet.png : two moments of every scene, side by side
//   node montage.mjs check my-video 3,3.2,3.4               → the same for the seconds you name, in check/moments.png
//   node montage.mjs studio my-video                        → opens a page in the browser to choose the screen, the room, the colour and the title,
//                                                             with the film playing in it. The choices go to my-video/look.json, and its button makes the video
//       options: --no-open (only print the address)
//   node montage.mjs video my-video                         → my-video/video.mp4 (1080x1920, 50 fps, with the sound)
//       options: --4k (2160x3840, for the final after the preview was approved)   --fps 25   --draft (a quick look: 25 fps, softer edges)
import { chromium } from 'playwright';
import ffmpegBundled from 'ffmpeg-static';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import vm from 'node:vm';
import { studio } from './engine/studio.mjs';
import { start } from './engine/start.mjs';
import { listen, cut, runner, writeWav, python, own, SR } from './engine/prepare.mjs';

const args = process.argv.slice(2), cmd = args[0], here = path.dirname(fileURLToPath(import.meta.url)), die = m => { console.error(m); process.exit(1); };
const has = k => args.includes('--' + k), val = (k, d) => { const v = args[args.indexOf('--' + k) + 1]; return has(k) && v && !v.startsWith('--') ? v : d; };
let ffmpeg = ffmpegBundled; if (!ffmpeg || !fs.existsSync(ffmpeg)) ffmpeg = spawnSync('ffmpeg', ['-version']).status === 0 ? 'ffmpeg' : null;
if (cmd !== 'setup' && !ffmpeg) die('ffmpeg is missing. Run this once, then try again:\n  node node_modules/ffmpeg-static/install.js');
// Playwright's own browser, else the Chrome or Edge already on this computer (hidden, with an empty profile of its own)
const launch = async () => { for (const channel of [undefined, 'chrome', 'msedge']) { const b = await chromium.launch({ channel, args: ['--allow-file-access-from-files', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])] /* the graphics chip: many times faster */ }).catch(() => null); if (b) return b; } return null; };

if (cmd === 'setup') {
  const b = await launch(); await b?.close(); const mac = process.platform === 'darwin', swift = mac && spawnSync('xcrun', ['--find', 'swiftc'], { stdio: 'ignore' }).status === 0;
  const row = (ok, n, fix) => console.log(`${ok ? 'OK     ' : 'MISSING'} ${n}${ok ? '' : '  →  ' + fix}`);
  row(+process.versions.node.split('.')[0] >= 20, 'Node ' + process.versions.node, 'install Node 20 or newer from nodejs.org'); row(ffmpeg, 'ffmpeg (joins the video)', 'node node_modules/ffmpeg-static/install.js'); row(b, 'a browser (paints the pictures)', 'install Google Chrome, or: npx playwright install chromium'); row(own('ears') || python(), own('ears') ? 'listening, with the studio (turns speech into timed words)' : 'Whisper (turns speech into timed words)', 'python3 -m pip install --user openai-whisper   (needs Python 3.9 or newer. On Windows use: py -m pip install --user openai-whisper. If pip refuses with externally-managed-environment, add --break-system-packages)');
  if (mac) row(swift, 'Apple tools (lift the speaker off his background)', 'xcode-select --install   (without it the speaker is shown inside a frame)'); else if (own('person')) row(true, 'lifting the speaker off his background, with the studio'); else console.log('NOTE    lifting the speaker off his background works on Mac only; here he is shown inside a frame'); process.exit(0);
}
if (cmd === 'listen') { const [, clip, dir] = args; if (!clip || !dir || !fs.existsSync(clip)) die('usage: node montage.mjs listen <clip.mp4> <folder for this video>'); fs.mkdirSync(dir, { recursive: true }); listen(ffmpeg, clip, dir, { model: val('model'), lang: val('lang', 'auto'), from: +val('from', 0) || 0, to: +val('to', 0) || 0 }); process.exit(0); }
const name = args[1], dir = name && path.resolve(name), work = dir && path.join(dir, '.work');
if (cmd === 'cut') { if (!name || !fs.existsSync(path.join(dir, 'transcript.json'))) die('run "listen" first: node montage.mjs listen clip.mp4 my-video'); await cut(ffmpeg, dir, { words: val('words'), drop: val('drop'), keepPauses: has('keep-pauses'), color: has('color') }); process.exit(0); }
const ROOMS = () => { const box = { window: {} }; vm.runInNewContext(fs.readFileSync(path.join(here, 'engine/rooms.js'), 'utf8'), box); return box.window.ROOMS; };
if (cmd === 'start') { if (!name) die('usage: node montage.mjs start <folder for this video> [clip.mp4]'); const clip = args[2] && !args[2].startsWith('--') ? path.resolve(args[2]) : null; if (clip && !fs.existsSync(clip)) die('there is no file at ' + clip); fs.mkdirSync(work, { recursive: true }); start({ here, dir, name, ffmpeg, clip, rooms: ROOMS(), openPage: !has('no-open') }); await new Promise(() => {}); }
if (!['check', 'studio', 'video'].includes(cmd)) die('usage: node montage.mjs setup | start | listen | cut | check | studio | video   (the comment at the top of montage.mjs explains each one)');
if (!name || !fs.existsSync(path.join(dir, 'film.js'))) die(`there is no film.js in "${name}"`);
try { new vm.Script(fs.readFileSync(path.join(dir, 'film.js'), 'utf8'), { filename: 'film.js' }); } catch (e) { die('film.js has a typing mistake:\n' + e.stack.split('\n').slice(0, 5).join('\n')); }

// ---------- the page ----------
const { ff, pcm } = runner(ffmpeg), stamp = Date.now(); fs.mkdirSync(path.join(work, 'th'), { recursive: true });
const demo = !fs.existsSync(path.join(work, 'prep.json')), prep = demo ? { n: 0, dur: 9, masked: false, shots: [], wave: Array.from({ length: 170 }, (_, i) => .25 + .6 * Math.abs(Math.sin(i * .9) * Math.sin(i * .23))), demo: true } : JSON.parse(fs.readFileSync(path.join(work, 'prep.json'), 'utf8')), tr = path.join(dir, 'transcript.json');
const lookFile = path.join(dir, 'look.json'); let words; try { words = JSON.parse(fs.readFileSync(path.join(dir, 'words.json'), 'utf8')); } catch (e) { die('words.json has a typing mistake: ' + e.message); } if (prep.said && words.length !== prep.said.length) die(`words.json must keep its ${prep.said.length} words (it has ${words.length}): the numbers in film.js count on them.`);
const up = path.relative(work, here).split(path.sep).join('/'), data = { ...prep, engine: up + '/engine', voice: prep.dur, words, stamp, lang: fs.existsSync(tr) ? JSON.parse(fs.readFileSync(tr, 'utf8')).lang : 'ar', look: fs.existsSync(lookFile) ? JSON.parse(fs.readFileSync(lookFile, 'utf8')) : {} };
fs.writeFileSync(path.join(work, 'data.js'), 'window.DATA=' + JSON.stringify(data) + ';');
const page = path.join(work, 'page.html'); fs.writeFileSync(page, `<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="${up}/engine/page.css"><div id="pg"></div><script src="data.js"></script><script src="${up}/engine/rooms.js"></script><script src="${up}/engine/engine.js"></script><script src="../film.js"></script>`);
const errors = new Set(), open = async (scale, poster) => { const b = await launch(); if (!b) die('no browser found. Install Google Chrome, or run: npx playwright install chromium'); const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale }); p.on('pageerror', e => errors.add(e.message)); p.on('console', m => { if (m.type() === 'error' && !m.text().includes('ERR_FILE_NOT_FOUND')) errors.add(m.text()); }); if (poster) await p.addInitScript('window.POSTER_ONLY=true'); await p.goto(pathToFileURL(page).href); const plan = await p.evaluate(() => window.start()).catch(e => { console.error('the film did not start:\n  ' + [...errors, e.message.split('\n')[0].replace(/^page\.evaluate: (Error: )?/, '')].join('\n  ')); process.exit(1); }); return { b, p, plan }; };

const seek = (p, t) => p.evaluate(t => window.seek(t), t).catch(e => die(e.message.split('\n')[0].replace(/^page\.evaluate: (Error: )?/, '')));
// small pictures of the scenes, for the column beside the chat
for (const f of fs.readdirSync(path.join(work, 'th'))) fs.rmSync(path.join(work, 'th', f)); { const { b, p, plan } = await open(1, true); await p.addStyleTag({ content: '#pg>*:not(#monw){display:none!important}#mon>*:not(#post){display:none!important}#monw{transform:none!important}#post{transform:none!important;left:0;top:0;right:auto!important;border-radius:0}' }); for (const [i, s] of plan.scenes.entries()) { await seek(p, s.thumb); await p.screenshot({ path: path.join(work, 'th', i + '.jpg'), type: 'jpeg', quality: 88, clip: { x: 0, y: 320, width: 500, height: 375 } }); } await b.close(); }
const main = await open(cmd === 'video' && !has('draft') ? 2 : 1), { plan } = main, dur = plan.dur;

if (cmd === 'studio') { await main.b.close(); studio({ here, dir, name, data, plan, voice: demo ? 0 : prep.dur, rooms: ROOMS(), openPage: !has('no-open') }); await new Promise(() => {}); }
if (cmd === 'check') {
  const own = args[2] && !args[2].startsWith('--'), ts = own ? args[2].split(',').map(Number) : plan.scenes.flatMap(s => [s.t0 + Math.min(.55, (s.t1 - s.t0) * .4), s.t0 + (s.t1 - s.t0) * .86]).map(t => +t.toFixed(2)), out = path.join(dir, 'check'), k = own ? 'm' : 's', sheet = path.join(out, own ? 'moments.png' : 'sheet.png'); fs.mkdirSync(out, { recursive: true }); for (const f of fs.readdirSync(out)) if (f[0] === k && /^.\d+\.jpg$/.test(f)) fs.rmSync(path.join(out, f));
  for (const [i, t] of ts.entries()) { await seek(main.p, t); await main.p.screenshot({ path: path.join(out, `${k}${String(i).padStart(3, '0')}.jpg`), type: 'jpeg', quality: 93 }); }
  const cols = Math.min(6, ts.length), rows = Math.ceil(ts.length / cols); ff(['-framerate', '1', '-i', path.join(out, k + '%03d.jpg'), '-vf', `scale=320:-1,tile=${cols}x${rows}:padding=6:color=gray`, '-frames:v', '1', sheet]);
  console.log(`sheet: ${sheet}\nseconds, in order: ${ts.join(', ')}   (full size: check/${k}000.jpg ...)`);
}
const bank = JSON.parse(fs.readFileSync(path.join(here, 'engine/sounds/sounds.json'), 'utf8')); for (const e of plan.sfx) if (!bank[e.kind]) die(`there is no sound called "${e.kind}". The sounds are: ${Object.keys(bank).join(', ')}`);
const sp = plan.scenes.filter(s => s.speaker).reduce((a, s) => a + s.t1 - s.t0, 0);
console.log(`film: ${dur}s, ${plan.scenes.length} scenes: ${plan.scenes.map((s, i) => `${i + 1}@${s.t0.toFixed(1)}`).join('  ')}\nthe speaker is on the poster ${Math.round(sp / dur * 100)}% of the time${plan.zoom.length ? '. The camera goes inside at ' + plan.zoom.map(z => `${z[0].toFixed(1)}-${Math.min(dur, z[1]).toFixed(1)}s`).join(', ') : '. No scene has zoom:true'}`);
if (plan.shown.length) console.log('written differently from what he says (make sure the meaning is the same):\n' + plan.shown.map(q => `  scene ${q[0]}: "${q[1]}"  ←  he says: ${q[2]}`).join('\n'));
if (plan.edited.length) console.log('words you corrected in words.json: ' + plan.edited.map(q => `${q[1]} → ${q[2]}`).join(', '));
if (plan.unused.length) console.log('words that never appear on the poster (fine for small words): ' + plan.unused.join('  '));
console.log(plan.warn.length ? 'LOOK AT THESE:\n' + plan.warn.map(w => '  - ' + w).join('\n') : 'nothing to warn about');

if (cmd === 'video') {
  // sound: his voice untouched in its words, and the effects well under it
  const N = Math.round(dur * SR), mix = new Float32Array(N), rms = a => { let e = 0, n = 0, m = 0; for (const x of a) m = Math.max(m, Math.abs(x)); for (const x of a) if (Math.abs(x) > m * .02) { e += x * x; n++; } return Math.sqrt(e / Math.max(1, n)) || 1; };
  if (!demo) { const v = pcm(path.join(work, 'voice.wav'), []), g = .15 / rms(v), f = SR * .1; for (let i = 0; i < v.length && i < N; i++) mix[i] = v[i] * g * Math.min(1, i / 900, (v.length - i) / f); }
  const DB = { side: 16, drop: 15, circle: 14, open: 15, pop: 16, land: 12, slam: 10, tick: 23, count: 25, draw: 18, crumble: 15, burst: 18, zoomin: 11, zoomout: 14, first: 11, done: 18, speaker: 19 }, cache = {}, turn = {};
  for (const e of [...plan.sfx].sort((a, b) => a.t - b.t)) { const set = bank[e.kind], k = turn[e.kind] = (turn[e.kind] ?? -1) + 1, s = set[k % set.length], a = cache[s.file] ||= pcm(path.join(here, 'engine/sounds', s.file)), rate = 1 + ((k * 7) % 5 - 2) * .035, g = .15 / rms(a) * 10 ** (-(DB[e.kind] + e.db) / 20), o = Math.round((e.t - s.hit / rate) * SR); for (let i = 0; i * rate < a.length - 1; i++) { const p = i * rate, j = p | 0, q = o + i; if (q >= 0 && q < N) mix[q] += (a[j] + (a[j + 1] - a[j]) * (p - j)) * g; } }
  for (let i = 0; i < N; i++) mix[i] = Math.tanh(mix[i] * 1.07) * .95; const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'claude-montage-')), wav = path.join(tmp, 'mix.wav'); writeWav(wav, mix);
  const measure = f => +(spawnSync(ffmpeg, ['-hide_banner', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], { encoding: 'utf8' }).stderr.match(/I:\s+(-?[\d.]+) LUFS/g)?.at(-1)?.match(/-?[\d.]+/)[0] ?? -16), gain = Math.max(-6, Math.min(9, -14.5 - measure(wav)));
  const fps = +val('fps', has('draft') ? 25 : 50), n = Math.round(dur * fps), W = Math.max(1, Math.min(5, os.cpus().length - 2, Math.floor(os.totalmem() / 3e9))), out = path.join(dir, 'video.mp4'); let done = 0; const t0 = Date.now(); console.log(`painting ${n} frames ...`);
  await Promise.all(Array.from({ length: W }, async (_, w) => { const q = w ? await open(has('draft') ? 1 : 2) : main; for (let f = w; f < n; f += W) { await seek(q.p, f / fps); await q.p.screenshot({ path: path.join(tmp, `f${String(f).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 94 }); if (++done % 10 === 0 && process.env.MONTAGE_PROGRESS) console.log(`@p ${done} ${n}`); if (done % 200 === 0) console.log(`  ${done}/${n}  (${Math.round((Date.now() - t0) / 1000)}s)`); } await q.b.close(); }));
  ff(['-framerate', String(fps), '-i', path.join(tmp, 'f%05d.jpg'), '-i', wav, '-vf', `fillborders=top=2:mode=smear,scale=${has('4k') ? '2160:3840' : '1080:1920'}:flags=lanczos:in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv,noise=c0s=${has('4k') ? 2 : 3}:c0f=t,format=yuv420p`, '-af', `volume=${gain.toFixed(2)}dB,alimiter=limit=0.84:level=false`, '-c:v', 'libx264', '-preset', 'medium', '-crf', has('4k') ? '20' : '17', ...(has('4k') ? ['-maxrate', '60M', '-bufsize', '120M'] : []), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '224k', '-ar', '48000', '-movflags', '+faststart', '-t', String(dur), out]);
  const d = [...spawnSync(ffmpeg, ['-loglevel', 'error', '-i', out, '-vf', 'scale=180:-2,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-an', '-f', 'null', '-'], { encoding: 'utf8', maxBuffer: 1e8 }).stdout.matchAll(/YAVG=([\d.]+)/g)].map(m => +m[1]), near = t => plan.scenes.some(s => Math.abs(s.t0 + .18 - t) < .45) || plan.zoom.some(z => Math.abs(z[0] - .3 - t) < .5 || Math.abs(z[1] + .3 - t) < .5), jumps = d.map((v, i) => { const q = [...d.slice(Math.max(1, i - 4), i), ...d.slice(i + 1, i + 5)].sort((a, b) => a - b), m = q[q.length >> 1] || 0; return i && v > 2.2 * m + 1.6 && !near(i / fps) ? (i / fps).toFixed(2) + 's' : ''; }).filter(Boolean);
  console.log(`sudden changes away from the scene changes (a slam or a shot change in the clip is fine): ${jumps.join(', ') || 'none'}\nloudness: ${measure(out)} LUFS (about -15 to -14 is right)\nvideo: ${out}  (${n} frames, ${dur}s, ${(fs.statSync(out).size / 1e6).toFixed(1)} MB)`); fs.rmSync(tmp, { recursive: true, force: true });
} else await main.b.close();
if (errors.size) console.log('page errors:\n  ' + [...errors].slice(0, 5).join('\n  '));
process.exit(0);
