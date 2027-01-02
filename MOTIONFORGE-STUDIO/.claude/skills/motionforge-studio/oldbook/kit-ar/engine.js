// Paper collage engine. Do not edit for a new topic: write scenes in video.js, words in script.json, pictures in art.json.
// Arabic reel version: 1080x1920, right to left, drawn at any scale (?scale=2 is true 4K).
// The panel covers the scene from y=PY down, so keep subjects above it.
// Scene canvas 1080x1920. Movement is posed 12 times a second (PT); t = seconds since the scene started, d = scene length.
const W=1080,H=1920,FPS=24,PF=12,SC=+(new URLSearchParams(location.search).get('scale')||1);
let PY=1400,CY=1300; // top of the panel, middle of the caption; with "panel":false PY=1920, CY=1480
const IM={},FT=[['Cairo',900],['Lalezar',400],['Rakkas',400],['ArefRuqaa',700],['Lemonada',700],['Amiri',700],['ElMessiri',700],['Changa',800]];
const cv=document.createElement('canvas');cv.width=W*SC;cv.height=H*SC;document.body.append(cv);
const mk=()=>{const c=document.createElement('canvas');c.width=W*SC;c.height=H*SC;return c};
const LA=mk(),LB=mk(),CC=mk();
let g; // current ctx
const TEXTS=new Map(),shown=(s,t)=>{s=s.replace(/\|/g,' ');const k=s+'@'+Math.round(t*2);if(!TEXTS.has(k)||TEXTS.get(k)[1]>t)TEXTS.set(k,[s,t])}; // what is written and from when, for the check
let T=0,PT=0; // smooth time, posed time
function hash(...a){let h=2166136261;for(const c of a.join('|')){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}h^=h>>>13;h=Math.imul(h,1274126177);h^=h>>>16;return (h>>>0)/4294967296}
const rr=(a,b,...k)=>a+(b-a)*hash(...k);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const eo=x=>1-Math.pow(1-cl(x),3), eio=x=>{x=cl(x);return x*x*(3-2*x)}, back=x=>{x=cl(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const boil=(id,a=1)=>[rr(-a,a,id,'x',Math.floor(PT*6)),rr(-a,a,id,'y',Math.floor(PT*6)),rr(-a,a,id,'r',Math.floor(PT*6))*.0035];
const PAT={};
function pat(n){return g.createPattern(IM[n],'repeat')}
function sh(on,b=18,x=8,y=14,a=.5){if(on){g.shadowColor=`rgba(20,10,5,${a})`;g.shadowBlur=b*SC;g.shadowOffsetX=x*SC;g.shadowOffsetY=y*SC}else g.shadowColor='transparent'}
function bg(n){const im=IM[n],k=Math.max(W/im.width,H/im.height);g.drawImage(im,0,0,im.width*k,im.height*k)}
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
// Arabic letters stay joined: a word is only cut after a letter that never joins the next one (ا د ذ ر ز و).
const NJ=/^[اأإآٱدذرزوؤةىء]/;
function pieces(w){const c=w.match(/[\s\S][\u064B-\u065F\u0670]*/gu)||[];if(c.length<4||!/[\u0600-\u06FF]/.test(w))return[w];const o=[];let p='',n=0;c.forEach((q,i)=>{p+=q;n++;if(NJ.test(q)&&n>1&&i<c.length-1){o.push(p);p='';n=0}});if(p)o.push(p);return o}
const fnt=(f,px)=>`${f[1]} ${px}px ${f[0]}`;
const EVEN={};const even=f=>{if(!EVEN[f[0]]){g.font=fnt(f,100);EVEN[f[0]]=72/g.measureText('ا').actualBoundingBoxAscent}return EVEN[f[0]]}; // same letter height in every font
const ar=(al='center')=>{g.direction='rtl';g.textAlign=al;g.textBaseline='alphabetic'};
// ransom('ثلاثة قلوب',x,y,size,start,{maxw,seed}): (x,y) is the middle; '|' starts a new line; whole:true keeps every word on one scrap
function ransom(word,cx,cy,size,t0,{stag=.07,maxw=960,seed=word,cols=null,whole=false,gap=1.5}={}){
 const lines=word.split('|'),hl=size*gap;let n=0,prev=-1,pf=-1;ar();if(PT>=t0)shown(word,Math.max(0,t0));
 lines.forEach((ln,li)=>{const P=[];ln.trim().split(/\s+/).forEach((w,wi)=>{if(wi)P.push({w:size*.3});let fi=Math.floor(hash(seed,wi,li,'f')*FT.length);if(fi==pf)fi=(fi+1)%FT.length;pf=fi;(whole?[w]:pieces(w)).forEach(s=>{const i=n++;let ci=Math.floor(hash(seed,i,'c')*COL.length);if(ci==prev)ci=(ci+1)%COL.length;prev=ci;
   const f=FT[fi],px=size*even(f);g.font=fnt(f,px);const m=g.measureText(s);P.push({s,i,f,px,C:cols?cols[i%cols.length]:COL[ci],w:Math.max(m.actualBoundingBoxLeft+m.actualBoundingBoxRight,size*.22)+size*.18,dx:(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2,a:m.actualBoundingBoxAscent,d:Math.max(0,m.actualBoundingBoxDescent)})})});
  const A=Math.max(...P.map(q=>q.a||0)),D=Math.max(...P.map(q=>q.d||0)),tot=P.reduce((a,b)=>a+b.w*.97,0),k=Math.min(1,maxw/tot),y=cy+(li-(lines.length-1)/2)*hl;let x=cx+tot*k/2;
  P.forEach(q=>{const w=q.w*.97*k;if(q.s)slapped(t0+q.i*stag,seed+q.i,x-w/2,y+rr(-.05,.05,seed,q.i,'y')*size,rr(-.06,.06,seed,q.i,'r'),()=>{g.scale(k,k);const e=size*.15,hw=q.w/2*1.05,base=(A-D)/2,j=a=>rr(-7,7,seed,q.i,a),up=Math.max(q.a,A*.8)+e,dn=Math.max(q.d,D*.55)+e;
   cut([[-hw+j(1),base-up+j(2)],[hw+j(3),base-up+j(4)],[hw+j(5),base+dn+j(6)],[-hw+j(7),base+dn+j(8)]],q.C[0],{sha:.55,b:16});g.fillStyle=q.C[1];g.font=fnt(q.f,q.px);ar();g.fillText(q.s,q.dx,base)});x-=w})})}
function label(txt,x,y,size,t0,{r=0,c='red',ink='#f6ecd8',font='Lalezar',id=txt,padx=.42,maxw=980}={}){if(PT>=t0)shown(txt,Math.max(0,t0));slapped(t0,id,x,y,r,()=>{g.font=`${size}px ${font}`;ar();const m=g.measureText(txt),tw=m.width,k=Math.min(1,maxw/(tw+size*padx*2));g.scale(k,k);const w=tw/2+size*padx,a=m.actualBoundingBoxAscent,d=m.actualBoundingBoxDescent,h=(a+d)/2+size*.24,j=q=>rr(-6,6,id,q);cut([[-w+j(1),-h+j(2)],[w+j(3),-h+j(4)],[w+j(5),h+j(6)],[-w+j(7),h+j(8)]],c,{sha:.55});g.fillStyle=ink;g.font=`${size}px ${font}`;ar();g.fillText(txt,0,(a-d)/2)})}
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
let TM,ST,S,Z,CS,CAP,BEATS,BC,LOOP=true,RUN=null;
function setup(tm,sc){const L=sc.lines;TM={dur:tm.dur,vo:tm.vo.map(v=>[v.start,v.end])};S=window.SCENES;Z=L.length-1;RUN=window.RUNNER||null;
 if(S.length!=L.length)throw new Error(`video.js has ${S.length} scenes, script.json has ${L.length} lines`);
 CS=tm.vo.map(v=>v.parts);CAP=L.map(l=>l.caption);if(sc.panel===false){PY=H;CY=1480}BC=L.map((l,i)=>l.color||COLS[i%COLS.length]);
 LOOP=sc.loop!==false;BEATS=L.map(l=>[l.beat,...(l.from||['','']),l.headline,l.number,l.sub]);ST=TM.vo.map((v,i)=>i?v[0]-.16:0);ST.push(TM.dur)}
const TR=.36;
// caption on a paper strip, one or two rows, the spoken word in red
function caption(i,t){const V=TM.vo[i],l=T-V[0],P=CS[i];if(T>V[1]+.5&&i<Z||!LOOP&&i==Z&&T>V[1]+.15)return;let k=0;while(k<P.length-1&&l>=P[k+1].t)k++;const s=CAP[i][k],words=s.trim().split(/\s+/),px=60;shown(s,V[0]+P[k].t);g.font=`700 ${px}px Amiri`;ar('right');
 const sp=g.measureText(' ').width*1.15,ws=words.map(w=>g.measureText(w).width),sum=a=>a.reduce((x,y)=>x+y,0)+sp*(a.length-1);let rows=[[0,words.length]];if(sum(ws)>880){let b=1,bd=1e9;for(let c=1;c<words.length;c++){const d=Math.max(sum(ws.slice(0,c)),sum(ws.slice(c)));if(d<bd){bd=d;b=c}}rows=[[0,b],[b,words.length]]}
 let on=-1;if(P[k].w&&P[k].w.length==words.length)P[k].w.forEach((a,q)=>{if(l>=a-.04)on=q});if(l>V[1]-V[0]+.1)on=-1;
 const w=Math.max(...rows.map(q=>sum(ws.slice(...q)))),lh=86,h=rows.length*lh/2+16,z=Math.min(1,940/w),b=boil('cap'+i+k,1),age=cl((l-P[k].t+(i||k?.04:9))/.1);
 at(W/2+b[0],CY+b[1]+(1-age)*14,rr(-.01,.01,'c',i,k),z,()=>{const j=a=>rr(-5,5,s,a),hw=w/2+38;cut([[-hw+j(1),-h+j(2)],[hw+j(3),-h+j(4)],[hw+j(5),h+j(6)],[-hw+j(7),h+j(8)]],'white',{sha:.6});g.font=`700 ${px}px Amiri`;ar('right');
  rows.forEach((q,r)=>{let x=sum(ws.slice(...q))/2;const y=(r-(rows.length-1)/2)*lh+18;for(let c=q[0];c<q[1];c++){g.fillStyle=c==on?'#c2211c':'#1d1b1c';g.fillText(words[c],x,y);x-=ws[c]+sp}})})}
function drawScene(i,c,t,d){g=c.getContext('2d');g.setTransform(SC,0,0,SC,0,0);g.globalAlpha=1;sh(0);g.clearRect(0,0,W,H);g.save();S[i](Math.max(0,t),d);g.restore()}

let WV;
let LN,COLS=["#b3231f","#c98f2e","#5f5a52","#b0632f","#5b7f86"];
function txt(s,x,y,f,c,al='right',maxw=0){g.font=f;g.fillStyle=c;ar(al);if(maxw){const w=g.measureText(s).width;if(w>maxw){g.save();g.translate(x,y);g.scale(maxw/w,maxw/w);g.fillText(s,0,0);g.restore();return}}g.fillText(s,x,y)}
function layout(){g=cv.getContext('2d');g.setTransform(SC,0,0,SC,0,0);g.globalAlpha=1;sh(0);g.imageSmoothingQuality='high';g.drawImage(CC,0,0,W,H);if(PY>=H)return;
 let i=0;while(i<Z&&T>=ST[i+1]+.12)i++;const B=BEATS[i],CR='#f3e8d2',DM='rgba(243,232,210,.66)',X=1024;
 torn([[-60,PY],[W*.35,PY+12],[W*.7,PY-8],[W+60,PY+8],[W+60,H+80],[-60,H+80]],'panel','black',{amp:7});const pg=g.createLinearGradient(0,PY+20,0,PY+150);pg.addColorStop(0,'rgba(16,14,17,0)');pg.addColorStop(1,'rgba(16,14,17,.5)');g.fillStyle=pg;g.fillRect(0,PY+20,W,H);
 const a=i?eo((T-ST[i]-.12)/.25):1;g.save();g.globalAlpha=a;g.translate((a-1)*24,0);
 txt(B[3],X,PY+92,'800 46px Cairo',CR,'right',600);if(B[1]||B[2])txt('الصورة من',X,PY+140,'600 23px Cairo',DM);txt(B[1],X,PY+176,'800 30px Cairo',CR,'right',600);txt(B[2],X,PY+210,'600 25px Cairo',DM,'right',600);
 g.font='150px Lalezar';g.fillStyle=CR;g.direction='ltr';g.textAlign='center';const nw=g.measureText(B[4]).width,nk=Math.min(1,320/nw);g.save();g.translate(220,PY+162);g.scale(nk,nk);g.fillText(B[4],0,0);g.restore();txt(B[5],220,PY+210,'800 30px Cairo','#f0574d','center',350);g.restore();
 // timeline, from right to left
 const x0=46,x1=W-46,xt=t=>x1-(x1-x0)*t/TM.dur,y=PY+244;
 for(let k=0;k<=Z;k++){const a=xt(ST[k])-2,b=xt(ST[k+1])+2;g.globalAlpha=k==i?1:.6;cut([[b,y],[a,y-1],[a,y+52],[b,y+53]],BC[k],{sha:.4,b:6});g.globalAlpha=1;txt(BEATS[k][0],(a+b)/2,y+36,'800 27px Cairo','#fff6e2','center',a-b-20)}
 const n=WV.length,yb=PY+412;for(let k=0;k<n;k++){const w=(x1-x0)/n,h=5+WV[k]*76;g.fillStyle=k/n<T/TM.dur?'#d9a13b':'rgba(217,161,59,.28)';g.fillRect(x1-w*(k+1),yb-h,w-2.5,h)}
 const px=xt(T);g.fillStyle='#f0574d';g.fillRect(px-2,y-18,4,yb-y+24);g.beginPath();g.moveTo(px-11,y-24);g.lineTo(px+11,y-24);g.lineTo(px,y-8);g.fill();if(RUN)RUN(px,yb,T/TM.dur)}

function frame(n){T=n/FPS;PT=Math.floor(T*PF+1e-6)/PF;let i=0;while(i<Z&&T>=ST[i+1])i++;
 const m=CC.getContext('2d');let u=1,next=-1;
 // incoming sheet at scene start; loop sheet at end
 const st=ST[i];if(i>0&&T-st<TR){u=(T-st)/TR;next=i;i=i-1}else if(LOOP&&i==Z&&T>TM.dur-TR-.04){u=(T-(TM.dur-TR-.04))/TR;next=0}
 if(next<0){drawScene(i,LA,PT-ST[i],ST[i+1]-ST[i]);g=m;g.setTransform(SC,0,0,SC,0,0);g.drawImage(LA,0,0,W,H)}
 else{drawScene(i,LA,PT-ST[i],ST[i+1]-ST[i]);
  if(next==0&&i==Z){const sT=T,sP=PT;PT=0;T=0;drawScene(0,LB,0,ST[1]);PT=sP;T=sT}else drawScene(next,LB,PT-ST[next],ST[next+1]-ST[next]);
  g=m;g.setTransform(SC,0,0,SC,0,0);g.drawImage(LA,0,0,W,H);const e=eio(u);const dir=next%3;
  const vec=[[0,1],[1,.12],[-1,.1]][dir];const ox=vec[0]*(1-e)*(W+90),oy=(dir?0:1)*(1-e)*(H+90);
  const p=tear([[-40,-40],[W+40,-40],[W+40,H+40],[-40,H+40]],'sheet'+next,16,20).map(q=>[q[0]+ox,q[1]+oy]);
  if(e<.995){g.save();path(p);sh(1,50,0,0,.7);g.fillStyle='#f1e7d2';g.fill();sh(0);g.restore();
  g.save();path(p.map(q=>[ox+W/2+(q[0]-ox-W/2)*.975,oy+H/2+(q[1]-oy-H/2)*.985]));g.clip();g.drawImage(LB,ox,oy,W,H);g.restore()}else g.drawImage(LB,0,0,W,H);if(next>0)i=next;else i=(T>TM.vo[Z][1]+.4)?-1:Z}
 g=m;if(i>=0)caption(i,T);
 // grain + vignette
 g.save();g.globalCompositeOperation='overlay';g.globalAlpha=.22;const q=Math.floor(T*12);g.drawImage(IM.grain,-Math.floor(hash('g',q)*200),-Math.floor(hash('h',q)*200));g.restore();
 const v=g.createRadialGradient(540,760,620,540,800,1300);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(20,8,0,.38)');g.fillStyle=v;g.fillRect(0,0,W,H);layout()}
window.ready=(async()=>{await Promise.all(FT.map(async([f])=>{const r=await fetch(`fonts/${f}.ttf`);const ff=new FontFace(f,await r.arrayBuffer(),{weight:/Cairo|Changa|ElMessiri|Lemonada/.test(f)?'200 1000':'100 900'});await ff.load();document.fonts.add(ff)}));
 const js=async u=>(await fetch(u)).json(),li=await js('tex/list.json');for(const n of li.cutouts)await ld(n,`tex/${n}.png`);for(const n of li.papers)await ld(n,`tex/${n}.jpg`);const c=document.createElement('canvas');c.width=1300;c.height=2140;const x=c.getContext('2d'),d=x.createImageData(1300,2140);let s=7;for(let i=0;i<d.data.length;i+=4){s=(s*1103515245+12345)&0x7fffffff;const v=80+(s>>16)%96;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}x.putImageData(d,0,0);IM.grain=c;
 WV=await js('wave.json');setup(await js('timing.json'),await js('script.json'));return TM.dur})();
async function ld(n,u){const i=new Image();i.src=u;await i.decode();IM[n]=await createImageBitmap(i)}
window.info=()=>({END:TM.dur,LINES:[0,...TM.vo.map(v=>v[0])],texts:[...TEXTS.values()]});
window.shot=n=>{frame(n);return cv.toDataURL('image/jpeg',.94)};
