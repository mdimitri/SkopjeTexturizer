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
    if sys.argv[1:]==["3"]:
        rc.html=rc.html.replace("scene.add(new T.HemisphereLight", """
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
sun.castShadow=true;
sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-44,right:44,top:44,bottom:-44,near:1,far:170});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias=.018;
sun.shadow.bias=-.00015;
scene.add(new T.HemisphereLight""").replace("1.98),sun","1.52),sun").replace("scene.add(mesh);","mesh.receiveShadow=mesh.castShadow=floor.receiveShadow=true;scene.add(mesh);")
    for number in [72,70,68]:
        rc.root=base/str(number)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[ids[number]]
        h=plans[number][2]*2.86+4
        rc.review([int(i) for i in sys.argv[1:]],generator=partial(build,number),project=partial(pose,number=number),
                  extra=[[12,h+50,16,None,h,42],[-41,37,-61,None,h/2,49],[49,39,55,None,h/2,49],[19,h+12,26,None,h-4,38],[3,3,22,None,2.85,43],[-12,h+12,-26,None,h-4,38],[-3,3,-22,None,2.85,43]],finish=partial(sheet,number))
    if "3" in sys.argv[1:]:
        from PIL import ImageFont
        font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",17)
        for label in ["street","roofs","entries"]:
            out=Image.new("RGB",(1440,3*439),"#172337")
            for j,(number,index) in enumerate([(72,1),(70,3),(68,2)]):
                views=data[ids[number]]['views']
                folder=base/str(number)
                size=len(views)
                def view(i):
                    return Image.open(folder/f"3_{i}.jpg")
                rear=number==68
                if label=="street":
                    pair=[Image.open(views[index][0]),view(index)]
                    title=f"Photo {index:02}    /    Street reconstruction"
                elif label=="roofs":
                    crop={68:(148,127,314,293),70:(146,124,312,290),72:(172,158,338,324)}[number]
                    pair=[Image.open(folder/"satellite.jpg").crop(crop),view(size+(5 if rear else 3))]
                    title="Satellite crop, north up    /    Roof and upper terraces, oblique"
                else:
                    pair=[view(size+(6 if rear else 4)),view(size+(1 if rear else 2))]
                    title="Entrance detail    /    Inferred massing"
                y=439*j
                ImageDraw.Draw(out).text((15,y+7),f"ASNOM {number}    |    {title}",fill="white",font=font)
                for k,im in enumerate(pair):
                    width=round(405*im.width/im.height)
                    out.paste(im.resize((width,405),Image.Resampling.LANCZOS),(720*k+(720-width)//2,y+34))
            out.save(base/f"brick_{label}03.jpg",quality=95)
