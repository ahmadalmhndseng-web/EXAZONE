import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { pathToFileURL } from 'url';
import fs from 'fs';
const [,, mode='all', ...rest] = process.argv;
const FPS=30, N=450;
const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1080,height:1080}});
p.on('console',m=>console.log('console:',m.text())); p.on('pageerror',e=>console.log('pageerror:',e.message));
await p.goto(pathToFileURL(process.cwd()+'/index.html').href);
await p.waitForFunction('window.READY===true');
const dir = mode==='all' ? 'frames' : 'qa';
fs.mkdirSync(dir,{recursive:true});
const times = mode==='all' ? [...Array(N).keys()].map(i=>i/FPS) : rest.map(Number);
for (const [i,t] of times.entries()) {
  await p.evaluate(t=>window.seek(t), t);
  const name = mode==='all' ? `${dir}/f${String(i).padStart(4,'0')}.png` : `${dir}/t${t.toFixed(2)}.png`;
  await p.screenshot({path:name});
}
await b.close();
