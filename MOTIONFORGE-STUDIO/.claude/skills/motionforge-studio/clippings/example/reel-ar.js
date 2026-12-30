// القمر دا يهرب منّا: the first Arabic film of style 30. Pictures: NASA (public domain), Smithsonian (CC0), an old drawing (public domain)
const OR='#ff7426',NV='#0a1738',CR='#f6ead2',BL='#1d3f8c',END=lineEnd(7)+1.9;
const T=(n,s,k=0)=>w(n,s,k)-.05,go=n=>L[n]-.10;
const B=(ws,o)=>bar(ws,{bg:OR,col:NV,...o}),qs=(n,s,o)=>wds(n,s,o);
const TOP=390,LOW=1730;
const RO=raysTx('rgba(255,236,190,.26)'),RN=raysTx('rgba(120,160,255,.10)'),GLO=glowTx(255,240,205),GRN=glowTx(90,255,140);
const ST=paint(2400,2600,k=>{let s=5;const r=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<420;i++){const x=r()*2400,y=r()*2600,a=r();k.fillStyle=`rgba(255,244,214,${.35+.65*r()})`;if(a>.93){const q=9+10*r();k.beginPath();for(let j=0;j<8;j++){const g=j*Math.PI/4,R=j%2?q*.28:q;k.lineTo(x+Math.cos(g)*R,y+Math.sin(g)*R)}k.fill()}else{k.beginPath();k.arc(x,y,1.2+2.6*a*a,0,7);k.fill()}}});
const sky=(o={})=>put(ST,{x:540,y:960,w:2700,sh:0,box:0,drift:0,ord:1,z:-.3,t:cur.t0,pop:1,d:.01,...o,fn:(t,q)=>{q.rot=.012*t;q.al=(o.al||1)*(.85+.15*Math.sin(t*7))}});
const moon=o=>img('moon',{flat:1,ord:12,pop:1,d:.01,tb:0,t:cur.t0,sh:.45,drift:4,tint:[1.32,1.24,1.08],...o});
const earth=o=>img('earth',{flat:1,ord:10,pop:1,d:.01,tb:0,t:cur.t0,sh:.5,drift:3,tint:[1.12,1.08,1.02],...o,fn:(t,q)=>{q.rot=.05*t;o.fn&&o.fn(t,q)}});

// ===== 1  القمر دا يهرب منّا! =====  the thread between the two snaps
const run=T(1,'يهرب'),us=T(1,'منّا');
sc(0,go(2),{g0:'#ff8a3a',g1:'#a22a12',lp:[540,760],beam:[.2,.12,.05]},[
 [0,800,640,3.2,{fz:1.7,fx:-120,k:4,vz:-.10,vx:30}],
 [T(1,'دا')-.02,540,960,1.0,{push:.30,vz:.05}],
 [us,560,900,1.16,{fz:1.4,fr:.05,k:7,vz:-.05,snd:'snap',g:1}]]);
rays(RO,540,800,2900,.22);
const m1=t=>out((t-run)/1.25);
moon({x:540,y:860,w:980,t:-1,fn:(t,q)=>{const k=m1(t);q.w=mix(980,430,k);q.y=mix(880,790,k);q.x=mix(540,690,k);q.rot=.06*t-.35*k}});
earth({x:400,y:2010,w:1400,t:run,ord:14});
{const sn=us+.10,LN=paint(400,8,k=>{k.fillStyle=CR;k.fillRect(0,0,400,8)});
 const thr=(k0,k1)=>beamLine(LN,()=>[400,1330],t=>{const k=m1(t);return[mix(540,690,k)-30*k,mix(880,790,k)+mix(470,190,k)]},10,k0,k1,{ord:11,t:run,sh:.3});
 thr(()=>0,t=>t<sn?.5:.5-.5*out((t-sn)/.22));thr(t=>t<sn?.5:.5+.5*out((t-sn)/.22),()=>1);S('toggle',sn,1.2);vfx('split',sn,.8)}
