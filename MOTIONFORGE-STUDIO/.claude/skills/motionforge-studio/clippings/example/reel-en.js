// The Moon is leaving us
const W_=(s,k=0)=>w(1,s,k)-.04,OR='#ff7426',NV='#0a1738',CR='#f6ead2',END=15.5;
const B=(ws,o)=>bar(ws,{bg:OR,col:'#0a1738',...o}),q1=(s,o)=>wds(1,s,o);
const ev=W_('every')-.02,it=W_('it'),fo=W_('four')-.02,cm=W_('centimetres'),fa=W_('farther'),ab=W_('about')-.02,fn=W_('fingernails')-.02,gr=W_('grow'),wk=W_('we')-.10,be=W_('because'),as=W_('astronauts')-.02,le=W_('left'),mi=W_('mirrors')-.02,up=W_('up'),an=W_('and')-.02,bo=W_('bounce'),la=W_('lasers')-.02,of=W_('off');
const RO=raysTx('rgba(255,236,190,.26)'),RN=raysTx('rgba(120,160,255,.10)'),GLO=glowTx(255,240,205),GRN=glowTx(90,255,140);
const stars=(n,s0=5)=>paint(2400,2600,k=>{let s=s0;const r=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<n;i++){const x=r()*2400,y=r()*2600,a=r();k.fillStyle=`rgba(255,244,214,${.35+.65*r()})`;if(a>.93){const q=9+10*r();k.beginPath();for(let j=0;j<8;j++){const g=j*Math.PI/4,R=j%2?q*.28:q;k.lineTo(x+Math.cos(g)*R,y+Math.sin(g)*R)}k.fill()}else{k.beginPath();k.arc(x,y,1.2+2.6*a*a,0,7);k.fill()}}});
const ST=stars(420),sky=(o={})=>put(ST,{x:540,y:960,w:2700,sh:0,box:0,drift:0,ord:1,z:-.3,t:cur.t0,pop:1,d:.01,...o,fn:(t,q)=>{q.rot=.012*t;q.al=.85+.15*Math.sin(t*7)}});
const moon=(o)=>img('moon',{flat:1,ord:12,pop:1,d:.01,tb:0,t:cur.t0,sh:.45,drift:4,tint:[1.32,1.24,1.08],...o});
const earth=(o)=>img('earth',{flat:1,ord:10,pop:1,d:.01,tb:0,t:cur.t0,sh:.5,drift:3,tint:[1.12,1.08,1.02],...o,fn:(t,q)=>{q.rot=.05*t;o.fn&&o.fn(t,q)}});
// ===== 1  it leaves =====
sc(0,ev,{g0:'#ff8a3a',g1:'#a22a12',lp:[540,760],beam:[.2,.12,.05]},[
 [0,800,560,3.3,{fz:1.7,fx:-120,k:4,vz:-.10,vx:30}],
 [W_('moon'),540,960,1.0,{push:.36,vz:.05}],
 [W_('leaving'),540,960,1.0,{fz:1.45,fr:.05,k:7,vz:-.03,snd:'snap',g:1}]]);
rays(RO,540,800,2900,.22);
const m1=t=>out((t-W_('leaving')-.08)/1.15);
moon({x:540,y:800,w:1010,t:-1,fn:(t,q)=>{const k=m1(t);q.w=mix(1010,430,k);q.y=mix(820,560,k);q.x=mix(540,650,k);q.rot=.06*t-.35*k}});
earth({x:420,y:2050,w:1500,t:W_('leaving'),ord:14});
// a paper thread is pulled tight, then it snaps
{const sn=W_('us')+.02;const LN=paint(400,8,k=>{k.fillStyle=CR;k.fillRect(0,0,400,8)});
 const thr=(k0,k1)=>beamLine(LN,()=>[420,1310],t=>{const k=m1(t);return[mix(540,650,k),mix(820,560,k)+mix(480,190,k)]},9,k0,k1,{ord:11,t:W_('leaving'),sh:.3});
 thr(()=>0,t=>t<sn?.5:.5-.5*out((t-sn)/.22));thr(t=>t<sn?.5:.5+.5*out((t-sn)/.22),()=>1);S('toggle',sn,1.2);vfx('split',sn,.8)}
