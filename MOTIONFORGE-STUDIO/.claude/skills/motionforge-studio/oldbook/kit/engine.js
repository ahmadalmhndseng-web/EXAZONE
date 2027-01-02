// Paper collage engine. Do not edit for a new topic: write scenes in video.js, words in script.json, pictures in art.json.
// Scene canvas 1920x1080. Movement is posed 12 times a second (PT); t = seconds since the scene started, d = scene length.
const W=1920,H=1080,FPS=24,PF=12;
const IM={},FT=['Anton','AbrilFatface','AlfaSlabOne','Rye','BowlbyOne','Ultra','Bevan'];
const cv=document.createElement('canvas');cv.width=W;cv.height=H;document.body.append(cv);
const mk=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c};
const LA=mk(),LB=mk(),CC=mk();const FULL=location.search.includes('full');
let g; // current ctx
let T=0,PT=0; // smooth time, posed time
function hash(...a){let h=2166136261;for(const c of a.join('|')){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}h^=h>>>13;h=Math.imul(h,1274126177);h^=h>>>16;return (h>>>0)/4294967296}
const rr=(a,b,...k)=>a+(b-a)*hash(...k);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const eo=x=>1-Math.pow(1-cl(x),3), eio=x=>{x=cl(x);return x*x*(3-2*x)}, back=x=>{x=cl(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const boil=(id,a=1)=>[rr(-a,a,id,'x',Math.floor(PT*6)),rr(-a,a,id,'y',Math.floor(PT*6)),rr(-a,a,id,'r',Math.floor(PT*6))*.0035];
const PAT={};
function pat(n){return g.createPattern(IM[n],'repeat')}
function sh(on,b=18,x=8,y=14,a=.5){if(on){g.shadowColor=`rgba(20,10,5,${a})`;g.shadowBlur=b;g.shadowOffsetX=x;g.shadowOffsetY=y}else g.shadowColor='transparent'}
function bg(n){g.drawImage(IM[n],0,0,2000,1160,0,0,W,W*.58)}
function at(x,y,r,s,f){g.save();g.translate(x,y);g.rotate(r||0);if(Array.isArray(s))g.scale(s[0],s[1]);else g.scale(s||1,s||1);f();g.restore()}
// jagged torn line between points
function tear(pts,seed,amp=9,step=16){const o=[];for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];const L=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.max(1,Math.round(L/step));for(let k=0;k<n;k++){const u=k/n,q=(hash(seed,i,k)-.5)*2*amp+Math.sin((i*37+k)*.55+seed.length)*amp*.7;o.push([a[0]+(b[0]-a[0])*u-(b[1]-a[1])/L*q,a[1]+(b[1]-a[1])*u+(b[0]-a[0])/L*q])}}return o}
function path(p){g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath()}
function torn(pts,seed,fill,{amp=9,rim='#f1e7d2',rw=9,sha=.5}={}){const p=tear(pts,seed,amp);path(p);sh(1,26,6,12,sha);g.fillStyle=rim;g.fill();sh(0);
 let cx=0,cy=0;p.forEach(q=>{cx+=q[0];cy+=q[1]});cx/=p.length;cy/=p.length;
 const p2=p.map((q,i)=>{const d=Math.hypot(q[0]-cx,q[1]-cy),k=(rw*(.35+1.1*hash(seed,'r',i>>1)))/d;return[q[0]+(cx-q[0])*k,q[1]+(cy-q[1])*k]});path(p2);g.fillStyle=pat(fill);g.fill()}
