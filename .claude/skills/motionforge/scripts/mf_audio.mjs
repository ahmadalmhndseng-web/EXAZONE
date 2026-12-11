#!/usr/bin/env node
// MOTIONFORGE audio toolkit. FFmpeg + Node only. No network, no paid APIs, no downloads, never generates voice.
// Usage:
//   node mf_audio.mjs plan-init <audio-plan.json>
//   node mf_audio.mjs import-vo <in> <out.wav> [--lufs -16]            human voice-over: clean ends + two-pass loudness
//   node mf_audio.mjs bpm <audio-file> [--min 70] [--max 180]          local tempo estimate (energy autocorrelation)
//   node mf_audio.mjs music-check <audio-plan.json>                    license + file facts for the music entry
//   node mf_audio.mjs mix <audio-plan.json> <out.wav> [--length 20] [--lufs -14] [--tp -1.5] [--duck 8]
// audio-plan.json: { "vo": {file,provider,status}, "music": {file,source,license,proof,bpm}, "sfx": {file}, "mix": {...} }
// Paths in the plan are relative to the plan's folder. Music WITHOUT source+license+proof is refused by `mix`.
import fs from 'node:fs';
import path from 'node:path';
import { out, die, parseArgs, run, need } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['lufs', 'tp', 'length', 'min', 'max', 'duck']);
const [cmd, a, b] = _;
need('ffmpeg');

