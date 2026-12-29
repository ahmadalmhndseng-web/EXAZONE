// The two preparation steps: "listen" (what was said, and when) and "cut" (pick the part, drop long pauses, lift the speaker off the background).
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync, spawn } from 'node:child_process';
import { Worker, isMainThread, workerData, parentPort } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
export const FPS = 25, SR = 48000;
const die = m => { console.error(m); process.exit(1); };
const fresh = d => { fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true }); };
const med = a => [...a].sort((x, y) => x - y)[a.length >> 1];

export function runner(ffmpeg) {
  const ff = a => { const r = spawnSync(ffmpeg, ['-y', '-hide_banner', '-loglevel', 'error', ...a], { stdio: ['ignore', 'inherit', 'inherit'] }); if (r.status) die('ffmpeg stopped (see the line above).'); };
  const raw = a => { const r = spawnSync(ffmpeg, ['-hide_banner', '-loglevel', 'error', ...a, '-'], { maxBuffer: 3e9 }); if (r.status) die(String(r.stderr)); return r.stdout; };
  const pcm = (f, extra = []) => { const b = raw([...extra, '-i', f, '-vn', '-ac', '1', '-ar', String(SR), '-f', 'f32le']); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.length & ~3))); };
  const info = f => { const s = spawnSync(ffmpeg, ['-hide_banner', '-i', f], { encoding: 'utf8' }).stderr, d = s.match(/Duration: (\d+):(\d+):([\d.]+)/), v = s.match(/Video:.*? (\d{2,5})x(\d{2,5})/), rot = /rotation of -?90/.test(s); return { dur: d ? d[1] * 3600 + d[2] * 60 + +d[3] : 0, w: v ? +(rot ? v[2] : v[1]) : 0, h: v ? +(rot ? v[1] : v[2]) : 0, audio: /Audio:/.test(s) }; };
  return { ff, raw, pcm, info };
}
export function writeWav(f, d) { const b = Buffer.alloc(44 + d.length * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + d.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(d.length * 2, 40); for (let i = 0; i < d.length; i++) b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, d[i])) * 32767), 44 + i * 2); fs.writeFileSync(f, b); }

const PY = `
import sys,json,whisper
r=whisper.load_model(sys.argv[3]).transcribe(sys.argv[1],language=sys.argv[4] if sys.argv[4]!='auto' else None,word_timestamps=True,fp16=False)
json.dump({'lang':r['language'],'segments':[[[w['word'].strip(),round(float(w['start']),2),round(float(w['end']),2)] for w in s.get('words',[]) if w['word'].strip()] for s in r['segments']]},open(sys.argv[2],'w'),ensure_ascii=False)
`;
// a listener and a person finder made for this computer by cloud/setup.sh (Linux); without them everything works as before
export const own = n => { const f = path.join(here, n); return process.platform !== 'darwin' && fs.existsSync(f) ? f : null; };
export const python = () => ['python3', 'python', 'py'].find(p => spawnSync(p, ['-c', 'import whisper'], { stdio: 'ignore' }).status === 0);

export function listen(ffmpeg, clip, dir, { model, lang = 'auto', from = 0, to = 0 }) {
  const { ff, info } = runner(ffmpeg), i = info(clip), work = path.join(dir, '.work'); fs.mkdirSync(work, { recursive: true });
  if (!i.w) die('this file has no picture in it.'); if (!i.audio) die('this clip has no sound, so there is nothing to listen to.');
  const ears = own('ears'), py = ears || python(); if (!py) die('WHISPER MISSING: the program that turns speech into timed words is not on this computer (see step 1 in SKILL.md).');
  const end = to > from ? Math.min(to, i.dur) : i.dur; if (from >= end) die('that part is outside the clip.');
  ff(['-ss', String(from), '-t', String(end - from), '-i', clip, '-vn', '-ac', '1', '-ar', '16000', path.join(work, 'listen.wav')]);
  model ||= lang === 'en' ? 'small' : 'medium'; console.log(`listening to ${(end - from).toFixed(0)}s with ${ears ? 'the studio' : `Whisper "${model}"`} ...`);
  const out = path.join(work, 'listen.json'), r = spawnSync(py, [...(ears ? [] : ['-c', PY]), path.join(work, 'listen.wav'), out, model, lang], { stdio: ['ignore', 'ignore', 'pipe'], encoding: 'utf8' });
  if (r.status) die(r.stderr.split('\n').slice(-6).join('\n'));
  const d = JSON.parse(fs.readFileSync(out, 'utf8')); let n = 0; const words = [], lines = [], starts = []; for (const s of d.segments) for (const w of s) { w[1] = +(w[1] + from).toFixed(2); w[2] = +(w[2] + from).toFixed(2); }
  for (const s of d.segments) { if (!s.length) continue; lines.push(`[${n}-${n + s.length - 1}] ${s[0][1].toFixed(1)}s  ${s.map(w => w[0]).join(' ')}`); starts.push(n); for (const w of s) { words.push(w); n++; } }
  fs.writeFileSync(path.join(dir, 'transcript.json'), JSON.stringify({ clip: path.resolve(clip), dur: i.dur, w: i.w, h: i.h, lang: d.lang, heard: +end.toFixed(2), words, starts }));
  fs.writeFileSync(path.join(dir, 'transcript.txt'), lines.join('\n') + '\n');
  console.log(lines.join('\n')); console.log(`\nclip: ${i.w}x${i.h}, ${i.dur.toFixed(1)}s, language: ${d.lang}, ${n} words`);
  if (Math.min(i.w, i.h) < 480) console.log('note: this clip is small, so the speaker will look a little soft when he is big on screen.');
}