vfx('white',0,.25);
B(q1('The Moon'),{y:330,fs:210,x1:W_('leaving')-.05});
B(q1('is leaving us'),{y:1720,fs:190,cls:'i',bg:NV,col:CR,ord:44});
// ===== 2  a wider lap every year =====
shutter(ev);
sc(ev,fo,{g0:'#1d3f8c',g1:'#050a1c',lp:[540,900],beam:[.05,.07,.16],dcol:[.8,.9,1]},[
 [ev,540,940,.92,{fz:1.25,vz:.08,vr:.05}],
 [it,540,940,1.12,{fz:.66,k:7,vz:.10,vr:-.06,fr:.16,snd:'snap',g:.9}],
 [W_('almost'),540,900,1.0,{push:.3,vz:.05}]]);
sky();rays(RN,540,900,2800,-.2);
earth({x:540,y:940,w:330,fn:(t,q)=>{q.rot=.5*t}});
{const A=t=>(t-ev)*6.4+.6,Rr=t=>250+130*(t-ev);
 const TT={w:1200,h:1200};let c;late.push(()=>{c=canvR(1200,1200,()=>{});Object.assign(TT,mk(c))});
 put(TT,{x:540,y:940,w:1200,sh:0,box:0,drift:0,ord:8,pop:1,d:.01,tb:0,t:ev,fn:t=>{const k=c.getContext('2d');k.clearRect(0,0,1200,1200);k.lineCap='butt';for(let i=0;i<260;i++){const a=ev+(t-ev)*i/260,b=ev+(t-ev)*(i+.55)/260;k.strokeStyle=i>200?OR:'rgba(246,234,210,.8)';k.lineWidth=i>200?9:5;k.beginPath();for(const u of[a,(a+b)/2,b])k.lineTo(600+Math.cos(A(u))*Rr(u),600+Math.sin(A(u))*Rr(u));k.stroke()}upd(TT,c)}});
 moon({x:0,y:0,w:210,drift:0,fn:(t,q)=>{q.x=540+Math.cos(A(t))*Rr(t);q.y=940+Math.sin(A(t))*Rr(t);q.rot=A(t)}});
 for(let i=0;i<4;i++)S('tick',ev+.35+i*.45,.9)}
print(ev-.05,ev,{x:560,y:1420,w:470,r:.12,out:.38,dx:420});
B(q1('Every year'),{y:330,fs:200,x1:W_('almost')-.05});
say2(q1('it drifts'),{y:1690,fs:210,cls:'i',col:CREAM,ord:41,x1:W_('almost')-.05});
B([['almost',W_('almost')]],{y:330,fs:200,cls:'i',bg:CR,ord:43});
// ===== 3  four centimetres =====
const rul=paint(2200,360,k=>{const g=k.createLinearGradient(0,0,0,360);g.addColorStop(0,'#ffd15c');g.addColorStop(1,'#e39a26');k.fillStyle=g;k.fillRect(0,0,2200,360);for(let i=0;i<360;i+=7){k.fillStyle=`rgba(120,60,10,${.03+.04*((i*37)%5)/5})`;k.fillRect(0,i,2200,3)}k.fillStyle='#2a1608';for(let i=0;i<=100;i++){const x=60+i*20.5,h=i%10===0?130:i%5===0?92:56;k.fillRect(x-(i%10?2:3.5),0,i%10?4:7,h)}k.font='600 96px "Inter Display"';k.textAlign='center';for(let i=0;i<=10;i++)k.fillText(i,60+i*205,250)});
sc(fo,ab,{g0:'#f9e9c4',g1:'#cf8a45',lp:[540,760],beam:[.16,.10,.03]},[
 [fo,540,960,1.0,{fz:1.55,fr:-.08,k:7,vz:.05}],
 [cm,700,1030,1.42,{fz:.7,k:7,vz:.05,vx:40,snd:'snap',g:.9}],
 [fa,540,960,1.0,{push:.36,vz:.07}]]);
