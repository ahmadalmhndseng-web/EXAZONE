import numpy as np, wave, sys
SR=48000; D=26.0; N=int(SR*D)
t=np.arange(N)/SR
rng=np.random.default_rng(7)
L=np.zeros(N); R=np.zeros(N)
def add(sig,at,gain=1.0,pan=0.0):
    i=int(at*SR); n=min(len(sig),N-i)
    if n<=0: return
    L[i:i+n]+=sig[:n]*gain*(1-max(pan,0)); R[i:i+n]+=sig[:n]*gain*(1+min(pan,0))
def lp(x,a):  # one-pole lowpass
    y=np.empty_like(x); s=0.0
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    return y
def env(n,att,dec):
    k=np.arange(n)/SR; return np.minimum(k/att,1)*np.exp(-k/dec)
# --- drone bed: dark minor chord + filtered noise + slow swell
bed=(0.5*np.sin(2*np.pi*55*t)+0.35*np.sin(2*np.pi*65.4*t+1)+0.25*np.sin(2*np.pi*82.4*t+2)+0.12*np.sin(2*np.pi*110*t))
bed*=0.6+0.4*np.sin(2*np.pi*0.13*t)
nz=lp(rng.normal(0,1,N),0.02)*0.6
bedall=(bed*0.22+nz*0.25)*np.clip(t/1.5,0,1)*np.clip((D-t)/1.2,0,1)
# duck the bed in S7 build then swell
L+=bedall; R+=bedall*0.97
# --- tension riser before reveal 21.95 (rising sine + noise)
n=int(1.8*SR); k=np.arange(n)/SR
ris=(np.sin(2*np.pi*(200*k+300*k**2))*0.25+lp(rng.normal(0,1,n),0.15)*0.6)*(k/1.8)**2
add(ris,20.15,0.5)
# --- impacts
def boom(dur=1.6,f0=110,f1=38):
    n=int(dur*SR); k=np.arange(n)/SR
    f=f1+(f0-f1)*np.exp(-k*9); ph=2*np.pi*np.cumsum(f)/SR
    s=np.sin(ph)*np.exp(-k*2.6)
    s+=lp(rng.normal(0,1,n),0.25)*np.exp(-k*14)*0.8
    return np.tanh(s*1.6)
for c,g in [(0.02,.7),(3.4,1),(4.85,.6),(6.6,.9),(10.4,1),(12.6,.9),(16.2,.8),(22.0,1.1),(23.2,.7)]:
    add(boom(),c,g)
# --- whooshes into cuts
def whoosh(dur=.5):
    n=int(dur*SR); k=np.arange(n)/SR
    e=np.sin(np.pi*k/dur)**2
    x=rng.normal(0,1,n); y=lp(x,0.05)+lp(x,0.3)*np.linspace(0,1,n)
    return y*e
for c in [3.4,6.6,10.4,12.6,16.2,19.6,23.2]: add(whoosh(),c-0.45,0.7,pan=0.3)
for c in [3.55,7.3,12.65,18.3]: add(whoosh(.45),c,0.55,pan=-0.4)  # band / megaphone / cart / mirror slide
# --- word pops (soft paper ticks)
def tick(f=2400,d=.06):
    n=int(d*SR); k=np.arange(n)/SR
    return (np.sin(2*np.pi*f*k)*0.4+rng.normal(0,1,n)*0.5)*np.exp(-k*80)
words=[.15,1.0,1.25,1.5,2.1,3.5,3.8,5.15,5.5,6.7,10.55,11.05,12.8,13.25,13.75,16.4,16.85,18.45,18.8,19.9,20.35,21.1,23.35,23.9,24.6]
for i,w in enumerate(words): add(tick(1800+300*(i%3)),w,0.35,pan=(i%2-.5)*.4)
# question marks pops
for i in range(8): add(tick(3200,.04),.05+i*.08,0.18,pan=(i%2-.5))
# --- counter ticks 6.85-8.15 accelerating
tt=6.85
while tt<8.15:
    add(tick(4200,.025),tt,0.25); tt+=max(0.025,0.11*(1-(tt-6.85)/1.4))
# --- shout hits
def hit():
    n=int(.5*SR); k=np.arange(n)/SR
    s=np.sin(2*np.pi*(180*np.exp(-k*20)+60)*k)*np.exp(-k*8)+rng.normal(0,1,n)*np.exp(-k*25)*0.7
    sq=np.sign(np.sin(2*np.pi*220*k))*np.exp(-k*18)*0.25
    return np.tanh((s+sq)*1.8)
for h in [8.4,8.95,9.5]: add(hit(),h,0.8)
# --- glitch 10.4-11.4
for i in range(14):
    at=10.42+i*0.07+rng.random()*0.03; n=int((0.02+rng.random()*0.05)*SR)
    s=np.round(rng.normal(0,1,n)*3)/3*0.5
    add(s,at,0.35,pan=rng.random()-.5)
for i in range(4): add(tick(900,.08),11.1+i*.13,0.45)  # scribble marks
# strike scratch
n=int(.35*SR); add(lp(rng.normal(0,1,n),0.4)*np.sin(np.pi*np.arange(n)/n),14.75,0.5)
# --- heartbeats
def beat():
    n=int(.25*SR); k=np.arange(n)/SR
    return np.sin(2*np.pi*(60+40*np.exp(-k*30))*k)*np.exp(-k*16)
for b in [16.9,17.15,17.9,18.15,18.9,19.15]: add(beat(),b,1.0)
add(beat(),23.9,0.8); add(beat(),24.15,0.6)
# --- reveal shimmer on رغبة
n=int(2.5*SR); k=np.arange(n)/SR
sh=sum(np.sin(2*np.pi*f*k+i) for i,f in enumerate([523,659,784,1046]))*0.08*np.exp(-k*1.2)*np.minimum(k/0.05,1)
add(sh,22.0,1.0)
# lamp bulb flicker click
add(tick(1200,.05),19.75,.5); add(tick(1500,.05),20.1,.4)
# master
m=np.stack([L,R],1)
m=np.tanh(m*0.9)
m*=0.89/np.abs(m).max()
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((m*32767).astype('<i2').tobytes()); w.close()
print('ok')
