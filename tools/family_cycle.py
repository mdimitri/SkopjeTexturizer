"""One family per worker. Only the interactive renderer needs the shared GPU slot."""
from functools import partial, lru_cache
import json
from importlib import import_module
from pathlib import Path
import math
import sys
from PIL import Image,ImageDraw,ImageFont
from tools.review_paired_towers import rc,data,base,configure_renderer,render_slot


# Per-site exceptions to the normal four refinements after baseline.
EXTRA_PASS = {
    201: {1563928778, 1563928777},
    203: {284497949},
    106: {1001530936, 958603648},
    112: {958633150},
    115: {647499880, 35821916},
    118: {958625698},
    119: {1115010658, 284663567, 1115010640, 1115010641, 1115010650, 1115010646, 477572506},
    120: {189887857},
    121: {35821840, 39301482},
    123: {127517699},
    124: {38001272, 174464026, 38002605},
    126: {127517705, 284663613, 37997014},
    127: {1545139497, 958634685, 1316984207},
    129: {127517714, 660789867, 660789860, 127517695},
    130: {284663622, 35821830, 35822062, 651196656, 38001274},
    132: {38002609, 39301490, 136172526},
    133: {35541958, 35541964, 35541940, 284742324, 958633147},
    135: {127517723, 127517707, 660789868},
    136: {38003578, 38003579, 152809021, 38002606},
    134: {38060369, 284497923},
    139: {38002610, 38002611, 284742266, 284742268, 38001277},
    142: {39301465, 39301463},
    144: {38003576, 38084121, 44660204, 38002608},
    145: {1316984208},
    148: {242205062, 35541926, 284742279, 38001268, 958603638},
    151: {475231121, 242205061},
    154: {38001275, 1176332294},
}


def review_stage(fid, num):
    return 6 if num in EXTRA_PASS.get(fid, ()) else 5


# Family number ranges select the survey. New surveys take a new range.
SURVEYS = [(301, "reonski_centar_juzen"), (201, "reonski_centar"), (101, "star_aerodrom")]


def survey_name(fid):
    return next((name for lo, name in SURVEYS if fid >= lo), "jane_sandanski")


def review_base(fid):
    return base if fid < 101 else base.parent/survey_name(fid)


@lru_cache(maxsize=None)
def survey_data(name):
    return json.loads(Path(f"photogrammetry/surveys/{name}/inventory.json").read_bytes())["buildings"]


def star_data():
    return survey_data("star_aerodrom")


def family(fid):
    if fid>=101:return import_module(f"photogrammetry.surveys.{survey_name(fid)}.family{int(fid)}")
    return import_module(f"photogrammetry.surveys.jane_sandanski.family{int(fid)}")


def site_record(model,num):
    key=model.PLANS[num][0]
    extra=getattr(model,"EXTRA_VIEWS",{}).get(num,[])
    name=model.__name__.split(".")[2]
    records=data if name=="jane_sandanski" else survey_data(name)
    views=list(records[key]["views"])
    views.extend(records[source]["views"][i] for source,i in extra)
    return dict(records[key],views=views)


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
    return review_base(fid)/f'family{fid}'/str(num)


def address(fid,num):
    if fid>=29:return family(fid).LABELS[num]
    if fid==14:return 'Jane Sandanski 113A' if num==113 else f'Adjoining section  /  osm_{num}'
    if fid==21 and num==790:return "Jane Sandanski 79A"
    if fid in (15,16,18,19,22,24,25,27,28):return f'ASNOM {num}'
    return f'Jane Sandanski {num}'


def sheet(fid,num,stage,model):
    key,w,d,n,deg=model.PLANS[num]
    views=site_record(model,num)['views']
    count=len(views)
    root=location(fid,num)
    def frame(i):return root/f'{stage}_{i}.jpg'
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",17)
    details=fid>=14 and stage>=3
    out=Image.new('RGB',(1280,(8 if details else 6)*304),"#152337")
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
    if details:
        row(6,"Ground floor and residential bays",[frame(count+8),frame(count+9)])
        row(7,"Roof junctions",[frame(count+10),frame(count+11)])
    path=review_base(fid)/f'family{fid}_{num}_{stage}.jpg'
    out.save(path,quality=95)
    print(path,flush=True)


def closeups(fid,num,w,d,n):
    # Same facade-relative inspection cameras for the previous and current pass.
    side=-1 if fid==15 or num==763789585 else 1
    yaw=180 if side<0 else 0
    z={763789586:1.3,763789585:5.5}.get(num,d/2)
    x={113:6.4,763789584:-3.2,116:-5.9,112:-5.8,36:-11}.get(num,0)
    bay={113:-4,763789584:4,763789585:-4,763789586:-4,
         32:-16,34:-5,36:-16,116:5,112:5,110:6}.get(num,0)
    if fid==17:
        x=0 if num in (89,91) else -12.5
        bay=x+4
    roof_x=-.24*w if fid in (15,17) else 0
    close=[[x,2.1,side*(z+11),yaw,2,34],
            [bay+side*3,2.9*n*.65,side*(z+14),yaw-12,0,38],
            [roof_x+9,2.95*n+22,16,-29,-50,55],
            [roof_x-10,2.95*n+12,-16,149,-32,45]]
    if fid==18 and num==62:
        # Balcony bays face local +X. Keep the entrance camera on +Z.
        close[1]=[w/2+14,2.9*n*.65,-3,-102,0,38]
    if fid==19:
        close[1]=[w/2+14,2.9*n*.65,d*.31,-90,0,38]
    return close


def run(fid,stage,only=None):
    model=family(fid)
    configure_renderer()
    with rc.renderer() as page:
        render_models(fid,stage,model,page,only)
    if fid==14:
        from tools.jane_assembly import assembly
        assembly(model,stage,rc,data,base,camera,render_slot,paste)


def render_models(fid,stage,model,page,only=None):
    for num,(key,w,d,n,deg) in model.PLANS.items():
        if only is not None and num!=only:continue
        rc.root=location(fid,num)
        rc.root.mkdir(parents=True,exist_ok=True)
        rc.r=site_record(model,num)
        count=len(rc.r['views'])
        actual=w,d
        if fid==25:w,d=w*1.4,d*1.65
        extra=inspection(w,d,n)
        if fid>=18:
            a=max(w,d)
            extra[4]=[.82*a,n*2.9+1.65*a,1.35*a,None,n*1.95,53]
            if fid>=20:
                extra[3]=[0,n*3+2.42*a,.02,None,n*3,32]
                extra[4]=[.72*a,n*2.9+1.32*a,1.12*a,None,n*2.22,48]
        if fid==19:
            extra[1][-1]=43
            extra[2][-1]=44
        if fid==15 or ((fid==17 or fid>=20) and w>(2.0 if fid>=29 else 1.5)*d):
            extra[0]=[0,n*1.52,w*.75+d*.5,None,n*1.52,44]
            extra[3]=[0,n*3+w*1.16,.02,None,n*3,32]
            extra[4]=[.36*w,n*3+.69*w,.68*w,None,n*1.8,46]
        w,d=actual
        if fid>=14 and stage>=3:
            extra.extend(model.closeups(num,w,d,n) if hasattr(model,"closeups") else closeups(fid,num,w,d,n))
        elif stage>=4:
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
                      finish=lambda _:None,capture_canvas=True,selected=selected if stage<3 and not getattr(model,'ALL_VIEWS',False) else None,session=page)
        sheet(fid,num,stage,model)


if __name__=="__main__":
    run(*map(int,sys.argv[1:]))
