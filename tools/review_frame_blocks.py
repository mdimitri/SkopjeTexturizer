"""Local, resumable frame-block review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.frame_blocks import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={24:[18,17,20],60:[13,0,2]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    # Local camera hypotheses only. Keep the surveyed world transforms fixed.
    if num==24 and 50<x<56:
        x+=4.5
        pitch-=3
    if num==60 and -31<z<-22 and x<0:
        x-=3.9
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence']+(['entry','detail'] if stage>=3 else []):
        out=Image.new("RGB",(1344,828),"#152337")
        for j,(num,(key,w,d,n,deg)) in enumerate(PLANS.items()):
            v=data[key]['views']
            count=len(v)
            root=base/str(num)
            def im(i,s=stage):return Image.open(root/f"{s}_{i}.jpg")
            idx=views[num][int(name=="second")]
            if name in ('street','second'):
                pair=[Image.open(v[idx][0]),im(idx)]
                label=f'Camera {idx:02}   /   pass {stage:02}'
            elif name=='entry':
                pair=[im(count+4),im(count+5)]
                label="Entry study (inferred)    /    upper stair and roof"
            elif name=='detail':
                i=8 if num==24 else 18
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg'),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((22,103,488,365)),im(count+3)]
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
        out.save(base/f'frames_{name}{stage}.jpg',quality=95)
def review(stages):
    rc.html=rc.html.replace("scene.add(new T.HemisphereLight", """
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
        h=n*2.89
        count=len(rc.r['views'])
        extra=[[31,h+75,49,None,h-3,40],[43,h+7,-78,None,h*.51,41],[-41,h+7,85,None,h*.51,41],[0,h+220,.05,None,h,15]]
        if 3 in stages:
            x,z,direction=(-26.61,7.8,0) if num==24 else (-17.7,-5,180)
            s=1 if num==24 else -1
            extra.extend([[x,1.7,z+s*10,direction,3,43],[x,h+5,z+s*14,direction,-24,43]])
        def adjusted(v):
            pose=camera(num,v)
            if num==60 and -31<pose[2]<-22 and -26<pose[0]<-12:
                # The common broad stair is visible from both parking positions.
                pose[0]-=9.6 if pose[0]>-20 else 5.8
                pose[2]+=2
            if num==24 and 57<pose[0]<59 and pose[2]>0:
                pose[0]-=1.5
            return pose
        for stage in stages:
            rc.review([stage],generator=partial(build,num),
                project=adjusted if stage>=3 else partial(camera,num),extra=extra,
                baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