vfx('white',0,.25);
B(qs(1,'القمر دا'),{y:TOP,fs:250,x1:run-.06});
B([['يهرب',run+.01]],{y:TOP,fs:240,cls:'i',bg:NV,col:CR,ord:44});
B([['منّا!',us]],{y:LOW,fs:270,cls:'i',bg:CR,col:NV,ord:45,t:us-.04});

// ===== 2  كل سنة يبتعد =====  a wider lap every year
const ev=go(2),al=T(2,'تقريباً')-.02;
shutter(ev);
sc(ev,al,{g0:BL,g1:'#050a1c',lp:[540,900],beam:[.05,.07,.16],dcol:[.8,.9,1]},[
 [ev,540,960,.94,{fz:1.25,vz:.10,vr:.05}],
 [T(2,'يبتعد'),540,960,1.10,{fz:.66,k:7,vz:.10,vr:-.06,fr:.16,snd:'snap',g:.9}]]);
sky();rays(RN,540,960,2800,-.2);
earth({x:540,y:980,w:330,fn:(t,q)=>{q.rot=.5*t}});
{const A=t=>(t-ev)*6.4+.6,Rr=t=>250+130*(t-ev),TT={w:1200,h:1200};let c;late.push(()=>{c=canvR(1200,1200,()=>{});Object.assign(TT,mk(c))});
 put(TT,{x:540,y:980,w:1200,sh:0,box:0,drift:0,ord:8,pop:1,d:.01,tb:0,t:ev,fn:t=>{const k=c.getContext('2d');k.clearRect(0,0,1200,1200);for(let i=0;i<260;i++){const a=ev+(t-ev)*i/260,b=ev+(t-ev)*(i+.55)/260;k.strokeStyle=i>200?OR:'rgba(246,234,210,.8)';k.lineWidth=i>200?9:5;k.beginPath();for(const u of[a,(a+b)/2,b])k.lineTo(600+Math.cos(A(u))*Rr(u),600+Math.sin(A(u))*Rr(u));k.stroke()}upd(TT,c)}});
 moon({x:0,y:0,w:210,drift:0,fn:(t,q)=>{q.x=540+Math.cos(A(t))*Rr(t);q.y=980+Math.sin(A(t))*Rr(t);q.rot=A(t)}});
 S('tick',ev+.35,.9)}
print(ev-.05,ev,{x:560,y:1420,w:470,r:.12,out:.22,dx:420});
B(qs(2,'كل سنة'),{y:TOP,fs:250});
B([['يبتعد',T(2,'يبتعد')]],{y:LOW,fs:240,cls:'i',bg:CR,ord:43});

// ===== 2b  تقريباً أربعة سنتيمتر =====  the moon rolls along the ruler
const cm=T(2,'سنتيمتر'),e2=go(3);
const rul=paint(2200,360,k=>{const g=k.createLinearGradient(0,0,0,360);g.addColorStop(0,'#ffd15c');g.addColorStop(1,'#e39a26');k.fillStyle=g;k.fillRect(0,0,2200,360);for(let i=0;i<360;i+=7){k.fillStyle=`rgba(120,60,10,${.03+.04*((i*37)%5)/5})`;k.fillRect(0,i,2200,3)}k.fillStyle='#2a1608';for(let i=0;i<=100;i++){const x=60+i*20.5,h=i%10===0?130:i%5===0?92:56;k.fillRect(x-(i%10?2:3.5),0,i%10?4:7,h)}k.font='600 96px "Inter Display"';k.textAlign='center';for(let i=0;i<=10;i++)k.fillText(i,60+i*205,250)});
sc(al,e2,{g0:'#f9e9c4',g1:'#cf8a45',lp:[540,760],beam:[.16,.10,.03]},[
 [al,540,960,1.0,{fz:1.55,fr:-.08,k:7,vz:.05}],
 [T(2,'أربعة'),640,1030,1.32,{fz:.7,k:7,vz:.05,vx:40,snd:'snap',g:.9}],
 [cm+.12,540,960,1.0,{push:.36,vz:.07}]]);
