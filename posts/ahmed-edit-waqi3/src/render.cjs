// node render.cjs [three dir] -> ../slide-N.png
const http=require('http'),fs=require('fs'),path=require('path'),{chromium}=require('playwright');
const three=process.argv[2],fonts=path.resolve(__dirname,'../../../MOTIONFORGE-STUDIO/shared-assets/fonts');
const srv=http.createServer((q,r)=>{const u=q.url.split('?')[0];const f=u.startsWith('/three/')?path.join(three,u.slice(7)):u.startsWith('/fonts/')?path.join(fonts,u.slice(7)):path.join(__dirname,'scene.html');
 if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':f.endsWith('.js')?'text/javascript':f.endsWith('.html')?'text/html':'font/woff2'});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()=='error'&&console.log(m.text()));
 for(let n=1;n<8;n++){await p.goto(`http://localhost:${srv.address().port}/?n=${n}`);await p.waitForFunction('window.ready',{timeout:120000});await p.screenshot({path:path.join(__dirname,`../slide-${n}.png`)})}
 await b.close();srv.close()});