function cut(pts,fill,{rim=null,rw=6,sha=.5,b=14}={}){path(pts);sh(1,b,5,9,sha);if(rim){g.lineJoin='round';g.lineWidth=rw*2;g.strokeStyle=rim;g.stroke();sh(0)}g.fillStyle=fill[0]=='#'?fill:pat(fill);g.fill();sh(0)}
function spr(n,x,y,h,{r=0,ax=.5,ay=.5,flip=false,sha=true}={}){const im=IM[n],s=h/im.height;at(x,y,r,[flip?-s:s,s],()=>{if(sha)sh(1,20,flip?-8:8,14,.45);g.drawImage(im,-im.width*ax,-im.height*ay);sh(0)})}
// entry helpers
function slap(t0,f,dur=.25){const u=(PT-t0)/dur;if(u<0)return null;const e=eo(u);return{s:1+.55*(1-e),r:(1-e)*.22,a:cl(u*4+.4)}}
function slapped(t0,id,x,y,r,f,dur){const k=slap(t0,0,dur);if(!k)return;const b=boil(id,1.6);g.save();g.globalAlpha=k.a;at(x+b[0],y+b[1],r+k.r*(hash(id)>.5?1:-1)+b[2],k.s,f);g.restore()}
const COL=[['cream','#1d1b1c'],['red','#f3e8d2'],['black','#f3e8d2'],['white','#b3231f'],['gold','#1d1b1c'],['cream','#b3231f'],['black','#e2b04a'],['white','#1d1b1c']];
function ransom(word,cx,cy,size,t0,{stag=.05,maxw=960,seed=word,cols=null}={}){
 const L=[...word];const ti=L.map((c,i)=>{if(c==' ')return{w:size*.32};const f=FT[Math.floor(hash(seed,i,'f')*FT.length)];g.font=`${size}px ${f}`;const m=g.measureText(c);const cap=g.measureText('H');return{c,f,w:m.width+size*.2,m,cap:cap.actualBoundingBoxAscent}});
 let tot=ti.reduce((a,b)=>a+b.w,0)*.97;const k=Math.min(1,maxw/tot);let x=cx-tot*k/2;let prev=-1;
 ti.forEach((q,i)=>{const w=q.w*.97*k;if(q.c){let ci=Math.floor(hash(seed,i,'c')*COL.length);if(ci==prev)ci=(ci+1)%COL.length;prev=ci;const C=cols?cols[i%cols.length]:COL[ci];
  slapped(t0+i*stag,seed+i,x+w/2,cy+rr(-.07,.07,seed,i,'y')*size,rr(-.09,.09,seed,i,'r'),()=>{g.scale(k,k);const hw=q.w/2*1.06,hh=size*rr(.56,.64,seed,i,'h');const j=(a)=>rr(-7,7,seed,i,a);
   const P=/[,.!:]/.test(q.c)?[[-hw,-hh*.3],[hw,-hh*.35],[hw,hh],[-hw,hh]]:[[-hw+j(1),-hh+j(2)],[hw+j(3),-hh+j(4)],[hw+j(5),hh+j(6)],[-hw+j(7),hh+j(8)]];
   cut(P,C[0],{sha:.55,b:16});g.fillStyle=C[1];g.font=`${size}px ${q.f}`;g.textAlign='center';g.textBaseline='alphabetic';g.fillText(q.c,0,/[,.]/.test(q.c)?hh*.72:q.cap/2)})}x+=w})}
function label(txt,x,y,size,t0,{r=0,c='red',ink='#f6ecd8',font='Anton',id=txt,padx=.42}={}){slapped(t0,id,x,y,r,()=>{g.font=`${size}px ${font}`;const w=g.measureText(txt).width/2+size*padx,h=size*.74,j=a=>rr(-6,6,id,a);cut([[-w+j(1),-h+j(2)],[w+j(3),-h+j(4)],[w+j(5),h+j(6)],[-w+j(7),h+j(8)]],c,{sha:.55});g.fillStyle=ink;g.textAlign='center';g.textBaseline='alphabetic';const m=g.measureText('H').actualBoundingBoxAscent;g.fillText(txt,0,m/2)})}
 // puppet: a cut-out body with cut-out limbs that swing. d={body,x,y (body point that sits on x,y), limbs:[{img,at:[x,y] on the body point,pin:[x,y] in the limb image,rest,swing,phase,scale,front}]}
function puppet(d,x,y,s,{ph=0,run=0,flip=false,tilt=0,id=d.body}={}){const b=boil(id,1.5),up=run?-Math.abs(Math.cos(ph))*46*run:Math.sin(ph)*5;
 at(x+b[0],y+b[1]+up*s,(tilt+(run?Math.sin(ph*2)*.03:Math.sin(ph)*.015)+b[2])*(flip?-1:1),[flip?-s:s,s],()=>{
  const limb=l=>at(l.at[0],l.at[1],(l.rest||0)+Math.sin(ph+(l.phase||0))*(l.swing??.75)*(run||.07),l.scale||1,()=>{sh(1,12,6,9,.4);g.drawImage(IM[l.img],-l.pin[0],-l.pin[1]);sh(0)});
  (d.limbs||[]).filter(l=>!l.front).forEach(limb);sh(1,22,8,14,.45);g.drawImage(IM[d.body],-d.x,-d.y);sh(0);(d.limbs||[]).filter(l=>l.front).forEach(limb)})}
