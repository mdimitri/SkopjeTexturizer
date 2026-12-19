"""Local, resumable boulevard review with matched cameras and roof inspections."""
import json,math,sys
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.boulevard import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={"111":[0,2,15],"109A":[12,10,3],"113":[11,17,3]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    if num=="111":
        if z>35:z+=10;x+=5.5
        if z< -23:x+=6.1;z+=.4;pitch-=2
        if x< -40 and abs(z)<8:x-=3;z-=1.1;pitch-=3
    if num=="109A":
        if z>26:x-=7.4;z+=2.6
        if z< -25:x+=5.3;z+=1.3
    if num=="113" and z>30:x-=3.3;z+=1
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['entries','compare'] if stage>=3 else []):
        out=Image.new("RGB",(1344,1242),"#152337")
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
                label="Entrance and facade detail" if num!="113" else "Inferred entry and roof details"
            elif name=='compare':
                pair=[im(idx,2),im(idx)]
                label="Pass 02   /   pass 03, same camera"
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
                pair=[im(count+2,s) for s in range(stage+1)]
                label="Envelope and successive reconstructions"
            ImageDraw.Draw(out).text((12,414*j+7),f'Jane Sandanski {num}    |    {label}',font=font,fill='white')
            width=1344//len(pair)
            for k,src in enumerate(pair):
                scale=min(width/src.width,378/src.height)
                pic=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS)
                out.paste(pic,(k*width+(width-pic.width)//2,j*414+34+(378-pic.height)//2))
        out.save(base/f'boulevard_{name}{stage}.jpg',quality=95)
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
        h=n*4
        count=len(rc.r['views'])
        extra=[[21,h+63,31,None,h-6,43],[29,h+7,-57,None,h*.51,41],[-29,h+7,57,None,h*.51,41],[0,h+150,.05,None,h,15]]
        if 3 in stages:
            extra.extend({
              "111":[[-w/2-14,2.4,0,90,4,36],[-w*.38,10,d/2+20,0,4,48]],
              "109A":[[0,2,d/2+15,0,6,37],[-w*.38,2,-d/2-14,180,4,33]],
              "113":[[-2.46,2,-d/2-14,180,1,33],[5,h+17,10,None,h,39]]
            }[num])
        rc.review(stages,generator=partial(build,num),project=partial(camera,num),extra=extra,
            baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
