// "The jar of Baghdad": the preview of style 31
const END=13.45,T={a:0,close:w(1,'لقوا')-.06,file:5.0,col:w(3,'بطارية')-.14,red:w(4,'لهسه')-.16};
// ===== 1  the dig: from the skin of the jar back into the whole place
const A1=pull({t:0,from:{d:190,x:-60,y:150,b:26},to:{d:2050,y:0},k:3.1,drift:{d:-85,y:-14,yaw:.02},leave:{t:T.close,d:900,y:120,for:.22}}),A2=pull({t:T.close,from:{d:520,x:120,y:-60,r:.14,b:12},to:{d:1330,y:260,r:-.02},k:4.4,drift:{d:30,yaw:.03}});
const dig=scene(T.a,T.file,{bg:'#e7a06a',cam:t=>t<T.close?A1(t):A2(t),haze:['#e9a873',.13],ap:30,look:t=>({con:1.24,gain:1,bloom:.6,dust:.7,sat:.8})});
put(paint(400,600,k=>{const g=k.createLinearGradient(0,0,0,600);g.addColorStop(0,'#4d5f86');g.addColorStop(.35,'#c98f7b');g.addColorStop(.6,'#ffcf92');g.addColorStop(1,'#d98c57');k.fillStyle=g;k.fillRect(0,0,400,600)}),{w:9000,y:300,z:-3400,haze:0,flat:1});
put(glowTx('#fff0c8'),{w:2600,x:2300,y:350,z:-3300,mode:'add',haze:0,flat:1});
img('dig_far',{w:3400,x:CX,y:640,z:-2300});
typed('1936',w(1,'1936')+.12,{x:CX+40,y:-300,z:-900,t1:T.close,fs:580,cps:7,col:'#2b1210',haze:0,ap:0});
img('dig_mid',{w:2700,x:CX-20,y:850,z:-160,sat:.8});
const jarA=img('jar',{w:600,x:CX+42,y:1345,z:0,rz:.10,sh:.5,sx:120,sy:50,sz:90,sb:40});
img('dig_near',{w:2300,x:CX,y:2030,z:620});
tag('قرب بغداد',w(1,'قرب'),{x:CX+20,y:1790,z:190,rz:-.05,fs:120,t1:T.close});
jolt(T.close,{con:1.2},.45);S('deep',.12,1.2);S('swish',T.close,1);fx('thump',T.close,.9);
// ===== 2  the scene becomes a photo with the shape of the jar, in an old file on a desk
const file=scene(T.file,T.col,{bg:'#120b08',ap:22,look:t=>({con:1.12,bloom:.35,vg:.55,dust:.4})});
const desk=img('desk',{w:3700,z:-60});
const PX=CX,PY=CY+40,pg=page({over:'ملف رقم 1',head:['جرّة غريبة','قرب بغداد'],body:'جرّة من الفخار بداخلها أسطوانة نحاس وقضيب حديد. لقوها سنة 1936 قرب بغداد. قسم من الباحثين كال بطارية قديمة، وقسم كال مجرد وعاء ينحفظ بيه الورق. لهسه ماكو جواب أكيد.',w:1400,h:2000,at:[60,560,720,1080]});
const win=shape('jar',{h:.84});const sheet=put(pg,{w:1500,x:PX,y:PY,z:0,sh:.55,sz:40,sb:34});
const PW=700,photo={x:PX-305,y:PY+110,w:PW,z:3};
const ph=portal(dig,win.mask,{...photo,wide:.5,fn:(t,o)=>{o.sat=1-sm((t-T.file-.15)/.4);o.gain=1+.12*sm((t-T.file)/.5)}});put(win.line,{...photo,z:4});
const c0=portalStart(ph),B1=pull({t:T.file,from:{x:c0.x,y:c0.y,d:c0.d},to:{x:0,y:30,d:2120,r:-.05,tilt:.0},k:4.6,drift:{d:-30,r:.012}}),t1=w(2,'أسطوانة')-.1,t2=w(2,'وقضيب')-.08;
const B2=pull({t:t1,from:{d:1250,x:60,y:-160,r:.09,b:6},to:{d:2000,x:170,y:90,r:.03,yaw:.10,tilt:-.10},k:4.2,drift:{d:-40,yaw:-.05}}),B3=pull({t:t2,from:{d:1100,x:330,y:60,r:-.12,b:6},to:{d:1950,x:130,y:110,r:-.03,yaw:-.10,tilt:-.08},k:4.2,drift:{d:-30,yaw:.04},leave:{t:T.col,d:330,x:120,b:14}});
file.cam=t=>t<t1?B1(t):t<t2?B2(t):B3(t);
marker(sheet,0,T.file+.42,{d:.3});marker(sheet,1,T.file+.66,{d:.3});
const fly=(n,t,o)=>img(n,{...o,t,sh:.5,sz:90,sb:40,sx:60,sy:80,fn:(q,p)=>{const e=Math.exp(-(q-t)*6.5);p.y=o.y-1500*e;p.z=o.z+520*e;p.rz=o.rz+1.1*e+.02*Math.sin(q*2);p.blur=14*e}});
fly('tube',t1,{w:320,x:CX+130,y:CY+190,z:240,rz:.2});tag('أسطوانة نحاس',w(2,'أسطوانة')+.1,{x:CX+90,y:CY+740,z:330,rz:-.04,fs:104});
fly('rod',t2,{w:350,x:CX+520,y:CY+240,z:300,rz:-.16});tag('قضيب حديد',w(2,'وقضيب')+.1,{x:CX+250,y:CY+900,z:360,rz:.03,fs:104,bg:'#17120f'});
fx('whoosh',T.file,.9);S('deep',t1,1.1);S('deep',t2,1.1);fx('click',t1+.3,1.2);fx('click',t2+.3,1.2);
// ===== 3  the question, word on word
const C1=pull({t:T.col,from:{d:700,r:.1,b:18},to:{d:1500},k:4,drift:{d:-70}});
scene(T.col,T.red+.0,{bg:'#0d1210',cam:C1,enter:{kind:'sheet',d:.42},ap:40,look:{dust:.8,bloom:.8,vg:.6}});
put(wallTx('#1d2a27',{light:.13}),{w:2900,z:-700});
column([['بطارية',w(3,'بطارية')],['قبل',w(3,'قبل')],['ألفين',w(3,'ألفين')],['سنة؟',w(3,'سنة')]],{y:1260,fs:270,face:'i',col:'#f6ecd8',max:900});
// ===== 4  red light: nobody knows
const jt=w(4,'محد')-.03,D1=pull({t:T.red,from:{d:560,x:10,y:120},to:{d:1720,y:20},k:3.3,drift:{d:-26}}),D2=pull({t:jt,from:{d:1050,x:-30,y:60,r:-.07},to:{d:1990,y:-10,r:.015},k:3.2,drift:{d:18}});
scene(T.red,END,{bg:'#050000',cam:t=>t<jt?D1(t):D2(t),enter:{kind:'iris',d:.5,at:[CX,CY-20],glow:'#ff2413'},ap:36,look:{dust:.9,dcol:[1,.35,.2],bloom:1.1,vg:.6,con:1.08}});
jolt(jt,{con:1.25,gain:1.02},.8);
img('red_room',{w:2700,y:760,z:-520});put(glowTx('#ff2a14',.38),{w:1500,y:470,z:-300,mode:'add'});
img('jar_red',{w:620,y:1180,z:0,sh:.6,sx:0,sy:30,sz:60});
img('lamp',{w:760,x:CX,y:-560,ay:.0,z:120,fn:(t,o)=>{const a=.10*Math.exp(-(t-T.red)*.35)*Math.sin((t-T.red)*3.1+.6);o.rz=a;o.y=-560}});
put(glowTx('#ff5a30',.85),{w:900,x:CX,z:130,fn:(t,o)=>{const a=.10*Math.exp(-(t-T.red)*.35)*Math.sin((t-T.red)*3.1+.6);o.x=CX-1330*Math.sin(a);o.y=-560+1330*Math.cos(a)},mode:'add'});
keyhole(jt,{z:480,y:1000,fn:(t,o)=>{o.w=mix(9000,2500,out((t-jt)/1.1))*(1-.05*(t-jt))}});
word('شنو كانت؟',{t:w(4,'شنو')-.03,x:CX,y:1690,z:560,flat:1,fs:230,face:'i',max:700,ord:60,col:'#ffe9d6'});
S('suck',T.red+.1,1);fx('thump',jt,1.3);S('deep',jt,1.2);fx('thump',w(4,'شنو'),.8);
start(END);
