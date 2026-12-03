// node render_overlay.cjs <workdir> [outdir=ov] [port=8790] -> transparent PNG sequence of overlay.html + cards.json
let chromium; try{({chromium}=require('playwright'))}catch{({chromium}=require(require.resolve('playwright',{paths:[process.cwd(),process.argv[2]||'.']})))} const fs=require('fs'), path=require('path');
(async()=>{
  const wd=path.resolve(process.argv[2]||'.'), out=path.join(wd,process.argv[3]||'ov'), port=+(process.argv[4]||8790);
  const cfg=JSON.parse(fs.readFileSync(path.join(wd,'cards.json'))); const FPS=30, N=Math.ceil(cfg.dur*FPS);
  fs.rmSync(out,{recursive:true,force:true}); fs.mkdirSync(out);
  const T={'.html':'text/html;charset=utf-8','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2'};
  const srv=require('http').createServer((q,r)=>{const f=path.join(wd,decodeURIComponent(q.url.split('?')[0]));
    if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()} r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'}); fs.createReadStream(f).pipe(r)}).listen(port);
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1080,height:1920}});
  await p.goto(`http://127.0.0.1:${port}/overlay.html`); await p.waitForFunction(()=>window.ready);
  await p.evaluate(async()=>{await document.fonts.ready; await document.fonts.load('900 40px Alexandria'); await document.fonts.load('700 40px Amiri');});
  await p.waitForTimeout(400);
  let blank=null, shots=0;
  for(let f=0;f<N;f++){ const t=f/FPS, o=path.join(out,String(f).padStart(5,'0')+'.png');
    if(!cfg.cards.some(c=>t>=c.in-0.02&&t<=c.out+0.02)){ if(!blank){await p.evaluate(()=>{window.tl.time(0)}); blank=await p.screenshot({omitBackground:true});} fs.writeFileSync(o,blank); continue; }
    await p.evaluate(t=>{window.tl.time(t)},t); await p.screenshot({path:o,omitBackground:true}); shots++; }   // braces: never return tl
  console.log('frames',N,'rendered',shots); await b.close(); srv.close();
})();
