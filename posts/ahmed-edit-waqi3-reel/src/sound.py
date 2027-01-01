"""python sound.py out.wav - music and effects from the ready library, set on the beats"""
import sys,subprocess,wave;import numpy as np;from pathlib import Path
L=Path(__file__).resolve().parents[3]/'.claude/skills/ai-video-library/library';SR=48000;B=60/110;D=24.0
def load(p,ss=0,d=None):
    c=['ffmpeg','-v','error','-ss',str(ss)]+(['-t',str(d)] if d else[])+['-i',str(p),'-f','f32le','-ac','2','-ar',str(SR),'-'];return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
mix=np.zeros((int(D*SR)+SR,2));st=[0,0,6,12,18,24,30,36]
m=load(L/'music/heist-groove.mp3',0.16+8*4*B,D).copy();m=m/np.sqrt((m**2).mean())*.11;env=np.ones(len(m));n=int(.9*SR);env[-n:]=np.linspace(1,0,n)**1.5
for a,b,g in((5.1,6.0,.25),(27.9,29.35,.3)): # the music holds its breath before the blast and while the film rewinds
    i,j=int(a*B*SR),int(b*B*SR);env[i:j]*=g
env=np.convolve(env,np.ones(960)/960,'same');mix[:len(m)]+=m*env[:,None]
def s(name,beat,g=.5,cut=None):
    x=load(L/f'sfx/synth/{name}.mp3').copy();x=x[:int(cut*SR)] if cut else x;x=x/max(1e-6,abs(x).max())*g;i=max(0,int(beat*B*SR));e=min(len(mix),i+len(x));mix[i:e]+=x[:e-i]
s('whoosh-hit',0,.4);[s('count-ticks',k,.16) for k in(1,3)];s('riser',5.95-2.016/B,.42);s('hit',5.75,.85);s('stone-shatter',5.8,.5)
for k in range(2,8):
    if k!=2:s('tape-rip',st[k]-.35,.4)
    s('paper-slide',st[k]-.3,.35)
    s('whoosh',st[k]+.35,.22);s('hit',st[k]+1,.42);s('paper-flick',st[k]+2,.5);s('paper-slide',st[k]+2,.35)
r=np.arange(int(4.7*B*SR))/SR;bell=(np.sin(2*np.pi*2093*r)+.6*np.sin(2*np.pi*2637*r)+.35*np.sin(2*np.pi*4186*r))*np.exp(-((r*26)%1)*3.5)*.05 # the ring itself
env=np.ones(len(r));env[int(.9*B*SR):]=.35;env[-4800:]*=np.linspace(1,0,4800);i=int(7.05*B*SR);mix[i:i+len(r)]+=(bell*env)[:,None]
s('stone-hit',6.45,.4);s('chime-up',12.5,.35);s('sparkle',13.3,.3);s('nope',16,.5);s('stone-hit',18.45,.35)
for k,g in((1,.3),(2,.4),(3,.5),(4,.65)):s('pop-up',18+k,g);s('hit',18+k,g*.7)
s('whoosh-big',23.0,.5);s('stone-hit',24.5,.35);s('mouse-click',25.5,.6);[s('mouse-click',24+k,.9) for k in(2,3,4)];[s('swipe',24+k,.3) for k in(2,3)];s('rewind',28,.6);s('tape-stop',28.9,.35)
for k in range(5):s('stone-hit',30+k*.66+.55,.35+.06*k)
s('stone-scrape',33.6,.3,.6);s('stone-shatter',34.9,.6);s('whoosh-hit',36.2,.5);s('bling',37.5,.4);s('success',38.6,.4);s('pop',38.7,.5);s('mouse-click',40,.5)
mix=np.tanh(mix[:int(D*SR)]*1.15);w=wave.open(sys.argv[1],'wb');w.setparams((2,2,SR,0,'NONE',''));w.writeframes((np.clip(mix,-1,1)*32000).astype('<i2').tobytes())