vfx('soft',al,.7);S('suck',al,.7);
rays(raysTx('rgba(200,90,20,.16)'),540,900,2900,.2);
const cmv=t=>3.8*(1-Math.pow(1-lin(t,al+.05,cm+.75),2.2)),cx=t=>160+205*cmv(t);
put(rul,{x:1200,y:1330,w:2200,ord:14,pop:1,d:.01,tb:0,t:al,drift:0,sh:.5,sb:40,sy:30});
earth({x:-150,y:880,w:760,ord:9});
moon({x:0,y:0,w:330,ord:13,drift:0,fn:(t,q)=>{q.x=cx(t);q.y=985+8*Math.sin(t*5);q.rot=.5*cmv(t)}});
put(paint(40,40,k=>{k.fillStyle='#d8321f';k.fillRect(0,0,40,40)}),{x:0,y:1290,w:9,ha:36,ord:15,sh:.3,pop:1,d:.01,tb:0,t:al,drift:0,fn:(t,q)=>{q.x=cx(t);q.ha=330/9}});
counter(t=>cmv(t).toFixed(1)+' سم',al+.05,cm+.75,{y:470,w:1000,cw:1000,col:'#a5270f',ticks:12,t:al,sh:.2,pop:1});
B(qs(2,'تقريباً أربعة'),{y:LOW,fs:215,bg:NV,col:CR,x1:cm-.10});
B([['سنتيمتر',cm]],{y:LOW,fs:240,cls:'i',ord:43,t:cm-.04});

// ===== 3  بنفس سرعة نمو أظافرك =====
const ab=go(3),wk=go(4),gr=T(3,'نمو'),fn=T(3,'أظافرك'),HX=640,HW=1150,HY=1330,HH=HW*2092/1500,nx=HX+(.235-.5)*HW,ny=HY+(.07-.5)*HH,tx=HX+(.232-.5)*HW,ty=HY+(.036-.5)*HH;
sc(ab,wk,{g0:'#2fa39a',g1:'#06323a',lp:[540,700],beam:[.10,.16,.10]},[
 [ab,540,1000,1.0,{fz:1.5,k:6,vz:.06}],
 [gr-.02,540,1120,1.35,{push:.3,vz:.05,vr:.03}],
 [fn,nx+20,ny+20,3.0,{fz:.6,k:8,vz:.05,snd:0}],
 [fn+.62,540,980,1.0,{push:.36,vz:.04}]]);
rays(raysTx('rgba(220,255,240,.16)'),440,700,2900,-.24);
flat('hand',{x:HX,y:HY,w:HW,ord:12,t:ab,sh:.5,sx:-24,sy:26,sb:40,fn:(t,q)=>{q.b1=[.23,.10,.34,.025*Math.sin(t*2.2)];q.bp=[.30,.40,0,0];q.rot=.012*Math.sin(t*1.3)}});
neg(fn,'#ffb14e');
moon({x:tx,y:ty-150,w:330,ord:13,t:ab,fn:(t,q)=>{const k=lerp(t,fn+.6,fn+1.5);q.y=ty-158-60*k;q.x=tx+3*Math.sin(t*2.2);q.rot=.3*Math.sin(t*1.1)}});
circle(nx,ny,78,60,fn+.12,'#ff5a1f',{ord:16});S('swish',fn+.2,.6);
B(qs(3,'بنفس سرعة نمو'),{y:LOW,fs:215,bg:NV,col:CR,x1:fn-.08});
B([['أظافرك',fn]],{y:LOW,fs:260,cls:'i',ord:43,t:fn-.02});