vfx('soft',fo,.7);S('suck',fo,.7);
rays(raysTx('rgba(200,90,20,.16)'),540,900,2900,.2);
const cmv=t=>3.8*(1-Math.pow(1-lin(t,fo+.05,fa+.25),2.2)),cx=t=>160+205*cmv(t);
put(rul,{x:1200,y:1330,w:2200,ord:14,pop:1,d:.01,tb:0,t:fo,drift:0,sh:.5,sb:40,sy:30});
earth({x:-150,y:880,w:760,ord:9});
moon({x:0,y:0,w:330,ord:13,drift:0,fn:(t,q)=>{q.x=cx(t);q.y=985+8*Math.sin(t*5);q.rot=.5*cmv(t)}});
put(paint(40,40,k=>{k.fillStyle='#d8321f';k.fillRect(0,0,40,40)}),{x:0,y:1290,w:9,ha:36,ord:15,sh:.3,pop:1,d:.01,tb:0,t:fo,drift:0,fn:(t,q)=>{q.x=cx(t);q.ha=330/9}});
counter(t=>cmv(t).toFixed(1)+' cm',fo+.05,fa+.25,{y:360,w:1080,cw:1000,col:'#a5270f',ticks:12,t:fo,sh:.2,pop:1});
B(q1('centimetres'),{y:1720,fs:170,bg:NV,col:CR,x1:fa-.05});
B(q1('farther away'),{y:1720,fs:180,cls:'i',bg:OR,col:NV,ord:43});
// ===== 4  as fast as a fingernail =====
const HX=640,HW=1150,HY=1330,HH=HW*2092/1500,nx=HX+(.235-.5)*HW,ny=HY+(.07-.5)*HH,tx=HX+(.232-.5)*HW,ty=HY+(.036-.5)*HH;
sc(ab,wk,{g0:'#2fa39a',g1:'#06323a',lp:[540,700],beam:[.10,.16,.10]},[
 [ab,540,960,1.0,{fz:1.5,k:6,vz:.06}],
 [W_('as',1),540,1120,1.35,{push:.3,vz:.05,vr:.03}],
 [fn,nx+20,ny+40,3.3,{fz:.6,k:8,vz:.05,snd:0}],
 [gr,nx+60,ny-40,1.9,{push:.34,vz:-.05}],
 [gr+.62,540,940,.98,{fz:1.4,k:6,vz:.05,snd:'toggle',g:.9}]]);
rays(raysTx('rgba(220,255,240,.16)'),440,700,2900,-.24);
flat('hand',{x:HX,y:HY,w:HW,ord:12,t:ab,sh:.5,sx:-24,sy:26,sb:40,fn:(t,q)=>{q.b1=[.23,.10,.34,.025*Math.sin(t*2.2)];q.bp=[.30,.40,0,0];q.rot=.012*Math.sin(t*1.3)}});
neg(fn,'#ffb14e');
moon({x:tx,y:ty-150,w:330,ord:13,t:ab,fn:(t,q)=>{const k=lerp(t,gr,gr+1.0);q.y=ty-158-70*k;q.x=tx+3*Math.sin(t*2.2);q.rot=.3*Math.sin(t*1.1)}});
circle(nx,ny,78,60,fn+.12,'#ff5a1f',{ord:16});S('swish',fn+.2,.6);
B(q1('about as fast',{}),{y:1740,fs:170,cls:'i',bg:NV,col:CR,x1:fn-.05});
B([['fingernails',fn]],{y:1620,fs:215,ord:43,t:fn-.02});
B([['grow',gr]],{y:1800,fs:170,cls:'i',bg:NV,col:CR,ord:44});
// ===== 5  the astronauts =====
shutter(wk);
sc(wk,mi,{g0:'#ff8a3a',g1:'#8a1f10',lp:[540,700],beam:[.2,.1,.05]},[
 [wk,560,560,2.5,{fz:1.5,k:4.5,vz:-.05,vx:-22}],
 [be,470,1180,1.7,{fz:.72,vy:-40,vz:.05,snd:'toggle',g:.9}],
 [as,540,960,1.0,{fz:1.6,k:7,vz:.05,snd:0}],
 [le,600,1220,1.35,{push:.34,vz:.07}]]);
rays(RO,540,700,2900,.24);
sky({al:.4});
earth({x:880,y:420,w:300,ord:4,z:-.2});
flat('soil',{x:540,y:1810,w:1700,ord:8,t:wk,sh:.4,tint:[1.15,1.08,1]});
img('buzzc',{x:540,y:1010,w:760,ord:12,t:wk,pop:1,d:.01,turn:1.1,sh:.55,drift:5,sway:.02,tint:[1.12,1.08,1.02],fn:(t,q)=>{q.b1=[.5,.14,.34,.05*Math.sin(t*1.6)];q.bp=[.5,.28,0,0]}});
print(wk-.05,wk,{x:520,y:1330,w:460,r:-.12,out:.34,dx:-420});neg(as,'#ff7426');
pass('buzzc',be-.42,1,{y:1500,w:1100});
B(q1('We know'),{y:330,fs:210,bg:NV,col:CR,x1:as-.05});
B([['astronauts',as]],{y:330,fs:225,ord:43,bg:NV,col:CR,t:as-.02});
B([['left',le]],{y:1740,fs:230,cls:'i',ord:44,bg:CR,col:NV});
// ===== 6  the mirrors =====
sc(mi,an,{g0:'#fbf0d6',g1:'#d59a5a',lp:[540,800],beam:[.12,.08,.03]},[
 [mi,540,960,1.0,{fz:1.7,k:7,vz:.06,fr:.08,snd:0}],
 [up,520,870,2.1,{fz:.72,vz:.10,vr:.04,snd:'snap',g:1}]]);
