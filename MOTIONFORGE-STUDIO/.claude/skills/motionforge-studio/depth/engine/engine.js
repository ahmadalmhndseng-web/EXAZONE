// The engine of style 31. Pictures, words and painted things are flat layers standing at different depths of a real 3D space; one camera flies through it.
// What is nearer moves faster and is out of focus, everything that moves is smeared as a film camera does it, and a whole scene can be a photo in the next one.
// Nothing plays in real time: window.grab(t) draws the exact picture of second t. The film (reel.js) calls scene(), img(), put(), words() ... and then start(). See reference.md.
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k,TAU=Math.PI*2;
const sm=x=>{x=cl(x);return x*x*(3-2*x)},out=x=>1-Math.pow(1-cl(x),4),io=x=>{x=cl(x);return x<.5?8*x**4:1-Math.pow(-2*x+2,4)/2},lin=(t,a,b)=>cl((t-a)/(b-a)),lerp=(t,a,b)=>io(lin(t,a,b));
const {W,H}=window.SIZE||{W:1080,H:1920},CX=W/2,CY=H/2,F=1500,DPR=+(new URLSearchParams(location.search).get('dpr')||1);
const cv=document.getElementById('gl');cv.width=W*DPR;cv.height=H*DPR;
const gl=cv.getContext('webgl2',{alpha:false,preserveDrawingBuffer:true,antialias:false});
const prog=(vs,fs)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const x=gl.createShader(t);gl.shaderSource(x,'#version 300 es\nprecision highp float;\n'+s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(x);gl.attachShader(p,x)}gl.bindAttribLocation(p,0,'p');gl.linkProgram(p);const u={};return{p,u:n=>u[n]??=gl.getUniformLocation(p,n)}};
// ---------- one layer. For every pixel the place on the layer is worked out at the opening and the closing of the shutter, and looked up between the two (movement) and around them (lens)
const LAY=prog(`in vec2 p;uniform vec4 box;out vec2 px;void main(){px=mix(box.xy,box.zw,p);gl_Position=vec4(px.x/${CX}.-1.,1.-px.y/${CY}.,0,1);}`,
`in vec2 px;out vec4 o;uniform sampler2D T,M;uniform mat3 A,B;uniform vec2 scr;uniform float coc,lod,n,al,sat,gain,hasM,shade,wob,add,haze;uniform vec3 tint,hazeC;uniform vec4 wipe;
float hash(vec2 q){return fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec3 a=A*vec3(px,1.),b=B*vec3(px,1.);if(a.z<=0.||b.z<=0.){o=vec4(0);return;}vec2 u0=a.xy/a.z,u1=b.xy/b.z;float j=hash(floor(gl_FragCoord.xy))-.5;vec4 s=vec4(0);vec2 r=coc/scr;int N=int(n);
 for(int i=0;i<N;i++){float f=N==1?.5:(float(i)+.5+j)/n,g=float(i)*2.39996+j*6.28;vec2 u=mix(u0,u1,N==1?.5:fract(float(i)*.61803+j+.5)),d=vec2(cos(g),sin(g))*sqrt(f)*r;u+=d;
  if(wob>0.)u+=wob*vec2(sin(u.y*23.+wob*90.),.35*sin(u.x*17.))*.5;
  vec2 e=clamp(min(u,1.-u)*scr+.5,0.,1.);float m=e.x*e.y;if(m<=0.)continue;if(hasM>.5)m*=textureLod(M,hasM>1.5?vec2(u.x,1.-u.y):u,max(0.,lod-1.)).a;
  if(wipe.w>0.){float x=wipe.z>0.?u.x:1.-u.x;m*=1.-smoothstep(wipe.x-wipe.y,wipe.x,x);}
  s+=textureLod(T,u,lod)*m;}
 s/=n;if(shade>0.){o=vec4(0,0,0,s.a*shade*al);return;}
 vec3 c=s.rgb;c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,sat)*tint*gain;c=mix(c,hazeC*s.a,haze);o=vec4(c,s.a*(1.-add))*al;}`);
