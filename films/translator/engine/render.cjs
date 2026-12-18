// Frame-exact capture of engine/index.html with headless Chromium -> ffmpeg.
// node render.js out.mp4 [fps=30] [t0=0] [t1=dur] [step=1]     (step>1 renders a proxy)
// node render.js --stills dir t1 t2 ...
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.ttf': 'font/ttf', '.png': 'image/png' };
const server = http.createServer((q, r) => {
  const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => server.listen(8765, ok));
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  page.on('console', m => { if (m.type() === 'error') console.error('page:', m.text()); });
  page.on('pageerror', e => console.error('pageerror:', e.message));
  await page.goto('http://127.0.0.1:8765/engine/index.html');
  await page.waitForFunction('window.ready === true', null, { timeout: 120000 });
  const stage = await page.$('#stage');
  const grab = async t => { await page.evaluate(t => window.renderFrame(t), t); return stage.screenshot({ type: 'png' }); };
  const a = process.argv.slice(2);
  if (a[0] === '--stills') {
    for (const t of a.slice(2)) { const s = Date.now(); fs.writeFileSync(path.join(a[1], `s_${t}.png`), await grab(+t)); console.log('still', t, Date.now() - s, 'ms'); }
  } else {
    const dur = await page.evaluate('window.META.dur');
    const fps = +(a[1] || 30), t0 = +(a[2] || 0), t1 = +(a[3] || dur), step = +(a[4] || 1);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps / step), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
      '-r', String(fps / step), a[0]], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n0 = Math.round(t0 * fps), n1 = Math.round(t1 * fps); const s = Date.now();
    for (let n = n0; n < n1; n += step) {
      const buf = await grab(n / fps);
      if (!ff.stdin.write(buf)) await new Promise(ok => ff.stdin.once('drain', ok));
      if ((n - n0) % (fps * 2) === 0) console.log(`frame ${n}/${n1}  ${((Date.now() - s) / Math.max(1, (n - n0) / step + 1)).toFixed(0)} ms/frame`);
    }
    ff.stdin.end(); await new Promise(ok => ff.on('close', ok));
  }
  await browser.close(); server.close();
})();
