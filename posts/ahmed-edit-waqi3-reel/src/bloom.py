"""python bloom.py renders pic - a soft glow on the bright parts of the dark scenes"""
import sys;from pathlib import Path;from PIL import Image,ImageFilter,ImageChops
F=[0,0,6,12,18,24,30,36,44];F=[round(b*60/110*30) for b in F];i,o=map(Path,sys.argv[1:3]);o.mkdir(parents=True,exist_ok=True)
for f in sorted(i.glob('*.png')):
    if (o/f'{f.stem}.jpg').exists():continue
    p=Image.open(f).convert('RGB');n=max(k for k in range(1,8) if F[k]<=int(f.stem))
    if n%2:g=p.point(lambda v:max(0,min(255,int((v-150)*2.2)))).filter(ImageFilter.GaussianBlur(p.width/54));p=ImageChops.screen(p,g.point(lambda v:int(v*.34)))
    p.save(o/f'{f.stem}.jpg',quality=96)
