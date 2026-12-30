// Style 35, "the rope": one rope is tied, opened, drawn into a crown, ridden by a train, thrown across a "no" and tied again round the logo.
// Statues, an engine and old portraits in black and white, one colour, one large word at a time. Drawn on one canvas. See reference.md for what reel.js can write.
const W=1080,H=1920,DPR=+(new URLSearchParams(location.search).get('dpr')||1),cv=document.getElementById('c');cv.width=Math.round(W*DPR);cv.height=Math.round(H*DPR);cv.style.width=W+'px';
const X=cv.getContext('2d'),warn=new Set(),tell=s=>{if(!warn.has(s)){warn.add(s);console.log(s)}},TAU=Math.PI*2,{sin,cos,max,min,abs}=Math;
const cl=(v,a=0,b=1)=>max(a,min(b,v)),lp=(a,b,t)=>a+(b-a)*t,P=(f,a,b)=>cl((f-a)/(b-a)),io=t=>t<.5?4*t**3:1-(-2*t+2)**3/2,out=t=>1-(1-t)**4,ex=(k,n=7)=>k<=0?0:k>=n?1:1-(1-k/n)**4;
const back=(k,n=9)=>{if(k<=0)return 0;if(k>=n)return 1;const t=k/n-1;return 1+2.2*t**3+1.2*t*t};
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)),blend=(a,b,k)=>'#'+hex(a).map((v,i)=>Math.round(lp(v,hex(b)[i],k)).toString(16).padStart(2,'0')).join(''),rgba=(c,a)=>`rgba(${hex(c).join()},${a})`;
const COL={main:'#7b3aec',...(window.COLORS||{})};COL.dark??=blend(COL.main,'#050010',.66);COL.night??=blend(COL.main,'#050010',.9);COL.light??=blend(COL.main,'#ffffff',.42);
const V=COL.main,D=COL.dark,N=COL.night,L_=COL.light,WH='#ffffff';
// ---------- the second of every word. w(n,'word',k): k = 1 for its second time in the line
const AR=/[\u0600-\u06ff]/,L=[0],WD=window.WORDS||{};{let p=.3;for(const n of Object.keys(WD).map(Number).sort((a,b)=>a-b)){L[n]=WD[n].at??p;p=L[n]+WD[n].d+.35}}
const lineEnd=n=>L[n]+WD[n].d,norm=s=>s.toLowerCase().replace(/[\u064b-\u065f\u0670\u0640]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}']/gu,'');
const w=(n,s,k=0)=>{const h=WD[n].w.filter(q=>norm(q[0])===norm(s));if(!h[k])throw `line ${n} has no word "${s}" number ${k+1}. Its words: `+WD[n].w.map(q=>q[0]).join(' ');return L[n]+h[k][1]};
const said=Object.keys(WD).flatMap(n=>WD[n].w.map(q=>L[n]+q[1])),onWord=(t,what)=>{if(said.length&&!said.some(s=>abs(s-t)<.14))tell(`NOT ON A WORD: ${what} comes at ${t.toFixed(2)} s, where no word begins. Take its second from w(n,'word')`)};
// say(n): the words of a line as they come up, one or two at a time. say(n,2,5): only its third to fifth word
const say=(n,a=0,b=99)=>{const q=WD[n].w.slice(a,b),o=[];q.forEach(([s,d],i)=>{const c=o.at(-1),next=(q[i+1]?.[1]??WD[n].d)-d,t=L[n]+d;if(c&&(c.short||next<.2&&i===q.length-1)&&(c[0]+s).length<=13||c&&(c[0]+s).length<=6){c[0]+=' '+s;c.short=next<.2}else{o.push([s,t]);o.at(-1).short=s.length<=3&&!/^(لا|no)$/i.test(s)||next<.2}});return o};
const CUES=[],fx=(k,t,gn)=>CUES.push(['lib:'+k,+max(0,t).toFixed(3),gn]);window.CUES=CUES;window.LINES=L;const scenes=[];window.scenes=scenes;window.PLACES=[];
// ---------- pictures: the things of this style, and photos/ of the film
const I={},jobs=[],load=(k,src)=>jobs.push(new Promise((y,n)=>{const i=new Image();i.onload=()=>{I[k]=i;y()};i.onerror=()=>n(Error('no picture '+src));i.src=src}));
const THINGS='knot hand-l hand-r point shrug push watch man loco tower crowd tv'.split(' ');for(const n of THINGS)load(n,`engine/props/${n}.webp`);
const own=n=>{if(!THINGS.includes(n)&&!I[n]){I[n]=0;load(n,`photos/${n}.png`)}return n};
const sil=(im,c)=>{const o=document.createElement('canvas');o.width=im.width;o.height=im.height;const x=o.getContext('2d');x.drawImage(im,0,0);x.globalCompositeOperation='source-in';x.fillStyle=c;x.fillRect(0,0,o.width,o.height);return o};
function pic(n,x,y,wd,o={}){const i=I[n]||n,h=wd*i.height/i.width;X.save();X.translate(x,y);X.rotate((o.r||0)*Math.PI/180);X.globalAlpha*=o.a??1;X.drawImage(i,-wd*(o.ax??.5),-h*(o.ay??.5),wd,h);X.restore()}
// a photo that fills a box; a cut-out thing stands on its lower edge
function fill(n,x,y,bw,bh,i=0,shift=0){const im=I[n],th=THINGS.includes(n)&&n!=='crowd';if(!im)return;X.save();X.beginPath();X.rect(x,y,bw,bh);X.clip();if(th){X.fillStyle=[L_,blend(V,WH,.7),blend(V,WH,.2)][i%3];X.fillRect(x,y,bw,bh)}const q=th?min(bw*1.05/im.width,bh*.95/im.height):max(bw/im.width,bh/im.height),iw=im.width*q,ih=im.height*q;X.drawImage(im,x+(bw-iw)/2,(th?y+bh-ih:y+(bh-ih)/2)+shift,iw,ih);X.restore()}
// ---------- type: one word comes from close to the lens, is solid by its second picture and settles without a wobble
const F_=(s,wt=800)=>`${wt} ${s}px Alexandria`,face=(s,size,wt)=>{X.font=F_(size,wt);X.textAlign='center';X.textBaseline='alphabetic';X.direction=AR.test(s)?'rtl':'ltr'};
let F=0;
function hit(s,x,y,size,t,o={}){const k=F-t*30+1;if(k<=0||(o.end!=null&&F>=o.end*30-.05))return;face(s,size,o.wt);const wd=X.measureText(s).width,mx=o.mw||930;if(wd>mx)size*=mx/wd;const z=(1+(o.z??.55)*(1-ex(k,8)))*(1+.0009*min(k,90));
 X.save();X.translate(x,y-size*.33);X.scale(z,z);X.rotate((o.r||0)*Math.PI/180);X.translate(0,size*.33);face(s,size,o.wt);X.globalAlpha*=cl(k/2.2);X.lineJoin='round';if(o.st){X.strokeStyle=o.st;X.lineWidth=size*.16;X.strokeText(s,0,0)}X.fillStyle=o.c||WH;X.fillText(s,0,0);X.restore()}
