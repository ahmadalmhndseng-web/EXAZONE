// node render.cjs [outdir=frames] (PNG=1 for transparent PNGs, AT=t1,t2 for stills) -> frame sequence of index.html at 30 fps
let chromium; try{({chromium}=require('playwright'))}catch{({chromium}=require(require.resolve('playwright',{paths:[process.cwd()]})))}
const fs=require('fs'), path=require('path'), wd=__dirname, out=path.join(wd,process.argv[2]||'frames'), FPS=30;
fs.mkdirSync(out,{recursive:true});
const T={'.html':'text/html;charset=utf-8','.js':'text/javascript','.png':'image/png','.woff2':'font/woff2'};
const srv=require('http').createServer((q,r)=>{const f=path.join(wd,decodeURIComponent(q.url.split('?')[0]));
  if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()} r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'}); fs.createReadStream(f).pipe(r)}).listen(8791);
(async()=>{ const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1080,height:1920}});
  await p.goto('http://127.0.0.1:8791/index.html'); await p.waitForFunction(()=>window.ready);
  await p.evaluate(async()=>{await document.fonts.ready; await document.fonts.load('40px Lalezar'); await document.fonts.load('900 40px Cairo'); await Promise.all([...document.images].map(i=>i.decode()))});
  const only=process.env.AT? process.env.AT.split(',').map(Number):null;
  const N=Math.round(await p.evaluate(()=>window.DUR)*FPS), list=only? only.map(t=>Math.round(t*FPS)) : [...Array(N).keys()];
  for(const f of list){ await p.evaluate(t=>{window.seek(t)},f/FPS); if(process.env.PNG) await p.screenshot({path:path.join(out,String(f).padStart(5,'0')+'.png'),omitBackground:true}); else await p.screenshot({path:path.join(out,String(f).padStart(5,'0')+'.jpg'),type:'jpeg',quality:94}); }
  console.log('frames',list.length); await b.close(); srv.close(); })();
