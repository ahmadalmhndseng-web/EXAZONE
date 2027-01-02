import p from 'puppeteer-core';import{existsSync}from'fs';import{pathToFileURL}from'url';
const [,,ps,w='960',h='540',pre='s']=process.argv;
const b=await p.launch({executablePath:process.env.CHROME||['/opt/pw-browsers/chromium','/usr/bin/google-chrome','/usr/bin/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','C:/Program Files/Google/Chrome/Application/chrome.exe'].find(existsSync),args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],protocolTimeout:600000});
const g=await b.newPage();g.on('console',m=>['error','warn'].includes(m.type())&&!m.text().includes('ReadPixels')&&console.log(m.text().slice(0,600)));g.on('pageerror',e=>console.log('ERR',e.message));
await g.setViewport({width:+w,height:+h});await g.goto(pathToFileURL('out/index.html')+'#rec');await g.waitForFunction('window.READY',{timeout:300000});
for(const x of ps.split(',')){const t=Date.now();await g.evaluate(x=>window.draw(+x,3+x*10),x);await g.screenshot({path:`out/${pre}${x}.jpg`,type:'jpeg',quality:90});console.log(x,Date.now()-t)}
await b.close();
