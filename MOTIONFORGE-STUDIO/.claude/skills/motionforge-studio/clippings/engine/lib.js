// The style itself: shots, shutter, flashes, falling prints, word strips, rays, gears, counters, beams. See reference.md.
const INK="#17110f",CREAM="#f1e6cf",RED="#d8321f";
const lerp=(t,a,b)=>io((t-a)/(b-a)),lin=(t,a,b)=>cl((t-a)/(b-a));
const flat=(n,o)=>img(n,{flat:1,drift:0,pop:1,d:.01,tb:0,...o});
// ---------- sounds are placed so that their loudest moment falls on the picture
const PEAK={camera:.19,snap:.055,swish:.085,deep:.15,suck:.40,toggle:.054};
const S=(k,t,g=1,pan=0)=>fx(k,t-(PEAK[k]||0),g,pan);
// ---------- scenes and shots
let HU=null;
const sc=(t0,t1,o,list)=>{const Z=list.map(([t,x,y,z,q={}],i)=>{const s={t,x,y,z,fz:q.push?1:(i%2?1.16:.88),fr:q.push?0:(i%2?.012:-.012),vz:i%2?-.045:.06,vr:i%2?-.006:.006,k:8,hh:.6,...q};for(const j of['vz','vx','vy','vr'])if(s[j])s[j]*=.5;
  if(i&&q.snd!==0){if(q.push)S(q.push>.4?'deep':'swish',t+q.push*.45,q.g||.8);else S(q.snd||'toggle',t,q.g||.6)}return s});
 const c=scene(t0,t1,{dots:.12,...o,shots:Z});use(c);HU={hud:1,t0,t1,shots:[{t:t0,x:CX,y:CY,z:1,vz:0,hh:.8}]};return c};
const hud=f=>{const c=cur;use(HU);f();use(c)};
// words on top of the picture: they keep growing slowly and never sit still
const say2=(ws,o)=>hud(()=>text(ws,{x:CX,max:W-140,gr:.035,sh:.5,z:0,pop:.7,d:.35,...o}));
const bar=(ws,o)=>hud(()=>strip(ws,{x:CX,cls:'r',max:W-110,...o}));
// one full picture for a moment. u,v = the spot to look at, z = how close
const pic=(t0,t1,n,ar,{u=.5,v=.5,z=1,bw=0,o={},...q}={})=>{const wd=Math.max(W,H/ar)*1.06,h=wd*ar,mx=CX/z*1.10,my=CY/z*1.08,x=CX+cl((u-.5)*wd,-(wd/2-mx),wd/2-mx),y=CY+cl((v-.5)*h,-(h/2-my),h/2-my);
 const zm=1.02*Math.max(CX/(wd/2-Math.abs(x-CX)),CY/(h/2-Math.abs(y-CY)));q.fz=Math.max(q.fz??.88,zm/z);sc(t0,t1,{g0:'#2b1a12',g1:'#0b0605',vg:.42,...o},[[t0,x,y,z,q]]);flat(n,{x:CX,y:CY,w:wd,t:t0,sh:0,ord:2,...(q.it||{})});return[x,y,wd,h]};
// a captured photo of the last picture: freezes, shrinks into a white print and falls away over the next scene
const paperTx=paint(400,Math.round(400*(H/W+.09)/1.09),(k,c)=>{paper(k,400,Math.round(400*(H/W+.09)/1.09),'#fbf6ea','#efe6d3')});
const print=(ts,t0,{x=CX+20,y=CY-60,w:W1=W*.48,r=-.09,out:te=.95,dx=-300}={})=>hud(()=>{const pos=(t,q)=>{const k=out((t-t0-.05)/.5),u=Math.max(0,t-t0-te);q.x=mix(CX,x,k)+dx*u*1.4;q.y=mix(CY,y,k)+2600*u*u;q.rot=mix(0,r,k)+.03*(t-t0)*Math.sign(r)+u*.9*Math.sign(r);return mix(W,W1,k)};
 const o={x:CX,y:CY,t:t0,x1:t0+te+1.1,d:.01,pop:1,drift:0,tb:0,ord:90};if(o.x1>cur.t1)o.x1=cur.t1;
 put(paperTx,{...o,w:W*1.046,ha:H/W*.97,sh:.5,sb:60,fn:(t,q)=>{const v=pos(t,q);q.w=v*1.09;q.ha=(v*H/W+v*.09)/q.w}});
 put(snap(ts),{...o,w:W,sh:0,ord:91,fn:(t,q)=>{q.w=pos(t,q)}})});
