"""python3 sheet.py                      check.jpg from the frames in shots/
python3 sheet.py art/raw/a.jp2 b.jpg     check.jpg from images
python3 sheet.py grid art/raw/a.jp2 y0 y1 x0 x1   grid.jpg: that part of the page (fractions 0..1) with pixel lines, to read polygon points from"""
import cv2,sys,glob,numpy as np
a=sys.argv[1:]
if a and a[0]=='grid':
    im=cv2.imread(a[1]); h,w=im.shape[:2]; c=[float(x) for x in a[2:6]] or [0,1,0,1]
    im=im[int(c[0]*h):int(c[1]*h),int(c[2]*w):int(c[3]*w)]; h,w=im.shape[:2]; s=1500/max(h,w); st=100 if max(h,w)<2600 else 200; o=cv2.resize(im,None,fx=s,fy=s)
    for v in range(st,w,st): cv2.line(o,(int(v*s),0),(int(v*s),o.shape[0]),(0,0,255),1); cv2.putText(o,str(v),(int(v*s)+2,12),0,.45,(255,0,0),1)
    for v in range(st,h,st): cv2.line(o,(0,int(v*s)),(o.shape[1],int(v*s)),(0,0,255),1); cv2.putText(o,str(v),(2,int(v*s)-2),0,.45,(255,0,0),1)
    cv2.imwrite('grid.jpg',o); print('crop is',w,'x',h); sys.exit()
F=a or sorted(glob.glob('shots/*.jpg')); tall=not a and F and (lambda s:s[0]>s[1])(cv2.imread(F[0]).shape); n=2 if not a and not tall else 4; W=960 if n==2 else 480 if tall else 440; T=[]
for f in F:
    im=cv2.imread(f)
    if im is None: print('cannot read',f); continue
    H=int(W*.5625) if n==2 else 853 if tall else 560; s=min(W/im.shape[1],H/im.shape[0]); t=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); c=np.full((H+(0 if n==2 else 30),W,3),255,np.uint8); c[:t.shape[0],:t.shape[1]]=t
    if a: cv2.putText(c,f[-38:],(4,H+20),0,.5,(0,0,200),1)
    T.append(c)
while len(T)%n: T.append(T[0]*0+255)
cv2.imwrite('check.jpg',np.vstack([np.hstack(T[i:i+n]) for i in range(0,len(T),n)]))
