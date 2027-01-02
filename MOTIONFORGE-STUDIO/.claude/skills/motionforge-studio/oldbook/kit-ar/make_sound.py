"""Voice + music and effects from the ready library in sounds/: mix.wav and wave.json.
script.json: "music" is a track in sounds/music.json, "music_from" the second it starts at, "music_db" its level against the voice.
"sounds" on a line: [effect, seconds after the scene starts, how many, seconds between them]. Effects are the files in sounds/sfx; "heart" is made here.
"music": "own" is music.wav, the client's; "none" is for a voice that has its music in it. In a folder made by the studio the voice is voice/all.wav."""
import numpy as np,soundfile as sf,json,os,sys,shutil,hashlib,urllib.request
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d
T=json.load(open('timing.json')); C=json.load(open('script.json')); SR=48000; N=int(T['dur']*SR); vo=np.zeros(N+SR); fx=np.zeros(N+SR*4)
def read(f):
    x,sr=sf.read(f); x=x.mean(1) if x.ndim>1 else x; return x if sr==SR else resample_poly(x,SR//100,sr//100)
def put(b,x,t,g=1): i=max(0,int(t*SR)); x=x[:max(0,len(b)-i)]; b[i:i+len(x)]+=x*g
rms=lambda x:np.sqrt((x**2).mean()+1e-12)
def heart(): t=np.arange(int(.45*SR))/SR; b=lambda s:np.where(t>=s,np.sin(2*np.pi*58*(t-s))*np.exp(-(t-s).clip(0)/.07),0); return b(0)+.7*b(.17)
cache={}
def eff(n):
    if n not in cache:
        f=f'sounds/sfx/{n}.mp3'
        if n!='heart' and not os.path.exists(f): sys.exit(f'no effect "{n}" in sounds/sfx')
        x=heart() if n=='heart' else read(f); cache[n]=x/np.abs(x).max()
    return cache[n]
studio=os.path.exists('said.json')
for i,v in enumerate([dict(start=0)] if studio else T['vo']): x=read('voice/all.wav' if studio else f'vo/{i}.wav'); put(vo,x/rms(x[np.abs(x)>.02*np.abs(x).max()]),v['start'])
vo=np.tanh(vo*.22*1.2)/1.2; on=np.sqrt(uniform_filter1d(vo[:N]**2,SR//10).clip(0)); vr=rms(vo[:N][on>.02])
m=C.get('music','jazzhop-lofi'); f=f'sounds/{m}.mp3'; M=json.load(open('sounds/music.json'))
if m=='own': f='music.wav'
if m not in M['tracks'] and m not in ('own','none'): sys.exit(f'no track "{m}"; there are: '+', '.join(f"{k} ({v['mood']})" for k,v in M['tracks'].items()))
if m in M['tracks'] and not os.path.exists(f):
    b=urllib.request.urlopen(f"{M['base']}music/{m}.mp3",timeout=60).read()
    if hashlib.sha256(b).hexdigest()!=M['tracks'][m]['sha256']: sys.exit('the track is not the reviewed one, not used')
    open(f,'wb').write(b)
mus=np.zeros(N) if m=='none' else read(f)[int(C.get('music_from',0)*SR):]; mus=np.tile(mus,N//len(mus)+1)[:N]; mus/=rms(mus)
if studio and m in M['tracks']: shutil.copy(f,'music.mp3')
talk=uniform_filter1d((on>.02).astype(float),int(.5*SR)); db=C.get('music_db',-19)+talk*0+(1-talk)*C.get('music_lift',5); mus*=vr*10**(db/20)  # steps back under speech
fade=int(.7*SR); mus[:SR//20]*=np.linspace(0,1,SR//20); mus[-fade:]*=np.linspace(1,0,fade)**1.5
cues=[]; st=[0]+[v['start']-.16 for v in T['vo'][1:]]
for s in st[1:]: put(fx,eff('paper-slide'),s-.02,.9); cues.append(['paper-slide',round(s,2)])
for s,l in zip(st,C['lines']):
    for n,at,*c in l.get('sounds',[]):
        for k in range(c[0] if c else 1): put(fx,eff(n),s+at+k*(c[1] if len(c)>1 else .07),.8 if n!='heart' else 1); cues.append([n,round(s+at+k*(c[1] if len(c)>1 else .07),2)])
fx=np.tanh(fx[:N])*10**(C.get('sfx_db',-13)/20); vo=vo[:N]; mix=vo+mus+fx; mix/=np.abs(mix).max(); mix=np.tanh(mix*1.2)*.85; json.dump(cues,open('cues.json','w')); sf.write('mix.wav',np.stack([mix,mix],1),SR)
e=np.array([rms(x) for x in np.array_split(vo+fx*.5,150)]); json.dump([round(float(v),3) for v in (e/e.max())**.7],open('wave.json','w')); print('sound ok, music',m)
