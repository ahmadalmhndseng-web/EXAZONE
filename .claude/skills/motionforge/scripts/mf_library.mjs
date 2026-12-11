#!/usr/bin/env node
// MOTIONFORGE learning library: local, file-based, searched via a small index (never load it whole).
// This stores documented project knowledge. It is NOT model training.
// Usage: node mf_library.mjs <cmd> [flags]   (library root: --lib dir | ./video-projects/_library)
//   init
//   seed                                         import bundled starter presets (idempotent)
//   search [--type T] [--kind K] [--tags a,b] [--q text] [--min-rating N] [--limit 3]
//   show <id>
//   add --type style|preset|template|project --name N --summary S [--kind motion|transitions|camera|typography|sound] [--tags a,b] [--rating N] [--ref path] [--body text | --body-file file]
//   rate <id> <1-5> [--note text]
//   feedback <text> [--project slug]
//   lesson <text>                                (lessons.md is capped at 20 lines)
//   card --project slug --summary S [--worked t] [--failed t] [--styles a,b] [--rating N] [--minutes N] [--update]   project card (closes a project)
//   feedback-list [--project slug] [--limit 5]   read back the latest user feedback
//   add never duplicates: same type+kind+name is refused unless --update
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { out, die, parseArgs } from './mf_lib.mjs';

const VF = ['worked', 'failed', 'styles', 'minutes', 'lib', 'type', 'kind', 'tags', 'q', 'min-rating', 'limit', 'name', 'summary', 'rating', 'ref', 'body', 'body-file', 'project', 'note'];
const { _, flags } = parseArgs(process.argv.slice(2), VF);
const [cmd, ...pos] = _;
const root = path.resolve(flags.lib || path.join('video-projects', '_library'));
const indexFile = path.join(root, 'index.json');
const TYPES = ['style', 'preset', 'template', 'project'];
const KINDS = ['motion', 'transitions', 'camera', 'typography', 'sound'];
const slug = (s) => s.toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 48) || 'item';
const tagsOf = (s) => (s ? String(s).split(',').map((x) => x.trim().toLowerCase()).filter(Boolean) : []);
const ensure = () => { for (const d of ['projects', 'styles', 'templates', ...KINDS.map((k) => path.join('presets', k))]) fs.mkdirSync(path.join(root, d), { recursive: true }); if (!fs.existsSync(indexFile)) fs.writeFileSync(indexFile, '[]'); };
// Path safety: library files must stay inside the library root; --body-file must be a small file inside the current folder.
const inside = (base, target) => { const rel = path.relative(base, path.resolve(base, target)); return rel && !rel.startsWith('..') && !path.isAbsolute(rel); };
const safeBodyFile = (f) => {
  const abs = path.resolve(f); if (!inside(process.cwd(), abs)) die('--body-file must be inside the current folder', 2);
  if (!fs.existsSync(abs) || fs.statSync(abs).size > 20 * 1024) die('--body-file must exist and be <= 20 KB', 2);
  return fs.readFileSync(abs, 'utf8');
};
const loadIndex = () => { if (!fs.existsSync(indexFile)) die(`no library at ${root}. Run: init`); return JSON.parse(fs.readFileSync(indexFile, 'utf8')); };
const saveIndex = (ix) => fs.writeFileSync(indexFile, JSON.stringify(ix, null, 1));
const dirFor = (e) => (e.type === 'preset' ? path.join('presets', e.kind) : e.type === 'project' ? 'projects' : e.type + 's');
const compact = (e) => ({ id: e.id, type: e.type, kind: e.kind, name: e.name, tags: e.tags, rating: e.rating, summary: e.summary, ref: e.ref, path: e.path });