// ---------- the look of a scene: colour, jolt, bloom, dust. Then two scenes are put together, seen through one lens
const POST=prog(`in vec2 p;out vec2 uv;void main(){uv=p;gl_Position=vec4(p*2.-1.,0,1);}`,
`in vec2 uv;out vec4 o;uniform sampler2D T,G,N;uniform float mode,sat,gain,con,bloom,warp,inv,duoA,dust,tm,vg,kind,k,grain,dots,bend,glowK;uniform vec3 duo0,duo1,glow,dcol;uniform vec2 c,cam,go;
float h1(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453);}float vn(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
vec3 at(sampler2D S,vec2 q,float l){return textureLod(S,vec2(q.x/${W}.,1.-q.y/${H}.),l).rgb;}
void main(){vec2 px=vec2(uv.x*${W}.,(1.-uv.y)*${H}.);
 if(mode<.5){if(warp>0.){float y=px.y/${H}.;px+=warp*vec2(70.*sin(y*19.+tm*41.)+36.*sin(y*47.-tm*23.),60.*sin(px.x/${W}.*13.+tm*31.));}
  vec3 q=at(T,px,warp>0.?warp*2.2:0.);vec3 b=max(at(T,px,4.)-.62,0.)*.55+max(at(T,px,6.)-.55,0.)*.6;q+=b*bloom;
  if(dust>0.)for(int l=0;l<3;l++){float f=float(l),S=230.+170.*f;vec2 g=(px+cam*(.5+.45*f)+vec2(40.*sin(tm*.5+f*2.),tm*(22.+26.*f)))/S+f*7.3,i=floor(g),w=fract(g);float a=h1(i),e=h1(i+31.7);if(h1(i+77.1)>.5)continue;vec2 z=vec2(.25+.5*a,.25+.5*e);float r=mix(.007,.028,a*a);q+=dcol*dust*smoothstep(r,r*.2,length(w-z))*(.3+.7*e);}
  float Y=dot(q,vec3(.3,.59,.11));q=mix(vec3(Y),q,sat);q=mix(q,mix(duo0,duo1,smoothstep(.0,1.,Y)),duoA);q=(q-.5)*con+.5;q*=gain;q=mix(q,1.-q,inv);o=vec4(max(q,0.),1);return;}
 vec2 d=(px-vec2(${CX}.,${CY}.))/${CY}.;float r2=dot(d,d);vec2 q=px+(px-vec2(${CX}.,${CY}.))*bend*(r2-1.32);          // a slight bulge, as a wide lens has it
 vec2 ca=d*r2*bend*30.;vec3 s;
 #define A3(S,x) vec3(at(S,(x)+ca,0.).r,at(S,x,0.).g,at(S,(x)-ca,0.).b)
 if(kind<.5)s=A3(T,q);
 else if(kind<1.5){float R=length(q-c),e=R-k;s=e>-2.?A3(T,q):vec3(0);if(e>-2.){float g=exp(-max(e,0.)/420.);s=mix(s,s*.25+glow*(.25+dot(s,vec3(.33))),g*glowK);s+=glow*exp(-max(e,0.)/60.)*.8*glowK;}s=mix(A3(G,q),s,smoothstep(-2.,2.,e));}
 else if(kind<2.5){vec2 v=q-c;float R=length(v),a=atan(v.y,v.x),w=vn(vec2(a*2.2+9.,1.))*.16+vn(vec2(a*7.+40.,3.))*.05,e=R-k*(1.-w);float st=vn(vec2(a*3.+20.,R/7.))*vn(vec2(a*1.3,R/19.+5.));float ink=smoothstep(-70.,-6.,e)*(1.-smoothstep(10.,95.+80.*w*6.,e));ink*=smoothstep(.10,.34,st+ink*.18);s=mix(A3(G,q),A3(T,q),smoothstep(-3.,3.,e));s=mix(s,vec3(.035,.03,.028),ink);}
 else{float E=${H}.*(1.-k),y=E+(1.-k)*150.*(1.-pow((px.x-${CX}.)/${CX}.,2.))*-1.+(1.-k)*75.;if(q.y>y)s=A3(G,vec2(q.x,q.y-E));else s=A3(T,q+vec2(0,260.*k))*(1.-.75*exp(-(y-q.y)/90.)*(1.-k*.3));}
 float n=texture(N,(px+go)/512.).r-.5;vec2 z=fract(px/6.)-.5;s*=1.-dots*smoothstep(.42,.16,length(z));s+=n*grain*(1.-.5*s);s*=1.-vg*smoothstep(.5,1.35,length(d*vec2(1.25,1.)));o=vec4(s,1);}`);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
