"""Speaks script.json in Arabic and works out the timing: vo/*.wav and timing.json.
A recording in my_voice/ (0.mp3, 1.mp3 ... one file per line; wav, mp3, m4a) is used in place of the free voice."""
import json,os,re,glob,asyncio,subprocess,numpy as np,soundfile as sf
S=json.load(open('script.json')); SR=24000; t=.12; o=[]
letters=lambda s:sum(c.isalnum() and not '\u064b'<=c<='\u0670' for c in s)
if os.path.exists('said.json'):  # the studio's own voice: its words and their seconds are known, "say" only tells which of them belong together
    H=json.load(open('said.json')); W=[w for l in H['lines'] for w in l]; n=0
    for i,l in enumerate(S['lines']):
        parts=[len(p.split()) for p in l['say'].split('...') if p.strip()]; assert len(parts)==len(l['caption']),f'line {i+1}: "say" has {len(parts)} parts between ..., "caption" has {len(l["caption"])}'
        q=W[n:n+sum(parts)]; assert len(q)==sum(parts),f'line {i+1}: "say" has more words than the voice. All "say" lines together are the spoken words, in their order'
        a=q[0][1]; P=[]; k=0
        for c in parts: w=[round(x[1]-a,3) for x in q[k:k+c]]; P.append(dict(t=w[0],w=w)); k+=c
        P[0]['t']=0; o.append(dict(start=round(a,3),end=round(q[-1][2],3),parts=P)); n+=len(q)
    assert n==len(W),f'"say" has {n} words, the voice has {len(W)}: the speech changed, go through the lines'
    D=round((max(o[-1]['end'],H['seconds'])+S.get('tail',1.4))*24)/24; json.dump(dict(vo=o,dur=D),open('timing.json','w')); print('length',D,'s')
    for i,x in enumerate(o): print(i,x['start'],x['end'],'words (seconds after the scene starts):',' '.join(f'{w}@{v+(.16 if i else x["start"]):.2f}' for p,q in zip([p.split() for p in S['lines'][i]['say'].split('...') if p.strip()],x['parts']) for w,v in zip(p,q['w'])))
    raise SystemExit
def decode(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
async def speak(text,f):
    import certifi
    if os.environ.get('SSL_CERT_FILE'): certifi.where=lambda:os.environ['SSL_CERT_FILE']  # edge-tts ignores the system's certificates
    import edge_tts
    b=b''; w=[]
    async for x in edge_tts.Communicate(text,S.get('voice','ar-SA-HamedNeural'),rate=S.get('rate','+0%'),pitch=S.get('pitch','+0Hz'),boundary='WordBoundary').stream():
        if x['type']=='audio': b+=x['data']
        else: w.append((x['offset']/1e7,x['text']))
    open(f,'wb').write(b); return w
def tighten(a,most):  # shortens silences longer than "pause" seconds; now(t) gives the new time of an old one
    h=SR//100; e=np.array([np.abs(a[j:j+h]).max() for j in range(0,len(a),h)])<.02*np.abs(a).max(); keep=np.ones(len(a),bool); s=None
    for j in range(len(e)):
        if e[j] and s is None: s=j
        if not e[j] and s is not None:
            x=(j-s)*h-int(most*SR)
            if x>0: m=(s*h+j*h)//2; keep[m-x//2:m-x//2+x]=False
            s=None
    c=np.cumsum(keep); return a[keep],lambda t:float(c[min(len(c)-1,max(0,int(t*SR)))])/SR
for i,l in enumerate(S['lines']):
    parts=[p.split() for p in l['say'].split('...') if p.strip()]; cap=l['caption']
    assert len(parts)==len(cap),f'line {i+1}: "say" has {len(parts)} parts between ..., "caption" has {len(cap)}'
    mine=sorted(glob.glob(f'my_voice/{i}.*')); words=None if mine else asyncio.run(speak(l['say'],f'vo/{i}.mp3')); a=decode(mine[0] if mine else f'vo/{i}.mp3')
    z=np.where(np.abs(a)>.01*np.abs(a).max()/.5)[0]; z0=max(0,z[0]-int(.02*SR)); a=a[z0:z[-1]+int(.05*SR)]; a,now=tighten(a,S.get('pause',.38)); sf.write(f'vo/{i}.wav',a,SR); d=len(a)/SR; P=[]
    if words:  # match the spoken words to the written ones by counting letters
        at=[]; n=0
        for s,w in words: at.append((n,max(0,now(s-z0/SR)))); n+=letters(w)
        n=0
        for p in parts:
            w=[]
            for x in p: w.append(round(max((q for q in at if q[0]<=n),key=lambda q:q[0])[1],3)); n+=letters(x)
            P.append(dict(t=w[0],w=w))
    else:  # own recording: the caption changes at the longest pauses
        h=SR//50; e=np.array([np.sqrt((a[j:j+h]**2).mean()) for j in range(0,len(a)-h,h)]); q=e<.06*e.max(); s=None; gaps=[]
        for j in range(5,len(e)-5):
            if q[j] and s is None: s=j
            if not q[j] and s is not None: gaps.append((j-s,j/50)); s=None
        c=sorted(x[1] for x in sorted(gaps)[-(len(parts)-1):]) if len(parts)>1 else []
        if len(c)<len(parts)-1: c=[d*k/len(parts) for k in range(1,len(parts))]; print(f'line {i+1}: no clear pause, caption changes are a guess')
        P=[dict(t=round(x,3)) for x in [0]+c]
    P[0]['t']=0; o.append(dict(start=round(t,3),end=round(t+d,3),parts=P)); t+=d+l.get('gap',.25)
D=round((o[-1]['end']+S.get('tail',1.25))*24)/24; json.dump(dict(vo=o,dur=D),open('timing.json','w')); print('length',D,'s')
for i,x in enumerate(o): print(i,x['start'],x['end'],'words (seconds after the scene starts):',' '.join(f'{w}@{v+(.16 if i else x["start"]):.2f}' for p,q in zip([p.split() for p in S['lines'][i]['say'].split('...') if p.strip()],x['parts']) for w,v in zip(p,q.get('w',[q['t']]))))
