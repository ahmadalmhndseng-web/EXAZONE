#!/usr/bin/env python3
"""Rhythm made for one film: a library track cut to its scenes, with kick, snare, percussion, bass, build-ups, drops, hits and an
ending composed on its moments.

  beat.py analyse TRACK [...]            tempo, first downbeat, drop, key, how hard the beat hits (a file or a name from the library)
  beat.py score   score.json out.wav     compose and mix; also writes out.cues.json (kicks and hits in seconds) for the picture
  beat.py check   score.json out.wav     are the hits where they should be, is there a beat, loudness, distance under the voice
  beat.py mux     film.mp4 out.wav film-music.mp4     put it under a film (replaces its sound; give the voice in the score)

Needs numpy and ffmpeg. The form of score.json: references/score.md"""
import json,re,subprocess,sys,wave;from pathlib import Path;import numpy as np
SR=48000;HERE=Path(__file__).resolve().parent
LIBS=[p/'ai-video-library' for p in HERE.parents]+[HERE.parents[1]/'ai-video-library'];LIB=next((p for p in LIBS if p.is_dir()),None)
# one bar of 16 steps a row; . nothing, 1-9 loudness. A and B take turns, energy adds the later rows
STYLE={
 'social':   dict(bpm=(96,118),kick=('9..4..7...9.....','9..4..7..59..4..'),snare='....9.......9..3',hat='5.3.5.3.5.3.5.36',perc='..4..4....4..4..',bass='9..5..7...8...4.',swing=.12,snr='clap',tone='pluck',bed=.9),
 'luxury':   dict(bpm=(88,112),kick=('9.......7.3.....','9.......7..4....'),snare='........8.......',hat='..4...4...4...4.',perc='3..3..3...3..3..',bass='9......5..7.....',swing=.06,snr='rim',tone='pad',bed=1.0),
 'tech':     dict(bpm=(108,128),kick=('9...8...9...8...','9...8...9...8.4.'),snare='....9.......9...',hat='3.7.3.7.3.7.3.75',perc='.3..3..3.3..3..3',bass='9.45..5.9.45..5.',swing=0,snr='snare',tone='saw',bed=.85),
 'sports':   dict(bpm=(96,150),kick=('9..7....9.7.....','9..7..5.9.7...6.'),snare='....9.......9.46',hat='6.4.6.4464.6.446',perc='7..5..7.5.7..5.7',bass='9..7....9.7...5.',swing=0,snr='snare',tone='saw',bed=.8),
 'food':     dict(bpm=(100,120),kick=('9.....6.9.......','9.....6.9..5....'),snare='....8.......8.3.',hat='4.6.4.6.4.6.4.64',perc='6..6..6.5..6..5.',bass='9..6..7.8..6..5.',swing=.16,snr='clap',tone='pluck',bed=.95),
 'cinematic':dict(bpm=(80,110),kick=('9.....5.8.......','9.....5.8...6.7.'),snare='........9.......',hat='3...3...3...3...',perc='8..6..7.8..6.767',bass='9.......8.......',swing=0,snr='snare',tone='brass',bed=1.0)}
# ---------- files and measuring
def load(p,ss=0,d=None,tempo=1):
    c=['ffmpeg','-v','error','-ss',str(ss)]+(['-t',str(d)] if d else[])+['-i',str(p)]+(['-af',f'atempo={tempo:.6f}'] if abs(tempo-1)>1e-4 else[])+['-f','f32le','-ac','2','-ar',str(SR),'-'];return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float)
def find(name,base=None):
    for f in([Path(base)/name] if base else[])+[Path(name)]+([LIB/f'library/music/{name}.mp3'] if LIB else[])+[HERE.parent/f'assets/sound/{name}.mp3']:
        if f.is_file():return f
    if LIB:
        r=subprocess.run([sys.executable,str(LIB/'scripts/avl.py'),'fetch',f'mus-{name}'],capture_output=True,text=True);f=LIB/f'library/music/{name}.mp3'
        if f.is_file():return f
        sys.exit(f'{name}: {(r.stdout+r.stderr)[-400:]}')
    sys.exit(f'no track {name}; put the file beside the score')
