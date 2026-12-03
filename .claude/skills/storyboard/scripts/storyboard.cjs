// node storyboard.cjs board.json [outdir=.]  -> one PNG storyboard sheet per style (Arabic RTL via Chromium)
// board.json: {"title":"…","styles":[{"name":"A · سينمائي","note":"…","palette":["#CE1126","#007A3D"],
//   "frames":[{"img":"path/to/still.jpg","t":"0–3ث","shot":"لقطة قريبة…","text":"كابشن","vo":"التعليق"}]}]}
// img may be omitted: a coloured placeholder with the shot text is drawn instead (no paid generation before approval).
let chromium; try{({chromium}=require('playwright'))}catch{({chromium}=require(require.resolve('playwright',{paths:[process.cwd()]})))}
const fs=require('fs'), path=require('path');
const cfgPath=path.resolve(process.argv[2]), out=path.resolve(process.argv[3]||'.'), base=path.dirname(cfgPath);
const cfg=JSON.parse(fs.readFileSync(cfgPath,'utf8')); fs.mkdirSync(out,{recursive:true});
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const img=p=>{const f=path.resolve(base,p); const ext=path.extname(f).slice(1).replace('jpg','jpeg'); return `data:image/${ext};base64,${fs.readFileSync(f).toString('base64')}`};
(async()=>{
  const b=await chromium.launch(); const pg=await b.newPage({viewport:{width:1800,height:1000},deviceScaleFactor:1});
  for(const [i,s] of cfg.styles.entries()){
    const pal=s.palette||['#222','#888'];
    const cards=s.frames.map((f,k)=>`<div class="card"><div class="ph" style="background:${pal[k%pal.length]};color:${/^#[ef]/i.test(pal[k%pal.length])?"#333":"#fff"}">${f.img?`<img src="${img(f.img)}">`:`<span>${esc(f.shot)}</span>`}<b class="n">${k+1}</b></div>
      <div class="meta"><div class="t">${esc(f.t)}</div>${f.shot&&f.img?`<div class="shot">🎬 ${esc(f.shot)}</div>`:''}${f.text?`<div class="txt">📝 ${esc(f.text)}</div>`:''}${f.vo?`<div class="vo">🎙 ${esc(f.vo)}</div>`:''}</div></div>`).join('');
    await pg.setContent(`<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>
      body{margin:0;background:#f4f1ec;font-family:'Noto Sans Arabic','DejaVu Sans',sans-serif;color:#1d1d1d;padding:40px;width:1720px}
      h1{margin:0 0 6px;font-size:44px} h2{margin:0 0 4px;font-size:34px;color:${pal[0]}} .note{font-size:24px;color:#555;margin-bottom:26px}
      .row{display:flex;flex-wrap:wrap;gap:22px} .card{width:${Math.min(320,Math.floor(1700/s.frames.length)-22)}px;background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 6px 20px rgba(0,0,0,.08)}
      .ph{position:relative;aspect-ratio:9/16;display:grid;place-items:center;color:#fff;font-size:22px;text-align:center;padding:0}
      .ph span{padding:24px;line-height:1.5} .ph img{width:100%;height:100%;object-fit:cover}
      .n{position:absolute;top:10px;right:10px;background:#000a;color:#fff;border-radius:50%;width:40px;height:40px;display:grid;place-items:center;font-size:22px}
      .meta{padding:14px 16px;font-size:19px;line-height:1.5} .t{font-weight:700;color:${pal[0]}} .shot{color:#444} .txt{font-weight:700} .vo{color:#555}
      .foot{margin-top:24px;font-size:22px;color:#777}</style></head><body>
      <h1>${esc(cfg.title)}</h1><h2>${esc(s.name)}</h2><div class="note">${esc(s.note)}</div><div class="row">${cards}</div>
      <div class="foot">ستوري بورد ${i+1}/${cfg.styles.length} — بانتظار موافقتك قبل التنفيذ النهائي</div></body></html>`,{waitUntil:'load'});
    const h=await pg.evaluate(()=>document.body.scrollHeight); await pg.setViewportSize({width:1800,height:h});
    const o=path.join(out,`storyboard_${i+1}.png`); await pg.screenshot({path:o,fullPage:true}); console.log(o);
  }
  await b.close();
})();
