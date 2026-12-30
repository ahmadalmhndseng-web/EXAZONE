// Helpers on top of engine.js: word times, sound cues, painted paper, typed text, falling objects.
// w(n,'word',k)  second at which voice line n says that word (k = 1 for its second time in the line)
const L=[0],WD=window.WORDS||{},RTL=AR.test(JSON.stringify(WD));
// A line may say when it starts (at): then the recording is one piece and keeps its own rests
const GAP=window.GAPS||{};{let p=.3;for(const n of Object.keys(WD).map(Number).sort((a,b)=>a-b)){L[n]=WD[n].at??p+(GAP[n]||0);p=L[n]+WD[n].d+.35}}
const lineEnd=n=>L[n]+WD[n].d;
// a word is found whatever its marks: vowel signs, commas, and the letters that are often written two ways (أ ا، ى ي، ة ه)
const key=s=>s.toLowerCase().replace(/’/g,"'").replace(/[\u064b-\u065f\u0670\u0640]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}']/gu,'');
const w=(n,s,k=0)=>{const h=WD[n].w.filter(q=>key(q[0])===key(s));if(!h[k])throw `line ${n} has no word "${s}" number ${k+1}. Its words: `+WD[n].w.map(q=>q[0]).join(' ');return L[n]+h[k][1]};
// fx(sound, second, loudness, pan)  sounds: pop whoosh click tick key camera
const CUES=[];const fx=(k,t,g=1,pan=0)=>CUES.push([k,+t.toFixed(3),g,pan]);window.CUES=CUES;window.LINES=L;
// Shared helpers for the reels: painted paper, floating cards, falling confetti, conveyor rows.
// canvases are drawn DPR times larger, so painted layers stay sharp in 4K; code still draws in the 1x size
const canvR=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),c);return c};
// (never more than 8192 a side: a larger picture stays empty on many computers)
const canv=(w,h,f)=>{const D=Math.min(DPR,8192/Math.max(w,h));return canvR(Math.round(w*D),Math.round(h*D),(k,c)=>{k.scale(D,D);f(k,c)})};
// paint(w,h,draw) = a texture drawn once the fonts are ready
const paint=(w,h,f)=>{const T={w,h};late.push(()=>{const c=canv(w,h,f);Object.assign(T,mk(c),{cv:c})});return T};
// put(texture,{x,y,w,t,...}) adds a painted layer with the same options as img()
const put=(tx,o)=>{const it={s:cur,tx,dt:null,z:0,rot:0,t:-9,x1:cur.t1,d:.6,pop:.7,turn:0,sh:.42,box:1,sx:-16,sy:24,sb:26,gloss:0,al:1,blur:0,fl:0,ph:items.length*1.7,drift:6,ord:10,tb:4,...o};items.push(it);return it};
const wrap=(k,s,w)=>{const L=[];let l='';for(const q of s.split(' ')){if(l&&k.measureText(l+' '+q).width>w){L.push(l);l=q}else l=l?l+' '+q:q}L.push(l);return L};
const paper=(k,w,h,c='#f6efe2',c2='#e6dac5')=>{const g=k.createLinearGradient(0,0,w,h);g.addColorStop(0,c);g.addColorStop(1,c2);k.fillStyle=g;k.fillRect(0,0,w,h);for(let i=0;i<w*h/900;i++){k.fillStyle=`rgba(90,60,30,${Math.random()*.05})`;k.fillRect(rnd()*w,rnd()*h,1.6,1.6)}};
let _s=7;const rnd=()=>(_s=(_s*16807)%2147483647)/2147483647;Math.random=rnd;
// a paper note: small bold label + large italic line
const note=(label,body,{w=760,fs=104,lc='#e3212b',ink='#161313',bg,bg2,pad=58}={})=>{const m=document.createElement('canvas').getContext('2d');const T={w,h:400};late.push(()=>{const ar=AR.test(body),bf=ar?`700 ${fs*.86}px "Aref Ruqaa"`:`italic ${fs}px IS`,bs=ar?'0px':'-2px';m.font=bf;m.letterSpacing=bs;const L=wrap(m,body,w-2*pad),h=Math.round((label?pad+58:pad*.62)+L.length*fs*(ar?1.2:.98)+pad*.9);Object.assign(T,mk(canv(w,h,k=>{paper(k,w,h,bg,bg2);let y=pad*.55;if(label){k.fillStyle=lc;const al=AR.test(label);k.font=al?'900 40px Tajawal':'900 36px "Inter Display"';k.letterSpacing=al?'0px':'1px';k.textAlign=ar?'right':'left';k.direction=ar?'rtl':'ltr';k.fillText(label,ar?w-pad:pad,pad+34);y=pad+58}k.fillStyle=ink;k.font=bf;k.letterSpacing=bs;k.textAlign=ar?'right':'left';L.forEach((l,i)=>k.fillText(l,ar?w-pad:pad,y+fs*.84+i*fs*(ar?1.2:.98)))})))});return T};
const lineTx=(c,w=1000,h=26)=>paint(w,h,k=>{k.fillStyle=c;k.beginPath();k.roundRect(0,0,w,h,h/2);k.fill()});
// strike or underline that grows from the side where reading begins
const rule=(c,x,y,w,t,o={})=>put(lineTx(c),{x,y,w,t,d:.01,pop:1,sh:0,drift:0,ord:70,ha:o.th?o.th/w:.026,...o,fn:(T,q)=>{const k=out((T-t)/.4);q.w=Math.max(2,w*k);q.ha=(o.th||22)/q.w;q.x=x+(o.rtl??RTL?1:-1)*(w/2-q.w/2)}});
const disc=(c0,c1,o)=>put(paint(900,900,k=>{const g=k.createRadialGradient(560,270,40,450,450,470);g.addColorStop(0,c0);g.addColorStop(1,c1);k.fillStyle=g;k.beginPath();k.arc(450,450,440,0,7);k.fill()}),{sh:0,drift:0,d:1,pop:.5,ord:3,z:-.35,...o});
const hit=(t,t0,k=9)=>t<t0?0:Math.exp(-(t-t0)*k);
// drop(it): falls from above and lands at t0+.38 with a small settle
const drop=(t,t0,h=1500)=>{const k=cl((t-t0)/.38);return -h*(1-k*k)+(k>=1?-16*Math.abs(Math.sin((t-t0-.38)*13))*hit(t,t0+.38,6):0)};
// words('So stop',[t..],o) shorthand
// say(line,'words on screen',{fs,x,y,cls,col}) puts every word up at the moment the voice says it
const say=(n,s,o)=>{const seen={};return text(s.split(' ').map(q=>{const k=key(q);const i=seen[k]=(seen[k]??-1)+1;return[q,w(n,k,i+(o.from||0))]}),o)};
// typed('text',{x,y,fs,t,col}) types itself with a blinking cursor and a key sound per letter
const typed=(s,{x=CX,y,fs,t,col='#1f1c1b',cur:cc='#d5643f',cps=22,x1,cls='h',ord=60})=>{const TT={w:10,h:10};let last=null,c,pad=fs*.3;const ar=AR.test(s),[BL,HT]=room(s),it=put(TT,{x,y:y-fs*BL+fs*HT/2,w:10,t,x1:x1??cur.t1,sh:0,drift:0,ord,pop:1,d:.01,tb:0});
 late.push(()=>{const[wt,fam,ls]=face(cls,s),S=DPR*1.25;meas.font=`${wt} ${fs}px ${fam}`;meas.letterSpacing=ls*fs+'px';const cw=Math.ceil(meas.measureText(s).width+2*pad+fs*.7);c=canvR(Math.ceil(cw*S),Math.ceil(fs*HT*S),()=>{});Object.assign(TT,mk(c));it.w=cw;it.x=x+(ar?-1:1)*fs*.35;
  it.drw=(n,on)=>{const k=c.getContext('2d');k.setTransform(S,0,0,S,0,0);k.clearRect(0,0,9999,999);k.font=`${wt} ${fs}px ${fam}`;k.letterSpacing=ls*fs+'px';k.fillStyle=col;k.textAlign=ar?'right':'left';k.direction=ar?'rtl':'ltr';const X=ar?cw-pad:pad,D=ar?-1:1;k.fillText(s.slice(0,n),X,fs*BL);if(on){k.fillStyle=cc;const e=k.measureText(s.slice(0,n)).width+(n?fs*.05:0);k.fillRect(ar?X-e-fs*.5:X+e,fs*BL,fs*.5,fs*.09)}upd(TT,c)}});
 it.fn=T=>{const u=T-t-.4,n=cl(Math.floor(u*cps),0,s.length),done=u*cps-s.length,on=done<0?(u>0||(T-t)%.4<.25):done<cps&&(done/cps)%.44<.24,key=n+(on?'_':'');if(key!==last){last=key;it.drw(n,on)}};
 for(let i=0;i<s.length;i++)if(s[i]!==' ')fx('key',t+.4+(i+1)/cps,.8);return t+.4+s.length/cps};