// all words of a scene in its free place, each until the next
const talk=(s,x,y,size,o={})=>{if(window.CLEAN)return;(s.words||[]).forEach(([a,t],i)=>hit(a,x,y,size,t,{end:s.words[i+1]?.[1],...o}))};
function pattern(s,a,rot){X.save();X.translate(540,960);X.rotate(rot*Math.PI/180);face(s,84,700);X.fillStyle=rgba(WH,a);const wd=X.measureText(s).width+170;for(let j=-9;j<10;j++)for(let i=-6;i<7;i++)if(abs(i*wd)<1500)X.fillText(s,i*wd+(j&1?wd/2:0),j*205);X.restore()}
// ---------- grounds
const BGS={v:[blend(V,WH,.3),blend(V,WH,.17),blend(V,WH,.03),blend(V,'#000000',.06)],d:[blend(D,V,.34),blend(D,V,.16),D,blend(D,N,.6)],w:[WH,blend(V,WH,.98),blend(V,WH,.9),blend(V,WH,.8)],l:[blend(V,WH,.72),blend(V,WH,.58),L_,blend(V,WH,.32)],n:[blend(N,V,.22),blend(N,V,.1),N,blend(N,'#000000',.4)]};
function BG(c){const g=X.createRadialGradient(0,-60,40,300,300,1950);[0,.28,.62,1].forEach((q,i)=>g.addColorStop(q,BGS[c][i]));X.fillStyle=g;X.fillRect(-20,-20,W+40,H+40)}
const cam=(x,y,s,r,fn)=>{X.save();X.translate(540,960);X.scale(s,s);X.rotate((r||0)*Math.PI/180);X.translate(-x,-y);fn();X.restore()};
const kick=(...ts)=>{let q=0;for(const t of ts){const k=F-t*30;if(k>=0&&k<8)q+=.035*(1-k/8)**2}return 1+q};
const ring=(x,y,t,c,R=1500,wd=90)=>{const q=P(F,t*30,t*30+13);if(q<=0||q>=1)return;X.save();X.strokeStyle=c;X.globalAlpha=1-q;X.lineWidth=wd*(1-q);X.beginPath();X.arc(x,y,R*out(q),0,TAU);X.stroke();X.restore()};
const rays=(x,y,t,c)=>{const q=P(F,t*30,t*30+9);if(q<=0||q>=1)return;X.save();X.strokeStyle=c;X.lineCap='round';X.lineWidth=16*(1-q)+2;for(let i=0;i<14;i++){const a=i/14*TAU+.2,r=lp(330,900,out(q)),l=170*(1-q);X.beginPath();X.moveTo(x+cos(a)*r,y+sin(a)*r);X.lineTo(x+cos(a)*(r+l),y+sin(a)*(r+l));X.stroke()}X.restore()};
// ---------- the rope: twisted strands stamped along any line
function dense(p,st){const o=[];let c=0;for(let i=1;i<p.length;i++){const dx=p[i][0]-p[i-1][0],dy=p[i][1]-p[i-1][1],l=Math.hypot(dx,dy)||1e-6;while(c<=l){o.push([p[i-1][0]+dx*c/l,p[i-1][1]+dy*c/l,Math.atan2(dy,dx)]);c+=st}c-=l}return o}
function rope(p,wd,o={}){if(p.length<2)return;const line=()=>{X.beginPath();p.forEach((q,i)=>i?X.lineTo(q[0],q[1]):X.moveTo(q[0],q[1]))};X.save();X.lineJoin='round';X.lineCap=o.cap||'round';if(o.sh!==0){X.save();X.strokeStyle=rgba(N,.28);X.lineWidth=wd*1.15;X.translate(wd*.16,wd*.34);line();X.stroke();X.restore()}
 X.strokeStyle=WH;X.lineWidth=wd*1.28;line();X.stroke();X.strokeStyle='#4b4652';X.lineWidth=wd*1.02;line();X.stroke();X.lineWidth=max(1,wd*.045);X.strokeStyle='rgba(50,44,60,.75)';
 const g=X.createLinearGradient(0,-wd*.62,0,wd*.62);g.addColorStop(0,'#c9c5cf');g.addColorStop(.3,'#ffffff');g.addColorStop(.62,'#cbc7d1');g.addColorStop(1,'#77717f');X.fillStyle=g;
 for(const[x,y,a]of dense(p,wd*.42)){X.save();X.translate(x,y);X.rotate(a-.62);X.beginPath();X.ellipse(0,0,wd*.215,wd*.585,0,0,TAU);X.fill();X.stroke();X.restore()}X.restore()}
