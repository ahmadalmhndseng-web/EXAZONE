// node render.mjs all  |  node render.mjs 0,2.5,6
import {chromium} from 'playwright'; import fs from 'fs'; import http from 'http'; import path from 'path'; import os from 'os';
const what=process.argv[2]||'all',dir=what=='all'?'frames':'shots';
const srv=http.createServer((q,r)=>{const f=path.join('.',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':{'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg'}[path.extname(f)]||'application/octet-stream'});r.end(d)})}).listen(0,'127.0.0.1');
await new Promise(r=>srv.on('listening',r)); const url=`http://127.0.0.1:${srv.address().port}/index.html?scale=${process.env.SCALE||1}`;
let b; for(const o of [{},{channel:'chrome'},{executablePath:process.env.CHROME},...['/usr/bin/google-chrome','/usr/bin/chromium','/opt/pw-browsers/chromium/chrome-linux/chrome','/opt/pw-browsers/chromium'].map(x=>({executablePath:x}))]){try{b=await chromium.launch(o);break}catch{}}
if(!b){console.log('No browser. Run: npx playwright install chromium   (or set CHROME=/path/to/chrome)');process.exit(1)}
fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir);let dur,bad=0;
const pages=await Promise.all([...Array(what=='all'?Math.min(4,os.cpus().length):1)].map(async()=>{const p=await b.newPage();p.on('pageerror',e=>{bad=1;console.log('ERROR',e.message)});await p.goto(url);dur=await p.evaluate(()=>window.ready);return p}));
const N=Math.round(dur*24),L=what=='all'?[...Array(N).keys()]:what.split(',').map(x=>Math.min(N-1,Math.round(x*24)));
await Promise.all(pages.map(async p=>{while(L.length){const n=L.shift(),u=await p.evaluate(n=>window.shot(n),n);fs.writeFileSync(`${dir}/${String(n).padStart(5,'0')}.jpg`,Buffer.from(u.split(',')[1],'base64'))}}));
if(what=='all'){ // what was written and when, and the sounds: mfs check reads it
 const I=await Promise.all(pages.map(p=>p.evaluate(()=>window.info()))),m=new Map();for(const i of I)for(const [s,t] of i.texts){const k=s+'@'+Math.round(t*2);if(!m.has(k)||m.get(k)[1]>t)m.set(k,[s,t])}
 fs.mkdirSync('out',{recursive:true});fs.writeFileSync('out/info.json',JSON.stringify({...I[0],texts:[...m.values()].sort((a,b)=>a[1]-b[1]),CUES:fs.existsSync('cues.json')?JSON.parse(fs.readFileSync('cues.json')):[]}))}
await b.close();srv.close();console.log(dir,'ok');process.exit(bad);
