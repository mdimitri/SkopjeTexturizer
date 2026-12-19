"""One family per worker. Only the interactive renderer needs the shared GPU slot."""
from functools import partial
from importlib import import_module
from pathlib import Path
import math
import sys
from PIL import Image,ImageDraw,ImageFont
from tools.review_paired_towers import rc,data,base,configure_renderer,render_slot


def family(fid):
    return import_module(f"photogrammetry.surveys.jane_sandanski.family{int(fid)}")


def site_record(model,num):
    key=model.PLANS[num][0]
    extra=getattr(model,"EXTRA_VIEWS",{}).get(num,[])
    views=list(data[key]["views"])
    views.extend(data[source]["views"][i] for source,i in extra)
    return dict(data[key],views=views)


def camera(record,deg,v):
    lat,lon=record['center']
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    return [math.cos(t)*e-math.sin(t)*n,2.4,-math.sin(t)*e-math.cos(t)*n,
            float(v[4])-deg,float(v[5]),float(v[6])]


def inspection(w,d,n):
    h=2.9*n
    a=max(w,d)
    reach=max(1.63*h,.91*w)+d*.5
    R=max(h*1.83,a*1.4)
    return [[0,h*.48,reach,None,h*.51,42],[-.55*R,h*.82,R,None,h*.49,36],
            [.6*R,h*.92,-R,None,h*.49,36],[0,h+2*a,.02,None,h,32],
            [.48*a,h+1.23*a,.84*a,None,h*.8,47],[w/2+max(d*.99,h*1.5),h*.52,0,None,h*.5,42],
            [w*.22,h*.37,d*.5+14,0,5,50],[-.27*w,h+.6*a,-.8*a,None,h-3,51]]


def paste(out,source,x,y,w,h):
    image=source if isinstance(source,Image.Image) else Image.open(source)
    scale=min(w/image.width,h/image.height)
    im=image.resize((round(image.width*scale),round(image.height*scale)),Image.Resampling.LANCZOS)
    out.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))


def location(fid,num):
    return base/f'family{fid}'/str(num)


def address(fid,num):
    if fid==14:return 'Jane Sandanski 113A' if num==113 else f'Adjoining section  /  osm_{num}'
    if fid in (15,16):return f'ASNOM {num}'
    return f'Jane Sandanski {num}'


def sheet(fid,num,stage,model):
    key,w,d,n,deg=model.PLANS[num]
    views=site_record(model,num)['views']
    count=len(views)
    root=location(fid,num)
    def frame(i):return root/f'{stage}_{i}.jpg'
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",17)
    out=Image.new('RGB',(1280,6*304),"#152337")
    def row(j,title,items):
        ImageDraw.Draw(out).text((12,j*304+4),f"{address(fid,num)}   /   pass {stage:02}   /   {title}",fill="white",font=font)
        for k,it in enumerate(items):paste(out,it,k*(1280//len(items)),j*304+26,1280//len(items),277)
    for j,i in enumerate(model.VIEWS[num]):
        row(j,f"Camera {i:02}",[views[i][0],frame(i)])
    tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
    radius=min(253,int(max(w,d)*2.65+14))
    row(3,"Local roof comparison",[tile.crop((255-radius,255-radius,255+radius,255+radius)),frame(count+3),frame(count+4)])
    row(4,"Street, side and rear",[frame(count+i) for i in [0,5,2]])
    row(5,"Oblique, detail and roof",[frame(count+i) for i in [1,6,7]])
    path=base/f'family{fid}_{num}_{stage}.jpg'
    out.save(path,quality=95)
    print(path,flush=True)


def run(fid,stage):
    model=family(fid)
    configure_renderer()
    for num,(key,w,d,n,deg) in model.PLANS.items():
        rc.root=location(fid,num)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=site_record(model,num)
        count=len(rc.r['views'])
        extra=inspection(w,d,n)
        if fid==15:
            extra[0]=[0,n*1.52,w*.75+d*.5,None,n*1.52,44]
            extra[3]=[0,n*3+w*1.16,.02,None,n*3,32]
            extra[4]=[.36*w,n*3+.69*w,.68*w,None,n*1.8,46]
        if stage>=4:
            # Entrance, residential bays and roof at closer range.
            x = (-.33*w if num==107 else .33*w) if fid==11 else 0
            door_x=x-.054*w if fid==11 else x
            extra.extend([[door_x,2.1,d*.5+13,0,2,33],
                          [x+3.4,2.9*n*.63,d*.5+17,-11,0,36],
                          [x+8,2.9*n+24,14,-28,-54,58 if fid==11 else 49]])
        selected=set(model.VIEWS[num])|set(range(count,count+len(extra)))
        project=partial(camera,rc.r,deg)
        if hasattr(model,'camera'):project=partial(model.camera,num)
        print(f"Family {fid} / {num} / {stage}",flush=True)
        with render_slot():
            rc.review([stage],generator=partial(model.build,num),project=project,extra=extra,
                      finish=lambda _:None,capture_canvas=True,selected=selected if stage<3 else None)
        sheet(fid,num,stage,model)
    if fid==14:
        from tools.jane_assembly import assembly
        assembly(model,stage,rc,data,base,camera,render_slot,paste)


if __name__=="__main__":
    run(*map(int,sys.argv[1:]))
