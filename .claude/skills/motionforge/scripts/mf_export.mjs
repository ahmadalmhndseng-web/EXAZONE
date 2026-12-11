#!/usr/bin/env node
// MOTIONFORGE export: the only sanctioned way to produce a final deliverable.
// Usage: node mf_export.mjs <project-dir> --video <file relative to project> [--name <final-name>] [--platform reels|youtube|square]
// Refuses unless: `guard export` passes (qc approved, nothing changed since), the video passes mf_qc (no FAIL), and the target does not exist.
// Writes <project>/export/<name>.mp4 + MANIFEST.json (sha256, qc verdict, approval quotes). Never overwrites, never deletes.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { out, die, parseArgs, run } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['video', 'name', 'platform']);
const proj = _[0]; if (!proj || !flags.video) die('usage: mf_export.mjs <project-dir> --video <file> [--name N] [--platform reels]');
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(proj); const video = path.resolve(root, flags.video);
if (!video.startsWith(root + path.sep)) die('video must be inside the project folder');
if (!fs.existsSync(video)) die(`video not found: ${video}`);

const g = run('node', [path.join(here, 'mf_state.mjs'), 'guard', 'export', '--project', root]);
if (g.code !== 0) die(`guard export blocked: ${g.stdout.trim() || g.stderr.trim()}`, 2);

const q = run('node', [path.join(here, 'mf_qc.mjs'), video, '--platform', flags.platform || 'reels']);
let qc; try { qc = JSON.parse(q.stdout.trim().split('\n').pop()); } catch { die('qc output unreadable', 1); }
if (qc.verdict === 'FAIL' || q.code === 2) die(`qc FAIL: ${(qc.issues || []).join('; ')}`, 2);

const state = JSON.parse(fs.readFileSync(path.join(root, 'state.json'), 'utf8'));
const name = (flags.name || `${state.project}_final`).replace(/[^\p{L}\p{N}._-]+/gu, '-');
const dir = path.join(root, 'export'); const target = path.join(dir, `${name}.mp4`);
if (fs.existsSync(target)) die(`refusing to overwrite ${target}`, 2);
fs.mkdirSync(dir, { recursive: true });
fs.copyFileSync(video, target, fs.constants.COPYFILE_EXCL);
const sha = crypto.createHash('sha256').update(fs.readFileSync(target)).digest('hex');
const manifest = { project: state.project, file: path.basename(target), sha256: sha, exported: new Date().toISOString(), qc: { verdict: qc.verdict, summary: qc.summary, issues: qc.issues },
  approvals: state.log.filter((l) => l.event === 'APPROVE').map((l) => ({ stage: l.stage, t: l.t, note: l.note || null })) };
fs.writeFileSync(path.join(dir, 'MANIFEST.json'), JSON.stringify(manifest, null, 2));
out({ ok: true, out: target, sha256: sha.slice(0, 16), qc: qc.verdict, note: 'final file written; record a project card with mf_library.mjs card' });