function addEntry(ix, e) {
  if (!TYPES.includes(e.type)) die(`--type must be one of ${TYPES.join(', ')}`);
  if (e.type === 'preset' && !KINDS.includes(e.kind)) die(`preset needs --kind ${KINDS.join('|')}`);
  if (!e.name || !e.summary) die('--name and --summary are required');
  let id = `${e.type}-${e.kind ? e.kind + '-' : ''}${slug(e.name)}`; let n = 2; const base = id;
  while (ix.some((x) => x.id === id)) id = `${base}-${n++}`;
  const entry = { id, type: e.type, kind: e.kind || null, name: e.name, tags: e.tags || [], rating: e.rating ?? null, summary: e.summary.slice(0, 200), ref: e.ref || null, source: e.source || 'user', created: new Date().toISOString().slice(0, 10) };
  entry.path = path.join(dirFor(entry), `${id}.md`).replace(/\\/g, '/');
  const body = `# ${entry.name}\n\n${entry.summary}\n\n${e.body ? e.body + '\n' : ''}${entry.ref ? `\nReference: ${entry.ref}\n` : ''}\nTags: ${entry.tags.join(', ')}\n`;
  fs.writeFileSync(path.join(root, entry.path), body);
  ix.push(entry); return entry;
}

const FB_CAP = 200; // feedback.jsonl keeps only the newest 200 lines so it can never bloat context
function appendFeedback(o) {
  const f = path.join(root, 'feedback.jsonl'); const lines = fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').filter(Boolean) : [];
  lines.push(JSON.stringify(o)); fs.writeFileSync(f, lines.slice(-FB_CAP).join('\n') + '\n');
}