const cut=(p,a,b)=>{const q=dense(p,6),n=q.length;return q.slice(Math.floor(n*cl(a)),Math.ceil(n*cl(b)))};
const arc=(x,y,r,a,b,n=60)=>Array.from({length:n+1},(_,i)=>[x+cos(lp(a,b,i/n))*r,y+sin(lp(a,b,i/n))*r]);
const hand=(d,x,y,wd,r)=>pic(d<0?'hand-l':'hand-r',x,y,wd,{r,ay:.18});
// what the rope can draw: one or more lines in a box of 900 x 900 round 0,0
const heart=()=>Array.from({length:81},(_,i)=>{const a=-Math.PI+i/80*TAU;return[26*16*sin(a)**3,-26*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))-40]});
const SHAPES={crown:[[[-330,300],[-392,-130],[-185,72],[0,-250],[185,72],[392,-130],[330,300]],[[-385,350],[385,350]]],house:[[[-400,-20],[0,-380],[400,-20]],[[-290,-90],[-290,370],[290,370],[290,-90]],[[-80,370],[-80,120],[80,120],[80,370]]],
 check:[[[-370,40],[-110,300],[390,-270]]],up:[[[-390,330],[-130,60],[60,180],[380,-250]],[[130,-270],[395,-275],[385,-10]]],star:[Array.from({length:11},(_,i)=>{const a=-Math.PI/2+i*Math.PI/5,r=i%2?175:410;return[cos(a)*r,sin(a)*r+20]})],
 heart:[heart()],circle:[arc(0,0,360,-Math.PI/2,1.5*Math.PI)],bolt:[[[90,-410],[-230,60],[-10,60],[-90,410],[240,-70],[20,-70],[90,-410]]],question:[[...arc(0,-170,205,-Math.PI*.95,Math.PI*.42),[0,90],[0,190]],[[0,345],[0,352]]]};
// ---------- the scenes. Every one: kind(t,{words:say(n), on: the second of its event, by: how it comes in})
const KIND={},BY={split:[.42,['whoosh-big',-15]],circle:[.32,['whoosh-fast',-15]],zoom:[.24,['whoosh-fast',-15]],fall:[.36,['whoosh-big',-15]],whip:[.28,['whoosh-fast',-15]],cut:[0,['whoosh-hit',-17]]};
const make=(kind,t,o={})=>{const s={kind,t,by:scenes.length?'cut':null,words:[],bg:'v',on:null,...o};s.t0=t;s.t1=t;if(s.by&&!BY[s.by]){tell(`There is no way in called "${s.by}". There are: ${Object.keys(BY).join(' ')}`);s.by='cut'}
 const p=scenes.at(-1);if(p&&t<=p.t)tell(`The scene at ${t.toFixed(2)} s begins before the one in front of it`);if(p&&p.by&&t<p.t+BY[p.by][0])tell(`TOO SHORT: the scene at ${p.t.toFixed(2)} s has not come in yet when the next one begins`);
 s.words.forEach(([a,q])=>onWord(q,`"${a}"`));s.on??=(s.words.at(-1)?.[1])??t+.5;for(const f of s.photos||[])own(f);if(s.by){const[d,[n,g]]=BY[s.by];fx(n,t+d*.5,g)}scenes.push(s);return s};