def band(x,lo,hi):
    n=len(x);F=np.fft.rfft(x,axis=0);f=np.fft.rfftfreq(n,1/SR);g=1/(1+(lo/np.maximum(f,1e-3))**6)/(1+(f/hi)**6);return np.fft.irfft(F*(g[:,None] if x.ndim>1 else g),n,axis=0)
def flux(x,hop=240,win=1024):
    "how much new sound there is, 200 times a second"
    m=x.mean(1) if x.ndim>1 else x;n=max(0,(len(m)-win)//hop);w=np.hanning(win);o=np.zeros(n+1);prev=None
    for a in range(0,n,4096):
        k=np.arange(a,min(n,a+4096));S=np.log1p(200*abs(np.fft.rfft(m[k[:,None]*hop+np.arange(win)]*w,axis=1))/win);P=np.vstack([S[:1] if prev is None else prev,S[:-1]]);o[k]=np.maximum(0,S-P).sum(1);prev=S[-1:]
    return o
def analyse(p,lo=70,hi=150):
    x=load(p);e=flux(x);e=e-np.convolve(e,np.ones(80)/80,'same');e=np.maximum(e,0);r=200;off=.0107 # middle of the window
    L=min(len(e),r*120);e0=e[:L];F=abs(np.fft.rfft(e0,2*len(e0)))**2;ac=np.fft.irfft(F)[:r*4]
    def sc(b):
        q=60/b*r;return sum(np.interp(q*k,np.arange(len(ac)),ac)/k**.3 for k in(1,2,4))*np.exp(-.5*(np.log2(b/106)/.55)**2)
    B=np.arange(lo,hi,.25);b=B[np.argmax([sc(v) for v in B])]
    def comb(b):
        q=60/b*r;ph=np.arange(0,q,1.);k=np.arange(int((len(e)-q)/q));v=[np.interp(a+k*q,np.arange(len(e)),e).mean() for a in ph];i=int(np.argmax(v));return v[i],ph[i]
    fine=np.arange(b-1.2,b+1.2,.02);v=[comb(f) for f in fine];i=int(np.argmax([a[0] for a in v]));b=float(fine[i])
    if abs(b-round(b))<=.06:b=float(round(b))
    ph=comb(b)[1]/r+off;q=60/b;lowb=band(x,30,140).mean(1);n=int((len(x)/SR-ph)/q)
    en=np.array([np.sqrt((lowb[int((ph+k*q)*SR):int((ph+k*q+.12)*SR)]**2).mean()) for k in range(n)]);full=np.array([np.sqrt((x[int((ph+k*q)*SR):int((ph+(k+1)*q)*SR)]**2).mean()) for k in range(n)])
    loud=full>np.median(full)*.7;J=np.array([max(0,full[k:k+4].mean()-full[max(0,k-4):k].mean()) if k>1 else 0 for k in range(n)])**2 # new parts of a track come in on a first beat
    hi=band(x,1500,9000).mean(1);cl=np.array([np.sqrt((hi[int((ph+k*q)*SR):int((ph+k*q+.1)*SR)]**2).mean()) for k in range(n)]);w=np.array([cl[j::4][loud[j::4]].mean() if loud[j::4].any() else 0 for j in range(4)]);c2=(w[[1,3]].sum()-w[[0,2]].sum())/w.sum() # a clap on two and four
    w2=np.array([J[j::4].max() for j in range(4)]);w1=np.array([en[j::4][loud[j::4]].mean() if loud[j::4].any() else 0 for j in range(4)]);SC=w2/max(1e-12,w2.max())+.8*w1/w1.max()+1.5*c2*np.array([1,-1,1,-1]);d=int(np.argmax(SC))
    fb=known(p)
    if fb is not None:d=min(range(4),key=lambda j:abs((ph+j*q-fb+2*q)%(4*q)-2*q)) # measured by hand in the library's list
    bars=full[d:][:(n-d)//4*4].reshape(-1,4).mean(1);top=np.percentile(bars,85);drop=next((i for i in range(len(bars)) if bars[i:i+4].mean()>.85*top and(i==0 or bars[i]>1.25*bars[i-1])),int(np.argmax(bars>.8*top)))
    fl=e[int(ph*r):];k=int(q*r);P=fl[:len(fl)//k*k].reshape(-1,k).mean(0);punch=P.max()/(P.mean()+1e-9);lows=np.sqrt((lowb**2).mean()/(x**2).mean())
    return dict(file=str(p),bpm=round(b,2),downbeat=round(ph+d*q,3),drop=round(ph+(d+4*drop)*q,3),bar=round(4*q,3),length=round(len(x)/SR,1),key=key(x[int((ph+(d+4*drop)*q)*SR):][:SR*40]),bass=round(float(lows),2),punch=round(float(punch),1),bars=[round(float(v/top),2) for v in bars])
def known(p):
    f=LIB and LIB/'library/music/manifest.json'
    if not f or not f.is_file():return None
    m=json.loads(f.read_text('utf-8')).get(f'music/{Path(p).name}') or {};g=re.search(r'first beat at ([\d.]+) s',str(m.get('prompt')));return float(g[1]) if g else None
NOTE='C C# D D# E F F# G G# A A# B'.split()
def chroma(x,lo=55,hi=1800):
    m=x.mean(1);n=2**int(np.ceil(np.log2(max(len(m),SR))));F=abs(np.fft.rfft(m*np.hanning(len(m)),n));f=np.fft.rfftfreq(n,1/SR);k=(f>lo)&(f<hi);c=np.zeros(12);np.add.at(c,np.round(12*np.log2(f[k]/440)+69).astype(int)%12,F[k]**2);return c/(c.sum()+1e-12)
def key(x):
    M=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]);m=np.array([6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17]);c=np.sqrt(chroma(x));s=[(np.corrcoef(c,np.roll(t,i))[0,1],NOTE[i]+q) for i in range(12) for t,q in((M,''),(m,'m'))];return max(s)[1]
def bassnote(x):
    "pitch class of the track's own bass, or None when it is not clear"
    c=chroma(x,40,190);i=int(np.argmax(c));return i if c[i]>.34 else None
# ---------- instruments
rng=np.random.default_rng(7);T=lambda d:np.arange(int(d*SR))/SR
def noise(d,lo,hi):return band(rng.standard_normal(int(d*SR)),lo,hi)
def sweep(d,a,b,k):t=T(d);return np.sin(2*np.pi*np.cumsum(b+(a-b)*np.exp(-t*k))/SR)
norm=lambda x:x/max(1e-9,abs(x).max())
def verb(x,d=1.4,mix=.25,lo=250):
    i=noise(d,lo,7000)*np.exp(-T(d)*5/d);n=len(x)+len(i);y=np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(i,n),n);y*=mix/max(1e-9,abs(y).max());y[:len(x)]+=x*(1-mix*.4);return y