const bind=(u,t)=>{gl.activeTexture(gl.TEXTURE0+u);gl.bindTexture(gl.TEXTURE_2D,t)};
const load=(t,src)=>{bind(7,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);gl.generateMipmap(gl.TEXTURE_2D)};
function mk(src,wrap){const t=gl.createTexture();load(t,src);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);for(const q of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,q,wrap?gl.REPEAT:gl.CLAMP_TO_EDGE);return{t,w:src.width,h:src.height}}
// ---------- what the film is made of
const TX={},jobs=[],late=[],items=[],scenes=[];let cur=null;
const need=n=>TX[n]??=(()=>{const T={};jobs.push((async()=>{const r=await fetch(n);if(!r.ok)throw n;const b=await createImageBitmap(await r.blob(),{premultiplyAlpha:'premultiply',colorSpaceConversion:'none'});Object.assign(T,mk(b),{im:b})})());return T})();
const hex=c=>[1,3,5].map(i=>parseInt(c.substr(i,2),16)/255);
// scene(t0,t1,{cam:t=>({x,y,d,r,yaw,tilt,b,f}), look:t=>({...}), enter:{kind,d,...}, step, ...})  everything after it stands in this scene until the next scene()
const scene=(t0,t1,o={})=>{const s={t0,t1,i:scenes.length,items:[],bg:'#000000',ap:34,...o};scenes.push(s);cur=s;return s},use=s=>cur=s;
// a layer: x,y = its middle in pixels of the picture at depth 0, z = depth (more is nearer), w = width there. fn(t,o) can change anything for each moment
const put=(tx,o={})=>{const it={tx,x:CX,y:CY,z:0,w:W,rz:0,rx:0,ry:0,al:1,sat:1,gain:1,tint:[1,1,1],blur:0,t:-1,t1:1e9,in:0,...o};it.n=cur.items.length;cur.items.push(it);return it};
const img=(n,o)=>put(need(`img/${n}.png`),o);
// the picture of another scene as a layer, cut out by a mask. wide: how much of its width the screen showed before, so the change cannot be seen
const portal=(s,mask,o)=>{const it=put({w:W,h:H,scene:s,wide:o.wide??.5},{w:1000,mask,...o});return it};
// where the camera has to stand for the layer to fill the picture exactly as the scene itself did a moment ago
const portalStart=it=>({x:it.x-CX,y:it.y-CY,d:F*it.w*it.tx.wide/W+it.z});
// ---------- the camera
// pull({t, from, to, k, drift, leave:{t,d,x,y,r}}): very close, then back fast and ever slower, never still, and faster again into the next cut
const pull=({t,from={},to={},k=5,drift={},leave})=>{const D={x:0,y:0,d:F,r:0,yaw:0,tilt:0,b:0,f:0},a={...D,...to,...from},b={...D,...to};return T=>{const u=Math.max(0,T-t),e=Math.exp(-u*k)*(1+u*k*.35),o={};for(const j in D)o[j]=j==='d'?b.d*Math.pow(a.d/b.d,e):mix(b[j],a[j],e);
 for(const j in drift)o[j]+=drift[j]*u;o.x+=5*Math.sin(T*1.3+1);o.y+=5*Math.cos(T*1.1);o.r+=.003*Math.sin(T*.9);if(leave){const q=Math.pow(cl(1-(leave.t-T)/(leave.for||.28)),2.6);for(const j in leave)if(j in D)o[j]=j==='d'?o.d*Math.pow(leave.d/o.d,q):o[j]+leave[j]*q}return o}};