export async function cut(ffmpeg, dir, { words: range, drop, keepPauses, color }) {
  const { ff, raw, pcm } = runner(ffmpeg), T = JSON.parse(fs.readFileSync(path.join(dir, 'transcript.json'), 'utf8')), work = path.join(dir, '.work'); fs.mkdirSync(work, { recursive: true });
  const [i0, i1] = (range || '').split('-').map(Number); if (!(i1 >= i0) || !T.words[i1]) die(`say which words to keep, for example --words 0-40 (this clip has words 0-${T.words.length - 1})`);
  const snap = t => Math.round(t * FPS) / FPS, A = snap(Math.max(0, T.words[i0][1] - .12, (T.words[i0 - 1]?.[2] ?? -1) + .02)), B = snap(Math.min(T.dur, T.words[i1 + 1] || !(T.heard < T.dur) ? 1e9 : Math.max(T.heard, T.words[i1][2] + .06), T.words[i1][2] + .3, T.words[i1 + 1] ? Math.max(T.words[i1][2] + .06, T.words[i1 + 1][1] - .04) : 1e9));
  // long quiet stretches are shortened to 0.3s. Quiet is measured on the sound itself, so no word gets clipped.
  const s = pcm(T.clip, ['-ss', String(A), '-t', String(B - A)]), k = SR / 50, lv = []; for (let i = 0; i + k <= s.length; i += k) { let e = 0; for (let j = 0; j < k; j++) e += s[i + j] ** 2; lv.push(Math.sqrt(e / k)); }
  const loud = [...lv].sort((a, b) => a - b)[Math.floor(lv.length * .9)] || 1, keep = []; let at = 0, q = null, gone = 0; const cuts = [];
  lv.push(1e9); lv.forEach((v, i) => { if (v < loud * .07) { q ??= i; return; } if (q !== null) { const a = snap(q / 50 + .18), b = snap(i / 50 - .12); if (!keepPauses && b - a >= .32 && q > 0 && i < lv.length - 1) { keep.push([at, a]); cuts.push([+a.toFixed(2), +(b - a).toFixed(2)]); gone += b - a; at = b; } q = null; } }); keep.push([at, snap(s.length / SR)]);
  // words the user took out himself: their stretch of the clip goes too, from the end of the word before to the start of the word after
  const out = new Set(); for (const r of (drop || '').split(',').filter(Boolean)) { const [a, b = a] = r.split('-').map(Number); if (!(b >= a) || a <= i0 || b >= i1) die(`--drop takes words inside ${i0}-${i1}, for example --drop ${i0 + 2}-${i0 + 4}`); for (let i = a; i <= b; i++) out.add(i); }
  for (let i = i0; i <= i1; i++) if (out.has(i)) { let j = i; while (out.has(j + 1)) j++; const p = T.words[i - 1][2], q = T.words[j + 1][1], a = snap(Math.min(p + .06, (p + T.words[i][1]) / 2 + .02) - A), b = snap(Math.max(q - .06, (T.words[j][2] + q) / 2 - .02) - A); if (b > a) { const next = []; for (const [x, y] of keep) { if (y <= a || x >= b) next.push([x, y]); else { if (a - x > .001) next.push([x, a]); if (y - b > .001) next.push([b, y]); } } keep.splice(0, keep.length, ...next); } i = j; }
  const map = t => { let o = 0; for (const [a, b] of keep) { if (t <= b) return o + Math.max(0, t - a); o += b - a; } return o; };
  const voice = []; for (const [a, b] of keep) { const p = s.slice(Math.round(a * SR), Math.round(b * SR)), f = 380; for (let i = 0; i < f && i < p.length; i++) { p[i] *= i / f; p[p.length - 1 - i] *= i / f; } voice.push(p); }
  const v = new Float32Array(voice.reduce((n, p) => n + p.length, 0)); let o = 0; for (const p of voice) { v.set(p, o); o += p.length; } writeWav(path.join(work, 'voice.wav'), v); const dur = v.length / SR;
  const words = T.words.slice(i0, i1 + 1).filter((_, i) => !out.has(i0 + i)).map(([w, a, b]) => { const x = map(a - A), y = Math.max(x + .08, map(b - A)); return [w, +x.toFixed(2), +y.toFixed(2)]; });
  // the listener often starts a word too early when it follows a silence: such a word moves to where the sound really comes back
  { const e = []; for (let i = 0; i + k <= v.length; i += k) { let n = 0; for (let j = 0; j < k; j++) n += v[i + j] ** 2; e.push(Math.sqrt(n / k)); } const moved = []; let q = null; e.push(1e9); e.forEach((n, i) => { if (n < loud * .07) { q ??= i; return; } if (q !== null && i - q >= 7) { const a = q / 50, b = i / 50 - .02; let to = b; words.forEach((w, n) => { if (w[1] <= a - .05 || w[1] >= b - .04 || w[2] < b - .1) return; moved.push(`${n}:${w[0]} ${w[1]} → ${to.toFixed(2)}`); w[1] = +to.toFixed(2); w[2] = Math.max(w[2], +(to + .1).toFixed(2)); to += .1; if (words[n - 1] && words[n - 1][2] > w[1]) words[n - 1][2] = w[1]; }); for (let n = 1; n < words.length; n++) if (words[n][1] < words[n - 1][1] + .04) words[n][1] = +(words[n - 1][1] + .04).toFixed(2); } q = null; }); if (moved.length) console.log('words moved to where their sound starts: ' + moved.join(', ')); }

  // frames of the edited clip: 25 per second, 720 on the short side
  const src = path.join(work, 'src'), pick = path.join(work, 'pick'); fresh(src); fresh(pick); const wide = T.w >= T.h, W = wide ? Math.round(T.w / T.h * 360) * 2 : 720, H = wide ? 720 : Math.round(T.h / T.w * 360) * 2;
  ff(['-ss', String(A), '-t', String(B - A), '-i', T.clip, '-vf', `fps=${FPS},scale=${W}:${H}:flags=lanczos,setsar=1`, '-start_number', '0', '-q:v', '2', path.join(src, '%05d.jpg')]);
  const have = fs.readdirSync(src).length; let n = 0; for (const [a, b] of keep) for (let f = Math.round(a * FPS); f < Math.round(b * FPS); f++) fs.copyFileSync(path.join(src, String(Math.min(f, have - 1)).padStart(5, '0') + '.jpg'), path.join(pick, String(n++).padStart(5, '0') + '.jpg'));
  fresh(path.join(work, 'raw')); const seq = path.join(pick, '%05d.jpg'); ff(['-i', seq, '-vf', `scale=${wide ? 640 : 360}:-2:flags=lanczos`, '-start_number', '0', '-q:v', '3', path.join(work, 'raw', '%05d.jpg')]);

  // where the picture changes to another shot
  const tiny = raw(['-i', seq, '-vf', 'scale=64:36,format=gray', '-f', 'rawvideo']), S = 64 * 36, brk = [0]; for (let f = 1; f < n; f++) { let d = 0; for (let i = 0; i < S; i++) d += Math.abs(tiny[f * S + i] - tiny[(f - 1) * S + i]); if (d / S > 22) brk.push(f); } brk.push(n);

  let shots = [], masked = false; const mask = path.join(work, 'mask');
  if (process.platform === 'darwin' || own('person')) {
    const bin = path.join(here, 'person'); if (!fs.existsSync(bin)) { console.log('building the person finder (once) ...'); const r = spawnSync('swiftc', ['-O', path.join(here, 'person.swift'), '-o', bin], { encoding: 'utf8' }); if (r.status !== 0) console.log('could not build it, so the speaker will be shown inside a frame. To fix it: xcode-select --install'); }
    if (fs.existsSync(bin)) {
      fresh(mask); console.log(`lifting the speaker off the background: ${n} frames ...`); const N = Math.min(3, Math.max(1, os.cpus().length >> 2)), parts = [];
      for (let p = 0; p < N; p++) { const d = path.join(work, 'part' + p); fresh(d); for (let f = Math.floor(n * p / N); f < Math.floor(n * (p + 1) / N); f++) fs.linkSync(path.join(pick, String(f).padStart(5, '0') + '.jpg'), path.join(d, String(f).padStart(5, '0') + '.jpg')); parts.push(new Promise(r => spawn(bin, [d, path.join(work, 'mask' + p)], { stdio: ['ignore', 'ignore', own('person') ? 'inherit' : 'ignore'] }).on('close', r))); }
      await Promise.all(parts); let faces = []; for (let p = 0; p < N; p++) { const d = path.join(work, 'mask' + p); faces.push(...JSON.parse(fs.readFileSync(path.join(d, 'faces.json'), 'utf8'))); for (const f of fs.readdirSync(d)) if (f.endsWith('.png')) fs.renameSync(path.join(d, f), path.join(mask, f)); fs.rmSync(d, { recursive: true }); fs.rmSync(path.join(work, 'part' + p), { recursive: true }); }
      const F = Array(n).fill(null); faces.forEach(r => { if (r.face && r.face[3] > H * .07) F[+r.f.slice(0, 5)] = r.face; });
      for (let b = 1; b < brk.length; b++) { let a = null, last = 0; const end = z => { if (a !== null && z - a >= 8) { const fs_ = F.slice(a, z).filter(Boolean); if (fs_.length > (z - a) * .5) shots.push({ a, b: z, face: [0, 1, 2, 3].map(i => Math.round(med(fs_.map(f => f[i])))) }); } a = null; }; for (let f = brk[b - 1]; f < brk[b]; f++) { if (F[f]) { a ??= f; last = f; } else if (a !== null && f - last > 10) end(last + 1); } if (a !== null) end(brk[b] - last > 10 ? last + 1 : brk[b]); }
      fresh(path.join(work, 'who')); masked = shots.length > 0; const jobs = []; for (const [si, sh] of shots.entries()) { Object.assign(sh, bounds(raw, mask, sh, W, H)); for (let a = sh.a; a < sh.b; a += 60) jobs.push({ sh, si, a, b: Math.min(sh.b, a + 60) }); }
      await Promise.all(Array.from({ length: Math.min(4, os.cpus().length) }, async () => { for (let j; (j = jobs.shift());) await new Promise((r, x) => new Worker(fileURLToPath(import.meta.url), { workerData: { ...j, ffmpeg, work, W, H, color } }).on('exit', c => c ? x(new Error('cutting out failed')) : r())); }));
    }
  }
  const NW = 170, wave = Array.from({ length: NW }, (_, i) => { const a = Math.floor(v.length * i / NW), b = Math.floor(v.length * (i + 1) / NW); let e = 0; for (let j = a; j < b; j++) e += v[j] ** 2; return Math.sqrt(e / (b - a)); }), mx = Math.max(...wave);
  fs.writeFileSync(path.join(work, 'prep.json'), JSON.stringify({ n, dur: +dur.toFixed(3), W, H, masked, color: !!color, shots, cuts, wave: wave.map(x => +((x / mx) ** .8).toFixed(3)), said: words.map(w => w[0]) }));
  const file = path.join(dir, 'words.json'); if (fs.existsSync(file)) fs.copyFileSync(file, path.join(dir, 'words-before.json')); fs.writeFileSync(file, '[\n' + words.map((w, i) => ` ${JSON.stringify(w)}${i < words.length - 1 ? ',' : ''}`).join('\n') + '\n]\n');
  // one picture per shot, so whoever writes the film can see who is in each one
  if (shots.length) { const l = path.join(work, 'look'); fresh(l); shots.forEach((q, i) => fs.copyFileSync(path.join(work, 'raw', String(q.a + q.b >> 1).padStart(5, '0') + '.jpg'), path.join(l, i + '.jpg'))); ff(['-framerate', '1', '-i', path.join(l, '%d.jpg'), '-vf', `scale=-2:300,tile=${Math.min(5, shots.length)}x${Math.ceil(shots.length / 5)}:padding=8:color=gray`, '-frames:v', '1', path.join(dir, 'shots.jpg')]); fs.rmSync(l, { recursive: true }); }
  for (const d of [src, pick, mask]) fs.rmSync(d, { recursive: true, force: true });
  console.log(`\nedited clip: ${dur.toFixed(2)}s, ${words.length} words. Pauses shortened: ${cuts.length ? cuts.map(c => `${c[1]}s at ${c[0]}s`).join(', ') + ` (${gone.toFixed(1)}s in all)` : 'none'}${out.size ? `. Words taken out by the user: ${T.words.filter((_, i) => out.has(i)).map(w => w[0]).join(' ')}` : ''}`);
  console.log(words.map((w, i) => `${i}:${w[0]}@${w[1]}`).join('  '));
  if (masked) console.log('the speaker can be shown at: ' + shots.map(q => `${(q.a / FPS).toFixed(1)}-${(q.b / FPS).toFixed(1)}s${q.edge ? ' (touches the ' + q.edge + ' edge)' : ''}`).join(', ') + `\nlook at ${path.join(dir, 'shots.jpg')}: one picture for each of these, in the same order. Is it the same person in all of them?`); else console.log(fs.existsSync(path.join(here, 'person')) ? 'no face was found in this part, so the "speaker" thing has nothing to show.' : 'the speaker will be shown inside a frame (lifting him off the background works on Mac).');
}

