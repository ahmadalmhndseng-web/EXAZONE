// Style 38, "the page bursts": a page lies calm in its phone, lights up square by square on the beat, bursts out when the music comes in, and its squares come back as the logo.
// Everything a film needs stands in film.json: words, works, colours, the seconds of the music. Here is only how it moves.
import * as T from './three.js';
T.ColorManagement.enabled=false;
const dpr=+(new URL(location.href).searchParams.get('dpr')||1),W=1080,H=1920,F=await (await fetch('film.json')).json(),END=F.time.end;
const B=k=>F.time.first+F.time.step*k;   // the beats: 0 the page is calm, 13 the thumb, 16 the burst, 28 quiet, 32 loud again, 36 the squares gather, 38 the logo
// every colour was chosen for a violet brand: it is turned to the brand's own hue, and a pale or yellow one made deep enough for white words
const hsl=c=>new T.Color(c).getHSL({}),REF=hsl('#7b3aec'),OWN={...hsl(F.colors.main)},lum=c=>{const q=new T.Color(c),f=v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4;return .2126*f(q.r)+.7152*f(q.g)+.0722*f(q.b)};
let DK=Math.min(1,Math.max(.4,OWN.l/REF.l));if(OWN.h>.1&&OWN.h<.19&&OWN.s>.3)OWN.h=.085;   // yellow made deep turns olive: amber instead

const P=(c,k=DK)=>{const q=c.isColor?c:new T.Color(c),h=q.getHSL({});return '#'+new T.Color().setHSL((h.h+OWN.h-REF.h+1)%1,Math.min(1,h.s*Math.min(1.15,OWN.s/REF.s)),h.l<.75?h.l*k:h.l).getHexString()};
while(1.05/(lum(P('#7b3aec'))+.05)<3.6&&DK>.2)DK-=.02;
const G3=(r,g,b)=>{const q=new T.Color(P(new T.Color(r,g,b)));return `vec3(${q.r.toFixed(4)},${q.g.toFixed(4)},${q.b.toFixed(4)})`};
const V=P('#7b3aec'),L=F.colors.light||P('#a78bfa'),D=P('#2e1065'),K=P('#1c0a42');
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k,sm=(t,a,b)=>{const k=cl((t-a)/(b-a));return k*k*(3-2*k)},out=k=>1-Math.pow(1-cl(k),3);
const back=(k,s=1.5)=>{k=cl(k)-1;return 1+(s+1)*k*k*k+s*k*k};
// smooth path through keys, never overshooting
const pch=keys=>{const n=keys.length,x=keys.map(k=>k[0]),y=keys.map(k=>k[1]),h=[],d=[],m=[];for(let i=0;i<n-1;i++){h[i]=x[i+1]-x[i];d[i]=(y[i+1]-y[i])/h[i]}m[0]=d[0];m[n-1]=d[n-2];
 for(let i=1;i<n-1;i++){if(d[i-1]*d[i]<=0)m[i]=0;else{const a=2*h[i]+h[i-1],b=h[i]+2*h[i-1];m[i]=(a+b)/(a/d[i-1]+b/d[i])}}
 return t=>{if(t<=x[0])return y[0];if(t>=x[n-1])return y[n-1];let i=0;while(t>x[i+1])i++;const u=(t-x[i])/h[i],u2=u*u,u3=u2*u;return (2*u3-3*u2+1)*y[i]+(u3-2*u2+u)*h[i]*m[i]+(-2*u3+3*u2)*y[i+1]+(u3-u2)*h[i]*m[i+1]}};

const io=k=>{k=cl(k);return k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2},expo=k=>k>=1?1:1-Math.pow(2,-10*cl(k)),inn=k=>{k=cl(k);return k*k*k};
const im=src=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r(i);i.onerror=()=>j(new Error(src));i.src=src});
const v3=(x,y,z)=>new T.Vector3(x,y,z),qe=(x,y,z)=>new T.Quaternion().setFromEuler(new T.Euler(x,y,z,'YXZ'));
let logo,GL;const sc=new T.Scene(),cam=new T.PerspectiveCamera(34,W/H,.5,900);
const TAN=Math.tan(17*Math.PI/180)*2;
// ---------- materials
const VS='varying vec3 wn,wp;varying vec2 u;void main(){u=uv;vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;wn=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}';
const FS='uniform vec3 col,cam;uniform float flat_,spec,op,um,glow;uniform sampler2D map;varying vec3 wn,wp;varying vec2 u;void main(){vec4 c=vec4(col,op);if(um>.5){vec4 m=texture2D(map,u);c=vec4(um>1.5?col:m.rgb,m.a*op);}if(c.a<.004)discard;vec3 n=normalize(wn),v=normalize(cam-wp);if(!gl_FrontFacing)n=-n;float d=max(0.,dot(n,normalize(vec3(-.35,.55,.75))));vec3 o=c.rgb*mix(.42+.68*d,1.,flat_);o+=spec*pow(max(0.,dot(n,normalize(v+normalize(vec3(-.2,.8,.5))))),36.);gl_FragColor=vec4(o+glow,c.a);}';
const mats=[];const M=(o={})=>{const m=new T.ShaderMaterial({vertexShader:VS,fragmentShader:FS,transparent:!!o.tr,depthWrite:o.dw!==false,uniforms:{map:{value:o.map||null},um:{value:o.map?1:0},flat_:{value:o.flat?1:0},spec:{value:o.spec||0},glow:{value:0},op:{value:o.op??1},col:{value:new T.Color(o.col||'#fff')},cam:{value:cam.position}}});mats.push(m);return m};
const tex=c=>{const t=new T.CanvasTexture(c);t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=8;t.colorSpace=T.NoColorSpace;return t};
const rr=(w,h,r)=>{const s=new T.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.absarc(x+w-r,y+r,r,-Math.PI/2,0);s.lineTo(x+w,y+h-r);s.absarc(x+w-r,y+h-r,r,0,Math.PI/2);s.lineTo(x+r,y+h);s.absarc(x+r,y+h-r,r,Math.PI/2,Math.PI);s.lineTo(x,y+r);s.absarc(x+r,y+r,r,Math.PI,Math.PI*1.5);return s};
const RR=(g,x,y,w,h,r)=>{g.beginPath();g.roundRect(x,y,w,h,r)};
const txt=(g,s,x,y,z,c='#fff',a='center',w=700,max=1e4)=>{g.textBaseline='middle';g.font=`${w} ${z}px Ca`;const m_=g.measureText(s).width;if(m_>max)g.font=`${w} ${z*max/m_}px Ca`;g.fillStyle=c;g.textAlign=a;g.direction=/[\u0600-\u06ff]/.test(s)?'rtl':'ltr';g.fillText(s,x,y)};
// ---------- letters
const polyShapes=(ps,k)=>ps.map(p=>{const s=new T.Shape(p.o.map(q=>new T.Vector2(q[0]*k,q[1]*k)));s.holes=p.h.map(h=>new T.Path(h.map(q=>new T.Vector2(q[0]*k,q[1]*k))));return s});
const solid=(ps,k,dp,A,S)=>{const sh=polyShapes(ps,k),g=new T.ExtrudeGeometry(sh,{depth:dp,bevelEnabled:false});g.translate(0,0,-dp);const gr=new T.Group();gr.add(new T.Mesh(g,S));const f=new T.Mesh(new T.ShapeGeometry(sh),A);f.position.z=dp*.05;gr.add(f);return gr};
const TT=[];
// one line of real letters; face, side: colours. box: {p,q}: where it stands
const title=(s,size,t0,t1,p,q,o={})=>{const d=GL[s];if(!d)return;size=Math.min(size,(o.max||99)/(d.w/1000));const k=size/1000,G=new T.Group(),ls=[];const A=()=>M({col:o.face||'#fff',flat:1}),S=()=>M({col:o.side||V});
 const dp=size*(o.depth||.2),fa=A(),sd=S();for(const l of d.letters){const gr=solid(l.poly,k,dp,fa,sd);G.add(gr);ls.push({gr,i:l.i})}
 const all=solid(d.poly,k,dp,fa,sd);G.add(all);
 const w=d.w*k;ls.forEach(l=>{l.gr.position.x=-w/2});all.position.x=-w/2;const R_=new T.Group();R_.add(G);R_.position.copy(p);if(q)R_.quaternion.copy(q);sc.add(R_);const e={G:R_,ls,all,t0,t1,w,size,o,s};TT.push(e);return e};
