#!/usr/bin/env python3
"""Carousel and reel on the lit 3D stage, from one plan.json.

  make.py check  PROJECT                 look for mistakes in the plan, print times and how long the renders take
  make.py look   PROJECT [--only 2,5]    quick small pictures of the slides, to judge idea and words (about 5 s a slide)
  make.py stills PROJECT [--only 2,5]    the finished carousel: out/slide-N.png, 2160x2700, and out/sheet.jpg
  make.py moves  PROJECT [--only 2]      seven small frames of every scene of the reel: out/moves.jpg
  make.py preview PROJECT [--only 2]     the reel, 1080x1920, objects at half size: out/preview.mp4, out/reel-sheet.jpg
  make.py final  PROJECT [--percent 100] the reel in 4K: words and paper at 2160x3840, objects at PERCENT of 1080x1920

PROJECT is a folder with plan.json. Renders are kept in PROJECT/work and reused; a changed scene is rendered again by itself."""
import argparse,hashlib,json,os,shutil,subprocess,sys;from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
VENV=Path(os.environ.get('STAGE3D_HOME',Path.home()/'.cache/stage-3d-posts'))/'bin/python'
def rgb(h):return[int(h[i:i+2],16) for i in(1,3,5)]
def mix(a,b,k):return'#'+''.join('%02x'%round(x*(1-k)+y*k) for x,y in zip(rgb(a),rgb(b)))
def lum(h):return sum(w*((c/255/12.92) if c<=10 else ((c/255+.055)/1.055)**2.4) for w,c in zip((.2126,.7152,.0722),rgb(h)))
def con(a,b):a,b=sorted((lum(a),lum(b)),reverse=True);return(a+.05)/(b+.05)
def resolve(proj):
    p=json.loads((proj/'plan.json').read_text('utf-8'));base=json.loads((HERE/'objects.json').read_text('utf-8'));err=[];warn=[]
    import re
    b=p.setdefault('brand',{});b.setdefault('name','');c=b.setdefault('colors',{})
    if not b['name'].strip():err.append('brand.name is empty')
    for k,v in c.items():
        if not re.fullmatch('#[0-9a-fA-F]{6}',str(v)):err.append(f'brand.colors.{k}: write it as #rrggbb')
    if 'main' not in c:err.append('brand.colors.main is missing')
    if err:sys.exit('\n'.join(err))
    m=c['main'];c.setdefault('main3d',m);c.setdefault('ink',mix(m,'#000000',.8));c.setdefault('deep',mix(m,'#000000',.84));c.setdefault('soft',mix(m,'#ffffff',.42));c.setdefault('pale',mix('#ffffff',m,.05))
    c.setdefault('onmain','#ffffff' if con('#ffffff',m)>=3 else c['ink']);t=m
    while con(t,'#ffffff')<4.2:t=mix(t,'#000000',.08)
    c['ontext']=t;c['edge']=mix('#ffffff',m,.28);c['veil']=mix(c['deep'],m,.1)
    for k in('logo_png','logo_light','logo_dark'):
        if b.get(k):
            if not(proj/b[k]).is_file():err.append(f'brand.{k}: no file {b[k]}')
    p['project']=str(proj);p.setdefault('bpm',110);own=(proj/'objects.py').read_text('utf-8') if(proj/'objects.py').exists() else'';poses={a:float(q or 1.5) for a,q in re.findall(r"@thing\(\s*['\"]([^'\"]+)['\"]\s*(?:,\s*(?:pose\s*=\s*)?([\d.]+))?",(HERE/'objects.py').read_text('utf-8')+own)};names=set(poses);B=60/p['bpm'];x=0;S=p.get('scenes',[])
    if not 2<=len(S)<=10:err.append('2 to 10 scenes, please; 6 or 7 is right')
    out=[]
    for i,s in enumerate(S,1):
        o=s.get('object');d={**base.get(o,{}),**s}
        if o not in names:err.append(f'scene {i}: no object "{o}"; there are {", ".join(sorted(names))}')
        d['fx']=base.get(o,{}).get('fx',[])*('fx' not in s)+s.get('fx',[])+s.get('more_fx',[])
        if i<3:d['fx']=[f for f in d['fx'] if f['type']!='rewind'];(d.pop('break',None) if o=='keys' else None)
        d.setdefault('beats',6);d.setdefault('dark',i%2==1);d['f0']=round(x*B*30);x+=d['beats'];d['f1']=round(x*B*30)
        for k in('line','ribbon'):
            if not str(d.get(k,'')).strip():err.append(f'scene {i}: {k} is empty')
            elif len(d[k])>14:warn.append(f'scene {i}: {k} has {len(d[k])} letters and gets small; 4 to 12 is right')
        r=d.setdefault('reply',[])
        if isinstance(r,str):err.append(f'scene {i}: reply is a list of lines')
        elif len(r)>2:err.append(f'scene {i}: reply has more than 2 lines')
        elif any(len(t)>30 for t in r):warn.append(f'scene {i}: a line of the reply is long')
        if r and d.get('button') and len(r)>1:err.append(f'scene {i}: with a button only one line of reply fits')
        sec=(d['beats']-2)*B;n=len(' '.join(r).split()) if isinstance(r,list) else 0
        if i>1 and n/3.6>sec:warn.append(f'scene {i}: {n} words in {sec:.1f} s is fast reading; fewer words or more beats')
        if o=='tower' and len(d.get('args',{}).get('labels',[]))!=5:err.append(f'scene {i}: tower needs args.labels with 5 texts')
        if o=='keys' and not all(t.isascii() for t in d.get('args',{}).get('keys',[])):err.append(f'scene {i}: keys takes Latin letters only')
        if i==1 and o in names: # the first frame is the cover: the object is already there, and its movement goes on from that beat
            k=d.setdefault('from_beat',-int(-poses[o]/B//1));cut=lambda v:max(0,v-k)
            d['fx']=[{**f,**{q:cut(f[q]) for q in('from','to','beat','until') if q in f}} for f in d['fx'] if f.get('to',f.get('beat',99))>k];d['sfx']=[[n,t-k,g] for n,t,g in d.get('sfx',[]) if t>=k];d['quiet']=[[cut(a),cut(z),g] for a,z,g in d.get('quiet',[]) if z>k];d['hits']=[[t-k,g] for t,g in d.get('hits',[]) if t>=k and(t>k or t>1)]
            for q in('build','break'):
                if d.get(q):d[q]=[cut(v) for v in d[q]];d[q]=d[q] if d[q][1]-d[q][0]>.4 else None
        d['wipe']=d.get('wipe') or(out[-1].get('next_wipe') if out else None) or('pale' if d['dark'] else 'main');out.append(d)
    from_style=('social','luxury','tech','sports','food','cinematic')
    if p.setdefault('style','social') not in from_style:err.append('style: '+', '.join(from_style))
    p['scenes']=out;p['frames']=out[-1]['f1'] if out else 0
    if err:sys.exit('The plan has mistakes:\n- '+'\n- '.join(err))
    w=proj/'work';w.mkdir(exist_ok=True)
    gi=w/'.gitignore'
    if not gi.exists():gi.write_text('*\n')
    for k in('logo_png','logo_light','logo_dark'): # the same path serves Blender and the browser
        if b.get(k):
            f=w/f'{k}{Path(b[k]).suffix.lower()}';shutil.copy(proj/b[k],f);b[k]=str(f)
    page=json.loads(json.dumps(p,ensure_ascii=False))
    (w/'blender.json').write_text(json.dumps(p,ensure_ascii=False),'utf-8')
    for k in('logo_png','logo_light','logo_dark'):
        if page['brand'].get(k):page['brand'][k]='w/'+Path(page['brand'][k]).name
    import sound;page['cues']=sound.E.cuefile(sound.score(p)) # the picture follows the same kicks and hits
    (w/'resolved.json').write_text(json.dumps(page,ensure_ascii=False),'utf-8');return p,w,warn
def run(*a):
    r=subprocess.run([str(x) for x in a],capture_output=True,text=True);o=r.stdout+r.stderr
    bad=[l for l in o.splitlines() if 'Traceback' in l or 'Error' in l or l.startswith('no object')]
    if r.returncode or bad:sys.exit(o[-3000:])
    return o
def sig(p,n,*x): # everything that changes the picture of one scene; words on the page do not
    s=p['scenes'][n-1];k={q:s.get(q) for q in('object','args','dark','beats','f0','f1','shift','pose','podium','glass','from_beat')};own=Path(p['project'])/'objects.py';logo=p['brand'].get('logo_png');name=p['brand']['name']
    h=hashlib.sha256(json.dumps([k,p['brand']['colors'],p['brand'].get('mark'),name,p['bpm'],len(p['scenes']),x],sort_keys=True,ensure_ascii=False).encode())
    for f in(HERE/'stage.py',HERE/'objects.py',own,Path(logo) if logo else own):
        if f.exists():h.update(f.read_bytes())
    return h.hexdigest()[:16]
def render(p,w,mode,d,n,pct,spp,frames=()):
    if not VENV.exists():sys.exit(f'Blender is not there yet: bash {HERE}/setup.sh')
    mark=d/f'.scene{n}';s=sig(p,n,mode,pct,spp);d.mkdir(parents=True,exist_ok=True);sc=p['scenes'][n-1]
    files=[d/f'{n}.png'] if mode=='still' else[d/f'{f:04d}.png' for f in range(sc['f0']+sc['f0']%2,sc['f1'],2)]
    if not mark.exists() or mark.read_text()!=s:
        for f in files:f.unlink(missing_ok=True)
        mark.write_text(s)
    need=[f for f in files if not f.exists() and(not frames or int(f.stem) in frames)]
    if need:print(f'scene {n}: {len(need)} pictures',flush=True);run(VENV,HERE/'stage.py',w/'blender.json',mode,n,d,pct,spp,*frames)
def glow(p,src,dst,still): # bright parts of the dark scenes shine a little
    from PIL import Image,ImageFilter,ImageChops
    dst.mkdir(parents=True,exist_ok=True)
    for f in sorted(src.glob('*.png')):
        if f.name.endswith('.part.png'):continue
        o=dst/f'{f.stem}.jpg';k=int(f.stem)
        if not still and k>=p['frames'] or still and k>len(p['scenes']):continue
        if o.exists() and o.stat().st_mtime>f.stat().st_mtime:continue
        s=p['scenes'][k-1] if still else next(x for x in reversed(p['scenes']) if x['f0']<=k);i=Image.open(f).convert('RGB')
        if s['dark']:g=i.point(lambda v:max(0,min(255,int((v-150)*2.2)))).filter(ImageFilter.GaussianBlur(i.width/54));i=ImageChops.screen(i,g.point(lambda v:int(v*.32)))
        i.save(o,quality=96)
def sheet(files,out,cols,size,rtl=False):
    from PIL import Image
    W,H=size;rows=-(-len(files)//cols);s=Image.new('RGB',(cols*(W+10)+10,rows*(H+10)+10),'#15151a')
    for i,f in enumerate(files):x=i%cols;s.paste(Image.open(f).convert('RGB').resize(size,Image.LANCZOS),(10+(cols-1-x if rtl else x)*(W+10),10+i//cols*(H+10)))
    s.save(out,quality=90);print(out)
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('do',choices=['check','look','stills','moves','preview','final']);a.add_argument('project',type=Path);a.add_argument('--only',default='');a.add_argument('--percent',type=int);a=a.parse_args();proj=a.project.resolve()
    p,w,warn=resolve(proj);N=range(1,len(p['scenes'])+1);only=[int(x) for x in a.only.split(',') if x] or list(N);o=proj/'out';o.mkdir(exist_ok=True)
    for x in warn:print('note:',x)
    if a.do=='check':
        for i,s in enumerate(p['scenes'],1):print(f"{i} {s['f0']/30:5.1f} s  {s['object']:<11} {'dark ' if s['dark'] else 'light'} {s.get('who','')} {s['line']} [{s['ribbon']}]")
        n=p['frames']/2;print(f"reel {p['frames']/30:.1f} s. On 4 processors, roughly: stills {len(N)*1.7:.0f} min, preview {n*7/60:.0f} min, final {n*27/3600:.1f} h");return
    run('node',HERE/'browser.cjs',w,'labels')
    if a.do in('look','stills'):
        fast=a.do=='look';d=w/('look3d' if fast else 'still3d')
        for n in only:render(p,w,'still',d,n,40 if fast else 100,12 if fast else 48)
        shutil.rmtree(w/'still',ignore_errors=True);glow(p,d,w/'still',True);t=w/'look' if fast else o;run('node',HERE/'browser.cjs',w,'stills',t,*only);sheet([t/f'slide-{n}.png' for n in N if(t/f'slide-{n}.png').exists()],o/('look.jpg' if fast else 'sheet.jpg'),4,(540,675),True);return
    if a.do=='moves':
        fs=[]
        for n in only:
            s=p['scenes'][n-1];k=[min(s['f1']-1,round(s['f0']+(s['f1']-s['f0'])*q)) for q in(0,.12,.35,.5,.7,.85,.97)];k=sorted({x-x%2 if x-x%2>=s['f0'] else x+1 for x in k});render(p,w,'anim',w/'moves',n,25,8,k);fs+=[w/f'moves/{x:04d}.png' for x in k]
        sheet(fs,o/'moves.jpg',7,(200,356));return
    fin=a.do=='final';pct=a.percent or(100 if fin else 50);d=w/('final3d' if fin else 'preview3d')
    for n in only:render(p,w,'anim',d,n,pct,10 if fin else 8)
    miss=[i for i,s in enumerate(p['scenes'],1) if any(not(d/f'{f:04d}.png').exists() for f in range(s['f0']+s['f0']%2,s['f1'],2))]
    if miss:sys.exit(f'scenes {miss} are not rendered yet; run again without --only')
    shutil.rmtree(w/'pic',ignore_errors=True);glow(p,d,w/'pic',False);fr=w/'frames';shutil.rmtree(fr,ignore_errors=True);run('node',HERE/'browser.cjs',w,'frames',fr,2 if fin else 1)
    import sound;sound.build(p,w/'sound.wav');(w/'score.json').write_text(json.dumps(sound.score(p)));f=o/('final-4k.mp4' if fin else 'preview.mp4')
    run('ffmpeg','-v','error','-y','-framerate',30,'-i',fr/'%04d.jpg','-i',w/'sound.wav','-ar',48000,'-c:v','libx264','-crf',17 if fin else 18,'-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',f);print(f);sound.E.check(sound.score(p),w/'sound.wav',proj)
    sheet([fr/f'{k:04d}.jpg' for k in range(0,p['frames'],15)],o/'reel-sheet.jpg',12,(216,384))
main()
