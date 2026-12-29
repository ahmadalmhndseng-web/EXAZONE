// Reel engine. Photo cut-outs, words and paper are lit layers in one WebGL2 scene.
// Nothing plays in real time: window.grab(t) draws the exact picture for second t, so every render is identical.
// The reel file (reel.js) calls scene(), img(), text(), put() ... and then start(). See reference.md for every option.
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k;
const out=x=>1-Math.pow(1-cl(x),4),io=x=>{x=cl(x);return x<.5?8*x**4:1-Math.pow(-2*x+2,4)/2},sm=x=>{x=cl(x);return x*x*(3-2*x)};
const {W,H}=window.SIZE||{W:1080,H:1920},CX=W/2,CY=H/2,TALL=H>W,DPR=+(new URLSearchParams(location.search).get('dpr')||1);
const cv=document.getElementById('gl');cv.width=W*DPR;cv.height=H*DPR;
const gl=cv.getContext('webgl2',{alpha:false,preserveDrawingBuffer:true,antialias:false});
const prog=(vs,fs)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const x=gl.createShader(t);gl.shaderSource(x,'#version 300 es\nprecision highp float;\n'+s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(x);gl.attachShader(p,x)}gl.bindAttribLocation(p,0,'p');gl.linkProgram(p);const u={};return{p,u:n=>u[n]??=gl.getUniformLocation(p,n)}};
const Q=prog(`in vec2 p;uniform vec2 c,sz;uniform float rot,pad,bake;uniform vec2 tilt;out vec2 uv;void main(){vec2 q=(p-.5)*(1.+2.*pad);uv=q+.5;if(bake>.5){gl_Position=vec4(p*2.-1.,0,1);return;}q*=sz;float s=sin(rot),k=cos(rot);q=vec2(q.x*k-q.y*s,q.x*s+q.y*k);float zz=q.x*sin(tilt.x)+q.y*sin(tilt.y);q=vec2(q.x*cos(tilt.x),q.y*cos(tilt.y));float w=1.+zz/1700.;q=q/w+c;gl_Position=vec4((q.x/${CX}.-1.)*w,(1.-q.y/${CY}.)*w,0,w);}`,
`in vec2 uv;out vec4 o;uniform sampler2D T,D,F,U,B;uniform float pad;uniform vec2 sz,ts;uniform float turn,la,lit,al,mode,blur,shd,gloss,k,hasD,ca,cb,fade;uniform vec3 tint;uniform vec4 glow;uniform float rad;float rr(){if(rad<=0.)return 1.;vec2 p=abs(uv-.5)*abs(sz)-(abs(sz)*.5-rad);return 1.-smoothstep(-.8,.8,length(max(p,0.))-rad);}
float dz(vec2 u){return texture(D,u).r;}
vec4 pick(vec2 u,float b){float l=max(log2(ts.x/(sz.x*k)),0.);if(b<.6)return textureLod(T,u,l);
 float r=b/sz.x;vec4 s=vec4(0);float L=max(log2(max(b*.55,1.)*ts.x/sz.x),l),n=0.;vec2 A=vec2(1.,sz.x/sz.y);
 for(int i=0;i<13;i++){float a=float(i)*2.39996,q=sqrt(float(i)/12.5);float w=1.-.55*q*q;vec2 v=u+vec2(cos(a),sin(a))*q*r*A;vec2 e=smoothstep(vec2(-.0),vec2(.004),v)*smoothstep(vec2(.0),vec2(.004),1.-v);s+=textureLod(T,v,L)*e.x*e.y*w;n+=w;}return s/n;}
void main(){float fd=fade>0.?1.-smoothstep(fade-170.,fade+40.,${H}.-gl_FragCoord.y/k):1.;
 if(mode>.5){float a;if(mode>2.5)a=textureLod(B,(uv-.5)/(1.+2.*pad)+.5,0.).a;else if(mode>1.5){vec2 g=vec2(blur)/sz,m=smoothstep(-g,g,uv)*smoothstep(-g,g,1.-uv);a=m.x*m.y;}else a=pick(uv,blur).a;o=vec4(vec3(.16,.07,.05)*0.,a*shd*al*fd);o.rgb=vec3(.13,.05,.035)*o.a;return;}
 if(hasD>.5&&ca<=0.&&blur<.6&&textureLod(T,uv,6.).a<=0.){o=vec4(0);return;}
 vec2 q=uv;if(hasD>.5&&turn!=0.)for(int i=0;i<6;i++){float d=dz(q)-.4;q=mix(q,vec2(uv.x-turn*d*.034,uv.y-turn*.004*(q.x-.5)),.75);}
 if(q.x<0.||q.x>1.||q.y<0.||q.y>1.){o=vec4(0);return;}
 vec4 b=pick(q,blur);if(b.a<=0.&&ca<=0.){o=vec4(0);return;}vec3 c=b.rgb;float df=.7;
 if(hasD>.5){vec2 e=vec2(5./900.);vec3 n=normalize(vec3((dz(q-vec2(e.x,0))-dz(q+vec2(e.x,0)))*7.,(dz(q-vec2(0,e.y))-dz(q+vec2(0,e.y)))*7.,1.));
  vec3 L=normalize(vec3(cos(la)*1.2,-.8,.75));df=max(dot(n,L),0.);c*=(.52+.66*df)*lit;c+=b.a*pow(max(dot(n,normalize(L+vec3(0,0,1))),0.),mix(22.,46.,gloss))*mix(.12,.62,gloss)*lit;}
 else c*=lit;
 if(ca>0.){vec2 u=textureLod(U,q,1.).rg;float v=smoothstep(ca,ca-.05,u.r)*smoothstep(cb-.05,cb,u.r);vec4 f=textureLod(F,q,1.);float fa=f.a*v;c*=1.-.5*u.g*v;c=c*(1.-fa)+f.rgb*(.80+.34*df)*v;b.a=b.a+fa-b.a*fa;}
 c*=tint;c=mix(c,glow.rgb*b.a,glow.a);o=vec4(c,b.a)*al*fd*rr();}`);