const poseTitles=t=>{for(const e of TT){const on=t>=e.t0-.001&&t<e.t1;e.G.visible=on;if(!on)continue;const u=e.o.cut?0:inn((t-e.t1+.13)/.13);const mx=Math.max(...e.ls.map(l=>l.i)),done=e.o.now||(t-e.t0-mx*(e.o.st??.022))/.2>=1;e.all.visible=done;e.all.scale.y=Math.max(.01,1-u);e.all.position.y=-u*e.size*.1;if(done){e.ls.forEach(l=>{l.gr.visible=false});continue}
 for(const l of e.ls){const a=e.o.now?1:(t-e.t0-l.i*(e.o.st??.022))/.2,b=e.o.now?1:back(a,1.7);l.gr.visible=a>0;l.gr.scale.set(1,Math.max(.01,b*(1-u)),1);l.gr.position.z=(1-out(a))*e.size*1.2;l.gr.position.y=-u*e.size*.1}}};
// ---------- the thumb
const _M=M;
const makeThumb=()=>{const G=new T.Group(),W1=M({col:'#fbf8ff',spec:.15}),D1=M({col:P('#c9b8f5'),flat:1}),S1=M({col:P('#a48fe0')});
 // one clean hand shape with thickness, like the arrow; the folds between the fingers are drawn on it
 const s=new T.Shape();s.moveTo(-.05,3.35);s.bezierCurveTo(.25,4.15,1.35,4.0,1.4,3.05);s.bezierCurveTo(1.42,2.2,1.2,1.5,1.1,.95);s.lineTo(3.7,.95);s.lineTo(3.7,-3.7);s.lineTo(.3,-3.7);
 for(let i=3;i>=0;i--){const y=-3.7+(3-i)*.98,x=[-.95,-1.2,-1.1,-.75][i];s.lineTo(x+.45,y);s.bezierCurveTo(x-.15,y,x-.15,y+.98,x+.45,y+.98)}
 s.bezierCurveTo(-.5,1.2,-.45,2.3,-.05,3.35);
 const g=new T.ExtrudeGeometry(s,{depth:.75,bevelEnabled:true,bevelSize:.12,bevelThickness:.14,bevelSegments:4,curveSegments:18});G.add(new T.Mesh(g,[W1,S1]));
 const put=(w,h,d,r_,m,x,y,z)=>{const q=new T.Mesh(new T.ExtrudeGeometry(rr(w,h,r_),{depth:d,bevelEnabled:false,curveSegments:8}),m);q.position.set(x,y,z);G.add(q);return q};
 for(let i=1;i<4;i++)put(1.75,.10,.02,.05,D1,.2,-3.7+(4-i)*.98-.0,.9);
 const nail=put(.62,.95,.02,.3,D1,.68,3.05,.9);nail.rotation.z=.12;
 put(1.2,5.2,1.35,.3,[M({col:V,flat:1}),M({col:P('#4c1d95')})],4.2,-1.4,-.15);put(5,4.3,1.1,.3,[M({col:P('#3b1580'),flat:1}),M({col:K})],7.2,-1.4,-.05);return G};

