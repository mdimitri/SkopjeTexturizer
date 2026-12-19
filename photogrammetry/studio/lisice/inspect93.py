from all_sites import *
from PIL import Image,ImageDraw
stage=Path('work/novo93_refine')
for j in range(4):
 im=Image.new('RGB',(1184,8*132),'#192d36')
 for i,s in enumerate(sites[j*24:j*24+24]):
    x,y=i%3*395,i//3*132;f=stage/s['stem']
    ImageDraw.Draw(im).text((x+3,y+1),str(s['page'])+'   '+s['name'],fill='white')
    p=f/(s['stem']+'-both-sides.jpg')
    if not p.exists():continue
    a=Image.open(p)
    im.paste(a.crop((0,31,1504,453)).resize((392,110)),(x,y+18))
 im.save(d/f'sweep{j}.jpg',quality=95)
for n in [26,27,28,72]:
 s=sites[n-8];f=stage/s['stem']
 if not (f/'oblique.jpg').exists():continue
 im=Image.new('RGB',(1024,576))
 for i,p in enumerate([f/'cycle2.jpg' if n!=72 else source(s)/(f.name+'-both-sides.jpg'),f/'cycle3.jpg',f/'oblique.jpg',f/'overhead.jpg']):
    a=Image.open(p)
    if a.width==1504:a=a.crop((0,31,752,453))
    im.paste(a.resize((512,288)),(i%2*512,i//2*288))
 im.save(d/f'new{n}.jpg',quality=95)