// strip(): a flat bar wipes in first, from the side where reading begins, then the words land on it one by one.
// Its middle stands at y-.33*fs whatever the face. It is as high as its letters: joined Arabic letters climb and hang, so their ink is measured.
// max: the strip is made smaller until it is no wider than this
const strip=(ws,o)=>{if(window.CLEAN)return {};const p=o.pad??.26,t0=o.t??ws[0][1]-.16,it=put(lineTxR(o.bg||'#d8321f'),{x:o.x,y:o.y-o.fs*.33,w:10,t:t0,x1:o.x1??cur.t1,ord:(o.ord??50)-1,z:o.z??0,sh:o.sh??.25,sx:-6,sy:10,sb:16,drift:0,d:.01,pop:1,tb:0});
 const to={z:0,drift:0,...o,col:o.col||'#f6ead2'};
 late.push(()=>{const g=o.gap??.24,rtl=ws.some(q=>AR.test(q[0]));let W0=0,up=0,dn=0;for(const[s,,c]of ws){const q={cls:o.cls||'b',fs:o.fs,...c};const[wt,fam,ls]=face(q.cls,s);meas.font=`${wt} ${q.fs}px ${fam}`;meas.letterSpacing=ls*q.fs+'px';meas.wordSpacing=q.fs*.07+'px';const m=meas.measureText(s);W0+=m.width-ls*q.fs+g*o.fs;up=Math.max(up,m.actualBoundingBoxAscent);dn=Math.max(dn,m.actualBoundingBoxDescent)}W0-=g*o.fs;const f=o.max?Math.min(1,o.max/(W0+2*p*o.fs)):1,full=W0*f+2*p*o.fs*f;let hh=o.fs*(o.bh??1.1)*f;
  if(rtl){up=Math.max(up,o.fs*.62);dn=Math.max(dn,o.fs*.2);hh=(up+dn+.26*o.fs*(o.bh??1.1))*f}it.y=o.y-o.fs*.33;to.y=rtl?it.y-(dn-up)*f/2:it.y+o.fs*.33*f;if(f<1)to.max=W0*f;else delete to.max;
  const S=o.al=='l'?o.x-p*o.fs*f:o.al=='r'?o.x-W0*f-p*o.fs*f:o.x-full/2;it.fn=(t,q)=>{const k=out((t-t0)/.42);q.w=Math.max(3,full*k);q.ha=hh/q.w;q.x=rtl?S+full-q.w/2:S+q.w/2}});text(ws,to);return it};
const lineTxR=c=>paint(64,64,k=>{k.fillStyle=c;k.fillRect(0,0,64,64)});
// wds(line,'a few words',{after:second}) -> [[word,second],...] for strip() and text()
const wds=(n,s,o={})=>{let last=o.after!=null?o.after-L[n]:-1;return s.split(' ').map(q=>{const h=WD[n].w.find(e=>key(e[0])===key(q)&&e[1]>last);if(!h)throw `line ${n}: "${q}" is not said after ${last}. Its words: `+WD[n].w.map(q=>q[0]).join(' ');last=h[1];return[q,L[n]+h[1]-.04]})};
