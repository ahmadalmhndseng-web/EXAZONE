"""python3 selftest.py : every style without a track, a voice over the music, and wrong input. About half a minute."""
import json,subprocess,sys,tempfile;from pathlib import Path;from concurrent.futures import ThreadPoolExecutor;import numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import beat as E
S=[dict(at=0,beats=6,energy=1.5,hits=[[0,2]],build=[3,5.5]),dict(at=6,beats=8,energy=3,hits=[[0,3],[4,2]]),dict(at=14,beats=8,energy=3,hits=[[0,3],[2,2]])]
with tempfile.TemporaryDirectory() as d:
    d=Path(d);t=np.arange(E.SR*6)/E.SR;v=np.sin(2*np.pi*140*t+3*np.sin(2*np.pi*3*t))*(np.sin(2*np.pi*.5*t)>-.3)*.4+E.noise(6,300,3000)*.05;E.write(np.stack([v,v],1),d/'voice.wav')
    def one(a):
        st,voice=a;f=d/f'{st}{voice}.json';s=dict(style=st,bpm=sum(E.STYLE[st]['bpm'])//2,sections=S,end=20,key='Am')
        if voice:s.update(voice='voice.wav',voice_at=3)
        f.write_text(json.dumps(s));o=''
        for c in('score','check'):r=subprocess.run([sys.executable,H/'beat.py',c,f,f.with_suffix('.wav')],capture_output=True,text=True);o+=r.stdout+r.stderr
        return st,voice,r.returncode,o
    with ThreadPoolExecutor(3) as p:R=list(p.map(one,[(s,0) for s in E.STYLE]+[('social',1)]))
    ev,hits,n=E.cues(dict(style='social',bpm=110,sections=S,end=20));assert hits[-1]==(20,3) and not [e for e in ev if e[0]=='kick' and(3<=e[1]<6 or e[1]>=19)],'silence before the drop, and the ending'
bad=[r for r in R if r[2]]
for r in R:print(r[0],'with voice' if r[1] else '','ok' if not r[2] else 'FAILED\n'+r[3][-900:])
print([l for l in R[-1][3].splitlines() if 'voice' in l][-1:]);sys.exit(bool(bad))
