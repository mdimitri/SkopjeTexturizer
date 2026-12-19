"""Local, resumable core_blocks review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.core_blocks import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={74:[0,2,13],64:[2,5,4]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    if num==74 and z>0:
        z+=3.8
        if -5<x<6:x-=2
    if num==64 and z<0:x-=1.52
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['entries','compare'] if stage>=2 else [])+(['doors','junctions','progress'] if stage>=2 else [])+(['close','tops'] if stage==3 else []):
        out=Image.new("RGB",(1344,414*len(PLANS)),"#152337")
        for j,(num,(key,w,d,n,deg)) in enumerate(PLANS.items()):
            v=data[key]['views']
            count=len(v)
            root=base/('core'+str(num))
            def im(i,s=stage):return Image.open(root/f"{s}_{i}.jpg")
            idx=views[num][int(name=="second")]
            if name in ('street','second'):
                pair=[Image.open(v[idx][0]),im(idx)]
                label=f'Camera {idx:02}   /   pass {stage:02}'
            elif name=='close':
                pair=[im(count+10),im(count+11)]
                label="Balcony stack and commercial threshold"
            elif name=='tops':
                pair=[im(count+12),im(count+13)]
                label="Tower heads and intersecting roofs"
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
                pair=[im(count+4,s) for s in (stage-1,stage)]
                label=f"Street elevation    /    pass {stage-1:02} and pass {stage:02}"
            elif name=='detail':
                i=views[num][2]
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg').crop((47,47,463,463)),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((30,128,480,382)),im(count+3)]
                label="Roof tile and model in local coordinates"
            elif name=='orbit':
                pair=[im(count+1),im(count+2)]
                label="Two sides    /    partly inferred elevations"
            else:
                pair=[im(count+1,s) for s in range(stage+1)]
                label="Envelope and successive reconstructions"
            ImageDraw.Draw(out).text((12,414*j+7),f'ASNOM {num}    |    {label}',font=font,fill='white')
            width=1344//len(pair)
            for k,src in enumerate(pair):
                scale=min(width/src.width,378/src.height)
                pic=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS)
                out.paste(pic,(k*width+(width-pic.width)//2,j*414+34+(378-pic.height)//2))
        out.save(base/f'core_blocks_{name}{stage}.jpg',quality=95)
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
        rc.root=base/('core'+str(num))
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[key]
        h=n*2.86
        count=len(rc.r['views'])
        s=1 if num==74 else -1
        extra=[[18,h+84,49*s,None,h-7,33],[-41,h+8,78*s,None,h*.49,35],[42,h+9,-78*s,None,h*.49,35],[0,h+172,.01,None,h,16],
               [0,10,84*s,None,h*.5,33],[24,h+20,29*s,None,h-1,58],
               [-w*.375,9,24*s,0 if s==1 else 180,6,56],[-w*.375+3,2,20*s,-6 if s==1 else 186,2,39],
               [-w*.34,h+12,23*s,0 if s==1 else 180,-31,48],[17,h+31,-37*s,None,h-1,53]]
        if 3 in stages:
            extra.extend([[-w*.125+3.7,14,23*s,0 if s==1 else 180,6,43],
                          [-w*.125+5,2.1,21*s,0 if s==1 else 180,1,39],
                          [-w*.125,h+8,20*s,0 if s==1 else 180,-32,45],
                          [4,h+16,27*s,None,h,47]])
        rc.review(stages,generator=partial(build,num),project=partial(camera,num),extra=extra,
            baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
