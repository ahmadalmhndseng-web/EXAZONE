const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://localhost:8765/ad.html');await p.waitForFunction(()=>window.ready3d&&window.render3d,null,{timeout:60000});await p.evaluate(()=>document.fonts.ready);
fs.mkdirSync('frames',{recursive:true});
const only=process.argv[2]?process.argv[2].split(',').map(Number):null;
for(let f=0;f<450;f++){if(only&&!only.includes(f))continue;await p.evaluate(t=>render(t),f/30);await p.screenshot({path:`frames/f${String(f).padStart(4,'0')}.png`})}
await b.close()})();