// ===== 4  شلون عرفنا؟ =====  a magnifier goes over the moon
const as=go(5),kn=T(4,'عرفنا');
const lensT=paint(1000,1500,k=>{k.save();k.beginPath();k.arc(500,460,360,0,7);k.fillStyle='rgba(205,232,255,.20)';k.fill();k.lineWidth=58;k.strokeStyle='#17110f';k.stroke();k.lineWidth=16;k.strokeStyle='#d9a441';k.beginPath();k.arc(500,460,332,0,7);k.stroke();k.fillStyle='#17110f';k.beginPath();k.roundRect(448,846,104,130,14);k.fill();const g=k.createLinearGradient(430,0,570,0);g.addColorStop(0,'#7a3412');g.addColorStop(.4,'#c8662c');g.addColorStop(1,'#5a230a');k.fillStyle=g;k.beginPath();k.roundRect(425,960,150,520,60);k.fill();k.restore();k.strokeStyle='rgba(255,255,255,.75)';k.lineCap='round';k.lineWidth=20;k.beginPath();k.arc(500,460,268,3.6,4.5);k.stroke()});
sc(wk,as,{g0:'#8a4fd0',g1:'#250a4a',lp:[540,800],beam:[.10,.06,.16]},[
 [wk,540,960,1.0,{fz:1.5,k:6,vz:.06}],
 [kn,600,930,1.7,{fz:.66,k:7,vz:.10,vr:.03,snd:'snap',g:1}],
 [kn+.62,540,960,1.0,{push:.34,vz:.04}]]);
rays(raysTx('rgba(255,235,255,.15)'),540,900,2900,.24);
moon({x:540,y:980,w:900,ord:8,fn:(t,q)=>{q.rot=.05*t}});
const lx=t=>560+190*Math.sin((t-wk)*2.1-.9),ly=t=>990+120*Math.cos((t-wk)*2.6);
// the part under the glass is the same moon, larger, in a round window
{const TT={w:640,h:640};let c,im;late.push(()=>{c=canvR(640,640,()=>{});Object.assign(TT,mk(c))});im=new Image();jobs.push(new Promise(r=>{im.onload=r;im.src='img/moon.webp'}));
 put(TT,{x:0,y:0,w:500,sh:0,box:0,drift:0,ord:11,pop:1,d:.01,tb:0,t:wk,tint:[1.45,1.36,1.18],fn:(t,q)=>{q.x=lx(t);q.y=ly(t);const k=c.getContext('2d');k.clearRect(0,0,640,640);k.save();k.beginPath();k.arc(320,320,318,0,7);k.clip();k.fillStyle='#b88cf0';k.fillRect(0,0,640,640);const z=900*2.0*640/500;k.translate(320-(q.x-540)*2.0*640/500,320-(q.y-980)*2.0*640/500);k.rotate(.05*t);k.drawImage(im,-z/2,-z/2,z,z);k.restore();upd(TT,c)}});
 put(lensT,{x:0,y:0,w:760,sh:.45,box:0,sx:-22,sy:34,sb:36,drift:0,ord:12,pop:1,d:.01,tb:0,t:wk,fn:(t,q)=>{q.x=lx(t);q.y=ly(t)+220}})}
B([['شلون',T(4,'شلون')]],{y:TOP,fs:250,bg:CR,col:NV});
B([['عرفنا؟',kn]],{y:LOW,fs:260,cls:'i',ord:43,t:kn-.02});

// ===== 5  رواد الفضاء تركوا =====
const mi=T(5,'مرايا'),le=T(5,'تركوا'),sp=T(5,'الفضاء');
S('camera',as,1);   // only the falling print here: with the blades too it would flash too often
sc(as,mi,{g0:'#ff8a3a',g1:'#8a1f10',lp:[540,700],beam:[.2,.1,.05]},[
 [as,560,570,2.4,{fz:1.5,k:4.5,vz:-.05,vx:-22}],
 [sp,540,960,1.0,{fz:1.6,k:7,vz:.05,snd:'snap',g:1}],
 [le,600,1220,1.32,{push:.30,vz:.07}]]);
