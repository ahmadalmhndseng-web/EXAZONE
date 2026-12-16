import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
const $=id=>document.getElementById(id);
const W=1080,H=1920;
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const sm=x=>{x=clamp(x);return x*x*(3-2*x)};
const eo=x=>1-Math.pow(1-clamp(x),4);
const ei=x=>Math.pow(clamp(x),3);
const eb=x=>{x=clamp(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const ecos=x=>0.5-0.5*Math.cos(Math.PI*clamp(x));
const RED=0xE93946,DRED=0xB8222F,YEL=0xFFD23D,DARK=0x1b1b24;

// ================= شاشة «تم الطلب» (نفس الرسم في DOM وفي 3D) =================
function drawDone(ctx){
  ctx.clearRect(0,0,720,1280);
  const g=ctx.createRadialGradient(360,520,40,360,640,900);g.addColorStop(0,'#F2525E');g.addColorStop(1,'#D62F3D');
  ctx.fillStyle=g;ctx.fillRect(0,0,720,1280);
  ctx.fillStyle='#fff';ctx.beginPath();ctx.arc(360,520,150,0,Math.PI*2);ctx.fill();
  ctx.strokeStyle='#E93946';ctx.lineWidth=30;ctx.lineCap='round';ctx.lineJoin='round';
  ctx.beginPath();ctx.moveTo(290,525);ctx.lineTo(345,580);ctx.lineTo(440,470);ctx.stroke();
  ctx.direction='rtl';ctx.textAlign='center';ctx.fillStyle='#fff';
  ctx.font='900 86px T';ctx.fillText('تم الطلب!',360,800);
  ctx.font='500 44px T';ctx.fillText('طلبك بالطريق إليك…',360,880);
}

// ================= المُصيِّر =================
const renderer=new THREE.WebGLRenderer({canvas:$('gl'),antialias:true,alpha:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(1);renderer.setSize(W,H,false);renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
const M=(c,o={})=>new THREE.MeshStandardMaterial({color:c,roughness:.75,metalness:0,...o});
const box=(w,h,d,mat,x=0,y=0,z=0,cast=true)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=cast;m.receiveShadow=true;return m};
const D0=8/Math.tan(15*Math.PI/180)*1.5; // 44.78: الشاشة 1280px من 1920
const DFILL=8/Math.tan(15*Math.PI/180);   // 29.86: الشاشة تملأ الكادر

// ================= مشهد البرجر (فريم 2) =================
const bScene=new THREE.Scene();
const bCam=new THREE.PerspectiveCamera(30,W/H,.1,200);bCam.position.set(0,0,D0);bCam.lookAt(0,0,0);
bScene.add(new THREE.HemisphereLight(0xffffff,0xffc2c6,1.6));
const bl=new THREE.DirectionalLight(0xffffff,2.4);bl.position.set(-6,10,12);bScene.add(bl);
const burger=new THREE.Group();
(function(){
  const bun=M(0xE0952F,{roughness:.55}),bunIn=M(0xF3D19A);
  const top=new THREE.Mesh(new THREE.SphereGeometry(2.2,40,24,0,Math.PI*2,0,Math.PI/2),bun);top.scale.y=.72;top.position.y=1.15;
  const topBase=new THREE.Mesh(new THREE.CylinderGeometry(2.2,2.15,.35,40),bun);topBase.position.y=1.0;
  const lettuce=new THREE.Mesh(new THREE.TorusGeometry(2.05,.22,10,40),M(0x6cc04a));lettuce.rotation.x=Math.PI/2;lettuce.position.y=.72;lettuce.scale.z=.6;
  const cheese=new THREE.Mesh(new THREE.BoxGeometry(3.6,.14,3.6),M(0xFFC531,{roughness:.4}));cheese.position.y=.5;cheese.rotation.y=Math.PI/4;
  const tomato=new THREE.Mesh(new THREE.CylinderGeometry(2.0,2.0,.22,36),M(0xE2412F));tomato.position.y=.78;
  const patty=new THREE.Mesh(new THREE.CylinderGeometry(2.25,2.25,.62,40),M(0x5a3220,{roughness:.9}));patty.position.y=.12;
  const bot=new THREE.Mesh(new THREE.CylinderGeometry(2.15,2.0,.7,40),bun);bot.position.y=-.55;
  burger.add(top,topBase,tomato,lettuce,cheese,patty,bot);
  const seed=M(0xFFF6DC);let s=3;const r=()=>{s=(s*16807)%2147483647;return s/2147483647};
  for(let i=0;i<34;i++){const a=r()*Math.PI*2,rr=Math.sqrt(r())*1.7;const y=1.15+.72*Math.sqrt(Math.max(0,4.84-rr*rr))*.98;const m=new THREE.Mesh(new THREE.SphereGeometry(.09,8,6),seed);m.scale.set(1,.5,1.7);m.position.set(Math.cos(a)*rr,y,Math.sin(a)*rr);m.rotation.y=r()*3;burger.add(m)}
})();
bScene.add(burger);

// ================= المدينة =================
const city=new THREE.Scene();const BG=0xE93946;
city.background=new THREE.Color(BG);city.fog=new THREE.Fog(BG,70,170);
const cCam=new THREE.PerspectiveCamera(30,W/H,.1,400);
city.add(new THREE.HemisphereLight(0xffffff,0xf1b3b8,1.25));
const sun=new THREE.DirectionalLight(0xffffff,2.2);sun.position.set(-14,30,16);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);
Object.assign(sun.shadow.camera,{left:-50,right:50,top:50,bottom:-50,near:1,far:110});sun.shadow.bias=-0.0004;city.add(sun);
const ground=new THREE.Mesh(new THREE.PlaneGeometry(300,300),M(0xF8E8EA));ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;city.add(ground);
// هندسة الدبوس
const C=new THREE.Vector3(0,0,-4),R=11,TIP=new THREE.Vector3(0,0,16);
const phi=Math.acos(R/TIP.distanceTo(C));
const arcPt=(th)=>new THREE.Vector3(C.x+R*Math.sin(th),0,C.z+R*Math.cos(th));
const L=arcPt(-phi),RT=arcPt(phi);
class Arc extends THREE.Curve{constructor(a0,a1){super();this.a0=a0;this.a1=a1}getPoint(t,tg=new THREE.Vector3()){return tg.copy(arcPt(this.a0+(this.a1-this.a0)*t))}}
const dirH=RT.clone().sub(C).normalize();
const HOMEP=C.clone().add(dirH.clone().multiplyScalar(4.6));
const aEnd=phi-2*Math.PI+0.16;
const route=new THREE.CurvePath();
route.add(new THREE.LineCurve3(TIP.clone(),L.clone()));
route.add(new Arc(-phi,aEnd));
const S1=RT.clone().add(dirH.clone().multiplyScalar(-2.2));
route.add(new THREE.QuadraticBezierCurve3(arcPt(aEnd),RT.clone(),S1));
route.add(new THREE.LineCurve3(S1,HOMEP.clone()));
const closing=new THREE.LineCurve3(RT.clone(),TIP.clone());
const fullArc=new Arc(-phi,phi-2*Math.PI);
// الطرق
const roadCurves=[new THREE.LineCurve3(TIP.clone(),L.clone()),fullArc,closing,new THREE.LineCurve3(RT.clone(),C.clone().add(dirH.clone().multiplyScalar(3.4)))];
const roadPts=[];
for(const c of roadCurves){const n=Math.ceil(c.getLength()/.4);for(let i=0;i<=n;i++){roadPts.push({p:c.getPointAt(i/n),t:c.getTangentAt(i/n)})}}
const roadIM=new THREE.InstancedMesh(new THREE.BoxGeometry(2.9,.06,.6),M(0x2a2a35,{roughness:.9}),roadPts.length);roadIM.receiveShadow=true;
const dash=[];const o=new THREE.Object3D();
roadPts.forEach((r,i)=>{o.position.set(r.p.x,.03,r.p.z);o.rotation.set(0,Math.atan2(r.t.x,r.t.z),0);o.updateMatrix();roadIM.setMatrixAt(i,o.matrix);if(i%4===0)dash.push(o.matrix.clone())});
city.add(roadIM);
const dashIM=new THREE.InstancedMesh(new THREE.BoxGeometry(.12,.02,.55),M(0xffffff),dash.length);dash.forEach((m,i)=>{const mm=m.clone();mm.elements[13]=.07;dashIM.setMatrixAt(i,mm)});city.add(dashIM);
// المسار المضيء
const tubeMat=new THREE.MeshBasicMaterial({color:YEL});
const tube=new THREE.Mesh(new THREE.TubeGeometry(route,600,.42,8,false),tubeMat);tube.position.y=.14;city.add(tube);
const tube2=new THREE.Mesh(new THREE.TubeGeometry(closing,120,.42,8,false),tubeMat);tube2.position.y=.14;city.add(tube2);
const segIdx=8*6;
// الحديقة داخل الدبوس
const park=new THREE.Mesh(new THREE.CircleGeometry(R-1.6,64),M(0x86cf8f));park.rotation.x=-Math.PI/2;park.position.set(C.x,.025,C.z);park.receiveShadow=true;city.add(park);
let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
const trees=[];
for(let i=0;i<70;i++){const a=rnd()*Math.PI*2,rr=3.8+Math.sqrt(rnd())*(R-5.8);const p=new THREE.Vector3(C.x+Math.cos(a)*rr,0,C.z+Math.sin(a)*rr);
  const v=p.clone().sub(C);const along=v.dot(dirH);const perp=v.clone().sub(dirH.clone().multiplyScalar(along)).length();if(along>0&&perp<2.2)continue;trees.push(p)}
const treeIM=new THREE.InstancedMesh(new THREE.SphereGeometry(.75,10,8),M(0x4fa765),trees.length);treeIM.castShadow=true;
const trunkIM=new THREE.InstancedMesh(new THREE.BoxGeometry(.18,.8,.18),M(0x6b4a3a),trees.length);
trees.forEach((p,i)=>{const s=.8+rnd()*.5;o.position.set(p.x,1.2*s,p.z);o.rotation.set(0,0,0);o.scale.setScalar(s);o.updateMatrix();treeIM.setMatrixAt(i,o.matrix);o.position.y=.4;o.scale.setScalar(1);o.updateMatrix();trunkIM.setMatrixAt(i,o.matrix)});
city.add(treeIM,trunkIM);
// مباني
const REST=new THREE.Vector3(5.4,0,17.4);
const nearRoad=(x,z,d)=>{for(let i=0;i<roadPts.length;i+=3){const p=roadPts[i].p;if((p.x-x)**2+(p.z-z)**2<d*d)return true}return false};
const pal=[0xffffff,0xfde3e5,0xffffff,DRED,0xfde3e5,0x2b2b36,0xffffff,YEL];
const winMat=new THREE.MeshBasicMaterial({color:0xffe9a8});
for(let x=-52;x<=52;x+=4.8)for(let z=-52;z<=52;z+=4.8){
  const jx=x+(rnd()-.5)*1.3,jz=z+(rnd()-.5)*1.3;
  if(Math.hypot(jx-C.x,jz-C.z)<R+3)continue; if(Math.hypot(jx-REST.x,jz-REST.z)<5.5)continue; if(nearRoad(jx,jz,3.9))continue;
  const near=nearRoad(jx,jz,10);
  const w=2.5+rnd()*1.4,d=2.5+rnd()*1.4,h=near?1.2+rnd()*1.6:2+rnd()*7;
  const c=pal[Math.floor(rnd()*pal.length)];
  city.add(box(w,h,d,M(c),jx,h/2,jz));
  if(rnd()>.5)city.add(box(w+.15,.25,d+.15,M(c===0xffffff?DRED:0xffffff),jx,h+.12,jz));
  if(h>3&&c!==YEL)for(let k=0;k<Math.floor(h-1.2);k++)city.add(box(w*.6,.22,.05,winMat,jx,1.1+k,jz+d/2+.01,false));
}
// الشعار
const logoTex=new THREE.TextureLoader().load('assets/logo.png');logoTex.colorSpace=THREE.SRGBColorSpace;logoTex.anisotropy=8;
const logoMat=new THREE.MeshBasicMaterial({map:logoTex});
// المطعم عند رأس الدبوس
const rest=new THREE.Group();rest.position.copy(REST);rest.rotation.y=Math.PI/2;
rest.add(box(4.8,3,3.8,M(0xffffff),0,1.5,0),box(4.9,.9,3.9,M(DRED),0,.45,0),box(5.4,.45,4.4,M(DRED),0,3.2,0));
const aw=box(5.2,.18,1.5,M(RED),0,2.7,-2.3);aw.rotation.x=-.28;rest.add(aw);
for(let k=-2;k<=2;k+=2){const s=box(.5,.19,1.52,M(0xffffff),k,2.7,-2.3);s.rotation.x=-.28;rest.add(s)}
rest.add(box(1.1,1.9,.12,M(DARK),.9,.95,-1.96));
const sign=new THREE.Group();sign.add(box(3.2,3.2,.25,M(0xffffff),0,0,0));const face=new THREE.Mesh(new THREE.PlaneGeometry(3,3),logoMat);face.position.z=.14;sign.add(face);
sign.position.set(0,5.4,0);sign.rotation.set(-.35,-Math.PI/2,0,'YXZ');rest.add(sign,box(.3,2,.3,M(DARK),-1,4.1,0),box(.3,2,.3,M(DARK),1,4.1,0));
city.add(rest);
// البيت في مركز الدبوس
const home=new THREE.Group();home.position.copy(C);
home.add(box(3.8,2.6,3.4,M(0xffffff),0,1.3,0));
const roof=new THREE.Mesh(new THREE.ConeGeometry(3.4,1.9,4),M(DRED));roof.rotation.y=Math.PI/4;roof.position.y=3.55;roof.castShadow=true;home.add(roof);
home.add(box(.9,1.7,.12,M(RED),0,.85,-1.75),box(.9,.8,.1,winMat,-1.1,1.6,-1.72,false),box(.9,.8,.1,winMat,1.1,1.6,-1.72,false),box(1.2,.1,.8,M(YEL),0,.05,-2.15));
home.rotation.y=Math.atan2(-dirH.x,-dirH.z);city.add(home);
function mkPin(col){const g=new THREE.Group();const m=new THREE.MeshStandardMaterial({color:col,roughness:.4});const s=new THREE.Mesh(new THREE.SphereGeometry(.55,20,16),m);s.position.y=1.4;const c=new THREE.Mesh(new THREE.ConeGeometry(.55,1,20),m);c.rotation.x=Math.PI;c.position.y=.6;const h=new THREE.Mesh(new THREE.SphereGeometry(.2,12,10),new THREE.MeshBasicMaterial({color:0xffffff}));h.position.set(0,1.4,.45);g.add(s,c,h);return g}
const pinH=mkPin(YEL);pinH.position.set(C.x,5.4,C.z);city.add(pinH);
const ring=new THREE.Mesh(new THREE.RingGeometry(.9,1.1,48),new THREE.MeshBasicMaterial({color:YEL,transparent:true,side:THREE.DoubleSide,depthWrite:false}));ring.rotation.x=-Math.PI/2;ring.position.set(HOMEP.x,.12,HOMEP.z);city.add(ring);
// الدراجة
const sco=new THREE.Group();const inner=new THREE.Group();sco.add(inner);
const tire=M(0x15151b),rim=M(0xffffff),red=M(RED,{roughness:.5}),dk=M(DARK);
function wheel(z){const g=new THREE.Group();const t=new THREE.Mesh(new THREE.CylinderGeometry(.4,.4,.24,22),tire);t.rotation.z=Math.PI/2;t.castShadow=true;const r=new THREE.Mesh(new THREE.CylinderGeometry(.22,.22,.26,16),rim);r.rotation.z=Math.PI/2;g.add(t,r,box(.28,.06,.06,dk,0,0,0,false));g.position.set(0,.4,z);return g}
const wf=wheel(.9),wr=wheel(-.8);inner.add(wf,wr);
inner.add(box(.6,.4,1.7,red,0,.62,-.1),box(.78,.1,1,dk,0,.38,.3),box(.66,.9,.14,red,0,1.0,.92),box(1.1,.09,.09,dk,0,1.42,.8),box(.55,.16,.8,dk,0,.92,-.4));
const hl=new THREE.Mesh(new THREE.SphereGeometry(.14,12,10),new THREE.MeshBasicMaterial({color:0xfff2b0}));hl.position.set(0,1.1,1.0);inner.add(hl);
const bag=box(.9,.8,.9,red,0,1.5,-1.05);inner.add(bag,box(.94,.1,.94,M(DRED),0,1.92,-1.05));
for(const [x,z,ry] of [[0,-1.51,Math.PI],[.46,-1.05,Math.PI/2],[-.46,-1.05,-Math.PI/2]]){const l=new THREE.Mesh(new THREE.PlaneGeometry(.62,.62),logoMat);l.position.set(x,1.5,z);l.rotation.y=ry;inner.add(l)}
const body=box(.55,.85,.38,M(0xffffff),0,1.45,-.35);body.rotation.x=.18;inner.add(body);
const head=new THREE.Mesh(new THREE.SphereGeometry(.27,16,14),M(0xc68642));head.position.set(0,2.0,-.15);inner.add(head);
const hel=new THREE.Mesh(new THREE.SphereGeometry(.31,16,14,0,Math.PI*2,0,Math.PI/1.7),M(RED));hel.position.set(0,2.04,-.15);hel.castShadow=true;inner.add(hel);
for(const x of [-.32,.32]){const a=box(.13,.13,.7,M(0xffffff),x,1.45,.35);a.rotation.x=.25;inner.add(a);const l=box(.16,.6,.16,dk,x*.7,.75,-.25);l.rotation.x=-.2;inner.add(l)}
const SC=2.0;sco.scale.setScalar(SC);city.add(sco);
const halo=new THREE.Mesh(new THREE.CircleGeometry(1.7,40),new THREE.MeshBasicMaterial({color:YEL,transparent:true,opacity:.45,depthWrite:false}));halo.rotation.x=-Math.PI/2;city.add(halo);

// ================= الهاتف ثلاثي الأبعاد + بوابة الشاشة =================
const rt=new THREE.WebGLRenderTarget(W,H,{samples:4,type:THREE.HalfFloatType});
const uiCanvas=document.createElement('canvas');uiCanvas.width=720;uiCanvas.height=1280;
const uiTex=new THREE.CanvasTexture(uiCanvas);uiTex.colorSpace=THREE.SRGBColorSpace;
const scrMat=()=>new THREE.ShaderMaterial({uniforms:{uCity:{value:rt.texture},uUI:{value:uiTex},uIris:{value:0},uRad:{value:.7},uSize:{value:new THREE.Vector2(9,16)}},
 vertexShader:`varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
 fragmentShader:`uniform sampler2D uCity,uUI;uniform float uIris,uRad;uniform vec2 uSize;varying vec2 vUv;
 vec3 toS(vec3 c){c=clamp(c,0.,1.);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
 void main(){vec2 p=(vUv-.5)*uSize;vec2 q=abs(p)-(uSize*.5-uRad);float d=length(max(q,0.))+min(max(q.x,q.y),0.)-uRad;if(d>0.)discard;
  float r=length(p)/(length(uSize)*.5);float m=1.-smoothstep(uIris-.012,uIris,r);
  vec3 ui=texture2D(uUI,vUv).rgb,ct=texture2D(uCity,vUv).rgb;vec3 col=mix(ui,ct,m);
  float ring=smoothstep(.018,0.,abs(r-uIris))*step(.001,uIris)*(1.-step(1.15,uIris));col+=ring*vec3(1.,.85,.4);
  gl_FragColor=vec4(toS(col),1.);}`});
const pScene=new THREE.Scene();pScene.background=new THREE.Color(0xE93946);
const pCam=new THREE.PerspectiveCamera(30,W/H,.1,200);
pScene.add(new THREE.HemisphereLight(0xffffff,0xffc2c6,1.4));const pl=new THREE.DirectionalLight(0xffffff,2);pl.position.set(-8,10,14);pScene.add(pl);
const phone=new THREE.Group();
const pbody=new THREE.Mesh(new RoundedBoxGeometry(9.45,16.45,.8,6,.92),M(0x15151b,{roughness:.35,metalness:.4}));pbody.position.z=-.41;
const sMat=scrMat();const scr=new THREE.Mesh(new THREE.PlaneGeometry(9,16),sMat);scr.position.z=.005;
phone.add(pbody,scr);pScene.add(phone);
const fsMat=scrMat();fsMat.uniforms.uRad.value=0;fsMat.uniforms.uIris.value=3;
const fsScene=new THREE.Scene();const fsQ=new THREE.Mesh(new THREE.PlaneGeometry(9,16),fsMat);fsScene.add(fsQ);
const fsCam=new THREE.OrthographicCamera(-4.5,4.5,8,-8,-1,1);

// ================= الكاميرا والحركة في المدينة =================
const T_DEP=5.2,T_ARR=8.9;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
function scooterAt(T){const u=ecos((T-T_DEP)/(T_ARR-T_DEP));const uu=Math.min(u,.9999);return {u,p:route.getPointAt(uu),t:route.getTangentAt(uu)}}
function followPose(T){const {p}=scooterAt(T);const v=p.clone().sub(C);const az=Math.atan2(v.x,v.z);const rad=v.length()+28;
  return {pos:V(C.x+Math.sin(az)*rad,34,C.z+Math.cos(az)*rad),look:p.clone().lerp(C,.18)}}
function arrivePose(T){const a=Math.atan2(dirH.x,dirH.z)+.45+.3*clamp((T-9)/2);return {pos:V(C.x+Math.sin(a)*30,21,C.z+Math.cos(a)*30),look:HOMEP.clone().add(V(0,1.6,0))}}
function cityCam(T){
  let pos,look,up=V(0,1,0),fov=30;
  const A={pos:V(0,50,48),look:V(0,0,14)},A0={pos:V(0,92,86),look:V(0,0,10)};
  pos=A0.pos.clone().lerp(A.pos,ecos((T-4)/0.9));look=A0.look.clone().lerp(A.look,ecos((T-4)/0.9));
  const f=followPose(T);const w1=ecos((T-4.9)/1.1);pos.lerp(f.pos,w1);look.lerp(f.look,w1);
  const a=arrivePose(T);const w2=ecos((T-8.5)/1.0);pos.lerp(a.pos,w2);look.lerp(a.look,w2);
  const top={pos:V(0,104,1.2),look:V(0,0,1.0)};const w3=ecos((T-11)/1.5);pos.lerp(top.pos,w3);look.lerp(top.look,w3);
  up.lerp(V(0,0,-1),sm((T-11)/1.1)).normalize();
  pos.y-=6*sm((T-12.5)/0.6);city.fog.near=70+150*w3;city.fog.far=170+200*w3;
  fov=30;
  const shk=T>8.95&&T<9.6?Math.exp(-(T-8.95)*8)*.12:0;
  cCam.position.set(pos.x+Math.sin(T*70)*shk,pos.y+Math.cos(T*63)*shk,pos.z);cCam.up.copy(up);cCam.lookAt(look);cCam.fov=fov;cCam.updateProjectionMatrix();
}
function updateCity(T){
  const {u,p,t}=scooterAt(T);
  sco.position.copy(p);sco.rotation.y=Math.atan2(t.x,t.z);const dist=u*route.getLength();wf.rotation.x=wr.rotation.x=dist/(.4*SC);
  sco.position.y=(u>0&&u<1)?Math.sin(T*30)*.02:0;
  halo.position.set(p.x,.1,p.z);halo.scale.setScalar(1+.12*Math.sin(T*8));halo.visible=T<11.3;
  tube.geometry.setDrawRange(0,Math.floor(clamp(u+.03)*600)*segIdx*(T>T_DEP-.1?1:0));
  tube2.geometry.setDrawRange(0,Math.floor(ei((T-11.3)/0.8)*120)*segIdx);
  const pulse=T>12.1?.5+.5*Math.sin((T-12.1)*14):0;tubeMat.color.setHex(YEL).lerp(new THREE.Color(0xffffff),pulse*.3*(T<13?1:0));
  const pH=eb((T-8.95)/0.45);pinH.scale.setScalar(Math.max(.001,pH)*(1+1.6*sm((T-11)/1.2)));pinH.position.y=5.4+Math.sin(T*5)*.2+5*sm((T-11)/1.2);pinH.rotation.y=T*2.5;
  const rp=clamp((T-9.0)/0.8);ring.visible=T>9;ring.scale.setScalar(1+rp*4);ring.material.opacity=1-rp;
  home.position.y=T>9?Math.max(0,Math.sin((T-9)*14)*.25*Math.exp(-(T-9)*5)):0;
  cityCam(T);
}
// إسقاط نقطة على الشاشة
const proj=(v)=>{const q=v.clone().project(cCam);return {x:(q.x+1)/2*W,y:(1-q.y)/2*H}};

// ================= واجهة HTML =================
const show=(id,o)=>{$(id).style.opacity=o};
for(let i=0;i<14;i++){const e=document.createElement('i');e.style.transform=`rotate(${i*360/14}deg)`;$('burst').appendChild(e)}
function tapAt(x,y,t0,T){const e=$('tap');const k=T-t0;if(k<0||k>.45)return false;e.style.left=x+'px';e.style.top=y+'px';e.style.opacity=k<.3?1:1-(k-.3)/.15;e.style.transform=`scale(${k<.1?1-k*2:0.8+k*1.6})`;return true}
const WORD='برجر';
function updateHTML(T){
  let fl=0;
  // فريم 1
  const ph=$('phone');ph.style.transform=`translateY(${(1-eo(T/0.45))*700}px)`;
  show('cap1',T<2?clamp((T-.1)/.25)*(T>1.85?1-(T-1.85)/.15:1):0);$('cap1').style.transform=`scale(${.7+.3*eb((T-.1)/.35)})`;
  const n=Math.floor(clamp((T-.55)/.6)*WORD.length+.001);$('typed').textContent=WORD.slice(0,n);
  $('caret').style.opacity=(Math.floor(T*4)%2===0||(T>.5&&T<1.2))?1:0;
  const rv=eo((T-1.25)/.3);$('results').style.transform=`scaleY(${rv})`;$('results').style.opacity=T>1.25?1:0;$('dim').style.opacity=.9*rv;
  document.querySelectorAll('.row').forEach((r,i)=>{const q=eo((T-1.3-i*.08)/.3);r.style.opacity=q;r.style.transform=`translateX(${-60*(1-q)}px)`});
  let tapping=tapAt(540,302+18+100+75,0.32,T)||tapAt(540,302+18+100+73,2.0,T)||tapAt(540,302+18+1280-52-62,2.72,T);
  if(!tapping)$('tap').style.opacity=0;
  // فريم 2: صفحة المنتج
  const pg=eo((T-2.15)/.3);$('prod').style.transform=`translateX(${-(1-pg)*720}px)`;$('prod').style.display=T>2.1?'block':'none';
  $('buy').style.transform=`scale(${T>2.72&&T<2.92?.94:1})`;
  show('cap2',T>=2&&T<4?clamp((T-2.05)/.25):0);$('cap2').style.transform=`translateY(${-40*(1-eo((T-2.05)/.35))}px)`;
  $('done').style.display=T>=3.92?'block':'none';
  if(T>=3.92&&T<4.05)fl=Math.max(fl,.5*(1-(T-3.92)/.13));
  // شعاعات الانبثاق
  const bk=T-2.95;document.querySelectorAll('#burst i').forEach((e,i)=>{const q=clamp(bk/.35);e.style.opacity=bk>0&&bk<.5?1-q:0;e.style.transform=`rotate(${i*360/14}deg) translateY(${-q*140}px) scaleY(${1-q*.6})`});
  $('burst').style.top='560px';
  // إخفاء الهاتف المسطّح في فريمات 3D
  $('phone').style.visibility=T<4?'visible':'hidden';$('bg').style.visibility=T<4?'visible':'hidden';
  // فريم 4: عنوان الرحلة + tilt-shift
  show('cap3',T>5.2&&T<8.9?clamp((T-5.2)/.3)*(T>8.6?1-(T-8.6)/.3:1):0);$('cap3').style.transform=`translateY(${-50*(1-eo((T-5.2)/.4))}px)`;
  const tsv=T>5&&T<11.6?clamp((T-5)/.4)*(T>11?1-(T-11)/.6:1):0;show('ts1',tsv);show('ts2',tsv);
  // فريم 5: الوصول + الملصق
  show('cap4',T>9.05&&T<11?1:0);$('cap4').style.transform=`scale(${Math.max(.01,eb((T-9.05)/.4))})`;
  if(T>8.95&&T<9.1)fl=Math.max(fl,.45*(1-(T-8.95)/.15));
  if(T>9.35&&T<11.2){const bp=sco.localToWorld(V(0,1.6,-1.05));const s=proj(bp);const st=$('sticker');st.style.left=s.x+'px';st.style.top=(s.y-40)+'px';
    const q=eb((T-9.35)/.3);st.style.opacity=T<11?1:1-(T-11)/.2;st.style.transform=`scale(${T<9.65?2.6-1.6*q:1}) rotate(${-14+6*q}deg)`;if(T<9.5)fl=Math.max(fl,.35*(1-(T-9.35)/.15))}else $('sticker').style.opacity=0;
  // فريم 6: كشف الدبوس
  show('cap5',T>11.9&&T<13.1?clamp((T-11.9)/.3):0);$('cap5').style.transform=`translateY(${40*(1-eo((T-11.9)/.4))}px)`;
  // فريم 7: الشعار
  const ew=clamp((T-13)/.35);show('end',ew);
  if(T>=12.95){const c=proj(C.clone());const e=proj(C.clone().add(V(R,0,0)));const r0=Math.abs(e.x-c.x);
    const q=ei(clamp((T-13)/.45));const cx=c.x+(540-c.x)*q,cy=c.y+(810-c.y)*q,rr=r0+(250-r0)*q;
    const ri=$('ering');ri.style.left=(cx-rr)+'px';ri.style.top=(cy-rr)+'px';ri.style.width=rr*2+'px';ri.style.height=rr*2+'px';ri.style.opacity=T<13.5?1:0;
    if(T>13.4&&T<13.55)fl=Math.max(fl,.55*(1-(T-13.4)/.15));
    const lp=eb((T-13.45)/.4);$('elogo').style.opacity=T>13.45?1:0;$('elogo').style.transform=`scale(${Math.max(.01,lp)})`;
  }else{$('ering').style.opacity=0;$('elogo').style.opacity=0}
  show('etag',clamp((T-13.85)/.3));$('etag').style.transform=`translateY(${40*(1-eo((T-13.85)/.4))}px)`;
  show('esub',clamp((T-14.15)/.3));
  $('stage').style.opacity=T>14.6?clamp((15-T)/.4):1;
  // ومضة عند كل انتقال رئيسي
  if(T>4.88&&T<4.98)fl=Math.max(fl,.25*(1-(T-4.88)/.1));
  $('flash').style.opacity=fl;
}

// ================= التصيير لكل فريم =================
window.render=function(T){
  updateHTML(T);
  const gl=$('gl');
  if(T<2.9||T>=13.4){gl.style.visibility='hidden';return}
  gl.style.visibility='visible';
  if(T<3.95){ // البرجر ثلاثي الأبعاد
    renderer.setClearColor(0x000000,0);
    const k=T-2.9;
    const rise=eb(k/.45),hov=clamp((k-.45)/.45),dive=ei((k-.75)/.27);
    const y0=(960-600)/80;
    let pos=V(0,y0+(1.4-y0)*rise,8*rise);pos.lerp(V(0,0,0),dive);
    burger.position.copy(pos);
    const s=(0.25+.8*rise)*(1-dive*.93);burger.scale.setScalar(Math.max(.01,s));
    burger.rotation.set(-1.2*(1-rise)+.35+Math.sin(k*4)*.06,k*2.6+dive*4,0);
    renderer.render(bScene,bCam);return;
  }
  if(T<4){renderer.setClearColor(0x000000,0);renderer.clear();return}
  updateCity(T);
  renderer.setRenderTarget(rt);renderer.render(city,cCam);renderer.setRenderTarget(null);
  if(T<4.9){
    const k=T-4;
    phone.rotation.y=-.3*Math.sin(Math.PI*clamp(k/.85));phone.rotation.x=.14*Math.sin(Math.PI*clamp(k/.85));
    pCam.position.set(0,0,D0+(DFILL-D0)*sm(k/.9));pCam.lookAt(0,0,0);
    sMat.uniforms.uIris.value=1.2*eo((k-.05)/.5);sMat.uniforms.uRad.value=.7*(1-sm((k-.55)/.3));
    renderer.render(pScene,pCam);
  }else{renderer.render(fsScene,fsCam)}
};
// تجهيز
(async()=>{await document.fonts.ready;drawDone(uiCanvas.getContext('2d'));drawDone($('donec').getContext('2d'));uiTex.needsUpdate=true;
  await new Promise(r=>{if(logoTex.image&&logoTex.image.complete)r();else{const i=setInterval(()=>{if(logoTex.image&&logoTex.image.complete){clearInterval(i);r()}},50)}});
  await Promise.all([...document.images].map(im=>im.complete?1:new Promise(r=>im.onload=r)));
  window.render(0);window.ready3d=true})();
