#!/usr/bin/env node
/* Turns one page of the library into a finished video.
   node render.cjs page.html out.mp4 [--fps 30] [--seconds n] [--audio track.mp3] [--silent] [--still t]
   node render.cjs page.html out.mov --alpha            only the moving piece, transparent (.mov ProRes 4444 or .webm)
   node render.cjs page.html out.mp4 --over clip.mp4 [--at 2.5]   the moving piece over the person's own footage, footage sound kept
   --scale 2 draws the page twice as large (2160x3840), for a 4K film.
   Several browser pages draw at the same time (--workers, default 3). The page is asked for each frame by time, so the result is exact. */
const path = require("path"), fs = require("fs"), os = require("os"), { spawn, spawnSync } = require("child_process");
let chromium;
for (const from of [__dirname, process.cwd(), path.join(os.homedir(), ".cache/reel-maker")]) try { ({ chromium } = require(require.resolve("playwright", { paths: [from] }))); break; } catch {}
if (!chromium) { console.error("Playwright is missing. Run scripts/studio.sh of the skill once more: it brings it."); process.exit(1); }
const A = process.argv.slice(2), opt = {}, pos = [], flags = new Set(["alpha", "silent", "plates"]);
for (let i = 0; i < A.length; i++) if (A[i].startsWith("--")) { const k = A[i].slice(2); opt[k] = flags.has(k) ? true : A[++i]; } else pos.push(A[i]);
const [page0, out0] = pos;
if (!page0 || !out0) { console.error("usage: render.cjs page.html out.mp4 [--fps 30] [--alpha] [--over clip.mp4 --at s] [--audio a.mp3] [--silent] [--still t]"); process.exit(2); }
const html = path.resolve(page0), out = path.resolve(out0), fps = +(opt.fps || 30), alpha = !!(opt.alpha || opt.over), ext = path.extname(out).toLowerCase(), scale = +(opt.scale || 1);
const run = (args) => { const r = spawnSync("ffmpeg", ["-y", "-v", "error", ...args], { encoding: "utf8" }); if (r.status !== 0) throw new Error("ffmpeg: " + r.stderr.slice(-900)); };

/* one browser for each worker: a page that is not in front is not drawn */
const browsers = [];
const open = async () => {
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files", "--force-color-profile=srgb"] }); browsers.push(browser);
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale }), errors = [], lost = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("requestfailed", (r) => lost.push(decodeURIComponent(r.url())));
  await page.goto("file://" + html.split(path.sep).map(encodeURIComponent).join("/") + "#play=0", { waitUntil: "load" });
  const meta = await page.evaluate(async () => {
    const s = document.querySelector("[data-composition-id]"); if (!s) throw new Error("no [data-composition-id] stage in this page");
    for (let i = 0; i < 300; i++) {
      const T = window.__timelines || {}, tl = T[s.dataset.compositionId] || Object.values(T)[0];
      if (tl) {
        tl.pause(); await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode().catch(() => {}))); window.__tl = tl;
        return { w: +s.dataset.width || 1080, h: +s.dataset.height || 1920, d: +s.dataset.duration || tl.duration() || 3,
          audio: [...s.querySelectorAll("audio[data-start]")].map((a) => ({ src: a.src || a.querySelector("source")?.src, start: +a.dataset.start || 0, dur: +a.dataset.duration || 0, from: +a.dataset.mediaStart || 0, vol: +(a.dataset.volume ?? 1) })) };
      }
      await new Promise((r) => setTimeout(r, 50));
    }
    throw new Error("the page has no timeline in window.__timelines");
  });
  if (errors.length) throw new Error("the page reports: " + errors[0]);
  if (lost.length) throw new Error("missing file: " + lost[0]);
  await page.setViewportSize({ width: meta.w, height: meta.h });
  if (alpha) await page.addStyleTag({ content: `html,body{background:transparent!important}.av-fill,.av-fill::before,.av-fill::after{background:none!important;box-shadow:none!important;backdrop-filter:none!important}.av-plate{visibility:hidden!important}` });
  return { page, meta };
};
/* stand-in footage and whole-frame fills go away, what moves over them stays (same rule as the library's own cutout view) */
const cut = () => {
  const root = document.querySelector("[data-composition-id]"), R = root.getBoundingClientRect(), area = R.width * R.height;
  root.querySelectorAll("[data-speaker],[data-room],[data-subject],.photo,canvas#bg,img[src*='/presenter-'],img[src*='/speaker-']").forEach((e) => e.classList.add("av-plate"));
  for (const e of [root, ...root.querySelectorAll("*")]) {
    if (e.namespaceURI !== "http://www.w3.org/1999/xhtml" || e.classList.contains("av-fill") || e.classList.contains("av-plate")) continue;
    const b = e.getBoundingClientRect(), w = Math.min(b.right, R.right) - Math.max(b.left, R.left), h = Math.min(b.bottom, R.bottom) - Math.max(b.top, R.top);
    if (e !== root && (w <= 0 || h <= 0 || w * h < area * .82) && !(!e.childElementCount && !e.textContent && w > R.width * .94 && h > R.height * .2 && getComputedStyle(e).backgroundImage.includes("gradient"))) continue;
    e.classList.add(e.tagName === "IMG" || e.tagName === "VIDEO" ? "av-plate" : "av-fill");
  }
};
/* every word the piece shows: some stand outside CONFIG and are easy to leave in */
const words = async (page, d) => {
  const all = new Set();
  for (const k of [.02, .2, .4, .6, .8, .98]) for (const w of await page.evaluate((t) => {
    window.__tl.seek(t, false); const s = document.querySelector("[data-composition-id]");
    return [...s.innerText.split("\n"), ...[...s.querySelectorAll("svg text")].map((e) => e.textContent)].map((x) => x.replace(/\s+/g, " ").trim()).filter((x) => /\p{L}{2}/u.test(x));
  }, d * k)) all.add(w);
  if (all.size) console.log("words in it: " + [...all].slice(0, 60).join(" | "));
};
const shoot = async (page, t, n) => {
  await page.evaluate((t) => { window.__tl.seek(t, false); }, t);
  if (alpha && !opt.plates && n % 5 === 0) await page.evaluate(cut);
  return page.screenshot(alpha ? { type: "png", omitBackground: true } : { type: "jpeg", quality: 97 });
};