def kit(style):
    st=STYLE[style];K={};t=T(.34);K['kick']=norm(np.tanh(2.2*(sweep(.34,190 if style!='luxury' else 130,47,38)*np.exp(-t*9)))+.35*noise(.34,1800,9000)*np.exp(-t*260))
    t=T(.26);sn=.55*np.sin(2*np.pi*188*t)*np.exp(-t*26)+.3*np.sin(2*np.pi*331*t)*np.exp(-t*34)+.9*norm(noise(.26,900,9500))*np.exp(-t*19)
    cl=norm(noise(.26,800,6500))*sum(np.exp(-np.maximum(0,t-a)*(150 if a<.03 else 20))*(t>=a) for a in(0,.011,.022,.033));rim=(np.sin(2*np.pi*1720*t)+.6*np.sin(2*np.pi*820*t))*np.exp(-t*85)
    K['snare']=verb(norm({'snare':sn,'clap':.55*norm(cl)+.5*norm(sn),'rim':rim+.35*norm(cl)}[st['snr']]),.5,.22)
    t=T(.05);K['hat']=norm(noise(.05,7500,17000)*np.exp(-t*95));t=T(.3);K['open']=norm(noise(.3,7000,16000)*np.exp(-t*13))
    t=T(.3)
    if style in('sports','cinematic'):K['perc']=norm(sweep(.5,150,72,16)*np.exp(-T(.5)*9)+.25*noise(.5,300,2500)*np.exp(-T(.5)*30))
    elif style=='food':K['perc']=norm(np.sin(2*np.pi*640*t)*np.exp(-t*38)+.35*np.sin(2*np.pi*1710*t)*np.exp(-t*60))
    elif style=='tech':K['perc']=norm(sweep(.12,2400,500,60)*np.exp(-T(.12)*45))
    else:K['perc']=norm(noise(.3,2200,5200)*np.exp(-t*65)+.5*np.sin(2*np.pi*1150*t)*np.exp(-t*80))
    t=T(.45);K['tom']=norm(sweep(.45,210,88,14)*np.exp(-t*8)+.2*noise(.45,200,1800)*np.exp(-t*40))
    t=T(1.5);K['boom']=norm(np.tanh(1.8*sweep(1.5,125,44,9)*np.exp(-t*3.6)));t=T(2.2);K['crash']=norm(noise(2.2,2600,15000)*np.exp(-t*2.6)+.5*noise(2.2,300,2200)*np.exp(-t*7));t=T(.5);K['crack']=verb(norm(noise(.5,120,6000)*np.exp(-t*17)),1.5,.5)
    return K
