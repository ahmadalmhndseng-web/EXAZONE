"""Voice + calm music far below it + soft paper sounds: mix.wav and wave.json. Sounds come from "sounds" in script.json: [name, seconds after the scene starts, how many]."""
import numpy as np,soundfile as sf,json
from scipy.signal import butter,sosfilt,resample_poly
T=json.load(open('timing.json')); C=json.load(open('script.json')); SR=48000; N=int(T['dur']*SR); rng=np.random.default_rng(1); vo=np.zeros(N+SR); fx=np.zeros(N+SR*2); mus=np.zeros(N)
def f(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def put(b,x,t,g=1): i=max(0,int(t*SR)); x=x[:max(0,len(b)-i)]; b[i:i+len(x)]+=x*g
def env(n,d,a=.002): t=np.arange(n)/SR; return np.minimum(t/a,1)*np.exp(-t/d)
def noise(d): return rng.normal(size=int(d*SR))
for i,v in enumerate(T['vo']): x,sr=sf.read(f'vo/{i}.wav'); put(vo,resample_poly(x,SR//1000,sr//1000),v['start'])
vo/=np.abs(vo).max(); vo=np.tanh(vo*1.7)*.8
hz=lambda m:440*2**((m-69)/12)
def add(x,t,g): np.add.at(mus,(int(t*SR)+np.arange(len(x)))%N,x*g)  # wraps round, so the loop has no seam
def piano(m,d=3.2): f0=hz(m); t=np.arange(int(d*SR))/SR; return sum(np.sin(2*np.pi*f0*k*np.sqrt(1+.0004*k*k)*t)*np.exp(-t*(1.1+.75*k))/k**1.9 for k in range(1,7))*np.minimum(t/.012,1)*np.clip((d-t)/.3,0,1)
def strings(m,d): t=np.arange(int((d+1.6)*SR))/SR; return sum(sum(np.sin(2*np.pi*hz(m+c)*k*t+k*c*40)/k**2.1 for k in range(1,6)) for c in (-.06,-.02,.03,.07))/4*np.clip(t/1.4,0,1)**1.5*np.clip((d+1.6-t)/1.6,0,1)**1.5
prog=C.get('chords',[[38,[62,65,69]],[34,[62,65,70]],[43,[62,67,70]],[33,[61,64,69]]]); n=len(prog)*max(1,round(T['dur']/(len(prog)*3.1))); bl=T['dur']/n
for b in range(n):
    r,c=prog[b%len(prog)]; add(strings(r,bl),b*bl,.5); add(strings(r+12,bl),b*bl,.28); add(strings(c[0]-12,bl),b*bl,.13); add(piano(r+12,4),b*bl,.3)
    for k,p in enumerate([0,2,1,2,0,2,1,2]): add(piano(c[p]),(b*8+k)*bl/8,.2*(1.25 if k==0 else 1)*rng.uniform(.8,1))
L=int(2.4*SR); ir=f(rng.normal(size=L)*np.exp(-np.arange(L)/SR/.55),180,3200); ir/=np.sqrt((ir**2).sum()); mus+=.55*np.fft.irfft(np.fft.rfft(mus)*np.fft.rfft(ir,N),N); mus=sosfilt(butter(2,3000,'low',fs=SR,output='sos'),np.tile(mus,2))[N:]
def slap(): n=noise(.14); return .55*rng.uniform(.8,1.1)*(f(n,1200,9000)*env(len(n),.02,.001)+f(n,120,500)*env(len(n),.035)*1.6)
def sheet(): n=noise(.42); t=np.linspace(0,1,len(n)); return .5*f(n,500,6000)*np.sin(np.pi*t)**1.4*(.6+.4*np.sin(t*70))
def boom(): t=np.arange(int(.5*SR))/SR; return .5*np.sin(2*np.pi*(55*t+4*(1-np.exp(-t/.05))))*env(len(t),.16)
def typing(): n=noise(.03); return .22*f(n,2000,8000)*env(len(n),.006,.0005)
def click(): t=np.arange(int(.3*SR))/SR; return .07*(np.sin(2*np.pi*2600*t)+.6*np.sin(2*np.pi*4150*t))*env(len(t),.05)
def heart(): t=np.arange(int(.45*SR))/SR; b=lambda s:np.sin(2*np.pi*52*(t-s))*env(len(t),.07)*0+np.where(t>=s,np.sin(2*np.pi*52*(t-s))*np.exp(-(t-s)/.06),0); return .9*(b(0)+.7*b(.17))
FX=dict(slap=(slap,.05),sheet=(sheet,.4),boom=(boom,.5),typing=(typing,.04),click=(click,.04),heart=(heart,.8)); st=[0]+[v['start']-.16 for v in T['vo'][1:]]
for s in st[1:]+[T['dur']-.4]: put(fx,sheet(),s-.02)
for s,l in zip(st,C['lines']):
    for name,at,*c in l.get('sounds',[]):
        g,gap=FX[name]
        for i in range(c[0] if c else 1): put(fx,g(),s+at+i*gap)
vo,fx=vo[:N],fx[:N]; rms=lambda x:np.sqrt((x**2).mean()); vr=rms(vo[np.sqrt(np.convolve(vo**2,np.ones(4800)/4800,'same'))>.02])
mus*=vr*10**(C.get('music_db',-21)/20)/rms(mus); fx=np.tanh(fx*1.2)*.25; m=vo+mus+fx; m/=np.abs(m).max(); m=np.tanh(m*1.25)*.85; sf.write('mix.wav',np.stack([m,m],1),SR)
e=np.array([rms(x) for x in np.array_split(vo+fx,230)]); json.dump([round(float(v),3) for v in (e/e.max())**.7],open('wave.json','w')); print('sound ok')