// ---------- jolts: a white flash with the picture bending, and after it another look
const JOLTS=[],jolt=(t,after={},a=1)=>JOLTS.push({t,after,a,s:cur});
const LOOK={sat:1,gain:1,con:1.04,bloom:.5,warp:0,inv:0,duoA:0,duo0:[0,0,0],duo1:[1,1,1],dust:.35,dcol:[1,.9,.75],vg:.42};
const look=(S,t)=>{const o={...LOOK,...(typeof S.look==='function'?S.look(t):S.look)};for(const j of JOLTS)if(j.s===S&&t>=j.t){const u=(t-j.t)/.23;Object.assign(o,j.after);if(u<1){const k=1-u;o.warp=j.a*k*k;o.gain*=1+1.9*j.a*k*k;o.bloom+=2.2*j.a*k;o.sat*=u*u}}return o};
// ---------- drawing
const shadeAt=(o,c,zoom)=>{ // matrix from the layer (0..1) to the picture, in pixels
 const s=Math.sin,q=Math.cos,h=o.w*(o.ha??o.tx.h/o.tx.w);let U=[o.w,0,0],V=[0,h,0],P=[o.x-CX-c.x,o.y-CY-c.y,o.z];
 const R=(v,a,i,j)=>{const x=v[i],y=v[j];v[i]=x*q(a)-y*s(a);v[j]=x*s(a)+y*q(a)};
 for(const v of[U,V]){R(v,o.rz,0,1);R(v,o.rx,1,2);R(v,o.ry,0,2)}for(const v of[U,V,P]){R(v,c.yaw,0,2);R(v,c.tilt,1,2);R(v,c.r,0,1)}
 const O=[0,1,2].map(i=>P[i]-U[i]*(o.ax??.5)-V[i]*(o.ay??.5)),f=F*zoom,col=(v,w)=>{const D=w-v[2];return[f*v[0]+CX*D,f*v[1]+CY*D,D]};
 return{m:[...col(U,0),...col(V,0),...col(O,c.d)],D:c.d-P[2]}};
