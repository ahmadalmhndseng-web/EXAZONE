#!/usr/bin/env node
// Render a GSAP-timeline HTML ad to MP4 (silent), or to preview PNGs.
//
// The page must expose:  window.tl  (a paused gsap timeline)  and  window.DURATION (seconds).
// Rendering seeks the timeline frame by frame, so output is deterministic and never drops frames.
//
// Usage:
//   node render.js --html ad/index.html --out ad/video_silent.mp4 [--w 1080 --h 1920 --fps 30]
//   node render.js --html ad/index.html --preview 0.9,2.6,5.4 --outdir ad/preview
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const a = {};
for (let i = 2; i < process.argv.length; i += 2) a[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
const W = +(a.w || 1080), H = +(a.h || 1920), FPS = +(a.fps || 30);
if (!a.html) { console.error('--html is required'); process.exit(1); }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGE ERROR:', e.message));
  await page.goto('file://' + path.resolve(a.html) + '?render');
  // Return plain values from evaluate: returning a FontFaceSet or the gsap timeline
  // (circular objects) makes Playwright hang while serialising.
  await page.evaluate(() => document.fonts.ready.then(() => 1));
  const dur = await page.evaluate(() => window.DURATION);
  if (!dur) throw new Error('window.DURATION missing — define it after building the timeline');
  const seek = t => page.evaluate(t => { window.tl.seek(t, false); return 1; }, t);

  const cues = await page.evaluate(() => window.CUES || null);
  const scenes = await page.evaluate(() => window.SCENE_TIMES || null);
  if (a.preview) {
    const outdir = a.outdir || 'preview'; fs.mkdirSync(outdir, { recursive: true });
    // --preview auto = one still per scene, taken late in the scene once its reveals have finished
    const times = a.preview === 'auto' && scenes ? scenes.map(s => +(s.start + s.dur * .8).toFixed(2)) : a.preview.split(',').map(Number);
    for (const [i, t] of times.entries()) {
      await seek(t); await page.screenshot({ path: path.join(outdir, `p_${String(i).padStart(2, '0')}_${t}.png`) });
    }
    console.log(`previews -> ${outdir}`);
  } else {
    const out = a.out || 'video_silent.mp4';
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(dur * FPS);
    for (let f = 0; f < n; f++) {
      await seek(f / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 90 === 0) console.log(`frame ${f}/${n}`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    if (cues) fs.writeFileSync(out.replace(/\.mp4$/, '') + '.cues.json', JSON.stringify(cues));
    console.log(`video -> ${out} (${dur}s)`);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
