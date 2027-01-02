"""Music and effects for a plan: score(plan) says what happens on which beat, build(plan, out.wav) makes the sound.
The rhythm is composed by beat.py (skill beat-sync-music, or the copy in this folder); effects come from ai-video-library, the
project or assets/sound."""
import sys;from pathlib import Path;import numpy as np
H=Path(__file__).resolve().parent;LIB=H.parents[1]/'ai-video-library';OWN=H.parent/'assets/sound'
for p in(H.parents[1]/'beat-sync-music/scripts',H):
    if(p/'beat.py').is_file():sys.path.insert(0,str(p));break
else:sys.exit('beat.py is missing: add the skill beat-sync-music next to this one')
import beat as E
SR=E.SR
def score(plan):
    S=[];b=0
    for i,s in enumerate(plan['scenes']):
        c={k:s[k] for k in('energy','hits','build','break','break_level','half','quiet','bar') if s.get(k) is not None};c.update(at=b,beats=s['beats']);c.setdefault('hits',[[0,3 if i==len(plan['scenes'])-1 else 2],[1,2]] if i else []);S.append(c);b+=s['beats']
    o=dict(style=plan.get('style','social'),bpm=plan['bpm'],length=plan['frames']/30,sections=S,end=plan.get('end',b-2),music=plan.get('music'),music_start=plan.get('music_start'))
    for k in('key','voice','voice_at','duck','bed','drums','bass','stabs'):
        if k in plan:o[k]=plan[k]
    return o
HARD={'hit','pop','pop-up','mouse-click','stone-hit','stone-shatter','ding','tick','bling','ka-ching','paper-flick','nope','success','glass-tap','shutter','camera-flash'}
def build(plan,out):
    sc=score(plan);B=60/plan['bpm'];mix,vo,info=E.compose(sc,plan['project']);S=plan['scenes'];starts=[c['at'] for c in sc['sections']];fx=np.zeros_like(mix)
    def put(x,t):
        i=max(0,int(t*SR));x=x[:max(0,len(fx)-i)];fx[i:i+len(x)]+=x
    def s(name,beat,g,peak=False):
        if name=='@bell':
            r=np.arange(int(4.7*B*SR))/SR;x=(np.sin(2*np.pi*2093*r)+.6*np.sin(2*np.pi*2637*r)+.35*np.sin(2*np.pi*4186*r))*np.exp(-((r*26)%1)*3.5)*g;e=np.ones(len(r));e[int(.9*B*SR):]=.35;e[-4800:]*=np.linspace(1,0,4800);return put(np.repeat((x*e)[:,None],2,1),beat*B)
        p=Path(plan['project'])/name;q=LIB/f'library/sfx/synth/{name}.mp3';x=E.load(p if p.is_file() else q if q.is_file() else OWN/f'{name}.mp3');a=abs(x).max(1);x=x/max(1e-6,a.max())*g;lead=0
        if name in HARD:lead=int(np.argmax(a>.25*a.max())) # the sound itself is on the beat, not the silence before it
        elif peak:lead=int(np.argmax(E.envelope(x,.01,.01))*240) # a whoosh is loudest at the cut
        t=beat*B-lead/SR
        if t<0:x=x[int(-t*SR):];t=0
        put(x,t)
    for i,(c,a) in enumerate(zip(S,starts)):
        if i:
            if not any(x['type']=='flash' for x in S[i-1].get('fx',[])):s('tape-rip',a-.35,.22)
            s('whoosh',a,.3,True);s('paper-flick',a+2,.34)
        for x in c.get('fx',[]):
            if x['type']=='rewind':s('rewind',a+x['from']+.05,.5);s('tape-stop',a+x['to']-.45,.3)
        for n,t,g in c.get('sfx',[]):s(n,a+t,g*.75)
        if c.get('button'):s('mouse-click',a+3,.4)
    mix=mix+fx*plan.get('effects',1)*.8;E.master(E.finish(mix,vo,int(plan['frames']/30*SR)),out);return info
