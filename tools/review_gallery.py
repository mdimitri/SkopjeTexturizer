"""Local, resumable gallery-block review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.gallery_blocks import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={67:[2,3,7],59:[12,10,9]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    if num==67 and 19<z<26:
        z+=2.6
        x-=1.5
    if num==59 and -31<z<-25:
        x+=2.6
        z+=2.8
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['court','shops','compare'] if stage>=3 else []):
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
            elif name=='court':
                pair=[im(count+4),im(count+5)]
                label="Roof returns and court  /  interior is inferred"
            elif name=='shops':
                pair=[im(count+6),im(count+7)]
                label="Shop fronts and balconies  /  inferred details"
            elif name=='compare':
                pair=[im(idx,2),im(count+8)]
                label="Pass 02   /   pass 03 at the same camera"
            elif name=='detail':
                i=views[num][2]
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg'),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((78,154,432,353)),im(count+3)]
                label="Roof tile and model in local coordinates"
            elif name=='orbit':
                pair=[im(count+1),im(count+2)]
                label="Two sides    /    partly inferred elevations"
            else:
                pair=[im(count+(2 if num==67 else 1),s) for s in range(stage+1)]
                label="Envelope and successive reconstructions"
            ImageDraw.Draw(out).text((12,414*j+7),f'Jane Sandanski {num}    |    {label}',font=font,fill='white')
            width=1344//len(pair)
            for k,src in enumerate(pair):
                scale=min(width/src.width,378/src.height)
                pic=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS)
                out.paste(pic,(k*width+(width-pic.width)//2,j*414+34+(378-pic.height)//2))
        out.save(base/f'gallery_{name}{stage}.jpg',quality=95)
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
        extra=[[21,h+71,31,None,h-6,43],[29,h+7,-57,None,h*.51,41],[-29,h+7,57,None,h*.51,41],[0,h+150,.05,None,h,15]]
        if 3 in stages:
            s=1 if num==67 else -1
            aim=0 if s==1 else 180
            extra.extend([[6,h+26,-s*6,None,h-3,33],[0,h+8,s*.85,None,h-9,43],
                          [-w/4,1.9,s*22,aim,9,38],[-w/4,12.5,s*24,aim,11,45],
                          camera(num,rc.r["views"][views[num][0]])])
        def register(v):
            pose=camera(num,v)
            if num==67 and 21<pose[2]<30:
                pose[0]+=1.32
                pose[2]+=.7
            if num==59 and -28<pose[2]<-22:
                if 0<pose[0]<8:pose[0]-=4.6
                elif pose[0]<-12:pose[0]-=1.65
            return pose
        for stage in stages:
            rc.review([stage],generator=partial(build,num),
                project=register if stage>=3 else partial(camera,num),extra=extra,
                baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