(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "avl-"));
  try {
    const first = await open(), { meta } = first, seconds = +(opt.seconds || meta.d), W = meta.w * scale, H = meta.h * scale, total = Math.max(1, Math.ceil(seconds * fps - 1e-6));
    await words(first.page, seconds);
    if (opt.still !== undefined) { const b = await shoot(first.page, +opt.still, 0); fs.writeFileSync(out, b); console.log(`saved ${out} (${W}x${H})`); return; }
    const n = Math.max(1, Math.min(+(opt.workers || 3), Math.ceil(total / 12))), enc = alpha
      ? ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4444", ...(scale > 1 ? ["-alpha_bits", "8", "-qscale:v", "9"] : []), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
      : ["-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"];
    const part = (k) => path.join(tmp, `p${k}.${alpha ? "mov" : "mp4"}`);
    await Promise.all([...Array(n)].map(async (_, k) => {
      const { page } = k ? await open() : first, a = Math.round(total * k / n), b = Math.round(total * (k + 1) / n);
      const ff = spawn("ffmpeg", ["-y", "-v", "error", "-f", "image2pipe", "-vcodec", alpha ? "png" : "mjpeg", "-framerate", String(fps), "-i", "-", ...enc, part(k)], { stdio: ["pipe", "inherit", "inherit"] });
      const done = new Promise((r, j) => ff.on("close", (c) => c ? j(new Error("ffmpeg stopped with " + c)) : r()));
      done.catch(() => {});
      for (let f = a; f < b; f++) { const shot = await shoot(page, f / fps, f - a); if (!ff.stdin.write(shot)) await new Promise((r) => ff.stdin.once("drain", r)); }
      ff.stdin.end(); await done;
    }));
    fs.writeFileSync(path.join(tmp, "list.txt"), [...Array(n)].map((_, k) => `file '${part(k)}'`).join("\n"));
    const pic = path.join(tmp, alpha ? "pic.mov" : "pic.mp4"); run(["-f", "concat", "-safe", "0", "-i", path.join(tmp, "list.txt"), "-c", "copy", pic]);
    for (let k = 0; k < n; k++) fs.rmSync(part(k));
    if (opt.over) {
      const clip = path.resolve(opt.over), at = +(opt.at || 0);
      run(["-i", clip, "-i", pic, "-filter_complex", `[0:v]scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},setsar=1[a];[1:v]setpts=PTS+${at}/TB[b];[a][b]overlay=eof_action=pass:enable='between(t,${at},${at + seconds})',format=yuv420p[v]`,
        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out]);
      console.log(`saved ${out} (${W}x${H}, over ${path.basename(clip)} from ${at}s, ${seconds.toFixed(2)}s)`); return;
    }
    let track = opt.audio ? path.resolve(opt.audio) : null;
    const cues = meta.audio.filter((c) => (c.src || "").startsWith("file:"));
    if (!track && !opt.silent && !opt.alpha && cues.length) {
      track = path.join(tmp, "mix.wav"); const inputs = [], ch = [];
      cues.forEach((c, i) => { inputs.push("-ss", String(c.from), ...(c.dur ? ["-t", String(c.dur)] : []), "-i", decodeURIComponent(new URL(c.src).pathname)); ch.push(`[${i}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${c.vol},adelay=${Math.round(c.start * 1000)}:all=1[a${i}]`); });
      run([...inputs, "-filter_complex", ch.join(";") + ";" + cues.map((_, i) => `[a${i}]`).join("") + `amix=inputs=${cues.length}:normalize=0:duration=longest,alimiter=limit=0.89:level=false:latency=true,apad,atrim=0:${seconds}[out]`, "-map", "[out]", "-ar", "48000", track]);
    }
    const v = opt.alpha && ext === ".webm" ? ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-b:v", "0", "-crf", "22", "-row-mt", "1"] : ["-c:v", "copy"];
    run(["-i", pic, ...(track ? ["-i", track, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-t", String(total / fps)] : []), ...v, ...(ext === ".mp4" ? ["-movflags", "+faststart"] : []), out]);
    console.log(`saved ${out} (${W}x${H}, ${fps} fps, ${(total / fps).toFixed(2)}s${track ? ", with sound" : ""})`);
  } finally { await Promise.all(browsers.map((b) => b.close())); fs.rmSync(tmp, { recursive: true, force: true }); }
})().catch((e) => { console.error(e.message || e); process.exit(1); });
