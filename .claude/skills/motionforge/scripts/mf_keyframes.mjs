#!/usr/bin/env node
// Scene-based keyframe extraction with FFmpeg only (no OpenCV / PySceneDetect).
// Usage: node mf_keyframes.mjs <video> [--max 12] [--threshold 0.3] [--width 512] [--cache dir]
// Output: JSON listing scene-change times and JPG frame paths. Cached by file key + options.
import fs from 'node:fs';
import path from 'node:path';
import { out, die, parseArgs, run, need, fileKey, cacheDir, readCache, writeCache, probe } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['max', 'threshold', 'width', 'cache']);
const file = _[0];
if (!file || !fs.existsSync(file)) die('usage: mf_keyframes.mjs <video> [--max 12] [--threshold 0.3] [--width 512]');
need('ffmpeg'); need('ffprobe');

const max = Math.max(1, Number(flags.max) || 12);
const thr = Number(flags.threshold) || 0.3;
const width = Number(flags.width) || 512;
const key = fileKey(file); const dir = cacheDir(flags, key);
const tag = `kf_${max}_${thr}_${width}`;
const hit = readCache(dir, `${tag}.json`);
if (hit && hit.frames.every((f) => fs.existsSync(f.path))) { out({ ok: true, cached: true, key, ...hit }); process.exit(0); }

const info = readCache(dir, 'probe.json') || (() => { const p = probe(file); writeCache(dir, 'probe.json', p); return p; })();
if (!info.has_video) die('no video stream');
const dur = info.duration;

// 1) scene changes (analysis at low res for speed)
const r = run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-vf', `scale=320:-2,select='gt(scene,${thr})',showinfo`, '-an', '-f', 'null', '-']);
let times = [...r.stderr.matchAll(/pts_time:([\d.]+)/g)].map((m) => +m[1]).filter((t) => t < dur);
let method = 'scene';
// 2) always include the very start; if too few scenes, fall back to uniform sampling
times = [0.05, ...times.filter((t) => t > 0.3)];
if (times.length < 3) { method = 'uniform'; const n = Math.min(max, Math.max(3, Math.round(dur / 2))); times = Array.from({ length: n }, (_, i) => +(((i + 0.5) * dur) / n).toFixed(2)); }
// 3) cap by evenly thinning
if (times.length > max) times = Array.from({ length: max }, (_, i) => times[Math.round((i * (times.length - 1)) / (max - 1 || 1))]);
times = [...new Set(times.map((t) => +t.toFixed(2)))];

const frames = [];
for (const t of times) {
  const p = path.join(dir, `${tag}_${String(t).replace('.', '_')}.jpg`);
  if (!fs.existsSync(p)) {
    const e = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-ss', String(t), '-i', file, '-frames:v', '1', '-vf', `scale=${width}:-2`, '-q:v', '4', p]);
    if (e.code !== 0 || !fs.existsSync(p)) continue;
  }
  frames.push({ t, path: p });
}
const result = { method, duration: dur, count: frames.length, frames };
writeCache(dir, `${tag}.json`, result);
out({ ok: true, cached: false, key, ...result });