const act=(kind,f,more)=>{KIND[kind]=f;globalThis[kind]=(t,o)=>{const s=make(kind,t,o);more?.(s)}};
// a knot, large; it opens on its word and the hands take the rope
act('knot',s=>{BG('d');const o=s.on*30,k=F-o,f0=s.t*30;if(k>=0){X.save();X.beginPath();X.arc(540,1190,2300*io(P(F,o,o+9))+1,0,TAU);X.clip();BG('v');X.restore()}
 cam(540,960,lp(2.5,1.06,out(P(F,f0-5,f0+13)))*kick(s.on,s.hands??-9)*(1+.0008*(F-f0)),lp(-9,0,out(P(F,f0-5,f0+13))),()=>{const op=ex(k,7);if(k<1.6){X.save();X.globalAlpha=1-cl(k/1.6);pic('knot',540,1210,1500*(1+op*.5)*(1+.05*sin(F*.9)*(1-op)),{r:-3});X.restore()}
  if(k>1){const am=230*Math.exp(-k/7.5),p=[];for(let x=-900;x<=1980;x+=20)p.push([x,1210+am*sin(x/210+k*.9)*sin(Math.PI*cl((x+900)/2880))]);rope(p,92,{cap:'butt'})}
  const h=back(F-(s.hands??1e6)*30,8);if(h>0){hand(-1,lp(-500,150,h),1220,620,12);hand(1,lp(1580,930,h),1220,620,-12)}});talk(s,540,620,430)},s=>{s.fast=[[s.t,s.t+.27]];fx('whoosh-hit',s.on,-16)});
// the rope draws a sign, line after line
act('draw',s=>{BG(s.bg);const S=SHAPES[s.shape]||SHAPES.crown,a=(s.from??s.t+.02)*30,n=max(10,min(26,s.on*30-a)),len=S.map(p=>dense(p,6).length),all=len.reduce((x,y)=>x+y);let got=0;cam(540,960,(1+.0011*(F-s.t*30))*kick(s.on),0,()=>{X.save();X.translate(540,1150);S.forEach((p,i)=>{const q=cl((io(P(F,a,a+n))*all-got)/len[i]);if(q>0)rope(cut(p,0,q).length>1?cut(p,0,q):[p[0],p[0].map(v=>v+1)],62);got+=len[i]});
  if((s.shape||'crown')==='crown')[[-392,-130],[0,-250],[392,-130]].forEach((p,i)=>{const r=back(F-a-n*.55-i*3,8);if(r>0)for(const[c,q]of[[WH,54],[D,24]]){X.fillStyle=c;X.beginPath();X.arc(p[0],p[1]-20,q*r,0,TAU);X.fill()}});X.restore()});ring(540,1150,s.on,WH);talk(s,540,520,400,{c:s.bg==='l'||s.bg==='w'?D:WH})},s=>{if(s.shape&&!SHAPES[s.shape])tell(`The rope cannot draw "${s.shape}". It can: ${Object.keys(SHAPES).join(' ')}`)});
// hands point from everywhere, the statue shrugs; on its word they are blown away
act('point',s=>{BG('w');const f=s.t*30,o=s.on*30,bl=out(P(F,o,o+8)),push=out(P(F,f+1,f+9)),inn=out(P(F,lp(f,o,.25),lp(f,o,.25)+7));cam(540,960,kick(s.on)*(1+.0011*(F-f)),0,()=>{[[215,800,10],[865,800,170],[330,300,62],[750,300,118],[120,1090,-12],[960,1090,192]].forEach(([x,y,a],i)=>{const q=lp(lp(1100,430,push),0,inn)+bl*1700,r=a*Math.PI/180,wob=sin(F*.55+i*2)*9*inn*(1-bl);X.save();X.translate(x-cos(r)*q+wob,y-sin(r)*q+wob);X.rotate(r+141*Math.PI/180+bl*(i&1?2:-2));X.drawImage(I.point,-46,-22,430,430*827/696);X.restore()});
  pic('shrug',540,1965+(1-back(F-f+2,9))*900,960,{ay:1});ring(540,1150,s.on,V,1600,110)});talk(s,540,640,330,{c:D,st:WH})});
