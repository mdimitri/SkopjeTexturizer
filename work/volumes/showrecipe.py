from pathlib import Path
import cv2,numpy as np,json
from PIL import Image,ImageDraw,ImageFont
root=Path('work/volumes/bench')
pictures=json.loads((root/'sample.json').read_bytes())['images']
palette=np.array([[101,111,125],[46,209,255],[255,144,38],[166,239,98],[162,127,255],[238,104,181],[51,62,77]],np.uint8)
names=['Wall / unassigned','Window','Balcony','Door / shop','Blind','Trim / pillar','Background']
cols=['Rectified photo','App  /  Xpitfire','Xpitfire  /  tiled','Marco CMP  /  default','Grounded SAM 2  /  joint']
xpit=[0,6,0,1,3,5,5,2,4,5,5,5,3]
mapping=[None,xpit,xpit,[6,0,1,3,2,6],[0,1,2,3]]
def font(n,b=False):return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib' if b else 'segoeui')+'.ttf',n)
bg=(13,19,29)
def board(lo,hi):
    w=354
    h=332
    W=5*w+28
    pic=Image.new('RGB',(W,152+(hi-lo)*(h+44)),bg)
    d=ImageDraw.Draw(pic)
    d.text((19,9),'SKOPJE   /   FACADE PARTS     %02d - %02d'%(lo+1,hi),fill='#e8f3ff',font=font(25,1))
    d.text((W-20,14),'Same visible area in every column   /   SAM prompts target openings and balconies',fill='#acbdd1',font=font(19),anchor='rt')
    x=20
    for i,n in enumerate(names):
        d.rounded_rectangle((x,61,x+23,82),3,tuple(palette[i]))
        d.text((x+33,57),n,font=font(19))
        x+=int(d.textlength(n,font=font(19)))+88
    for j,title in enumerate(cols):
        d.text((w*j+w//2+14,105),title,font=font(23,1),anchor='mt')
    for i in range(lo,hi):
        r=pictures[i]
        f=root/('%02d'%(i+1))
        y=142+(i-lo)*(h+44)
        d.line((18,y,W-18,y),fill='#405168')
        d.text((20,y+4),'%02d    %s    /    %s    /    wall %d    /    %.0f%% coverage'%(i+1,r['name'],r['osm'],r['face'],r['coverage']*100),fill='#cddced',font=font(18,1))
        valid=np.array(Image.open(f/'use.png'))>0
        for j,key in enumerate(['input','native','cmp','recipe','joint']):
            raw=np.array(Image.open(f/(key+'.png')))
            data=raw if not j else palette[np.asarray(mapping[j])[raw]]
            data[~valid]=bg
            m=Image.fromarray(data)
            m.thumbnail((w-10,h-4),Image.Resampling.LANCZOS)
            pic.paste(m,(14+w*j+(w-m.width)//2,y+36+(h-m.height)//2))
            if j:Image.fromarray(data).save(f/(key+'-color.png'))
    return pic
for i in range(2):
    b=board(i*5,i*5+5)
    b.save(root/('second-pass-%d.jpg'%(i+1)),quality=96,subsampling=0)
board(0,10).save(root/'second-pass.jpg',quality=96,subsampling=0)
