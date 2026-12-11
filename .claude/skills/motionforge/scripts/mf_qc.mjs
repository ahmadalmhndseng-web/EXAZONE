#!/usr/bin/env node
// Technical QC of a rendered video using FFmpeg only. Short report by default.
// Usage: node mf_qc.mjs <video> [--platform reels|youtube|square] [--max-duration S] [--verbose]
// Exit code: 0 = pass/warn only, 2 = at least one FAIL. Creative review is NOT covered; it is the user's APPROVE.
import fs from 'node:fs';
import { out, die, parseArgs, run, need, probe } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['platform', 'max-duration']);
const file = _[0];
if (!file || !fs.existsSync(file)) die('usage: mf_qc.mjs <video> [--platform reels|youtube|square] [--max-duration S]');
need('ffmpeg'); need('ffprobe');

const PLATFORMS = {
  reels: { w: 1080, h: 1920, maxDur: 90 },
  youtube: { w: 1920, h: 1080, maxDur: null },
  square: { w: 1080, h: 1080, maxDur: 60 },
};
const plat = PLATFORMS[flags.platform || 'reels'];
if (!plat) die(`unknown platform. Use: ${Object.keys(PLATFORMS).join(', ')}`);

const checks = []; const add = (name, level, detail) => checks.push({ name, level, detail });
const p = probe(file);

add('video-stream', p.has_video ? 'pass' : 'fail', p.has_video ? `${p.width}x${p.height}` : 'no video stream');
if (p.has_video) {
  add('resolution', p.width === plat.w && p.height === plat.h ? 'pass' : (p.width / p.height).toFixed(2) === (plat.w / plat.h).toFixed(2) ? 'warn' : 'fail', `${p.width}x${p.height}, expected ${plat.w}x${plat.h}`);
  add('fps', p.fps >= 24 ? 'pass' : 'warn', `${p.fps}`);
  add('codec', p.vcodec === 'h264' && p.pix_fmt === 'yuv420p' ? 'pass' : 'warn', `${p.vcodec}/${p.pix_fmt} (h264/yuv420p plays everywhere)`);
}
const maxDur = flags['max-duration'] ? Number(flags['max-duration']) : plat.maxDur;
if (maxDur) add('duration', p.duration <= maxDur ? 'pass' : 'warn', `${p.duration}s (limit ${maxDur}s)`);
add('audio-stream', p.has_audio ? 'pass' : 'warn', p.has_audio ? `${p.acodec} ${p.channels}ch` : 'no audio');

// Loudness (EBU R128). Target about -14 LUFS for social, true peak <= -1 dBTP.
if (p.has_audio) {
  const r = run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']);
  const sum = r.stderr.slice(r.stderr.lastIndexOf('Summary:'));
  const I = sum.match(/I:\s+(-?[\d.]+) LUFS/); const TP = sum.match(/Peak:\s+(-?[\d.]+) dBFS/);
  if (I) { const v = +I[1]; add('loudness', v >= -16 && v <= -12 ? 'pass' : v < -23 ? 'fail' : 'warn', `${v} LUFS (target -14)`); }
  if (TP) { const v = +TP[1]; add('true-peak', v <= -1 ? 'pass' : v > 0 ? 'fail' : 'warn', `${v} dBTP (max -1)`); }
  const s = run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-vn', '-af', 'silencedetect=n=-50dB:d=1', '-f', 'null', '-']);
  const sil = [...s.stderr.matchAll(/silence_start: ([\d.]+)/g)].map((m) => +m[1]);
  add('dead-air', sil.length === 0 ? 'pass' : 'warn', sil.length ? `${sil.length} silence(s) >1s, first at ${sil[0].toFixed(1)}s` : 'none');
}

// Black frames and frozen frames (video).
if (p.has_video) {
  const b = run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-an', '-vf', 'blackdetect=d=0.3:pix_th=0.05', '-f', 'null', '-']);
  const blk = [...b.stderr.matchAll(/black_start:([\d.]+) black_end:([\d.]+)/g)].map((m) => [+m[1], +m[2]]);
  const edgeOnly = blk.every(([s, e]) => s < 0.1 || e >= p.duration - 0.1);
  add('black-frames', blk.length === 0 ? 'pass' : edgeOnly ? 'warn' : 'fail', blk.length ? blk.map((x) => `${x[0]}-${x[1]}s`).join(', ') : 'none');
  const f = run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-an', '-vf', 'freezedetect=n=0.003:d=2', '-f', 'null', '-']);
  const fr = [...f.stderr.matchAll(/freeze_start: ([\d.]+)/g)].map((m) => +m[1]);
  add('frozen-video', fr.length === 0 ? 'pass' : 'warn', fr.length ? `${fr.length} freeze(s) >2s, first at ${fr[0].toFixed(1)}s (ok if intentional hold)` : 'none');
}

const fails = checks.filter((c) => c.level === 'fail'); const warns = checks.filter((c) => c.level === 'warn');
const verdict = fails.length ? 'FAIL' : warns.length ? 'PASS_WITH_WARNINGS' : 'PASS';
const result = { ok: !fails.length, verdict, platform: flags.platform || 'reels', summary: `${checks.length - fails.length - warns.length} pass, ${warns.length} warn, ${fails.length} fail`,
  issues: [...fails, ...warns].map((c) => `${c.level.toUpperCase()} ${c.name}: ${c.detail}`),
  note: 'Technical checks only. Creative approval still requires the user.' };
if (flags.verbose) result.checks = checks;
out(result);
process.exit(fails.length ? 2 : 0);