const P=prog(`in vec2 p;out vec2 uv;void main(){uv=p;gl_Position=vec4(p*2.-1.,0,1);}`,
`in vec2 uv;out vec4 o;uniform sampler2D T,G;uniform float mode,vg;uniform vec3 g0,g1;uniform vec2 lp,go;
void main(){vec2 px=vec2(uv.x*${W}.,(1.-uv.y)*${H}.);if(mode<.5){float r=length((px-lp)/vec2(${TALL?'1050.,1300.':'1500.,1150.'}));o=vec4(mix(g0,g1,smoothstep(0.,1.15,r)),1);return;}
 vec3 c=texture(T,uv).rgb;float n=texture(G,(px+go)/512.).r-.5;c+=n*.055*(1.-.5*c);float v=smoothstep(.55,1.25,length((px-vec2(${CX}.,${CY-40}.))/vec2(${TALL?'1000.,1300.':'1500.,1000.'})));c*=1.-vg*v;o=vec4(c,1);}`);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
function mk(src,wrap){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);for(const w of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,w,wrap?gl.REPEAT:gl.CLAMP_TO_EDGE);return{t,w:src.width,h:src.height}}
function upd(T,src){gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,T.t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);gl.generateMipmap(gl.TEXTURE_2D)}
const TX={},jobs=[];
const need=(n,wrap)=>{if(!TX[n]){TX[n]={};jobs.push((async()=>{const r=await fetch(n);if(!r.ok)throw n;Object.assign(TX[n],mk(await createImageBitmap(await r.blob(),{premultiplyAlpha:'premultiply',colorSpaceConversion:'none'}),wrap))})())}return TX[n]};
const items=[],scenes=[],late=[];
// scene(t0,t1,{g0,g1,lp,cam:[[t,x,y,zoom,rot],...]})  ground colours + camera keys
const scene=(t0,t1,o)=>{const s={t0,t1,...o};scenes.push(s);return s};let cur=null;const use=s=>cur=s;
// img(name,{x,y,w,t,...}) z<0 is further away, z>0 nearer; pop=start scale; fn(t,o) can change anything per frame
const img=(n,o)=>{const d=n+'_d.png';const it={s:cur,tx:need(`img/${n}.png`),dt:o.flat?null:need('img/'+(o.depth||d)),z:0,rot:0,t:-9,x1:cur.t1,d:.7,pop:.72,turn:1,sh:.42,sx:-26,sy:34,sb:44,gloss:0,al:1,blur:0,fl:0,ph:items.length*1.7,drift:7,ord:0,...o};items.push(it);return it};
// Every class has a Latin and an Arabic face. Arabic letters are joined, so they get no letter spacing and no false slant, and more room above and below.
const AR=/[\u0600-\u06ff]/,FONT={h:['900','"Inter Display"',-.045],b:['600','"Inter Display"',-.025],i:['italic 400','IS',-.03],r:['italic 400','IS',-.03]},
 FONT_AR={h:['900','Tajawal,"Inter Display"',0],b:['600','Tajawal,"Inter Display"',0],i:['700','"Aref Ruqaa","Inter Display"',0],r:['400','Rakkas,"Inter Display"',0]};