// ---------- the page
const N=12,used=new Set(),WK=F.works,NM=Array.from({length:N},(_,i)=>WK[i%WK.length].name);
const take=n=>{let i=NM.findIndex((m,i)=>m===n&&!used.has(i));if(i<0)i=NM.findIndex((m,i)=>!used.has(i));used.add(i);return i};
const ST=F.stops.map(s=>({i:take(s.work),text:s.text})),SL=F.slams.map(s=>({i:take(s.work),text:s.text})),REST=[...Array(N).keys()].filter(i=>!ST.some(s=>s.i===i)),CNT=F.frames;
const TW=3.2,TH=TW*16/9,GH=TW*4/3,tiles=[];
const TF='uniform sampler2D map;uniform vec2 sz;uniform float crop,grey,dim,r,edge,scrim,sheen,op;varying vec2 u;void main(){vec2 p=(u-.5)*sz;vec2 q=abs(p)-sz*.5+r;float d=length(max(q,0.))+min(max(q.x,q.y),0.)-r;float aa=fwidth(d);float a=1.-smoothstep(-aa,aa*.2,d);if(a*op<.01)discard;vec3 c=texture2D(map,vec2(u.x,.5+(u.y-.5)*crop)).rgb;float g=dot(c,vec3(.3,.59,.11));c=mix(c,vec3(g)*.65+.04,grey);c*=1.-dim;c*=1.-scrim*smoothstep(.62,.25,u.y)*.72;c+=sheen*exp(-pow((u.x+u.y*.35-.2)*5.,2.))*.0;c=mix(c,'+G3(.80,.70,1)+',edge*smoothstep(-.12,-.03,d));gl_FragColor=vec4(c,a*op);}';
const gridP=i=>v3((i%3-1)*3.27,1.37-Math.floor(i/3)*4.36,.03);
let phone,screen,halo,wall,hand,conf,mini,bgq;
const STOP={};ST.forEach((s,k)=>STOP[s.i]=k);
const SP=[[-26,6,-70,.32,.03],[-26,6,-70,.32,.03],[22,-20,-104,-.38,-.05],[-20,-44,-134,.34,.05],[18,-22,-172,-.3,-.05]].map(a=>({p:v3(a[0],a[1],a[2]),q:qe(0,a[3],a[4])}));
const SB=[18,20,22,24,26].map(B);   // the beat on which the camera stands before each
const C0=v3(0,0,-300),CD=40;
const HOOK=[[-5.3,7.2,7,.5,.12],[5.5,7.4,5,-.45,-.1],[-6.0,2.2,11,.5,-.08],[5.9,2.6,12,-.5,.1],[-5.6,-3.6,6,.4,.12],[5.5,-3.4,8,-.45,-.12],[-5.2,-8.6,12,.45,-.1],[5.3,-8.9,11,-.4,.12],[-.4,2.6,2.5,.05,.03],[2.1,-1.6,8,-.16,-.09],[-2.0,-4.2,12,.2,.08],[1.2,-8.4,15,-.1,-.05]];
const BUR=i=>{const a=i/N*Math.PI*2+.26;return{p:v3(Math.cos(a)*7.2,Math.sin(a)*11.5+1,2+(i*5%7)*1.6),q:qe(-Math.sin(a)*.35,Math.cos(a)*.6,Math.sin(a*2+i)*.3)}};
const FAR={};[[24,16,-66,-.5],[-56,-34,-122,.5],[8,22,-112,-.1],[-76,-20,-170,.5],[6,-66,-142,-.1],[40,-40,-176,-.5],[-10,0,-196,.2]].forEach((f,k)=>FAR[REST[k]]=f);
const rows=[[0,2,4,6,8,10],[1,3,5,7,9,11]];
const drawPage=()=>{const c=document.createElement('canvas'),k=Math.max(1,dpr)*1.05;c.width=1000*k;c.height=2100*k;const g=c.getContext('2d');g.scale(k,k);RR(g,0,0,1000,2100,110);g.clip();g.fillStyle='#0c0f14';g.fillRect(0,0,1000,2100);
 txt(g,'9:41',140,58,42,'#fff','center',700);RR(g,385,28,230,62,31);g.fillStyle='#000';g.fill();g.fillStyle='#fff';for(let i=0;i<4;i++){RR(g,800+i*13,72-i*7-10,9,10+i*7,2);g.fill()}RR(g,868,42,62,30,9);g.fill();
 txt(g,F.handle.replace(/^@/,''),500,160,62,'#fff','center',900,860);
 const q=g.createLinearGradient(50,220,270,440);q.addColorStop(0,L);q.addColorStop(1,V);g.beginPath();g.arc(160,325,108,0,7);g.fillStyle=q;g.fill();g.beginPath();g.arc(160,325,98,0,7);g.fillStyle='#0c0f14';g.fill();g.save();g.beginPath();g.arc(160,325,90,0,7);g.clip();g.drawImage(mark,70,235,180,180);g.restore();
 txt(g,F.name,310,F.job?285:325,56,'#fff','left',900,640);if(F.job)txt(g,F.job,310,358,44,P('#b9a5f0'),'left',700,640);
 if(F.bio)txt(g,F.bio,950,472,42,'#e9e6f2','right',700,900);
 [[520,F.follow,V],[50,F.message,'#2b2f3a']].forEach(([x,s,c])=>{RR(g,x,525,430,92,24);g.fillStyle=c;g.fill();txt(g,s,x+215,573,44,'#fff','center',700)});
 g.strokeStyle='#fff';g.fillStyle='#fff';for(let a=0;a<3;a++)for(let b=0;b<3;b++){RR(g,146+a*16,638+b*16-4,12,12,2);g.fill()}g.globalAlpha=.55;g.lineWidth=5;RR(g,478,636,44,44,10);g.stroke();g.beginPath();g.moveTo(494,648);g.lineTo(510,658);g.lineTo(494,668);g.closePath();g.fill();RR(g,812,636,44,44,10);g.stroke();g.beginPath();g.arc(834,654,8,0,7);g.fill();g.globalAlpha=1;g.fillRect(40,690,260,5);
 g.fillStyle='#12151c';g.fillRect(0,1990,1000,110);g.fillStyle='#fff';RR(g,370,2068,260,10,5);g.fill();g.strokeStyle='#fff';g.lineWidth=6;g.lineJoin='round';[130,315,500,685].forEach((x,i)=>{g.beginPath();if(i===0){g.moveTo(x-22,2048);g.lineTo(x-22,2022);g.lineTo(x,2004);g.lineTo(x+22,2022);g.lineTo(x+22,2048);g.closePath()}else if(i===1)g.roundRect(x-22,2006,44,42,11);else if(i===2){g.moveTo(x-22,2008);g.lineTo(x+24,2008);g.lineTo(x,2048);g.closePath()}else{g.arc(x-3,2024,17,0,7);g.moveTo(x+10,2037);g.lineTo(x+22,2049)}g.stroke()});g.save();g.beginPath();g.arc(870,2027,25,0,7);g.clip();g.drawImage(mark,845,2002,50,50);g.restore();return c};