const inv=m=>{const[a,b,c,d,e,f,g,h,i]=m,A=e*i-f*h,B=f*g-d*i,C=d*h-e*g,D=a*A+b*B+c*C;return[A,c*h-b*i,b*f-c*e,B,a*i-c*g,c*d-a*f,C,b*g-a*h,a*e-b*d].map(x=>x/D)};
const pool=[];let used=0;
const target=()=>{let T=pool[used++];if(!T){const t=gl.createTexture();bind(7,t);gl.texStorage2D(gl.TEXTURE_2D,8,gl.RGBA8,cv.width,cv.height);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);for(const q of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,q,gl.MIRRORED_REPEAT);const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);T={t,f,w:W,h:H};pool.push(T)}return T};
const on=T=>{gl.bindFramebuffer(gl.FRAMEBUFFER,T?T.f:null);gl.viewport(0,0,cv.width,cv.height)};
const U1=(P,o)=>{for(const n in o){const v=o[n],l=P.u(n);if(v==null||l==null)continue;if(typeof v==='number')gl.uniform1f(l,v);else gl['uniform'+v.length+'f'](l,...v)}};
const state=(o,t)=>{const q={...o};if(o.fn)o.fn(t,q);return q};
const SH=.011; // half the time the shutter is open
function draw(S,t,zoom=1){
 const tt=S.step?Math.floor(t*S.step+1e-6)/S.step:t,h=S.step?0:SH,ta=Math.max(tt-h,S.t0),tb=Math.min(tt+h,S.t1-1e-4)>ta?Math.min(tt+h,S.t1-1e-4):ta+1e-4,C=[ta,tb].map(S.cam||(()=>({}))).map(c=>({x:0,y:0,d:F,r:0,yaw:0,tilt:0,b:0,f:0,...c})),list=[];
 for(const it of S.items){if(tt<it.t||tt>=it.t1)continue;const a=state(it,ta),b=state(it,tb);const al=b.al*(it.in?sm((tt-it.t)/it.in):1);if(al<=.002)continue;const ma=shadeAt(a,C[0],zoom),mb=shadeAt(b,C[1],zoom);if(mb.D<70||ma.D<70)continue;list.push({it,a,b,al,ma,mb})}
 // by depth in the scene, not by distance to the lens: a photo lying on a page stays on it when the camera looks from the side
 list.sort((p,q)=>(p.b.ord??0)-(q.b.ord??0)||p.b.z-q.b.z||p.it.n-q.it.n);
 for(const q of list)if(q.it.tx.scene){const s=q.it.tx.scene;q.tx=draw(s,Math.min(t,q.it.freeze??1e9),q.it.tx.wide)}
 for(const i of[0,1,2,7])bind(i,null);const raw=target();on(raw);   // a picture that is being drawn must not be looked at in the same moment
 gl.disable(gl.BLEND);gl.clearColor(...hex(S.bg),1);gl.clear(gl.COLOR_BUFFER_BIT);gl.enable(gl.BLEND);gl.useProgram(LAY.p);gl.uniform1i(LAY.u('T'),0);gl.uniform1i(LAY.u('M'),1);
 for(const q of list){const o=q.b,tx=q.tx||o.tx;if(!tx.t)continue;
  const pass=(ma,mb,extra,sh)=>{const pt=(m,u,v)=>{const w=m[2]*u+m[5]*v+m[8];return w<40?null:[(m[0]*u+m[3]*v+m[6])/w,(m[1]*u+m[4]*v+m[7])/w]},P=[];let near=false;for(const m of[ma.m,mb.m])for(const[u,v]of[[0,0],[1,0],[0,1],[1,1]]){const p=pt(m,u,v);p?P.push(p):near=true}
   const L=(a,b)=>a&&b?Math.hypot(a[0]-b[0],a[1]-b[1]):4000,m=mb.m,scr=[Math.max(1,L(pt(m,0,.5),pt(m,1,.5))),Math.max(1,L(pt(m,.5,0),pt(m,.5,1)))],mid=[pt(ma.m,.5,.5),pt(m,.5,.5)];
   const fd=C[1].d-C[1].f,coc=Math.min(90,(o.flat?0:S.ap*Math.abs(mb.D-fd)/mb.D*F/Math.max(fd,350))+C[1].b+o.blur+extra)*zoom;let mv=near?300:0;for(let i=0;i<4&&P.length===8;i++)mv=Math.max(mv,Math.hypot(P[i][0]-P[i+4][0],P[i][1]-P[i+4][1]));mv=Math.max(mv,L(...mid)>=4000?300:L(...mid));
   const g=coc+2;let x0=-g,y0=-g,x1=W+g,y1=H+g;if(!near){x0=Math.max(0,Math.min(...P.map(p=>p[0]))-g);x1=Math.min(W,Math.max(...P.map(p=>p[0]))+g);y0=Math.max(0,Math.min(...P.map(p=>p[1]))-g);y1=Math.min(H,Math.max(...P.map(p=>p[1]))+g)}if(x1<=x0||y1<=y0)return;
   const n=coc<.7&&mv<1.1?1:Math.min(26,Math.ceil(7+coc*.5+mv*.28)),texel=Math.max(tx.w/scr[0],1e-6)/(tx.scene||q.tx?1:DPR),lod=Math.max(0,Math.log2(texel*(n>1?Math.max(1,Math.max(coc,mv*.5)*2.1/Math.sqrt(n)):1)));
   bind(0,tx.t);if(o.mask)bind(1,o.mask.t);let A=ma.m,B=m;if(q.tx){A=flipV(A);B=flipV(B)}
   gl.uniformMatrix3fv(LAY.u('A'),false,inv(A));gl.uniformMatrix3fv(LAY.u('B'),false,inv(B));
   U1(LAY,{box:[x0,y0,x1,y1],scr,coc,lod,n,al:q.al*(o.nearFade===0?1:sm((mb.D-70)/160)),sat:o.sat,gain:o.gain,tint:o.tint,hasM:o.mask?(q.tx?2:1):0,shade:sh,wob:o.wob||0,add:o.mode==='add'?1:0,wipe:o.wipe!=null?[o.wipe*(1+(o.soft??.04)),o.soft??.04,o.rtl?-1:1,1]:[0,0,0,0],haze:cl((o.haze??(S.haze?Math.max(0,-o.z)*S.haze[1]/1000:0))),hazeC:S.haze?hex(S.haze[0]):[0,0,0]});
   if(o.mode==='mul'&&!sh)gl.blendFunc(gl.DST_COLOR,gl.ONE_MINUS_SRC_ALPHA);else gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)};
  if(o.sh){const d=v=>({...v,x:v.x+(o.sx??26),y:v.y+(o.sy??44),z:v.z-(o.sz??30)});pass(shadeAt(d(q.a),C[0],zoom),shadeAt(d(q.b),C[1],zoom),o.sb??26,o.sh)}
  pass(q.ma,q.mb,0,0)}
 bind(7,raw.t);gl.generateMipmap(gl.TEXTURE_2D);const T=target(),l=look(S,t);for(const i of[1,7])bind(i,null);on(T);gl.disable(gl.BLEND);gl.useProgram(POST.p);bind(0,raw.t);gl.uniform1i(POST.u('T'),0);U1(POST,{mode:0,tm:t,cam:[C[1].x,C[1].y],...l,dust:zoom===1?l.dust:0});gl.drawArrays(gl.TRIANGLE_STRIP,0,4);bind(7,T.t);gl.generateMipmap(gl.TEXTURE_2D);return T}
