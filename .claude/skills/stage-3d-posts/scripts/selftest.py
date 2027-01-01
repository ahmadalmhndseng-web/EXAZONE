"""Checks without rendering: python3 selftest.py  (add --render for one small picture of every object, about 2 minutes)"""
import json,shutil,subprocess,sys,tempfile;from pathlib import Path
H=Path(__file__).resolve().parent;M=H/'make.py';n=0
def run(p,do='check',*a):
    r=subprocess.run([sys.executable,M,do,p,*a],capture_output=True,text=True);return r.returncode,r.stdout+r.stderr
def ok(c,w):
    global n;n+=1
    if not c:sys.exit(f'FAILED: {w}')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'a';shutil.copytree(H.parent/'examples/ahmed-edit',p);plan=json.loads((p/'plan.json').read_text('utf-8'))
    def w(x):(p/'plan.json').write_text(json.dumps(x,ensure_ascii=False),'utf-8')
    c,o=run(p);ok(c==0 and 'reel 24.0 s' in o,o)
    r=json.loads((p/'work/resolved.json').read_text('utf-8'));ok([s['f0'] for s in r['scenes']]==[0,98,196,295,393,491,589] and r['frames']==720,'frames');ok(r['scenes'][4]['wipe']=='main','the sheet after phone_logo')
    for change,word in((lambda x:x['brand']['colors'].update(main='red'),'#rrggbb'),(lambda x:x['scenes'][1].update(object='xx'),'no object'),(lambda x:x['scenes'][5].update(args={}),'labels'),(lambda x:x['scenes'][4].update(args={'keys':['كنترول','Z']}),'Latin'),(lambda x:x['brand'].update(logo_png='no.png'),'no file')):
        x=json.loads(json.dumps(plan));change(x);w(x);c,o=run(p);ok(c!=0 and word in o,f'{word}: {o}')
    x=json.loads(json.dumps(plan));x['scenes'][0]['object']='clock';x['brand']['colors']={'main':'#ffd400'};w(x);c,o=run(p);ok(c==0,o);r=json.loads((p/'work/resolved.json').read_text('utf-8'));ok(r['scenes'][0]['from_beat']==3 and r['brand']['colors']['onmain']!='#ffffff','cover and contrast')
    if '--render' in sys.argv:
        S=[{'object':k,'line':'تجربة','ribbon':'المجسم','reply':['سطر'],'args':{'labels':list('12345')} if k=='tower' else {}} for k in('bomb','clock','crystal','phone_logo','keys','tower','gift','coins','logo')]
        x=json.loads(json.dumps(plan));x['scenes']=S;w(x);c,o=run(p,'look');ok(c==0 and len(list((p/'work/look').glob('*.png')))==9,o);shutil.copy(p/'out/look.jpg',Path.cwd()/'selftest.jpg')
print(f'{n} checks passed')