const rnd=(()=>{let s=7;return()=>{s=(s*16807)%2147483647;return s/2147483647}})();
const clips=new Map();const url=(n,f)=>`clips/${n}-${String(f+1).padStart(3,'0')}.jpg`;
const pic=async u=>{if(clips.has(u)){const x=clips.get(u);clips.delete(u);clips.set(u,x);return x}const b=await createImageBitmap(await (await fetch(u)).blob(),{imageOrientation:'flipY'});clips.set(u,b);if(clips.size>36){const k=clips.keys().next().value;clips.get(k).close();clips.delete(k)}return b};
const ANCH={};ST.forEach((s,k)=>ANCH[s.i]=SB[k]);SL.forEach((s,k)=>ANCH[s.i]=B(32+k));   // a work begins on the beat that brings it to the front
const onT=i=>i<9?B(i):B(16)-.5;
const frame=(i,t)=>{const c=CNT[NM[i]]||1;if(c<2)return 0;const s=t<B(0)?t+i*.17:t<onT(i)?onT(i):t;let x=s-(ANCH[i]??i*.3)+.15;x=((x%(c/30))+c/30)%(c/30);return Math.min(c-1,Math.floor(x*30+.01))};
const build=()=>{
 // background: a white studio, the violet space, the page's own violet
 bgq=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({depthTest:false,depthWrite:false,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,.999,1.);}',fragmentShader:'varying vec2 u;uniform float rad,dark,own,fl;void main(){vec2 p=(u-.5)*vec2(1080.,1920.)/1000.;float r=length(p-vec2(0.,.12));vec3 w=mix(vec3(1.),'+G3(.84,.80,.95)+',smoothstep(.1,1.25,r));vec3 s=mix('+G3(.50,.25,.96)+','+G3(.17,.05,.42)+',smoothstep(0.,1.15,r));s=mix(s,mix('+G3(.17,.07,.38)+','+G3(.055,.02,.15)+',smoothstep(0.,1.1,r)),dark);vec3 o=mix('+G3(.545,.30,.96)+','+G3(.482,.227,.925)+',smoothstep(0.,.5,r));o=mix(o,'+G3(.30,.11,.58)+',smoothstep(.5,1.35,r));s=mix(s,o,own);float e=length(p+vec2(0.,.06));float k=1.-smoothstep(rad-.03,rad,e);vec3 c=mix(w,s,k);c+='+G3(.5,.3,.8)+'*.5*exp(-pow((e-rad)*9.,2.))*step(.01,rad)*(1.-step(1.6,rad));gl_FragColor=vec4(mix(c,'+G3(.96,.93,1)+',fl),1.);}',uniforms:{rad:{value:2},dark:{value:0},own:{value:0},fl:{value:0}}}));bgq.frustumCulled=false;bgq.renderOrder=-10;sc.add(bgq);
 phone=new T.Group();sc.add(phone);const fr=new T.Mesh(new T.ExtrudeGeometry(rr(10.5,21.5,1.4),{depth:.7,bevelEnabled:true,bevelSize:.12,bevelThickness:.12,bevelSegments:4,curveSegments:16}),M({col:P('#2b2440'),spec:.9}));fr.position.z=-.84;phone.add(fr);
 screen=new T.Mesh(new T.PlaneGeometry(10,21),M({flat:1,tr:1,map:tex(drawPage())}));screen.position.z=.0;phone.add(screen);
 const gc=document.createElement('canvas');gc.width=256;gc.height=256;{const g=gc.getContext('2d'),q=g.createRadialGradient(128,128,0,128,128,128);q.addColorStop(0,'rgba(255,255,255,1)');q.addColorStop(.45,'rgba(255,255,255,.45)');q.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=q;g.fillRect(0,0,256,256)}
 const sh=(c,w,h,z,o)=>{const t=document.createElement('canvas');t.width=t.height=256;const g=t.getContext('2d');g.drawImage(gc,0,0);g.globalCompositeOperation='source-in';g.fillStyle=c;g.fillRect(0,0,256,256);const m=new T.Mesh(new T.PlaneGeometry(w,h),M({flat:1,tr:1,dw:false,map:tex(t),op:o}));m.position.z=z;return m};
 wall=sh(P('#4a2a90'),21,33,-5,.5);wall.position.set(1.6,-2.2,-5);wall.renderOrder=-5;phone.add(wall);
 halo=sh(P('#b794ff'),11.5,15,.015,0);halo.position.set(0,-3,.015);phone.add(halo);
 const body=new T.ExtrudeGeometry(rr(TW,TH,.2),{depth:1,bevelEnabled:false,curveSegments:6});body.translate(0,0,-1);
 NM.forEach((n,i)=>{const G=new T.Group(),c=document.createElement('canvas');c.width=720;c.height=1280;const t=new T.Texture();t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=8;t.flipY=false;t.colorSpace=T.NoColorSpace;
  const m=new T.ShaderMaterial({transparent:true,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:TF,uniforms:{map:{value:t},sz:{value:new T.Vector2(TW,TH)},crop:{value:1},grey:{value:0},dim:{value:0},r:{value:.2},edge:{value:0},scrim:{value:0},sheen:{value:0},op:{value:1}}});
  const f=new T.Mesh(new T.PlaneGeometry(1,1),m),b=new T.Mesh(body,M({col:P('#8b5cf6'),spec:.4}));G.add(b);G.add(f);sc.add(G);tiles.push({n,i,G,f,b,m,t,u:''})});
 hand=makeThumb();sc.add(hand);
 // pieces of the logo's timeline float in the space
 {const g=new T.ExtrudeGeometry(rr(1.7,.8,.22),{depth:.3,bevelEnabled:true,bevelSize:.05,bevelThickness:.05,bevelSegments:2,curveSegments:5}),cs=['#ffffff',L,V,P('#4c1d95')];conf=[];const pts=[...SP.map(s=>s.p),v3(0,0,0),C0];
  for(let i=0;i<190;i++){const a=i<70?v3(0,0,0):pts[i%pts.length],r=11+rnd()*26,an=rnd()*6.283;let p=v3(a.x+Math.cos(an)*r,a.y+Math.sin(an)*r*1.1,a.z+rnd()*46-26);const near=SP.some(s=>{const d=v3(0,0,1).applyQuaternion(s.q),w=p.clone().sub(s.p),l=w.dot(d);return l>-3&&l<46&&w.addScaledVector(d,-l).length()<11});if(near)continue;const m=new T.Mesh(g,conf.ms?.[i%4]||M({col:cs[i%4],spec:.5}));conf.ms=conf.ms||cs.map(c=>M({col:c,spec:.5}));m.material=conf.ms[i%4];sc.add(m);conf.push({m,p,burst:i<70,r:[rnd()*6,rnd()*6,rnd()*6],v:rnd()*1.2+.3,s:.5+rnd()*1.1})}}
 // words
 const dk={face:P('#4c1d95'),side:P('#a78bfa')},up=v3(0,0,1);
 const side=P('#4c1d95'),[h1,h2]=F.hook;
 title(h1,h2?2.6:3,-9,.60,v3(0,h2?15.0:13.4,3),null,{now:1,side,face:P('#e2d6ff'),max:13.6});title(h2,2.2,-9,.60,v3(0,12.0,3),null,{now:1,side,max:13.6});
 title(F.calm[0],2.1,B(0),B(4),v3(0,12.6,1),null,{...dk,max:12});title(F.calm[1],2.1,B(4),B(8),v3(0,12.7,1),null,{...dk,max:12});title(F.calm[2],2.0,B(8),B(13)-.02,v3(0,12.6,1),null,{face:V,side:P('#c4b5fd'),max:12});title(F.ask,2.0,B(14)-.3,B(16)-.01,v3(0,11.25,1),null,{face:V,side:P('#c4b5fd'),max:11});
 title(F.drop,2.55,B(16)+.10,B(18)-.12,v3(0,.2,4),null,{side,st:.02,max:12});
 ST.forEach((q,i)=>{const S=SP[i];title(q.text,3.1,SB[i]+(i===1?.0:-.02),i<4?SB[i+1]-(i===0?.02:.1):B(28)-.12,S.p.clone().add(v3(0,9.7,.5).applyQuaternion(S.q)),S.q,{side,max:10.7})});
 F.say.forEach((s,i)=>title(s,1.62,B(28+i),B(32)-.05,v3(0,(F.say.length-1)*.93-.49-i*1.86,-300+6),null,{face:i%2?P('#d6c4ff'):'#fff',side:V,st:.012,max:10.6}));
 SL.forEach((q,k)=>title(q.text,2.1,B(32+k)+.02,B(33+k)-.07,C0.clone().add(v3(0,-4.6,CD-19)),null,{side,st:.008,cut:1,max:5.7}));
 // the small squares that become the logo
 {const at=document.createElement('canvas');at.width=at.height=512;at.id='atlas';const pu=78.5*(40/CD),L_=[],nx=Math.max(4,Math.round(MK.w/34)),ny=Math.max(3,Math.round(MK.h/34)),cw=MK.w/nx,ch=MK.h/ny;
  {const k=document.createElement('canvas');k.width=nx*4;k.height=ny*4;const q=k.getContext('2d',{willReadFrequently:true});q.imageSmoothingQuality='high';q.drawImage(shot,0,0,k.width,k.height);const d=q.getImageData(0,0,k.width,k.height).data;
   for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){const m=[0,0,0,0];for(let b=0;b<4;b++)for(let a=0;a<4;a++){const o=((y*4+b)*k.width+x*4+a)*4,w=d[o+3]/255;m[3]+=w;for(let c=0;c<3;c++)m[c]+=d[o+c]*w}if(m[3]>7)L_.push([(x+.5)*cw-MK.w/2,(y+.5)*ch-MK.h/2,m.slice(0,3).map(v=>v/m[3]/255)])}}
  const geo=new T.PlaneGeometry(1,1),ig=new T.InstancedBufferGeometry();ig.index=geo.index;ig.attributes={...geo.attributes};const n=L_.length,cl_=new Float32Array(n*2),cc=new Float32Array(n*3);L_.forEach((l,i)=>{const k=(i*7)%12;cl_[i*2]=k%4;cl_[i*2+1]=Math.floor(k/4);cc.set(l[2],i*3)});ig.setAttribute('ce',new T.InstancedBufferAttribute(cl_,2));ig.setAttribute('cc',new T.InstancedBufferAttribute(cc,3));
  const t=tex(at);const m=new T.ShaderMaterial({side:T.DoubleSide,vertexShader:'attribute vec2 ce;attribute vec3 cc;varying vec2 u;varying vec3 k;void main(){u=(ce+vec2(uv.x,uv.y))/4.;k=cc;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}',fragmentShader:'uniform sampler2D map;uniform float solid;varying vec2 u;varying vec3 k;void main(){gl_FragColor=vec4(mix(texture2D(map,u).rgb,k,solid),1.);}',uniforms:{map:{value:t},solid:{value:0}}});
  mini=new T.InstancedMesh(ig,m,n);mini.frustumCulled=false;sc.add(mini);mini.at=at;mini.tx=t;mini.L=L_.map((l,i)=>{const a=rnd()*6.283;return{x:l[0]/pu,y:(960-MK.y-l[1])/pu,a,r:3+rnd()*5,sx:(rnd()-.5)*14,sy:(rnd()-.5)*25,z:rnd()*16-2,d:rnd()*.22+ (l[1]/MK.h+.5)*.12,w:[rnd()*5-2.5,rnd()*5-2.5,rnd()*4-2]}});mini.sx=cw/pu*.97;mini.sy=ch/pu*.97}
};
const fillAtlas=async()=>{const g=mini.at.getContext('2d');for(let i=0;i<12;i++){const x=await im(url(NM[i],Math.min(20,(CNT[NM[i]]||1)-1)));g.drawImage(x,0,x.height*.25,x.width,x.width,(i%4)*128,512-(Math.floor(i/4)+1)*128,128,128)}mini.tx.needsUpdate=true};
// ---------- where every square is
const P0=new T.Vector3(),Q0=new T.Quaternion();
const mixP=(a,b,k)=>({p:a.p.clone().lerp(b.p,k),q:a.q.clone().slerp(b.q,k),s:mix(a.s,b.s,k),h:mix(a.h,b.h,k),d:mix(a.d,b.d,k)});
const grid=(i,t)=>{const p=gridP(i),on=onT(i),a=t-on,pop=i<9&&a>0?Math.exp(-a*5)*Math.min(1,a/.05):0,tr=sm(t,B(13),B(16));p.z+=pop*1.5+tr*(.5+.9*Math.abs(Math.sin(i*2.1)));const sk=tr*.09;p.x+=Math.sin(t*41+i*2)*sk;p.y+=Math.cos(t*37+i*3)*sk;
 const pr=Math.exp(-Math.pow((t-B(13))/.07,2));if(i===4)p.z-=pr*.02;return{p,q:qe(Math.sin(t*33+i)*sk*.5,Math.sin(t*29+i)*sk*.5,0),s:(1+pop*.10)*(i===4?1-pr*.1:1)*(i>8?.001:1),h:GH,d:.06+tr*.2+pop*.12}};
