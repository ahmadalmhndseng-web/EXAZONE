import * as THREE from 'three';
const W=1080,H=1920;
const canvas=document.getElementById('c3d');
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(1);renderer.setSize(W,H,false);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.outputColorSpace=THREE.SRGBColorSpace;
const BG=0xE93946;
const scene=new THREE.Scene();scene.background=new THREE.Color(BG);scene.fog=new THREE.Fog(BG,55,130);
const cam=new THREE.PerspectiveCamera(30,W/H,0.1,200);
scene.add(new THREE.HemisphereLight(0xffffff,0xf1b3b8,1.25));
const sun=new THREE.DirectionalLight(0xffffff,2.2);sun.position.set(-10,22,12);sun.castShadow=true;
sun.shadow.mapSize.set(4096,4096);const sc=sun.shadow.camera;sc.left=-40;sc.right=40;sc.top=40;sc.bottom=-40;sc.near=1;sc.far=70;sun.shadow.bias=-0.0004;
scene.add(sun);
const M=(c,o={})=>new THREE.MeshStandardMaterial({color:c,roughness:.75,metalness:0,...o});
const box=(w,h,d,mat,x=0,y=0,z=0,cast=true)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=cast;m.receiveShadow=true;return m};
const RED=0xE93946,DRED=0xB8222F,YEL=0xFFD23D,DARK=0x1b1b24,WHITE=0xffffff;
// أرضية
const ground=new THREE.Mesh(new THREE.PlaneGeometry(160,160),M(0xF8E8EA));ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;scene.add(ground);
// المسار
const path=new THREE.CurvePath();
path.add(new THREE.LineCurve3(new THREE.Vector3(-5,0,-7),new THREE.Vector3(-5,0,-1.8)));
path.add(new THREE.QuadraticBezierCurve3(new THREE.Vector3(-5,0,-1.8),new THREE.Vector3(-5,0,0),new THREE.Vector3(-3.2,0,0)));
path.add(new THREE.LineCurve3(new THREE.Vector3(-3.2,0,0),new THREE.Vector3(3.2,0,0)));
path.add(new THREE.QuadraticBezierCurve3(new THREE.Vector3(3.2,0,0),new THREE.Vector3(5,0,0),new THREE.Vector3(5,0,1.8)));
path.add(new THREE.LineCurve3(new THREE.Vector3(5,0,1.8),new THREE.Vector3(5,0,6.2)));
const road=M(0x2a2a35,{roughness:.9});
scene.add(box(2.8,.06,9.6,road,-5,.03,-3.4,false),box(13.2,.06,2.8,road,0,.03,0,false),box(2.8,.06,8.6,road,5,.03,2.9,false));
for(let i=0;i<30;i++){const p=path.getPointAt(i/29);const d=box(.12,.02,.5,M(0xffffff),p.x,.065,p.z,false);const tg=path.getTangentAt(i/29);d.rotation.y=Math.atan2(tg.x,tg.z);scene.add(d)}
// خط المسار المضيء
const tube=new THREE.Mesh(new THREE.TubeGeometry(path,200,.24,6,false),new THREE.MeshBasicMaterial({color:YEL}));tube.position.y=.12;scene.add(tube);
const TUBE_IDX=tube.geometry.index.count;
// مباني المدينة
let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
const pal=[0xffffff,0xfde3e5,0xffffff,0xB8222F,0xfde3e5,0x2b2b36,0xffffff,YEL];
for(let x=-36;x<=36;x+=4.6)for(let z=-36;z<=36;z+=4.6){
  const jx=x+(rnd()-.5)*1.2,jz=z+(rnd()-.5)*1.2;
  if(Math.abs(jx+5)<3.6&&jz<3.4)continue; if(Math.abs(jz)<3.6&&Math.abs(jx)<9)continue; if(Math.abs(jx-5)<3.6&&jz>-3.4&&jz<16)continue;
  if(jx>-12&&jx<-1&&jz<-12&&jz>-18)continue;
  const dseg=(ax,az,bx,bz)=>{const dx=bx-ax,dz=bz-az;const tt=Math.max(0,Math.min(1,((jx-ax)*dx+(jz-az)*dz)/(dx*dx+dz*dz)));return Math.hypot(jx-(ax+tt*dx),jz-(az+tt*dz))};
  const near=Math.min(dseg(-5,-10,-5,0),dseg(-5,0,5,0),dseg(5,0,5,10))<9;
  const w=2.4+rnd()*1.4,d=2.4+rnd()*1.4,h=near?1.2+rnd()*1.3:1.6+rnd()*(Math.hypot(jx,jz)<14?4:8);
  const c=pal[Math.floor(rnd()*pal.length)];
  const b=box(w,h,d,M(c),jx,h/2,jz);scene.add(b);
  if(rnd()>.5){scene.add(box(w+.15,.25,d+.15,M(c===0xffffff?DRED:0xffffff),jx,h+.12,jz))}
  if(h>3&&c!==YEL){for(let k=0;k<Math.floor(h-1.2);k++)scene.add(box(w*.6,.22,.05,new THREE.MeshBasicMaterial({color:0xffe9a8}),jx,1.1+k*1.0,jz+d/2+.01,false))}
}
for(let i=0;i<14;i++){const a=[ -8.8,-1.5,2.5,8.8][i%4],zz=-8+i*1.6;const side=(i%2?1:-1);const tx=(zz<2?-5+side*3.4:5+side*3.4);const t=new THREE.Mesh(new THREE.SphereGeometry(.6,10,10),M(0x66b87a));t.position.set(tx,1.2,zz<3?zz:zz-3);t.castShadow=true;scene.add(t);const tr=box(.16,.7,.16,M(0x6b4a3a),tx,.35,zz<3?zz:zz-3);scene.add(tr)}
// الشعار
const tex=new THREE.TextureLoader().load('assets/logo.png',()=>{window.ready3d=true});tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;
const logoMat=new THREE.MeshBasicMaterial({map:tex});
// المطعم
const rest=new THREE.Group();rest.position.set(-5,0,-10.6);
rest.add(box(4.6,3,3.8,M(0xffffff),0,1.5,0),box(4.7,.9,3.9,M(DRED),0,.45,0),box(5.2,.45,4.4,M(DRED),0,3.2,0));
const aw=box(5,.18,1.5,M(RED),0,2.7,2.3);aw.rotation.x=.28;rest.add(aw);
for(let k=-2;k<=2;k++){const s=box(.5,.19,1.52,M(0xffffff),k*1.0,2.7,2.3);s.rotation.x=.28;if(k%2===0)rest.add(s)}
rest.add(box(1.1,1.9,.12,M(DARK),-.9,.95,1.96),box(1.5,1,.1,new THREE.MeshBasicMaterial({color:0xffe9a8}),1.2,1.5,1.96,false));
const sign=new THREE.Mesh(new THREE.BoxGeometry(2.8,2.8,.25),M(0xffffff));sign.position.set(0,5.0,.2);sign.castShadow=true;rest.add(sign);
const face=new THREE.Mesh(new THREE.PlaneGeometry(2.6,2.6),logoMat);face.position.set(0,5.0,.34);rest.add(face);
rest.add(box(.3,1.8,.3,M(DARK),-1,3.9,.2),box(.3,1.8,.3,M(DARK),1,3.9,.2));
const signG=new THREE.Group();[sign,face].forEach(m=>{rest.remove(m);signG.add(m)});signG.position.set(0,0,0);signG.rotation.y=-1.7;rest.add(signG);scene.add(rest);
// البيت
const home=new THREE.Group();home.position.set(5,0,9.4);
home.add(box(3.8,2.6,3.4,M(0xffffff),0,1.3,0));
const roof=new THREE.Mesh(new THREE.ConeGeometry(3.4,1.9,4),M(DRED));roof.rotation.y=Math.PI/4;roof.position.y=3.55;roof.castShadow=true;home.add(roof);
home.add(box(.9,1.7,.12,M(RED),0,.85,-1.75),box(.9,.8,.1,new THREE.MeshBasicMaterial({color:0xffe9a8}),-1.1,1.6,-1.72,false),box(.9,.8,.1,new THREE.MeshBasicMaterial({color:0xffe9a8}),1.1,1.6,-1.72,false),box(1.2,.1,.7,M(YEL),0,.05,-2.1));
scene.add(home);
// دبوس
function mkPin(col){const g=new THREE.Group();const s=new THREE.Mesh(new THREE.SphereGeometry(.55,20,16),new THREE.MeshStandardMaterial({color:col,roughness:.4}));s.position.y=1.4;const c=new THREE.Mesh(new THREE.ConeGeometry(.55,1,20),new THREE.MeshStandardMaterial({color:col,roughness:.4}));c.rotation.x=Math.PI;c.position.y=.6;const h=new THREE.Mesh(new THREE.SphereGeometry(.2,12,10),new THREE.MeshBasicMaterial({color:0xffffff}));h.position.set(0,1.4,.45);g.add(s,c,h);return g}
const pinR=mkPin(RED);pinR.position.set(-5,7.4,-10.6);scene.add(pinR);
const pinH=mkPin(YEL);pinH.position.set(5,5.4,9.4);scene.add(pinH);
const ring=new THREE.Mesh(new THREE.RingGeometry(.9,1.05,48),new THREE.MeshBasicMaterial({color:YEL,transparent:true,side:THREE.DoubleSide}));ring.rotation.x=-Math.PI/2;ring.position.set(5,.1,7.4);scene.add(ring);
// الدراجة
const sco=new THREE.Group();const inner=new THREE.Group();sco.add(inner);
const tire=M(0x15151b),rim=M(0xffffff),red=M(RED,{roughness:.5}),dk=M(DARK);
function wheel(z){const g=new THREE.Group();const t=new THREE.Mesh(new THREE.CylinderGeometry(.4,.4,.24,22),tire);t.rotation.z=Math.PI/2;t.castShadow=true;const r=new THREE.Mesh(new THREE.CylinderGeometry(.22,.22,.26,16),rim);r.rotation.z=Math.PI/2;const sp=box(.28,.06,.06,dk,0,0,0,false);g.add(t,r,sp);g.position.set(0,.4,z);return g}
const wf=wheel(.9),wr=wheel(-.8);inner.add(wf,wr);
inner.add(box(.6,.4,1.7,red,0,.62,-.1),box(.78,.1,1,dk,0,.38,.3),box(.66,.9,.14,red,0,1.0,.92),box(1.1,.09,.09,dk,0,1.42,.8),box(.55,.16,.8,dk,0,.92,-.4));
const hl=new THREE.Mesh(new THREE.SphereGeometry(.14,12,10),new THREE.MeshBasicMaterial({color:0xfff2b0}));hl.position.set(0,1.1,1.0);inner.add(hl);
const cargo=box(.9,.8,.9,red,0,1.5,-1.05);inner.add(cargo);inner.add(box(.94,.1,.94,M(DRED),0,1.92,-1.05));
for(const [x,z,ry] of [[0,-1.51,Math.PI],[.46,-1.05,Math.PI/2],[-.46,-1.05,-Math.PI/2]]){const l=new THREE.Mesh(new THREE.PlaneGeometry(.62,.62),logoMat);l.position.set(x,1.5,z);l.rotation.y=ry;inner.add(l)}
const body=box(.55,.85,.38,M(0xffffff),0,1.45,-.35);body.rotation.x=.18;inner.add(body);
const head=new THREE.Mesh(new THREE.SphereGeometry(.27,16,14),M(0xc68642));head.position.set(0,2.0,-.15);head.castShadow=true;inner.add(head);
const hel=new THREE.Mesh(new THREE.SphereGeometry(.31,16,14,0,Math.PI*2,0,Math.PI/1.7),M(RED));hel.position.set(0,2.04,-.15);hel.castShadow=true;inner.add(hel);
for(const x of [-.32,.32]){const a=box(.13,.13,.7,M(0xffffff),x,1.45,.35);a.rotation.x=.25;inner.add(a);const l=box(.16,.6,.16,dk,x*.7,.75,-.25);l.rotation.x=-.2;inner.add(l)}
sco.scale.setScalar(1.8);scene.add(sco);
const halo=new THREE.Mesh(new THREE.CircleGeometry(1.6,40),new THREE.MeshBasicMaterial({color:0xFFD23D,transparent:true,opacity:.45,depthWrite:false}));halo.rotation.x=-Math.PI/2;scene.add(halo);
// أدوات
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const sm=x=>{x=clamp(x);return x*x*(3-2*x)};
const eb=x=>{x=clamp(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const V=new THREE.Vector3();
window.render3d=function(t){
  // تقدم المسار
  const draw=clamp((t-0.25)/0.7);tube.geometry.setDrawRange(0,Math.floor(draw*200)*36);
  const run=sm((t-0.65)/2.0);const u=clamp(run);
  const p=path.getPointAt(Math.min(u,.9999)),tg=path.getTangentAt(Math.min(u,.9999));
  sco.position.copy(p);sco.rotation.y=Math.atan2(tg.x,tg.z);
  const dist=run*path.getLength();wf.rotation.x=wr.rotation.x=dist/.4;
  inner.rotation.z=-(tg.x-(sco._px||0))*0;sco.position.y=Math.sin(t*30)*.015*(run>0&&run<1?1:0);
  sco.visible=t>0.55;const pop=eb((t-0.55)/0.35);sco.scale.setScalar(1.8*Math.max(0.001,pop));halo.visible=t>0.6;halo.position.set(p.x,.09,p.z);halo.scale.setScalar(Math.max(.001,pop)*(1+.12*Math.sin(t*8)));
  // دبابيس
  pinR.position.y=7.4+Math.sin(t*3)*.25;pinR.scale.setScalar(Math.max(.001,eb((t-0.05)/0.4))*(t>1.0?Math.max(0,1-(t-1.0)/0.3):1));pinR.rotation.y=t*2;
  const pH=eb((t-2.45)/0.45);pinH.scale.setScalar(Math.max(.001,pH));pinH.position.y=5.4+Math.sin(t*5)*.2;pinH.rotation.y=t*2.5;
  const rp=clamp((t-2.55)/0.7);ring.visible=t>2.55;ring.scale.setScalar(1+rp*3.5);ring.material.opacity=1-rp;
  home.position.y=t>2.55?Math.max(0,Math.sin((t-2.55)*14)*.25*Math.exp(-(t-2.55)*5)):0;
  rest.position.y=t<0.9?Math.max(0,Math.sin(t*14)*.0):0;
  // كاميرا درون بعيدة: التفاف ~100° ثم تقريب على البيت
  const k=(x)=>{x=clamp(x);return 0.5-0.5*Math.cos(Math.PI*x)};
  const P=window._camP||(window._camP=new THREE.CatmullRomCurve3([
    new THREE.Vector3(-46,34,-12), new THREE.Vector3(-38,44,-38), new THREE.Vector3(-8,50,-56), new THREE.Vector3(26,42,-44)],false,'centripetal'));
  const Lk=window._camL||(window._camL=new THREE.CatmullRomCurve3([
    new THREE.Vector3(-5,2.4,-10), new THREE.Vector3(-3,0,-3), new THREE.Vector3(1,0,2), new THREE.Vector3(5,1.3,6.8)],false,'centripetal'));
  const s=k(t/3.5);const pos=P.getPointAt(s),look=Lk.getPointAt(s);
  const wT=0.3*Math.sin(Math.PI*clamp((t-0.7)/2.0));look.lerp(new THREE.Vector3(p.x,.5,p.z),wT);
  const shk=t>2.55?Math.exp(-(t-2.55)*8)*.12:0;
  cam.position.set(pos.x+Math.sin(t*70)*shk,pos.y+Math.cos(t*63)*shk,pos.z);cam.lookAt(look);
  cam.fov=20+10*sm((t-0.2)/1.1)-13*sm((t-2.1)/1.3);cam.updateProjectionMatrix();
  renderer.render(scene,cam);
};
