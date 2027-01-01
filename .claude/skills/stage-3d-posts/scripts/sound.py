"""Music and effects on the beats: sound.build(plan, out.wav). Files come from the ai-video-library skill, or from the project."""
import subprocess,sys,wave;import numpy as np;from pathlib import Path
LIB=Path(__file__).resolve().parents[2]/'ai-video-library';OWN=Path(__file__).resolve().parents[1]/'assets/sound';SR=48000
def load(p,ss=0,d=None):
    c=['ffmpeg','-v','error','-ss',str(ss)]+(['-t',str(d)] if d else[])+['-i',str(p),'-f','f32le','-ac','2','-ar',str(SR),'-'];return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
def music(plan):
    m=plan.get('music')
    if not m:return None
    for f in(Path(plan['project'])/m,LIB/f'library/music/{m}.mp3',OWN/f'{m}.mp3'):
        if f.is_file():return f
    if not LIB.exists():sys.exit(f'no music {m}: put the file in the project and name it in the plan, or add the ai-video-library skill')
    subprocess.run([sys.executable,str(LIB/'scripts/avl.py'),'fetch',f'mus-{m}'],check=True);return LIB/f'library/music/{m}.mp3'
def build(plan,out):
    B=60/plan['bpm'];D=plan['frames']/30;mix=np.zeros((int(D*SR)+SR,2));f=music(plan);S=plan['scenes'];starts=[];b=0
    for s in S:starts.append(b);b+=s['beats']
    if f:
        m=load(f,plan.get('music_start',0),D);m=m/max(1e-6,np.sqrt((m**2).mean()))*.11;e=np.ones(len(m));n=min(len(e),int(.9*SR));e[-n:]=np.linspace(1,0,n)**1.5
        for s,a in zip(S,starts):
            for x,y,g in s.get('quiet',[]):e[int((a+x)*B*SR):int((a+y)*B*SR)]*=g
        mix[:len(m)]+=m*np.convolve(e,np.ones(960)/960,'same')[:,None]
    def put(x,beat):
        i=max(0,int(beat*B*SR));x=x[:max(0,len(mix)-i)];mix[i:i+len(x)]+=x
    def s(name,beat,g):
        if name=='@bell':
            r=np.arange(int(4.7*B*SR))/SR;x=(np.sin(2*np.pi*2093*r)+.6*np.sin(2*np.pi*2637*r)+.35*np.sin(2*np.pi*4186*r))*np.exp(-((r*26)%1)*3.5)*g;e=np.ones(len(r));e[int(.9*B*SR):]=.35;e[-4800:]*=np.linspace(1,0,4800);return put(np.repeat((x*e)[:,None],2,1),beat)
        p=Path(plan['project'])/name;q=LIB/f'library/sfx/synth/{name}.mp3';x=load(p if p.is_file() else q if q.is_file() else OWN/f'{name}.mp3');put(x/max(1e-6,abs(x).max())*g,beat)
    s('whoosh-hit',0,.4)
    for i,(c,a) in enumerate(zip(S,starts)):
        if i:
            if not any(x['type']=='flash' for x in S[i-1].get('fx',[])):s('tape-rip',a-.35,.4)
            s('paper-slide',a-.3,.35);s('whoosh',a+.35,.22);s('hit',a+1,.42);s('paper-flick',a+2,.5);s('paper-slide',a+2,.35)
        for x in c.get('fx',[]):
            if x['type']=='rewind':s('rewind',a+x['from']+.05,.6);s('tape-stop',a+x['to']-.45,.35)
        for n,t,g in c.get('sfx',[]):s(n,a+t,g)
        if c.get('button'):s('mouse-click',a+4,.5)
    mix=np.tanh(mix[:int(D*SR)]*1.15);w=wave.open(str(out),'wb');w.setparams((2,2,SR,0,'NONE',''));w.writeframes((np.clip(mix,-1,1)*32000).astype('<i2').tobytes());w.close()