switch (cmd) {
  case 'feedback-list': {
    const f = path.join(root, 'feedback.jsonl'); const limit = Number(flags.limit) || 5;
    const rows = fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)).filter((x) => !flags.project || x.project === flags.project) : [];
    out({ ok: true, count: Math.min(rows.length, limit), results: rows.slice(-limit).map((x) => ({ t: x.t.slice(0, 10), project: x.project || x.id || null, text: String(x.text).slice(0, 200) })) }); break;
  }
  case 'card': {
    ensure(); if (!flags.project || !flags.summary) die('usage: card --project <slug> --summary <text> [--worked t] [--failed t] [--styles a,b] [--rating 1-5] [--minutes N] [--update]');
    const ix = loadIndex(); const rating = flags.rating ? Number(flags.rating) : null; if (rating !== null && !(rating >= 1 && rating <= 5)) die('rating is 1-5');
    const body = [flags.worked && `Worked: ${flags.worked}`, flags.failed && `Did not work: ${flags.failed}`, flags.minutes && `Time: ${flags.minutes} min`].filter(Boolean).join('\n');
    const dup = ix.find((x) => x.type === 'project' && x.name === flags.project);
    if (dup && !flags.update) die(`card for ${flags.project} already exists (${dup.id}); use --update`, 2);
    if (dup) { ix.splice(ix.indexOf(dup), 1); if (inside(root, dup.path)) { try { fs.unlinkSync(path.resolve(root, dup.path)); } catch {} } }
    const e = addEntry(ix, { type: 'project', name: flags.project, summary: flags.summary + (flags.worked ? ' | ' + flags.worked : ''), tags: tagsOf(flags.styles), rating, body, source: 'card' });
    saveIndex(ix); out({ ok: true, ...compact(e) }); break;
  }
  case 'init': ensure(); fs.existsSync(path.join(root, 'lessons.md')) || fs.writeFileSync(path.join(root, 'lessons.md'), ''); out({ ok: true, root, entries: loadIndex().length }); break;
  case 'seed': {
    ensure(); const ix = loadIndex();
    const seed = JSON.parse(fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'library-seed', 'presets.json'), 'utf8'));
    let added = 0;
    for (const s of seed) { if (ix.some((x) => x.source === 'seed' && x.name === s.name && x.type === s.type && x.kind === (s.kind || null))) continue; addEntry(ix, { ...s, source: 'seed' }); added++; }
    saveIndex(ix); out({ ok: true, added, total: ix.length }); break;
  }
  case 'search': {
    const ix = loadIndex(); const want = tagsOf(flags.tags); const q = (flags.q || '').toLowerCase().split(/\s+/).filter(Boolean);
    const minR = flags['min-rating'] ? Number(flags['min-rating']) : null; const limit = Number(flags.limit) || 3;
    const scored = ix.filter((e) => (!flags.type || e.type === flags.type) && (!flags.kind || e.kind === flags.kind) && (minR === null || e.rating === null || e.rating >= minR))
      .map((e) => {
        const hay = `${e.name} ${e.summary} ${e.tags.join(' ')}`.toLowerCase();
        const s = want.filter((t) => e.tags.includes(t)).length * 3 + q.filter((w) => hay.includes(w)).length * 2 + (e.rating ? e.rating * 0.5 : 0);
        return { e, s, rel: want.length + q.length === 0 ? 1 : want.filter((t) => e.tags.includes(t)).length + q.filter((w) => hay.includes(w)).length };
      }).filter((x) => x.rel > 0).sort((a, b) => b.s - a.s).slice(0, limit);
    out({ ok: true, count: scored.length, note: 'unrated = not yet tested in a real project', results: scored.map((x) => compact(x.e)) }); break;
  }
  case 'show': { const e = loadIndex().find((x) => x.id === pos[0]); if (!e) die(`no entry ${pos[0]}`); if (!inside(root, e.path)) die('entry path escapes the library', 2); out({ ok: true, ...compact(e), content: fs.readFileSync(path.join(root, e.path), 'utf8') }); break; }
  case 'add': {
    ensure(); const ix = loadIndex();
    const body = flags['body-file'] ? safeBodyFile(flags['body-file']) : flags.body;
    const rating = flags.rating ? Number(flags.rating) : null; if (rating !== null && !(rating >= 1 && rating <= 5)) die('rating is 1-5');
    const dup = ix.find((x) => x.type === flags.type && (x.kind || null) === (flags.kind || null) && x.name.toLowerCase() === String(flags.name || '').toLowerCase());
    if (dup && !flags.update) die(`already exists: ${dup.id}. Use rate/--update instead of adding a duplicate`, 2);
    if (dup) { dup.summary = String(flags.summary || dup.summary).slice(0, 200); dup.tags = tagsOf(flags.tags).length ? tagsOf(flags.tags) : dup.tags; if (rating !== null) dup.rating = rating; fs.writeFileSync(path.join(root, dup.path), `# ${dup.name}\n\n${dup.summary}\n\n${body ? body + '\n' : ''}\nTags: ${dup.tags.join(', ')}\n`); saveIndex(ix); out({ ok: true, updated: true, ...compact(dup) }); break; }
    const e = addEntry(ix, { type: flags.type, kind: flags.kind, name: flags.name, summary: flags.summary, tags: tagsOf(flags.tags), rating, ref: flags.ref, body });
    saveIndex(ix); out({ ok: true, ...compact(e) }); break;
  }
  case 'rate': {
    const ix = loadIndex(); const e = ix.find((x) => x.id === pos[0]); const r = Number(pos[1]);
    if (!e) die(`no entry ${pos[0]}`); if (!(r >= 1 && r <= 5)) die('usage: rate <id> <1-5> [--note text]');
    e.rating = r; saveIndex(ix);
    if (flags.note) appendFeedback({ t: new Date().toISOString(), id: e.id, rating: r, text: flags.note });
    out({ ok: true, id: e.id, rating: r }); break;
  }
  case 'feedback': {
    ensure(); const text = pos.join(' '); if (!text) die('usage: feedback <text> [--project slug]');
    appendFeedback({ t: new Date().toISOString(), project: flags.project || null, text }); out({ ok: true }); break;
  }
  case 'lesson': {
    ensure(); const f = path.join(root, 'lessons.md'); const text = pos.join(' ').trim(); if (!text) die('usage: lesson <text>');
    const lines = fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').filter(Boolean) : [];
    if (lines.length >= 20) die('lessons.md already has 20 lines. Consolidate it first (merge/remove the least useful) so it stays cheap to load.', 2);
    fs.appendFileSync(f, `- ${text.replace(/\n/g, ' ')}\n`); out({ ok: true, lines: lines.length + 1 }); break;
  }
  default: die('commands: init | seed | search | show <id> | add | rate <id> <1-5> | feedback <text> | lesson <text>');
}
