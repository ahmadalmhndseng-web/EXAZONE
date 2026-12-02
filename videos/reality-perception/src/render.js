const {chromium}=require('playwright'); const {spawn}=require('child_process'); const path=require('path');
(async()=>{
  const mode=process.argv[2]; const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1080,height:1920}});
  await p.goto('file://'+path.resolve(__dirname,'scene.html')); await p.evaluate(()=>document.fonts.ready);
  await p.waitForTimeout(300);
  const el=await p.$('#c');
  if(mode==='stills'){ for(const t of process.argv.slice(3)){ await p.evaluate(t=>draw(t),+t); await el.screenshot({path:`still_${t}.jpg`,type:'jpeg',quality:85}); } }
  else { const fps=30, dur=+process.argv[3], N=Math.ceil(dur*fps);
    const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',''+fps,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','video.mp4'],{stdio:['pipe','inherit','inherit']});
    for(let i=0;i<N;i++){ await p.evaluate(t=>draw(t),i/fps); const buf=await el.screenshot({type:'jpeg',quality:95}); if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r)); if(i%150===0) console.log('frame',i,'/',N); }
    ff.stdin.end(); await new Promise(r=>ff.on('close',r)); }
  await b.close();
})();
