import fs from 'fs';
const SR=44100, DUR=15.5, N=Math.floor(SR*DUR), L=new Float32Array(N), Rr=new Float32Array(N);
let seed=7; const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647*2-1;};
const add=(t,fn,len,g=1,pan=0)=>{const i0=Math.floor(t*SR);for(let i=0;i<len*SR&&i0+i<N;i++){const v=fn(i/SR,i)*g;L[i0+i]+=v*(1-Math.max(0,pan));Rr[i0+i]+=v*(1+Math.min(0,pan));}};
const kick=(t,g=1)=>add(t,(x)=>Math.sin(2*Math.PI*(48*x+ 90*(1-Math.exp(-x*30))/30*0+ 70*Math.exp(-x*25)*0.0)+ (1-Math.exp(-x*28))*0 ) * 0 + Math.sin(2*Math.PI*(45*x+ (110/30)*(1-Math.exp(-30*x))))*Math.exp(-x*9),.35,g);
const hat=(t,g=.3)=>add(t,(x)=>rnd()*Math.exp(-x*60),.08,g);
const snare=(t,g=.5)=>add(t,(x)=>(rnd()*.8+Math.sin(2*Math.PI*190*x)*.4)*Math.exp(-x*18),.25,g);
const bass=(t,f,len,g=.35)=>add(t,(x)=>{const e=Math.min(1,x*80)*Math.exp(-x*3.5);return (Math.sin(2*Math.PI*f*x)+.4*Math.sin(2*Math.PI*f*2*x)*0.5)*e;},len,g);
const stab=(t,fs,len=.3,g=.12)=>fs.forEach(f=>add(t,(x)=>{const e=Math.min(1,x*200)*Math.exp(-x*7);return (((x*f)%1)*2-1)*e;},len,g));
const whoosh=(t,len=.5,g=.35,up=true)=>add(t,(x,i)=>{const u=x/len;const e=up?Math.pow(u,2):Math.pow(1-u,2);return rnd()*e*Math.sin(Math.PI*Math.min(1,u*1.0))*1.0;},len,g);
const riser=(t,len,g=.3)=>{let lp=0;add(t,(x)=>{const u=x/len;lp+=(rnd()-lp)*(0.02+0.6*u*u);return lp*u*u*3+Math.sin(2*Math.PI*(200+1400*u*u)*x)*0.15*u;},len,g);};
const pop=(t,f=700,g=.4)=>add(t,(x)=>Math.sin(2*Math.PI*(f*(1+2*Math.exp(-x*50)))*x)*Math.exp(-x*22),.15,g);
const beep=(t,g=.3)=>add(t,(x)=>(Math.sin(2*Math.PI*1760*x)>0?1:-1)*(x<.09?1:0)*.5,.1,g);
const honk=(t,g=.3)=>[0,.22].forEach((o,i)=>add(t+o,(x)=>{const f=i?420:350;return ((Math.sin(2*Math.PI*f*x)>0?1:-1)*.4+Math.sin(2*Math.PI*f*1.5*x)*.3)*Math.min(1,x*60)*Math.exp(-x*3)*(x<.18?1:0);},.2,g));
const ding=(t,f=1568,g=.3)=>add(t,(x)=>(Math.sin(2*Math.PI*f*x)+.5*Math.sin(2*Math.PI*f*2.01*x)+.3*Math.sin(2*Math.PI*f*3.02*x))*Math.exp(-x*3.5),1.5,g);
const B=0.5;
// intro: alarm beeps 0.5-1.3
for(let i=0;i<8;i++)beep(.5+i*.1+(i>3?.05:0),.28);
whoosh(1.0,.4,.3);
// bed: soft low pad 0-2
add(0,(x)=>Math.sin(2*Math.PI*55*x)*.25*Math.min(1,x),2,.5);
// 2.0-3.5 jam: kick on beats, hat offbeats, bass
const bn=[55,55,65.4,49];
for(let b=4;b<16;b++){const t=b*B; if(b<7.5*2){ } }
for(let t=2;t<7;t+=B){kick(t,.7); }
for(let t=2.25;t<7;t+=B)hat(t,.18);
for(let t=2,i=0;t<7;t+=B,i++)bass(t+.25,bn[i%4]*1,.4,.28);
whoosh(2,.5,.3); honk(3.1,.18); honk(3.9,.14); whoosh(3.5,.4,.3);
// 5.0 arrival
whoosh(4.7,.35,.35); pop(5.8,500,.3); ding(5.85,1175,.12); whoosh(5.9,.3,.25);
// 6.0-7.5 panels pop
[6,6.25,6.5,6.75].forEach((t,i)=>pop(t,520+i*120,.4)); snare(7.0,.4);snare(7.25,.45);
riser(6.0,1.5,.35);
// dip at 7.25-7.5 handled by sidechain-ish: nothing placed 7.25-7.5 except the riser end
// 7.5-10.5 drop
for(let t=7.5;t<10.5;t+=B){kick(t,1.0);}
for(let t=7.75;t<10.5;t+=B)hat(t,.3);
for(let t=8;t<10.5;t+=1)snare(t,.5);
const pat=[55,55,82.4,73.4,55,55,98,82.4,65.4,65.4,98,82.4];
for(let i=0;i<12;i++)bass(7.5+i*.25,pat[i],.25,.38);
for(let i=0;i<6;i++)stab(7.5+i*B,[220,277.2,329.6],.35,.1);
snare(10.25,.4);
// 10.5-12 recap: lighter
for(let t=10.5;t<12;t+=B){kick(t,.7);} for(let t=10.75;t<12;t+=B)hat(t,.2);
for(let i=0;i<5;i++)pop(10.5+i*.18,800+i*140,.25); ding(10.7,1318,.14); ding(11.2,1568,.14);
for(let i=0;i<6;i++)bass(10.5+i*.25,[65.4,65.4,73.4,82.4,73.4,65.4][i],.25,.3);
// 12-13 drive away
riser(11.6,.9,.3); whoosh(12.0,.8,.35,false); kick(12,.8);kick(12.5,.8); hat(12.25,.2);hat(12.75,.2);
// 13+ end card
kick(13,1.1); add(13,(x)=>Math.sin(2*Math.PI*40*x)*Math.exp(-x*3),1.2,.5); stab(13,[261.6,329.6,392],.9,.12);
pop(13.1,420,.45); ding(13.5,1568,.18); ding(14.0,2093,.16);
for(let i=0;i<14;i++)add(13.7+i*(0.9/14),(x)=>Math.sin(2*Math.PI*2400*x)*Math.exp(-x*80),.03,.12); // typing ticks
// fade out last 0.4s of 15s then pad to 15.0
const out=new Int16Array(Math.floor(SR*15)*2);
for(let i=0;i<out.length/2;i++){const t=i/SR;let g=t>14.55?Math.max(0,(15-t)/.45):1; const fi=t<.05?t/.05:1;
 let l=Math.tanh(L[i]*.9)*g*fi, r=Math.tanh(Rr[i]*.9)*g*fi; out[i*2]=l*32000; out[i*2+1]=r*32000;}
const hdr=Buffer.alloc(44),dl=out.length*2;hdr.write('RIFF',0);hdr.writeUInt32LE(36+dl,4);hdr.write('WAVEfmt ',8);hdr.writeUInt32LE(16,16);hdr.writeUInt16LE(1,20);hdr.writeUInt16LE(2,22);hdr.writeUInt32LE(SR,24);hdr.writeUInt32LE(SR*4,28);hdr.writeUInt16LE(4,32);hdr.writeUInt16LE(16,34);hdr.write('data',36);hdr.writeUInt32LE(dl,40);
fs.writeFileSync('raw.wav',Buffer.concat([hdr,Buffer.from(out.buffer)]));
