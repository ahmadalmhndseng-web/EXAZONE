"""Downloads what art.json lists, cuts it out with a white scissor edge and makes the paper. Output in tex/."""
import cv2,json,os,urllib.request,numpy as np
A=json.load(open('art.json')); rng=np.random.default_rng(5); os.makedirs('art/raw',exist_ok=True); os.makedirs('tex',exist_ok=True)
def load(a):
    if 'file' in a:  # a picture of the client's own, beside art.json; cut out already (PNG with a clear ground) or not
        im=cv2.imread(a['file'],cv2.IMREAD_UNCHANGED); assert im is not None,'cannot read '+a['file']; return im if im.ndim==3 else cv2.cvtColor(im,cv2.COLOR_GRAY2BGR)
    url=a['url']
    f='art/raw/'+url.split('/')[-1]
    if not os.path.exists(f): urllib.request.urlretrieve(url,f+'.part'); os.rename(f+'.part',f)
    im=cv2.imread(f); assert im is not None,'cannot read '+f; return im
def part(im,c): h,w=im.shape[:2]; return im[int(c[0]*h):int(c[1]*h),int(c[2]*w):int(c[3]*w)]
def style(im,k):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    if k=='own': return im  # a product or a logo keeps its colours
    if k=='color': h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype(np.float32); h[...,1]*=.75; return cv2.cvtColor(h.clip(0,255).astype(np.uint8),cv2.COLOR_HSV2BGR)
    if k=='photo':  # halftone print
        g=cv2.createCLAHE(3,(8,8)).apply(g.astype(np.uint8)).astype(np.float32); y,x=np.mgrid[:g.shape[0],:g.shape[1]]; c=max(5,g.shape[1]/330); u,v=(x+y)*.7071,(x-y)*.7071
        d=(np.cos(6.2832*u/c)+np.cos(6.2832*v/c))*.25+.5; q=np.clip(g/255*1.25+.02,0,1); t=(.65/(1+np.exp(-(q-d)*9))+.35*q)[...,None]
    else: lo,hi=np.percentile(g,1),np.percentile(g,80); t=np.clip((g-lo)/(hi-lo),0,1)[...,None]  # engraving
    return (np.array([28,30,34])*(1-t)+np.array([214,232,243])*t).astype(np.uint8)
def mask(im,a):
    m=np.zeros(im.shape[:2],np.uint8)
    if 'polygon' in a: cv2.fillPoly(m,[np.array(a['polygon'],np.int32)],255); return m
    # auto: the biggest inked thing on clean paper, inside box [x0,y0,x1,y1]
    x0,y0,x1,y1=a.get('box',[0,0,im.shape[1],im.shape[0]]); g=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(0,0),1.2); bg=np.percentile(g,85); k=(g<bg*.84).astype(np.uint8)*255; z=np.zeros_like(k); z[y0:y1,x0:x1]=k[y0:y1,x0:x1]
    r=a.get('close',9); e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r)); z=cv2.morphologyEx(z,cv2.MORPH_CLOSE,e); cs,_=cv2.findContours(z,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); big=max(cs,key=cv2.contourArea)
    n,l,s,_=cv2.connectedComponentsWithStats(z); i=1+int(np.argmax(s[1:,4])); m[l==i]=255
    inv=255-m; n,l,s,_=cv2.connectedComponentsWithStats(inv,connectivity=4)  # fill the paper inside the drawing, keep big gaps open
    for j in range(1,n):
        if s[j,4]<a.get('fill',.004)*m.size: m[l==j]=255
    return m