function bounds(raw, mask, sh, W, H) {
  const w = W >> 2, h = H >> 2, b = raw(['-start_number', String(sh.a), '-i', path.join(mask, '%05d.png'), '-frames:v', String(sh.b - sh.a), '-vf', `scale=${w}:${h},format=gray`, '-f', 'rawvideo']); let x0 = w, x1 = 0, y0 = h, y1 = 0;
  const cx = (sh.face[0] + sh.face[2] / 2) / 4, col = new Float64Array(w), row = new Float64Array(h), N = b.length / (w * h); for (let f = 0; f < N; f++) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (b[f * w * h + y * w + x] > 128) { col[x]++; row[y]++; }
  for (let x = 0; x < w; x++) if (col[x] > N * .06) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); } for (let y = 0; y < h; y++) if (row[y] > N * .06) { y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  // legs and tables come and go in the mask: cut the person where he stops being steady
  const wid = Array.from({ length: h }, () => []); for (let f = 0; f < N; f++) for (let y = 0; y < h; y++) { let n = 0; for (let x = 0; x < w; x++) n += b[f * w * h + y * w + x] > 128; wid[y].push(n); }
  const chest = Math.round((sh.face[1] + sh.face[3] * 2) / 4); for (let y = chest; y <= y1; y++) { const q = [...wid[y]].sort((a, b) => a - b), big = q[Math.floor(q.length * .75)]; if (q.filter(n => n < big * .5).length > q.length * .03) { y1 = Math.max(chest, y - 6); break; } }
  const edge = [x0 < 2 && 'left', x1 > w - 3 && 'right', y0 < 1 && 'top'].filter(Boolean).join('+'), p = 8; if (x1 < x0) [x0, x1, y0, y1] = [Math.max(0, cx - 60) | 0, Math.min(w, cx + 60) | 0, 0, h];
  x0 = Math.max(0, x0 - p) * 4; y0 = Math.max(0, y0 - p) * 4; x1 = Math.min(w, x1 + p) * 4; y1 = Math.min(h, y1 + p) * 4; return { box: [x0, y0, x1 - x0 & ~1, y1 - y0 & ~1], edge };
}