neg(mi,'#ff7426');rays(raysTx('rgba(20,40,110,.12)'),540,900,2900,-.3);
put(roundTx('#1d3f8c'),{x:540,y:920,w:1060,sh:.3,box:0,ord:2,z:-.15,drift:8,pop:1,t:mi});
img('retro',{x:540,y:960,w:1040,ord:12,t:mi,pop:1,d:.01,turn:1.2,sh:.55,drift:6,sway:.02,gloss:.5});
for(const[x,y,p]of[[470,640,0],[690,760,.14],[360,800,.26],[600,900,.36],[820,690,.05]])put(GLO,{x,y,w:200,sh:0,box:0,drift:0,ord:14,add:1,pop:1,d:.01,t:mi,fn:(t,q)=>{q.al=Math.pow(Math.max(0,Math.sin((t-mi+p)*9)),6)}});
B([['mirrors',mi]],{y:330,fs:270,ord:42,bg:NV,col:CR,t:mi-.02,x1:up-.05});
B(q1('up there'),{y:1700,fs:220,cls:'i',ord:43});
// ===== 7  the laser =====
{const lw=2760,lh=lw*RT('f_laser');sc(an,bo,{g0:'#0a1738',g1:'#02040c',vg:.4},[
 [an,540+lw*.29,960+lh*.09,1.22,{fz:1.4,k:7,vz:.06}],
 [W_('still')-.03,540-lw*.33,960-lh*.06,1.35,{push:.30,vz:.25,g:1.1}]]);
flat('f_laser',{x:540,y:960,w:lw,t:an,sh:0,ord:2,tint:[1.4,1.4,1.4]});S('toggle',an,1)}
say2(q1('and we still'),{y:1650,fs:170,cls:'i',col:CREAM,ord:41});
const EY=1990,mw=t=>620-46*(t-bo),my=t=>560-14*(t-bo);
sc(bo,END,{g0:'#1a3a86',g1:'#03071a',lp:[540,700],beam:[.05,.08,.18],vg:.4,dcol:[.7,1,.8]},[
 [bo,620,640,1.7,{fz:.62,k:7,vz:.08}],
 [la,540,960,1.0,{fz:1.5,k:7,vz:0,snd:0}],
 [of+.02,560,760,1.25,{push:.3,vz:.03}],
 [W_('them')+.42,540,960,1.0,{push:.5,vz:-.012}]]);
neg(la,'#4dff9a');sky();rays(RN,560,560,2800,.25);
earth({x:500,y:EY,w:1500,ord:13,tint:[1.2,1.15,1.05]});
moon({x:590,y:560,w:620,ord:12,fn:(t,q)=>{q.w=mw(t);q.y=my(t);q.rot=.05*t}});
const BM=beamTx('rgba(235,255,240,1)','rgba(70,255,130,.75)'),A0=()=>[330,1330],hitP=t=>[590+.05*mw(t),my(t)+.08*mw(t)],B0=()=>[760,1340];
beamLine(BM,A0,hitP,t=>30+8*Math.sin(t*40),t=>0,t=>(t-bo+.02)/.12,{ord:14,add:.6});
beamLine(BM,hitP,B0,t=>30+8*Math.sin(t*37),t=>0,t=>(t-la)/.12,{ord:14,add:.6,t:la});
for(const[p,t0]of[[hitP,bo+.1],[A0,bo],[B0,la+.12]])put(GRN,{x:0,y:0,w:360,sh:0,box:0,drift:0,ord:15,add:1,pop:1,d:.01,t:t0,fn:(t,q)=>{[q.x,q.y]=p(t);q.w=300+60*Math.sin(t*23)+260*hit(t,t0,7)}});
S('snap',bo+.1,1);S('swish',la+.1,1);
B([['bounce',bo]],{y:1650,fs:250,cls:'i',ord:42,x1:la-.05,t:bo-.02});
B([['lasers',la]],{y:1590,fs:300,ord:43,t:la-.02});
B(q1('off them'),{y:1790,fs:150,cls:'i',bg:CR,col:NV,ord:44});
S('deep',W_('them')+.7,.8);
start(END);