rays(RO,540,700,2900,.24);sky({al:.4});
earth({x:880,y:560,w:280,ord:4,z:-.2});
flat('soil',{x:540,y:1840,w:1700,ord:8,t:as,sh:.4,tint:[1.15,1.08,1]});
img('buzzc',{x:540,y:1100,w:700,ord:12,t:as,pop:1,d:.01,turn:1.1,sh:.55,drift:5,sway:.02,tint:[1.12,1.08,1.02],fn:(t,q)=>{q.b1=[.5,.14,.34,.05*Math.sin(t*1.6)];q.bp=[.5,.28,0,0]}});
print(as-.05,as,{x:520,y:1400,w:440,r:-.12,out:.22,dx:-420});
B(qs(5,'رواد الفضاء'),{y:TOP,fs:240,bg:NV,col:CR,x1:le-.05});
B([['تركوا',le]],{y:LOW,fs:240,cls:'i',ord:44,bg:CR,col:NV});

// ===== 5b  مرايا على سطحه =====
const on=T(5,'على'),nw=go(6);
sc(mi,nw,{g0:'#fbf0d6',g1:'#d59a5a',lp:[540,800],beam:[.12,.08,.03]},[
 [mi,540,960,1.0,{fz:1.7,k:7,vz:.06,fr:.08,snd:0}],
 [on+.05,540,900,1.8,{fz:.72,vz:.10,vr:.04,snd:'snap',g:1}]]);
neg(mi,OR);rays(raysTx('rgba(20,40,110,.12)'),540,960,2900,-.3);
put(roundTx(BL),{x:540,y:980,w:1000,sh:.3,box:0,ord:2,z:-.15,drift:8,pop:1,t:mi});
img('retro',{x:540,y:1000,w:980,ord:12,t:mi,pop:1,d:.01,turn:1.2,sh:.55,drift:6,sway:.02,gloss:.5});
for(const[x,y,p]of[[470,700,0],[690,810,.14],[380,860,.26],[600,940,.36],[800,750,.05]])put(GLO,{x,y,w:200,sh:0,box:0,drift:0,ord:14,add:1,pop:1,d:.01,t:mi,fn:(t,q)=>{q.al=Math.pow(Math.max(0,Math.sin((t-mi+p)*9)),6)}});
B([['مرايا',mi]],{y:TOP,fs:290,cls:'i',ord:42,bg:NV,col:CR,t:mi-.02});
B(qs(5,'على سطحه'),{y:LOW,fs:240,ord:43});

// ===== 6  ولهسه نضرب عليها ليزر =====
const hi=T(6,'نضرب'),la=T(6,'ليزر'),lastC=go(7);
{const lw=2760,lh=lw*RT('f_laser');sc(nw,hi,{g0:NV,g1:'#02040c',vg:.4},[
 [nw,540+lw*.29,960+lh*.09,1.22,{fz:1.4,k:7,vz:.06}],
 [nw+.22,540-lw*.33,960-lh*.06,1.35,{push:.30,vz:.25,g:1.1}]]);
flat('f_laser',{x:540,y:960,w:lw,t:nw,sh:0,ord:2,tint:[1.4,1.4,1.4]});S('toggle',nw,1)}
B([['ولهسه',T(6,'ولهسه')]],{y:LOW,fs:260,cls:'i',bg:CR,col:NV,ord:41});
const mw=t=>620-30*(t-hi),my=t=>760-10*(t-hi);
sc(hi,lastC,{g0:'#1a3a86',g1:'#03071a',lp:[540,800],beam:[.05,.08,.18],vg:.4,dcol:[.7,1,.8]},[
 [hi,620,820,1.6,{fz:.62,k:7,vz:.08}],
 [T(6,'عليها'),540,960,1.0,{push:.30,vz:.03}],
 [la,540,960,1.0,{fz:1.5,k:7,vz:.05,snd:0}]]);