const homeOf=(i,t)=>{const k=STOP[i];if(k==null){const f=FAR[i];return{p:v3(f[0],f[1]+Math.sin(t+i)*.8,f[2]),q:qe(0,f[3],Math.sin(t*.7+i)*.08),s:3,h:TH,d:.3}}
 const S=SP[k];let q=S.q.clone(),p=S.p.clone();if(k<2){const tu=Math.PI*back((t-SB[1]+.17)/.42,.9);q=q.multiply(qe(0,(k?Math.PI:0)+tu,0));p.add(v3(0,0,.55).applyQuaternion(q))}const fl=Math.sin(t*1.3+i)*.02;q.multiply(qe(fl,fl*1.4,0));return{p,q,s:3,h:TH,d:.3}};
const rowOf=(i,t)=>{const r=rows[0].includes(i)?0:1,j=rows[r].indexOf(i),sp=5.5,x0=(j-2.5)*sp+(r?1:-1)*((t-B(28))*1.5+.4);const fly=inn((t-B(31)-.12)/.3);return{p:C0.clone().add(v3(x0*(1+fly*1.2),(r?-1:1)*(8.55+fly*16),0)),q:qe(0,-x0*.025,(r?1:-1)*.02),s:1.5,h:TH,d:.25}};
const slamOf=(j,t)=>{const t0=B(32+j),a=(t-t0+.14)/.2,k=out(a),dr=[[14,6],[-15,-4],[2,20],[0,-20]][j];const z=25.4-j*1.5-(t-t0)*1.3;const e=j===3?inn((t-B(36)+.1)/.16):0;return{on:t>t0-.14,p:C0.clone().add(v3(dr[0]*(1-k),dr[1]*(1-k),CD-z-(1-k)*-4)),q:qe(0,-dr[0]*.06*(1-k),(j%2?-1:1)*.5*(1-k)+e*.6),s:3*(25.4-j*1.5)/25.4*(1-e*.98),h:TH,d:.3,sl:1}};
const pose3=(i,t)=>{if(t<.95){const h=HOOK[i],g=grid(i,.95);if(i>8)g.s=.55;const o={p:v3(h[0]*(1+t*.05),h[1]+Math.sin(t*2+i)*.15,h[2]+t*1.2),q:qe(.04*Math.sin(t*3+i),h[3]+t*.1,h[4]),s:1.05,h:TH,d:.3};const k=io((t-.50-(i%5)*.02)/.37);return mixP(o,g,k)}
 const t0=B(16);if(t<t0)return grid(i,t);
 const sj=SL.findIndex(s=>s.i===i);if(sj>=0&&t>B(32+sj)-.14)return slamOf(sj,t);
 if(t<B(28)-.25){const g=grid(i,t0);g.s=i>8?.2:1;const b=BUR(i),e=expo((t-t0)/.42),x=1+Math.max(0,t-t0)*.22;const bp={p:v3(b.p.x*x,b.p.y*x,b.p.z+(t-t0)*5),q:b.q,s:1.18,h:TH,d:.3};const k=io((t-t0-.42)/.36);const A=mixP(g,bp,e);return k>0?mixP(A,homeOf(i,t),k):A}
 const k=io((t-B(28)+.25)/.36);return k<1?mixP(homeOf(i,t),rowOf(i,t),k):rowOf(i,t)};