// the engine pulls along the rope; the wagon with the word comes loose
act('train',s=>{BG('v');const f=s.t*30,o=s.on*30,f1=s.t1*30;cam(540,960,lp(1.22,1,out(P(F,f,f+18)))*kick(s.on),lp(4,-5,io(P(F,f+8,max(f+40,o)))),()=>{for(let i=0;i<16;i++){const x=((i*613-F*(38+(i*37%40)))%2600+2600)%2600-700;X.fillStyle=rgba(WH,.1+.05*(i%3));X.beginPath();X.roundRect(x,300+i*77+(i%3)*20,240+(i*71%260),7,4);X.fill()}
  const Y=1390,lx=735;X.fillStyle=D;for(let i=0;i<16;i++)X.fillRect(((i*170-F*46)%2720+2720)%2720-820,Y+18,96,34);rope([[-900,Y+12],[2000,Y+12]],40,{sh:0,cap:'butt'});
  for(let i=0;i<6;i++){const a=(F*.045+i/6)%1,x=lx+142-a*1000,y=Y-470-a*120+sin(i*9+F*.1)*30,r=(34+a*150)*cl((1-a)*3);X.fillStyle=WH;for(const[dx,dy,q]of[[0,0,1],[.7,.25,.75],[-.6,.3,.7],[.1,-.5,.8]]){X.beginPath();X.arc(x+dx*r,y+dy*r,r*q,0,TAU);X.fill()}}
  if(s.wagon){const off=s.drop===0?0:P(F,o+9,o+21);X.save();X.translate(lx-532-1500*off**1.7,Y-60);X.rotate(-off*.5);X.scale(.84,.84);X.fillStyle=N;X.fillRect(-230,20,460,24);for(const q of[-135,135]){X.fillStyle=N;X.beginPath();X.arc(q,48,46,0,TAU);X.fill();X.fillStyle=WH;X.save();X.translate(q,48);X.rotate(F*.6);X.fillRect(-32,-5,64,10);X.fillRect(-5,-32,10,64);X.restore()}X.fillStyle=WH;X.beginPath();X.roundRect(-225,-230,450,252,26);X.fill();hit(s.wagon,0,-55,190,s.on,{c:V,z:.5,mw:400});X.restore()}
  pic('loco',lx,Y+4+sin(F*1.3)*3,620,{ay:1})});talk(s,540,440,330)},s=>{if(s.wagon)onWord(s.on,`the wagon "${s.wagon}"`)});
// old pictures fly past the lens
act('tunnel',s=>{BG('n');const f=s.t*30,e=s.t1*30,d=(F-f)*.05+max(0,F-e+14)**2*.0026,it=[],names=s.photos?.length?s.photos:['crowd','man','tower','loco','watch'];for(let i=0;i<34;i++)it.push([((i*.31-d)%4.2+4.2)%4.2+.12,i]);it.sort((a,b)=>b[0]-a[0]);X.save();X.translate(540,960);X.rotate((F-f)*.0035);
 for(const[z,i]of it){const a=i*2.399,q=.62/z,al=cl((4.3-z)/1.3)*cl((z-.12)/.12);if(al<=0)continue;X.save();X.globalAlpha*=al;X.translate(cos(a)*620/z*.8,sin(a)*775/z);X.rotate(sin(i*5)*.22);X.scale(q,q);X.fillStyle=WH;X.fillRect(-300,-370,600,740);fill(names[i%names.length],-268,-338,536,560,i);X.fillStyle=rgba(N,cl((z-1)/3.4)*.75);X.fillRect(-300,-370,600,740);X.restore()}X.restore();talk(s,540,1050,400,{st:N,z:.8})});