hz=lambda pc,octv:440*2**((pc+12*(octv+1)-69)/12)
def sub(pc,d):
    f=hz(pc,1);f=f*2 if f<41 else f;t=T(d);e=np.minimum(1,t/.006)*np.exp(-t*1.3)*np.minimum(1,(d-t)/.03);return np.tanh(1.9*np.sin(2*np.pi*f*t)*e+.35*np.sin(4*np.pi*f*t)*e*np.exp(-t*5))*.8
def stab(pc,minor,d,tone):
    "minor None: root and fifth only, which fit over any track in the key"
    t=T(d);o=np.zeros(len(t))
    for s in(0,7,12,19) if minor is None else(0,3 if minor else 4,7,12):
        f=hz(pc,3)*2**(s/12)
        if tone=='pluck':o+=sum(np.sin(2*np.pi*f*h*t)/h**1.4*np.exp(-t*(5+3*h)) for h in range(1,6))
        elif tone=='pad':o+=sum(np.sin(2*np.pi*f*h*t+h)/h**2 for h in(1,2,3))*np.exp(-t*2.2)*np.minimum(1,t/.02)
        else:o+=sum(np.sin(2*np.pi*f*h*t*(1+c))/h*np.exp(-t*h*(.6 if tone=='brass' else 1.1)) for h in range(1,12) for c in(-.003,.003))*np.exp(-t*(2.2 if tone=='brass' else 4))*np.minimum(1,t/(.02 if tone=='brass' else .004))
    return verb(norm(o*np.minimum(1,(d-t)/.02)),1.0,.3)
def riser(d):
    t=T(d);u=t/d;n=rng.standard_normal(len(t));o=np.zeros(len(t));E=[300,700,1500,3000,6000,12000]
    for i in range(5):o+=band(n,E[i],E[i+1])*np.clip(u*5-i*.8,0,1)/(1+i*.3)
    return norm(norm(o)*u**2+.25*np.sin(2*np.pi*np.cumsum(180*2**(2*u))/SR)*u**2)
