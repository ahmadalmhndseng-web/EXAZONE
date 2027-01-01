from PIL import Image
from pathlib import Path
d=Path(__file__).resolve().parent.parent
s=Image.new('RGB',(4*540+50,2*675+30),'#120726')
for n in range(1,8):
    i=Image.open(d/f'slide-{n}.png').convert('RGB').resize((540,675),Image.LANCZOS);k=n-1
    s.paste(i,(10+(3-k%4)*550,10+(k//4)*685))
s.save(d/'sheet.jpg',quality=92)