// one screen, then a wall of them, then all of them one face
const soft=n=>I['~'+n]??=(()=>{const i=I[n],o=document.createElement('canvas'),x=o.getContext('2d');o.width=130;o.height=Math.round(130*i.height/i.width);x.imageSmoothingQuality='high';x.drawImage(i,0,0,o.width,o.height);return o})();
const TW=372,TH=TW*949/1130,TS=[.112,.15,.778,.71];
act('wall',s=>{BG('d');const ox=(W-TW*3)/2,oy=(H-TH*7)/2+60,o=s.on*30,b=s.back*30,m=s.many*30,tx=ox+TW*1.5,ty=oy+TH*3.5,u=1-io(P(F,b-5,b+5)),z=lp(1.02,lp(3.8,2.55,out(P(F,s.t*30-1,s.t*30+8))),u)*kick(s.back,s.many,s.on)*(1+.0012*max(0,F-b)),names=s.photos?.length?s.photos:['man','shrug','watch','push','crowd'];
 const big=()=>{const g=X.createLinearGradient(0,0,0,2184);g.addColorStop(0,blend(V,WH,.66));g.addColorStop(1,L_);X.fillStyle=g;X.fillRect(-200,-400,1600,3000);if(s.face&&I[s.face]&&!THINGS.includes(s.face))fill(s.face,ox,oy,TW*3,TH*7);else pic('man',560,2230,1900,{ay:1})};
 cam(lp(540,tx,u),lp(960,ty,u),z,lp(-4,0,out(P(F,s.t*30-1,b))),()=>{for(let j=0;j<7;j++)for(let i=0;i<3;i++){const x=ox+i*TW,y=oy+j*TH,n=j*3+i;X.drawImage(I.tv,x,y,TW,TH);const sx=x+TW*TS[0],sy=y+TH*TS[1],sw=TW*TS[2],sh=TH*TS[3];X.save();X.beginPath();X.roundRect(sx,sy,sw,sh,14);X.clip();X.fillStyle=blend(V,WH,.7);X.fillRect(sx,sy,sw,sh);
   if(F>=o)big();else if(F>=m){const k=F-m-(n*7%21)*.35;if(k>=0)fill(names[n%names.length],sx,sy,sw,sh,n,(1-ex(k,6))*120)}else if(n===10&&s.words[0])hit(s.words[0][0],sx+sw/2,sy+sh*.68,150,s.words[0][1],{c:D,z:.4,mw:sw*.86,end:s.words[1]?.[1]});
   X.fillStyle=rgba(D,.08);for(let q=0;q<sh;q+=9)X.fillRect(sx,sy+q,sw,3);const g=X.createLinearGradient(sx,sy,sx+sw*.7,sy+sh);g.addColorStop(0,'rgba(255,255,255,.28)');g.addColorStop(.45,'rgba(255,255,255,0)');X.fillStyle=g;X.fillRect(sx,sy,sw,sh);X.restore()}});
 talk({words:s.words.slice(1)},540,1640,380,{st:D})},s=>{const q=s.words;s.back??=q[1]?.[1]??s.t+.5;s.many??=q[2]?.[1]??s.back;if(q.length<2)s.words=[...q];if(s.on<=s.many)s.on=s.many+.35;s.fast=[[s.back-.17,s.back+.17]];fx('whoosh-big',s.back,-16)});
// a portrait in a portrait in a portrait; at the end he stands over his people, who bow on the word
act('nest',s=>{BG('v');const f=s.t*30,o=s.on*30,g=max(f+16,min(o-6,f+72)),lv=lp(3-cl(Math.round((g-f)/32),1,2),3,io(P(F,f-2,g))*.35+P(F,f-2,g)*.65),q=.34;X.save();X.translate(540,1190);const pi=1+.12*io(P(F,g,g+45))+(kick(s.on)-1);X.scale(pi,pi);
 for(let i=0;i<8;i++){const z=q**(i-3+lv);if(z>5||z<.004)continue;const e=i?io(P(F,g-3,g+9)):0;if(e>=1)continue;X.save();const S=q**(lv-3);X.translate(-374*S*e,298*S*e);X.scale(z*(1-e*.97),z*(1-e*.97));if(i){X.fillStyle=WH;X.fillRect(-620,-1130,1240,1930);X.beginPath();X.rect(-560,-1070,1120,1810);X.clip();const c=[[blend(V,WH,.5),blend(V,WH,.36)],[blend(V,WH,.16),V],[blend(V,WH,.62),blend(V,WH,.46)]][i%3],a=X.createLinearGradient(0,-1070,0,740);a.addColorStop(0,c[0]);a.addColorStop(1,c[1]);X.fillStyle=a;X.fillRect(-560,-1070,1120,1810)}const near=cl((z-1.15)/.5),put=(n,x,y,wd)=>{if(near<1)pic(n,x,y,wd,{ay:1,a:1-near**3});if(near>0){X.imageSmoothingQuality='high';pic(soft(n),x,y,wd,{ay:1,a:near*.6})}};if(i%2)put('watch',40,860,1330);else put('man',-20,760,1500);X.restore()}X.restore();
 if(F>=g-8){const up=1-out(P(F,g-8,g+8));for(let r=0;r<4;r++){const z=1+r*.42;for(let i=-6;i<7;i++){const x=540+i*150*z+(r&1?75*z:0),bow=out(P(F,o+(i+6)*.5+r,o+7+(i+6)*.5+r)),y=1390+r*140+up*800+bow*95*z+sin(F*.35+i*2+r)*4;if(x<-150||x>1230)continue;X.fillStyle=[blend(V,D,.5),blend(V,D,.75),D,N][r];X.save();X.translate(x,y);X.rotate(bow*.35*(i<0?1:-1));X.beginPath();X.ellipse(0,0,43*z,54*z,0,0,TAU);X.fill();X.restore();X.beginPath();X.roundRect(x-78*z,y+52*z,156*z,700,64*z);X.fill()}}}
 talk(s,540,430,330,{st:D})});