# ---------- the plan of the drums, without sound: also what the picture follows
def num(c):return 0 if c=='.' else int(c)/9
def cues(s):
    "-> events (kind, beat, loudness) and hits (beat, power) for the whole film"
    st=STYLE[s['style']];ev=[];H=[];S=s['sections'];end=s.get('end');total=S[-1]['at']+S[-1]['beats']
    for i,c in enumerate(S):
        a,n,en=c['at'],c['beats'],c.get('energy',2);bl=c.get('build');stop=[c['break']] if c.get('break') else[]
        if bl:stop.append([bl[1],n])
        out=lambda b:any(x<=b<y for x,y in stop) or end is not None and a+b>=end-1.01 # the last three hits stand alone
        H+=[(round(a+b,4),p) for b,p in c.get('hits',[])]
        for k in range(int(n*4)):
            b=k/4;j=k%16;v=(k//16+i)%2;w=b+(st['swing']/4*(k%2))
            if out(b):continue
            inb=bl and b>=bl[0];last=b>=n-1 and not bl and n>=4 and i<len(S)-1
            half=c.get('half');kk=num(st['kick'][v][j]) if not half else(1 if j==0 else 0);ss=num(st['snare'][j]) if not half else(.9 if j==8 else 0)
            if inb:kk=ss=0
            if kk and(en>=1 or kk>.7):ev.append(('kick',a+w,kk))
            if ss and en>=2 and not last:ev.append(('snare',a+w,ss))
            h=num(st['hat'][j])
            if h and en>=1:ev.append(('hat',a+w,h*(.75 if en<3 else 1)))
            if en>=3 and j%8==6:ev.append(('open',a+w,.6))
            pp=num(st['perc'][j])
            if pp and en>=2 and not inb:ev.append(('perc',a+w,pp*(.6+.2*(en-2))))
            bb=num(st['bass'][j])
            if bb and en>=1.5 and not inb:ev.append(('bass',a+w,bb))
            if last:ev.append((('tom' if k%4 in(1,2) else 'snare') if st['snr']!='rim' else 'perc',a+w,.5+.12*(k%4)))
        if bl: # the build-up: a roll that gets twice as dense, twice, and a rising noise, then a gap of silence
            x,y=bl;L=y-x;ev.append(('riser',a+x,L));t=0
            while t<L-1e-6:ev.append(('roll',a+x+t,.25+.6*t/L));t+=.5 if t<L*.4 else .25 if t<L*.75 else .125
    if end is not None:H+=[(end-1,2),(end-.5,2),(end,3)]
    return sorted(ev,key=lambda e:e[1]),sorted(set(H)),total
def write(x,f):
    w=wave.open(str(f),'wb');w.setparams((2,2,SR,0,'NONE',''));w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());w.close()
def level(f):
    o=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(f),'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,text=True).stderr;g=lambda k:float(re.findall(k+r':\s+(-?[\d.]+|-inf)',o)[-1]);return g('I'),g('Peak')
def master(x,out,lufs=-14,ceil=-3):
    "to the loudness of social media, without squashing: softly rounded peaks, then a limiter; AAC adds up to 2 dB of peak"
    out=Path(out);t=out.with_suffix('.tmp.wav');x=x/max(1e-9,abs(x).max())*.9
    for _ in range(3):
        write(x,t);g=10**((lufs-level(t)[0])/20);x=x*g;k=abs(x)>.7;x[k]=np.sign(x[k])*(.7+.3*np.tanh((abs(x[k])-.7)/.3))
    write(x,t);subprocess.run(['ffmpeg','-v','error','-y','-i',str(t),'-af',f'aresample=192000,alimiter=limit={10**(ceil/20):.4f}:attack=2:release=60:level=0,aresample={SR}','-c:a','pcm_s16le',str(out)],check=True);t.unlink()
def envelope(x,att,rel):
    "level, 200 a second, quick up and slow down"
    h=240;n=len(x)//h;p=np.sqrt((x[:n*h].reshape(n,-1)**2).mean(1));o=np.zeros(n);v=0;a,r=1-np.exp(-1/(att*200)),1-np.exp(-1/(rel*200))
    for i,q in enumerate(p):v+=(q-v)*(a if q>v else r);o[i]=v
    return o
