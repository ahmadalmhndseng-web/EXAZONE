#!/usr/bin/env node
// MOTIONFORGE AI - approval state machine. Node >= 18, no dependencies, Windows-safe.
// Usage: node mf_state.mjs <command> [args] [--project <dir>]
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const STAGES = ['brief', 'script', 'storyboard', 'motion', 'edit-plan', 'edit', 'qc', 'export'];

// action -> stage that must be APPROVED before the action may run
const GUARDS = {
  storyboard: 'script',   // drawing the storyboard needs an approved script
  voiceover: 'script',    // never voice-over before script approval
  animate: 'storyboard',  // never animate unapproved scenes
  render: 'storyboard',   // never generate the final video before storyboard approval
  'edit-plan': 'motion',
  'final-edit': 'edit-plan', // never final-edit before editing-plan approval
  export: 'qc',           // never export before QC review + user approval
};

const args = process.argv.slice(2);
const flag = (n) => { const i = args.indexOf(n); if (i < 0) return null; const v = args[i + 1]; args.splice(i, 2); return v; };
const projectDir = flag('--project') || process.env.MF_PROJECT || '.';
const artifactArg = flag('--artifact');
const alsoArg = flag('--also');   // comma list of extra files/dirs whose hash is bound to the approval (e.g. comp)
const quoteArg = flag('--quote');  // the user's own words that authorise this approval (required for approve)
const batchOn = args.includes('--batch') ? (args.splice(args.indexOf('--batch'), 1), true) : false;
const [cmd, ...rest] = args;
const file = path.join(projectDir, 'state.json');

const now = () => new Date().toISOString();
const out = (o) => console.log(JSON.stringify(o));
const die = (msg, code = 1) => { out({ ok: false, error: msg }); process.exit(code); };

const SKIP = new Set(['node_modules', '.hyperframes', '.git', 'vendor']);
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).filter((e) => !SKIP.has(e.name)).sort((a, b) => a.name.localeCompare(b.name))
  .flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
const hashFile = (p) => {
  try {
    const abs = path.resolve(projectDir, p); const h = crypto.createHash('sha256');
    if (fs.statSync(abs).isDirectory()) for (const f of walk(abs)) { h.update(path.relative(abs, f)); h.update(fs.readFileSync(f)); }
    else h.update(fs.readFileSync(abs));
    return h.digest('hex').slice(0, 16);
  } catch { return null; }
};
const hashAlso = (list) => Object.fromEntries(list.map((x) => [x, hashFile(x)]));
const load = () => {
  if (!fs.existsSync(file)) die(`no state.json in "${projectDir}". Run: init <slug>`);
  return JSON.parse(fs.readFileSync(file, 'utf8'));
};
const save = (s) => { s.updated = now(); fs.writeFileSync(file, JSON.stringify(s, null, 2)); };
const log = (s, event, note) => s.log.push({ t: now(), stage: s.current, event, ...(note ? { note } : {}) });

// An approved artifact that changed on disk loses its approval.
const revalidate = (s) => {
  const revoked = [];
  for (const name of STAGES) {
    const st = s.stages[name];
    const alsoChanged = st.also && Object.entries(st.also).some(([f, h]) => hashFile(f) !== h);
    if (st.status === 'approved' && ((st.artifact && st.hash && hashFile(st.artifact) !== st.hash) || alsoChanged)) {
      st.status = 'awaiting_approval'; if (st.artifact) st.hash = hashFile(st.artifact); if (st.also) st.also = hashAlso(Object.keys(st.also)); revoked.push(name);
      s.current = name; log(s, 'approval-revoked', 'artifact changed after approval');
    }
  }
  if (revoked.length) for (const n of STAGES.slice(STAGES.indexOf(revoked[0]) + 1)) {
    if (['approved', 'in_progress'].includes(s.stages[n].status)) s.stages[n].status = 'pending';
  }
  return revoked;
};
const summary = (s) => ({
  ok: true, project: s.project, current: s.current, paused: s.paused,
  stages: Object.fromEntries(STAGES.map((n) => [n, s.stages[n].status + (s.stages[n].revision ? `#r${s.stages[n].revision}` : '')])),
});