function wheat(yb,n,h,seed,off=0,sway=1){for(let i=-1;i<=n;i++){const x=(i+.5)*W/n+rr(-18,18,seed,i)+off,hh=h*rr(.8,1.15,seed,i,'h'),a=Math.sin(PT*2.2+i*.7)*.035*sway+rr(-.07,.07,seed,i,'a');at(x,yb,a,1,()=>{sh(1,8,4,6,.35);g.strokeStyle=hash(seed,i)>.5?'#b27a22':'#8f6420';g.lineWidth=9;g.beginPath();g.moveTo(0,0);g.lineTo(0,-hh);g.stroke();
   g.fillStyle=['#dba63f','#e8bd5c','#c88d2c'][Math.floor(hash(seed,i,'c')*3)];g.beginPath();for(let k=0;k<5;k++)for(const d of[-1,1]){const y=-hh+k*30;g.moveTo(0,y+16);g.quadraticCurveTo(d*32,y-2,d*20,y-32);g.quadraticCurveTo(d*2,y-20,0,y+16)}g.moveTo(-9,-hh+4);g.lineTo(0,-hh-52);g.lineTo(9,-hh+4);g.fill();sh(0)})}}
function sun(x,y,r,f='red'){const p=[];for(let i=0;i<40;i++){const a=i/40*6.283;p.push([x+Math.cos(a)*r*(1+.012*Math.sin(i*5)),y+Math.sin(a)*r*(1+.012*Math.cos(i*7))])}cut(p,f,{rim:'#f1e7d2',rw:7})}
function hill(y,f,seed,h=60){const p=[[-40,H+60],[-40,y]];for(let i=0;i<=8;i++)p.push([i/8*(W+80)-40,y+Math.sin(i*1.3+seed.length)*h*.5+rr(-h/2,h/2,seed,i)]);p.push([W+40,H+60]);torn(p,seed,f,{amp:7})}
function cam(z0,z1,u,cx=W/2,cy=H/2){const z=z0+(z1-z0)*u;g.translate(cx,cy);g.scale(z,z);g.translate(-cx,-cy);g.translate(Math.sin(T*1.7)*3,Math.cos(T*1.3)*3)}
const strip=(y0,y1,seed,f,amp=10,h=30)=>torn([[-60,y0],[W*.35,y0+h],[W*.68,y0-h*.6],[W+60,y0+h*.4],[W+60,y1],[-60,y1]],seed,f,{amp});
let TM,ST,S,Z,CS,CAP,BEATS,BC,RUN=null;
function setup(tm,sc){const L=sc.lines;TM={dur:tm.dur,vo:tm.vo.map(v=>[v.start,v.end])};S=window.SCENES;Z=L.length-1;RUN=window.RUNNER||null;
 if(S.length!=L.length)throw new Error(`video.js has ${S.length} scenes, script.json has ${L.length} lines`);
 CS=tm.vo.map(v=>[0,v.split]);CAP=L.map(l=>l.caption.length>1?l.caption:[l.caption[0],l.caption[0]]);BC=L.map((l,i)=>l.color||COLS[i%COLS.length]);
 BEATS=L.map(l=>[l.beat,...l.from,l.headline,l.number,l.sub]);ST=TM.vo.map((v,i)=>i?v[0]-.16:0);ST.push(TM.dur)}
