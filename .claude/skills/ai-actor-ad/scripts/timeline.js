// Timeline v2: talking-actor shots (s1, s2) are transparent holes; ffmpeg composites the lip-synced video underneath.
const D=15, tl=gsap.timeline({paused:true}); window.tl=tl; window.DUR=D;
document.getElementById('grain').style.display='none';   // grain added in ffmpeg so it also covers the video
const S=id=>'#'+id;
const W={s1:[0,4.1],s2:[4.1,7.4],route:[7.4,9.9],s6:[9.9,11.4],cta:[11.4,D]};
window.SCENES=W;
for(const [id,[a,b]] of Object.entries(W)){
  tl.set(S(id),{opacity:1},a); if(b<D) tl.set(S(id),{opacity:0},b);
  if(a>0){
    if(!document.querySelector(S(id)).classList.contains('hole'))
      tl.fromTo(S(id),{scale:1.12,filter:'blur(14px)'},{scale:1,filter:'blur(0px)',duration:.32,ease:'expo.out',immediateRender:false},a);
    tl.fromTo('#flash',{opacity:.55},{opacity:0,duration:.22,ease:'power2.out',immediateRender:false},a);
  }
}
tl.fromTo('#s6 .photo',{scale:1.04,x:30},{scale:1.14,x:-20,duration:1.5,ease:'none'},9.9);
function line(sel,t){tl.fromTo(sel,{y:60,opacity:0,scale:.9},{y:0,opacity:1,scale:1,duration:.36,ease:'back.out(2)',immediateRender:false},t); tl.set(sel,{opacity:0},0);}
// Ali, line 1
line('#c1a',0.08); line('#c1b',2.0);
tl.fromTo('#c1b .chip',{rotation:-6},{rotation:0,duration:.5,ease:'elastic.out(1,.4)',immediateRender:false},2.0);
// Ali, line 2
line('#c2a',4.2); line('#c2b',5.7);
tl.set('#ripple',{left:750,top:1100,opacity:0},0);
tl.fromTo('#ripple',{scale:.3,opacity:.9},{scale:2.2,opacity:0,duration:.55,ease:'power2.out',immediateRender:false},5.9);
tl.set('#toast',{opacity:0},0);
tl.fromTo('#toast',{y:-140,opacity:0},{y:0,opacity:1,duration:.45,ease:'back.out(1.8)',immediateRender:false},6.25);
tl.set('#bug',{opacity:0},0);
tl.fromTo('#bug',{opacity:0,x:40},{opacity:1,x:0,duration:.4,ease:'power3.out',immediateRender:false},4.2);
tl.to('#bug',{opacity:0,duration:.2},11.25);
// route
const P=document.getElementById('pathFill'), L=P.getTotalLength();
gsap.set(P,{strokeDasharray:L,strokeDashoffset:L});
tl.fromTo('#pinA',{scale:0,transformOrigin:'50% 50%'},{scale:1,duration:.35,ease:'back.out(2.5)',immediateRender:false},7.45);
tl.fromTo('#pinB',{scale:0,transformOrigin:'50% 50%'},{scale:1,duration:.35,ease:'back.out(2.5)',immediateRender:false},7.6);
const prog={p:0}, bike=document.getElementById('bike');
tl.to(prog,{p:1,duration:1.9,ease:'power1.inOut',onUpdate:()=>{
  P.style.strokeDashoffset=L*(1-prog.p); const q=P.getPointAtLength(L*prog.p), q2=P.getPointAtLength(Math.min(L,L*prog.p+4));
  const ang=Math.atan2(q2.y-q.y,q2.x-q.x)*180/Math.PI; bike.setAttribute('transform',`translate(${q.x} ${q.y-36}) rotate(${Math.max(-25,Math.min(25,ang-40))})`);}},7.6);
tl.fromTo('#route svg',{scale:1},{scale:1.08,transformOrigin:'60% 60%',duration:2.5,ease:'none'},7.4);
tl.to('#pinB',{scale:1.35,duration:.18,yoyo:true,repeat:1,ease:'power2.out'},9.5);
line('#c3a',7.5); line('#c3b',8.95);
// friends
line('#c4a',10.0); line('#c4b',10.9);
tl.fromTo('#c4b .chip',{scale:.6},{scale:1,duration:.5,ease:'elastic.out(1,.45)',immediateRender:false},10.9);
// CTA
tl.fromTo('#cta .rays',{rotation:0},{rotation:40,duration:3.6,ease:'none'},11.4);
tl.fromTo('#cta .app',{scale:0,rotation:-20},{scale:1,rotation:0,duration:.6,ease:'back.out(2.2)'},11.45);
tl.fromTo('#cta .name',{y:80,opacity:0},{y:0,opacity:1,duration:.45,ease:'back.out(2)'},11.6);
tl.fromTo('#cta .tag',{y:50,opacity:0},{y:0,opacity:1,duration:.4,ease:'power3.out'},12.25);
tl.fromTo('#cta .btn',{scale:0,opacity:0},{scale:1,opacity:1,duration:.5,ease:'back.out(2.4)'},13.25);
tl.fromTo('#cta .stores',{opacity:0},{opacity:1,duration:.4},13.5);
tl.fromTo('#cta .hand',{opacity:0,x:120,y:120},{opacity:1,x:0,y:0,duration:.4,ease:'power3.out'},13.7);
tl.to('#cta .hand',{scale:.85,duration:.12,yoyo:true,repeat:1},14.15);
tl.to('#cta .btn',{scale:.94,duration:.12,yoyo:true,repeat:1},14.15);
window.seek=t=>{tl.time(t)};
window.ready=true; window.seek(0);