const TEMPLATE = {
  vo: { file: null, provider: 'human|elevenlabs|edge-tts|other', status: 'none|recorded|approved-sample|final' },
  music: { file: null, source: '', license: '', proof: '', bpm: null },
  sfx: { file: null },
  mix: { lufs: -14, tp: -1.5, length: 20, music_gain_db: -18, duck_db: 8 },
};
const loadPlan = (p) => { if (!p || !fs.existsSync(p)) die(`plan not found: ${p}`); return { plan: JSON.parse(fs.readFileSync(p, 'utf8')), dir: path.dirname(path.resolve(p)) }; };
const abs = (dir, f) => (f ? path.resolve(dir, f) : null);
const dur = (f) => Number(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', f]).stdout.trim()) || 0;

// Two-pass EBU R128 normalisation: measure, then apply linearly with the measured values.
function loudnormTwoPass(input, output, I, TP, pre = []) {
  const m = run('ffmpeg', ['-hide_banner', '-nostats', '-i', input, '-af', [...pre, `loudnorm=I=${I}:TP=${TP}:LRA=11:print_format=json`].join(','), '-f', 'null', '-']);
  const j = m.stderr.slice(m.stderr.lastIndexOf('{'));
  let s; try { s = JSON.parse(j.slice(0, j.lastIndexOf('}') + 1)); } catch { die('loudness measure failed'); }
  const af = [...pre, `loudnorm=I=${I}:TP=${TP}:LRA=11:measured_I=${s.input_i}:measured_TP=${s.input_tp}:measured_LRA=${s.input_lra}:measured_thresh=${s.input_thresh}:offset=${s.target_offset}:linear=true`].join(',');
  const r = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', input, '-af', af, '-ar', '48000', '-ac', '2', output]);
  if (r.code !== 0) die(`normalise failed: ${r.stderr.trim().split('\n').pop()}`);
  return { measured_lufs: Number(s.input_i), measured_tp: Number(s.input_tp) };
}

switch (cmd) {
  case 'plan-init': {
    if (!a) die('usage: plan-init <audio-plan.json>');
    if (fs.existsSync(a)) die('plan already exists; refusing to overwrite');
    fs.writeFileSync(a, JSON.stringify(TEMPLATE, null, 2)); out({ ok: true, plan: a }); break;
  }
  case 'import-vo': {
    if (!a || !b) die('usage: import-vo <in> <out.wav> [--lufs -16]');
    if (!fs.existsSync(a)) die(`not found: ${a}`);
    if (fs.existsSync(b)) die(`refusing to overwrite ${b}`);
    const lufs = Number(flags.lufs ?? -16);
    // trim leading/trailing silence, light rumble filter; the user's performance is never altered otherwise
    const pre = ['highpass=f=70', 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.1', 'areverse', 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.1', 'areverse'];
    const r = loudnormTwoPass(a, b, lufs, -1.5, pre);
    out({ ok: true, out: b, duration: +dur(b).toFixed(2), target_lufs: lufs, ...r, note: 'human recording; transcribe/caption separately' }); break;
  }
  case 'bpm': {
    if (!a || !fs.existsSync(a)) die('usage: bpm <audio-file>');
    const SR = 8000; const min = Number(flags.min) || 70; const max = Number(flags.max) || 180;
    const { spawnSync } = await import('node:child_process');
    const raw = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-i', a, '-t', '60', '-ac', '1', '-ar', String(SR), '-f', 's16le', '-'], { maxBuffer: 256 * 1024 * 1024 });
    if (raw.status !== 0) die('decode failed');
    const buf = raw.stdout; const n = Math.floor(buf.length / 2); const hop = 80; // 100 Hz envelope
    const env = []; for (let i = 0; i + hop <= n; i += hop) { let e = 0; for (let k = 0; k < hop; k++) { const v = buf.readInt16LE((i + k) * 2) / 32768; e += v * v; } env.push(Math.sqrt(e / hop)); }
    const flux = env.map((v, i) => Math.max(0, v - (env[i - 1] ?? v)));
    const mean = flux.reduce((s, v) => s + v, 0) / (flux.length || 1); const x = flux.map((v) => v - mean);
    let best = { bpm: 0, score: -1 }; const scores = [];
    for (let bpm = min; bpm <= max; bpm++) {
      const lag = (60 / bpm) * 100; let s = 0; let c = 0;
      for (let m = 1; m <= 4; m++) { const L = lag * m; const li = Math.floor(L); const fr = L - li; for (let i = 0; i + li + 1 < x.length; i++) { s += x[i] * (x[i + li] * (1 - fr) + x[i + li + 1] * fr); c++; } }
      s = c ? s / c : 0; scores.push([bpm, s]); if (s > best.score) best = { bpm, score: s };
    }
    const second = scores.filter(([bp]) => Math.abs(bp - best.bpm) > 4).sort((p, q) => q[1] - p[1])[0];
    out({ ok: true, file: a, bpm: best.bpm, confidence: second && best.score > 0 ? +(1 - Math.max(0, second[1]) / best.score).toFixed(2) : 0, note: 'estimate from the first 60s; verify by ear, half/double tempo is possible' }); break;
  }
  case 'music-check': {
    const { plan, dir } = loadPlan(a); const m = plan.music || {}; const f = abs(dir, m.file);
    const missing = ['file', 'source', 'license', 'proof'].filter((k) => !m[k]);
    const exists = f && fs.existsSync(f);
    out({ ok: missing.length === 0 && !!exists, missing, file_exists: !!exists, duration: exists ? +dur(f).toFixed(2) : null, bpm: m.bpm ?? null,
      note: missing.length ? 'music needs source + license + proof (URL or receipt) before it may be mixed or exported' : 'license record complete (verify the terms yourself)' });
    process.exit(missing.length === 0 && exists ? 0 : 2);
  }
  case 'mix': {
    if (!a || !b) die('usage: mix <audio-plan.json> <out.wav>');
    if (fs.existsSync(b)) die(`refusing to overwrite ${b}`);
    const { plan, dir } = loadPlan(a); const mx = { ...TEMPLATE.mix, ...(plan.mix || {}) };
    const length = Number(flags.length) || mx.length; const I = Number(flags.lufs ?? mx.lufs); const TP = Number(flags.tp ?? mx.tp); const duck = Number(flags.duck ?? mx.duck_db);
    const vo = abs(dir, plan.vo?.file); const mu = abs(dir, plan.music?.file); const sf = abs(dir, plan.sfx?.file);
    for (const [k, f] of [['vo', vo], ['music', mu], ['sfx', sf]]) if (f && !fs.existsSync(f)) die(`${k} file missing: ${f}`);
    if (mu) { const mm = plan.music; if (!mm.source || !mm.license || !mm.proof) die('music has no source/license/proof in the plan: refusing to mix unlicensed music', 2); }
    if (!vo && !mu && !sf) die('plan has no audio files');
    const inputs = []; const parts = []; const labels = [];
    const idx = () => inputs.length / 2 - 1;
    const both = !!(vo && mu);
    if (vo) { inputs.push('-i', vo); parts.push(`[${idx()}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=${length}${both ? ',asplit=2[vo][vosc]' : '[vo]'}`); labels.push('vo'); }
    if (mu) {
      inputs.push('-i', mu);
      parts.push(`[${idx()}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:${length},afade=t=in:d=0.5,afade=t=out:st=${Math.max(0, length - 1.5)}:d=1.5,volume=${mx.music_gain_db}dB[mu]`);
      if (both) { parts.push(`[mu][vosc]sidechaincompress=threshold=0.03:ratio=${Math.max(2, duck / 2)}:attack=20:release=400[mud]`); labels.push('mud'); } else labels.push('mu');
    }
    if (sf) { inputs.push('-i', sf); parts.push(`[${idx()}:a]aresample=48000,aformat=channel_layouts=stereo[sf]`); labels.push('sf'); }
    const fc = `${parts.join(';')};${labels.map((l) => `[${l}]`).join('')}amix=inputs=${labels.length}:normalize=0:duration=longest,atrim=0:${length}[mix]`;
    const tmp = b + '.tmp.wav';
    const r = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inputs, '-filter_complex', fc, '-map', '[mix]', '-ar', '48000', '-ac', '2', tmp]);
    if (r.code !== 0) { try { fs.unlinkSync(tmp); } catch {} die(`mix failed: ${r.stderr.trim().split('\n').slice(-2).join(' ')}`); }
    const n = loudnormTwoPass(tmp, b, I, TP); fs.unlinkSync(tmp);
    out({ ok: true, out: b, layers: labels.length, ducked: both, target_lufs: I, ...n }); break;
  }
  default: die('commands: plan-init | import-vo | bpm | music-check | mix');
}
