// Shared helpers for MOTIONFORGE scripts. Node >= 18, no dependencies, no shell (Windows-safe).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';

export const out = (o) => console.log(JSON.stringify(o));
export const die = (msg, code = 1) => { out({ ok: false, error: msg }); process.exit(code); };

// Minimal flag parser: returns { _: positional[], flags }. Booleans are flags with no value.
export function parseArgs(argv, valueFlags = []) {
  const _ = []; const flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) { const k = a.slice(2); flags[k] = valueFlags.includes(k) ? argv[++i] : true; }
    else _.push(a);
  }
  return { _, flags };
}

// Run a binary without a shell. Returns { code, stdout, stderr }.
export function run(bin, args) {
  const r = spawnSync(bin, args, { encoding: 'utf8', maxBuffer: 256 * 1024 * 1024, windowsHide: true });
  if (r.error) return { code: -1, stdout: '', stderr: String(r.error.message) };
  return { code: r.status, stdout: r.stdout || '', stderr: r.stderr || '' };
}

export function need(bin) {
  const r = run(bin, ['-version']);
  if (r.code !== 0) die(`${bin} not found on PATH. Install FFmpeg (Windows: winget install Gyan.FFmpeg) and reopen the terminal.`, 3);
}

// Cheap content key: size + mtime + hash of first and last 256KB. Fast even for huge videos.
export function fileKey(file) {
  const st = fs.statSync(file); const fd = fs.openSync(file, 'r'); const h = crypto.createHash('sha256');
  const chunk = Buffer.alloc(256 * 1024);
  for (const pos of [0, Math.max(0, st.size - chunk.length)]) { const n = fs.readSync(fd, chunk, 0, chunk.length, pos); h.update(chunk.subarray(0, n)); }
  fs.closeSync(fd); h.update(`${st.size}:${Math.floor(st.mtimeMs)}`);
  return h.digest('hex').slice(0, 16);
}

export function cacheDir(flags, key) {
  const root = flags.cache || process.env.MF_CACHE || path.join(process.cwd(), '.mf-cache');
  const d = path.join(root, key); fs.mkdirSync(d, { recursive: true }); return d;
}

export function readCache(dir, name) { try { return JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8')); } catch { return null; } }
export function writeCache(dir, name, data) { fs.writeFileSync(path.join(dir, name), JSON.stringify(data)); }

export function probe(file) {
  const r = run('ffprobe', ['-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', file]);
  if (r.code !== 0) die(`ffprobe failed: ${r.stderr.trim().split('\n').pop()}`);
  const j = JSON.parse(r.stdout);
  const v = (j.streams || []).find((s) => s.codec_type === 'video');
  const a = (j.streams || []).find((s) => s.codec_type === 'audio');
  const [n, d] = (v?.avg_frame_rate || '0/1').split('/').map(Number);
  const rot = Number(v?.side_data_list?.find((x) => x.rotation !== undefined)?.rotation ?? v?.tags?.rotate ?? 0);
  const swap = Math.abs(rot) === 90 || Math.abs(rot) === 270;
  return {
    duration: +Number(j.format?.duration || v?.duration || 0).toFixed(3),
    width: swap ? v?.height : v?.width, height: swap ? v?.width : v?.height, rotation: rot,
    fps: d ? +(n / d).toFixed(3) : null, vcodec: v?.codec_name || null, pix_fmt: v?.pix_fmt || null,
    acodec: a?.codec_name || null, channels: a?.channels || 0, sample_rate: a ? Number(a.sample_rate) : null,
    size_mb: +(Number(j.format?.size || 0) / 1048576).toFixed(2), has_video: !!v, has_audio: !!a,
  };
}