const face=(cls,s)=>(AR.test(s)?FONT_AR:FONT)[cls],room=s=>AR.test(s)?[1.32,2.1]:[1.08,1.5];   // room: where the base line stands, and how high the picture of a word is
const meas=document.createElement('canvas').getContext('2d');
// joined letters of a slanted Arabic face climb: a word whose ink goes higher or lower than the room gets more
const ink=(w,f,fs)=>{const[b,h]=room(w);if(!AR.test(w))return[b,h];meas.font=f;meas.letterSpacing='0px';const m=meas.measureText(w),B=Math.max(b,m.actualBoundingBoxAscent/fs+.12);return[B,Math.max(h+B-b,B+m.actualBoundingBoxDescent/fs+.12)]};
// text([[word,time,{cls,fs,col}],...],{x,y,fs,cls,col,max}) one line of words, centred on x, each word lands on its voice time.
// A line with Arabic runs from the right. max: the line is made smaller until it is no wider than this
const text=(ws,o)=>{const s=cur;late.push(()=>{const g=o.gap??.24,rtl=ws.some(q=>AR.test(q[0]));const lay=f=>{let x=0;const L=ws.map(([w,t,c])=>{const q={cls:o.cls||'b',fs:o.fs,col:o.col||'#1d1b1a',dy:0,...c};q.fs*=f;const[wt,fam,ls]=face(q.cls,w);meas.font=`${wt} ${q.fs}px ${fam}`;meas.letterSpacing=ls*q.fs+'px';const ww=meas.measureText(w).width-ls*q.fs;const r={w,t,q,x,ww,f:meas.font,ls:ls*q.fs};x+=ww+g*o.fs*f;return r});return[L,x-g*o.fs*f]};
 let[L,tot]=lay(1);if(o.max&&tot>o.max)[L,tot]=lay(o.max/tot);if(rtl)for(const r of L)r.x=tot-r.x-r.ww;

 for(const r of L){const[BL,HT]=ink(r.w,r.f,r.q.fs),pd=r.q.fs*.28,S=Math.max(1.5,DPR*1.25),c=document.createElement('canvas');c.width=Math.ceil((r.ww+2*pd)*S);c.height=Math.ceil(r.q.fs*HT*S);const k=c.getContext('2d');k.scale(S,S);k.font=r.f;k.letterSpacing=r.ls+'px';k.fillStyle=r.q.col;k.textBaseline='alphabetic';if(AR.test(r.w)){k.direction='rtl';k.textAlign='left'}k.fillText(r.w,pd,r.q.fs*BL);const bl=o.y+r.q.dy;
  items.push({s,tx:mk(c),dt:null,z:o.z??-1,rot:0,x:(o.al=='l'?o.x:o.al=='r'?o.x-tot:o.x-tot/2)+r.x+r.ww/2,y:bl-r.q.fs*BL+r.q.fs*HT/2,w:r.ww+2*pd,t:r.t,x1:o.x1??s.t1,d:o.d||.5,pop:o.pop??.86,turn:0,sh:o.sh||0,sx:-10,sy:14,sb:22,gloss:0,al:1,blur:0,fl:0,ph:0,drift:0,ord:o.ord??50,flat:1,tb:12})}})};