up=lambda e,n:np.interp(np.arange(n)/240,np.arange(len(e))+.5,e)
def compose(s,base=None):
    "-> (music, voice or None, info), before the last mix"
    st=STYLE[s['style']];B=60/s['bpm'];ev,H,total=cues(s);N=int(s.get('length',total*B)*SR);M=N+3*SR;bed=np.zeros((M,2));dr=np.zeros((M,2));lo=np.zeros(M);S=s['sections'];K=kit(s['style']);info={};notes={};end=s.get('end')
    at=lambda b:max(0,int(round(b*B*SR)))
    def put(buf,x,b,g,pan=0):
        i=at(b);x=x[:M-i]*g
        if buf.ndim==1:buf[i:i+len(x)]+=x
        else:buf[i:i+len(x),0]+=x*(1-max(0,pan));buf[i:i+len(x),1]+=x*(1+min(0,pan))
    if s.get('music'):
        f=find(s['music'],base);an=analyse(f);ratio=s['bpm']/an['bpm']
        if not .9<=ratio<=1.1:sys.exit(f"{s['music']} has {an['bpm']} BPM, the film {s['bpm']}: take a track nearer to it, or set the film to the track")
        if abs(ratio-1)<.002:ratio=1
        st0=s.get('music_start') or an['drop'];bar=an['bar']/ratio;x=load(f,0,None,ratio);o=an['downbeat']/ratio;k0=max(0,round((st0/ratio-o)/bar));nb=int((len(x)/SR-o)/bar);x=x/np.sqrt((x[int((o+k0*bar)*SR):][:int(20*SR)]**2).mean())*.2;k=k0;info=dict(track=s['music'],bpm=an['bpm'],key=an['key'],bars=[])
        good=[j for j in range(nb) if j<len(an['bars']) and an['bars'][j]>.72]
        for i,c in enumerate(S): # every scene begins on a first beat of the track: cuts fall on downbeats
            need=int(np.ceil(c['beats']/4))
            if c.get('bar') is not None:k=c['bar']
            elif not all((k+j) in good for j in range(need)):k=next((g for g in good if g>=k and all(g+j in good for j in range(need))),next((g for g in good if all(g+j in good for j in range(need))),k0))
            a=int((o+k*bar)*SR);L=at(c['at']+c['beats'])-at(c['at']);pre=int(.006*SR);y=x[max(0,a-pre):a+L+pre].copy();r=np.linspace(0,1,2*pre);y[:2*pre]*=r[:len(y),None];y[-2*pre:]*=r[::-1][-len(y):,None];i0=max(0,at(c['at'])-pre);y=y[pre if at(c['at'])==0 else 0:];bed[i0:i0+len(y)]+=y[:M-i0];info['bars'].append(k)
            for h in range(int(np.ceil(c['beats']/2))):
                q=x[a+int(h*2*B*SR):a+int((h+1)*2*B*SR)];notes[(i,h)]=bassnote(q) if len(q)>SR//4 else None
            k+=need
        kn=s.get('key') or an['key'];root=NOTE.index(kn.rstrip('m'));minor=None
    else:
        kn=s.get('key','Am');root=NOTE.index(kn.rstrip('m'));minor=kn.endswith('m');info=dict(track=None,key=kn)
        for i,c in enumerate(S):
            r=(root+([0,8,3,10] if minor else[0,9,5,7])[i%4])%12;mi=(i%4==0) if minor else(i%4==1)
            for h in range(int(c['beats']*2)):
                if h%8 in(0,3,6):put(bed,stab(r,mi,1.0,st['tone']),c['at']+h/2,.13 if c.get('energy',2)<3 else .17)
            for h in range(c['beats']):notes[(i,h)]=r
    G=dict(kick=.5,snare=.46,hat=.14,open=.12,perc=.18,tom=.34,roll=.2,riser=.2)
    def sec(b):return max(i for i,c in enumerate(S) if c['at']<=b+1e-6)
    bs=[e for e in ev if e[0]=='bass']
    for n,(kd,b,v) in enumerate(ev):
        g=v*(.93+.14*rng.random())
        if kd=='bass':
            i=sec(b);r=notes.get((i,int((b-S[i]['at'])//2)))
            if r is None and s.get('key') is None:continue # the track has a bass of its own; a guessed note would be a wrong one
            r=root if r is None else r;nx=[e[1] for e in bs if e[1]>b+1e-6];d=min(1.5,(nx[0]-b) if nx else 1.5)*B;put(lo,sub(r,max(.08,d*.95)),b,.26*v)
        elif kd=='riser':put(dr,riser(v*B),b,G['riser'])
        elif kd=='roll':put(dr,K['snare'],b,G['roll']*v)
        else:put(dr,K[kd],b,G[kd]*g,{'hat':.25,'open':-.3,'perc':-.4 if n%2 else .35}.get(kd,0))
    mute=np.ones(M) # silence just before a drop and in breaks makes the next hit large
    for c in S:
        for x,y,g in([[*c['break'],c.get('break_level',.25)]] if c.get('break') else[])+([[c['build'][1],c['beats'],.03]] if c.get('build') else[])+c.get('quiet',[]):mute[at(c['at']+x):at(c['at']+y)]*=g
        if c.get('build'):
            i,j=at(c['at']+c['build'][0]),at(c['at']+c['build'][1]);bed[i:j]=band(bed[i:j],220,16000)*.5+bed[i:j]*np.linspace(.5,0,j-i)[:,None] # the lows step out while it builds
    w=np.ones(480)/480;mute=np.convolve(mute,w,'same');bed*=mute[:,None];lo*=mute
    hard=np.zeros(M)
    for b,p in H:
        r=root if not notes else(notes.get((sec(min(b,total-.01)),int((b-S[sec(min(b,total-.01))]['at'])//2))) or root)
        if p>=3:put(dr,K['boom'],b,.3);put(dr,K['crash'],b,.3);put(dr,K['crack'],b,.42);put(dr,K['kick'],b,.4)
        elif p>=2:put(dr,K['crack'],b,.36);put(dr,K['kick'],b,.3);put(dr,K['crash'],b,.1)
        else:put(dr,K['crack'],b,.2);put(dr,K['perc'],b,.25)
        if p>=2 and(s.get('stabs',True) or end is not None and b>=end-1):put(dr,stab(root if end is not None and b>=end-1 else r,minor,.9 if b!=end else 2.4,st['tone']),b,.12 if end is None or b<end-1 else .24)
    if end is not None:
        i=at(end);bed[i:]*=np.exp(-np.arange(M-i)/SR*9)[:,None];i=at(end-1);bed[i:at(end)]*=.35;put(lo,sub(root,1.7),end,.42)
    for kd,b,v in ev: # everything else makes room for the kick
        if kd=='kick' or kd=='':i=at(b);d=int(.2*SR);hard[i:i+d]=np.maximum(hard[i:i+d],v*np.linspace(1,0,len(hard[i:i+d]))**.7)
    for b,p in H:
        if p>=2:i=at(b);hard[i:i+int(.3*SR)]=np.maximum(hard[i:i+int(.3*SR)],np.linspace(1,0,int(.3*SR))[:M-i]**.6)
    if s.get('music'):bed=bed-.5*band(bed,20,120)+.35*band(bed,300,1800)+.8*band(bed,1800,14000) # room for the kick, and presence on a phone
    bed=band(bed,62 if s.get('music') else 90,18000)*(1-.5*hard)[:,None]*st['bed']*s.get('bed',1);lo*=1-.6*hard
    mix=bed+dr*s.get('drums',1)+lo[:,None]*s.get('bass',1);vo=None
    if s.get('voice'):
        vo=np.zeros((M,2));v=load(find(s['voice'],base));i=int(s.get('voice_at',0)*SR);v=v[:M-i];vo[i:i+len(v)]=v;act=vo[abs(vo).max(1)>.02*abs(v).max()];vo*=.14/np.sqrt((act**2).mean());e=envelope(vo.mean(1),.02,.35);e=np.roll(e,-16);e[-16:]=0;k=np.clip(up(e,M)/.05,0,1);lows=band(mix,20,160);mix=lows*(1-.7*k)[:,None]+(mix-lows)*(1-(1-10**(-s.get('duck',10)/20))*k)[:,None]
    info['hits']=len(H);return mix,vo,info
def finish(mix,vo,N,tail=.25):
    f=np.ones(N);f[:192]=np.linspace(0,1,192);n=min(N,int(tail*SR));f[-n:]=np.linspace(1,0,n);return(mix[:N]+(vo[:N] if vo is not None else 0))*f[:,None]
def length(s):return int(round(s.get('length',(s['sections'][-1]['at']+s['sections'][-1]['beats'])*60/s['bpm'])*SR))
def cuefile(s):
    ev,H,_=cues(s);B=60/s['bpm'];return dict(bpm=s['bpm'],beat=B,kicks=[[round(b*B,4),round(v,2)] for k,b,v in ev if k=='kick'],snares=[[round(b*B,4),round(v,2)] for k,b,v in ev if k=='snare'],hits=[[round(b*B,4),p] for b,p in H],cuts=[round(c['at']*B,4) for c in s['sections']])
def check(s,wav,base=None):
    x=load(wav);e=flux(x);B=60/s['bpm'];bad=0;_,H,_=cues(s);D=[];m=None
    if s.get('voice'):m,vo,_=compose(s,base)
    lowx=(x if m is None else m[:length(s)]).mean(1);h=48;en=np.sqrt((lowx[:len(lowx)//h*h].reshape(-1,h)**2).mean(1)) # one a millisecond
    for b,p in H:
        if p<2:continue
        t=b*B;i=int(t*1000);w=en[max(0,i-60):i+90];jump=np.array([w[j:j+6].mean()-w[max(0,j-6):j].mean() if j else(w[:6].mean() if i<60 else 0) for j in range(len(w)-6)]);z=min(i,60);near=jump[max(0,z-15):z+16];d=int(np.argmax(near))+max(0,z-15)-z if near.max()>.6*jump.max() else int(np.argmax(jump))-z;D.append(d);pk=20*np.log10(en[i:i+120].max()/(np.sqrt((lowx**2).mean())+1e-9))
        if abs(d)>25:bad+=1;print(f'  hit at {t:.2f} s sounds {d:+d} ms off')
    low=band(x,25,130);I,P=level(wav);sec=int(SR*2);v=[20*np.log10(np.sqrt((x[i:i+sec]**2).mean())+1e-9) for i in range(0,len(x)-sec+1,sec//2)]
    k=int(B*200);P0=e[:len(e)//k*k].reshape(-1,k).mean(0);beatness=P0.max()/P0.mean()
    print(f'{len(D)} strong hits, off by {np.mean(np.abs(D)) if D else 0:.0f} ms on average, {max(map(abs,D)) if D else 0} at most; a frame is 33 ms\nbeat {beatness:.1f} (under 1.6 is flat), bass {np.sqrt((low**2).mean()/(x**2).mean()):.2f} of the whole (under 0.88), loud and quiet parts {max(v)-min(v):.1f} dB apart\nloudness {I:.1f} LUFS (about -14), peak {P:.1f} dB (under -1)')
    bad+=beatness<1.6 or not -16<I<-12.5 or P>-.9
    if s.get('voice'):
        g=envelope(band(vo.mean(1),150,9000),.05,.05)[:length(s)//240];q=envelope(band(m.mean(1),150,9000),.05,.05)[:len(g)];k=g>.06;d=20*np.log10(g[k].mean()/q[k].mean());print(f'voice {d:.1f} dB above the music, without the lows (8 or more)');bad+=d<8
    print('ok' if not bad else 'NOT ok');return not bad
def main():
    a=sys.argv[1:]
    if not a or a[0] not in('analyse','score','check','mux') or len(a)<2:sys.exit(__doc__)
    if a[0]=='analyse':
        for n in a[1:]:r=analyse(find(n));print(f"{n}: {r['bpm']} BPM, {r['key']}, first downbeat {r['downbeat']} s, drop {r['drop']} s, bass {r['bass']}, punch {r['punch']}, {r['length']} s\n  bars {' '.join(str(int(v*9.9)) if v<1 else '9' for v in r['bars'])}")
    elif a[0]=='mux':subprocess.run(['ffmpeg','-v','error','-y','-i',a[1],'-i',a[2],'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart',a[3]],check=True)
    else:
        f=Path(a[1]);s=json.loads(f.read_text('utf-8'))
        if s['style'] not in STYLE:sys.exit('style: '+', '.join(STYLE))
        if a[0]=='check':sys.exit(0 if check(s,a[2],f.parent) else 1)
        m,v,i=compose(s,f.parent);master(finish(m,v,length(s)),a[2]);Path(a[2]).with_suffix('.cues.json').write_text(json.dumps(cuefile(s)));print(json.dumps(i))
if __name__=='__main__':main()
