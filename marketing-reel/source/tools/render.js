const { chromium } = require('playwright');
const path=require('path'),fs=require('fs');
(async()=>{
  const [,, html, outDir, fps='30', only]=process.argv;
  fs.mkdirSync(outDir,{recursive:true});
  const b=await chromium.launch();
  const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  p.on('console',m=>{if(m.type()==='error')console.log('ERR',m.text())});
  p.on('pageerror',e=>console.log('PAGEERR',e.message));
  await p.goto('file://'+path.resolve(html));
  await p.waitForFunction(()=>window.READY===true);
  const dur=await p.evaluate(()=>window.DUR);
  const times= only? only.split(',').map(Number) : Array.from({length:Math.round(dur*fps)},(_,i)=>i/fps);
  for(let i=0;i<times.length;i++){
    const t=times[i], f=Math.round(t*fps);
    await p.evaluate(([t,f])=>window.renderFrame(t,f),[t,f]);
    await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>r())));
    await p.screenshot({path:`${outDir}/f${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:92});
  }
  await b.close();
})();