// the shadow of the statue grows until everything is in it
act('shadow',s=>{BG('l');const f=s.t*30,o=s.on*30,gy=900,g=io(P(F,lp(f,o,.35),max(o+4,f+20))),S=I.shade??=sil(I.watch,N);cam(540,960,kick(s.on)*(1+.0009*(F-f)),0,()=>{X.fillStyle=blend(V,WH,.13);X.fillRect(-300,gy,1700,1500);
  for(let r=0;r<5;r++){const z=.8+r*.27;X.fillStyle=blend(V,WH,[1,.86,.72,.6,.5][r]);for(let i=-7;i<8;i++){const x=540+i*128*z+(r&1?64*z:0),y=1170+r*165+(1-out(P(F,f+r,f+10+r)))*300+out(P(F,lp(f,o,.6)+r*4,lp(f,o,.6)+12+r*4))*34*z;if(x<-120||x>1200)continue;X.beginPath();X.ellipse(x,y,38*z,47*z,0,0,TAU);X.fill();X.beginPath();X.roundRect(x-68*z,y+46*z,136*z,500,56*z);X.fill()}}
  X.save();X.globalAlpha=.93;X.translate(540,gy);X.transform(1+g*1.3,0,lp(.9,0,g),-lp(.12,3.4,g),0,0);X.drawImage(S,-230,-460*1307/1102,460,460*1307/1102);X.restore();pic('watch',540,gy+4,480,{ay:1})});
 const dk=P(F,o+3,o+17);if(dk>0){X.fillStyle=N;X.beginPath();const r=2200*dk**2;X.ellipse(540,2050,r*.9,r,0,0,TAU);X.fill()}talk(s,540,1480,420,{st:N,z:.7})},s=>fx('reverse-swell',s.on,-18));
// leaning towers on a sloping rope; the statue pushes and they stand up
act('towers',s=>{BG('v');const f=s.t*30,o=s.on*30,cr=lp(-13,0,io(P(F,o-14,o+10)));cam(540,960,lp(1.35,1.13,out(P(F,f,f+18)))*kick(s.on+.3),cr,()=>{X.fillStyle=D;X.fillRect(-900,1460,2900,1400);rope([[-900,1460],[2000,1460]],44,{sh:0,cap:'butt'});
  [17,-14,21,-19,15].forEach((a,i)=>{const t=P(F,o+i*2.2,o+8+i*2.2);X.save();X.translate(120+i*235,1455);X.rotate((a*(1-back(t*9,9))+sin(F*.2+i)*1.5*(1-t))*Math.PI/180);pic('tower',0,0,i%2?330:390,{ay:1});X.restore()});pic('push',lp(-700,-20,out(P(F,max(f,o-22),max(f+8,o-6))))+out(P(F,o,o+14))*60,1920,820,{ay:1})});talk(s,540,470,380)});
// a hand from the side gives the order; echo: a word that is heaped up
act('order',s=>{BG('l');const f=s.t*30,h=out(P(F,f+3,f+11)),e=s.echo?s.on*30:1e9,dn=io(P(F,e-8,e));cam(540,960,kick(s.t+.27)*(1+.0012*(F-f)),0,()=>{[-13,17,-9,14].forEach((r,i)=>{const t=s.on+i*.055;if(!s.echo||F<t*30)return;X.save();X.translate([540,470,430,400][i],880+i*262);X.rotate(r*Math.PI/180);hit(s.echo,0,70,[220,190,190,190][i],t,{c:[D,WH,V,WH][i],z:.2,mw:[720,620,600,540][i]});X.restore()});
  pic('point',lp(1700,lp(700,1120,dn),h),lp(2400,lp(1330,1830,dn),h),1000,{r:-4})});talk(s,540,500,420,{c:D})});
// a giant word; the rope crosses it out
act('no',s=>{BG('n');const f=s.t*30,q=s.last?0:P(F,s.t1*30-10,s.t1*30)**2,c=s.on*30;cam(540,960,kick(s.t)*(1+.0014*(F-f))*(1+.5*q),0,()=>{hit(s.big,540,1010,s.big.length>3?560:940,s.bigAt,{z:.6});const go=(p,a)=>{const t=out(P(F,a,a+6)),z=1-q*.93;if(t>0)rope(cut(p,0,t).map(v=>[540+(v[0]-540)*z,790+(v[1]-790)*z]),64)};go([[-80,250],[1160,1330]],c);go([[1160,250],[-80,1330]],c+5)});talk(s,540,1650,300,{st:N})},s=>{s.big??='لا';s.bigAt??=s.t;fx('whoosh-fast',s.on+.1,-17)});
// tied again: the hands pull it tight on the word
act('tie',s=>{BG('v');const f=s.t*30,j=back(F-f,9),ti=out(P(F,s.on*30,s.on*30+7));if(s.echo)pattern(s.echo,.1,-24);cam(540,960,kick(s.t,s.on)*(1+.0009*(F-f)),0,()=>{X.save();X.translate(540,1230);X.scale(lp(.3,1,j)*(1+.06*ti),lp(.3,1,j)*(1-.1*ti));pic('knot',0,0,1500);X.restore();const h=back(F-f-6,9);if(h>0){hand(-1,lp(-500,130,h)-ti*36,1270,600,12);hand(1,lp(1580,950,h)+ti*36,1270,600,-12)}rays(540,1230,s.on,WH)});talk(s,540,660,430)});
// the rope closes round the logo
act('logo',s=>{BG('d');if(s.echo)pattern(s.echo,.05,-24);const f=s.t*30,i=I.logo,al=s.ground===''||s.ground==null&&!i,a=i?i.width/i.height:1,q=out(P(F,f,f+12)),z=lp(.8,1,q)*(1+.0004*(F-f)),bw=(a>=1?500:500*a)*z,bh=(a>=1?500/a:500)*z,Y=830;
 X.save();X.globalAlpha*=cl((F-f+1)/4);if(al){X.fillStyle=V;X.beginPath();X.roundRect(540-270*z,Y-270*z,540*z,540*z,108*z);X.fill();if(i)X.drawImage(i,540-bw*.38,Y-bh*.38,bw*.76,bh*.76)}else{X.beginPath();X.roundRect(540-bw/2,Y-bh/2,bw,bh,min(bw,bh)*.2);X.clip();X.drawImage(i,540-bw/2,Y-bh/2,bw,bh)}X.restore();
 rope(cut(arc(540,Y,430,-Math.PI/2,1.5*Math.PI,120),0,io(P(F,f-2,f+20))),58);if(F>f+20)pic('knot',540,Y+432,430*back(F-f-20,9));if(s.line)hit(s.line,540,1560,112,s.t+.4,{z:.12,mw:860})},s=>{I.logo=0;load('logo','img/logo.png')});
