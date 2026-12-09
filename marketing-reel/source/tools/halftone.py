import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
out=sys.argv[1]
items={'head':'🗿','eye':'👁️','mega':'📢','ear':'🙉','cart':'🛒','coin':'🪙','money':'💰','heart':'🫀','mirror':'🪞','bulb':'💡','bag':'🛍️','phone':'📱','skull':'💀','tag':'🏷️'}
font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109)
S=900
for name,ch in items.items():
    im=Image.new('RGBA',(220,220),(0,0,0,0))
    ImageDraw.Draw(im).text((110,110),ch,font=font,embedded_color=True,anchor='mm')
    im=im.crop(im.getbbox())
    w,h=im.size; sc=S/max(w,h)
    im=im.resize((int(w*sc),int(h*sc)),Image.LANCZOS)
    a=np.array(im.split()[3]).astype(float)/255
    g=np.array(ImageOps.grayscale(im.convert('RGB'))).astype(float)/255
    g=np.clip((g-0.5)*1.5+0.58,0,1)  # contrast
    # halftone: rotated grid of dots, dot radius from darkness
    H,W=g.shape; cell=11; ang=np.deg2rad(45)
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    u=xx*np.cos(ang)+yy*np.sin(ang); v=-xx*np.sin(ang)+yy*np.cos(ang)
    cu=(np.floor(u/cell)+0.5)*cell; cv=(np.floor(v/cell)+0.5)*cell
    d=np.hypot(u-cu,v-cv)
    gb=np.array(Image.fromarray((g*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(float)/255
    r=np.sqrt(1-gb)*cell*0.72
    ink=np.clip(r-d+0.8,0,1)
    paper=np.array([236,226,210]); inkc=np.array([22,14,14])
    rgb=paper*(1-ink[...,None])+inkc*ink[...,None]
    # sticker edge: dilate alpha for white border
    am=Image.fromarray((a*255).astype(np.uint8))
    border=np.array(am.filter(ImageFilter.MaxFilter(15))).astype(float)/255
    rgba=np.dstack([rgb, np.maximum(a,border)*255]).astype(np.uint8)
    # edge region where only border -> paper color
    res=Image.fromarray(rgba,'RGBA')
    res.save(f'{out}/{name}.png')
    print(name,res.size)
