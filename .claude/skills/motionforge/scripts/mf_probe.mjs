#!/usr/bin/env node
// Usage: node mf_probe.mjs <video> [--cache dir]   -> compact JSON about the file (cached)
//        node mf_probe.mjs --env                    -> which tools are available
import fs from 'node:fs';
import { out, die, parseArgs, run, need, fileKey, cacheDir, readCache, writeCache, probe } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['cache']);

if (flags.env) {
  const ver = (bin, a) => { const r = run(bin, a); return r.code === 0 ? (r.stdout || r.stderr).split('\n')[0].trim() : null; };
  out({
    ok: true, platform: process.platform, node: process.version,
    ffmpeg: ver('ffmpeg', ['-version']), ffprobe: ver('ffprobe', ['-version']),
    python: ver('python', ['--version']) || ver('python3', ['--version']),
    hyperframes: 'run `npx --yes hyperframes@0.10.35 doctor` for the engine check',
  });
  process.exit(0);
}

const file = _[0];
if (!file || !fs.existsSync(file)) die('usage: mf_probe.mjs <video> [--cache dir] | --env');
need('ffprobe');
const key = fileKey(file); const dir = cacheDir(flags, key);
let data = readCache(dir, 'probe.json'); const cached = !!data;
if (!data) { data = probe(file); writeCache(dir, 'probe.json', data); }
out({ ok: true, cached, key, ...data });