const shutter=(t,g=1)=>{vfx('shut',t);S('camera',t,g)};
const neg=(t,c='#ff9a3c',g=1)=>{vfx('neg',t,1,c);S('suck',t,.8*g);S('toggle',t,1.1*g);fx('thump',t,.7*g)};
// a dark figure walks past, close to the lens
const pass=(n,t,dir=1,o={})=>hud(()=>img(n,{x:CX,y:1350,w:1250,z:0,blur:26,t,d:.01,pop:1,tb:0,sh:0,turn:0,drift:0,ord:80,tint:[.06,.05,.05],...o,x1:Math.min(HU.t1,t+(o.dur||.95)),fn:(T_,q)=>{const u=(T_-t)/(o.dur||.95);q.x=CX+dir*mix(-W*.6-760,W*.6+760,u);q.y=(o.y||1350)+26*Math.sin(u*11);q.rot=.03*Math.sin(u*11)}}));
// ---------- painted pieces
const halftone=(k,w,h,c,s=16)=>{k.fillStyle=c;for(let y=0;y<h;y+=s)for(let x=(y/s%2)*s/2;x<w;x+=s){k.beginPath();k.arc(x,y,1.5,0,7);k.fill()}};
const gearTx=(n,c0='#d3ab52',c1='#8d6526')=>paint(1000,1000,k=>{const R=486,d=Math.min(60,1500/n),r=R-d;k.translate(500,500);
 k.beginPath();for(let i=0;i<n;i++){const a=i/n*6.28318,s=6.28318/n;for(const[f,q]of[[0,r],[.12,R],[.42,R],[.55,r]])k.lineTo(Math.cos(a+s*f)*q,Math.sin(a+s*f)*q)}k.closePath();
 const rim=r*.80,hub=r*.24,sp=5;for(let i=0;i<sp;i++){const a=i/sp*6.28318+.16,b=(i+1)/sp*6.28318-.16;k.moveTo(Math.cos(a)*rim,Math.sin(a)*rim);k.arc(0,0,rim,a,b);k.arc(0,0,hub*1.25,b-.25,a+.25,true);k.closePath()}
 const g=k.createLinearGradient(-400,-400,400,400);g.addColorStop(0,c0);g.addColorStop(1,c1);k.fillStyle=g;k.fill('evenodd');k.save();k.clip('evenodd');k.strokeStyle='rgba(40,20,8,.42)';k.lineWidth=2.2;for(let q=20;q<R;q+=9){k.beginPath();k.arc(0,0,q,0,7);k.stroke()}k.strokeStyle='rgba(40,20,8,.35)';for(let y=-500;y<500;y+=11){k.beginPath();k.moveTo(-500,y+300);k.lineTo(500,y-300);k.stroke()}k.restore();
 k.strokeStyle='#2a160a';k.lineWidth=6;k.stroke();k.fillStyle='#2a160a';k.beginPath();k.arc(0,0,hub*.34,0,7);k.fill();k.lineWidth=5;for(const q of[hub,r*.9]){k.beginPath();k.arc(0,0,q,0,7);k.stroke()}});