// worker: one stretch of frames → who/00000.jpg (the speaker) + who/00000.png (where he is)
if (!isMainThread && workerData?.sh) {
  const { sh, a, b, ffmpeg, work, W, H, color } = workerData, { raw } = runner(ffmpeg), [bx, by, w, h] = sh.box, N = w * h, crop = `crop=${w}:${h}:${bx}:${by}`, n = b - a, C = color ? 3 : 1;
  const get = (d, e, f) => raw(['-start_number', String(a), '-i', path.join(work, d, '%05d.' + e), '-frames:v', String(n), '-vf', `scale=${W}:${H},${crop},format=${f}`, '-f', 'rawvideo']);
  const G = get('pick', 'jpg', color ? 'rgb24' : 'gray'), M = get('mask', 'png', 'gray'), oG = Buffer.alloc(n * N * C), oA = Buffer.alloc(n * N * 2), q = new Int32Array(N), from = new Int32Array(N), lab = new Int32Array(N);
  let lo = 255, hi = 0; if (!color) { const hist = new Float64Array(256); let t = 0; for (let i = 0; i < n * N; i += 3) if (M[i] > 200) { hist[G[i]]++; t++; } let c = 0; for (let i = 0; i < 256; i++) { c += hist[i]; if (c > t * .01 && lo === 255) lo = i; if (c < t * .985) hi = i; } lo = Math.min(lo, 40) * .8; hi = Math.max(hi, 150); }
  for (let f = 0; f < n; f++) {
    const m = M.subarray(f * N, (f + 1) * N), g = G.subarray(f * N * C, (f + 1) * N * C); lab.fill(0); let best = 0, bs = 0, id = 0;
    for (let i = 0; i < N; i++) if (m[i] > 110 && !lab[i]) { id++; let s = 0, e = 0; q[e++] = i; lab[i] = id; while (s < e) { const p = q[s++], x = p % w; for (const j of [x && p - 1, x < w - 1 && p + 1, p - w, p + w]) if (j !== false && j > 0 && j < N && !lab[j] && m[j] > 110) { lab[j] = id; q[e++] = j; } } if (e > bs) { bs = e; best = id; } }
    // the hand can be separate from the body for a moment: keep pieces that are at least 1.5% of the body
    const size = new Int32Array(id + 1); for (let i = 0; i < N; i++) size[lab[i]]++; const ok = l => l && (l === best || size[l] > bs * .015);
    const al = new Float32Array(N); for (let i = 0; i < N; i++) { const y = i / w | 0, x = i % w; let k = ok(lab[i]); if (!k && m[i] > 8) for (let d = 1; d < 5 && !k; d++) k = (x >= d && ok(lab[i - d])) || (x < w - d && ok(lab[i + d])) || (y >= d && ok(lab[i - d * w])) || (y < h - d && ok(lab[i + d * w])); al[i] = k ? m[i] : 0; }
    const er = (r, S) => { const t = new Float32Array(N), z = new Float32Array(N); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = 255; for (let d = -r; d <= r; d++) { const X = Math.max(0, Math.min(w - 1, x + d)); v = Math.min(v, S[y * w + X]); } t[y * w + x] = v; } for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = 255; for (let d = -r; d <= r; d++) { const Y = Math.max(0, Math.min(h - 1, y + d)); v = Math.min(v, t[Y * w + x]); } z[y * w + x] = v; } return z; };
    const thin = er(2, al), core = er(4, al); let e = 0, s = 0; from.fill(-1); for (let i = 0; i < N; i++) if (core[i] > 200) { from[i] = i; q[e++] = i; }
    while (s < e) { const p = q[s++], x = p % w; for (const j of [x ? p - 1 : -1, x < w - 1 ? p + 1 : -1, p - w, p + w]) if (j >= 0 && j < N && from[j] < 0 && al[j] > 0) { from[j] = from[p]; q[e++] = j; } }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; let v = 0, c = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const X = Math.max(0, Math.min(w - 1, x + dx)), Y = Math.max(0, Math.min(h - 1, y + dy)), k = (dx ? 1 : 2) * (dy ? 1 : 2); v += thin[Y * w + X] * k; c += k; } oA[(f * N + i) * 2] = 255; oA[(f * N + i) * 2 + 1] = v / c;
      const r = from[i] < 0 ? i : from[i]; for (let k = 0; k < C; k++) { let z = r === i ? g[i * C + k] : g[r * C + k] * .75 + g[i * C + k] * .25; if (!color) { z = Math.max(0, Math.min(1, (z - lo) / (hi - lo))); z = (z * z * (3 - 2 * z) * .5 + z * .5) * 255; } oG[(f * N + i) * C + k] = z; } }
  }
  const put = (buf, fmt, e, x) => { const r = spawnSync(ffmpeg, ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', fmt, '-s', `${w}x${h}`, '-r', '25', '-i', '-', '-start_number', String(a), ...x, path.join(work, 'who', '%05d.' + e)], { input: buf }); if (r.status) throw new Error(String(r.stderr)); };
  put(oG, color ? 'rgb24' : 'gray', 'jpg', ['-pix_fmt', color ? 'yuvj444p' : 'yuvj420p', '-q:v', '2']); put(oA, 'ya8', 'png', ['-pix_fmt', 'ya8']); parentPort.close();
}