switch (cmd) {
  case 'init': {
    const slug = rest[0]; if (!slug) die('usage: init <slug>');
    fs.mkdirSync(projectDir, { recursive: true });
    if (fs.existsSync(file)) die('state.json already exists; refusing to overwrite');
    const s = { project: slug, created: now(), updated: now(), current: STAGES[0], paused: false, log: [],
      stages: Object.fromEntries(STAGES.map((n, i) => [n, { status: i === 0 ? 'in_progress' : 'pending', revision: 0, artifact: null, hash: null }])) };
    save(s); out(summary(s)); break;
  }
  case 'status': { const s = load(); const r = revalidate(s); out({ ...summary(s), would_revoke: r, note: r.length ? 'read-only: run `sync` to persist the revocation' : undefined }); break; } // read-only: never writes
  case 'sync': { const s = load(); const r = revalidate(s); if (r.length) save(s); out({ ...summary(s), revoked: r }); break; }
  case 'submit': { // mark current stage ready for the user's review
    const s = load(); const st = s.stages[s.current];
    if (s.paused) die('project is paused; run: resume', 2);
    if (st.status !== 'in_progress') die(`stage "${s.current}" is ${st.status}, not in_progress`);
    if (artifactArg) { st.artifact = artifactArg; st.hash = hashFile(artifactArg); if (!st.hash) die(`artifact not found: ${artifactArg}`); }
    if (alsoArg) { const list = alsoArg.split(',').map((x) => x.trim()).filter(Boolean); const h = hashAlso(list); const miss = list.filter((x) => !h[x]); if (miss.length) die(`--also not found: ${miss.join(', ')}`); st.also = h; }
    st.status = 'awaiting_approval'; log(s, 'submitted', artifactArg); save(s); out(summary(s)); break;
  }
  case 'approve': {
    const s = load(); const st = s.stages[s.current];
    if (s.paused) die('project is paused; run: resume', 2);
    if (st.status !== 'awaiting_approval') die(`stage "${s.current}" is ${st.status}; nothing to approve`);
    if (!quoteArg || quoteArg.trim().length < 4) die('approve requires --quote "<the user\'s own words>" (copied verbatim from the user\'s message)', 3);
    if (batchOn && ['qc', 'export'].includes(s.current)) die('batch approval is not allowed for qc/export: each needs its own explicit APPROVE', 3);
    if (st.artifact && hashFile(st.artifact) !== st.hash) die('artifact changed since submit; resubmit it');
    if (st.also && Object.entries(st.also).some(([f, h]) => hashFile(f) !== h)) die('bound files (--also) changed since submit; resubmit it');
    st.status = 'approved'; log(s, 'APPROVE', `${batchOn ? '[batch] ' : ''}quote: ${quoteArg.trim().slice(0, 200)}`);
    const next = STAGES[STAGES.indexOf(s.current) + 1];
    if (next) { s.current = next; s.stages[next].status = 'in_progress'; } else { s.current = 'done'; }
    save(s); out(summary(s)); break;
  }
  case 'revise': { // same stage, back to work, note recorded
    const s = load(); const st = s.stages[s.current];
    if (st.status !== 'awaiting_approval') die(`stage "${s.current}" is ${st.status}; nothing to revise`);
    st.status = 'in_progress'; st.revision += 1; log(s, 'REVISE', rest.join(' ') || '(no note)');
    save(s); out(summary(s)); break;
  }
  case 'reject': { // discard the stage output, start the stage over
    const s = load(); const st = s.stages[s.current];
    if (st.status !== 'awaiting_approval') die(`stage "${s.current}" is ${st.status}; nothing to reject`);
    st.status = 'in_progress'; st.artifact = null; st.hash = null; st.revision += 1;
    log(s, 'REJECT', rest.join(' ') || '(no note)'); save(s); out(summary(s)); break;
  }
  case 'pause': { const s = load(); s.paused = true; log(s, 'PAUSE'); save(s); out(summary(s)); break; }
  case 'resume': { const s = load(); s.paused = false; log(s, 'resume'); save(s); out(summary(s)); break; }
  case 'guard': { // exit 0 = allowed, exit 2 = blocked
    const action = rest[0]; const need = GUARDS[action];
    if (!need) die(`unknown action "${action}". Known: ${Object.keys(GUARDS).join(', ')}`);
    const s = load(); revalidate(s); // in memory only: guard never writes state.json (use `sync` to persist)
    if (s.paused) die('project is paused', 2);
    const ok = s.stages[need].status === 'approved';
    out({ ok, action, requires: need, status: s.stages[need].status });
    process.exit(ok ? 0 : 2);
  }
  default:
    die('commands: init <slug> | status (read-only) | sync | submit [--artifact file] [--also a,b] | approve --quote "<user words>" [--batch] | revise <note> | reject <note> | pause | resume | guard <action>');
}