const glowTx=(r,g,b)=>paint(512,512,k=>{const q=k.createRadialGradient(256,256,0,256,256,256);q.addColorStop(0,`rgba(${r},${g},${b},1)`);q.addColorStop(.25,`rgba(${r},${g},${b},.55)`);q.addColorStop(.6,`rgba(${r},${g},${b},.14)`);q.addColorStop(1,`rgba(${r},${g},${b},0)`);k.fillStyle=q;k.fillRect(0,0,512,512)});
const ringTx=(c,lw=16)=>paint(900,900,k=>{k.strokeStyle=c;k.lineWidth=lw;k.beginPath();k.arc(450,450,440-lw,0,7);k.stroke()});
const roundTx=c=>paint(1000,1000,k=>{k.fillStyle=c;k.beginPath();k.arc(500,500,494,0,7);k.fill();k.save();k.clip();halftone(k,1000,1000,'rgba(23,17,15,.10)',14);k.restore()});
const raysTx=c=>paint(1400,1400,k=>{k.fillStyle=c;k.translate(700,700);for(let i=0;i<18;i++){k.beginPath();k.moveTo(0,0);k.arc(0,0,690,i/18*6.28318,(i+.5)/18*6.28318);k.fill()}});
const WARM=glowTx(255,176,84),EMB=glowTx(255,140,40),REDG=glowTx(226,40,26),RAYR=raysTx('rgba(20,4,4,.22)'),RAYW=raysTx('rgba(255,240,205,.30)');
// a turning sun behind the subject, so the background never stands still
const rays=(tx,x,y,wd,sp,o={})=>put(tx,{x,y,w:wd,sh:0,box:0,drift:0,ord:1,z:-.2,t:cur.t0,pop:1,d:.01,...o,fn:(t,q)=>{q.rot=sp*.4*t}});
const gear=(tx,x,y,wd,sp,o={})=>put(tx,{x,y,w:wd,sh:.5,box:0,sx:-22,sy:30,sb:34,drift:0,pop:1,t:cur.t0,d:.01,tb:0,...o,fn:(t,q)=>{q.rot=(o.p||0)+.6*sp*(t-10)}});
// a hand-drawn circle that draws itself
const circle=(x,y,rx,ry,t,col=RED,o={})=>{const TT={w:600,h:600};let c,last=-1;late.push(()=>{c=canvR(600,600,()=>{});Object.assign(TT,mk(c))});return put(TT,{x,y,w:rx*2.2,ha:ry/rx,t,sh:0,box:0,drift:0,ord:30,pop:1,d:.01,tb:0,...o,fn:(T_,q)=>{const k=Math.round(60*out((T_-t)/.42));q.rot=.03*Math.sin(T_*2.3);if(k!==last){last=k;const g=c.getContext('2d');g.clearRect(0,0,600,600);g.strokeStyle=col;g.lineCap='round';g.lineJoin='round';g.beginPath();for(let i=0;i<=k*2.2;i++){const a=-2.2+i/120*6.9,r=262-i*.13+5*Math.sin(a*2.3);g.lineWidth=17;g.lineTo(300+r*Math.cos(a),300+r*Math.sin(a))}g.stroke();upd(TT,c)}}})};
// a counter whose digits roll like a meter
const roll=(from,to,t0,t1,o)=>hud(()=>{if(window.CLEAN)return;const TT={w:900,h:400};let c,last='';const ez=o.ez||(u=>1-Math.pow(1-u,3)),val=t=>mix(from,to,ez(lin(t,t0,t1)));late.push(()=>{c=canvR(900,400,()=>{});Object.assign(TT,mk(c))});
 put(TT,{x:o.x??CX,y:o.y,w:o.w||900,sh:.5,box:0,drift:0,ord:o.ord??50,t:o.t??t0,pop:.8,d:.3,tb:0,x1:o.x1??cur.t1,gr:.04,fn:t=>{const v=val(t),key=v.toFixed(2);if(key===last)return;last=key;const k=c.getContext('2d');k.clearRect(0,0,900,400);k.fillStyle=o.col||CREAM;k.font='400 380px IS';k.textAlign='center';for(let i=0;i<4;i++){const p=10**i,d=v/p,low=d%1,f=i===0?low:Math.max(0,(low-(1-1/p))*p),n=Math.floor(d)%10,X=900-120-i*220;for(const[j,y]of[[n,-f],[(n+1)%10,1-f]])k.fillText(j,X,330+y*400)}upd(TT,c)}});
 const N=o.ticks||10;for(let i=1;i<=N;i++){let a=t0,b=t1;for(let j=0;j<18;j++){const m=(a+b)/2;ez(lin(m,t0,t1))<i/N?a=m:b=m}fx('tick',a,i===N?1:.6)}});
