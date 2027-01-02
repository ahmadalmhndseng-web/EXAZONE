"""Speaks script.json and works out the timing: vo/*.wav and timing.json."""
import json,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
S=json.load(open('script.json')); k=Kokoro('models/kokoro-v1.0.onnx','models/voices-v1.0.bin'); v=S.get('voice','bm_george'); t=.12; o=[]
for i,l in enumerate(S['lines']):
    a,sr=k.create(l['say'],voice=v,speed=S.get('speed',1.1),lang='en-gb' if v[0]=='b' else 'en-us'); z=np.where(np.abs(a)>.01)[0]; a=a[max(0,z[0]-400):z[-1]+1200]; sf.write(f'vo/{i}.wav',a,sr)
    e=np.array([np.sqrt((a[j:j+480]**2).mean()) for j in range(0,len(a)-480,480)])<.012; best=(0,len(e)//2); s=None
    for j in range(5,len(e)-8):  # the longest pause is where the caption changes
        if e[j] and s is None: s=j
        if not e[j] and s is not None: best=max(best,(j-s,j)); s=None
    d=len(a)/sr; o.append(dict(start=round(t,3),end=round(t+d,3),split=round(best[1]*480/sr-.05,2))); t+=d+l.get('gap',.25)
D=round((o[-1]['end']+S.get('tail',1.25))*24)/24; json.dump(dict(vo=o,dur=D),open('timing.json','w')); print('length',D,'s'); [print(i,x) for i,x in enumerate(o)]
