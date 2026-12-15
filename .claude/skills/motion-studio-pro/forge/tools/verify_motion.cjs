// Runs every motion record's call in headless Chromium and measures it.
// Usage: node verify_motion.cjs <job.json> <out.json>
// job: {gsap, kit, items: [{id, call, probe}]}. Output: {id: {ok, error, duration, end, changed, deterministic, samples}}
const fs = require("fs");
let chromium;
try { ({ chromium } = require("playwright")); } catch (e) { console.error("NO_PLAYWRIGHT"); process.exit(3); }

const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FIXTURE = `<!doctype html><html dir="rtl"><body style="margin:0;background:#000;font-family:sans-serif">
<div id="stage" style="position:relative;width:1080px;height:1920px;overflow:hidden">
 <div id="cam" style="position:absolute;inset:0">
  <div id="l1" style="position:absolute;inset:0"></div><div id="l2" style="position:absolute;inset:0"></div>
  <div id="world" style="position:absolute;inset:0">
   <div id="s1" style="position:absolute;inset:0;background:#123"></div>
   <div id="s2" style="position:absolute;inset:0;background:#456;opacity:0;visibility:hidden"></div>
   <h1 id="t" style="position:absolute;top:300px;left:100px;width:880px;font-size:80px;color:#fff;margin:0">كلمة ثانية ثالثة</h1>
   <div id="box" style="position:absolute;left:200px;top:800px;width:300px;height:200px;background:#f00"><span class="part">أ</span><span class="part">ب</span></div>
   <span id="n" style="position:absolute;top:1200px;left:100px;font-size:60px;color:#fff">0</span>
   <svg style="position:absolute;top:1400px;left:100px" width="400" height="200"><path id="p" d="M0 0 L300 100" stroke="#fff" stroke-width="6" fill="none"/></svg>
  </div>
 </div>
 <div id="fx" style="position:absolute;inset:0"></div><div id="caps" style="position:absolute;inset:0"></div>
 <div id="grain" style="position:absolute;inset:0"></div>
</div></body></html>`;
const WORDS = [{ w: "هذا", t: 1.0, d: 0.3, k: false, line: "vo1", i: 0 }, { w: "مثال", t: 1.35, d: 0.4, k: true, line: "vo1", i: 1 },
  { w: "قصير", t: 1.8, d: 0.4, k: false, line: "vo1", i: 2 }, { w: "للكابشن", t: 2.25, d: 0.5, k: false, line: "vo1", i: 3 }];

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const it of job.items) {
    const runs = [];
    for (let r = 0; r < 2; r++) {               // twice: determinism
      const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
      await page.setContent(FIXTURE);
      await page.addScriptTag({ content: fs.readFileSync(job.gsap, "utf8") });
      await page.addScriptTag({ content: fs.readFileSync(job.kit, "utf8") });
      runs.push(await page.evaluate(({ call, probe, W }) => {
        const PROPS = ["transform", "opacity", "clipPath", "filter", "letterSpacing", "visibility", "backgroundPosition",
                       "strokeDashoffset", "boxShadow", "color", "backgroundImage"];
        const state = () => Array.from(document.querySelectorAll(probe)).map((el) => {
          const cs = getComputedStyle(el);
          return PROPS.map((p) => cs[p]).join("|") + "|" + cs.getPropertyValue("--sx") + "|" + (el.children.length ? "" : el.textContent);
        }).join("\n");
        try {
          const tl = gsap.timeline({ paused: true });
          const ret = new Function("tl", "MK", "W", "return (" + call + ");")(tl, MK, W);
          const dur = tl.duration();
          const samples = [];
          for (let i = 0; i <= 12; i++) { tl.seek((Math.max(dur, 1.5) * i) / 12, false); samples.push(state()); }
          tl.seek(0, false);
          return { ok: true, duration: dur, end: typeof ret === "number" ? ret : null, samples,
                   nodes: document.querySelectorAll(probe).length };
        } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
      }, { call: it.call, probe: it.probe, W: WORDS }));
      await page.close();
    }
    const [a, b] = runs;
    out[it.id] = a.ok ? { ok: true, duration: a.duration, end: a.end, nodes: a.nodes,
      changed: new Set(a.samples).size > 1, deterministic: JSON.stringify(a.samples) === JSON.stringify(b.samples) }
      : { ok: false, error: a.error };
  }
  await browser.close();
  fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 1));
})().catch((e) => { console.error(e); process.exit(1); });