const TR=.36;
function caption(i,t){const V=TM.vo[i],l=T-V[0];let k=l>=CS[i][1]?1:0;if(T>V[1]+.5&&i<Z)return;const s=CAP[i][k];const b=boil('cap'+i+k,1);g.font='50px SpecialElite';const w=g.measureText(s).width/2+34;const age=cl((l-CS[i][k]+(i||k?0:9))/.1);at(W/2+b[0],1005+b[1]+(1-age)*14,rr(-.012,.012,'c',i,k),1,()=>{const j=a=>rr(-5,5,s,a);cut([[-w+j(1),-46+j(2)],[w+j(3),-46+j(4)],[w+j(5),44+j(6)],[-w+j(7),44+j(8)]],'white',{sha:.6});g.fillStyle='#1d1b1c';g.textAlign='center';g.textBaseline='alphabetic';g.fillText(s,0,17)})}
function drawScene(i,c,t,d){g=c.getContext('2d');g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;sh(0);g.clearRect(0,0,W,H);g.save();S[i](Math.max(0,t),d);g.restore()}

let WV;
let LN,COLS=["#b3231f","#c98f2e","#5f5a52","#b0632f","#5b7f86"];
function txt(s,x,y,f,c,al='left'){g.font=f;g.fillStyle=c;g.textAlign=al;g.textBaseline='alphabetic';g.fillText(s,x,y)}
function layout(){const c=cv.getContext('2d');g=c;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;sh(0);g.imageSmoothingQuality='high';
 if(FULL){g.drawImage(CC,0,0);return}
 const PW=1400,PH=788;g.fillStyle='#17161a';g.fillRect(0,0,W,H);g.globalAlpha=.55;g.drawImage(IM.black,0,0,W,W*.58);g.globalAlpha=1;
 let i=0;while(i<Z&&T>=ST[i+1]+.12)i++;const B=BEATS[i],CR='#f3e8d2',DM='rgba(243,232,210,.62)',X=1446;
 g.drawImage(CC,0,0,PW,PH);g.fillStyle='rgba(0,0,0,.6)';g.fillRect(PW,0,4,PH);g.fillRect(0,PH,W,4);
 // panel
 txt((Z+1)+' SCENES',X,58,'600 21px Inter',DM);const tc=`00:${String(Math.floor(T)).padStart(2,'0')}`;txt(tc,1874,58,'600 21px JetBrainsMono',DM,'right');
 for(let k=0;k<=Z;k++){const on=k==i;const y=108+k*Math.min(42,294/(Z+1));txt('0'+(k+1),X,y,'600 19px JetBrainsMono',on?'#e8483f':DM);txt(BEATS[k][0],X+48,y,(on?'800':'500')+' 27px Inter',on?'#f0574d':(k<i?DM:CR))}
 g.fillStyle='rgba(243,232,210,.22)';g.fillRect(X,398,428,2);
 const a=i?eo((T-ST[i]-.12)/.25):1;g.save();g.globalAlpha=a;g.translate((1-a)*24,0);
 txt('MADE FROM',X,440,'600 20px Inter',DM);txt(B[1],X,476,'800 27px Inter',CR);txt(B[2],X,508,'500 22px Inter',DM);
 txt(B[3],X,592,'800 34px Inter',CR);let z=126;g.font=z+'px Anton';while(g.measureText(B[4]).width>428)g.font=(--z)+'px Anton';g.fillStyle=CR;g.fillText(B[4],X,722);txt(B[5],X,764,'800 26px Inter','#f0574d');g.restore();
 // timeline
 const x0=46,x1=1874,D=TM.dur,xt=t=>x0+(x1-x0)*t/D;
 for(let s=0;s<=D;s++){const x=xt(s);g.fillStyle='rgba(243,232,210,.35)';g.fillRect(x,812,2,s%5?7:14);if(s%5==0)txt(s+'s',x+8,826,'600 17px JetBrainsMono',DM)}
 for(let k=0;k<=Z;k++){const a=xt(ST[k])+2,b=xt(ST[k+1])-2;g.globalAlpha=k==i?1:.62;cut([[a,838],[b,837],[b,877],[a,878]],BC[k],{sha:.4,b:6});g.globalAlpha=1;txt(BEATS[k][0],a+14,866,'800 21px Inter','#fff6e2')}
 const n=WV.length,yb=1046;for(let k=0;k<n;k++){const x=x0+(x1-x0)*k/n,h=5+WV[k]*72,past=k/n<T/D;g.fillStyle=past?'#d9a13b':'rgba(217,161,59,.28)';g.fillRect(x,yb-h,(x1-x0)/n-3,h)}
 const px=xt(T);g.fillStyle='#f0574d';g.fillRect(px-2,806,4,246);g.beginPath();g.moveTo(px-11,800);g.lineTo(px+11,800);g.lineTo(px,816);g.fill();
 if(RUN)RUN(px,yb,T/D); // your little figure running along the timeline
}

