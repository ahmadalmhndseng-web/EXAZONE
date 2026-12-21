import numpy as np, wave
SR=44100; DUR=66.0; N=int(SR*DUR)
rng=np.random.default_rng(11)
CUTS=[6.067,8.4,12.8,16.733,19.333,26.5,28.833,34.533,38.767,41.8,43.9,46.233,53.167,56.033,57.467,59.667,63.167]
def tt(d): return np.arange(int(SR*d))/SR
def put(buf,sig,t):
    i=int(t*SR)
    if i<0 or i>=N: return
    j=min(N,i+len(sig)); buf[i:j]+=sig[:j-i]
def whoosh(d=0.45):
    t=tt(d); n=rng.standard_normal(len(t)); env=np.sin(np.pi*t/d)**2
    y=np.zeros_like(n); acc=0.0
    for i in range(len(n)):
        acc+=(0.03+0.55*t[i]/d)*(n[i]-acc); y[i]=acc
    return y*env*1.4
def pluck(f,d=0.7):
    t=tt(d); return (np.sin(2*np.pi*f*t)+0.35*np.sin(4*np.pi*f*t))*np.exp(-t*5)*0.2
def pad(f,d):
    t=tt(d); env=np.minimum(1,t/1.0)*np.minimum(1,(d-t)/1.0)
    return (np.sin(2*np.pi*f*t)+np.sin(2*np.pi*f*1.004*t))*env*0.08
bed=np.zeros(N); sfx=np.zeros(N)
beat=60/96
chords=[(110,164.8),(87.3,130.8),(98,146.8),(110,164.8)]
for k in range(int(DUR/4.0)+1):
    for f in chords[k%4]: put(bed,pad(f,4.4),k*4.0)
notes=[220,261.6,329.6,392,329.6,261.6]
for b in range(int(DUR/beat)): put(bed,pluck(notes[b%6]),b*beat)
for c in CUTS: put(sfx,whoosh(),c-0.25)
put(sfx,whoosh(0.6),0.0)
fade=np.clip((DUR-np.arange(N)/SR)/1.5,0,1)
def save(x,name):
    x=x*fade; x=x/max(1e-9,np.abs(x).max())*0.9
    w=wave.open(name,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
save(bed,"bed.wav"); save(sfx,"sfx.wav")