// ---------- camera: {p, l}
const view=(S,d,x=0,y=0)=>({p:S.p.clone().add(v3(x,2.2+y,d).applyQuaternion(S.q)),q:S.q.clone()});
const camAt=t=>{const L0=(p,l,r=0)=>{const m=new T.Matrix4().lookAt(p,l,v3(0,1,0));return{p,q:new T.Quaternion().setFromRotationMatrix(m).multiply(qe(0,0,r))}};
 const calm=x=>{const k=(x-.95)/5,an=.24*Math.cos(k*Math.PI*1.15),z=47-4*sm(x,.95,5.8);return L0(v3(Math.sin(an)*z,3.2+1.5*Math.sin(k*3),Math.cos(an)*z),v3(0,2.9,0))};
 const hk=x=>L0(v3(-3.2+x*2,1.5,47-x*2.2),v3(0,4.6,2),-.02);
 const mixV=(a,b,k)=>({p:a.p.clone().lerp(b.p,k),q:a.q.clone().slerp(b.q,k)});
 if(t<.95)return mixV(hk(t),calm(.95),io((t-.45)/.5));
 const press=x=>L0(v3(.6*Math.sin(x*3),2.4,41-3.4*sm(x,B(13),B(16))),v3(0,2.3,0));
 if(t<B(16)){const c=mixV(calm(t),press(t),io((t-B(13)+.1)/.5)),a=.10*sm(t,B(13)+.1,B(16));c.p.x+=Math.sin(t*39)*a;c.p.y+=Math.cos(t*33)*a;return c}
 const bur=x=>L0(v3(0,1,mix(28,44,expo((x-B(16))/.3))-(x-B(16))*1.5),v3(0,1,0),.05*Math.sin((x-B(16))*3));
 const stop=(i,x)=>{const a=x-SB[i];return view(SP[i],40.5-a*2.2,(i%2?-1:1)*(.9-a*1.5),.0)};
 const end=x=>({p:C0.clone().add(v3(0,0,CD)),q:qe(0,0,x<B(32)?(1-sm(x,B(28),B(31)))*-.03:0)});
 const seq=[[B(16),bur],[SB[0],x=>stop(0,x)],[SB[1],x=>{const s=stop(0,SB[1]-(x-SB[1])*.6);return s}],[SB[2],x=>stop(2,x)],[SB[3],x=>stop(3,x)],[SB[4],x=>stop(4,x)],[B(28),end]];
 let i=0;while(i<seq.length-1&&t>=seq[i+1][0]+.10)i++;const c=seq[i][1](t),nx=seq[i+1];if(!nx||i===1)return c;const s=nx[0]-.24,k=io((t-s)/.34);if(k<=0)return c;const r=mixV(c,nx[1](t),k);r.p.add(v3(0,0,5*Math.sin(k*Math.PI)));return r};
