"""Only local GPU review outputs. No catalog or release package writes."""
import math,json,sys
from functools import partial
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.ochre import PLANS, build
from PIL import Image,ImageDraw,ImageFont

data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
base=rc.root.parent
indices={65:[7,4,3],63:[2,0,10],61:[8,11,15]}
def project(v,num):
    key,_,_,_,deg=PLANS[num]
    a,b=data[key]['center']
    e,n=(v[2]-b)*82727,(v[1]-a)*111319
    t=math.radians(deg)
    near=num==65 and math.hypot(e,n)<34 and abs(float(v[4])-deg)<34
    return [math.cos(t)*e-math.sin(t)*n,2.4,-math.sin(t)*e-math.cos(t)*n+(3 if near else 0),float(v[4])-deg+(13 if near else 0),float(v[5]),float(v[6])]
def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',17)
    names=['street','roof','sequence','orbit']
    if stage==3:names.extend(['entries','plan'])
    for name in names:
        out=Image.new('RGB',(1260,3*388),'#192637')
        for j,(num,(key,w,d,n,deg)) in enumerate(PLANS.items()):
            views=data[key]['views']
            count=len(views)
            root=base/str(num)
            def im(i,s=stage):return Image.open(root/f'{s}_{i}.jpg')
            idx=indices[num][0]
            if name=='street':
                pair=[Image.open(views[idx][0]),im(idx)]
                label=f'Camera {idx:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg').crop((114,105,396,387)),im(count)]
                label='North-up satellite    /    oblique roof study'
            elif name=='entries':
                pair=[im(count+3,2),im(count+3)]
                label='Entrance   /   pass 02 and pass 03'
            elif name=='plan':
                x,y={65:(258,228),63:(252,226),61:(268,230)}[num]
                pair=[Image.open(root/'satellite.jpg').crop((x-89,y-89,x+89,y+89)),im(count+4).crop((210,0,750,540))]
                label='North up   /   overhead tile and roof plan'
            elif name=='orbit':
                pair=[im(count+1),im(count+2)]
                label='Entrance side   /   inferred rear'
            elif stage==3:
                pair=[im(count+1,s) for s in (2,3)]
                label="Pass 02    /    revised massing"
            else:
                pair=[im(count+1,s) for s in range(stage+1)]
                label='Envelope    /    wall bays    /    refinement'
            width=1260//len(pair)
            ImageDraw.Draw(out).text((12,388*j+6),f'JANE SANDANSKI {num}    |    {label}',font=font,fill='white')
            for k,src in enumerate(pair):
                scale=min(width/src.width,354/src.height)
                pic=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS)
                out.paste(pic,(k*width+(width-pic.width)//2,j*388+30+(354-pic.height)//2))
        out.save(base/f'ochre_{name}{stage}.jpg',quality=95)
def review(stages):
    rc.html=rc.html.replace("scene.add(new T.HemisphereLight", """
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
sun.castShadow=true;
sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-48,right:48,top:48,bottom:-48,near:1,far:170});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias=.018;
sun.shadow.bias=-.00015;
scene.add(new T.HemisphereLight""").replace("1.98),sun","1.61),sun").replace("scene.add(mesh);","mesh.receiveShadow=mesh.castShadow=floor.receiveShadow=true;scene.add(mesh);")
    for num,(key,w,d,n,deg) in PLANS.items():
        rc.root=base/str(num)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[key]
        h=4+(n-1)*2.86
        count=len(rc.r['views'])
        extra=[[22,h+44,27,None,h-1,45],[40,h*.78,66,None,h*.51,51],[-49,h*.88,-61,None,h*.51,51],[3,4,29,None,3,43]]
        if 3 in stages:
            theta=math.radians(deg)
            extra+=[[.05*math.sin(theta),h+190,.05*math.cos(theta),None,h,11.6],
                    [-19,h+26,-33,None,h-3,49]]
        rc.review(stages,generator=partial(build,num),project=partial(project,num=num),extra=extra,
            baseline=indices[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