// film grain, made here so nothing has to be downloaded
const grainTile=()=>{const c=document.createElement('canvas');c.width=c.height=512;const k=c.getContext('2d'),d=k.createImageData(512,512);let s=11;for(let i=0;i<d.data.length;i+=4){s=(s*16807)%2147483647;let a=s/2147483647;s=(s*16807)%2147483647;const v=128+(a+s/2147483647-1)*105;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}k.putImageData(d,0,0);return c};
let grain,fbo,ft,sb0,sbt;
// still backgrounds are kept between frames instead of being drawn again
const keep=()=>{const t=gl.createTexture();gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,cv.width,cv.height);const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return{f,key:''}};
const blit=(a,b)=>{gl.bindFramebuffer(gl.READ_FRAMEBUFFER,a);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,b);gl.blitFramebuffer(0,0,cv.width,cv.height,0,0,cv.width,cv.height,gl.COLOR_BUFFER_BIT,gl.NEAREST);gl.bindFramebuffer(gl.FRAMEBUFFER,fbo)};let K0,K1;
function start(END){window.END=END;window.ready=(async()=>{await Promise.all(['900 50px "Inter Display"','600 50px "Inter Display"','50px IS','italic 50px IS','600 50px Tajawal','900 50px Tajawal','700 50px "Aref Ruqaa"','50px Rakkas'].map(f=>document.fonts.load(f)));grain=mk(grainTile(),1);await Promise.all(jobs);late.forEach(f=>f());
 items.forEach((e,i)=>e.i=i);items.sort((a,b)=>a.ord-b.ord||a.i-b.i);
 sbt=gl.createTexture();gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,sbt);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,512,512);for(const p of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.LINEAR);for(const p of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);sb0=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,sb0);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,sbt,0);
 K0=keep();K1=keep();
 ft=gl.createTexture();gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,ft);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,cv.width,cv.height);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);fbo=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,ft,0)})()}