function frame(n){T=n/FPS;PT=Math.floor(T*PF+1e-6)/PF;let i=0;while(i<Z&&T>=ST[i+1])i++;
 const m=CC.getContext('2d');let u=1,next=-1;
 // incoming sheet at scene start; loop sheet at end
 const st=ST[i];if(i>0&&T-st<TR){u=(T-st)/TR;next=i;i=i-1}else if(i==Z&&T>TM.dur-TR-.04){u=(T-(TM.dur-TR-.04))/TR;next=0}
 if(next<0){drawScene(i,LA,PT-ST[i],ST[i+1]-ST[i]);g=m;g.setTransform(1,0,0,1,0,0);g.drawImage(LA,0,0)}
 else{drawScene(i,LA,PT-ST[i],ST[i+1]-ST[i]);
  if(next==0&&i==Z){const sT=T,sP=PT;PT=0;T=0;drawScene(0,LB,0,ST[1]);PT=sP;T=sT}else drawScene(next,LB,PT-ST[next],ST[next+1]-ST[next]);
  g=m;g.setTransform(1,0,0,1,0,0);g.drawImage(LA,0,0);const e=eio(u);const dir=next%3;
  const vec=[[0,1],[1,.12],[-1,.1]][dir];const ox=vec[0]*(1-e)*(W+90),oy=(dir?0:1)*(1-e)*(H+90);
  const p=tear([[-40,-40],[W+40,-40],[W+40,H+40],[-40,H+40]],'sheet'+next,16,20).map(q=>[q[0]+ox,q[1]+oy]);
  if(e<.995){g.save();path(p);sh(1,50,0,0,.7);g.fillStyle='#f1e7d2';g.fill();sh(0);g.restore();
  g.save();path(p.map(q=>[ox+W/2+(q[0]-ox-W/2)*.975,oy+H/2+(q[1]-oy-H/2)*.985]));g.clip();g.drawImage(LB,ox,oy);g.restore()}else g.drawImage(LB,0,0);if(next>0)i=next;else i=(T>TM.vo[Z][1]+.4)?-1:Z}
 g=m;if(i>=0)caption(i,T);
 // grain + vignette
 g.save();g.globalCompositeOperation='overlay';g.globalAlpha=.22;const q=Math.floor(T*12);g.drawImage(IM.grain,-Math.floor(hash('g',q)*200),-Math.floor(hash('h',q)*200));g.restore();
 const v=g.createRadialGradient(960,520,650,960,540,1250);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(20,8,0,.38)');g.fillStyle=v;g.fillRect(0,0,W,H);layout()}
window.ready=(async()=>{await Promise.all(FT.concat('SpecialElite','Inter','JetBrainsMono').map(async f=>{const r=await fetch(`fonts/${f}.ttf`);const ff=new FontFace(f,await r.arrayBuffer(),/Inter|JetB/.test(f)?{weight:'100 900'}:{});await ff.load();document.fonts.add(ff)}));
 const js=async u=>(await fetch(u)).json(),li=await js('tex/list.json');for(const n of li.cutouts)await ld(n,`tex/${n}.png`);for(const n of li.papers)await ld(n,`tex/${n}.jpg`);const c=document.createElement('canvas');c.width=2140;c.height=1300;const x=c.getContext('2d'),d=x.createImageData(2140,1300);let s=7;for(let i=0;i<d.data.length;i+=4){s=(s*1103515245+12345)&0x7fffffff;const v=80+(s>>16)%96;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}x.putImageData(d,0,0);IM.grain=c;
 WV=await js('wave.json');setup(await js('timing.json'),await js('script.json'));return TM.dur})();
async function ld(n,u){const i=new Image();i.src=u;await i.decode();IM[n]=await createImageBitmap(i)}
window.shot=n=>{frame(n);return cv.toDataURL('image/jpeg',.94)};