// living figures: a part of the picture bends around a joint
const nod=(t,a=.05,p=0)=>a*Math.sin(t*1.7+p)+a*.45*Math.sin(t*2.9+p*2);

// a scene with its own word layer that spans several scenes
const hud2=(t0,t1,f)=>{const c=cur;use({hud:1,t0,t1,shots:[{t:t0,x:CX,y:CY,z:1,vz:0,hh:.8}]});f();use(c)};
// ratio of any picture in img/ (sizes.js is written by render.mjs)
const RT=n=>window.SIZES[n][1]/window.SIZES[n][0];
const full=(t0,t1,n,q)=>pic(t0,t1,n,RT(n),q);
// a painted counter: say what it shows at every second
const counter=(show,t0,t1,o)=>hud(()=>{if(window.CLEAN)return;const cw=o.cw||1000,TT={w:cw,h:400};let c,last;late.push(()=>{c=canvR(cw,400,()=>{});Object.assign(TT,mk(c))});
 put(TT,{x:o.x??CX,y:o.y,w:o.w||900,sh:o.sh??.5,box:0,drift:0,ord:o.ord??50,t:o.t??t0,pop:o.pop??.8,d:.3,tb:0,x1:o.x1??cur.t1,gr:.03,fn:t=>{const s=show(t);if(s===last)return;last=s;const k=c.getContext('2d');k.clearRect(0,0,cw,400);k.fillStyle=o.col||CREAM;const ar=AR.test(s);k.font=ar?'700 300px Markazi,IS':`${o.st||'400'} 330px ${o.st?'"Inter Display"':'IS'}`;k.direction=ar?'rtl':'ltr';k.textAlign='center';k.fillText(s,cw/2,310);upd(TT,c)}});
 const N=o.ticks||0;for(let i=1;i<=N;i++)fx('tick',t0+(t1-t0)*(1-Math.sqrt(1-i/N)),i===N?1:.6)});
// a painted shape: free drawing on a transparent sheet
const shape=(w0,h0,f,o)=>put(paint(w0,h0,f),{w:w0,sh:0,box:0,drift:0,pop:1,d:.01,tb:0,t:cur.t0,...o});
// a straight beam between two moving points, k from 0 to 1 = how far it has shot
const beamTx=(c0,c1)=>paint(64,64,k=>{const g=k.createLinearGradient(0,0,0,64);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(.3,c1);g.addColorStop(.5,c0);g.addColorStop(.7,c1);g.addColorStop(1,'rgba(0,0,0,0)');k.fillStyle=g;k.fillRect(0,0,64,64)});
const beamLine=(tx,A,B,th,k0,k1,o={})=>put(tx,{x:0,y:0,w:10,sh:0,box:0,drift:0,pop:1,d:.01,tb:0,ord:20,t:cur.t0,...o,fn:(t,q)=>{const[a,b]=A(t),[c,d]=B(t),s=cl(k0(t)),e=cl(k1(t)),l=Math.hypot(c-a,d-b)*Math.max(.0001,e-s),m=(s+e)/2;q.x=a+(c-a)*m;q.y=b+(d-b)*m;q.w=l;q.ha=(typeof th==='function'?th(t):th)/l;q.rot=Math.atan2(d-b,c-a);q.al=e-s>.001?(o.al??1):0}});