for n,a in A['cutouts'].items():
    im=part(load(a),a.get('crop',[0,1,0,1])); clear=im.shape[2]==4 and im[...,3].min()<128; m=im[...,3].copy() if clear else np.full(im.shape[:2],255,np.uint8) if a.get('whole') else mask(im[...,:3],a); im=im[...,:3].copy(); rgb=style(im,a.get('style','engraving')); b=max(4,int(a.get('border',.011)*max(np.ptp(np.where(m)[0]),np.ptp(np.where(m)[1])))); p=b*3
    rgb=cv2.copyMakeBorder(rgb,p,p,p,p,cv2.BORDER_REPLICATE); m=cv2.GaussianBlur(cv2.copyMakeBorder(m,p,p,p,p,cv2.BORDER_CONSTANT),(0,0),1.5)
    o=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*b+1,)*2)); cs,h=cv2.findContours((o>127).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); o[:]=0
    cv2.drawContours(o,[cv2.approxPolyDP(c,b*.25,True) for c in cs],-1,255,-1,hierarchy=h) if len(cs)<2 else cv2.fillPoly(o,[cv2.approxPolyDP(c,b*.25,True) for c in cs],255)
    o=cv2.GaussianBlur(o,(0,0),1.3); t=(m/255.)[...,None]; out=np.dstack([(rgb*t+(np.array([222,236,244.])+rng.normal(0,4,m.shape)[...,None])*(1-t)).clip(0,255),o]); ys,xs=np.where(o>8); out=out[ys.min():ys.max()+1,xs.min():xs.max()+1].astype(np.uint8)
    s=min(1,1300/max(out.shape[:2])); out=cv2.resize(out,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); cv2.imwrite(f'tex/{n}.png',out)
    print(n,'size',out.shape[1],'x',out.shape[0],'| a point (x,y) in the crop is ((x%+d)*%.3f, (y%+d)*%.3f) in the cut-out'%(p-xs.min(),s,p-ys.min(),s))
W,H=A.get('size',[2000,1160])
def noise(s): return cv2.resize(rng.normal(size=(int(H/s)+2,int(W/s)+2)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
def paper(n,c,f=.05,cr=.05):
    fib=np.zeros((H,W),np.float32); yy,xx=np.mgrid[:H,:W].astype(np.float32); k=0
    for _ in range(900): x,y,a,l=rng.integers(0,W),rng.integers(0,H),rng.uniform(0,6.3),rng.uniform(8,35); cv2.line(fib,(int(x),int(y)),(int(x+l*np.cos(a)),int(y+l*np.sin(a))),float(rng.choice([-1,1])),1,cv2.LINE_AA)
    for _ in range(9): a=rng.uniform(0,3.14); d=(xx-rng.uniform(0,W))*np.cos(a)+(yy-rng.uniform(0,H))*np.sin(a)+noise(200)*14; k=k+np.where(d>0,1,-1)*np.exp(-np.abs(d)/22)*rng.uniform(.3,1)
    v=1+f*(noise(1)*.35+noise(3)*.3+noise(40)*.35+noise(250)*.5+.8*fib)+cr*k; cv2.imwrite(f'tex/{n}.jpg',(np.array(c,np.float32)[::-1]*v[...,None]).clip(0,255).astype(np.uint8),[1,93]); return v
PAL=dict(cream=(233,220,192),red=(190,38,34),black=(33,31,32),gold=(214,160,62),ochre=(196,118,62),kraft=(186,150,104),white=(244,238,224),blue=(120,150,152)); PAL.update({k:tuple(v) for k,v in A.get('papers',{}).items()})
for n,c in PAL.items(): v=paper(n,c,*((.13,.16) if sum(c)<150 else (.03,.03) if n=='white' else ()))
v=paper('cream',PAL['cream'])
for n,a in A.get('pages',{}).items():  # real book page as background
    g=cv2.cvtColor(part(load(a),a['crop'])[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32); s=max(W/g.shape[1],H/g.shape[0]); g=cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)[:H,:W]
    g=1-a.get('strength',.55)*(1-np.clip(g/cv2.GaussianBlur(cv2.dilate(g,np.ones((15,15))),(0,0),20),0,1)); cv2.imwrite(f'tex/{n}.jpg',(np.array(PAL['cream'],np.float32)[::-1]*(v*g)[...,None]).clip(0,255).astype(np.uint8),[1,93])
json.dump(dict(cutouts=list(A['cutouts']),papers=list(PAL)+list(A.get('pages',{}))),open('tex/list.json','w'))
