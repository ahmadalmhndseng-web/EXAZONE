#!/usr/bin/env node
// Replace/attach the audio of an already rendered video WITHOUT re-rendering (video stream is copied, ~1 second instead of ~50).
// Usage: node mf_mux.mjs <video> <audio> <out.mp4>
// Refuses to overwrite. Audio is encoded AAC 192k; faststart; output is trimmed to the video's duration.
import fs from 'node:fs';
import { out, die, run, need } from './mf_lib.mjs';
need('ffmpeg');
const [v, a, o] = process.argv.slice(2);
if (!v || !a || !o) die('usage: mf_mux.mjs <video> <audio> <out.mp4>');
for (const f of [v, a]) if (!fs.existsSync(f)) die(`not found: ${f}`);
if (fs.existsSync(o)) die(`refusing to overwrite ${o}`, 2);
const dur = (f) => Number(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', f]).stdout.trim()) || 0;
const r = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-i', v, '-i', a, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', String(dur(v)), '-movflags', '+faststart', o]);
if (r.code !== 0) die(`mux failed: ${r.stderr.trim().split('\n').pop()}`);
out({ ok: true, out: o, video_duration: +dur(v).toFixed(2), audio_duration: +dur(a).toFixed(2), output_duration: +dur(o).toFixed(2), note: 'video stream copied, no re-render; run mf_qc on the result' });
