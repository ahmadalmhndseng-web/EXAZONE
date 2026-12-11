#!/usr/bin/env node
// Free, local sound effects + mixdown with FFmpeg only (basic quality; no paid APIs, no downloads).
// Usage: node mf_sfx.mjs synth <out-dir>
//        node mf_sfx.mjs mix <events.json> <out.wav> [--length 20] [--lufs -14] [--tp -1.5] [--base <dir>]
// events.json: [{ "file": "pop.wav", "t": 1.0, "gain": 0.8 }, ...]  (paths relative to --base or events.json folder)
import fs from 'node:fs';
import path from 'node:path';
import { out, die, parseArgs, run, need } from './mf_lib.mjs';

const { _, flags } = parseArgs(process.argv.slice(2), ['length', 'lufs', 'tp', 'base']);
const [cmd, a, b] = _;
need('ffmpeg');

const SOUNDS = { // name: [duration, aevalsrc expression, extra audio filters]
  tick:  [0.06, 'sin(2*PI*2200*t)*exp(-70*t)', 'volume=0.7'],
  click: [0.05, '(random(0)-0.5)*exp(-120*t)*2', 'highpass=f=1500,volume=0.8'],
  pop:   [0.14, 'sin(2*PI*(420+1100*exp(-55*t))*t)*exp(-26*t)', 'volume=0.9'],
  hit:   [0.35, 'sin(2*PI*(95-55*t)*t)*exp(-9*t)+0.25*(random(0)-0.5)*exp(-40*t)', 'volume=0.95'],
  slam:  [0.9, 'sin(2*PI*(80-30*t)*t)*exp(-4.5*t)+0.35*(random(0)-0.5)*exp(-22*t)', 'volume=1.0'],
  ding:  [0.7, '0.6*sin(2*PI*1318*t)*exp(-6*t)+0.3*sin(2*PI*1976*t)*exp(-9*t)', 'volume=0.8'],
  whoosh: [0.5, '(random(0)-0.5)*2', 'lowpass=f=3500,highpass=f=300,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.25,volume=0.55'],
  whoosh_long: [2.3, '(random(0)-0.5)*2', 'lowpass=f=2600,highpass=f=250,afade=t=in:d=1.4,afade=t=out:st=1.5:d=0.8,volume=0.4'],
  kick:  [0.25, 'sin(2*PI*(55+120*exp(-30*t))*t)*exp(-12*t)', 'volume=0.9'],
  hat:   [0.05, '(random(0)-0.5)*exp(-90*t)*2', 'highpass=f=6000,volume=0.5'],
  hum:   [1.2, '0.35*sin(2*PI*100*t)+0.12*sin(2*PI*200*t)', 'afade=t=in:d=0.2,afade=t=out:st=0.8:d=0.4,volume=0.5'],
  engine: [3.8, '0.5*sin(2*PI*(62+6*sin(2*PI*5*t))*t)+0.15*(random(0)-0.5)', 'lowpass=f=420,afade=t=in:d=0.6,afade=t=out:st=2.8:d=1.0,volume=0.45'],
  doorbell: [1.4, '0.5*sin(2*PI*880*t)*exp(-4*t)+0.4*sin(2*PI*698*t)*exp(-4*(t-0.45))*gt(t\\,0.45)', 'volume=0.8'],
  creak: [0.6, '0.4*sin(2*PI*(180+260*t)*t)*sin(2*PI*14*t)+0.1*(random(0)-0.5)', 'lowpass=f=1800,afade=t=in:d=0.1,afade=t=out:st=0.35:d=0.25,volume=0.5'],
};

if (cmd === 'synth') {
  if (!a) die('usage: synth <out-dir>');
  fs.mkdirSync(a, { recursive: true });
  for (const [name, [dur, expr, af]] of Object.entries(SOUNDS)) {
    const r = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', `aevalsrc=${expr}:s=44100:d=${dur}`, '-af', `${af},alimiter=limit=0.95`, '-ar', '44100', '-ac', '2', path.join(a, `${name}.wav`)]);
    if (r.code !== 0) die(`synth ${name} failed: ${r.stderr.trim().split('\n').pop()}`);
  }
  out({ ok: true, dir: a, sounds: Object.keys(SOUNDS) });
} else if (cmd === 'mix') {
  if (!a || !b) die('usage: mix <events.json> <out.wav> [--length 20] [--lufs -14]');
  const events = JSON.parse(fs.readFileSync(a, 'utf8'));
  const base = flags.base || path.dirname(path.resolve(a));
  const length = Number(flags.length) || 20; const lufs = flags.lufs ?? -14; const tp = flags.tp ?? -1.5;
  const inputs = []; const parts = [];
  events.forEach((e, i) => {
    const f = path.resolve(base, e.file); if (!fs.existsSync(f)) die(`missing ${f}`);
    inputs.push('-i', f);
    const ms = Math.round(e.t * 1000);
    parts.push(`[${i}:a]adelay=${ms}|${ms},volume=${e.gain ?? 1}[a${i}]`);
  });
  const mixIn = events.map((_, i) => `[a${i}]`).join('');
  const fc = `${parts.join(';')};${mixIn}amix=inputs=${events.length}:normalize=0:dropout_transition=0,apad=whole_dur=${length},atrim=0:${length},loudnorm=I=${lufs}:TP=${tp}:LRA=7[m]`;
  const r = run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inputs, '-filter_complex', fc, '-map', '[m]', '-ar', '48000', '-ac', '2', b]);
  if (r.code !== 0) die(`mix failed: ${r.stderr.trim().split('\n').slice(-2).join(' ')}`);
  out({ ok: true, out: b, events: events.length, length, target_lufs: Number(lufs) });
} else die('commands: synth <out-dir> | mix <events.json> <out.wav>');