const shake=t=>{let x=0,y=0;for(const [a,p] of [[B(16),.9],...SB.map(b=>[b,.16]),[B(32),.3],[B(33),.22],[B(34),.22],[B(35),.22],[B(36),.12]]){const q=t-a;if(q>0&&q<.5){const e=Math.exp(-q*11)*p;x+=e*Math.sin(q*70);y+=e*Math.cos(q*58)}}return[x,y]};
const pose=t=>{
 const c=camAt(t),s=shake(t);cam.position.copy(c.p);cam.quaternion.copy(c.q);cam.translateX(s[0]);cam.translateY(s[1]);cam.updateMatrixWorld();
 const u=bgq.material.uniforms;u.rad.value=t<.95?2*(1-io((t-.48)/.42)):t<B(16)?0:Math.max(.02,2*out((t-B(16))/.34));u.dark.value=sm(t,B(28)-.1,B(28)+.15)*(1-sm(t,B(32)-.05,B(32)+.1));u.own.value=sm(t,B(36)-.25,B(36)+.1);u.fl.value=.45*Math.exp(-Math.max(0,t-B(16))*14)*(t>=B(16)?1:0)+.25*Math.exp(-Math.max(0,t-B(32))*16)*(t>=B(32)?1:0);
 const fall=Math.max(0,t-B(16));phone.visible=t<B(18);phone.position.set(0,-fall*fall*210-fall*12,-fall*40);phone.rotation.set(-fall*1.6,fall*.8,fall*.9);wall.material.uniforms.op.value=.5*(1-sm(t,B(16),B(16)+.1))*(t<.95?sm(t,.6,.95):1);
 halo.material.uniforms.op.value=sm(t,B(13),B(16))*1*(t<B(16)?1:0);
 for(const e of tiles){const o=pose3(e.i,t);const hide=t>=B(32)+.02&&!o.sl||t>=B(36)+.06||o.s<.01||(o.sl&&SL.some((s,j)=>s.i===e.i&&t>B(33+j)+.1));e.G.visible=!hide;if(hide)continue;e.G.position.copy(o.p);e.G.quaternion.copy(o.q);e.G.scale.setScalar(o.s);e.f.scale.set(TW,o.h,1);e.b.scale.set(1,o.h/TH,o.d/Math.max(.3,Math.min(1.6,o.s))*1);e.f.position.z=.012;const m=e.m.uniforms;m.sz.value.set(TW,o.h);m.crop.value=o.h/TH;
  const on=t<.95?(1-io((t-.5)/.4)):sm(t,onT(e.i)-.02,onT(e.i)+.08);m.grey.value=t>=B(16)?0:(1-on)*.92;m.r.value=mix(.06,.2,cl((o.h-GH)/(TH-GH)));const a=t-onT(e.i);m.edge.value=t>.95&&t<B(16)?Math.max(a>0&&e.i<9?Math.exp(-a*4):0,sm(t,B(13),B(16))*.8):0;m.dim.value=o.sl?0:.38*sm(t,B(28)-.1,B(28)+.2)*(t<B(32)?1:0);m.scrim.value=o.sl&&SL.some(s=>s.i===e.i&&s.text)?1:0;e.b.visible=o.d>.05}
 {const k=out((t-4.75)/.55),pr=Math.exp(-Math.pow((t-B(13))/.09,2)),go=inn((t-B(14)+.05)/.35);hand.visible=t>4.75&&t<B(16)&&go<1;hand.scale.setScalar(.95);hand.position.set(mix(14,-.55,k)+go*16+.25*Math.sin(t*3)*(1-pr),mix(-22,-6.1,k)-go*18-pr*.15,1.5+(1-pr)*1.3);hand.rotation.set(-.12,-.22,.16)}
 const sp=t<.95||t>=B(16);for(const e of conf){e.m.visible=sp&&t<B(36)+.2&&(t>=B(16)||e.burst);if(!e.m.visible)continue;let p=e.p.clone();if(e.burst){const k=t<.95?1-io((t-.5)/.4):expo((t-B(16))/.5);p.multiplyScalar(.05+.95*k);p.z=p.z*.5+(t<.95?0:fall*6);if(t<.95){e.m.visible=k>.1&&!(p.y>7.5&&Math.abs(p.x)<11);p.z=Math.min(p.z,9)}}p.y+=Math.sin(t*e.v+e.r[0])*.8;e.m.position.copy(p);e.m.rotation.set(e.r[0]+t*e.v,e.r[1]+t*e.v*.8,e.r[2]);e.m.scale.setScalar(e.s)}
 const mt=t-B(36)+.12;mini.visible=mt>0&&t<B(38);if(mini.visible){const mm=new T.Matrix4(),q=new T.Quaternion(),one=v3(0,0,0),e_=new T.Euler();mini.L.forEach((l,i)=>{const k=io((mt-l.d)/.46),a=l.a+(1-k)*2.2,ap=out(mt/.12);e_.set(l.w[0]*(1-k),l.w[1]*(1-k),l.w[2]*(1-k));q.setFromEuler(e_);const sz=mix(3.2,1,k)*ap;const sw=Math.sin(k*Math.PI)*.8;one.set(mix(l.sx,l.x,k)+Math.cos(a)*l.r*sw,mix(l.sy,l.y,k)+Math.sin(a)*l.r*sw,-300+l.z*(1-k));mm.compose(one,q,v3(sz*mini.sx,sz*mini.sy,1));mini.setMatrixAt(i,mm)});mini.instanceMatrix.needsUpdate=true;mini.material.uniforms.solid.value=sm(t,B(38)-.2,B(38)-.04)}
 poseTitles(t)};
// ---------- the sign: the client's logo, or the name of the page; its squares and the end card are both made of this one picture
let shot,mark,MK;
const makeMark=()=>{const c=document.createElement('canvas'),g=c.getContext('2d'),q=F.logo;let w,h,card=null;mark=document.createElement('canvas');mark.width=mark.height=360;const m=mark.getContext('2d');
 if(!q){g.font='900 200px Ca';const rows=F.name.split(' '),z=Math.min(250,200*760/Math.max(...rows.map(r=>g.measureText(r).width)));w=800;h=rows.length*z*1.12+30;c.width=w*2;c.height=h*2;g.scale(2,2);rows.forEach((r,i)=>txt(g,r,w/2,15+(i+.5)*z*1.12,z,'#fff','center',900));
  m.fillStyle=V;m.fillRect(0,0,360,360);txt(m,F.name.trim()[0],180,190,230,'#fff','center',900)}
 else{const k=Math.min(660/logo.width,620/logo.height);w=logo.width*k;h=logo.height*k;
  if(!q.opaque){const L0=lum(q.color),V0=lum(V),r=(Math.max(L0,V0)+.05)/(Math.min(L0,V0)+.05);if(r<2.2)card=L0>.5?K:'#ffffff'}   // a sign that would drown in the ground stands on a card
  const pad=card?60:0;w+=pad*2;h+=pad*2;c.width=w*2;c.height=h*2;g.scale(2,2);if(card||q.opaque){RR(g,0,0,w,h,Math.min(w,h)*.17);g.clip();if(card){g.fillStyle=card;g.fillRect(0,0,w,h)}}g.imageSmoothingQuality='high';g.drawImage(logo,pad,pad,w-2*pad,h-2*pad);
  m.fillStyle=q.opaque?q.ground:card||V;m.fillRect(0,0,360,360);const s=(q.opaque&&Math.abs(w/h-1)<.1?360:225)/Math.max(logo.width,logo.height);m.imageSmoothingQuality='high';m.drawImage(logo,180-logo.width*s/2,180-logo.height*s/2,logo.width*s,logo.height*s)}
 shot=c;MK={w,h,y:780}};