// ---------- the picture at a second
const paint=s=>{X.save();KIND[s.kind](s);X.restore()};
function scene(t){F=t*30;let i=0;scenes.forEach((s,k)=>{if(s.t<=t+1e-6)i=k});const s=scenes[i],p=scenes[i-1];X.setTransform(DPR,0,0,DPR,0,0);X.globalAlpha=1;if(!s){BG('n');return}const d=s.by?BY[s.by][0]:0,q=d?(t-s.t)/d:1;if(!p||q>=1){paint(s);return}
 const clip=(x,y,wd,h)=>{X.beginPath();X.rect(x,y,wd,h);X.clip()};
 if(s.by==='split'){paint(s);for(const k of[-1,1]){X.save();X.translate(0,k*io(q)*1000);clip(0,k<0?0:960,W,960);paint(p);X.restore()}}
 else if(s.by==='circle'){paint(p);X.save();X.beginPath();X.arc(...(s.from2||[540,960]),2300*io(q)+1,0,TAU);X.clip();paint(s);X.restore()}
 else if(s.by==='zoom'){if(q<.55){const z=Math.exp(1.5*(q/.55)**2.2);X.save();X.translate(540,960);X.scale(z,z);X.translate(-540,-960);paint(p);X.restore()}else{const z=lp(1.5,1,out((q-.55)/.45));X.save();X.translate(540,960);X.scale(z,z);X.translate(-540,-960);paint(s);X.restore()}}
 else if(s.by==='fall'){paint(s);X.save();X.translate(0,H);X.rotate(1.75*q**2.1);X.translate(0,-H);X.beginPath();X.rect(0,0,W,H);X.clip();paint(p);X.restore()}
 else if(s.by==='whip'){const e=io(q)*W;for(const[a,x]of[[p,-e],[s,W-e]]){X.save();X.translate(x,0);clip(0,0,W+1,H);paint(a);X.restore()}}}
const T4=document.createElement('canvas');T4.width=cv.width;T4.height=cv.height;
// quick moves are drawn eight times and laid over each other: a clean blur, no ghosts across a cut
window.seek=async t=>{const fast=scenes.some(s=>s.by&&BY[s.by][0]&&t>=s.t&&t<s.t+BY[s.by][0]||(s.fast||[]).some(([a,b])=>t>=a&&t<b)),end=min(...scenes.map(s=>s.t).filter(q=>q>t+1e-6),...scenes.filter(s=>s.by==='zoom').map(s=>s.t+.55*BY.zoom[0]).filter(q=>q>t+1e-6),1e9)-1e-3;scene(t);if(!fast)return;const c=T4.getContext('2d');c.globalAlpha=1;c.drawImage(cv,0,0);for(let k=1;k<8;k++){scene(min(end,t+k*.001));c.globalAlpha=1/(k+1);c.drawImage(cv,0,0)}X.setTransform(1,0,0,1,0,0);X.globalAlpha=1;X.drawImage(T4,0,0)};
window.cv=cv;window.grab=async(t,q)=>{await seek(t);return cv.toDataURL('image/jpeg',q)};
function start(END){window.END=END;scenes.forEach((s,i)=>s.t1=scenes[i+1]?.t??END);if(scenes.length)scenes.at(-1).last=1;window.ready=(async()=>{await Promise.all([700,800].map(x=>document.fonts.load(`${x} 50px Alexandria`,'اب ab 1')));await Promise.all(jobs);await seek(0)})()}
