"""Local, resumable paired_towers review with matched cameras and roof inspections."""
import json,math,sys,time,os
from contextlib import contextmanager
from functools import partial
from PIL import Image,ImageDraw,ImageFont
from tools import review_capitol as rc
from photogrammetry.surveys.jane_sandanski.paired_towers import PLANS, build

base=rc.root.parent
data=json.loads((rc.base/'inventory.json').read_bytes())['buildings']
views={53:[3,1,7],49:[11,8,2],45:[2,1,11]}

def camera(num,v):
    key,_,_,_,deg=PLANS[num]
    lat,lon=data[key]['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    x,z=math.cos(t)*e-math.sin(t)*n,-math.sin(t)*e-math.cos(t)*n
    pitch=float(v[5])
    # Local camera corrections only. The site poses always follow the survey.
    if num==53 and abs(x)<4:x+=1.15;z+=3.8
    elif num==53 and x>20 and abs(z)<5:x+=5.1;z-=1.5
    elif num==49 and x<0:x+=1.7;z-=1.6
    elif num==45 and abs(x)<4:x+=1.6;z+=4.5
    elif num==45 and x>28:z+=2.6
    return [x,2.4,z,float(v[4])-deg,pitch,float(v[6])]

def sheets(stage):
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    for name in ['street','roof','orbit','plan','second','sequence','detail']+(['entries','compare'] if stage>=2 else [])+(['doors','junctions','progress'] if stage>=2 else [])+(['rounds','evolution'] if stage==4 else []):
        out=Image.new("RGB",(1344,414*len(PLANS)),"#152337")
        for j,(num,(key,w,d,n,deg)) in enumerate(PLANS.items()):
            v=data[key]['views']
            count=len(v)
            root=base/('pair'+str(num))
            def im(i,s=stage):return Image.open(root/f"{s}_{i}.jpg")
            idx=views[num][int(name=="second")]
            if name in ('street','second'):
                pair=[Image.open(v[idx][0]),im(idx)]
                label=f'Camera {idx:02}   /   pass {stage:02}'
            elif name in ('rounds','evolution'):
                i=count+(1 if name=='rounds' else 8)
                pair=[im(i,s) for s in (2,3,4)]
                label="Three review rounds from left to right"
            elif name=='entries':
                pair=[im(count+4),im(count+5)]
                label="Street elevation and roof junctions"
            elif name=='compare':
                pair=[im(idx,stage-1),im(idx)]
                label=f"Pass {stage-1:02}   /   pass {stage:02}, same camera"
            elif name=='doors':
                pair=[im(count+6),im(count+7)]
                label="Side balconies and entrance study"
            elif name=='junctions':
                pair=[im(count+8),im(count+9)]
                label="Upper storeys and roof connections"
            elif name=='progress':
                pair=[im(count+4,s) for s in (stage-1,stage)]
                label=f"Street elevation    /    pass {stage-1:02} and pass {stage:02}"
            elif name=='detail':
                i=views[num][2]
                pair=[Image.open(v[i][0]),im(i)]
                label=f'Camera {i:02}   /   pass {stage:02}'
            elif name=='roof':
                pair=[Image.open(root/'satellite.jpg').crop((130,130,380,380)),im(count)]
                label="North-up satellite    /    oblique roof review"
            elif name=='plan':
                pair=[Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC).crop((105,171,405,339)),im(count+3)]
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
        out.save(base/f'paired_towers_{name}{stage}.jpg',quality=95)
@contextmanager
def render_slot():
    """Only one paired-tower Chromium session at a time. OS releases on exit."""
    path=base/'paired_towers.lock'
    with path.open('a+b') as handle:
        if path.stat().st_size==0:
            handle.write(b'0')
            handle.flush()
        handle.seek(0)
        started=time.monotonic()
        last=-15
        while True:
            try:
                if os.name=='nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (11,13,35,36):raise
                elapsed=time.monotonic()-started
                if elapsed-last>=15:
                    print(f'Waiting for GPU renderer ({elapsed:.0f} s)',flush=True)
                    last=elapsed
                time.sleep(.5)
        yield


_original_html=rc.html

def configure_renderer():
    rc.html=_original_html.replace("45,76,53","34,57,-56").replace("scene.add(new T.HemisphereLight", """
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
sun.castShadow=true;
sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-58,right:58,top:58,bottom:-58,near:1,far:180});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias=.021;
sun.shadow.bias=-.00015;
scene.add(new T.HemisphereLight""").replace("1.98),sun","1.68),sun").replace("scene.add(mesh);","mesh.receiveShadow=mesh.castShadow=floor.receiveShadow=true;scene.add(mesh);")


def review(stages,only=None):
    configure_renderer()
    for num,(key,w,d,n,deg) in PLANS.items():
        if only is not None and num!=only:continue
        rc.root=base/('pair'+str(num))
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=data[key]
        h=n*2.86
        count=len(rc.r['views'])
        extra=[[20,h+51,28,None,h-10,46],[-32,h*.82,53,None,h*.51,38],[31,h*.91,-52,None,h*.5,39],[0,h+116,.01,None,h,17],
               [0,15,62,None,h*.52,45],[26,h+7,27,None,h-4,46],
               [w/2+17,13,1,-90,2,49],[0,2,d/2+15,0,3,36],
               [-18,h+13,20,None,h-2,52],[14,h+24,-22,None,h-2,48]]
        with render_slot():
            rc.review(stages,capture_canvas=True,generator=partial(build,num),project=partial(camera,num),extra=extra,
            baseline=views[num]+list(range(count,count+4)),finish=lambda _:None)
    if only is None:
        for stage in stages:sheets(stage)
if __name__=='__main__':review(list(map(int,sys.argv[1:])))