const endcard=t=>{const a=sm(t,B(38)-.035,B(38)-.002);if(a<=0)return;const ph=((t-B(38))%F.time.step),z=1+.022*Math.exp(-ph*10)+.02*cl((t-B(38))/1.8);g.save();g.translate(W/2,900);g.scale(z,z);g.translate(-W/2,-900);
 const pop=1+.10*Math.exp(-Math.pow((t-B(38)-.05)/.06,2));g.save();g.globalAlpha=a;g.translate(W/2,MK.y);g.scale(pop,pop);g.drawImage(shot,-MK.w/2,-MK.h/2,MK.w,MK.h);g.restore();g.globalAlpha=1;
 const n=F.handle,k=back((t-B(39)+.02)/.28,1.6);if(k>0){g.save();g.translate(W/2,1390);g.scale(k,k);txt(g,n,0,0,124,'#fff','center',900,930);g.restore()}
 const b=F.cta?back((t-B(40)+.02)/.3,1.6):0;if(b>0){g.font='900 84px Ca';const tw=Math.min(700,g.measureText(F.cta).width),bw=tw+250,ax=-bw/2+82;g.save();g.translate(W/2,1568);g.scale(b,b);g.shadowColor='rgba(0,0,0,.35)';g.shadowBlur=50;g.shadowOffsetY=18;RR(g,-bw/2,-78,bw,156,78);g.fillStyle='#fff';g.fill();g.shadowColor='transparent';txt(g,F.cta,60,4,84,V,'center',900,700);g.beginPath();g.arc(ax,0,56,0,7);g.fillStyle=V;g.fill();g.strokeStyle='#fff';g.lineWidth=11;g.lineCap=g.lineJoin='round';g.beginPath();g.moveTo(ax,26);g.lineTo(ax,-24);g.moveTo(ax-22,-4);g.lineTo(ax,-26);g.lineTo(ax+22,-4);g.stroke();g.restore()}
 g.restore()};
let R;const cv=document.createElement('canvas');cv.width=W*dpr;cv.height=H*dpr;const g=cv.getContext('2d');
const probe=t=>{const o=[];for(const d of[-.008,.008]){const c=camAt(Math.max(0,t+d));cam.position.copy(c.p);cam.quaternion.copy(c.q);cam.updateMatrixWorld();cam.updateProjectionMatrix();o.push(tiles.map(e=>pose3(e.i,Math.max(0,t+d)).p.project(cam)));}let m=0;for(let i=0;i<N;i++){const a=o[0][i],b=o[1][i];if(Math.abs(a.z)<1&&(Math.abs(a.x)<1.6&&Math.abs(a.y)<1.5))m=Math.max(m,Math.hypot((a.x-b.x)*540,(a.y-b.y)*960))}if(t>B(36)-.12&&t<B(38))m=Math.max(m,40);if(t>.48&&t<.92||t>B(16)&&t<B(18))m=Math.max(m,45);return m};
const draw=async t=>{for(const e of tiles){const u=url(e.n,frame(e.i,t));if(e.u!==u){e.t.dispose();e.t.image=await pic(u);e.t.needsUpdate=true;e.u=u}}
 const mv=probe(t),n=Math.round(cl(mv/4,1,26)),sh=.5/30;g.setTransform(1,0,0,1,0,0);
 for(let i=0;i<n;i++){pose(Math.max(0,t+(n>1?((i+.5)/n-.5)*sh:0)));R.render(sc,cam);g.globalAlpha=1/(i+1);g.drawImage(R.domElement,0,0)}g.globalAlpha=1;g.setTransform(dpr,0,0,dpr,0,0);endcard(t);g.globalAlpha=1};
window.seek=draw;window.grab=async(t,q=.95)=>{await draw(t);return cv.toDataURL('image/jpeg',q)};
Object.assign(window,{cv,W,H,END,WD:{},LINES:[],CUES:F.sounds?[['lib:whoosh-fast',.72,-15],...[0,1,2,3,4,5,6,7,8].map(k=>['lib:pop',B(k),-22,[.3,0,-.3][k%3]]),['lib:swoosh-in',4.95,-20],['lib:mouse-click',B(13),-9],['lib:riser',B(16)-.06,-15],['lib:hit',B(16),-6],['lib:whoosh-big',B(16)+.1,-13],...SB.map((b,i)=>[i===1?'lib:whoosh-double':i%2?'lib:whoosh-fast':'lib:whoosh',b-.06,-15]),['lib:whoosh-out',B(28)-.1,-17],...F.say.map((_,i)=>['lib:tick',B(28+i),-17]),...SL.map((_,i)=>['lib:whoosh-hit',B(32+i),-12+(i?-2:0)]),['lib:whoosh-big',B(36)+.1,-17],['lib:sparkle',B(38),-15],['lib:pop',B(39),-15],...(F.cta?[['lib:pop-up',B(40),-16]]:[])]:[],scenes:[[0,B(0)],[B(0),B(13)],[B(13),B(16)],[B(16),B(18)],...[0,1,2,3].map(i=>[SB[i],SB[i+1]]),[SB[4],B(28)],[B(28),B(32)],[B(32),B(33)],[B(33),B(34)],[B(34),B(35)],[B(35),B(36)],[B(36),END]].map(s=>({t0:s[0],t1:s[1]}))});
(async()=>{await Promise.all(['900 40px Ca','700 40px Ca'].flatMap(f=>[document.fonts.load(f,'سلام'),document.fonts.load(f,'abc')]));GL=await (await fetch('glyphs.json')).json();if(F.logo)logo=await im('img/logo.png');makeMark();
 R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.outputColorSpace=T.LinearSRGBColorSpace;R.setSize(cv.width,cv.height,false);build();await fillAtlas();
 window.TEXTS=[...TT.map(e=>[e.s,Math.max(0,e.t0)]),[F.handle,B(39)],...(F.cta?[[F.cta,B(40)]]:[]),...[F.name,F.job,F.bio].filter(Boolean).map(x=>[x,B(0)])];window.__ok()})().catch(e=>{console.log(e.stack);window.__no(e)});
