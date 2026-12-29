// A tiny sample that needs no photos and no voice files: two lines, two scenes, about six seconds.
// It shows the pattern every scene follows. Swap the painted ball for img('your-photo', {...}).
const INK='#1f1c1b',CR='#fbf4e8',SAF='#f6b01e',END=lineEnd(2)+1.2;
const g1={g0:'#fbc23c',g1:'#ee9d0f'},g2={g0:'#36302d',g1:'#1b1918'};      // one main colour per scene, light centre and darker edge
const cut1=L[2]-.25;                                                       // the scene changes just before line 2 starts

// ---- scene 1: "Pick one thing."
use(scene(0,cut1-.2,{...g1,cam:[[-.3,0,50,1.15,0],[1.3,0,0,1,0],[3.4,0,-12,1.04,0]]}));   // the camera settles, then keeps creeping
say(1,'Pick',{fs:96,x:540,y:420,col:INK});fx('pop',w(1,'pick'));
say(1,'one thing',{cls:'i',fs:262,x:540,y:700,col:INK,d:.7,ord:4,z:-.3});fx('click',w(1,'one'));   // ord 4 + z -.3 = behind the object
const tB=w(1,'thing')-.38;                                                 // it falls for .38 s, so it lands on the word
disc('#fffaf0','#c9a56a',{x:540,y:1220,w:560,t:tB,d:.01,pop:1,ord:10,z:.1,sh:.45,sx:-24,sy:40,sb:60,box:0,fn:(t,o)=>{o.y+=drop(t,tB)}});
fx('whoosh',tB);fx('click',tB+.38,1.4);

// ---- scene 2: "And put the rest away."
use(scene(cut1,END+1,{...g2,cam:[[cut1-.1,0,50,1.15,0],[cut1+1.3,0,0,1,0],[END,0,-12,1.05,0]]}));fx('whoosh',cut1);
say(2,'And put the rest',{fs:92,x:540,y:420,col:CR});fx('pop',w(2,'and'));
say(2,'away.',{cls:'i',fs:420,x:540,y:760,col:SAF,d:.7,ord:4,z:-.3});fx('click',w(2,'away'));
[['LATER','reply to emails',300,1120,-.09],['LATER','clean the desk',760,1290,.07],['LATER','check the news',380,1500,.04]].forEach(([a,b,x,y,r],i)=>{
  const t=w(2,'put')+i*.28,go=w(2,'away')+i*.12;                           // notes pop in one by one, then fly off on "away"
  put(note(a,b,{w:640,fs:104,lc:'#d5643f'}),{x,y,w:460,rot:r,r0:r*5,t,pop:.5,ord:12+i,fn:(T,o)=>{const k=cl((T-go)/.7);o.x+=(i%2?1:-1)*1100*k*k;o.rot+=k*(i%2?.6:-.6)}});
  fx('pop',t,.9,i%2?.4:-.4);fx('whoosh',go,.7,i%2?.5:-.5)});
start(END);
