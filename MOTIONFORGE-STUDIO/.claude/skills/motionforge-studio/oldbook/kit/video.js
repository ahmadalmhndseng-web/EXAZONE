// EXAMPLE: replace these scenes with your own. One function per line in script.json, in the same order.
// o = when this scene started, use it for things that slap in: ransom('WORD',x,y,size,o+.5)
const heart=(x,y,s,beat,fill='red')=>{const k=beat?1+.13*Math.max(0,Math.sin(PT*7.5))**4:1;at(x,y,0,s*k,()=>{const p=[];for(let i=0;i<44;i++){const a=i/44*6.283;p.push([16*Math.sin(a)**3*6,-(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))*6])}cut(p,fill,{rim:'#f1e7d2',rw:7})})};
const bubbles=(n,seed,v=90)=>{for(let i=0;i<n;i++){const x=rr(0,W,seed,i),y=H-((PT*v*rr(.6,1.4,seed,i,'v')+rr(0,H,seed,i,'y'))%(H+100)),r=rr(8,26,seed,i,'r');sun(x,y,r,'white')}};
const sea=(y0,seed)=>{strip(y0,H+90,seed,'blue',11,34)};
window.SCENES=[
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,1300,560);bg('book');sea(690,'a');strip(965,H+90,'b','black',9,-22);
  spr('octo',1360+boil('oc',2)[0],530+Math.sin(PT*2)*10,900,{r:Math.sin(PT*1.6)*.04});
  [[1360,470],[1230,600],[1490,600]].forEach(([x,y],i)=>slapped(i?o+.9+i*.16:-9,'h'+i,x,y,0,()=>heart(0,0,i?.55:.8,1)));
  ransom('3 HEARTS',540,300,190,-9,{seed:'hearts2',maxw:920});label('ONE OCTOPUS',540,485,82,-9,{r:-.025,c:'black'})},
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,960,540);bg('red');strip(950,H+90,'c','black',10,-20);
  const u=back(t/.4);spr('top',960,560+(1-u)*1100,880,{r:Math.sin(PT*1.4)*.02});
  [[330,560,.95,.7],[330,760,.95,.85],[1590,650,1.5,2.4]].forEach(([x,y,s,a],i)=>slapped(o+a,'g'+i,x,y,0,()=>heart(0,0,s*.8,1,i==2?'gold':'cream')));
  label('2 FOR THE GILLS',345,330,78,o+.7,{r:-.03,c:'white',ink:'#1d1b1c'});label('1 FOR THE BODY',1580,330,78,o+2.35,{r:.025,c:'gold',ink:'#1d1b1c'})},
(t,d)=>{const o=PT-t;cam(1,1.04,t/d);bg('blue');strip(840,H+90,'d','black',12,40);bubbles(16,'bb',160);
  const k=(t*1.3)%1,x=250+eo(t/2.6)*1000;spr('octo',x,620-Math.sin(k*3.14)*50,640*(1+.06*Math.sin(k*3.14)),{r:1.35+Math.sin(PT*3)*.05});
  heart(x+20,610-Math.sin(k*3.14)*50,.75,t<1.4,t<1.5?'red':'black');
  ransom('HEART STOPS',960,205,170,o+1.65,{seed:'stop5',maxw:1300});if(t>1.75)label('0 BEATS',1500,420,84,o+1.95,{r:.03,c:'red'})},
(t,d)=>{const o=PT-t;cam(1,1.05,t/d,960,600);bg('book');sun(1500,330,210,'gold');sea(600,'e');strip(850,H+90,'f','ochre',9,26);bubbles(9,'bc');
  const x=1950-eo(t/3)*930,h=Math.abs(Math.sin(PT*5));spr('crawl',x,745-h*14,560*(1-h*.02),{r:Math.sin(PT*5)*.025});heart(x+60,740-h*14,.7,1);
  ransom('JUST CRAWL',560,235,190,o+1.35,{seed:'crawl3',maxw:950});label('3 : 3 HEARTS BEATING',560,430,74,o+2.0,{r:-.02,c:'black'})}
];
window.RUNNER=(x,y,u)=>{spr('crawl',x-10,y-34-Math.abs(Math.sin(PT*9))*5,78,{r:Math.sin(PT*9)*.05,flip:true,sha:false})};
