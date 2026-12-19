"""Local, resumable split_blocks review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.split_blocks import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={15:[3,5,0],17:[0,1,10],19:[4,3,5]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    if num==15 and x>20:x-=3.2
    if num==17 and -10<x<0:x-=5.1
    if num==19:x-=2.2 if x<0 else -2
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['entries','compare'] if stage>=2 else [])+(['doors','junctions','progress'] if stage==3 else []):
        out=Image.new("RGB",(1344,414*len(PLANS)),"#152337")
        for j,(num,(key,w,d,n,deg)) in enumerate(PLANS.items()):
            v=data[key]['views']
            count=len(v)
            root=base/str(num)
            def im(i,s=stage):return Image.open(root/f"{s}_{i}.jpg")
            idx=views[num][int(name=="second")]
            if name in ('street','second'):
                pair=[Image.open(v[idx][0]),im(idx)]
                label=f'Camera {idx:02}   /   pass {stage:02}'
            elif name=='entries':
                pair=[im(count+4),im(count+5)]
                label="Street elevation and roof junctions"
            elif name=='compare':
                pair=[im(idx,stage-1),im(idx)]
                label=f"Pass {stage-1:02}   /   pass {stage:02}, same camera"
            elif name=='doors':
                pair=[im(count+6),im(count+7)]
                label="Loggias and inferred entrance"
            elif name=='junctions':
                pair=[im(count+8),im(count+9)]
                label="End gables and roof connections"
            elif name=='progress':
                pair=[im(count+4,s) for s in (2,3)]
                label="Parking elevation    /    pass 02 and pass 03"
            elif name=='detail':
                i=views[num][2]
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg').crop((100,100,410,410)),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((115,176,395,334)),im(count+3)]
                label="Roof tile and model in local coordinates"
            elif name=='orbit':
                pair=[im(count+1),im(count+2)]
                label="Two sides    /    partly inferred elevations"
            else:
                pair=[im(count+1,s) for s in range(stage+1)]
                label="Envelope and successive reconstructions"
            ImageDraw.Draw(out).text((12,414*j+7),f'Jane Sandanski {num}    |    {label}',font=font,fill='white')
            width=1344//len(pair)
            for k,src in enumerate(pair):
                scale=min(width/src.width,378/src.height)
                pic=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS)
                out.paste(pic,(k*width+(width-pic.width)//2,j*414+34+(378-pic.height)//2))
        out.save(base/f'split_blocks_{name}{stage}.jpg',quality=95)
def review(stages):
    rc.html=rc.html.replace("45,76,53","34,57,-56").replace("scene.add(new T.HemisphereLight", """
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
sun.castShadow=true;
sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-58,right:58,top:58,bottom:-58,near:1,far:180});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias=.021;
sun.shadow.bias=-.00015;
scene.add(new T.HemisphereLight""").replace("1.98),sun","1.68),sun").replace("scene.add(mesh);","mesh.receiveShadow=mesh.castShadow=floor.receiveShadow=true;scene.add(mesh);")
    for num,(key,w,d,n,deg) in PLANS.items():
        rc.root=base/str(num)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[key]
        h=n*2.86
        count=len(rc.r['views'])
        extra=[[22,h+56,33,None,h-7,37],[-29,h+2,57,None,h*.49,36],[29,h+4,-57,None,h*.49,36],[0,h+131,.01,None,h,13],
               [0,10,57,None,h*.5,36],[17,h+12,26,None,h-2,49]]
        if 3 in stages:
            rows=build(num,stage=3)
            x,_,z=next(r[:3] for r in rows if r[7]=='portal' and r[2]>0)
            balcony=next(r[0] for r in rows if r[7]=='slab' and abs(r[0])<w*.29 and r[2]>0)
            extra.extend([[balcony,11,18,0,4,50],[x+.48,1.81,z+7.6,-4,0,38],
                          [17,h+12,21,None,h-1,54],[-15,h+22,-18,None,h-1,49]])
        rc.review(stages,generator=partial(build,num),project=partial(camera,num),extra=extra,
            baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