neg(la,'#4dff9a');sky();rays(RN,560,760,2800,.25);
earth({x:500,y:2030,w:1500,ord:13,tint:[1.2,1.15,1.05]});
moon({x:590,y:760,w:620,ord:12,fn:(t,q)=>{q.w=mw(t);q.y=my(t);q.rot=.05*t}});
const BM=beamTx('rgba(235,255,240,1)','rgba(70,255,130,.75)'),A0=()=>[330,1372],hitP=t=>[590+.05*mw(t),my(t)+.08*mw(t)],B0=()=>[760,1382];
beamLine(BM,A0,hitP,t=>30+8*Math.sin(t*40),t=>0,t=>(t-hi+.02)/.12,{ord:14,add:.6});
beamLine(BM,hitP,B0,t=>30+8*Math.sin(t*37),t=>0,t=>(t-la)/.12,{ord:14,add:.6,t:la});
for(const[p,t0]of[[hitP,hi+.1],[A0,hi],[B0,la+.12]])put(GRN,{x:0,y:0,w:360,sh:0,box:0,drift:0,ord:15,add:1,pop:1,d:.01,t:t0,fn:(t,q)=>{[q.x,q.y]=p(t);q.w=300+60*Math.sin(t*23)+260*hit(t,t0,7)}});
S('swish',la+.1,1);
B(qs(6,'نضرب عليها'),{y:TOP,fs:240,bg:CR,col:NV,ord:42});
B([['ليزر',la]],{y:LOW,fs:290,cls:'i',ord:43,t:la-.02});

// ===== 7  ونحسب شكد ابتعد =====  3.8 cm a year since the first mirror of 1969
const hw=T(7,'شكد'),far=T(7,'ابتعد');
vfx('soft',lastC,.7);S('suck',lastC,.7);   // no shutter here: the flash on the laser is only .7 s old
sc(lastC,END,{g0:'#ff8a3a',g1:'#8a1f10',lp:[540,800],beam:[.2,.12,.05]},[
 [lastC,540,1240,1.7,{fz:1.4,k:6,vz:.05}],
 [hw,540,960,1.0,{push:.34,vz:.03}],
 [far,540,960,1.0,{fz:1.4,k:7,vz:.03,snd:0}],
 [far+1.05,540,1060,1.10,{push:.40,vz:.05}]]);
rays(RO,540,900,2900,.22);
const gap=t=>lerp(t,hw,far+.9),MX=t=>mix(360,850,gap(t));
earth({x:190,y:1245,w:440,ord:12});
moon({x:0,y:1245,w:240,ord:13,drift:0,fn:(t,q)=>{q.x=MX(t);q.rot=1.6*gap(t)}});
{const D=paint(1200,60,k=>{k.fillStyle=NV;for(let x=0;x<1200;x+=46)k.fillRect(x,22,28,16)});
 put(D,{x:0,y:1440,w:10,sh:0,box:0,drift:0,ord:11,pop:1,d:.01,tb:0,t:lastC,fn:(t,q)=>{const a=190,b=MX(t);q.x=(a+b)/2;q.w=b-a;q.ha=36/q.w}});
 for(const f of[()=>190,MX])put(paint(20,140,k=>{k.fillStyle=NV;k.fillRect(0,0,20,140)}),{x:0,y:1440,w:14,ha:7,sh:0,drift:0,ord:12,pop:1,d:.01,tb:0,t:lastC,fn:(t,q)=>{q.x=f(t)}})}
neg(far,'#ffd15c');
counter(t=>(2.2*(1-Math.pow(1-lin(t,far,far+1.0),2.4))).toFixed(1)+' متر',far,far+1.0,{y:680,w:980,cw:1000,col:CR,ticks:12,t:far,sh:.5,pop:.8});
B(qs(7,'ونحسب شكد'),{y:TOP,fs:230,bg:NV,col:CR,x1:far-.10});
B([['ابتعد',far]],{y:TOP,fs:280,cls:'i',bg:CR,col:NV,ord:43,t:far-.04});
B([['من',far+.75],['1969',far+.85],['لليوم',far+.95]],{y:LOW,fs:200,bg:NV,col:CR,ord:44});
S('deep',far+1.0,.8);
start(END);
