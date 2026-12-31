// Draw the reel.   node render.mjs <reel folder> <what> [...]
//   info                      length, sound cues and layers (writes out/info.json, needed by mix.py)
//   stills 0.5,1.2,3          single pictures      -> out/still-00.500.jpg ...
//   sheet 0 6 [12]            12 pictures between second 0 and 6 on one sheet -> out/sheet.jpg
//   sheet 0.4,1.2,2.9         exactly these seconds on one sheet
//   thumbs 1.2,4.8            large pictures of these seconds without words (style 30) -> out/thumb-01.200.jpg ...
//   draft                     half size, 30 fps, for your own eyes            -> out/frames-draft
//   preview                   1080 x 1920, 30 fps, what the person is shown   -> out/frames-preview
//   preview 11.5 14           only these seconds again, after a small change; the rest stays as it was drawn (also draft)
//   final [2] [30]            after they approved: 2 = 4K size (1 = only 1080), 60 fps or the number given -> out/frames-final
import http from 'http';import vm from 'vm';import fs from 'fs';import path from 'path';import os from 'os';import {createRequire} from 'module';import {fileURLToPath} from 'url';import {execFileSync} from 'child_process';
const [root0,what='info',a,b,c]=process.argv.slice(2);if(!root0){console.log('Give the reel folder first.');process.exit(1)}
const root=path.resolve(root0),out=path.join(root,'out');fs.mkdirSync(out,{recursive:true});
const here=path.dirname(fileURLToPath(import.meta.url));let pw;
for(const p of [root,process.cwd(),here,path.join(os.homedir(),'.cache/reel-maker'),...(process.env.NODE_PATH||'').split(path.delimiter).filter(Boolean)])try{pw=createRequire(p+'/')('playwright');break}catch{}
if(!pw){console.log('Playwright is missing: npm install playwright, in this folder or in the folder of the film.');process.exit(1)}
// the size of every picture, so reel.js can ask for its shape with RT('name')
{const S={},d=path.join(root,'img');for(const f of fs.existsSync(d)?fs.readdirSync(d):[]){if(!/\.(png|webp)$/.test(f)||/_d\.\w+$/.test(f))continue;const b=Buffer.alloc(30),h=fs.openSync(path.join(d,f));fs.readSync(h,b,0,30,0);fs.closeSync(h);S[f.replace(/\.\w+$/,'')]=f.endsWith('png')?[b.readUInt32BE(16),b.readUInt32BE(20)]:[1+b.readUIntLE(24,3),1+b.readUIntLE(27,3)]}fs.writeFileSync(path.join(root,'sizes.js'),'window.SIZES='+JSON.stringify(S)+';\n')}
// for mfs check: every text of reel.js that is followed by its second, 'word',w(1,'word'), is noted while the film is built. Nothing that is drawn changes
const noted=s=>{let o='',i=0,prev='';const skip=k=>{const q=s[k];for(k++;k<s.length&&s[k]!==q;k++)if(s[k]==='\\')k++;return k+1};
 while(i<s.length){const c=s[i];
  if(c==='/'&&s[i+1]==='/'){const e=s.indexOf('\n',i);const j=e<0?s.length:e;o+=s.slice(i,j);i=j;continue}
  if(c==='/'&&s[i+1]==='*'){const j=s.indexOf('*/',i)+2;o+=s.slice(i,j);i=j;continue}
  if(c==='`'){const j=skip(i);o+=s.slice(i,j);i=j;continue}
  if(c==="'"||c==='"'){const j=skip(i),lit=s.slice(i,j);const m=/^\s*,\s*/.exec(s.slice(j,j+12));o+=lit;
   if(m&&/[\u0621-\u064a]|\d\d/.test(lit)&&lit[1]!=='#'&&/[(\[,]\s*$/.test(s.slice(Math.max(0,i-9),i))&&!/[\w$]\(\s*[\w$.+-]+\s*,\s*$/.test(s.slice(Math.max(0,i-40),i))){let k=j+m[0].length,d=0;if(!s.startsWith('...',k)&&!/[\]\)]/.test(s[k])){const b=k;for(;k<s.length;){const q=s[k];if(q==="'"||q==='"'||q==='`'){k=skip(k);continue}if('([{'.includes(q))d++;else if(')]}'.includes(q)){if(!d)break;d--}else if(q===','&&!d)break;k++}
     const e=s.slice(b,k);if(/[\w)]/.test(e)&&!/=>/.test(e)&&!/^\s*(['"{\[]|[\w$]+\s*(:|=[^=]))/.test(e)){o+=m[0]+`__text(${lit},(${noted(e)}))`;i=k;continue}}}
   i=j;continue}
  o+=c;i++}return o};
// texts without a second of their own, which the drawing times by the voice: their spelling is checked all the same
const plain=s=>[...new Set([...s.replace(/^\s*\/\/.*$/gm,'').matchAll(/(['"])((?:(?!\1)[^\\\n]|\\.)*[\u0621-\u064a](?:(?!\1)[^\\\n]|\\.)*)\1/g)].map(m=>m[2]))].map(x=>[x,null]);
const NOTE="window.TEXTS=[];window.__text=(s,t)=>{if(typeof t==='number'&&isFinite(t))TEXTS.push([s,t]);return t};\n";
const MIME={html:'text/html',js:'text/javascript',png:'image/png',webp:'image/webp',jpg:'image/jpeg',ttf:'font/ttf',woff2:'font/woff2',otf:'font/otf'};
// a tiny server that only this computer can reach, and only for files inside the reel folder
const srv=http.createServer((q,r)=>{let f=path.join(root,decodeURIComponent(new URL(q.url,'http://x').pathname));if(!fs.existsSync(f)&&f.endsWith('.png'))f=f.slice(0,-3)+'webp';if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}if(what==='info'&&f===path.join(root,'reel.js')){r.writeHead(200,{'content-type':MIME.js});let s=fs.readFileSync(f,'utf8');try{const n=NOTE+`TEXTS.push(...${JSON.stringify(plain(s))});\n`+noted(s);new vm.Script(n);s=n}catch{}return r.end(s)}r.writeHead(200,{'content-type':MIME[f.split('.').pop()]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));const port=srv.address().port;
const gpu=process.platform==='darwin'?['--use-angle=metal','--enable-gpu']:process.platform==='win32'?['--use-angle=d3d11','--enable-gpu']:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'];
const args=[...gpu,'--ignore-gpu-blocklist'],all=[];
// every page in a browser of its own: without a graphics card one browser draws with one processor only, however many pages it has
const launch=async()=>{for(const o of [{},{channel:'chrome'},{channel:'msedge'},{executablePath:'/usr/bin/chromium'}])try{const b=await pw.chromium.launch({args,...o});all.push(b);return b}catch{}};
const br={close:()=>Promise.all(all.map(b=>b.close()))},first=await launch();let spare=first;
if(!first){console.log('No browser found. Install Google Chrome, or run: npx playwright install chromium');process.exit(1)}let failed=false;const notes=[];
const open=async(dpr,clean)=>{const b=spare||await launch();spare=null;const pg=await b.newPage();if(clean)await pg.addInitScript('window.CLEAN=1');pg.on('pageerror',e=>{failed=true;console.log('ERROR',e.message||e)});pg.on('console',m=>{if(!/GPU stall|GL Driver/.test(m.text())){console.log(m.text());if(!notes.includes(m.text()))notes.push(m.text())}});
 await pg.goto(`http://127.0.0.1:${port}/index.html?dpr=${dpr}`);const ok=await pg.evaluate(async()=>{if(!window.ready)return 'reel.js did not reach start()';try{await window.ready;return ''}catch(e){return 'Could not load: '+(e.message||e)}});if(ok){console.log(ok);await br.close();srv.close();process.exit(1)}return pg};
const shot=async(pg,t,f,q=.95)=>fs.writeFileSync(f,Buffer.from((await pg.evaluate(([t,q])=>grab(t,q),[t,q])).slice(23),'base64'));
const time=t=>t.toFixed(3).padStart(6,'0');
if(what==='info'){const pg=await open(.25);const i=await pg.evaluate(()=>({END,W,H,CUES,LINES,whole:Object.values(WD).some(q=>q.at!=null),scenes:scenes.map(s=>[s.t0,s.t1]),...(window.TEXTS?{texts:TEXTS}:{})}));i.notes=notes;fs.writeFileSync(path.join(out,'info.json'),JSON.stringify(i));console.log(`${i.END.toFixed(2)} seconds, ${i.scenes.length} scenes, ${i.CUES.length} sound cues`)}
else if(what==='stills'){const pg=await open(1);for(const t of a.split(','))await shot(pg,+t,path.join(out,`still-${time(+t)}.jpg`));console.log('Saved in out/')}
else if(what==='thumbs'){const pg=await open(2,1);for(const t of a.split(','))await shot(pg,+t,path.join(out,`thumb-${time(+t)}.jpg`),.94);console.log('Saved in out/')}
else if(what==='sheet'){const pg=await open(.5),list=a.includes(',')?a.split(',').map(Number):Array.from({length:+(c||12)},(_,i)=>+a+(b-a)*i/Math.max(1,+(c||12)-1)),n=list.length;const u=await pg.evaluate(async([list,n])=>{const col=W>H?4:6,s=W>H?480/W:300/W,w=Math.round(W*s),h=Math.round(H*s),k=document.createElement('canvas');k.width=col*(w+8);k.height=Math.ceil(n/col)*(h+30);const x=k.getContext('2d');x.fillStyle='#222';x.fillRect(0,0,9999,9999);x.font='18px sans-serif';for(let i=0;i<n;i++){const t=list[i];await seek(t);const X=i%col*(w+8)+4,Y=Math.floor(i/col)*(h+30)+24;x.drawImage(cv,X,Y,w,h);x.fillStyle='#fff';x.fillText(t.toFixed(2)+' s',X,Y-6)}return k.toDataURL('image/jpeg',.9)},[list,n]);fs.writeFileSync(path.join(out,'sheet.jpg'),Buffer.from(u.slice(23),'base64'));console.log('Look at out/sheet.jpg')}
else if(['draft','preview','final'].includes(what)){const fps=what==='final'?+(b||60):30,dpr={draft:.5,preview:1,final:+(a||2)}[what],dir=path.join(out,'frames-'+what),film=path.join(out,what+'.mp4'),part=what!=='final'&&b!=null&&fs.existsSync(film),kept=part&&fs.existsSync(path.join(dir,'fps.txt'));   // kept: another part was drawn just before and is not in the film yet
 if(!kept){fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true})}
 if(part&&!kept)execFileSync('ffmpeg',['-v','error','-i',film,'-an','-vf','scale=in_color_matrix=bt709:in_range=tv:out_color_matrix=bt601:out_range=pc,format=yuvj444p','-q:v','1','-start_number','0',path.join(dir,'f%05d.jpg')]);   // the rest comes from the film as it is, in the colour table of a JPEG: otherwise it turns greener each time
 const n0=Math.min(4,Math.max(1,os.cpus().length-1)),pages=await Promise.all(Array.from({length:n0},()=>open(dpr))),ALL=Math.round(await pages[0].evaluate(()=>END)*fps),name=f=>path.join(dir,`f${String(f).padStart(5,'0')}.jpg`),todo=Array.from({length:ALL},(_,f)=>f).filter(f=>!part||(f>=a*fps-1&&f<=b*fps)||!fs.existsSync(name(f))),N=todo.length;let next=0,done=0;
 if(part&&Math.abs(fs.readdirSync(dir).filter(f=>f.endsWith('.jpg')).length-ALL)>2){console.log('The film has another length now: draw it whole.');await br.close();srv.close();process.exit(1)}const s=Date.now();
 await Promise.all(pages.map(async pg=>{while(next<N){const f=todo[next++];await shot(pg,f/fps,name(f));if(++done%150===0)console.log(`${done} of ${N} pictures, about ${Math.ceil((Date.now()-s)/done*(N-done)/60000)} min left`)}}));
 fs.writeFileSync(path.join(dir,'fps.txt'),String(fps));console.log(`${N} pictures in ${((Date.now()-s)/60000).toFixed(1)} min`)}
else console.log('Unknown: '+what);
await br.close();srv.close();process.exit(failed?1:0);
