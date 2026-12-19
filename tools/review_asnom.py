"""Render and inspect the Jane Sandanski brick towers from their own cameras."""
import json,sys,math
from functools import partial
from pathlib import Path
from PIL import Image,ImageDraw
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.brick_towers import build,plans

data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
ids={68:'osm_38003235',70:'osm_38003230',72:'osm_38003238'}
base=Path('overfittedExports/renders/jane_sandanski')
def pose(v,number):
    a,b=data[ids[number]]['center']
    e=(v[2]-b)*82727
    n=(v[1]-a)*111319
    deg=35.87-(90 if number==72 else 0)
    t=math.radians(deg)
    shift=5.1 if number==72 and math.hypot(e,n)<26 else 0
    return [math.cos(t)*e-math.sin(t)*n,2.45,-math.sin(t)*e-math.cos(t)*n+shift,float(v[4])-deg,float(v[5]),float(v[6])]
def sheet(number,stage):
    views=data[ids[number]]['views']
    count=len(views)
    choices={68:[2,10],70:[3,0],72:[1,3]}
    root=base/str(number)
    for name,indices,w,cols in [('review',choices[number]+[count,count+1],455,1),('all',range(count),155,3)]:
        h=round(w*9/16)
        out=Image.new('RGB',(w*2*cols,(h+20)*math.ceil(len(indices)/cols)),'#18273c')
        for j,i in enumerate(indices):
            x=j%cols*w*2;y=j//cols*(h+20)
            a=views[i][0] if i<count else root/'satellite.jpg' if i==count else root/f'{stage}_{count+2}.jpg'
            for k,src in enumerate([a,root/f'{stage}_{i}.jpg']):
                im=Image.open(src).convert('RGB');im.thumbnail((w,h))
                out.paste(im,(x+k*w+(w-im.width)//2,y+20))
            label=f'Camera {i:02} and reconstruction' if i<count else 'Overhead and roof' if i==count else 'Orbit study   /   inferred surfaces'
            ImageDraw.Draw(out).text((x+5,y+2),f'ASNOM {number}   /   {label}   /   {stage:02}','white')
        out.save(root/f'{name}{stage}.jpg',quality=94)
if __name__=='__main__':
    for number in [72,70,68]:
        rc.root=base/str(number)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[ids[number]]
        h=plans[number][2]*2.86+4
        rc.review([int(i) for i in sys.argv[1:]],generator=partial(build,number),project=partial(pose,number=number),
                  extra=[[12,h+50,16,None,h,42],[-41,37,-61,None,h/2,49],[49,39,55,None,h/2,49]],finish=partial(sheet,number))