const flipV=m=>[m[0],m[1],m[2],-m[3],-m[4],-m[5],m[6]+m[3],m[7]+m[4],m[8]+m[5]]; // a drawn scene lies upside down in its texture
const grainTile=()=>{const c=document.createElement('canvas');c.width=c.height=512;const k=c.getContext('2d'),d=k.createImageData(512,512);let s=11;const r=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<d.data.length;i+=4){d.data[i]=d.data[i+1]=d.data[i+2]=128+(r()+r()-1)*105;d.data[i+3]=255}k.putImageData(d,0,0);return c};
let grain;
// how a scene comes in: 'cut', 'iris' (a circle with light around it), 'ink' (a brush ring), 'sheet' (pushed up from below)
const KIND={iris:1,ink:2,sheet:3};
window.seek=t=>{used=0;let S=scenes[0];for(const s of scenes)if(!s.inside&&t>=s.t0-1e-6)S=s;const e=S.enter||{},d=e.d||.45,P=e.kind&&KIND[e.kind]&&t<S.t0+d?scenes[e.from??S.i-1]:null;
 const B=draw(S,t);let A=B,k=0,kind=0;if(P){A=draw({...P,t1:S.t0+d+1},t);kind=KIND[e.kind];const u=(t-S.t0)/d;k=kind===3?out(u):Math.pow(u,e.kind==='ink'?1.7:2.2)*1.25*Math.hypot(CX,CY)}
 on(null);gl.disable(gl.BLEND);gl.useProgram(POST.p);bind(0,A.t);bind(1,B.t);bind(2,grain.t);['T','G','N'].forEach((n,i)=>gl.uniform1i(POST.u(n),i));const f=Math.floor(t*24);
 U1(POST,{mode:1,kind,k,c:e.at||[CX,CY],glow:hex(e.glow||'#ff2a1a'),glowK:kind===1?1:0,bend:S.bend??.028,grain:S.grain??.05,dots:S.dots??.07,vg:look(S,t).vg,go:[(f*137)%512,(f*269)%512]});gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.finish()};
window.grab=async(t,q)=>{seek(t);return cv.toDataURL('image/jpeg',q)};
function start(END){window.END=END;window.ready=(async()=>{await Promise.all(['900 50px "Inter Display"','600 50px "Inter Display"','700 50px Tajawal','900 50px Tajawal','700 50px "Aref Ruqaa"','700 50px Markazi'].map(f=>document.fonts.load(f,'اب ab')));grain=mk(grainTile(),1);await Promise.all(jobs);for(const f of late)f();if(gl.getError())throw 'the graphics part reported an error'})()}