const keys=(K,t)=>{if(t<=K[0][0])return K[0].slice(1);for(let i=1;i<K.length;i++)if(t<K[i][0]){const k=io((t-K[i-1][0])/(K[i][0]-K[i-1][0]));return K[i].slice(1).map((v,j)=>mix(K[i-1][j+1],v,k))}return K[K.length-1].slice(1)};
const hex=c=>[1,3,5].map(i=>parseInt(c.substr(i,2),16)/255);
const bind=(u,t)=>{gl.activeTexture(gl.TEXTURE0+u);gl.bindTexture(gl.TEXTURE_2D,t)};
window.seek=t=>{let S=scenes[0],prev=null;for(const s of scenes)if(t>=s.t0){prev=S;S=s}
 gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,cv.width,cv.height);gl.disable(gl.BLEND);gl.useProgram(P.p);bind(0,grain.t);gl.uniform1i(P.u('T'),0);gl.uniform1i(P.u('G'),1);bind(1,grain.t);
 const bk=prev&&prev!==S?sm((t-S.t0)/.34):1,a=prev||S;const gm=k=>hex(a[k]).map((v,i)=>mix(v,hex(S[k])[i],bk));gl.uniform1f(P.u('mode'),0);gl.uniform3f(P.u('g0'),...gm('g0'));gl.uniform3f(P.u('g1'),...gm('g1'));gl.uniform2f(P.u('lp'),...(S.lp||[CX,CY-60]));const gk=bk===1?'g'+S.t0:'';if(gk&&K0.key===gk)blit(K0.f,fbo);else{gl.drawArrays(gl.TRIANGLE_STRIP,0,4);if(gk){blit(fbo,K0.f);K0.key=gk}}
 gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.useProgram(Q.p);gl.uniform1f(Q.u('k'),DPR);['T','D','F','U','B'].forEach((n,i)=>gl.uniform1i(Q.u(n),i));gl.uniform1f(Q.u('bake'),0);
 for(const e of items){if(t<e.t||t>e.x1+.2)continue;const o={...e};if(o.mh)o.w=Math.min(o.w,o.mh*o.tx.w/o.tx.h);if(e.fn)e.fn(t,o);
  const k=out((t-o.t)/o.d),q=sm((t-o.x1)/.18);const alpha=o.al*sm((t-o.t)/Math.min(.22,o.d*.5))*(1-q);if(alpha<=.002)continue;
  const[cx,cy,cz,cr]=keys(o.s.cam,t),pz=1+o.z,z=Math.pow(cz,pz),r=(cr||0)*pz,T=t+o.ph;
  let x=(o.x+Math.sin(T*.9)*o.drift-CX-cx*pz)*z,y=(o.y+Math.cos(T*.75)*o.drift-CY-cy*pz)*z;const c=Math.cos(r),s=Math.sin(r);[x,y]=[x*c-y*s+CX,x*s+y*c+CY];
  const sc=z*mix(o.pop,1,k)*(1+.05*q),w=o.w*sc*(o.squash??1),h=o.w*(o.ha||o.tx.h/o.tx.w)*sc;const rot=(o.rot+(o.r0||0)*(1-k)+Math.sin(T*.6)*(o.sway??.012)*(o.drift?1:0))+r;
  const bl=o.blur+(1-k)*(o.tb||8)+q*6;
  if(x+w/2<-300||x-w/2>W+300||y+h/2<-300||y-h/2>H+300)continue;
  const dk=e.ord===-5&&gk?gk+[x,y,w,h,rot,alpha,bl]:'';if(dk&&K1.key===dk){blit(K1.f,fbo);continue}
  bind(0,o.tx.t);if(o.dt)bind(1,o.dt.t);if(o.cloth){bind(2,o.cloth[0].t);bind(3,o.cloth[1].t)}
  gl.uniform2f(Q.u('sz'),Math.abs(w),h);gl.uniform2f(Q.u('ts'),o.tx.w,o.tx.h);gl.uniform1f(Q.u('rot'),rot);gl.uniform1f(Q.u('al'),alpha);gl.uniform1f(Q.u('hasD'),o.dt?1:0);gl.uniform1f(Q.u('fade'),o.fade||0);gl.uniform2f(Q.u('tilt'),o.ry||0,o.rx||0);gl.uniform1f(Q.u('rad'),(o.rad||0)*sc);
  // flip by giving the vertex shader a negative width
  const dr=(X,Y,ww,pad)=>{gl.uniform2f(Q.u('c'),X,Y);gl.uniform1f(Q.u('pad'),pad);gl.uniform2f(Q.u('sz'),o.fl?-ww:ww,h);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)};
  if(o.sh>0){gl.uniform1f(Q.u('mode'),o.box?2:1);const m=o.sb*sc;gl.uniform1f(Q.u('blur'),m);gl.uniform1f(Q.u('shd'),o.sh);const pd=Math.min(.35,m/Math.min(Math.abs(w),h));
   // a photo's soft shadow is blurred once at 512 px, then stretched: same look, far fewer pixels to work out
   if(!o.box){bind(4,null);gl.bindFramebuffer(gl.FRAMEBUFFER,sb0);gl.viewport(0,0,512,512);gl.disable(gl.BLEND);gl.uniform1f(Q.u('bake'),1);gl.uniform1f(Q.u('shd'),1);gl.uniform1f(Q.u('al'),1);gl.uniform1f(Q.u('fade'),0);dr(0,0,w,pd);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,cv.width,cv.height);gl.enable(gl.BLEND);gl.uniform1f(Q.u('bake'),0);gl.uniform1f(Q.u('shd'),o.sh);gl.uniform1f(Q.u('al'),alpha);gl.uniform1f(Q.u('fade'),o.fade||0);gl.uniform1f(Q.u('mode'),3);bind(4,sbt)}
   dr(x+o.sx*sc,y+o.sy*sc,w,pd)}
  gl.uniform1f(Q.u('mode'),0);gl.uniform1f(Q.u('blur'),bl);gl.uniform1f(Q.u('turn'),o.dt?o.turn*Math.sin(T*.8)*1.15*(o.fl?-1:1):0);gl.uniform1f(Q.u('la'),(o.la??(.6-.8*Math.sin(t*.7)))*1);gl.uniform1f(Q.u('lit'),o.lit??1);gl.uniform1f(Q.u('gloss'),o.gloss);gl.uniform3f(Q.u('tint'),...(o.tint||[1,1,1]));gl.uniform4f(Q.u('glow'),...(o.glow||[0,0,0,0]));gl.uniform1f(Q.u('ca'),o.ca||0);gl.uniform1f(Q.u('cb'),o.cb??0);dr(x,y,w,bl>1?.06:0);if(dk){blit(fbo,K1.f);K1.key=dk}}
 gl.disable(gl.BLEND);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,cv.width,cv.height);gl.useProgram(P.p);bind(0,ft);bind(1,grain.t);gl.uniform1i(P.u('T'),0);gl.uniform1i(P.u('G'),1);gl.uniform1f(P.u('mode'),1);gl.uniform1f(P.u('vg'),.30);const f=Math.floor(t*24);gl.uniform2f(P.u('go'),(f*137)%512,(f*269)%512);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.finish()};
window.grab=async(t,q)=>{seek(t);return cv.toDataURL('image/jpeg',q)};
