"""Local, resumable mint_towers review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.mint_towers import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={27:[0,5,1],29:[1,2,0]}
# Neighboring targets sometimes have a less cropped view of the same elevation.
EXTRA={27:[("osm_38003215",6),("osm_284497929",0),("osm_38003209",2)],
       29:[("osm_284497929",4),("osm_38003209",2),("osm_475240711",9)]}
for num,items in EXTRA.items():
    record=data[PLANS[num][0]]
    record["views"]=record["views"]+[data[k]["views"][i] for k,i in items]

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    if num==27:
        if -6<x<0:x+=4.3;pitch-=4
        elif 4<x<9:x+=4.65;pitch-=2
        if x>20:x-=4.2;pitch-=3
    if num==29:
        if x< -20:x-=5.9;pitch-=2
        elif x<0:x+=1.4;pitch-=2
        else:x+=1.4
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['entries','compare'] if stage>=2 else [])+(['doors','upper'] if stage==3 else []):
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
            elif name=='entries':
                pair=[im(count+4),im(count+5)]
                label="Balconies and top floor"
            elif name=='compare':
                pair=[im(idx,stage-1),im(idx)]
                label=f"Pass {stage-1:02}   /   pass {stage:02}, same camera"
            elif name=='doors':
                pair=[im(count+6),im(count+7)]
                label="Side and inferred entrance"
            elif name=='upper':
                pair=[im(count+8),im(count+9)]
                label="Penthouse and terrace roofs"
            elif name=='detail':
                i=views[num][2]
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg').crop((114,105,399,390)),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((149,192,361,311)),im(count+3)]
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
        out.save(base/f'mint_towers_{name}{stage}.jpg',quality=95)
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
        extra=[[16,h+41,-21,None,h-7,44],[29,h+3,-48,None,h*.49,38],[-29,h+4,48,None,h*.49,38],[0,h+75,.05,None,h,19],
               [-8,10,-22,159,5,43],[4,h+1,-24,196,-15,45]]
        if 3 in stages:
            s=1 if num==27 else -1
            extra.extend([[s*(w/2+30),9,-6,None,11,45],
                          [s*(w/2+12.6),1.89,-.38 if num==27 else .26,-90*s,0,34],
                          [13,h+6,-21,None,h-2,37],[-12,h+13,11,None,h-1,49]])
        rc.review(stages,generator=partial(build,num),project=partial(camera,num),extra=extra,
            baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
