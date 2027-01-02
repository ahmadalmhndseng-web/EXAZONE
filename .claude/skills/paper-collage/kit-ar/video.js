// EXAMPLE: replace these scenes with your own. One function per line in script.json, in the same order.
// Canvas 1080x1920. Titles between y 230 and 600, subject between 450 and 1200, caption at 1300, the panel starts at 1400.
// o = when this scene started, use it for things that slap in: ransom('كلمة',x,y,size,o+.5). make_voice.py prints the second of every word.
const heart=(x,y,s,beat,fill='red')=>{const k=beat?1+.13*Math.max(0,Math.sin(PT*7.5))**4:1;at(x,y,0,s*k,()=>{const p=[];for(let i=0;i<44;i++){const a=i/44*6.283;p.push([16*Math.sin(a)**3*6,-(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))*6])}cut(p,fill,{rim:'#f1e7d2',rw:7})})};
const bubbles=(n,seed,v=90)=>{for(let i=0;i<n;i++){const x=rr(0,W,seed,i),y=PY-((PT*v*rr(.6,1.4,seed,i,'v')+rr(0,PY,seed,i,'y'))%(PY+100)),r=rr(8,26,seed,i,'r');sun(x,y,r,'white')}};
const sea=(y0,seed)=>{strip(y0,H+90,seed,'blue',11,34)};
window.SCENES=[
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,540,820);bg('book');sea(960,'a');strip(1225,H+90,'b','black',9,-22);
  spr('octo',540+boil('oc',2)[0],850+Math.sin(PT*2)*10,960,{r:Math.sin(PT*1.6)*.04});
  [[540,790],[400,930],[680,930]].forEach(([x,y],i)=>slapped(i?o+.77+i*.16:-9,'h'+i,x,y,0,()=>heart(0,0,i?.62:.9,1)));
  ransom('ثلاثة قلوب',540,310,190,-9,{seed:'q3',maxw:930});label('لأخطبوط واحد',540,490,84,-9,{r:-.025,c:'black'})},
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,540,760);bg('red');strip(1215,H+90,'c','black',10,-20);
  const u=back(t/.4);spr('top',540,830+(1-u)*1100,900,{r:Math.sin(PT*1.4)*.02});
  label('قلبان للخياشيم',710,290,92,o+.16,{r:.03,c:'white',ink:'#1d1b1c'});[[125,300,.68,.55],[275,300,.68,.7]].forEach(([x,y,s,a],i)=>slapped(o+a,'g'+i,x,y,0,()=>heart(0,0,s,1,'cream')));
  label('وقلب للجسم',330,1120,92,o+2.88,{r:-.03,c:'gold',ink:'#1d1b1c'});slapped(o+3.05,'g3',730,960,0,()=>heart(0,0,1.5,1,'gold'))},
(t,d)=>{const o=PT-t;cam(1,1.04,t/d,540,760);bg('blue');strip(1130,H+90,'d','black',12,40);bubbles(16,'bb',160);
  const k=(t*1.3)%1,x=1000-eo(t/2.6)*460,y=850-Math.sin(k*3.14)*50;spr('octo',x,y,760*(1+.06*Math.sin(k*3.14)),{r:-1.35+Math.sin(PT*3)*.05});
  heart(x-20,y-10,.95,t<1.7,t<1.71?'red':'black');
  ransom('القلب توقف',540,320,190,o+1.71,{seed:'stop3',maxw:930});if(t>2)label('0 نبضة',850,1100,92,o+2.5,{r:.03,c:'red'})},
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,540,850);bg('book');sun(250,640,190,'gold');sea(800,'e');strip(1090,H+90,'f','ochre',9,26);bubbles(7,'bc');
  const x=1500-eo(t/2.6)*950,h=Math.abs(Math.sin(PT*5));spr('crawl',x,960-h*14,520*(1-h*.02),{r:Math.sin(PT*5)*.025});heart(x+60,955-h*14,.75,1);
  ransom('يزحف فقط',540,330,190,o+2.08,{seed:'crawl2',maxw:930});label('3 قلوب تنبض',540,520,84,o+2.63,{r:-.02,c:'black'})}
];
window.RUNNER=(x,y,u)=>{spr('crawl',x+10,y-34-Math.abs(Math.sin(PT*9))*5,78,{r:Math.sin(PT*9)*.05,sha:false})};
